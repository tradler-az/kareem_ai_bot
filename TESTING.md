# KAREEM AI — Testing Guide

This document describes how to run tests for the Kareem AI application.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Test Structure](#test-structure)
- [Running Tests](#running-tests)
- [Test Configuration](#test-configuration)
- [Writing Tests](#writing-tests)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Running tests |
| Docker | 24.0+ | Integration tests |
| Docker Compose | 2.20+ | Test services |

### Python Dependencies

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov httpx
```

---

## Quick Start

### Run Unit Tests Only

```bash
# Using the test runner script
./scripts/run_tests.sh --unit-only

# Or directly with pytest
cd backend
pytest tests/ -v -m unit
```

### Run All Tests

```bash
./scripts/run_tests.sh --all
```

### Run Tests with Coverage

```bash
./scripts/run_tests.sh --coverage
```

---

## Test Structure

```
backend/tests/
├── __init__.py           # Package marker
├── conftest.py           # Pytest fixtures and configuration
├── test_config.py        # Configuration tests
├── test_security.py      # Security/Auth tests
├── test_api_chat.py      # Chat API tests
├── test_agents.py        # Agent tests
└── test_integration.py   # Integration tests (require Docker)
```

### Test Categories

| Category | Marker | Description |
|----------|--------|-------------|
| Unit | `unit` | Fast tests, no external dependencies |
| Integration | `integration` | Require Docker services |
| API | `api` | API endpoint tests |
| Security | `security` | Security-related tests |
| Agents | `agents` | Agent module tests |
| Slow | `slow` | Tests that take >10 seconds |

---

## Running Tests

### Run Only Unit Tests

```bash
pytest backend/tests/ -m unit -v
```

### Run Only Security Tests

```bash
pytest backend/tests/ -m security -v
```

### Run Specific Test File

```bash
pytest backend/tests/test_security.py -v
```

### Run Specific Test

```bash
pytest backend/tests/test_security.py::TestPasswordHashing::test_hash_password -v
```

### Run with Coverage Report

```bash
pytest backend/tests/ --cov=backend --cov-report=html
```

### Run Integration Tests (Requires Docker)

```bash
# First start test services
cd docker
docker-compose -f test_docker-compose.yml up -d

# Run integration tests
pytest backend/tests/test_integration.py -v

# Clean up
docker-compose -f test_docker-compose.yml down
```

---

## Test Configuration

### Environment Variables

Tests use the following environment variables (set automatically by fixtures):

```bash
SECRET_KEY=test-secret-key-for-testing-purposes-must-be-at-least-64-chars-long
ANTHROPIC_API_KEY=test-anthropic-key
OPENAI_API_KEY=test-openai-key
POSTGRES_URL=postgresql+asyncpg://kareem:kareem_test@localhost:5432/kareem_test_db
REDIS_URL=redis://localhost:6379/1
QDRANT_URL=http://localhost:6333
```

### Using .env.test

Copy the test environment file:

```bash
cp .env.test .env
```

### pytest.ini Configuration

Key settings in `pytest.ini`:

```ini
[pytest]
testpaths = backend/tests
asyncio_mode = auto
addopts = -v --strict-markers --tb=short
markers =
    unit: Unit tests (fast)
    integration: Integration tests
    slow: Slow tests
    api: API tests
    security: Security tests
    agents: Agent tests
```

---

## Writing Tests

### Test File Template

```python
"""
Module description.
"""

import pytest
from unittest.mock import patch, MagicMock

# Import modules to test
from my_module import MyClass


class TestMyClass:
    """Test suite for MyClass."""

    @pytest.mark.unit
    def test_something(self):
        """Test description."""
        # Arrange
        obj = MyClass()
        
        # Act
        result = obj.do_something()
        
        # Assert
        assert result == expected_value

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_async_method(self):
        """Test async method."""
        agent = MyClass()
        result = await agent.async_method()
        
        assert result is not None
```

### Using Fixtures

```python
def test_with_fixtures(test_user, auth_headers, client):
    """Example test using fixtures."""
    response = client.get(
        "/api/v1/endpoint",
        headers=auth_headers
    )
    
    assert response.status_code == 200
```

### Mocking External Dependencies

```python
def test_with_mocks():
    """Example test with mocks."""
    with patch("module.function_to_mock") as mock_func:
        mock_func.return_value = "mocked_value"
        
        # Test code that calls module.function_to_mock()
        result = my_code()
        
        assert result == "mocked_value"
```

---

## Test Fixtures

### Available Fixtures

| Fixture | Description |
|---------|-------------|
| `client` | FastAPI TestClient |
| `test_user` | Test user dictionary |
| `test_admin_user` | Admin user dictionary |
| `test_user_obj` | User object |
| `test_access_token` | Valid JWT access token |
| `auth_headers` | Authorization headers |
| `mock_db_session` | Mocked database session |
| `mock_redis` | Mocked Redis client |
| `sample_chat_message` | Sample chat request |

---

## Troubleshooting

### Import Errors

If you encounter import errors, ensure `PYTHONPATH` is set:

```bash
export PYTHONPATH=backend
pytest backend/tests/ -v
```

### Async Tests Not Running

Ensure pytest-asyncio is installed and configured:

```bash
pip install pytest-asyncio
```

Add to conftest.py:
```python
@pytest.fixture(scope="session")
def event_loop():
    import asyncio
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
```

### Database Connection Errors

Integration tests require Docker. For unit tests, mocks are used automatically.

### Port Already in Use

If ports are in use, stop other instances:

```bash
# Find process using port
lsof -i :8000

# Kill process
kill <PID>
```

---

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install pytest pytest-asyncio pytest-cov httpx
          pip install -r backend/requirements.txt
      
      - name: Run unit tests
        run: pytest backend/tests/ -v -m unit --cov=backend
      
      - name: Run integration tests
        run: |
          docker-compose -f docker/test_docker-compose.yml up -d
          sleep 10
          pytest backend/tests/test_integration.py -v
          docker-compose -f docker/test_docker-compose.yml down
```

---

## Best Practices

1. **Use descriptive test names**: Test names should describe what is being tested
2. **Follow AAA pattern**: Arrange, Act, Assert
3. **Keep tests independent**: Each test should run independently
4. **Mock external dependencies**: Don't rely on external services for unit tests
5. **Test edge cases**: Include tests for error conditions and edge cases
6. **Maintain test coverage**: Aim for >70% coverage on core modules

---

## Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [pytest-asyncio Documentation](https://pytest-asyncio.readthedocs.io/)
- [FastAPI Testing Documentation](https://fastapi.tiangolo.com/tutorial/testing/)

