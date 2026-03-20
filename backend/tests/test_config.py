"""
KAREEM AI — Test Configuration Module
Unit tests for core configuration settings.
"""

import os
import pytest
from unittest.mock import patch, MagicMock

from pydantic import ValidationError


class TestSettings:
    """Test suite for Settings configuration."""

    def test_default_settings(self):
        """Test that default settings load correctly."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "ANTHROPIC_API_KEY": "test-key",
        }):
            # Clear cache to reload settings
            from core.config import get_settings, Settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.APP_NAME == "Kareem AI"
            assert settings.APP_VERSION == "1.0.0"
            assert settings.HOST == "0.0.0.0"
            assert settings.PORT == 8000
            assert settings.WORKERS == 4

    def test_custom_settings(self):
        """Test that custom settings override defaults."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "ANTHROPIC_API_KEY": "test-key",
            "APP_NAME": "Custom App",
            "PORT": "9000",
            "DEBUG": "true",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.APP_NAME == "Custom App"
            assert settings.PORT == 9000
            assert settings.DEBUG is True

    def test_llm_settings(self):
        """Test LLM configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "ANTHROPIC_API_KEY": "test-key",
            "PRIMARY_LLM": "claude-3-5-sonnet-20241022",
            "FALLBACK_LLM": "gpt-4o-mini",
            "LLM_MAX_TOKENS": "8192",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.PRIMARY_LLM == "claude-3-5-sonnet-20241022"
            assert settings.FALLBACK_LLM == "gpt-4o-mini"
            assert settings.LLM_MAX_TOKENS == 8192

    def test_database_settings(self):
        """Test database configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "POSTGRES_URL": "postgresql+asyncpg://user:pass@host:5432/db",
            "REDIS_URL": "redis://redis-host:6379/0",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.POSTGRES_URL == "postgresql+asyncpg://user:pass@host:5432/db"
            assert settings.REDIS_URL == "redis://redis-host:6379/0"

    def test_security_settings(self):
        """Test security configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "JWT_ALGORITHM": "HS512",
            "ACCESS_TOKEN_EXPIRE_MINUTES": "30",
            "BCRYPT_ROUNDS": "10",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.JWT_ALGORITHM == "HS512"
            assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 30
            assert settings.BCRYPT_ROUNDS == 10

    def test_pc_control_settings(self):
        """Test PC control configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "PC_CONTROL_ENABLED": "false",
            "PC_SANDBOX_MODE": "true",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.PC_CONTROL_ENABLED is False
            assert settings.PC_SANDBOX_MODE is True

    def test_allowed_origins_list(self):
        """Test allowed origins parsing."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "ALLOWED_ORIGINS": "http://localhost:3000,http://localhost:5173,https://example.com",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert "http://localhost:3000" in settings.ALLOWED_ORIGINS
            assert "http://localhost:5173" in settings.ALLOWED_ORIGINS
            assert "https://example.com" in settings.ALLOWED_ORIGINS

    def test_vector_db_settings(self):
        """Test vector database configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "VECTOR_DB_BACKEND": "pinecone",
            "PINECONE_API_KEY": "pinecone-key",
            "PINECONE_ENVIRONMENT": "us-west-2",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.VECTOR_DB_BACKEND == "pinecone"
            assert settings.PINECONE_API_KEY == "pinecone-key"
            assert settings.PINECONE_ENVIRONMENT == "us-west-2"

    def test_minio_settings(self):
        """Test MinIO storage configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "MINIO_URL": "http://minio:9000",
            "MINIO_ACCESS_KEY": "minio-user",
            "MINIO_SECRET_KEY": "minio-pass",
            "MINIO_BUCKET": "test-bucket",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.MINIO_URL == "http://minio:9000"
            assert settings.MINIO_ACCESS_KEY == "minio-user"
            assert settings.MINIO_BUCKET == "test-bucket"

    def test_memory_settings(self):
        """Test memory system configuration."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "WORKING_MEMORY_TTL": "1800",
            "EPISODIC_MEMORY_MAX": "5000",
            "SEMANTIC_MEMORY_TOP_K": "10",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            assert settings.WORKING_MEMORY_TTL == 1800
            assert settings.EPISODIC_MEMORY_MAX == 5000
            assert settings.SEMANTIC_MEMORY_TOP_K == 10

    def test_invalid_llm_validation(self):
        """Test that invalid LLM raises validation error."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
            "PRIMARY_LLM": "invalid-model-name",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            with pytest.raises(ValidationError) as exc_info:
                get_settings()
            
            assert "LLM must be one of" in str(exc_info.value)

    def test_whitelist_apps_default(self):
        """Test default PC control whitelist."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
        }):
            from core.config import get_settings
            get_settings.cache_clear()
            
            settings = get_settings()
            
            expected_apps = ["notepad", "calculator", "browser", "vscode", "terminal", "explorer", "settings"]
            assert settings.PC_ACTION_WHITELIST == expected_apps


class TestGetSettings:
    """Test get_settings function."""

    def test_settings_cached(self):
        """Test that settings are cached."""
        with patch.dict(os.environ, {
            "SECRET_KEY": "test-secret-key-for-testing-purposes-12345678901234567890",
        }):
            from core.config import get_settings
            
            get_settings.cache_clear()
            
            settings1 = get_settings()
            settings2 = get_settings()
            
            # Same instance due to caching
            assert settings1 is settings2

    def test_lru_cache_decorator(self):
        """Test that get_settings uses LRU cache."""
        from core.config import get_settings
        import functools
        
        # Check that it's a cached function
        assert hasattr(get_settings, 'cache_clear')
        assert isinstance(get_settings, functools._lru_cache_wrapper)


# Mark all tests as unit tests
pytestmark = pytest.mark.unit

