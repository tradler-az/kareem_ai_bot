"""
KAREEM AI — WebSocket Router
Real-time bi-directional communication for live PC control, voice, notifications.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Set
from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from pydantic import BaseModel

from core.brain import KareemBrain
from agents.memory_agent import MemoryAgent
from tools.pc_controller import PCController, PCAction, ActionType

logger = logging.getLogger(__name__)
router = APIRouter()

# ─── Connection Manager ────────────────────────────────────────

class ConnectionManager:
    """Manages all active WebSocket connections."""

    def __init__(self):
        # user_id → set of websocket connections
        self._connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self._connections:
            self._connections[user_id] = set()
        self._connections[user_id].add(websocket)
        logger.info(f"🔌 WebSocket connected: user={user_id} total={self.total_connections}")

    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self._connections:
            self._connections[user_id].discard(websocket)
            if not self._connections[user_id]:
                del self._connections[user_id]
        logger.info(f"🔌 WebSocket disconnected: user={user_id}")

    async def send_to_user(self, user_id: str, message: dict):
        """Send a message to all connections of a specific user."""
        if user_id not in self._connections:
            return
        dead = set()
        for ws in self._connections[user_id].copy():
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)
        self._connections[user_id] -= dead

    async def broadcast(self, message: dict):
        """Broadcast to all connected users."""
        for user_id in list(self._connections.keys()):
            await self.send_to_user(user_id, message)

    @property
    def total_connections(self) -> int:
        return sum(len(conns) for conns in self._connections.values())

    @property
    def connected_users(self) -> int:
        return len(self._connections)


manager = ConnectionManager()
brain = KareemBrain()
memory = MemoryAgent()
pc_controller = PCController()


# ─── WebSocket Endpoint ────────────────────────────────────────

@router.websocket("/connect")
async def websocket_endpoint(
    websocket: WebSocket,
    user_id: str = Query(...),
    session_id: str = Query(default=None),
):
    """
    Main WebSocket endpoint for Kareem real-time communication.

    Message types (client → server):
    - chat: {type: "chat", message: "...", session_id: "..."}
    - pc_action: {type: "pc_action", action: {...}}
    - pc_kill: {type: "pc_kill"}
    - ping: {type: "ping"}
    - subscribe: {type: "subscribe", channel: "notifications|pc|memory"}

    Message types (server → client):
    - token: {type: "token", content: "..."}
    - done: {type: "done", latency_ms: 123}
    - pc_status: {type: "pc_status", status: {...}}
    - notification: {type: "notification", title: "...", body: "..."}
    - error: {type: "error", message: "..."}
    - pong: {type: "pong"}
    """
    session_id = session_id or str(uuid4())
    await manager.connect(websocket, user_id)

    # Send welcome
    await websocket.send_json({
        "type": "connected",
        "session_id": session_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "features": ["chat", "pc_control", "voice", "notifications"],
    })

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = data.get("type", "")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "timestamp": datetime.now(timezone.utc).isoformat()})

            elif msg_type == "chat":
                await _handle_chat(websocket, data, user_id, session_id)

            elif msg_type == "pc_action":
                await _handle_pc_action(websocket, data, user_id)

            elif msg_type == "pc_kill":
                pc_controller.engage_kill_switch()
                await websocket.send_json({"type": "pc_status", "status": "kill_switch_engaged"})

            elif msg_type == "pc_screenshot":
                screenshot = await pc_controller.take_screenshot(encode_base64=True)
                await websocket.send_json({
                    "type": "screenshot",
                    "data": screenshot,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })

            elif msg_type == "memory_stats":
                stats = await memory.get_memory_stats(user_id)
                await websocket.send_json({"type": "memory_stats", "data": stats})

            elif msg_type == "subscribe":
                channel = data.get("channel", "")
                logger.info(f"User {user_id} subscribed to: {channel}")
                await websocket.send_json({"type": "subscribed", "channel": channel})

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {msg_type}",
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
        manager.disconnect(websocket, user_id)


async def _handle_chat(websocket: WebSocket, data: dict, user_id: str, session_id: str):
    """Handle a chat message via WebSocket with streaming response."""
    message = data.get("message", "").strip()
    if not message:
        return

    history = await memory.get_working_memory(session_id)
    full_response = ""

    import time
    start = time.time()

    try:
        async for token in brain.think(
            user_input=message,
            user_id=user_id,
            session_id=session_id,
            conversation_history=history,
            stream=True,
        ):
            full_response += token
            await websocket.send_json({"type": "token", "content": token})

        latency = int((time.time() - start) * 1000)
        await websocket.send_json({"type": "done", "latency_ms": latency})

        # Update memory
        await memory.append_to_working_memory(session_id, "user", message)
        await memory.append_to_working_memory(session_id, "assistant", full_response)

    except Exception as e:
        await websocket.send_json({"type": "error", "message": str(e)})


async def _handle_pc_action(websocket: WebSocket, data: dict, user_id: str):
    """Handle a PC control action request via WebSocket."""
    action_data = data.get("action", {})

    try:
        action_type = ActionType(action_data.get("type", ""))
    except ValueError:
        await websocket.send_json({
            "type": "pc_error",
            "message": f"Unknown action type: {action_data.get('type')}",
        })
        return

    action = PCAction(
        action_type=action_type,
        params=action_data.get("params", {}),
        description=action_data.get("description", ""),
        user_id=user_id,
    )

    result = await pc_controller.execute(action)
    await websocket.send_json({"type": "pc_result", "result": result})


# ─── Notification Sender (for background tasks) ────────────────

async def send_notification(user_id: str, title: str, body: str, priority: str = "normal"):
    """Send a notification to a specific user via WebSocket."""
    await manager.send_to_user(user_id, {
        "type": "notification",
        "title": title,
        "body": body,
        "priority": priority,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
