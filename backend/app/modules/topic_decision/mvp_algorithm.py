from collections.abc import Mapping
from dataclasses import dataclass, field
from statistics import fmean

from app.modules.topic_decision.schemas import (
    BoardType,
    Emotion,
    FutureWindowResult,
    ItemType,
    RankingRecord,
    SaturationResult,
    SignalSummary,
    SourcePlatform,
    TopicCandidateDraft,
    TopicSignalAnalysis,
)

GROWTH_BOARDS = (
    BoardType.REDFRUIT_RISING,
    BoardType.REDFRUIT_NEW,
    BoardType.REDFRUIT_SEARCH,
)
MATURE_BOARDS = (
    BoardType.REDFRUIT_HOT_PLAY,
    BoardType.REDFRUIT_RECOMMEND,
)


@dataclass(slots=True)
class _SignalAccumulator:
    audience: str
    primary_emotion: Emotion
    mother_theme: str
    raw_social_points: float = 0
    raw_content_points: float = 0
    evidence_record_ids: list[str] = field(default_factory=list)


def rank_points(rank: int) -> int:
    if rank < 1 or rank > 10:
        raise ValueError("榜单排名必须在1至10之间")
    return 11 - rank


def calculate_signal_summaries(
    records: list[RankingRecord],
    analyses: list[TopicSignalAnalysis],
) -> list[SignalSummary]:
    analyses_by_id = {analysis.record_id: analysis for analysis in analyses}
    accumulators: dict[tuple[str, Emotion, str], _SignalAccumulator] = {}
    for record in records:
        if record.item_type == ItemType.ACTOR:
            continue
        analysis = analyses_by_id[record.record_id]
        group_key = (analysis.audience, analysis.primary_emotion, analysis.mother_theme)
        accumulator = accumulators.setdefault(
            group_key,
            _SignalAccumulator(
                audience=analysis.audience,
                primary_emotion=analysis.primary_emotion,
                mother_theme=analysis.mother_theme,
            ),
        )
        points = rank_points(record.rank)
        if record.source_platform == SourcePlatform.DOUYIN:
            accumulator.raw_social_points += points
        else:
            accumulator.raw_content_points += points
        accumulator.evidence_record_ids.append(record.record_id)

    max_social = max(
        (accumulator.raw_social_points for accumulator in accumulators.values()),
        default=0,
    )
    max_content = max(
        (accumulator.raw_content_points for accumulator in accumulators.values()),
        default=0,
    )
    summaries = [
        SignalSummary(
            key=f"{item.audience}|{item.primary_emotion.value}|{item.mother_theme}",
            audience=item.audience,
            primary_emotion=item.primary_emotion,
            mother_theme=item.mother_theme,
            raw_social_points=item.raw_social_points,
            raw_content_points=item.raw_content_points,
            social_heat=_relative_heat(item.raw_social_points, max_social),
            content_heat=_relative_heat(item.raw_content_points, max_content),
            sample_count=len(item.evidence_record_ids),
            evidence_record_ids=item.evidence_record_ids,
        )
        for item in accumulators.values()
    ]
    return sorted(
        summaries,
        key=lambda item: (-item.social_heat, -item.content_heat, item.key),
    )


def _relative_heat(raw_points: float, maximum: float) -> int:
    if maximum <= 0:
        return 0
    return round(100 * raw_points / maximum)


def find_similar_redfruit_records(
    records: list[RankingRecord],
    analyses: list[TopicSignalAnalysis],
    draft: TopicCandidateDraft,
) -> list[RankingRecord]:
    analyses_by_id = {analysis.record_id: analysis for analysis in analyses}
    similar: list[RankingRecord] = []
    for record in records:
        if (
            record.source_platform != SourcePlatform.REDFRUIT
            or record.item_type == ItemType.ACTOR
        ):
            continue
        analysis = analyses_by_id[record.record_id]
        match_count = sum(
            (
                analysis.audience == draft.audience,
                analysis.primary_emotion == draft.primary_emotion,
                analysis.mother_theme == draft.mother_theme,
                analysis.narrative_mechanism == draft.narrative_mechanism,
            )
        )
        if match_count >= 3:
            similar.append(record)
    return similar


def calculate_saturation(
    records: list[RankingRecord],
    similar_records: list[RankingRecord],
) -> SaturationResult:
    content_records = [
        record
        for record in records
        if record.source_platform == SourcePlatform.REDFRUIT
        and record.item_type != ItemType.ACTOR
    ]
    valid_boards = {record.board_type for record in content_records}
    similar_ids = {record.record_id for record in similar_records}
    similar_content = [record for record in content_records if record.record_id in similar_ids]
    similar_boards = {record.board_type for record in similar_content}
    board_coverage = len(similar_boards) / len(valid_boards) if valid_boards else 0
    total_points = sum(rank_points(record.rank) for record in content_records)
    similar_points = sum(rank_points(record.rank) for record in similar_content)
    rank_pressure = similar_points / total_points if total_points else 0
    score = round(100 * (0.5 * board_coverage + 0.5 * rank_pressure))
    level = "low" if score <= 34 else "medium" if score <= 64 else "high"
    return SaturationResult(
        board_coverage=board_coverage,
        rank_pressure=rank_pressure,
        score=score,
        level=level,
    )


def priority_score(
    social_heat: int,
    content_heat: int,
    story_completeness: int,
    evidence_coverage: int,
    saturation: int,
) -> int:
    value = (
        0.4 * social_heat
        + 0.2 * content_heat
        + 0.2 * story_completeness
        + 0.2 * evidence_coverage
        - 0.2 * max(saturation - 50, 0)
    )
    return round(min(100, max(0, value)))


def is_formal_candidate(
    social_heat: int,
    story_completeness: int,
    evidence_coverage: int,
) -> bool:
    return social_heat >= 50 and story_completeness >= 80 and evidence_coverage >= 75


def story_completeness(draft: TopicCandidateDraft) -> int:
    fields = (
        draft.audience,
        draft.protagonist_identity,
        draft.current_conflict,
        draft.counter_action,
        draft.long_track,
    )
    return 20 * sum(bool(value.strip()) for value in fields)


def evidence_coverage(
    evidence_records: list[RankingRecord],
    *,
    counter_search_completed: bool,
) -> int:
    has_social = any(
        record.source_platform == SourcePlatform.DOUYIN for record in evidence_records
    )
    has_content = any(
        record.source_platform == SourcePlatform.REDFRUIT
        and record.item_type != ItemType.ACTOR
        for record in evidence_records
    )
    has_link = any(record.source_url is not None for record in evidence_records)
    return 25 * sum((has_social, has_content, has_link, counter_search_completed))


def future_window(
    evidence_coverage: int,
    saturation: int,
    board_heats: Mapping[str, int],
) -> FutureWindowResult:
    if evidence_coverage < 75:
        return FutureWindowResult(
            label="证据不足",
            trend_gap=None,
            reasoning="证据覆盖度低于75，暂不判断行动窗口。",
        )
    growth_signal = fmean(board_heats.get(board.value, 0) for board in GROWTH_BOARDS)
    mature_signal = fmean(board_heats.get(board.value, 0) for board in MATURE_BOARDS)
    trend_gap = growth_signal - mature_signal
    if trend_gap <= -20 or saturation >= 65:
        label = "未来0～2周"
    elif trend_gap >= 20 and saturation < 50:
        label = "未来4～8周"
    else:
        label = "未来2～4周"
    return FutureWindowResult(
        label=label,
        trend_gap=round(trend_gap, 2),
        reasoning=(
            f"基于榜单结构推理：增长信号{growth_signal:.1f}，成熟信号"
            f"{mature_signal:.1f}，差值{trend_gap:.1f}，饱和度{saturation}。"
        ),
    )
