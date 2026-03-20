#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
# KAREEM AI — Quick Start Script
# ═══════════════════════════════════════════════════════════════════
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
RESET='\033[0m'

echo -e "${CYAN}${BOLD}"
echo "  ██╗  ██╗ █████╗ ██████╗ ███████╗███████╗███╗   ███╗"
echo "  ██║ ██╔╝██╔══██╗██╔══██╗██╔════╝██╔════╝████╗ ████║"
echo "  █████╔╝ ███████║██████╔╝█████╗  █████╗  ██╔████╔██║"
echo "  ██╔═██╗ ██╔══██║██╔══██╗██╔══╝  ██╔══╝  ██║╚██╔╝██║"
echo "  ██║  ██╗██║  ██║██║  ██║███████╗███████╗██║ ╚═╝ ██║"
echo "  ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚══════╝╚═╝     ╚═╝"
echo ""
echo "  A D V A N C E D   A I   P E R S O N A L   A S S I S T A N T"
echo -e "${RESET}"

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

check_cmd docker
check_cmd docker-compose
check_cmd python3
check_cmd node
MISSING=0
check_cmd python3
check_cmd docker

if [ "${MISSING:-0}" = "1" ]; then
    echo -e "${RED}Please install missing prerequisites and re-run.${RESET}"
    exit 1
fi

# ─── Check .env ───────────────────────────────────────────────────
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}⚠️  No .env file found. Copying from .env.example...${RESET}"
    cp .env.example .env
    echo -e "${RED}IMPORTANT: Edit .env and add your API keys before continuing!${RESET}"
    echo ""
    read -p "Press ENTER when you've configured .env to continue..."
fi

# Source .env
set -a; source .env; set +a

# ─── Validate Critical Settings ───────────────────────────────────
if [ "$SECRET_KEY" = "CHANGE_ME_USE_PYTHON_SECRETS_TOKEN_HEX_64" ] || [ -z "$SECRET_KEY" ]; then
    echo -e "${YELLOW}Auto-generating SECRET_KEY...${RESET}"
    NEW_KEY=$(python3 -c "import secrets; print(secrets.token_hex(64))")
    sed -i "s|CHANGE_ME_USE_PYTHON_SECRETS_TOKEN_HEX_64|${NEW_KEY}|" .env
    echo -e "${GREEN}✓ SECRET_KEY generated${RESET}"
fi

if [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$OPENAI_API_KEY" ]; then
    echo -e "${RED}ERROR: You must set ANTHROPIC_API_KEY or OPENAI_API_KEY in .env${RESET}"
    exit 1
fi

# ─── Start Services ────────────────────────────────────────────────
echo ""
echo -e "${BOLD}Starting Kareem AI services...${RESET}"

cd docker

# Pull latest images
echo -e "${CYAN}Pulling Docker images...${RESET}"
docker-compose pull --quiet 2>/dev/null || true

# Build app images
echo -e "${CYAN}Building application...${RESET}"
docker-compose build --quiet

# Start infrastructure first
echo -e "${CYAN}Starting databases...${RESET}"
docker-compose up -d postgres redis qdrant neo4j minio

# Wait for databases
echo -e "${CYAN}Waiting for databases to be ready...${RESET}"
sleep 8

# Start application
echo -e "${CYAN}Starting Kareem AI...${RESET}"
docker-compose up -d kareem-api kareem-worker

# Start monitoring
echo -e "${CYAN}Starting monitoring stack...${RESET}"
docker-compose up -d prometheus grafana

# Start frontend
echo -e "${CYAN}Starting frontend...${RESET}"
docker-compose up -d kareem-frontend

cd ..

# ─── Health Check ─────────────────────────────────────────────────
echo ""
echo -e "${CYAN}Running health checks...${RESET}"
sleep 5

for i in {1..10}; do
    if curl -sf "http://localhost:8000/health" > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Kareem API is healthy${RESET}"
        break
    fi
    if [ $i -eq 10 ]; then
        echo -e "${YELLOW}⚠️  API health check timed out — check docker logs${RESET}"
    fi
    sleep 3
done

# ─── Print Status ─────────────────────────────────────────────────
echo ""
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════${RESET}"
echo -e "${GREEN}${BOLD}  ⚡ KAREEM AI IS ONLINE${RESET}"
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════${RESET}"
echo ""
echo -e "  🌐 Frontend:        ${CYAN}http://localhost:3000${RESET}"
echo -e "  🔌 API:             ${CYAN}http://localhost:8000${RESET}"
echo -e "  📚 API Docs:        ${CYAN}http://localhost:8000/docs${RESET}"
echo -e "  📊 Grafana:         ${CYAN}http://localhost:3001${RESET}"
echo -e "  🗄️  Qdrant UI:       ${CYAN}http://localhost:6333/dashboard${RESET}"
echo -e "  🗂️  Neo4j Browser:   ${CYAN}http://localhost:7474${RESET}"
echo -e "  💾 MinIO Console:   ${CYAN}http://localhost:9001${RESET}"
echo ""
echo -e "  Default credentials: admin@kareem.ai / (see README)"
echo ""
echo -e "${YELLOW}  To stop:  ./stop.sh${RESET}"
echo -e "${YELLOW}  Logs:     docker-compose -f docker/docker-compose.yml logs -f kareem-api${RESET}"
echo ""
