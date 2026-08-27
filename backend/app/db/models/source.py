from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import CreatedAt, UpdatedAt, UUIDPrimaryKey


class SourceBatch(Base):
    __tablename__ = "source_batch"
    __table_args__ = (
        UniqueConstraint("batch_type", "source_hash", name="uq_source_batch_type_hash"),
        CheckConstraint(
            "batch_type = 'ranking_snapshot'",
            name="ck_source_batch_batch_type",
        ),
        CheckConstraint(
            "ingestion_method IN ('csv', 'manual', 'adapter')",
            name="ck_source_batch_ingestion_method",
        ),
        CheckConstraint(
            "source_hash ~ '^sha256:[0-9a-f]{64}$'",
            name="ck_source_batch_source_hash_format",
        ),
        CheckConstraint(
            "btrim(batch_type) <> '' AND btrim(ingestion_method) <> '' "
            "AND btrim(source_hash) <> ''",
            name="ck_source_batch_required_text",
        ),
        {"schema": "kb_source"},
    )

    id: Mapped[UUIDPrimaryKey]
    batch_type: Mapped[str] = mapped_column(String(32), nullable=False)
    ingestion_method: Mapped[str] = mapped_column(String(32), nullable=False)
    source_hash: Mapped[str] = mapped_column(String(71), nullable=False)
    source_reference: Mapped[str | None] = mapped_column(Text)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    imported_by: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[CreatedAt]


class SourceItem(Base):
    __tablename__ = "source_item"
    __table_args__ = (
        UniqueConstraint(
            "source_platform",
            "source_key",
            name="uq_source_item_platform_key",
        ),
        CheckConstraint(
            "source_platform IN ('redfruit', 'douyin')",
            name="ck_source_item_platform",
        ),
        CheckConstraint(
            "item_type IN ('work', 'hot_topic', 'actor')",
            name="ck_source_item_type",
        ),
        CheckConstraint(
            "identity_method IN ('external_id', 'url', 'generated')",
            name="ck_source_item_identity_method",
        ),
        CheckConstraint(
            "(identity_method <> 'external_id' OR external_id IS NOT NULL) "
            "AND (identity_method <> 'url' OR "
            "(canonical_url IS NOT NULL AND canonical_url_hash IS NOT NULL))",
            name="ck_source_item_identity_fields",
        ),
        CheckConstraint(
            "canonical_url_hash IS NULL OR canonical_url_hash ~ '^[0-9a-f]{64}$'",
            name="ck_source_item_url_hash_format",
        ),
        CheckConstraint(
            "jsonb_typeof(metadata) = 'object'",
            name="ck_source_item_metadata_object",
        ),
        CheckConstraint(
            "last_seen_at >= first_seen_at",
            name="ck_source_item_seen_range",
        ),
        CheckConstraint(
            "btrim(source_platform) <> '' AND btrim(item_type) <> '' "
            "AND btrim(source_key) <> '' AND btrim(identity_method) <> '' "
            "AND btrim(display_title) <> ''",
            name="ck_source_item_required_text",
        ),
        Index(
            "uq_source_item_external_id",
            "source_platform",
            "item_type",
            "external_id",
            unique=True,
            postgresql_where=text("external_id IS NOT NULL"),
        ),
        Index(
            "uq_source_item_url_hash",
            "source_platform",
            "canonical_url_hash",
            unique=True,
            postgresql_where=text("canonical_url_hash IS NOT NULL"),
        ),
        {"schema": "kb_source"},
    )

    id: Mapped[UUIDPrimaryKey]
    source_platform: Mapped[str] = mapped_column(String(32), nullable=False)
    item_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_key: Mapped[str] = mapped_column(String(160), nullable=False)
    identity_method: Mapped[str] = mapped_column(String(24), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(160))
    canonical_url: Mapped[str | None] = mapped_column(Text)
    canonical_url_hash: Mapped[str | None] = mapped_column(CHAR(64))
    display_title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str | None] = mapped_column(String(1000))
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]


class RankingObservation(Base):
    __tablename__ = "ranking_observation"
    __table_args__ = (
        UniqueConstraint(
            "source_batch_id",
            "record_key",
            name="uq_ranking_observation_batch_record",
        ),
        UniqueConstraint(
            "source_batch_id",
            "board_type",
            "rank",
            name="uq_ranking_observation_batch_board_rank",
        ),
        UniqueConstraint(
            "source_batch_id",
            "board_type",
            "source_item_id",
            name="uq_ranking_observation_batch_board_item",
        ),
        CheckConstraint("rank BETWEEN 1 AND 10", name="ck_ranking_observation_rank"),
        CheckConstraint(
            "jsonb_typeof(raw_payload) = 'object'",
            name="ck_ranking_observation_raw_payload_object",
        ),
        CheckConstraint(
            "btrim(record_key) <> '' AND btrim(board_type) <> '' "
            "AND btrim(observed_title) <> '' AND btrim(observed_summary) <> '' "
            "AND btrim(metric_name) <> '' AND btrim(metric_display) <> ''",
            name="ck_ranking_observation_required_text",
        ),
        Index(
            "ix_ranking_observation_item_collected_at",
            "source_item_id",
            desc("collected_at"),
        ),
        {"schema": "kb_source"},
    )

    id: Mapped[UUIDPrimaryKey]
    source_batch_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_source.source_batch.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_item_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_source.source_item.id", ondelete="RESTRICT"),
        nullable=False,
    )
    record_key: Mapped[str] = mapped_column(String(80), nullable=False)
    board_type: Mapped[str] = mapped_column(String(64), nullable=False)
    rank: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    observed_title: Mapped[str] = mapped_column(String(200), nullable=False)
    observed_summary: Mapped[str] = mapped_column(String(500), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(80), nullable=False)
    metric_value: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    metric_display: Mapped[str] = mapped_column(String(120), nullable=False)
    observed_url: Mapped[str | None] = mapped_column(Text)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[CreatedAt]
