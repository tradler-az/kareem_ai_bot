# Kareem AI — Advanced AI Personal Assistant

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.0.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Python-3.11+-yellow.svg" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115-red.svg" alt="FastAPI">
</p>

<p align="center">
  <strong>Think • Learn • Act</strong><br>
  An advanced AI personal assistant with human-like cognition, PC control, and a multi-tier memory architecture.
</p>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Quick Start](#quick-start)
  - [Configuration](#configuration)
- [Environment Variables Reference](#environment-variables-reference)
- [API Documentation](#api-documentation)
  - [REST API](#rest-api)
  - [WebSocket API](#websocket-api)
  - [Authentication](#authentication)
- [System Components](#system-components)
  - [Cognitive Brain](#cognitive-brain)
  - [Memory System](#memory-system)
  - [RAG Agent](#rag-agent)
  - [Tool Agent](#tool-agent)
  - [Emotion Agent](#emotion-agent)
  - [PC Control](#pc-control)
  - [ML Predictor](#ml-predictor)
- [Database Schema](#database-schema)
- [Security](#security)
  - [Authentication & Authorization](#authentication--authorization)
  - [PC Control Safety](#pc-control-safety)
  - [Data Protection](#data-protection)
- [Development](#development)
- [Deployment](#deployment)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Overview

Kareem AI is an advanced AI personal assistant designed to think, learn, and act like a human assistant. It combines large language models (LLM) with a sophisticated cognitive architecture that includes:

- **Multi-tier Memory System**: Working, episodic, semantic, and procedural memory
- **Hybrid Retrieval**: Combining vector search with traditional keyword search
- **Tool Execution**: Safe, sandboxed execution of various tools
- **Emotion Detection**: Real-time emotional context awareness
- **PC Control**: Desktop automation capabilities
- **Behavioral Learning**: ML-powered prediction and proactive suggestions

---

## Features

### Core Features

| Feature | Description |
|---------|-------------|
| **Conversational AI** | Natural language dialogue with streaming responses |
| **Memory & Learning** | Remembers past conversations and learns from interactions |
| **Knowledge RAG** | Retrieval-augmented generation from personal knowledge base |
| **Tool Execution** | Execute code, search the web, manage tasks, and more |
| **Emotion Awareness** | Detects user emotion and adapts response style |
| **PC Control** | Control desktop applications (with user permission) |
| **Multi-modal Support** | Voice input/output, file processing, vision capabilities |
| **Behavioral Prediction** | ML-powered next-action prediction and proactive suggestions |

### API Endpoints

| Endpoint | Description |
|----------|-------------|
| `/api/v1/auth` | Authentication (JWT, MFA, API Keys) |
| `/api/v1/chat` | Real-time streaming dialogue |
| `/api/v1/memory` | Memory management |
| `/api/v1/tools` | Tool execution |
| `/api/v1/rag` | Knowledge ingestion & retrieval |
| `/api/v1/pc` | PC control |
| `/api/v1/ml` | ML predictions |
| `/api/v1/ws` | WebSocket real-time communication |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        KAREEM AI                                │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │  Frontend   │  │  WebSocket  │  │   REST API  │            │
│  │   (React)   │  │   Server    │  │  (FastAPI)  │            │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘            │
│         │                 │                 │                    │
│         └─────────────────┼─────────────────┘                    │
│                           │                                      │
│                    ┌──────▼──────┐                              │
│                    │ Kareem Brain │ ◄── Cognitive Orchestrator │
│                    └──────┬──────┘                              │
│                           │                                      │
│  ┌────────────────────────┼────────────────────────────────┐  │
│  │                    AGENTS                                  │  │
│  ├──────────────┬──────────────┬──────────────┬────────────┤  │
│  │  Memory Agent │  RAG Agent   │  Tool Agent  │ Emotion    │  │
│  │               │              │              │ Agent      │  │
│  └───────┬───────┴──────┬───────┴──────┬───────┴─────┬────┘  │
│          │              │              │             │        │
│  ┌───────▼───────┬───────▼──────┬───────▼──────┬─────▼─────┐  │
│  │   PostgreSQL  │    Redis     │   Qdrant     │   Neo4j   │  │
│  │  (Episodes)  │  (Working)   │   (Vectors)  │ (Graph)   │  │
│  └──────────────┴──────────────┴──────────────┴───────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              EXTERNAL SERVICES                           │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │Claude/   │ │  OpenAI  │ │ ElevenLabs│ │  MinIO   │  │   │
│  │  │Anthropic │ │  Embed.  │ │   (TTS)   │ │(Storage) │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Cognitive Loop

```
┌─────────────┐
│  PERCEIVE   │ ← Parse input, detect intent & emotion
└──────┬──────┘
       ▼
┌─────────────┐
│  REMEMBER   │ ← Retrieve episodic memories & semantic knowledge
└──────┬──────┘
       ▼
┌─────────────┐
│   REASON    │ ← LLM inference with full context
└──────┬──────┘
       ▼
┌─────────────┐
│     ACT     │ ← Execute tools if needed
└──────┬──────┘
       ▼
┌─────────────┐
│   SPEAK     │ ← Generate & stream response
└──────┬──────┘
       ▼
┌─────────────┐
│   LEARN     │ ← Consolidate to memory
└─────────────┘
```

---

## Tech Stack

### Backend

| Technology | Purpose |
|------------|---------|
| **FastAPI** | Web framework |
| **Uvicorn** | ASGI server |
| **Pydantic** | Data validation |
| **LangChain** | LLM orchestration |
| **Anthropic/OpenAI** | LLM providers |

### Databases & Storage

| Technology | Purpose |
|------------|---------|
| **PostgreSQL** | Primary database with pgvector |
| **Redis** | Caching, sessions, working memory |
| **Qdrant** | Vector database for embeddings |
| **Neo4j** | Knowledge graph |
| **MinIO** | Object storage (S3-compatible) |

### AI & ML

| Technology | Purpose |
|------------|---------|
| **LangChain** | LLM framework |
| **OpenAI Embeddings** | Text embeddings |
| **Whisper** | Speech-to-text |
| **ElevenLabs** | Text-to-speech |
| **Scikit-learn** | ML predictions |
| **PyTorch** | Deep learning |
| **NumPy** | Numerical computing |

### Infrastructure

| Technology | Purpose |
|------------|---------|
| **Docker** | Containerization |
| **Docker Compose** | Orchestration |
| **Celery** | Async task queue |
| **Prometheus** | Metrics |
| **Grafana** | Dashboards |
| **Traefik** | Reverse proxy |

---

## Getting Started

### Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.11+ |
| Docker | 24.0+ |
| Docker Compose | 2.20+ |
| Node.js | 18+ (for frontend) |

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/tradler-az/kareem_ai_bot.git
cd kareem_ai_bot

# 2. Copy environment file
cp .env.example .env

# 3. Edit .env with your API keys
# Required: ANTHROPIC_API_KEY or OPENAI_API_KEY

# 4. Run the startup script
./start.sh
```

### Configuration

Create a `.env` file in the root directory. See [Environment Variables Reference](#environment-variables-reference) for all available options.

---

## Environment Variables Reference

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SECRET_KEY` | JWT signing secret (generate with `python -c "import secrets; print(secrets.token_hex(64))"`) | `a1b2c3...` |
| `ANTHROPIC_API_KEY` | Anthropic API key (for Claude) | `sk-ant-...` |
| `OPENAI_API_KEY` | OpenAI API key (alternative/backup) | `sk-...` |

### Application Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | "Kareem AI" | Application name |
| `APP_VERSION` | "1.0.0" | Version string |
| `HOST` | "0.0.0.0" | Server host |
| `PORT` | 8000 | Server port |
| `DEBUG` | false | Debug mode |
| `WORKERS` | 4 | Number of worker processes |
| `ALLOWED_ORIGINS` | ["http://localhost:3000", "http://localhost:5173"] | CORS allowed origins |

### LLM Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `PRIMARY_LLM` | "claude-3-5-sonnet-20241022" | Primary language model |
| `FALLBACK_LLM` | "gpt-4o-mini" | Fallback model |
| `CODE_LLM` | "claude-3-5-sonnet-20241022" | Code-specific model |
| `VISION_LLM` | "gpt-4o" | Vision-capable model |
| `EMBEDDING_MODEL` | "text-embedding-3-large" | Embedding model |
| `LLM_MAX_TOKENS` | 4096 | Max tokens per response |
| `LLM_TEMPERATURE` | 0.7 | Response creativity (0-1) |
| `LLM_STREAMING` | true | Enable streaming responses |
| `LLM_TIMEOUT` | 30 | Request timeout in seconds |

### Database Connection Strings

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_URL` | `postgresql+asyncpg://kareem:kareem_pass@localhost:5432/kareem_db` | PostgreSQL connection |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection |
| `NEO4J_URL` | `bolt://localhost:7687` | Neo4j connection |
| `NEO4J_USER` | "neo4j" | Neo4j username |
| `NEO4J_PASSWORD` | "kareem_neo4j" | Neo4j password |

### Vector Database Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `VECTOR_DB_BACKEND` | "qdrant" | Vector DB backend (qdrant/pinecone) |
| `QDRANT_URL` | "http://localhost:6333" | Qdrant server URL |
| `QDRANT_API_KEY` | - | Qdrant API key |
| `PINECONE_API_KEY` | - | Pinecone API key |
| `PINECONE_ENVIRONMENT` | "us-east-1-aws" | Pinecone environment |
| `VECTOR_COLLECTION` | "kareem_knowledge" | Collection name |
| `VECTOR_DIMS` | 3072 | Embedding dimensions |

### Storage Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `MINIO_URL` | "http://localhost:9000" | MinIO server URL |
| `MINIO_ACCESS_KEY` | "kareem_minio" | MinIO access key |
| `MINIO_SECRET_KEY` | "kareem_minio_secret" | MinIO secret key |
| `MINIO_BUCKET` | "kareem-files" | Default bucket name |

### Memory System Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `WORKING_MEMORY_TTL` | 3600 | Working memory TTL in seconds (1 hour) |
| `EPISODIC_MEMORY_MAX` | 10000 | Max episodic memories per user |
| `SEMANTIC_MEMORY_TOP_K` | 5 | Top-K RAG results |
| `MEMORY_CONSOLIDATION_HOUR` | 2 | Hour for nightly consolidation |

### Security Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_ALGORITHM` | "HS256" | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 15 | Access token expiry |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 30 | Refresh token expiry |
| `BCRYPT_ROUNDS` | 12 | Password hashing rounds |
| `API_RATE_LIMIT` | 100 | Requests per minute |
| `ENABLE_MFA` | true | Enable multi-factor authentication |

### PC Control Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `PC_CONTROL_ENABLED` | true | Enable PC control |
| `PC_SANDBOX_MODE` | true | Require confirmation for actions |
| `PC_SCREENSHOT_INTERVAL` | 0.5 | Screenshot capture interval (seconds) |
| `PC_SANDBOX_MODE` | true | Require confirmation for PC actions |
| `PC_ACTION_WHITELIST` | ["notepad", "calculator", "browser", "vscode", "terminal", "explorer", "settings"] | Allowed applications |

### Voice Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `WHISPER_MODEL` | "base" | Whisper STT model size |
| `TTS_BACKEND` | "elevenlabs" | TTS backend |
| `ELEVENLABS_API_KEY` | - | ElevenLabs API key |
| `ELEVENLABS_VOICE_ID` | "kareem_voice" | Voice ID |
| `HOTWORD` | "hey kareem" | Wake word |

### Observability

| Variable | Default | Description |
|----------|---------|-------------|
| `LANGSMITH_API_KEY` | - | LangSmith API key for tracing |
| `LANGSMITH_PROJECT` | "kareem-ai" | LangSmith project name |
| `SENTRY_DSN` | - | Sentry DSN for error tracking |
| `LOG_LEVEL` | "INFO" | Logging level |
| `ENABLE_METRICS` | true | Enable Prometheus metrics |

---

## API Documentation

Once the server is running, visit:

| URL | Description |
|-----|-------------|
| `http://localhost:8000/docs` | Swagger UI (OpenAPI) |
| `http://localhost:8000/redoc` | ReDoc alternative docs |
| `http://localhost:8000/health` | Health check endpoint |

### REST API

#### Authentication

```bash
# Register
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "username": "john", "password": "SecurePass123!"}'

# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "SecurePass123!"}'
```

#### Chat

```bash
# Streaming chat
curl -X POST "http://localhost:8000/api/v1/chat/message" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, how are you?", "stream": true}'

# Non-streaming chat
curl -X POST "http://localhost:8000/api/v1/chat/message" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello", "stream": false}'
```

#### Memory

```bash
# Get conversation history
curl -X GET "http://localhost:8000/api/v1/memory/history/SESSION_ID" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Get memory stats
curl -X GET "http://localhost:8000/api/v1/memory/stats" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### RAG (Knowledge)

```bash
# Ingest document
curl -X POST "http://localhost:8000/api/v1/rag/ingest" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content": "My notes...", "source": "notes.txt", "doc_type": "text"}'

# Query knowledge
curl -X POST "http://localhost:8000/api/v1/rag/query" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are my notes about?", "top_k": 5}'
```

### WebSocket API

Connect to `ws://localhost:8000/api/v1/ws/connect?user_id=USER_ID&session_id=SESSION_ID`

#### Client → Server Messages

```json
// Chat message
{"type": "chat", "message": "Hello!", "session_id": "..."}

// PC Action
{"type": "pc_action", "action": {"type": "screenshot"}}

// Subscribe to channel
{"type": "subscribe", "channel": "notifications"}

// Ping
{"type": "ping"}
```

#### Server → Client Messages

```json
// Token (streaming response)
{"type": "token", "content": "Hello there!"}

// Done (end of response)
{"type": "done", "latency_ms": 1234}

// Screenshot
{"type": "screenshot", "data": "base64...", "timestamp": "..."}

// Notification
{"type": "notification", "title": "Reminder", "body": "Meeting in 5 min"}

// Error
{"type": "error", "message": "Something went wrong"}

// Pong
{"type": "pong", "timestamp": "..."}
```

#### WebSocket Example (JavaScript)

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/connect?user_id=user123');

ws.onopen = () => {
  console.log('Connected!');
  ws.send(JSON.stringify({type: 'chat', message: 'Hello!'}));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'token') {
    process.stdout.write(data.content);
  } else if (data.type === 'done') {
    console.log(`\n(Response time: ${data.latency_ms}ms)`);
  }
};
```

### Authentication

Kareem AI uses JWT-based authentication with support for MFA.

#### Password Requirements

- Minimum 8 characters
- At least one uppercase letter
- At least one digit
- At least one special character

#### Token Types

| Token | Expiry | Purpose |
|-------|--------|---------|
| Access Token | 15 minutes | API requests |
| Refresh Token | 30 days | Get new access tokens |

#### Role-Based Access Control

| Role | Permissions |
|------|-------------|
| `admin` | Full access, user management |
| `power_user` | Full access except user management |
| `user` | Standard access |
| `readonly` | Read-only access |
| `guest` | Limited guest access |

---

## System Components

### Cognitive Brain

The `KareemBrain` class (`backend/core/brain.py`) is the central intelligence orchestrator:

1. **Perceive** - Parse input, classify intent, detect emotion
2. **Remember** - Retrieve episodic memories and semantic knowledge
3. **Reason** - LLM inference with full context
4. **Act** - Execute tools if needed
5. **Speak** - Generate and stream response
6. **Learn** - Consolidate interaction to memory

**Supported Intent Classifications:**
- `QUESTION` - User asking a question
- `TASK` - User requesting a task
- `PC_CONTROL` - PC automation request
- `CODE` - Code-related request
- `SEARCH` - Web search request
- `MEMORY` - Memory retrieval
- `CREATIVE` - Creative content generation
- `ANALYSIS` - Data analysis request

### Memory System

The memory architecture (`backend/agents/memory_agent.py`) consists of four types:

| Memory Type | Storage | Use Case |
|-------------|---------|----------|
| **Working Memory** | Redis | Current conversation context (session-scoped) |
| **Episodic Memory** | PostgreSQL | Past interactions timeline |
| **Semantic Memory** | Qdrant | Knowledge, facts, documents |
| **Procedural Memory** | Redis/JSON | Learned skills and sequences |

#### Memory Operations

```python
# Get working memory
history = await memory.get_working_memory(session_id)

# Store episodic memory
memory_id = await memory.store_episodic(
    user_id=user_id,
    session_id=session_id,
    user_input="Hello",
    assistant_response="Hi there!",
    intent="GREETING",
    emotion="happy"
)

# Retrieve episodic memories
memories = await memory.retrieve_episodic(user_id, "what did I ask about?")

# Store procedural skill
await memory.store_skill("open_chrome", ["open browser", "navigate to url"])

# GDPR erasure
await memory.delete_user_data(user_id)
```

### RAG Agent

The RAG agent (`backend/agents/rag_agent.py`) provides hybrid retrieval:

- **Dense Search**: Semantic vector search using OpenAI embeddings + Qdrant
- **Sparse Search**: BM25 keyword search
- **Reciprocal Rank Fusion**: Merging multiple retrieval methods
- **Query Expansion**: Multi-query for better recall
- **Contextual Compression**: Extract most relevant sentences

#### Supported Document Types

- Plain text (.txt, .md, .rst)
- PDF documents (.pdf)
- Code files (.py, .js, .ts, .java, .cpp)

#### Chunking Strategy

- Default: 512 tokens with 64 token overlap
- Code: Split at function/class boundaries
- Recursive splitting respecting natural boundaries

### Tool Agent

Available tools (`backend/agents/tool_agent.py`):

| Tool | Description | Example |
|------|-------------|---------|
| `web_search` | Search the web (DuckDuckGo) | "Search for latest AI news" |
| `code_executor` | Execute Python code (sandboxed) | "Calculate fibonacci(10)" |
| `system_info` | Get system information | "What's the time?" |
| `task_manager` | Manage tasks and reminders | "Add task: buy milk" |
| `file_reader` | Read uploaded files | "Read my notes.txt" |
| `calculator` | Mathematical calculations | "What is 123 * 456?" |
| `url_reader` | Fetch URL content | "Summarize wikipedia.org" |

#### Code Execution Safety

The sandboxed code executor:
- Blocks dangerous imports (os, subprocess, exec, eval)
- 10-second timeout
- No network access
- No filesystem writes outside /tmp

### Emotion Agent

The emotion agent (`backend/agents/emotion_agent.py`) detects:

#### Detected Emotions

| Emotion | Keywords | Weight |
|---------|----------|--------|
| `frustrated` | "ugh", "not working", "broken" | 1.2 |
| `happy` | "great", "perfect", "love it" | 1.0 |
| `anxious` | "worried", "scared", "urgent" | 1.3 |
| `curious` | "how does", "explain", "what if" | 0.8 |
| `tired` | "exhausted", "overwhelmed" | 1.0 |
| `excited` | "can't wait", "let's go" | 0.9 |
| `sad` | "disappointed", "bad day" | 1.1 |
| `angry` | "furious", "unacceptable" | 1.4 |

#### Urgency Detection

- **High**: "urgent", "asap", "emergency", "immediately", "critical"
- **Medium**: "need this soon", "today", "important"
- **Low**: "when you can", "no rush", "eventually"

#### Tone Adjustments

The agent adjusts response style based on detected emotion:
- Frustrated → Calm, high empathy, direct
- Anxious → Reassuring, high empathy, direct
- Sad → Warm, high empathy, gentle
- Excited → Energetic, match enthusiasm

### PC Control

The PC controller (`backend/tools/pc_controller.py`) provides JARVIS-style desktop automation:

#### Supported Actions

| Action | Description | Parameters |
|--------|-------------|------------|
| `mouse_click` | Click at coordinates | `x`, `y`, `button`, `clicks` |
| `mouse_move` | Move mouse | `x`, `y`, `duration` |
| `mouse_scroll` | Scroll | `amount`, `direction` |
| `type_text` | Type text | `text`, `interval` |
| `key_press` | Press key/combo | `key`, `modifiers` |
| `screenshot` | Capture screen | - |
| `open_app` | Launch application | `app_name` |
| `close_app` | Close application | `app_name` |
| `run_command` | Run shell command | `command`, `timeout` |
| `read_screen` | OCR screen text | - |

#### Whitelisted Applications

```
notepad, calculator, browser, chrome, firefox, vscode,
terminal, explorer, file manager, settings, calendar,
clock, weather, music, spotify, zoom, teams
```

### ML Predictor

The behavior predictor (`backend/ml/predictor.py`) provides:

#### Features

- **Usage Pattern Learning**: Time, frequency, app usage patterns
- **Next Action Prediction**: Based on user profile and context
- **Anomaly Detection**: Identifies unusual behavior patterns
- **Proactive Suggestions**: Time-based and context-aware recommendations
- **Mood Prediction**: Emotional trend analysis

#### User Profile Data

```python
profile = {
    "peak_activity_hour": "09:00",
    "top_intent": "TASK",
    "dominant_emotion": "neutral",
    "most_active_days": ["Monday", "Tuesday", "Wednesday"],
    "total_interactions": 150,
    "session_consistency": 0.85
}
```

#### Proactive Suggestions

- **Morning Briefing**: 7-9 AM - Daily summary
- **Peak Prep**: Before peak hour - Workspace preparation
- **End of Day**: 5-6 PM - Daily wrap-up
- **Wellbeing**: Detected stress - Break suggestions

---

## Database Schema

The database schema is defined in `scripts/init.sql`. Here are the main tables:

### Users Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `email` | VARCHAR(255) | Unique email |
| `username` | VARCHAR(100) | Display name |
| `password_hash` | VARCHAR(255) | Bcrypt hash |
| `role` | VARCHAR(50) | User role |
| `is_active` | BOOLEAN | Account status |
| `mfa_enabled` | BOOLEAN | MFA status |
| `created_at` | TIMESTAMPTZ | Creation timestamp |

### Sessions Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Foreign key to users |
| `title` | VARCHAR(500) | Session title |
| `message_count` | INTEGER | Messages in session |
| `avg_latency_ms` | FLOAT | Average response time |
| `started_at` | TIMESTAMPTZ | Session start |

### Episodic Memories Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Foreign key to users |
| `session_id` | UUID | Foreign key to sessions |
| `user_input` | TEXT | User message |
| `assistant_response` | TEXT | Kareem's response |
| `summary` | TEXT | Interaction summary |
| `intent` | VARCHAR(100) | Classified intent |
| `emotion` | VARCHAR(100) | Detected emotion |
| `importance` | FLOAT | Memory importance (0-1) |
| `created_at` | TIMESTAMPTZ | Timestamp |

### Knowledge Documents Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Foreign key to users |
| `title` | VARCHAR(500) | Document title |
| `source` | VARCHAR(1000) | Source file/URL |
| `doc_type` | VARCHAR(50) | pdf/text/code/etc. |
| `chunk_count` | INTEGER | Number of chunks |
| `status` | VARCHAR(50) | pending/processing/indexed |
| `created_at` | TIMESTAMPTZ | Upload timestamp |

### Tasks Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Foreign key to users |
| `title` | TEXT | Task title |
| `description` | TEXT | Task details |
| `status` | VARCHAR(50) | pending/in_progress/done |
| `priority` | INTEGER | 1=high, 2=medium, 3=low |
| `due_at` | TIMESTAMPTZ | Due date |
| `tags` | TEXT[] | Task tags |

### PC Audit Log Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Foreign key to users |
| `action_type` | VARCHAR(100) | Action performed |
| `params` | JSONB | Action parameters |
| `success` | BOOLEAN | Execution result |
| `error_message` | TEXT | Error details |
| `screenshot_key` | VARCHAR(500) | MinIO screenshot key |
| `executed_at` | TIMESTAMPTZ | Execution timestamp |

---

## Security

### Authentication & Authorization

- **JWT Tokens**: Short-lived access tokens (15 min), long-lived refresh tokens (30 days)
- **Password Hashing**: bcrypt with 12 rounds
- **MFA Support**: TOTP-based two-factor authentication
- **Role-Based Access Control**: 5 user roles with different permission levels
- **Rate Limiting**: 100 requests per minute per user

#### Password Validation

Passwords must meet:
- Minimum 8 characters
- At least one uppercase letter
- At least one digit
- At least one special character

### PC Control Safety

Kareem AI implements multiple layers of safety for PC control:

#### 1. Kill Switch

```python
# Emergency stop - halts all PC actions
pc_controller.engage_kill_switch()

# Via WebSocket
{"type": "pc_kill"}
```

#### 2. Action Confirmation

Dangerous actions require explicit user confirmation:
- File deletions
- Sudo commands
- Email sending
- Form submissions
- Purchases

#### 3. Application Whitelist

Only whitelisted applications can be launched without confirmation:
- notepad, calculator, browser, vscode, terminal, explorer, settings, etc.

#### 4. Command Blocking

Blocked shell patterns:
- `rm -rf`, `format c:`, `del /f`, dangerous pipes

#### 5. Audit Logging

All PC actions are logged with:
- Timestamp
- User ID
- Action type and parameters
- Success/failure status
- Before/after screenshots

### Data Protection

- **PII Detection**: Automatic scanning for emails, phones, SSNs, credit cards
- **GDPR Compliance**: Full data erasure endpoint
- **Secure Storage**: Encrypted password hashing
- **CORS Protection**: Configurable allowed origins

---

## Development

### Project Structure

```
kareem/
├── backend/
│   ├── main.py              # FastAPI application entry point
│   ├── core/
│   │   ├── brain.py         # Cognitive brain
│   │   ├── config.py        # Configuration
│   │   └── events.py        # Startup/shutdown events
│   ├── agents/
│   │   ├── memory_agent.py  # Memory system
│   │   ├── rag_agent.py     # RAG pipeline
│   │   ├── tool_agent.py    # Tool execution
│   │   └── emotion_agent.py # Emotion detection
│   ├── api/
│   │   ├── chat.py          # Chat endpoints
│   │   ├── memory.py        # Memory endpoints
│   │   ├── rag.py           # RAG endpoints
│   │   ├── tools.py         # Tool endpoints
│   │   ├── pc_control.py    # PC control endpoints
│   │   ├── auth.py          # Authentication
│   │   ├── ml.py            # ML endpoints
│   │   └── websocket.py      # WebSocket endpoints
│   ├── db/
│   │   └── database.py      # Database connection
│   ├── ml/
│   │   └── predictor.py     # ML predictions
│   ├── monitoring/
│   │   └── logger.py        # Logging setup
│   ├── security/
│   │   └── auth.py          # Security utilities
│   ├── tools/
│   │   └── pc_controller.py # PC control
│   └── requirements.txt     # Python dependencies
├── docker/
│   └── docker-compose.yml   # Docker orchestration
├── scripts/
│   └── init.sql             # Database schema
├── start.sh                 # Quick start script
└── .env.example             # Environment template
```

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest backend/tests/ -v
```

### Running Without Docker

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r backend/requirements.txt

# Start required services (PostgreSQL, Redis, Qdrant)
# Then run the application
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

## Deployment

### Docker Compose (Recommended)

```bash
cd docker
docker-compose up -d
```

### Services Available

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Grafana | http://localhost:3001 |
| Qdrant UI | http://localhost:6333/dashboard |
| Neo4j Browser | http://localhost:7474 |
| MinIO Console | http://localhost:9001 |
| Prometheus | http://localhost:9090 |
| Traefik Dashboard | http://localhost:8080 |

### Stopping Services

```bash
cd docker
docker-compose down
```

---

## Monitoring

### Metrics

Kareem AI includes built-in metrics via Prometheus:

- Request latency
- Token usage
- Memory statistics
- Tool execution times
- Error rates
- WebSocket connections

### Logging

- Structured logging via `structlog`
- Integration with LangSmith for LLM tracing
- Sentry for error tracking

### Health Checks

```bash
# API health
curl http://localhost:8000/health

# Docker container health
docker ps
```

---

## Troubleshooting

### Common Issues

#### 1. Database Connection Failed

```
Error: connection to server at "localhost" port 5432 failed
```

**Solution:**
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# Or start manually
docker-compose up -d postgres
```

#### 2. Redis Connection Error

```
Error: Redis connection refused
```

**Solution:**
```bash
# Check Redis
docker ps | grep redis

# Restart Redis
docker-compose restart redis
```

#### 3. Qdrant Not Available

```
Error: Qdrant connection failed
```

**Solution:**
```bash
# Check Qdrant
docker-compose ps qdrant

# View logs
docker-compose logs qdrant
```

#### 4. LLM API Key Not Set

```
Error: No LLM API key configured
```

**Solution:** Set `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` in `.env`

#### 5. Import Errors (langchain.schema)

```
ImportError: cannot import name 'schema' from 'langchain'
```

**Solution:** Use langchain-core instead:
```python
# Old (deprecated)
from langchain.schema import HumanMessage

# New
from langchain_core.messages import HumanMessage
```

#### 6. Port Already in Use

```
Error: bind: address already in use :: :8000
```

**Solution:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill <PID>

# Or use a different port
PORT=8001 uvicorn main:app
```

#### 7. WebSocket Connection Issues

**Solution:**
- Ensure using `ws://` not `http://`
- Check CORS settings in `ALLOWED_ORIGINS`
- Verify user_id query parameter is included

#### 8. PC Control Not Working

```
Warning: pyautogui not available
```

**Solution:**
```bash
# Install dependencies
pip install pyautogui Pillow pytesseract

# On Linux, install xdotool
sudo apt install xdotool

# On Windows, install pywin32
pip install pywin32
```

### Debug Mode

Enable debug mode in `.env`:
```env
DEBUG=true
LOG_LEVEL=DEBUG
```

View logs:
```bash
docker-compose logs -f kareem-api
```

### Reset Database

```bash
# Stop services
docker-compose down

# Remove volumes
docker-compose down -v

# Reinitialize
docker-compose up -d
```

---

## License

MIT License — see (LICENSE) for details.

---

## Acknowledgments

Built with:

- [FastAPI](https://fastapi.tiangolo.com/)
- [LangChain](https://langchain.ai/)
- [Anthropic](https://www.anthropic.com/)
- [OpenAI](https://openai.com/)
- [Qdrant](https://qdrant.tech/)
- [Neo4j](https://neo4j.com/)

---

<p align="center">
  Made with ❤️ by the Kareem AI Team
</p>

