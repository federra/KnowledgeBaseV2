import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.ai_config import ResolvedAIConfig
from app.integrations.llm.base import LLMClient, StructuredCompletionRequest
from app.main import app


class NoopLLMClient:
    async def complete_json(
        self,
        request: StructuredCompletionRequest,
    ) -> dict[str, object]:
        raise AssertionError("该测试不得调用模型")


@pytest.fixture
def source_path(tmp_path: Path) -> Path:
    repository_root = Path(__file__).resolve().parents[3]
    source = tmp_path / "mvp_source.csv"
    shutil.copy(repository_root / "backend/data/topic_decision/mvp_source.csv", source)
    return source


def test_get_workspace_never_calls_llm_and_returns_raw_boards(
    source_path: Path,
    tmp_path: Path,
) -> None:
    from app.modules.topic_decision.router import get_topic_decision_service
    from app.modules.topic_decision.service import TopicDecisionService

    class FailingLLMFactory:
        calls = 0

        def __call__(self, config: ResolvedAIConfig) -> LLMClient:
            self.calls += 1
            raise AssertionError("GET不得创建或调用模型客户端")

    factory = FailingLLMFactory()
    service = TopicDecisionService(
        source_path=source_path,
        cache_path=tmp_path / "workspace.json",
        config_provider=lambda: None,
        llm_factory=factory,
    )
    app.dependency_overrides[get_topic_decision_service] = lambda: service
    try:
        response = TestClient(app).get("/api/v1/topics/workspace")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["status"] == "empty"
    assert len(response.json()["ranking_boards"]) == 9
    assert all(len(board["items"]) == 10 for board in response.json()["ranking_boards"])
    assert response.json()["candidates"] == []
    assert factory.calls == 0


def test_rebuild_requires_explicit_ai_configuration(
    source_path: Path,
    tmp_path: Path,
) -> None:
    from app.modules.topic_decision.router import get_topic_decision_service
    from app.modules.topic_decision.service import TopicDecisionService

    service = TopicDecisionService(
        source_path=source_path,
        cache_path=tmp_path / "workspace.json",
        config_provider=lambda: None,
        llm_factory=lambda config: NoopLLMClient(),
    )
    app.dependency_overrides[get_topic_decision_service] = lambda: service
    try:
        response = TestClient(app).post("/api/v1/topics/rebuild")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "ai_not_configured"


def test_get_workspace_reports_invalid_source_data(
    source_path: Path,
    tmp_path: Path,
) -> None:
    from app.modules.topic_decision.router import get_topic_decision_service
    from app.modules.topic_decision.service import TopicDecisionService

    source_path.write_text(
        source_path.read_text(encoding="utf-8").replace(
            "rf-rec-010,redfruit,redfruit_recommend,work,10",
            "rf-rec-010,redfruit,redfruit_recommend,work,9",
            1,
        ),
        encoding="utf-8",
    )
    service = TopicDecisionService(
        source_path=source_path,
        cache_path=tmp_path / "workspace.json",
        config_provider=lambda: None,
        llm_factory=lambda config: NoopLLMClient(),
    )
    app.dependency_overrides[get_topic_decision_service] = lambda: service
    try:
        response = TestClient(app).get("/api/v1/topics/workspace")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_source_data"


class DeterministicLLMClient:
    def __init__(self) -> None:
        self.calls = 0

    async def complete_json(
        self,
        request: StructuredCompletionRequest,
    ) -> dict[str, object]:
        self.calls += 1
        if "候选信号：" in request.user:
            group_text, fact_text = request.user.split("候选信号：", 1)[1].split(
                "\n输入事实：", 1
            )
            groups = json.loads(group_text)
            facts = json.loads(fact_text)
            redfruit_id = next(
                fact["record_id"] for fact in facts if fact["source_platform"] == "redfruit"
            )
            douyin_id = next(
                fact["record_id"] for fact in facts if fact["source_platform"] == "douyin"
            )
            drafts: list[dict[str, object]] = []
            for group_index, group in enumerate(groups, start=1):
                for cut_index in (1, 2):
                    drafts.append(
                        {
                            "draft_id": f"draft-group-{group_index}-{cut_index}",
                            "title": f"演示候选{group_index}-{cut_index}",
                            "audience": group["audience"],
                            "primary_emotion": group["primary_emotion"],
                            "secondary_emotion": "爽感",
                            "mother_theme": group["mother_theme"],
                            "narrative_mechanism": "公开反击",
                            "protagonist_identity": "社区网格员",
                            "current_conflict": "拒绝替家人偿债后遭到公开指责",
                            "counter_action": "公开家庭账目并退出无底线兜底",
                            "long_track": "建立社区互助服务并重建个人生活",
                            "evidence_record_ids": [douyin_id, redfruit_id],
                        }
                    )
            return {"drafts": drafts}

        facts = json.loads(request.user.split("输入事实：", 1)[1])
        return {
            "analyses": [
                {
                    "record_id": fact["record_id"],
                    "audience": "25—40岁女性",
                    "primary_emotion": "共情",
                    "secondary_emotion": "爽感",
                    "mother_theme": "守护自己",
                    "mother_theme_status": "formal",
                    "core_conflict": "个人边界与家庭压力冲突",
                    "narrative_mechanism": "公开反击",
                    "reasoning": "标题与摘要共同呈现个人边界",
                    "evidence_record_ids": [fact["record_id"]],
                }
                for fact in facts
            ]
        }


def test_rebuild_writes_valid_cache_and_detects_source_changes(
    source_path: Path,
    tmp_path: Path,
) -> None:
    from app.modules.topic_decision.router import get_topic_decision_service
    from app.modules.topic_decision.service import TopicDecisionService

    config = ResolvedAIConfig(
        provider="openai_compatible",
        base_url="https://example.com/v1",
        model="test-model",
        api_key=SecretStr("test-secret"),
        timeout_seconds=60,
        source="local",
    )
    client = DeterministicLLMClient()
    cache_path = tmp_path / "workspace.json"
    service = TopicDecisionService(
        source_path=source_path,
        cache_path=cache_path,
        config_provider=lambda: config,
        llm_factory=lambda resolved: client,
    )
    app.dependency_overrides[get_topic_decision_service] = lambda: service
    test_client = TestClient(app)
    try:
        rebuild_response = test_client.post("/api/v1/topics/rebuild")
        source_path.write_text(
            source_path.read_text(encoding="utf-8").replace(
                "边界之上",
                "新的边界之上",
                1,
            ),
            encoding="utf-8",
        )
        stale_response = test_client.get("/api/v1/topics/workspace")
    finally:
        app.dependency_overrides.clear()

    assert rebuild_response.status_code == 200
    assert rebuild_response.json()["status"] == "ready"
    assert len(rebuild_response.json()["candidates"]) == 2
    assert cache_path.exists()
    assert client.calls == 10
    assert stale_response.json()["stale"] is True
    assert stale_response.json()["candidates"] == rebuild_response.json()["candidates"]


def test_failed_rebuild_preserves_previous_cache(
    source_path: Path,
    tmp_path: Path,
) -> None:
    from app.integrations.llm import LLMServiceError
    from app.modules.topic_decision.router import get_topic_decision_service
    from app.modules.topic_decision.service import TopicDecisionService

    config = ResolvedAIConfig(
        provider="openai_compatible",
        base_url="https://example.com/v1",
        model="test-model",
        api_key=SecretStr("test-secret"),
        timeout_seconds=60,
        source="local",
    )
    cache_path = tmp_path / "workspace.json"
    working_client = DeterministicLLMClient()
    service = TopicDecisionService(
        source_path=source_path,
        cache_path=cache_path,
        config_provider=lambda: config,
        llm_factory=lambda resolved: working_client,
    )
    app.dependency_overrides[get_topic_decision_service] = lambda: service
    test_client = TestClient(app)
    try:
        assert test_client.post("/api/v1/topics/rebuild").status_code == 200
        previous_cache = cache_path.read_text(encoding="utf-8")

        class FailingClient:
            async def complete_json(
                self,
                request: StructuredCompletionRequest,
            ) -> dict[str, object]:
                raise LLMServiceError("模型暂时不可用")

        service.llm_factory = lambda resolved: FailingClient()
        failed_response = test_client.post("/api/v1/topics/rebuild")
    finally:
        app.dependency_overrides.clear()

    assert failed_response.status_code == 502
    assert failed_response.json()["detail"]["previous_workspace_available"] is True
    assert cache_path.read_text(encoding="utf-8") == previous_cache


def test_rebuild_hides_model_validation_details(
    source_path: Path,
    tmp_path: Path,
) -> None:
    from app.modules.topic_decision.router import get_topic_decision_service
    from app.modules.topic_decision.service import TopicDecisionService

    class InvalidAnalysisClient:
        async def complete_json(
            self,
            request: StructuredCompletionRequest,
        ) -> dict[str, object]:
            facts = json.loads(request.user.split("输入事实：", 1)[1])
            return {
                "analyses": [
                    {
                        "record_id": fact["record_id"],
                        "audience": "25—40岁女性",
                        "primary_emotion": "共情",
                        "secondary_emotion": "爽感",
                        "mother_theme": "守护自己",
                        "mother_theme_status": "热度上升",
                        "core_conflict": "个人边界与家庭压力冲突",
                        "narrative_mechanism": "公开反击",
                        "reasoning": "标题与摘要共同呈现个人边界",
                        "evidence_record_ids": [fact["record_id"]],
                    }
                    for fact in facts
                ]
            }

    config = ResolvedAIConfig(
        provider="openai_compatible",
        base_url="https://example.com/v1",
        model="test-model",
        api_key=SecretStr("test-secret"),
        timeout_seconds=60,
        source="local",
    )
    service = TopicDecisionService(
        source_path=source_path,
        cache_path=tmp_path / "workspace.json",
        config_provider=lambda: config,
        llm_factory=lambda resolved: InvalidAnalysisClient(),
    )
    app.dependency_overrides[get_topic_decision_service] = lambda: service
    test_client = TestClient(app)
    try:
        response = test_client.post("/api/v1/topics/rebuild")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["message"] == "模型返回的结构化结果不符合契约，请重新分析"
    assert "pydantic.dev" not in detail["message"]
