import asyncio
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from pydantic import SecretStr

from app.core.ai_config import ResolvedAIConfig
from app.modules.topic_decision.schemas import RankingRecord, SignalSummary


def make_record(record_id: str, rank: int = 1) -> RankingRecord:
    return RankingRecord(
        record_id=record_id,
        source_platform="redfruit",
        board_type="redfruit_hot_play",
        item_type="work",
        rank=rank,
        title=f"演示作品{rank}",
        summary=f"演示摘要{rank}",
        metric_name="play_count",
        metric_value=1000 - rank,
        metric_display=f"演示指数 {1000 - rank}",
        source_url=f"https://example.com/redfruit/hot/{rank}",
        collected_at=datetime(2026, 8, 26, 8, 0, tzinfo=UTC),
    )


def analysis_payload(record_id: str) -> dict[str, Any]:
    return {
        "record_id": record_id,
        "audience": "25—40岁女性",
        "primary_emotion": "共情",
        "secondary_emotion": "爽感",
        "mother_theme": "守护自己",
        "mother_theme_status": "formal",
        "core_conflict": "个人边界与家庭压力冲突",
        "narrative_mechanism": "公开反击",
        "reasoning": "标题和摘要都呈现个人边界",
        "evidence_record_ids": [record_id],
    }


def test_openai_compatible_client_streams_and_assembles_json_chunks() -> None:
    from app.integrations.llm.base import StructuredCompletionRequest
    from app.integrations.llm.openai_compatible import OpenAICompatibleClient

    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=(
                'data: {"choices":[{"delta":{"reasoning_content":"分析中"}}]}\n\n'
                'data: {"choices":[{"delta":{"content":"{\\"record_id\\":"}}]}\n\n'
                'data: {"choices":[{"delta":{"content":"\\"rf-hot-001\\"}"}}]}\n\n'
                "data: [DONE]\n\n"
            ),
        )

    config = ResolvedAIConfig(
        provider="openai_compatible",
        base_url="https://example.com/v1",
        model="test-model",
        api_key=SecretStr("test-secret"),
        timeout_seconds=60,
        source="local",
    )
    client = OpenAICompatibleClient(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(
        client.complete_json(
            StructuredCompletionRequest(system="只返回JSON", user="分析rf-hot-001")
        )
    )

    request = captured[0]
    assert request.url == "https://example.com/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer test-secret"
    assert result == {"record_id": "rf-hot-001"}
    assert b'"temperature":0' in request.content
    assert b'"stream":true' in request.content


def test_analysis_request_defines_mother_theme_status_semantics() -> None:
    from app.modules.topic_decision.analysis_service import _build_analysis_request

    request = _build_analysis_request([make_record("rf-hot-001")])

    assert "mother_theme_status只能是formal或candidate" in request.system
    assert "formal表示正式母题" in request.system
    assert "candidate表示待人工确认的新母题" in request.system
    assert "不得填写热度或趋势描述" in request.system


def test_analyze_records_requires_exact_batch_correspondence() -> None:
    from app.modules.topic_decision.analysis_service import (
        AnalysisBatchError,
        analyze_records,
    )

    class IncompleteClient:
        async def complete_json(self, request: object) -> dict[str, Any]:
            return {"analyses": [analysis_payload("rf-hot-001")]}

    records = [make_record("rf-hot-001", 1), make_record("rf-hot-002", 2)]

    with pytest.raises(AnalysisBatchError, match="缺少记录: rf-hot-002"):
        asyncio.run(analyze_records(records, IncompleteClient()))


def test_analyze_records_rejects_extra_model_fields() -> None:
    from app.modules.topic_decision.analysis_service import (
        AnalysisBatchError,
        analyze_records,
    )

    payload = analysis_payload("rf-hot-001")
    payload["invented_score"] = 99

    class ExtraFieldClient:
        async def complete_json(self, request: object) -> dict[str, Any]:
            return {"analyses": [payload]}

    with pytest.raises(AnalysisBatchError, match="invented_score"):
        asyncio.run(analyze_records([make_record("rf-hot-001")], ExtraFieldClient()))


def test_generate_candidate_drafts_requires_two_per_group() -> None:
    from app.modules.topic_decision.analysis_service import (
        CandidateBatchError,
        generate_candidate_drafts,
    )

    group = SignalSummary(
        key="25—40岁女性|共情|守护自己",
        audience="25—40岁女性",
        primary_emotion="共情",
        mother_theme="守护自己",
        raw_social_points=10,
        raw_content_points=8,
        social_heat=100,
        content_heat=80,
        sample_count=2,
        evidence_record_ids=["dy-social-001", "rf-hot-001"],
    )
    draft = {
        "draft_id": "draft-boundary-001",
        "title": "消失的家庭群管理员",
        "audience": "25—40岁女性",
        "primary_emotion": "共情",
        "secondary_emotion": "爽感",
        "mother_theme": "守护自己",
        "narrative_mechanism": "公开反击",
        "protagonist_identity": "社区网格员",
        "current_conflict": "拒绝替家人偿债后遭到公开指责",
        "counter_action": "公开家庭账目并退出无底线兜底",
        "long_track": "建立社区互助服务并重建个人生活",
        "evidence_record_ids": ["dy-social-001", "rf-hot-001"],
    }

    class OneDraftClient:
        async def complete_json(self, request: object) -> dict[str, Any]:
            return {"drafts": [draft]}

    records = [
        make_record("rf-hot-001"),
        RankingRecord.model_validate(
            {
                **make_record("dy-social-001").model_dump(),
                "source_platform": "douyin",
                "board_type": "douyin_social",
                "item_type": "hot_topic",
            }
        ),
    ]

    with pytest.raises(CandidateBatchError, match="每个信号组必须生成2个候选"):
        asyncio.run(generate_candidate_drafts([group], records, OneDraftClient()))
