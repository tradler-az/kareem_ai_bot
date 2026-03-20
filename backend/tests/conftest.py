"""
KAREEM AI — Test Configuration & Fixtures
Pytest fixtures, mocks, and test setup for unit and integration tests.
"""

import asyncio
import os
import sys
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Add backend to path - use correct path resolution
import os

# Get the backend directory (parent of tests directory)
backend_path = os.path.dirname(os.path.abspath(__file__))
# backend_path is .../kareem/backend/tests, so go up one level
backend_dir = os.path.dirname(backend_path)
sys.path.insert(0, backend_dir)


# ═══════════════════════════════════════════════════════════════════
# Pytest Configuration
# ═══════════════════════════════════════════════════════════════════

def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no external dependencies)")
    config.addinivalue_line("markers", "integration: Integration tests (require Docker/services)")
    config.addinivalue_line("markers", "slow: Slow tests (may take >10 seconds)")
    config.addinivalue_line("markers", "api: API endpoint tests")
    config.addinivalue_line("markers", "security: Security-related tests")
    config.addinivalue_line("markers", "agents: Agent tests")


# ═══════════════════════════════════════════════════════════════════
# Environment Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    import asyncio
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ═══════════════════════════════════════════════════════════════════
# Mock Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def mock_db_session():
    """Mock database session."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    return session


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    redis = AsyncMock()
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock(return_value=True)
    redis.delete = AsyncMock(return_value=1)
    redis.exists = AsyncMock(return_value=False)
    redis.expire = AsyncMock(return_value=True)
    return redis


@pytest.fixture
def mock_qdrant():
    """Mock Qdrant client."""
    qdrant = MagicMock()
    qdrant.search = MagicMock(return_value=[])
    qdrant.insert = MagicMock(return_value=True)
    qdrant.delete = MagicMock(return_value=True)
    return qdrant


@pytest.fixture
def mock_llm_response():
    """Mock LLM response."""
    return "This is a test response from the LLM."


@pytest.fixture
def mock_stream_response():
    """Mock streaming LLM response."""
    async def generator():
        words = ["Hello", " ", "this", " ", "is", " ", "a", " ", "test", "."]
        for word in words:
            yield word
    return generator()


# ═══════════════════════════════════════════════════════════════════
# User Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def test_user():
    """Test user data."""
    return {
        "id": "test-user-id-12345",
        "email": "test@example.com",
        "username": "testuser",
        "role": "user",
        "is_active": True,
        "is_verified": False,
    }


@pytest.fixture
def test_admin_user():
    """Test admin user data."""
    return {
        "id": "test-admin-id-12345",
        "email": "admin@example.com",
        "username": "admin",
        "role": "admin",
        "is_active": True,
        "is_verified": True,
    }


@pytest.fixture
def test_user_obj(test_user):
    """Test User object."""
    from security.auth import User, UserRole
    return User(
        id=test_user["id"],
        email=test_user["email"],
        username=test_user["username"],
        role=UserRole.USER,
        is_active=test_user["is_active"],
        is_verified=test_user["is_verified"],
    )


@pytest.fixture
def test_admin_obj(test_admin_user):
    """Test admin User object."""
    from security.auth import User, UserRole
    return User(
        id=test_admin_user["id"],
        email=test_admin_user["email"],
        username=test_admin_user["username"],
        role=UserRole.ADMIN,
        is_active=test_admin_user["is_active"],
        is_verified=test_admin_user["is_verified"],
    )


# ═══════════════════════════════════════════════════════════════════
# Authentication Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def test_access_token(test_user_obj):
    """Generate a valid test access token."""
    from security.auth import create_access_token
    return create_access_token(test_user_obj)


@pytest.fixture
def test_refresh_token(test_user):
    """Generate a valid test refresh token."""
    from security.auth import create_refresh_token
    return create_refresh_token(test_user["id"])


@pytest.fixture
def auth_headers(test_access_token):
    """Authorization headers for API requests."""
    return {"Authorization": f"Bearer {test_access_token}"}


@pytest.fixture
def admin_headers(test_admin_obj):
    """Admin authorization headers."""
    from security.auth import create_access_token
    token = create_access_token(test_admin_obj)
    return {"Authorization": f"Bearer {token}"}


# ═══════════════════════════════════════════════════════════════════
# API Client Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    # Import app from main
    from main import app
    
    with patch("core.config.settings") as mock_settings:
        # Mock settings
        mock_settings.SECRET_KEY = "test-secret-key-for-testing-only"
        mock_settings.ALLOWED_ORIGINS = ["http://localhost:3000"]
        mock_settings.DEBUG = True
        mock_settings.ACCESS_TOKEN_EXPIRE_MINUTES = 15
        mock_settings.JWT_ALGORITHM = "HS256"
        
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client


@pytest.fixture
def api_client():
    """Create an API client with mocked dependencies."""
    from fastapi.testclient import TestClient
    
    with patch("api.chat.get_brain") as mock_brain, \
         patch("api.chat.get_memory") as mock_memory:
        
        # Mock brain
        mock_brain_instance = MagicMock()
        mock_brain_instance.think = AsyncMock(return_value=iter(["Test response"]))
        mock_brain.return_value = mock_brain_instance
        
        # Mock memory
        mock_memory_instance = MagicMock()
        mock_memory_instance.get_working_memory = AsyncMock(return_value=[])
        mock_memory_instance.append_to_working_memory = AsyncMock()
        mock_memory.return_value = mock_memory_instance
        
        from main import app
        with TestClient(app) as test_client:
            yield test_client


# ═══════════════════════════════════════════════════════════════════
# Database Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
async def test_db_session():
    """Create a test database session."""
    # This would use a test database in integration tests
    # For unit tests, we use mocks
    pass


# ═══════════════════════════════════════════════════════════════════
# Helper Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def sample_chat_message():
    """Sample chat message for testing."""
    return {
        "message": "Hello, how are you?",
        "session_id": "test-session-123",
        "stream": False,
    }


@pytest.fixture
def sample_chat_message_streaming():
    """Sample streaming chat message."""
    return {
        "message": "Tell me a story",
        "session_id": "test-session-456",
        "stream": True,
    }


@pytest.fixture
def sample_user_input():
    """Sample user input for agent testing."""
    return {
        "user_id": "test-user-123",
        "session_id": "test-session-123",
        "message": "What's the weather like today?",
    }


# ═══════════════════════════════════════════════════════════════════
# Patch Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def patch_redis():
    """Patch Redis for tests."""
    with patch("db.database.redis") as mock:
        mock.get = AsyncMock(return_value=None)
        mock.set = AsyncMock(return_value=True)
        mock.delete = AsyncMock(return_value=1)
        yield mock


@pytest.fixture
def patch_postgres():
    """Patch PostgreSQL for tests."""
    with patch("db.database.engine") as mock_engine, \
         patch("db.database.SessionLocal") as mock_session:
        mock_engine.begin = AsyncMock()
        mock_session.return_value.__aenter__ = AsyncMock()
        mock_session.return_value.__aexit__ = AsyncMock()
        yield mock_engine


@pytest.fixture
def patch_llm():
    """Patch LLM calls for tests."""
    with patch("core.brain.KareemBrain._call_llm") as mock_llm:
        mock_llm.return_value = AsyncMock(return_value="Test response")
        yield mock_llm


# ═══════════════════════════════════════════════════════════════════
# Test Data
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def valid_password():
    """A valid password for testing."""
    return "SecurePass123!"


@pytest.fixture
def weak_password():
    """A weak password for testing."""
    return "weak"


@pytest.fixture
def invalid_email():
    """An invalid email for testing."""
    return "not-an-email"


@pytest.fixture
def sample_pii_text():
    """Text containing PII for testing."""
    return """
    My name is John Doe and my email is john.doe@example.com.
    My phone number is 555-123-4567 and my SSN is 123-45-6789.
    My credit card is 4532-1234-5678-9012 and IP is 192.168.1.1.
    """


@pytest.fixture
def sample_document():
    """Sample document for RAG testing."""
    return {
        "title": "Test Document",
        "content": "This is a test document with some content.",
        "source": "test.txt",
        "doc_type": "text",
    }


# ═══════════════════════════════════════════════════════════════════
# Cleanup Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton instances between tests."""
    # Store original values
    import sys
    
    # Remove cached modules to avoid import issues
    modules_to_remove = [
        'api.chat', 'api.memory', 'api.tools', 'api.rag',
        'core.brain', 'agents.memory_agent', 'agents.rag_agent',
        'agents.tool_agent', 'agents.emotion_agent'
    ]
    
    # Store originals if they exist
    originals = {}
    for mod in modules_to_remove:
        if mod in sys.modules:
            originals[mod] = sys.modules.pop(mod)
    
    yield
    
    # Restore modules
    sys.modules.update(originals)

