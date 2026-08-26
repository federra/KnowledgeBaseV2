import json
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, SecretStr

from app.core.config import Settings


class ResolvedAIConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["openai_compatible"]
    base_url: AnyHttpUrl
    model: str = Field(min_length=1, max_length=160)
    api_key: SecretStr
    timeout_seconds: int = Field(ge=5, le=300)
    source: Literal["environment", "local"]


class AIConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["openai_compatible"]
    base_url: AnyHttpUrl
    model: str = Field(min_length=1, max_length=160)
    api_key: SecretStr | None = None
    timeout_seconds: int = Field(ge=5, le=300)


class AIConfigStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load_local(self) -> ResolvedAIConfig | None:
        if not self.path.exists():
            return None
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        payload["source"] = "local"
        return ResolvedAIConfig.model_validate(payload)

    def save_local(self, update: AIConfigUpdate) -> ResolvedAIConfig:
        current = self.load_local()
        api_key = update.api_key or (current.api_key if current else None)
        if api_key is None:
            raise ValueError("首次配置必须提供API Key")

        resolved = ResolvedAIConfig(
            provider=update.provider,
            base_url=update.base_url,
            model=update.model,
            api_key=api_key,
            timeout_seconds=update.timeout_seconds,
            source="local",
        )
        payload = {
            "provider": resolved.provider,
            "base_url": str(resolved.base_url),
            "model": resolved.model,
            "api_key": resolved.api_key.get_secret_value(),
            "timeout_seconds": resolved.timeout_seconds,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(f"{self.path.name}.tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        temporary.chmod(0o600)
        temporary.replace(self.path)
        return resolved


def resolve_ai_config(settings: Settings, store: AIConfigStore) -> ResolvedAIConfig | None:
    base_url = settings.ai_base_url
    model = settings.ai_model
    api_key = settings.ai_api_key
    if base_url and model and api_key:
        return ResolvedAIConfig(
            provider=settings.ai_provider,
            base_url=base_url,
            model=model,
            api_key=SecretStr(api_key),
            timeout_seconds=settings.ai_timeout_seconds,
            source="environment",
        )
    return store.load_local()
