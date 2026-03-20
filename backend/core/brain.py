"""
KAREEM AI — Cognitive Brain (Central Intelligence Orchestrator)
Manages reasoning, memory retrieval, tool selection, and response synthesis.
Inspired by human cognitive architecture: perception → working memory → reasoning → action.
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
# from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler  # Deprecated in langchain-core

from core.config import settings
from agents.memory_agent import MemoryAgent
from agents.tool_agent import ToolAgent
from agents.rag_agent import RAGAgent
from agents.emotion_agent import EmotionAgent
from ml.predictor import BehaviorPredictor

logger = logging.getLogger(__name__)


class CognitiveState(str, Enum):
    PERCEIVING   = "perceiving"    # processing input
    REMEMBERING  = "remembering"   # retrieving memories
    REASONING    = "reasoning"     # LLM thinking
    ACTING       = "acting"        # executing tools/actions
    SPEAKING     = "speaking"      # generating response
    LEARNING     = "learning"      # updating memory


@dataclass
class ThoughtContext:
    """The 'working memory' of a single cognitive cycle."""
    user_id: str
    session_id: str
    raw_input: str
    intent: Optional[str] = None
    emotion: Optional[str] = None
    emotion_confidence: float = 0.0
    relevant_memories: List[Dict] = field(default_factory=list)
    retrieved_knowledge: List[Dict] = field(default_factory=list)
    tools_needed: List[str] = field(default_factory=list)
    tool_results: List[Dict] = field(default_factory=list)
    reasoning_chain: List[str] = field(default_factory=list)
    final_response: Optional[str] = None
    state: CognitiveState = CognitiveState.PERCEIVING
    started_at: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class KareemBrain:
    """
    The central intelligence of Kareem AI.

    Implements a cognitive loop:
    1. Perceive — parse and understand input
    2. Remember — retrieve relevant episodic/semantic memories
    3. Reason — LLM inference with full context
    4. Act — execute tools if needed
    5. Speak — synthesize final response
    6. Learn — update memory with new information
    """

    SYSTEM_PROMPT = """You are Kareem — an advanced AI personal assistant with human-like cognition.

PERSONALITY:
- Intelligent, warm, and proactive — like a brilliant, trusted friend
- Precise when needed, conversational when appropriate
- Honest about uncertainty; never fabricates facts
- Remembers context from previous conversations
- Proactively suggests helpful actions

CAPABILITIES:
- Deep knowledge retrieval from personal knowledge base
- Full PC control (with user permission)
- Code writing, execution, and debugging  
- Real-time web search and research
- Predictive intelligence about user patterns
- Multi-step autonomous task execution
- File management, email, calendar

COGNITIVE APPROACH:
- Always reason step-by-step for complex problems
- Use available tools proactively when they'd help
- Acknowledge emotional context in responses
- Be concise but complete; match response length to question complexity

CURRENT USER CONTEXT:
{memory_context}

RETRIEVED KNOWLEDGE:
{knowledge_context}

EMOTIONAL STATE DETECTED: {emotion}

Current date/time: {datetime}"""

    def __init__(self):
        self.memory_agent = MemoryAgent()
        self.tool_agent = ToolAgent()
        self.rag_agent = RAGAgent()
        self.emotion_agent = EmotionAgent()
        self.predictor = BehaviorPredictor()

        # Initialize LLMs
        self._init_llms()
        logger.info("🧠 KareemBrain initialized")

    def _init_llms(self):
        """Initialize primary and fallback LLMs."""
        if settings.ANTHROPIC_API_KEY:
            self.primary_llm = ChatAnthropic(
                model=settings.PRIMARY_LLM,
                api_key=settings.ANTHROPIC_API_KEY,
                max_tokens=settings.LLM_MAX_TOKENS,
                temperature=settings.LLM_TEMPERATURE,
                streaming=True,
            )
        elif settings.OPENAI_API_KEY:
            self.primary_llm = ChatOpenAI(
                model=settings.PRIMARY_LLM if "gpt" in settings.PRIMARY_LLM else "gpt-4o",
                api_key=settings.OPENAI_API_KEY,
                max_tokens=settings.LLM_MAX_TOKENS,
                temperature=settings.LLM_TEMPERATURE,
                streaming=True,
            )
        else:
            raise ValueError("No LLM API key configured. Set ANTHROPIC_API_KEY or OPENAI_API_KEY.")

        self.fast_llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.OPENAI_API_KEY,
            max_tokens=512,
            temperature=0.3,
        ) if settings.OPENAI_API_KEY else self.primary_llm

    async def think(
        self,
        user_input: str,
        user_id: str,
        session_id: str,
        conversation_history: List[Dict] = None,
        stream: bool = True,
    ) -> AsyncIterator[str]:
        """
        Main cognitive loop — processes input and generates response.
        Yields response tokens as they stream.
        """
        ctx = ThoughtContext(
            user_id=user_id,
            session_id=session_id,
            raw_input=user_input,
        )

        try:
            # ── Phase 1: Perceive ──────────────────────────
            ctx.state = CognitiveState.PERCEIVING
            ctx.intent, ctx.emotion, ctx.emotion_confidence = await self._perceive(ctx)
            logger.info(f"👁 Intent: {ctx.intent} | Emotion: {ctx.emotion} ({ctx.emotion_confidence:.2f})")

            # ── Phase 2: Remember ──────────────────────────
            ctx.state = CognitiveState.REMEMBERING
            ctx.relevant_memories = await self.memory_agent.retrieve_episodic(
                user_id, user_input, top_k=5
            )
            ctx.retrieved_knowledge = await self.rag_agent.retrieve(
                user_input, user_id, top_k=settings.SEMANTIC_MEMORY_TOP_K
            )
            logger.info(f"💾 Memories: {len(ctx.relevant_memories)} | Knowledge: {len(ctx.retrieved_knowledge)}")

            # ── Phase 3: Determine Tools ────────────────────
            ctx.tools_needed = await self._plan_tools(ctx)

            # ── Phase 4: Act (Tool Execution) ───────────────
            if ctx.tools_needed:
                ctx.state = CognitiveState.ACTING
                ctx.tool_results = await self.tool_agent.execute_tools(
                    ctx.tools_needed, user_input, user_id
                )
                logger.info(f"🔧 Tools executed: {ctx.tools_needed}")

            # ── Phase 5: Reason & Speak ─────────────────────
            ctx.state = CognitiveState.REASONING
            full_response = ""
            async for token in self._generate_response(ctx, conversation_history or [], stream):
                full_response += token
                yield token

            ctx.final_response = full_response

            # ── Phase 6: Learn ──────────────────────────────
            ctx.state = CognitiveState.LEARNING
            asyncio.create_task(self._consolidate_memory(ctx))

        except Exception as e:
            logger.error(f"Cognitive error: {e}", exc_info=True)
            yield f"\n\n⚠️ I encountered an error: {str(e)}"

    async def _perceive(self, ctx: ThoughtContext):
        """Fast intent classification and emotion detection."""
        # Run in parallel
        intent_task = asyncio.create_task(self._classify_intent(ctx.raw_input))
        emotion_task = asyncio.create_task(self.emotion_agent.analyze(ctx.raw_input))
        intent, (emotion, conf) = await asyncio.gather(intent_task, emotion_task)
        return intent, emotion, conf

    async def _classify_intent(self, text: str) -> str:
        """Quick intent classification using fast LLM."""
        prompt = f"""Classify this user message into ONE intent category.
Categories: QUESTION | TASK | PC_CONTROL | CODE | SEARCH | CHAT | MEMORY | CREATIVE | ANALYSIS

Message: "{text}"

Respond with ONLY the category name."""
        try:
            result = await self.fast_llm.ainvoke([HumanMessage(content=prompt)])
            return result.content.strip().upper()
        except Exception:
            return "QUESTION"

    async def _plan_tools(self, ctx: ThoughtContext) -> List[str]:
        """Determine which tools are needed based on intent and content."""
        tools = []
        text_lower = ctx.raw_input.lower()

        intent_tool_map = {
            "PC_CONTROL": ["pc_controller"],
            "CODE": ["code_executor"],
            "SEARCH": ["web_search"],
            "TASK": ["task_manager"],
        }

        if ctx.intent in intent_tool_map:
            tools.extend(intent_tool_map[ctx.intent])

        # Keyword-based detection
        if any(kw in text_lower for kw in ["open ", "close ", "click ", "type ", "screenshot"]):
            if "pc_controller" not in tools:
                tools.append("pc_controller")

        if any(kw in text_lower for kw in ["search for", "look up", "find online", "latest", "current"]):
            if "web_search" not in tools:
                tools.append("web_search")

        if any(kw in text_lower for kw in ["run code", "execute", "calculate", "compute"]):
            if "code_executor" not in tools:
                tools.append("code_executor")

        if any(kw in text_lower for kw in ["weather", "time", "date"]):
            tools.append("system_info")

        return tools

    async def _generate_response(
        self,
        ctx: ThoughtContext,
        history: List[Dict],
        stream: bool,
    ) -> AsyncIterator[str]:
        """Build full message context and stream LLM response."""
        import datetime

        # Build system prompt
        memory_ctx = self._format_memories(ctx.relevant_memories)
        knowledge_ctx = self._format_knowledge(ctx.retrieved_knowledge)
        tool_ctx = self._format_tool_results(ctx.tool_results)

        system = self.SYSTEM_PROMPT.format(
            memory_context=memory_ctx or "No specific memories retrieved.",
            knowledge_context=knowledge_ctx or "No specific knowledge retrieved.",
            emotion=f"{ctx.emotion} (confidence: {ctx.emotion_confidence:.0%})" if ctx.emotion else "neutral",
            datetime=datetime.datetime.now().strftime("%A, %B %d %Y at %H:%M"),
        )

        if tool_ctx:
            system += f"\n\nTOOL RESULTS:\n{tool_ctx}"

        # Build message list
        messages = [SystemMessage(content=system)]
        for msg in history[-20:]:  # last 20 turns for context window management
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        messages.append(HumanMessage(content=ctx.raw_input))

        # Stream response
        if stream:
            async for chunk in self.primary_llm.astream(messages):
                if chunk.content:
                    yield chunk.content
        else:
            result = await self.primary_llm.ainvoke(messages)
            yield result.content

    def _format_memories(self, memories: List[Dict]) -> str:
        if not memories:
            return ""
        lines = ["Recent relevant memories:"]
        for m in memories[:5]:
            lines.append(f"  • [{m.get('timestamp', 'unknown')}] {m.get('summary', m.get('content', ''))[:200]}")
        return "\n".join(lines)

    def _format_knowledge(self, knowledge: List[Dict]) -> str:
        if not knowledge:
            return ""
        lines = ["Retrieved knowledge:"]
        for k in knowledge[:3]:
            lines.append(f"  • Source: {k.get('source', 'unknown')}")
            lines.append(f"    {k.get('content', '')[:300]}")
        return "\n".join(lines)

    def _format_tool_results(self, results: List[Dict]) -> str:
        if not results:
            return ""
        lines = []
        for r in results:
            lines.append(f"[{r.get('tool')}]: {json.dumps(r.get('result', {}), ensure_ascii=False)[:500]}")
        return "\n".join(lines)

    async def _consolidate_memory(self, ctx: ThoughtContext):
        """Background: save interaction to episodic memory."""
        try:
            await self.memory_agent.store_episodic(
                user_id=ctx.user_id,
                session_id=ctx.session_id,
                user_input=ctx.raw_input,
                assistant_response=ctx.final_response or "",
                intent=ctx.intent,
                emotion=ctx.emotion,
                metadata={
                    "tools_used": ctx.tools_needed,
                    "latency_ms": int((time.time() - ctx.started_at) * 1000),
                    "knowledge_retrieved": len(ctx.retrieved_knowledge),
                }
            )
        except Exception as e:
            logger.error(f"Memory consolidation error: {e}")
