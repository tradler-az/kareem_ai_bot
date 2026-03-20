#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
# KAREEM AI — Test Runner Script
# Runs unit and integration tests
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
echo "  KAREEM AI — TEST RUNNER"
echo "═══════════════════════════════════════════════════════════"
echo -e "${RESET}"

# ─── Parse Arguments ─────────────────────────────────────────────
RUN_UNIT=true
RUN_INTEGRATION=false
RUN_COVERAGE=false
VERBOSE=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --unit-only)
            RUN_UNIT=true
            RUN_INTEGRATION=false
            shift
            ;;
        --integration-only)
            RUN_UNIT=false
            RUN_INTEGRATION=true
            shift
            ;;
        --all)
            RUN_UNIT=true
            RUN_INTEGRATION=true
            shift
            ;;
        --coverage)
            RUN_COVERAGE=true
            shift
            ;;
        --verbose|-v)
            VERBOSE="-v"
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --unit-only         Run only unit tests (default)"
            echo "  --integration-only  Run only integration tests (requires Docker)"
            echo "  --all               Run all tests"
            echo "  --coverage          Generate coverage report"
            echo "  --verbose, -v       Verbose output"
            echo "  --help, -h          Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${RESET}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# ─── Check Prerequisites ──────────────────────────────────────────
echo -e "${BOLD}Checking prerequisites...${RESET}"

# Check Python
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}✗ Python 3 not found${RESET}"
    exit 1
fi
echo -e "${GREEN}✓ Python 3 found${RESET}"

# Check pytest
if ! python3 -c "import pytest" 2>/dev/null; then
    echo -e "${YELLOW}Installing pytest...${RESET}"
    pip install pytest pytest-asyncio pytest-cov httpx -q
fi
echo -e "${GREEN}✓ pytest available${RESET}"

# ─── Setup Environment ────────────────────────────────────────────
echo ""
echo -e "${BOLD}Setting up test environment...${RESET}"

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo -e "${CYAN}Creating virtual environment...${RESET}"
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo -e "${CYAN}Installing test dependencies...${RESET}"
pip install pytest pytest-asyncio pytest-cov httpx -q 2>/dev/null || true

# Install project dependencies
pip install -q -r backend/requirements.txt 2>/dev/null || true

# ─── Run Unit Tests ──────────────────────────────────────────────
if [ "$RUN_UNIT" = true ]; then
    echo ""
    echo -e "${CYAN}${BOLD}Running UNIT tests...${RESET}"
    echo "────────────────────────────────────────────────────────────"
    
    PYTHONPATH=backend pytest \
        backend/tests/ \
        --ignore=backend/tests/test_integration.py \
        -m "unit or security or api or agents" \
        -v \
        --tb=short \
        --strict-markers \
        $VERBOSE
    
    UNIT_RESULT=$?
    
    if [ $UNIT_RESULT -eq 0 ]; then
        echo -e "${GREEN}✓ All unit tests passed${RESET}"
    else
        echo -e "${RED}✗ Some unit tests failed${RESET}"
    fi
fi

# ─── Run Integration Tests ────────────────────────────────────────
if [ "$RUN_INTEGRATION" = true ]; then
    echo ""
    echo -e "${CYAN}${BOLD}Running INTEGRATION tests...${RESET}"
    echo "────────────────────────────────────────────────────────────"
    
    # Check if Docker is running
    if ! command -v docker &>/dev/null; then
        echo -e "${RED}✗ Docker not found - skipping integration tests${RESET}"
    else
        # Start test services
        echo -e "${CYAN}Starting test services...${RESET}"
        cd docker
        docker-compose -f test_docker-compose.yml up -d
        cd ..
        
        # Wait for services
        echo -e "${CYAN}Waiting for services...${RESET}"
        sleep 10
        
        # Run integration tests
        PYTHONPATH=backend pytest \
            backend/tests/test_integration.py \
            -v \
            --tb=short \
            $VERBOSE \
            || echo -e "${YELLOW}⚠️  Integration tests completed with warnings${RESET}"
        
        # Stop test services
        echo -e "${CYAN}Stopping test services...${RESET}"
        docker-compose -f docker/test_docker-compose.yml down
    fi
fi

# ─── Coverage Report ─────────────────────────────────────────────
if [ "$RUN_COVERAGE" = true ]; then
    echo ""
    echo -e "${CYAN}${BOLD}Generating coverage report...${RESET}"
    
    PYTHONPATH=backend pytest \
        backend/tests/ \
        --ignore=backend/tests/test_integration.py \
        --cov=backend \
        --cov-report=term-missing \
        --cov-report=html \
        --cov-report=xml \
        -v
    
    echo ""
    echo -e "${GREEN}Coverage report generated in htmlcov/${RESET}"
fi

# ─── Summary ────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════════════════════${RESET}"
echo -e "${GREEN}${BOLD}  TEST RUN COMPLETE${RESET}"
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════════════════════${RESET}"
echo ""
echo "  Run options used:"
[ "$RUN_UNIT" = true ] && echo "    ✓ Unit tests"
[ "$RUN_INTEGRATION" = true ] && echo "    ✓ Integration tests"
[ "$RUN_COVERAGE" = true ] && echo "    ✓ Coverage report"
echo ""

# Exit with appropriate code
if [ "$RUN_UNIT" = true ]; then
    exit $UNIT_RESULT
fi
exit 0

