import json
from collections import Counter, defaultdict

from pydantic import BaseModel, ConfigDict, ValidationError

from app.integrations.llm.base import LLMClient, StructuredCompletionRequest
from app.modules.topic_decision.schemas import BoardType, RankingRecord, TopicSignalAnalysis

ALLOWED_EMOTIONS = "仇恨、爽感、怜悯、好奇、虐恋、甜宠、共情"


class AnalysisBatchError(ValueError):
    pass


class AnalysisBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analyses: list[TopicSignalAnalysis]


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
            f"指标。主情绪只能从以下枚举选择：{ALLOWED_EMOTIONS}。只返回JSON对象。"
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
