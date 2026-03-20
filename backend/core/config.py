"""
KAREEM AI - Core Configuration
All settings loaded from environment variables with type validation.
"""

from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────
    APP_NAME: str = "Kareem AI"
    APP_VERSION: str = "1.0.0"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    WORKERS: int = 4
    SECRET_KEY: str = Field(..., description="JWT signing secret — must be set in env")
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # ── LLM ──────────────────────────────────────
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    PRIMARY_LLM: str = "claude-3-5-sonnet-20241022"   # claude-3-5-sonnet or gpt-4o
    FALLBACK_LLM: str = "gpt-4o-mini"
    CODE_LLM: str = "claude-3-5-sonnet-20241022"
    VISION_LLM: str = "gpt-4o"
    EMBEDDING_MODEL: str = "text-embedding-3-large"
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.7
    LLM_STREAMING: bool = True
    LLM_TIMEOUT: int = 30

    # ── Databases ────────────────────────────────
    POSTGRES_URL: str = "postgresql+asyncpg://kareem:kareem_pass@localhost:5432/kareem_db"
    REDIS_URL: str = "redis://localhost:6379/0"
    NEO4J_URL: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "kareem_neo4j"

    # ── Vector DB ────────────────────────────────
    VECTOR_DB_BACKEND: str = "qdrant"  # qdrant | pinecone
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: Optional[str] = None
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: str = "us-east-1-aws"
    VECTOR_COLLECTION: str = "kareem_knowledge"
    VECTOR_DIMS: int = 3072  # text-embedding-3-large

    # ── Storage ──────────────────────────────────
    MINIO_URL: str = "http://localhost:9000"
    MINIO_ACCESS_KEY: str = "kareem_minio"
    MINIO_SECRET_KEY: str = "kareem_minio_secret"
    MINIO_BUCKET: str = "kareem-files"
    AWS_S3_BUCKET: Optional[str] = None

    # ── Memory ───────────────────────────────────
    WORKING_MEMORY_TTL: int = 3600          # 1 hour session TTL
    EPISODIC_MEMORY_MAX: int = 10000        # max episodic memories per user
    SEMANTIC_MEMORY_TOP_K: int = 5          # top-k RAG results
    MEMORY_CONSOLIDATION_HOUR: int = 2      # 2 AM nightly consolidation

    # ── Security ─────────────────────────────────
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    BCRYPT_ROUNDS: int = 12
    API_RATE_LIMIT: int = 100              # requests per minute
    ENABLE_MFA: bool = True

    # ── PC Control ───────────────────────────────
    PC_CONTROL_ENABLED: bool = True
    PC_SANDBOX_MODE: bool = True           # require confirmation for actions
    PC_SCREENSHOT_INTERVAL: float = 0.5   # seconds between perception frames
    PC_ACTION_WHITELIST: List[str] = [
        "notepad", "calculator", "browser", "vscode",
        "terminal", "explorer", "settings"
    ]

    # ── ML ────────────────────────────────────────
    ML_MODEL_DIR: str = "./models"
    ML_BATCH_SIZE: int = 32
    PREDICTION_CACHE_TTL: int = 300        # 5 min cache for predictions
    ANOMALY_THRESHOLD: float = 0.85

    # ── Voice ─────────────────────────────────────
    WHISPER_MODEL: str = "base"            # tiny/base/small/medium/large
    TTS_BACKEND: str = "elevenlabs"        # elevenlabs | coqui
    ELEVENLABS_API_KEY: Optional[str] = None
    ELEVENLABS_VOICE_ID: str = "kareem_voice"
    HOTWORD: str = "hey kareem"

    # ── Observability ─────────────────────────────
    LANGSMITH_API_KEY: Optional[str] = None
    LANGSMITH_PROJECT: str = "kareem-ai"
    SENTRY_DSN: Optional[str] = None
    LOG_LEVEL: str = "INFO"
    ENABLE_METRICS: bool = True

    @field_validator("PRIMARY_LLM")
    @classmethod
    def validate_llm(cls, v):
        allowed = {
            "claude-3-5-sonnet-20241022", "claude-3-opus-20240229",
            "gpt-4o", "gpt-4o-mini", "gpt-4-turbo"
        }
        if v not in allowed:
            raise ValueError(f"LLM must be one of {allowed}")
        return v


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
