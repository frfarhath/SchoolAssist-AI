from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SchoolAssist AI"
    app_env: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = Field(default="/api/v1")


@lru_cache
def get_settings() -> Settings:
    return Settings()
