import json
from collections import Counter, defaultdict

from pydantic import BaseModel, ConfigDict, ValidationError

from app.integrations.llm.base import LLMClient, StructuredCompletionRequest
from app.modules.topic_decision.schemas import (
    BoardType,
    RankingRecord,
    SignalSummary,
    SourcePlatform,
    TopicCandidateDraft,
    TopicSignalAnalysis,
)

ALLOWED_EMOTIONS = "仇恨、爽感、怜悯、好奇、虐恋、甜宠、共情"


class AnalysisBatchError(ValueError):
    pass


class CandidateBatchError(ValueError):
    pass


class AnalysisBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analyses: list[TopicSignalAnalysis]


class CandidateDraftBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drafts: list[TopicCandidateDraft]


async def analyze_records(
    records: list[RankingRecord],
    client: LLMClient,
) -> list[TopicSignalAnalysis]:
    records_by_board: dict[BoardType, list[RankingRecord]] = defaultdict(list)
    for record in records:
        records_by_board[record.board_type].append(record)

    analyses_by_id: dict[str, TopicSignalAnalysis] = {}
    for board in sorted(records_by_board, key=lambda item: item.value):
        board_records = sorted(records_by_board[board], key=lambda item: item.rank)
        payload = await client.complete_json(_build_analysis_request(board_records))
        try:
            batch = AnalysisBatch.model_validate(payload)
        except ValidationError as error:
            raise AnalysisBatchError(str(error)) from error
        _validate_batch_correspondence(board_records, batch.analyses)
        analyses_by_id.update((analysis.record_id, analysis) for analysis in batch.analyses)

    return [analyses_by_id[record.record_id] for record in records]


def _build_analysis_request(records: list[RankingRecord]) -> StructuredCompletionRequest:
    facts = [record.model_dump(mode="json") for record in records]
    return StructuredCompletionRequest(
        system=(
            "你是内容选题分析员。只根据输入事实逐条标注，不得生成或修改排名、链接、"
            f"指标。主情绪只能从以下枚举选择：{ALLOWED_EMOTIONS}。"
            "mother_theme_status只能是formal或candidate：formal表示正式母题，"
            "candidate表示待人工确认的新母题，不得填写热度或趋势描述。只返回JSON对象。"
        ),
        user=(
            "请返回 {\"analyses\": [...]}。每条必须包含record_id、audience、"
            "primary_emotion、secondary_emotion、mother_theme、mother_theme_status、"
            "core_conflict、narrative_mechanism、reasoning、evidence_record_ids。\n"
            f"输入事实：{json.dumps(facts, ensure_ascii=False)}"
        ),
    )


def _validate_batch_correspondence(
    records: list[RankingRecord],
    analyses: list[TopicSignalAnalysis],
) -> None:
    expected = {record.record_id for record in records}
    actual_counts = Counter(analysis.record_id for analysis in analyses)
    actual = set(actual_counts)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    duplicates = sorted(record_id for record_id, count in actual_counts.items() if count > 1)
    errors: list[str] = []
    if missing:
        errors.append(f"缺少记录: {', '.join(missing)}")
    if unknown:
        errors.append(f"未知记录: {', '.join(unknown)}")
    if duplicates:
        errors.append(f"重复记录: {', '.join(duplicates)}")
    for analysis in analyses:
        evidence = set(analysis.evidence_record_ids)
        if analysis.record_id not in evidence:
            errors.append(f"{analysis.record_id}的证据必须包含自身记录")
        invalid_evidence = sorted(evidence - expected)
        if invalid_evidence:
            errors.append(
                f"{analysis.record_id}引用未知证据: {', '.join(invalid_evidence)}"
            )
    if errors:
        raise AnalysisBatchError("；".join(errors))


async def generate_candidate_drafts(
    groups: list[SignalSummary],
    records: list[RankingRecord],
    client: LLMClient,
) -> list[TopicCandidateDraft]:
    record_by_id = {record.record_id: record for record in records}
    relevant_ids = {
        record_id for group in groups for record_id in group.evidence_record_ids
    }
    facts = [
        record_by_id[record_id].model_dump(mode="json")
        for record_id in sorted(relevant_ids)
        if record_id in record_by_id
    ]
    group_payload = [group.model_dump(mode="json") for group in groups]
    payload = await client.complete_json(
        StructuredCompletionRequest(
            system=(
                "你是漫剧选题策划。每个信号组生成两个不同人物切口，不得照搬真实人物或"
                "具体作品。只引用输入中的record_id，只返回JSON对象。"
            ),
            user=(
                "请返回 {\"drafts\": [...]}，每条包含draft_id、title、audience、"
                "primary_emotion、secondary_emotion、mother_theme、narrative_mechanism、"
                "protagonist_identity、current_conflict、counter_action、long_track、"
                "evidence_record_ids。每个信号组必须恰好生成2条。\n"
                f"候选信号：{json.dumps(group_payload, ensure_ascii=False)}\n"
                f"输入事实：{json.dumps(facts, ensure_ascii=False)}"
            ),
        )
    )
    try:
        batch = CandidateDraftBatch.model_validate(payload)
    except ValidationError as error:
        raise CandidateBatchError(str(error)) from error
    _validate_candidate_drafts(groups, batch.drafts, record_by_id)
    return batch.drafts


def _validate_candidate_drafts(
    groups: list[SignalSummary],
    drafts: list[TopicCandidateDraft],
    record_by_id: dict[str, RankingRecord],
) -> None:
    group_keys = {
        (group.audience, group.primary_emotion, group.mother_theme) for group in groups
    }
    draft_counts = Counter(
        (draft.audience, draft.primary_emotion, draft.mother_theme) for draft in drafts
    )
    errors: list[str] = []
    if set(draft_counts) - group_keys:
        errors.append("候选包含未知信号组")
    if any(draft_counts.get(group_key, 0) != 2 for group_key in group_keys):
        errors.append("每个信号组必须生成2个候选")
    for draft in drafts:
        evidence_records = [
            record_by_id[record_id]
            for record_id in draft.evidence_record_ids
            if record_id in record_by_id
        ]
        unknown_ids = sorted(set(draft.evidence_record_ids) - set(record_by_id))
        if unknown_ids:
            errors.append(f"{draft.draft_id}引用未知证据: {', '.join(unknown_ids)}")
        if not any(
            record.source_platform == SourcePlatform.DOUYIN for record in evidence_records
        ):
            errors.append(f"{draft.draft_id}缺少抖音社会需求证据")
        if not any(
            record.source_platform == SourcePlatform.REDFRUIT for record in evidence_records
        ):
            errors.append(f"{draft.draft_id}缺少红果内容证据")
    if errors:
        raise CandidateBatchError("；".join(errors))
