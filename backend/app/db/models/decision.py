from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import CreatedAt, UpdatedAt, UUIDPrimaryKey


class TopicCandidate(Base):
    __tablename__ = "topic_candidate"
    __table_args__ = (
        UniqueConstraint("analysis_run_id", "candidate_key", name="uq_topic_candidate_run_key"),
        CheckConstraint(
            "candidate_key ~ '^topic-[a-z0-9-]+$'",
            name="ck_topic_candidate_key_format",
        ),
        CheckConstraint(
            "jsonb_typeof(base_desires) = 'array' "
            "AND jsonb_array_length(base_desires) BETWEEN 1 AND 4 "
            "AND NOT jsonb_path_exists(base_desires, "
            '\'$[*] ? (@.type() != "string" || @ like_regex "^\\\\s*$")\')',
            name="ck_topic_candidate_base_desires",
        ),
        CheckConstraint(
            "primary_emotion IN ('仇恨', '爽感', '怜悯', '好奇', '虐恋', '甜宠', '共情')",
            name="ck_topic_candidate_primary_emotion",
        ),
        CheckConstraint(
            "secondary_emotion IS NULL OR secondary_emotion IN "
            "('仇恨', '爽感', '怜悯', '好奇', '虐恋', '甜宠', '共情')",
            name="ck_topic_candidate_secondary_emotion",
        ),
        CheckConstraint(
            "secondary_emotion IS NULL OR secondary_emotion <> primary_emotion",
            name="ck_topic_candidate_distinct_emotions",
        ),
        CheckConstraint(
            "social_heat BETWEEN 0 AND 100 "
            "AND content_heat BETWEEN 0 AND 100 "
            "AND story_completeness BETWEEN 0 AND 100 "
            "AND evidence_coverage BETWEEN 0 AND 100 "
            "AND saturation_score BETWEEN 0 AND 100 "
            "AND priority_score BETWEEN 0 AND 100",
            name="ck_topic_candidate_scores",
        ),
        CheckConstraint(
            "(saturation_score BETWEEN 0 AND 34 AND saturation_level = 'low') OR "
            "(saturation_score BETWEEN 35 AND 64 AND saturation_level = 'medium') OR "
            "(saturation_score BETWEEN 65 AND 100 AND saturation_level = 'high')",
            name="ck_topic_candidate_saturation_level",
        ),
        CheckConstraint(
            "future_window IN ('insufficient', 'weeks_4_8', 'weeks_2_4', 'weeks_0_2')",
            name="ck_topic_candidate_future_window",
        ),
        CheckConstraint(
            "counter_evidence_status IN ('found', 'not_found', 'insufficient')",
            name="ck_topic_candidate_counter_evidence_status",
        ),
        CheckConstraint(
            "eligibility_status IN ('eligible', 'ineligible')",
            name="ck_topic_candidate_eligibility_status",
        ),
        CheckConstraint(
            "jsonb_typeof(eligibility_reasons) = 'array'",
            name="ck_topic_candidate_eligibility_reasons_array",
        ),
        CheckConstraint(
            "jsonb_typeof(metric_explanations) = 'array'",
            name="ck_topic_candidate_metric_explanations_array",
        ),
        CheckConstraint(
            "candidate_status IN ('generated', 'shortlisted', 'rejected')",
            name="ck_topic_candidate_status",
        ),
        CheckConstraint(
            "eligibility_status = 'eligible' OR candidate_status <> 'shortlisted'",
            name="ck_topic_candidate_shortlist_eligibility",
        ),
        CheckConstraint(
            "(candidate_status = 'generated' AND reviewed_by IS NULL AND reviewed_at IS NULL) OR "
            "(candidate_status <> 'generated' AND reviewed_by IS NOT NULL "
            "AND reviewed_at IS NOT NULL)",
            name="ck_topic_candidate_review_fields",
        ),
        CheckConstraint(
            "jsonb_typeof(raw_output) = 'object'",
            name="ck_topic_candidate_raw_output_object",
        ),
        CheckConstraint(
            "btrim(candidate_key) <> '' AND btrim(title) <> '' "
            "AND btrim(audience) <> '' AND btrim(primary_emotion) <> '' "
            "AND btrim(emotion_experience) <> '' AND btrim(mother_theme) <> '' "
            "AND btrim(genre_shell) <> '' AND btrim(narrative_mechanism) <> '' "
            "AND btrim(protagonist_identity) <> '' AND btrim(current_conflict) <> '' "
            "AND btrim(counter_action) <> '' AND btrim(long_track) <> '' "
            "AND btrim(ultimate_payoff) <> '' AND btrim(logline) <> '' "
            "AND btrim(differentiation_mechanism) <> '' "
            "AND btrim(saturation_level) <> '' AND btrim(future_window) <> '' "
            "AND btrim(future_window_reasoning) <> '' "
            "AND btrim(counter_evidence_status) <> '' "
            "AND btrim(eligibility_status) <> '' AND btrim(candidate_status) <> ''",
            name="ck_topic_candidate_required_text",
        ),
        Index(
            "ix_topic_candidate_run_eligibility_priority",
            "analysis_run_id",
            "eligibility_status",
            desc("priority_score"),
        ),
        {"schema": "kb_decision"},
    )

    id: Mapped[UUIDPrimaryKey]
    analysis_run_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_analysis.analysis_run.id", ondelete="RESTRICT"), nullable=False
    )
    candidate_key: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    audience: Mapped[str] = mapped_column(String(120), nullable=False)
    base_desires: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    primary_emotion: Mapped[str] = mapped_column(String(16), nullable=False)
    secondary_emotion: Mapped[str | None] = mapped_column(String(16))
    emotion_experience: Mapped[str] = mapped_column(String(200), nullable=False)
    mother_theme: Mapped[str] = mapped_column(String(80), nullable=False)
    genre_shell: Mapped[str] = mapped_column(String(120), nullable=False)
    narrative_mechanism: Mapped[str] = mapped_column(String(160), nullable=False)
    protagonist_identity: Mapped[str] = mapped_column(String(200), nullable=False)
    current_conflict: Mapped[str] = mapped_column(String(240), nullable=False)
    counter_action: Mapped[str] = mapped_column(String(240), nullable=False)
    long_track: Mapped[str] = mapped_column(String(240), nullable=False)
    ultimate_payoff: Mapped[str] = mapped_column(String(240), nullable=False)
    logline: Mapped[str] = mapped_column(String(500), nullable=False)
    differentiation_mechanism: Mapped[str] = mapped_column(String(300), nullable=False)
    social_heat: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    content_heat: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    story_completeness: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    evidence_coverage: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    saturation_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    saturation_level: Mapped[str] = mapped_column(String(16), nullable=False)
    priority_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    future_window: Mapped[str] = mapped_column(String(24), nullable=False)
    future_window_reasoning: Mapped[str] = mapped_column(String(500), nullable=False)
    counter_evidence_status: Mapped[str] = mapped_column(String(16), nullable=False)
    eligibility_status: Mapped[str] = mapped_column(String(16), nullable=False)
    eligibility_reasons: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    metric_explanations: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    candidate_status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'generated'")
    )
    review_note: Mapped[str | None] = mapped_column(String(1000))
    reviewed_by: Mapped[str | None] = mapped_column(String(100))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_output: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]


class CandidateEvidence(Base):
    __tablename__ = "candidate_evidence"
    __table_args__ = (
        CheckConstraint(
            "evidence_type IN ('positive', 'negative', 'similar_work')",
            name="ck_candidate_evidence_type",
        ),
        CheckConstraint(
            "num_nonnulls(ranking_observation_id, work_id, content_asset_id) = 1",
            name="ck_candidate_evidence_single_target",
        ),
        CheckConstraint(
            "jsonb_typeof(locator) = 'object'",
            name="ck_candidate_evidence_locator_object",
        ),
        CheckConstraint("sort_order >= 0", name="ck_candidate_evidence_sort_order"),
        Index(
            "uq_candidate_evidence_observation",
            "candidate_id",
            "ranking_observation_id",
            unique=True,
            postgresql_where=text("ranking_observation_id IS NOT NULL"),
        ),
        Index(
            "uq_candidate_evidence_work",
            "candidate_id",
            "work_id",
            unique=True,
            postgresql_where=text("work_id IS NOT NULL"),
        ),
        Index(
            "uq_candidate_evidence_asset",
            "candidate_id",
            "content_asset_id",
            unique=True,
            postgresql_where=text("content_asset_id IS NOT NULL"),
        ),
        Index(
            "ix_candidate_evidence_candidate_sort_order",
            "candidate_id",
            "sort_order",
        ),
        {"schema": "kb_decision"},
    )

    id: Mapped[UUIDPrimaryKey]
    candidate_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_decision.topic_candidate.id", ondelete="RESTRICT"), nullable=False
    )
    evidence_type: Mapped[str] = mapped_column(String(20), nullable=False)
    ranking_observation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_source.ranking_observation.id", ondelete="RESTRICT")
    )
    work_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_content.work.id", ondelete="RESTRICT")
    )
    content_asset_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_content.content_asset.id", ondelete="RESTRICT")
    )
    locator: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    note: Mapped[str | None] = mapped_column(String(500))
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"))
    created_at: Mapped[CreatedAt]


class SelectedTopic(Base):
    __tablename__ = "selected_topic"
    __table_args__ = (
        CheckConstraint(
            "selection_status IN ('active', 'cancelled')",
            name="ck_selected_topic_status",
        ),
        CheckConstraint(
            "(selection_status = 'active' AND cancelled_by IS NULL "
            "AND cancelled_at IS NULL AND cancellation_note IS NULL) OR "
            "(selection_status = 'cancelled' AND cancelled_by IS NOT NULL "
            "AND cancelled_at IS NOT NULL)",
            name="ck_selected_topic_status_fields",
        ),
        CheckConstraint(
            "btrim(selection_status) <> '' AND btrim(selected_by) <> ''",
            name="ck_selected_topic_required_text",
        ),
        Index(
            "uq_selected_topic_active_candidate",
            "candidate_id",
            unique=True,
            postgresql_where=text("selection_status = 'active'"),
        ),
        Index(
            "ix_selected_topic_status_selected_at",
            "selection_status",
            desc("selected_at"),
        ),
        {"schema": "kb_decision"},
    )

    id: Mapped[UUIDPrimaryKey]
    candidate_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_decision.topic_candidate.id", ondelete="RESTRICT"), nullable=False
    )
    selection_status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'active'")
    )
    selected_by: Mapped[str] = mapped_column(String(100), nullable=False)
    selected_at: Mapped[CreatedAt]
    selection_note: Mapped[str | None] = mapped_column(String(1000))
    cancelled_by: Mapped[str | None] = mapped_column(String(100))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancellation_note: Mapped[str | None] = mapped_column(String(1000))
    updated_at: Mapped[UpdatedAt]
