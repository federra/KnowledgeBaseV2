from enum import StrEnum
from typing import Literal, Self

from pydantic import AnyHttpUrl, AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class ModuleOverview(BaseModel):
    module: Literal["topic-decision"]
    status: Literal["ready"]


class SourcePlatform(StrEnum):
    REDFRUIT = "redfruit"
    DOUYIN = "douyin"


class BoardType(StrEnum):
    REDFRUIT_RECOMMEND = "redfruit_recommend"
    REDFRUIT_HOT_PLAY = "redfruit_hot_play"
    REDFRUIT_RISING = "redfruit_rising"
    REDFRUIT_NEW = "redfruit_new"
    REDFRUIT_SEARCH = "redfruit_search"
    REDFRUIT_ACTOR = "redfruit_actor"
    DOUYIN_HOT = "douyin_hot"
    DOUYIN_SOCIAL = "douyin_social"
    DOUYIN_ENTERTAINMENT = "douyin_entertainment"


class ItemType(StrEnum):
    WORK = "work"
    HOT_TOPIC = "hot_topic"
    ACTOR = "actor"


class Emotion(StrEnum):
    HATRED = "仇恨"
    SATISFACTION = "爽感"
    PITY = "怜悯"
    CURIOSITY = "好奇"
    SAD_ROMANCE = "虐恋"
    SWEET_ROMANCE = "甜宠"
    EMPATHY = "共情"


class MotherThemeStatus(StrEnum):
    FORMAL = "formal"
    CANDIDATE = "candidate"


class RankingRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=80)
    source_platform: SourcePlatform
    board_type: BoardType
    item_type: ItemType
    rank: int = Field(ge=1, le=10)
    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1, max_length=500)
    metric_name: str = Field(min_length=1, max_length=80)
    metric_value: float | None = None
    metric_display: str = Field(max_length=120)
    source_url: AnyHttpUrl | None = None
    collected_at: AwareDatetime

    @model_validator(mode="after")
    def validate_board_semantics(self) -> Self:
        expected_platform = (
            SourcePlatform.REDFRUIT
            if self.board_type.value.startswith("redfruit_")
            else SourcePlatform.DOUYIN
        )
        if self.source_platform != expected_platform:
            raise ValueError("榜单类型与来源平台不一致")
        if self.board_type == BoardType.REDFRUIT_ACTOR and self.item_type != ItemType.ACTOR:
            raise ValueError("演员榜只能包含actor条目")
        if self.board_type != BoardType.REDFRUIT_ACTOR and self.item_type == ItemType.ACTOR:
            raise ValueError("非演员榜不得包含actor条目")
        return self


class TopicSignalAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=80)
    audience: str = Field(min_length=1, max_length=120)
    primary_emotion: Emotion
    secondary_emotion: Emotion | None
    mother_theme: str = Field(min_length=1, max_length=80)
    mother_theme_status: MotherThemeStatus
    core_conflict: str = Field(min_length=1, max_length=240)
    narrative_mechanism: str = Field(min_length=1, max_length=160)
    reasoning: str = Field(min_length=1, max_length=500)
    evidence_record_ids: list[str] = Field(min_length=1)


class TopicCandidateDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    draft_id: str = Field(pattern=r"^draft-[a-z0-9-]+$")
    title: str = Field(min_length=1, max_length=120)
    audience: str = Field(min_length=1, max_length=120)
    primary_emotion: Emotion
    secondary_emotion: Emotion | None
    mother_theme: str = Field(min_length=1, max_length=80)
    narrative_mechanism: str = Field(min_length=1, max_length=160)
    protagonist_identity: str = Field(min_length=1, max_length=160)
    current_conflict: str = Field(min_length=1, max_length=240)
    counter_action: str = Field(min_length=1, max_length=240)
    long_track: str = Field(min_length=1, max_length=240)
    evidence_record_ids: list[str] = Field(min_length=2)


class SignalSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    audience: str
    primary_emotion: Emotion
    mother_theme: str
    raw_social_points: float = Field(ge=0)
    raw_content_points: float = Field(ge=0)
    social_heat: int = Field(ge=0, le=100)
    content_heat: int = Field(ge=0, le=100)
    sample_count: int = Field(ge=1)
    evidence_record_ids: list[str] = Field(min_length=1)


class SaturationResult(BaseModel):
    board_coverage: float = Field(ge=0, le=1)
    rank_pressure: float = Field(ge=0, le=1)
    score: int = Field(ge=0, le=100)
    level: Literal["low", "medium", "high"]


class FutureWindowResult(BaseModel):
    label: Literal["证据不足", "未来4～8周", "未来2～4周", "未来0～2周"]
    trend_gap: float | None
    reasoning: str


class RankingBoardItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str
    rank: int = Field(ge=1, le=10)
    title: str
    summary: str
    metric_display: str
    source_url: AnyHttpUrl | None
    collected_at: AwareDatetime
    is_demo: bool


class RankingBoard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    board_type: BoardType
    label: str
    items: list[RankingBoardItem] = Field(min_length=1, max_length=10)


class EvidenceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str
    source_platform: SourcePlatform
    board_type: BoardType
    rank: int = Field(ge=1, le=10)
    title: str
    summary: str
    source_url: AnyHttpUrl | None
    collected_at: AwareDatetime


class MetricExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric: str
    value: float = Field(ge=0, le=100)
    formula: str
    reasoning: str
    evidence_record_ids: list[str]


class TopicCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^topic-[a-z0-9-]+$")
    title: str
    audience: str
    primary_emotion: Emotion
    secondary_emotion: Emotion | None
    mother_theme: str
    narrative_mechanism: str
    protagonist_identity: str
    current_conflict: str
    counter_action: str
    long_track: str
    social_heat: int = Field(ge=0, le=100)
    content_heat: int = Field(ge=0, le=100)
    story_completeness: int = Field(ge=0, le=100)
    evidence_coverage: int = Field(ge=0, le=100)
    saturation_score: int = Field(ge=0, le=100)
    saturation_level: Literal["low", "medium", "high"]
    priority_score: int = Field(ge=0, le=100)
    future_window: Literal["证据不足", "未来4～8周", "未来2～4周", "未来0～2周"]
    future_window_reasoning: str
    metric_explanations: list[MetricExplanation] = Field(min_length=1)
    positive_evidence: list[EvidenceRecord] = Field(min_length=1)
    negative_evidence: list[EvidenceRecord]
    counter_evidence_status: Literal["found", "not_found", "insufficient"]
    similar_works: list[str]


class TopicWorkspace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "empty"]
    ranking_boards: list[RankingBoard]
    signal_summaries: list[SignalSummary]
    candidates: list[TopicCandidate]
    selected_id: str | None
    calculation_version: Literal["topic-mvp-v1"] = "topic-mvp-v1"
    source_hash: str
    generated_at: AwareDatetime | None
    stale: bool
    is_demo: bool
