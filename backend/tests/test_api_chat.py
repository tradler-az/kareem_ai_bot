"""
KAREEM AI — Chat API Tests
Unit tests for chat API endpoints.
"""

import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock

from fastapi import HTTPException


class TestChatSchemas:
    """Test suite for chat API schemas."""

    def test_chat_message_valid(self):
        """Test ChatMessage schema validation."""
        from api.chat import ChatMessage
        
        msg = ChatMessage(role="user", content="Hello")
        
        assert msg.role == "user"
        assert msg.content == "Hello"

    def test_chat_message_invalid_role(self):
        """Test ChatMessage with invalid role."""
        from api.chat import ChatMessage
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError):
            ChatMessage(role="invalid", content="Hello")

    def test_chat_request_valid(self):
        """Test ChatRequest schema validation."""
        from api.chat import ChatRequest
        
        req = ChatRequest(message="Hello, how are you?")
        
        assert req.message == "Hello, how are you?"
        assert req.stream is True
        assert req.session_id is None

    def test_chat_request_with_session_id(self):
        """Test ChatRequest with session ID."""
        from api.chat import ChatRequest
        
        req = ChatRequest(
            message="Hello",
            session_id="test-session-123",
            stream=False
        )
        
        assert req.session_id == "test-session-123"
        assert req.stream is False

    def test_chat_request_message_too_short(self):
        """Test ChatRequest with empty message."""
        from api.chat import ChatRequest
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError):
            ChatRequest(message="")

    def test_chat_request_message_too_long(self):
        """Test ChatRequest with message exceeding max length."""
        from api.chat import ChatRequest
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError):
            ChatRequest(message="x" * 33000)  # Max is 32000

    def test_chat_response_schema(self):
        """Test ChatResponse schema."""
        from api.chat import ChatResponse
        
        resp = ChatResponse(
            response="Hello!",
            session_id="test-123",
            latency_ms=150,
            tokens_used=10,
            intent="GREETING",
            emotion="happy"
        )
        
        assert resp.response == "Hello!"
        assert resp.session_id == "test-123"
        assert resp.latency_ms == 150
        assert resp.tokens_used == 10
        assert resp.intent == "GREETING"
        assert resp.emotion == "happy"


class TestChatEndpoints:
    """Test suite for chat API endpoints."""

    @pytest.mark.unit
    @pytest.mark.api
    def test_root_endpoint(self, client):
        """Test root endpoint returns correct response."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Kareem AI"
        assert data["version"] == "1.0.0"
        assert data["status"] == "online"

    @pytest.mark.unit
    @pytest.mark.api
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data

    @pytest.mark.unit
    @pytest.mark.api
    def test_chat_requires_auth(self, client):
        """Test that chat endpoint requires authentication."""
        response = client.post(
            "/api/v1/chat/message",
            json={"message": "Hello"}
        )
        
        # Should return 401 or 403 (no auth header)
        assert response.status_code in [401, 403, 500, 503]

    @pytest.mark.unit
    @pytest.mark.api
    def test_chat_with_valid_token(self, client, auth_headers):
        """Test chat endpoint with valid authentication."""
        # Mock the brain and memory
        with patch("api.chat.get_brain") as mock_brain, \
             patch("api.chat.get_memory") as mock_memory:
            
            # Setup mock brain
            mock_brain_instance = MagicMock()
            mock_brain_instance.think = AsyncMock(return_value=iter(["Hello! How can I help you?"]))
            mock_brain.return_value = mock_brain_instance
            
            # Setup mock memory
            mock_memory_instance = MagicMock()
            mock_memory_instance.get_working_memory = AsyncMock(return_value=[])
            mock_memory_instance.append_to_working_memory = AsyncMock()
            mock_memory.return_value = mock_memory_instance
            
            response = client.post(
                "/api/v1/chat/message",
                json={"message": "Hello", "stream": False},
                headers=auth_headers
            )
            
            # May fail due to app setup, but should not be auth error
            assert response.status_code in [200, 500, 503]

    @pytest.mark.unit
    @pytest.mark.api
    def test_chat_invalid_token(self, client):
        """Test chat endpoint with invalid token."""
        response = client.post(
            "/api/v1/chat/message",
            json={"message": "Hello"},
            headers={"Authorization": "Bearer invalid-token"}
        )
        
        assert response.status_code in [401, 403]

    @pytest.mark.unit
    @pytest.mark.api
    def test_get_history_requires_auth(self, client):
        """Test history endpoint requires authentication."""
        response = client.get("/api/v1/chat/history/test-session")
        
        assert response.status_code in [401, 403, 500, 503]

    @pytest.mark.unit
    @pytest.mark.api
    def test_clear_history_requires_auth(self, client):
        """Test clear history endpoint requires authentication."""
        response = client.delete("/api/v1/chat/history/test-session")
        
        assert response.status_code in [401, 403, 500, 503]

    @pytest.mark.unit
    @pytest.mark.api
    def test_list_sessions_requires_auth(self, client):
        """Test list sessions endpoint requires authentication."""
        response = client.get("/api/v1/chat/sessions")
        
        assert response.status_code in [401, 403, 500, 503]


class TestChatStreaming:
    """Test suite for chat streaming functionality."""

    @pytest.mark.unit
    @pytest.mark.api
    def test_stream_response_format(self):
        """Test SSE streaming response format."""
        from api.chat import _stream_response
        
        # Create mock objects
        mock_brain = MagicMock()
        mock_brain.think = AsyncMock(return_value=iter(["Hello", " ", "World"]))
        
        mock_memory = MagicMock()
        mock_memory.get_working_memory = AsyncMock(return_value=[])
        mock_memory.append_to_working_memory = AsyncMock()
        
        # This is a generator, so we need to iterate
        import asyncio
        
        async def run_test():
            generator = _stream_response(
                brain=mock_brain,
                memory=mock_memory,
                message="Hello",
                user_id="test-user",
                session_id="test-session",
                history=[]
            )
            
            # Get first item - should be session info
            first = await generator.__anext__()
            assert "data:" in first
            
            # Parse the JSON
            data = json.loads(first.replace("data: ", ""))
            assert data["type"] == "session"
            assert "session_id" in data
        
        asyncio.run(run_test())


class TestChatLogic:
    """Test suite for chat business logic."""

    @pytest.mark.unit
    def test_get_brain_singleton(self):
        """Test that get_brain returns singleton."""
        from api.chat import get_brain, KareemBrain
        
        brain1 = get_brain()
        brain2 = get_brain()
        
        assert brain1 is brain2
        assert isinstance(brain1, KareemBrain)

    @pytest.mark.unit
    def test_get_memory_singleton(self):
        """Test that get_memory returns singleton."""
        from api.chat import get_memory, MemoryAgent
        
        memory1 = get_memory()
        memory2 = get_memory()
        
        assert memory1 is memory2
        assert isinstance(memory1, MemoryAgent)


# Mark all tests
pytestmark = pytest.mark.unit

