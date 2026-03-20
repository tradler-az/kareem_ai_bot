"""
KAREEM AI — Memory Agent
Manages 4 memory types: Working, Episodic, Semantic, Procedural.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from core.config import settings

logger = logging.getLogger(__name__)


class MemoryAgent:
    """
    Human-inspired memory architecture:
    
    Working Memory  → Redis (fast, short-term, session-scoped)
    Episodic Memory → PostgreSQL (past interactions, timeline)
    Semantic Memory → Qdrant vector DB (knowledge, facts)
    Procedural      → JSON registry (learned skills/sequences)
    """

    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = await aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    # ────────────────────────────────────────────
    # WORKING MEMORY (Redis - session context)
    # ────────────────────────────────────────────

    async def get_working_memory(self, session_id: str) -> List[Dict]:
        """Get current conversation context from Redis."""
        redis = await self._get_redis()
        key = f"working:{session_id}"
        data = await redis.get(key)
        if data:
            return json.loads(data)
        return []

    async def update_working_memory(self, session_id: str, messages: List[Dict]):
        """Store conversation context, keep last 50 turns."""
        redis = await self._get_redis()
        key = f"working:{session_id}"
        trimmed = messages[-50:]
        await redis.setex(key, settings.WORKING_MEMORY_TTL, json.dumps(trimmed))

    async def append_to_working_memory(self, session_id: str, role: str, content: str):
        """Append a single message to working memory."""
        messages = await self.get_working_memory(session_id)
        messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        await self.update_working_memory(session_id, messages)

    async def clear_working_memory(self, session_id: str):
        redis = await self._get_redis()
        await redis.delete(f"working:{session_id}")

    # ────────────────────────────────────────────
    # EPISODIC MEMORY (PostgreSQL - past interactions)
    # ────────────────────────────────────────────

    async def store_episodic(
        self,
        user_id: str,
        session_id: str,
        user_input: str,
        assistant_response: str,
        intent: Optional[str] = None,
        emotion: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> str:
        """Store a new episodic memory (interaction record)."""
        # Generate a summary for efficient retrieval
        summary = self._generate_summary(user_input, assistant_response)

        memory_id = str(uuid4())
        query = text("""
            INSERT INTO episodic_memories
                (id, user_id, session_id, user_input, assistant_response,
                 summary, intent, emotion, metadata, created_at)
            VALUES
                (:id, :user_id, :session_id, :user_input, :assistant_response,
                 :summary, :intent, :emotion, :metadata::jsonb, NOW())
        """)

        try:
            from db.database import get_db_session
            async with get_db_session() as session:
                await session.execute(query, {
                    "id": memory_id,
                    "user_id": user_id,
                    "session_id": session_id,
                    "user_input": user_input[:2000],
                    "assistant_response": assistant_response[:4000],
                    "summary": summary,
                    "intent": intent,
                    "emotion": emotion,
                    "metadata": json.dumps(metadata or {}),
                })
                await session.commit()
            logger.debug(f"💾 Episodic memory stored: {memory_id}")
            return memory_id
        except Exception as e:
            logger.error(f"Failed to store episodic memory: {e}")
            return ""

    async def retrieve_episodic(
        self,
        user_id: str,
        query: str,
        top_k: int = 5,
        intent_filter: Optional[str] = None,
    ) -> List[Dict]:
        """Retrieve relevant episodic memories using text similarity."""
        try:
            from db.database import get_db_session
            filters = "WHERE user_id = :user_id"
            params: Dict[str, Any] = {"user_id": user_id, "query": f"%{query[:100]}%", "limit": top_k}

            if intent_filter:
                filters += " AND intent = :intent"
                params["intent"] = intent_filter

            sql = text(f"""
                SELECT id, summary, intent, emotion, created_at, metadata
                FROM episodic_memories
                {filters}
                AND (user_input ILIKE :query OR summary ILIKE :query)
                ORDER BY created_at DESC
                LIMIT :limit
            """)

            async with get_db_session() as session:
                result = await session.execute(sql, params)
                rows = result.fetchall()

            return [
                {
                    "id": row.id,
                    "summary": row.summary,
                    "intent": row.intent,
                    "emotion": row.emotion,
                    "timestamp": row.created_at.strftime("%Y-%m-%d %H:%M") if row.created_at else None,
                    "metadata": row.metadata or {},
                }
                for row in rows
            ]
        except Exception as e:
            logger.error(f"Failed to retrieve episodic memories: {e}")
            return []

    async def get_user_timeline(self, user_id: str, limit: int = 20) -> List[Dict]:
        """Get recent interaction timeline for a user."""
        try:
            from db.database import get_db_session
            sql = text("""
                SELECT id, summary, intent, emotion, created_at
                FROM episodic_memories
                WHERE user_id = :user_id
                ORDER BY created_at DESC
                LIMIT :limit
            """)
            async with get_db_session() as session:
                result = await session.execute(sql, {"user_id": user_id, "limit": limit})
                rows = result.fetchall()
            return [dict(row._mapping) for row in rows]
        except Exception as e:
            logger.error(f"Timeline retrieval error: {e}")
            return []

    # ────────────────────────────────────────────
    # PROCEDURAL MEMORY (Learned skills/sequences)
    # ────────────────────────────────────────────

    async def get_skill(self, skill_name: str) -> Optional[Dict]:
        """Retrieve a learned procedural skill."""
        redis = await self._get_redis()
        data = await redis.hget("procedures", skill_name)
        return json.loads(data) if data else None

    async def store_skill(self, skill_name: str, steps: List[str], description: str = ""):
        """Store a new procedural skill (sequence of actions)."""
        redis = await self._get_redis()
        skill = {
            "name": skill_name,
            "steps": steps,
            "description": description,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "use_count": 0,
        }
        await redis.hset("procedures", skill_name, json.dumps(skill))

    async def list_skills(self) -> List[Dict]:
        """List all learned procedural skills."""
        redis = await self._get_redis()
        all_skills = await redis.hgetall("procedures")
        return [json.loads(v) for v in all_skills.values()]

    # ────────────────────────────────────────────
    # USER PREFERENCES
    # ────────────────────────────────────────────

    async def get_user_preferences(self, user_id: str) -> Dict:
        """Get stored user preferences."""
        redis = await self._get_redis()
        data = await redis.get(f"prefs:{user_id}")
        if data:
            return json.loads(data)
        return {
            "name": None,
            "tone": "balanced",
            "language": "en",
            "voice_enabled": False,
            "pc_control_enabled": False,
            "notifications": True,
        }

    async def update_user_preferences(self, user_id: str, updates: Dict):
        """Update user preferences."""
        prefs = await self.get_user_preferences(user_id)
        prefs.update(updates)
        redis = await self._get_redis()
        await redis.set(f"prefs:{user_id}", json.dumps(prefs))

    # ────────────────────────────────────────────
    # MEMORY DELETION (GDPR)
    # ────────────────────────────────────────────

    async def delete_user_data(self, user_id: str):
        """Full GDPR erasure — delete all user data across all memory stores."""
        redis = await self._get_redis()

        # Clear Redis
        pattern = f"*:{user_id}*"
        async for key in redis.scan_iter(pattern):
            await redis.delete(key)
        await redis.delete(f"prefs:{user_id}")

        # Clear PostgreSQL
        try:
            from db.database import get_db_session
            async with get_db_session() as session:
                await session.execute(
                    text("DELETE FROM episodic_memories WHERE user_id = :uid"),
                    {"uid": user_id}
                )
                await session.execute(
                    text("DELETE FROM users WHERE id = :uid"),
                    {"uid": user_id}
                )
                await session.commit()
        except Exception as e:
            logger.error(f"DB deletion error: {e}")

        logger.info(f"🗑️ All data deleted for user {user_id} (GDPR erasure)")

    # ────────────────────────────────────────────
    # HELPERS
    # ────────────────────────────────────────────

    def _generate_summary(self, user_input: str, response: str) -> str:
        """Generate a short summary for efficient memory storage."""
        combined = f"User: {user_input[:150]} | Kareem: {response[:150]}"
        return combined[:300]

    async def get_memory_stats(self, user_id: str) -> Dict:
        """Get memory usage statistics for a user."""
        try:
            from db.database import get_db_session
            async with get_db_session() as session:
                result = await session.execute(
                    text("SELECT COUNT(*) FROM episodic_memories WHERE user_id = :uid"),
                    {"uid": user_id}
                )
                episodic_count = result.scalar()

            skills = await self.list_skills()
            return {
                "episodic_memories": episodic_count,
                "procedural_skills": len(skills),
                "memory_health": "good" if episodic_count < settings.EPISODIC_MEMORY_MAX else "near_limit",
            }
        except Exception:
            return {"episodic_memories": 0, "procedural_skills": 0, "memory_health": "unknown"}
