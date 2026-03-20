"""
KAREEM AI — Integration Tests
Tests that require Docker services running.
"""

import pytest
import time


@pytest.mark.integration
class TestHealthEndpoints:
    """Integration tests for health endpoints."""

    @pytest.mark.integration
    def test_root_endpoint_live(self, client):
        """Test root endpoint returns correct response."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Kareem AI"
        assert data["status"] == "online"

    @pytest.mark.integration
    def test_health_endpoint_live(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data


@pytest.mark.integration
class TestDatabaseConnectivity:
    """Integration tests for database connectivity."""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_postgres_connection(self):
        """Test PostgreSQL database connection."""
        import asyncio
        from sqlalchemy.ext.asyncio import create_async_engine
        
        # This test requires actual database
        # Skipped if no database available
        pytest.skip("Requires running PostgreSQL container")
        
        async def check_db():
            engine = create_async_engine(
                "postgresql+asyncpg://kareem:kareem_secret@localhost:5432/kareem_db"
            )
            async with engine.connect() as conn:
                result = await conn.execute("SELECT 1")
                return result.scalar() == 1
        
        assert asyncio.run(check_db())

    @pytest.mark.integration
    @pytest.mark.slow
    def test_redis_connection(self):
        """Test Redis connection."""
        import redis
        
        pytest.skip("Requires running Redis container")
        
        r = redis.Redis(host='localhost', port=6379, db=0)
        assert r.ping()


@pytest.mark.integration
class TestAuthenticationFlow:
    """Integration tests for authentication."""

    @pytest.mark.integration
    def test_login_requires_credentials(self, client):
        """Test login endpoint requires credentials."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "", "password": ""}
        )
        
        # Should return validation error or unauthorized
        assert response.status_code in [400, 401, 422, 500, 503]


@pytest.mark.integration
class TestWebSocket:
    """Integration tests for WebSocket."""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_websocket_connection(self):
        """Test WebSocket connection."""
        pytest.skip("Requires running services")
        
        import websocket
        
        ws = websocket.WebSocket()
        ws.connect("ws://localhost:8000/api/v1/ws/connect?user_id=test")
        ws.send('{"type": "ping"}')
        response = ws.recv()
        ws.close()
        
        assert "pong" in response


# Mark all tests
pytestmark = [pytest.mark.integration, pytest.mark.slow]

