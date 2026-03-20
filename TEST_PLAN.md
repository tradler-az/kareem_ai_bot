# ═══════════════════════════════════════════════════════════════════
# KAREEM AI — Test & Safe Run Procedure
# ═══════════════════════════════════════════════════════════════════

## Information Gathered

### Project Structure
- **Framework**: FastAPI with Uvicorn
- **Database**: PostgreSQL + Redis + Qdrant + Neo4j + MinIO
- **Authentication**: JWT with bcrypt password hashing
- **Architecture**: Multi-agent cognitive system (Brain, Memory, RAG, Tool, Emotion agents)
- **Deployment**: Docker Compose orchestration

### Key Components to Test
1. **Core Config** (`backend/core/config.py`) - Settings validation
2. **Security/Auth** (`backend/security/auth.py`) - Password hashing, JWT, PII detection
3. **API Endpoints** - Chat, Memory, Auth, RAG, Tools, PC Control
4. **Agents** - Memory, RAG, Tool, Emotion agents
5. **Database** - PostgreSQL connectivity, Redis sessions

### Current State
- No existing test suite
- No `.env` file (needs creation)
- Docker Compose references frontend (not in repo - needs adjustment)
- Tests directory doesn't exist

---

## Plan

### Phase 1: Test Infrastructure Setup
- [ ] Create `backend/tests/` directory structure
- [ ] Create `pytest.ini` configuration
- [ ] Create `backend/tests/conftest.py` with fixtures and mocks
- [ ] Create `backend/tests/__init__.py`

### Phase 2: Unit Tests - Core Modules
- [ ] Test `backend/core/config.py` - Settings validation, env loading
- [ ] Test `backend/security/auth.py`:
  - Password hashing/verification
  - Password strength validation
  - JWT token creation/validation
  - PII detection and redaction
  - Rate limiter

### Phase 3: Unit Tests - API Endpoints
- [ ] Test `backend/api/chat.py` - Chat message handling, streaming
- [ ] Test `backend/api/auth.py` - Registration, login (mocked)
- [ ] Test `backend/api/memory.py` - Memory operations
- [ ] Test `backend/api/tools.py` - Tool execution
- [ ] Test `backend/api/rag.py` - RAG operations

### Phase 4: Unit Tests - Agents
- [ ] Test `backend/agents/memory_agent.py` - Memory operations
- [ ] Test `backend/agents/emotion_agent.py` - Emotion detection
- [ ] Test `backend/agents/tool_agent.py` - Tool selection/execution
- [ ] Test `backend/agents/rag_agent.py` - Retrieval augmentation

### Phase 5: Integration Tests
- [ ] Test health endpoints (`/health`, `/`)
- [ ] Test database connectivity (with test containers)
- [ ] Test authentication flow (with test DB)
- [ ] Test WebSocket connection

### Phase 6: Safe Run Procedure
- [ ] Create `.env.test` template for testing
- [ ] Create `test_docker-compose.yml` for isolated testing
- [ ] Create `run_tests.sh` script
- [ ] Create `safe_run.sh` script for production-like testing
- [ ] Create `TESTING.md` documentation

---

## Dependent Files to be Created/Modified

### New Files to Create:
1. `backend/tests/__init__.py`
2. `backend/tests/conftest.py`
3. `backend/tests/test_config.py`
4. `backend/tests/test_security.py`
5. `backend/tests/test_api_chat.py`
6. `backend/tests/test_api_auth.py`
7. `backend/tests/test_api_memory.py`
8. `backend/tests/test_agents.py`
9. `backend/tests/test_integration.py`
10. `pytest.ini`
11. `.env.test`
12. `docker/test_docker-compose.yml`
13. `scripts/run_tests.sh`
14. `scripts/safe_run.sh`
15. `TESTING.md`

### Existing Files to Modify:
- None required for initial test setup

---

## Follow-up Steps

1. **Install test dependencies**:
   ```bash
   pip install pytest pytest-asyncio httpx pytest-cov
   ```

2. **Run unit tests** (no Docker required):
   ```bash
   pytest backend/tests/ -v --ignore=backend/tests/test_integration.py
   ```

3. **Run integration tests** (requires Docker):
   ```bash
   docker-compose -f docker/test_docker-compose.yml up -d
   pytest backend/tests/test_integration.py -v
   ```

4. **Safe production run**:
   ```bash
   ./scripts/safe_run.sh
   ```

---

## Test Coverage Targets

| Module | Target Coverage |
|--------|----------------|
| Core Config | 90%+ |
| Security/Auth | 85%+ |
| API Endpoints | 70%+ |
| Agents | 60%+ |
| Overall | 70%+ |

