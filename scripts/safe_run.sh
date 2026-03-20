#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
# KAREEM AI — Safe Run Script
# Safely runs the application with proper configuration
# ═══════════════════════════════════════════════════════════════════

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
RESET='\033[0m'

echo -e "${CYAN}${BOLD}"
echo "═══════════════════════════════════════════════════════════"
echo "  KAREEM AI — SAFE RUNNER"
echo "═══════════════════════════════════════════════════════════"
echo -e "${RESET}"

# ─── Parse Arguments ─────────────────────────────────────────────
MODE="full"  # full, api-only, test
ENV_FILE=".env"

while [[ $# -gt 0 ]]; do
    case $1 in
        --api-only)
            MODE="api-only"
            shift
            ;;
        --test)
            MODE="test"
            shift
            ;;
        --full)
            MODE="full"
            shift
            ;;
        --env)
            ENV_FILE="$2"
            shift 2
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --api-only    Run only the API (no frontend/monitoring)"
            echo "  --test        Run in test mode"
            echo "  --full        Run full stack (default)"
            echo "  --env FILE    Use custom env file (default: .env)"
            echo "  --help        Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${RESET}"
            exit 1
            ;;
    esac
done

# ─── Check Prerequisites ──────────────────────────────────────────
echo -e "${BOLD}Checking prerequisites...${RESET}"

check_cmd() {
    if command -v "$1" &>/dev/null; then
        echo -e "  ${GREEN}✓${RESET} $1 found"
    else
        echo -e "  ${RED}✗${RESET} $1 not found — please install it"
        MISSING=1
    fi
}

MISSING=0
check_cmd docker
check_cmd docker-compose
check_cmd python3

if [ "${MISSING:-0}" = "1" ]; then
    echo -e "${RED}Please install missing prerequisites and re-run.${RESET}"
    exit 1
fi

# ─── Environment Setup ────────────────────────────────────────────
echo ""
echo -e "${BOLD}Setting up environment...${RESET}"

# Check for .env file
if [ ! -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}⚠️  No $ENV_FILE file found.${RESET}"
    
    if [ -f ".env.example" ]; then
        echo -e "${CYAN}Creating $ENV_FILE from template...${RESET}"
        cp .env.example "$ENV_FILE"
        echo -e "${RED}IMPORTANT: Edit $ENV_FILE and add your API keys!${RESET}"
        echo ""
        read -p "Press ENTER when you've configured $ENV_FILE to continue..."
    else
        echo -e "${RED}No .env.example found. Please create $ENV_FILE manually.${RESET}"
        exit 1
    fi
fi

# Source environment
set -a; source "$ENV_FILE"; set +a

# ─── Validate Required Settings ───────────────────────────────────
echo ""
echo -e "${BOLD}Validating configuration...${RESET}"

# Check SECRET_KEY
if [ "$SECRET_KEY" = "CHANGE_ME_USE_PYTHON_SECRETS_TOKEN_HEX_64" ] || [ -z "$SECRET_KEY" ]; then
    echo -e "${YELLOW}⚠️  Auto-generating SECRET_KEY...${RESET}"
    NEW_KEY=$(python3 -c "import secrets; print(secrets.token_hex(64))")
    sed -i "s|CHANGE_ME_USE_PYTHON_SECRETS_TOKEN_HEX_64|${NEW_KEY}|" "$ENV_FILE"
    echo -e "${GREEN}✓ SECRET_KEY generated${RESET}"
fi

# Check API keys
if [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$OPENAI_API_KEY" ]; then
    echo -e "${RED}ERROR: You must set ANTHROPIC_API_KEY or OPENAI_API_KEY in $ENV_FILE${RESET}"
    exit 1
fi

echo -e "${GREEN}✓ Configuration validated${RESET}"

# ─── Choose Docker Compose File ──────────────────────────────────
COMPOSE_FILE="docker/docker-compose.yml"

if [ "$MODE" = "test" ]; then
    COMPOSE_FILE="docker/test_docker-compose.yml"
elif [ "$MODE" = "api-only" ]; then
    # Create custom compose for api-only
    COMPOSE_FILE="docker/docker-compose.yml"
fi

# ─── Pull & Build Images ─────────────────────────────────────────
echo ""
echo -e "${BOLD}Preparing Docker images...${RESET}"

cd docker

# Pull latest images
echo -e "${CYAN}Pulling Docker images...${RESET}"
docker-compose -f "$COMPOSE_FILE" pull --quiet 2>/dev/null || true

# Build app images
echo -e "${CYAN}Building application...${RESET}"
docker-compose -f "$COMPOSE_FILE" build --quiet

cd ..

# ─── Start Infrastructure Services ─────────────────────────────────
echo ""
echo -e "${BOLD}Starting infrastructure services...${RESET}"

cd docker

# Start infrastructure first
docker-compose -f "$COMPOSE_FILE" up -d postgres redis qdrant neo4j minio

# Wait for databases
echo -e "${CYAN}Waiting for databases to be ready...${RESET}"
sleep 10

# Check database health
for i in {1..30}; do
    if docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U kareem &>/dev/null; then
        echo -e "${GREEN}✓ PostgreSQL is ready${RESET}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ PostgreSQL not ready - continuing anyway${RESET}"
    fi
    sleep 2
done

cd ..

# ─── Start Application ───────────────────────────────────────────
echo ""
echo -e "${BOLD}Starting application services...${RESET}"

cd docker

if [ "$MODE" = "full" ]; then
    echo -e "${CYAN}Starting full stack...${RESET}"
    docker-compose -f "$COMPOSE_FILE" up -d kareem-api kareem-worker kareem-scheduler prometheus grafana
elif [ "$MODE" = "api-only" ]; then
    echo -e "${CYAN}Starting API only...${RESET}"
    docker-compose -f "$COMPOSE_FILE" up -d kareem-api
elif [ "$MODE" = "test" ]; then
    echo -e "${CYAN}Starting test services...${RESET}"
    docker-compose -f "$COMPOSE_FILE" up -d
fi

cd ..

# ─── Health Check ─────────────────────────────────────────────────
echo ""
echo -e "${CYAN}Running health checks...${RESET}"

for i in {1..20}; do
    if curl -sf "http://localhost:8000/health" > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Kareem API is healthy${RESET}"
        HEALTHY=true
        break
    fi
    if [ $i -eq 20 ]; then
        echo -e "${YELLOW}⚠️  API health check timed out${RESET}"
        HEALTHY=false
    fi
    sleep 3
done

# ─── Print Status ─────────────────────────────────────────────────
echo ""
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════════════════════${RESET}"
echo -e "${GREEN}${BOLD}  KAREEM AI IS ONLINE${RESET}"
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════════════════════${RESET}"
echo ""

if [ "$MODE" = "full" ]; then
    echo -e "  🌐 Frontend:        ${CYAN}http://localhost:3000${RESET}"
fi
echo -e "  🔌 API:             ${CYAN}http://localhost:8000${RESET}"
echo -e "  📚 API Docs:        ${CYAN}http://localhost:8000/docs${RESET}"
echo -e "  📊 Grafana:         ${CYAN}http://localhost:3001${RESET}"
echo -e "  🗄️  Qdrant UI:       ${CYAN}http://localhost:6333/dashboard${RESET}"
echo -e "  🗂️  Neo4j Browser:   ${CYAN}http://localhost:7474${RESET}"
echo -e "  💾 MinIO Console:   ${CYAN}http://localhost:9001${RESET}"
echo ""

# ─── Safety Warnings ──────────────────────────────────────────────
echo -e "${YELLOW}─────────────────────────────────────────────────────────${RESET}"
echo -e "${YELLOW}  ⚠️  SAFETY NOTES:${RESET}"
echo -e "${YELLOW}─────────────────────────────────────────────────────────${RESET}"
echo ""
echo "  1. PC Control is enabled - Use with caution!"
echo "  2. Default admin credentials should be changed"
echo "  3. API keys are stored in environment variables"
echo "  4. Ensure firewall rules are configured for production"
echo ""

# ─── Cleanup Function ─────────────────────────────────────────────
cleanup() {
    echo ""
    echo -e "${YELLOW}Shutting down...${RESET}"
    cd docker
    docker-compose -f "$COMPOSE_FILE" down
    cd ..
    echo -e "${GREEN}✓ Clean shutdown complete${RESET}"
}

# Set trap for cleanup
trap cleanup EXIT INT TERM

# ─── Monitor Mode ─────────────────────────────────────────────────
echo -e "${CYAN}Monitoring services... (Press Ctrl+C to stop)${RESET}"
echo ""

# Follow logs
cd docker
docker-compose -f "$COMPOSE_FILE" logs -f --tail=50

