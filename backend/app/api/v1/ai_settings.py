from abc import ABC, abstractmethod
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.ai_config import AIConfigStore, AIConfigUpdate, ResolvedAIConfig, resolve_ai_config
from app.core.config import settings

router = APIRouter(prefix="/settings/ai", tags=["ai-settings"])
config_store = AIConfigStore(settings.ai_local_config_path)


class AISettingsStatus(BaseModel):
    provider: Literal["openai_compatible"]
    base_url: str | None
    model: str | None
    timeout_seconds: int
    api_key_configured: bool
    source: Literal["environment", "local", "unconfigured"]
    writable: bool


class ConnectionTestResult(BaseModel):
    ok: bool
    message: str
    latency_ms: int


class AIConnectionTester(ABC):
    @abstractmethod
    async def test(self, config: ResolvedAIConfig) -> ConnectionTestResult:
        raise NotImplementedError


class PendingAdapterConnectionTester(AIConnectionTester):
    async def test(self, config: ResolvedAIConfig) -> ConnectionTestResult:
        del config
        return ConnectionTestResult(
            ok=False,
            message="模型连接适配器尚未加载",
            latency_ms=0,
        )


def get_connection_tester() -> AIConnectionTester:
    return PendingAdapterConnectionTester()


def get_settings_status() -> AISettingsStatus:
    config = resolve_ai_config(settings, config_store)
    return AISettingsStatus(
        provider=config.provider if config else settings.ai_provider,
        base_url=str(config.base_url) if config else None,
        model=config.model if config else None,
        timeout_seconds=config.timeout_seconds if config else settings.ai_timeout_seconds,
        api_key_configured=config is not None,
        source=config.source if config else "unconfigured",
        writable=settings.app_env.lower() != "production",
    )


@router.get("", response_model=AISettingsStatus)
def read_ai_settings() -> AISettingsStatus:
    return get_settings_status()


@router.put("", response_model=AISettingsStatus)
def update_ai_settings(update: AIConfigUpdate) -> AISettingsStatus:
    if settings.app_env.lower() == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="生产环境只允许通过部署系统注入AI配置",
        )
    try:
        config_store.save_local(update)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error
    return get_settings_status()


@router.post("/test", response_model=ConnectionTestResult)
async def test_ai_settings(
    tester: Annotated[AIConnectionTester, Depends(get_connection_tester)],
) -> ConnectionTestResult:
    config = resolve_ai_config(settings, config_store)
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="AI模型尚未配置",
        )
    result = await tester.test(config)
    secret = config.api_key.get_secret_value()
    return result.model_copy(update={"message": result.message.replace(secret, "***")})
