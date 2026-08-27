from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import CreatedAt, UpdatedAt, UUIDPrimaryKey


class AnalysisRun(Base):
    __tablename__ = "analysis_run"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_analysis_run_idempotency_key"),
        CheckConstraint(
            "analysis_type IN ('topic_decision', 'material_parse', 'work_analysis')",
            name="ck_analysis_run_type",
        ),
        CheckConstraint(
            "num_nonnulls(source_batch_id, work_id, content_asset_id) = 1",
            name="ck_analysis_run_single_target",
        ),
        CheckConstraint(
            "(analysis_type = 'topic_decision' AND source_batch_id IS NOT NULL) OR "
            "(analysis_type = 'material_parse' AND content_asset_id IS NOT NULL) OR "
            "(analysis_type = 'work_analysis' AND work_id IS NOT NULL)",
            name="ck_analysis_run_target_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'succeeded', 'failed')",
            name="ck_analysis_run_status",
        ),
        CheckConstraint(
            "NOT is_current OR status = 'succeeded'",
            name="ck_analysis_run_current_succeeded",
        ),
        CheckConstraint(
            "btrim(analysis_type) <> '' AND btrim(scope_key) <> '' "
            "AND btrim(idempotency_key) <> '' AND btrim(status) <> '' "
            "AND btrim(prompt_version) <> '' AND btrim(output_schema_version) <> ''",
            name="ck_analysis_run_required_text",
        ),
        Index(
            "uq_analysis_run_running_scope",
            "analysis_type",
            "scope_key",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
        Index(
            "uq_analysis_run_current_scope",
            "analysis_type",
            "scope_key",
            unique=True,
            postgresql_where=text("is_current"),
        ),
        {"schema": "kb_analysis"},
    )

    id: Mapped[UUIDPrimaryKey]
    analysis_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scope_key: Mapped[str] = mapped_column(String(200), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    source_batch_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_source.source_batch.id", ondelete="RESTRICT")
    )
    work_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_content.work.id", ondelete="RESTRICT")
    )
    content_asset_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_content.content_asset.id", ondelete="RESTRICT")
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'pending'"),
    )
    calculation_version: Mapped[str | None] = mapped_column(String(50))
    model_provider: Mapped[str | None] = mapped_column(String(50))
    model_name: Mapped[str | None] = mapped_column(String(120))
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)
    output_schema_version: Mapped[str] = mapped_column(String(50), nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    requested_by: Mapped[str | None] = mapped_column(String(100))
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_message: Mapped[str | None] = mapped_column(String(2000))
    created_at: Mapped[CreatedAt]
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[UpdatedAt]


class TopicSignal(Base):
    __tablename__ = "topic_signal"
    __table_args__ = (
        UniqueConstraint(
            "analysis_run_id",
            "ranking_observation_id",
            name="uq_topic_signal_run_observation",
        ),
        CheckConstraint(
            "primary_emotion IN ('仇恨', '爽感', '怜悯', '好奇', '虐恋', '甜宠', '共情')",
            name="ck_topic_signal_primary_emotion",
        ),
        CheckConstraint(
            "secondary_emotion IS NULL OR secondary_emotion IN "
            "('仇恨', '爽感', '怜悯', '好奇', '虐恋', '甜宠', '共情')",
            name="ck_topic_signal_secondary_emotion",
        ),
        CheckConstraint(
            "secondary_emotion IS NULL OR secondary_emotion <> primary_emotion",
            name="ck_topic_signal_distinct_emotions",
        ),
        CheckConstraint(
            "mother_theme_status IN ('formal', 'candidate')",
            name="ck_topic_signal_mother_theme_status",
        ),
        CheckConstraint(
            "review_status IN ('pending', 'confirmed', 'edited', 'rejected')",
            name="ck_topic_signal_review_status",
        ),
        CheckConstraint(
            "(review_status = 'pending' AND reviewed_by IS NULL AND reviewed_at IS NULL) OR "
            "(review_status <> 'pending' AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="ck_topic_signal_review_fields",
        ),
        CheckConstraint(
            "jsonb_typeof(raw_output) = 'object'",
            name="ck_topic_signal_raw_output_object",
        ),
        CheckConstraint(
            "btrim(audience) <> '' AND btrim(primary_emotion) <> '' "
            "AND btrim(mother_theme) <> '' AND btrim(mother_theme_status) <> '' "
            "AND btrim(core_conflict) <> '' AND btrim(narrative_mechanism) <> '' "
            "AND btrim(reasoning) <> '' AND btrim(review_status) <> ''",
            name="ck_topic_signal_required_text",
        ),
        {"schema": "kb_analysis"},
    )

    id: Mapped[UUIDPrimaryKey]
    analysis_run_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_analysis.analysis_run.id", ondelete="RESTRICT"),
        nullable=False,
    )
    ranking_observation_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_source.ranking_observation.id", ondelete="RESTRICT"),
        nullable=False,
    )
    audience: Mapped[str] = mapped_column(String(120), nullable=False)
    primary_emotion: Mapped[str] = mapped_column(String(16), nullable=False)
    secondary_emotion: Mapped[str | None] = mapped_column(String(16))
    mother_theme: Mapped[str] = mapped_column(String(80), nullable=False)
    mother_theme_status: Mapped[str] = mapped_column(String(16), nullable=False)
    core_conflict: Mapped[str] = mapped_column(String(240), nullable=False)
    narrative_mechanism: Mapped[str] = mapped_column(String(160), nullable=False)
    reasoning: Mapped[str] = mapped_column(String(500), nullable=False)
    review_status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'pending'"),
    )
    reviewed_by: Mapped[str | None] = mapped_column(String(100))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_output: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]
