# backend/app/core/config.py

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SchoolAssist AI"
    app_env: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = Field(default=1000, gt=0)
    chunk_overlap: int = Field(default=150, ge=0)
    chroma_persist_directory: str = "backend/data/vectorstore"

    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-20b"

    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str = "schoolassist-agentic-rag"
    langsmith_endpoint: str = "https://api.smith.langchain.com"

    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_min_similarity: float = Field(default=0.25, ge=0.0, le=1.0)
    rag_agent_max_retries: int = Field(default=2, ge=0, le=3)
    rag_agent_minimum_confidence: float = Field(default=0.60, ge=0.0, le=1.0)

    hitl_checkpoint_path: str = "backend/data/checkpoints/hitl.sqlite"
    hitl_max_clarifications: int = Field(default=2, ge=0, le=5)

    api_rate_limit_requests: int = Field(default=60, ge=1, le=10000)
    api_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    frontend_url: str = "http://localhost:5173"
    cookie_secure: bool = True
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from_email: str | None = None
    smtp_timeout_seconds: int = Field(default=20, ge=1, le=120)

    database_url: str | None = None
    database_pool_size: int = Field(default=5, ge=1, le=50)
    database_max_overflow: int = Field(default=10, ge=0, le=100)
    max_upload_size_bytes: int = Field(default=20971520, ge=1024)
    upload_temp_directory: str = "backend/data/uploads"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()


settings = get_settings()
