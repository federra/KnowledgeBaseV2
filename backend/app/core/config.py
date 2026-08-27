from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=False)

    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str = (
        "postgresql+psycopg://knowledge:knowledge@localhost:5432/knowledge_base"
    )
    database_migration_url: str | None = None
    ai_provider: Literal["openai_compatible"] = "openai_compatible"
    ai_base_url: str | None = None
    ai_model: str | None = None
    ai_api_key: str | None = None
    ai_timeout_seconds: int = Field(default=60, ge=5, le=300)
    ai_local_config_path: Path = Path(".ai-settings.local.json")
    topic_source_path: Path = Path("data/topic_decision/mvp_source.csv")
    topic_cache_path: Path = Path(".cache/topic-decision/workspace.json")


settings = Settings()
