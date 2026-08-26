import stat
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import ai_settings
from app.core.ai_config import AIConfigStore
from app.core.config import Settings
from app.main import app


@pytest.fixture
def local_config_store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    path = tmp_path / ".ai-settings.local.json"
    monkeypatch.setattr(ai_settings, "config_store", AIConfigStore(path))
    monkeypatch.setattr(
        ai_settings,
        "settings",
        Settings(app_env="development", ai_local_config_path=path),
    )
    return path


def test_get_ai_settings_never_returns_api_key(local_config_store: Path) -> None:
    response = TestClient(app).get("/api/v1/settings/ai")

    assert response.status_code == 200
    assert "api_key" not in response.json()
    assert response.json()["api_key_configured"] is False
    assert response.json()["writable"] is True


def test_put_ai_settings_saves_secret_with_private_permissions(
    local_config_store: Path,
) -> None:
    response = TestClient(app).put(
        "/api/v1/settings/ai",
        json={
            "provider": "openai_compatible",
            "base_url": "https://example.com/v1",
            "model": "test-model",
            "api_key": "test-secret",
            "timeout_seconds": 60,
        },
    )

    assert response.status_code == 200
    assert response.json()["api_key_configured"] is True
    assert "api_key" not in response.json()
    assert "test-secret" not in response.text
    assert stat.S_IMODE(local_config_store.stat().st_mode) == 0o600


def test_put_ai_settings_is_forbidden_in_production(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / ".ai-settings.local.json"
    monkeypatch.setattr(ai_settings, "config_store", AIConfigStore(path))
    monkeypatch.setattr(
        ai_settings,
        "settings",
        Settings(app_env="production", ai_local_config_path=path),
    )

    response = TestClient(app).put(
        "/api/v1/settings/ai",
        json={
            "provider": "openai_compatible",
            "base_url": "https://example.com/v1",
            "model": "test-model",
            "api_key": "test-secret",
            "timeout_seconds": 60,
        },
    )

    assert response.status_code == 403
    assert not path.exists()


def test_environment_config_takes_priority_over_local_file(
    local_config_store: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = TestClient(app)
    save_response = client.put(
        "/api/v1/settings/ai",
        json={
            "provider": "openai_compatible",
            "base_url": "https://local.example.com/v1",
            "model": "local-model",
            "api_key": "local-secret",
            "timeout_seconds": 60,
        },
    )
    assert save_response.status_code == 200
    assert local_config_store.exists()
    monkeypatch.setattr(
        ai_settings,
        "settings",
        Settings(
            app_env="development",
            ai_base_url="https://environment.example.com/v1",
            ai_model="environment-model",
            ai_api_key="environment-secret",
            ai_local_config_path=local_config_store,
        ),
    )

    response = client.get("/api/v1/settings/ai")

    assert response.json()["source"] == "environment"
    assert response.json()["model"] == "environment-model"
    assert response.json()["writable"] is True


def test_ai_connection_uses_resolved_config_without_exposing_secret(
    local_config_store: Path,
) -> None:
    from app.api.v1.ai_settings import ConnectionTestResult, get_connection_tester

    class SuccessfulTester:
        async def test(self, config: object) -> ConnectionTestResult:
            return ConnectionTestResult(ok=False, message="test-secret rejected", latency_ms=12)

    client = TestClient(app)
    client.put(
        "/api/v1/settings/ai",
        json={
            "provider": "openai_compatible",
            "base_url": "https://example.com/v1",
            "model": "test-model",
            "api_key": "test-secret",
            "timeout_seconds": 60,
        },
    )
    app.dependency_overrides[get_connection_tester] = SuccessfulTester
    try:
        response = client.post("/api/v1/settings/ai/test")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"ok": False, "message": "*** rejected", "latency_ms": 12}
    assert "test-secret" not in response.text
