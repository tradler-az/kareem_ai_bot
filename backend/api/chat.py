"""
KAREEM AI — Chat API Router
Real-time streaming dialogue with full cognitive integration.
"""

import json
import logging
import time
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Path
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core.brain import KareemBrain
from agents.memory_agent import MemoryAgent
from security.auth import get_current_user, User

logger = logging.getLogger(__name__)
router = APIRouter()

# Singleton brain instance
_brain: Optional[KareemBrain] = None
_memory: Optional[MemoryAgent] = None


def get_brain() -> KareemBrain:
    global _brain
    if _brain is None:
        _brain = KareemBrain()
    return _brain


def get_memory() -> MemoryAgent:
    global _memory
    if _memory is None:
        _memory = MemoryAgent()
    return _memory


# ─── Schemas ──────────────────────────────────────

class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str = Field(..., min_length=1, max_length=32000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=32000)
    session_id: Optional[str] = None
    stream: bool = True
    include_metadata: bool = False


class ChatResponse(BaseModel):
    response: str
    session_id: str
    latency_ms: int
    tokens_used: Optional[int] = None
    intent: Optional[str] = None
    emotion: Optional[str] = None


# ─── Endpoints ────────────────────────────────────

@router.post("/message", summary="Send a message to Kareem")
async def chat_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    brain: KareemBrain = Depends(get_brain),
    memory: MemoryAgent = Depends(get_memory),
):
    """
    Send a message and receive a response.
    Supports both streaming (SSE) and non-streaming modes.
    """
    session_id = request.session_id or str(uuid4())
    start_time = time.perf_counter()

    # Retrieve conversation history
    history = await memory.get_working_memory(session_id)

    if request.stream:
        return StreamingResponse(
            _stream_response(
                brain=brain,
                memory=memory,
                message=request.message,
                user_id=current_user.id,
                session_id=session_id,
                history=history,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Access-Control-Allow-Origin": "*",
            }
        )
    else:
        # Non-streaming: collect full response
        full_response = ""
        async for token in brain.think(
            user_input=request.message,
            user_id=current_user.id,
            session_id=session_id,
            conversation_history=history,
            stream=False,
        ):
            full_response += token

        # Update working memory
        await memory.append_to_working_memory(session_id, "user", request.message)
        await memory.append_to_working_memory(session_id, "assistant", full_response)

        latency = int((time.perf_counter() - start_time) * 1000)
        return ChatResponse(
            response=full_response,
            session_id=session_id,
            latency_ms=latency,
        )


async def _stream_response(
    brain: KareemBrain,
    memory: MemoryAgent,
    message: str,
    user_id: str,
    session_id: str,
    history: list,
):
    """Generator for Server-Sent Events streaming."""
    full_response = ""
    start_time = time.perf_counter()

    # Send session_id as first event
    yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"

    try:
        async for token in brain.think(
            user_input=message,
            user_id=user_id,
            session_id=session_id,
            conversation_history=history,
            stream=True,
        ):
            full_response += token
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

    except Exception as e:
        logger.error(f"Streaming error: {e}")
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    finally:
        # Update working memory
        await memory.append_to_working_memory(session_id, "user", message)
        await memory.append_to_working_memory(session_id, "assistant", full_response)

        latency = int((time.perf_counter() - start_time) * 1000)
        yield f"data: {json.dumps({'type': 'done', 'latency_ms': latency})}\n\n"


@router.get("/history/{session_id}", summary="Get conversation history")
async def get_history(
    session_id: str = Path(..., description="Session ID"),
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    memory: MemoryAgent = Depends(get_memory),
):
    """Retrieve conversation history for a session."""
    history = await memory.get_working_memory(session_id)
    return {
        "session_id": session_id,
        "messages": history[-limit:],
        "count": len(history),
    }


@router.delete("/history/{session_id}", summary="Clear conversation history")
async def clear_history(
    session_id: str = Path(..., description="Session ID"),
    current_user: User = Depends(get_current_user),
    memory: MemoryAgent = Depends(get_memory),
):
    """Clear the working memory for a session."""
    await memory.clear_working_memory(session_id)
    return {"cleared": True, "session_id": session_id}


@router.get("/sessions", summary="List user's active sessions")
async def list_sessions(
    current_user: User = Depends(get_current_user),
    memory: MemoryAgent = Depends(get_memory),
):
    """Get recent interaction timeline."""
    timeline = await memory.get_user_timeline(current_user.id, limit=20)
    return {"sessions": timeline, "user_id": current_user.id}


@router.post("/feedback", summary="Submit response feedback")
async def submit_feedback(
    session_id: str = Path(..., description="Session ID"),
    message_idx: int = Path(..., description="Message index"),
    rating: int = Path(..., ge=1, le=5, description="Rating (1-5)"),
    comment: Optional[str] = None,
    current_user: User = Depends(get_current_user),
):
    """Submit feedback on a Kareem response for continuous improvement."""
    # TODO: Store feedback in PostgreSQL for RLHF fine-tuning
    logger.info(f"Feedback: session={session_id} idx={message_idx} rating={rating}")
    return {"recorded": True, "thank_you": "Your feedback helps Kareem improve!"}
