from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import CreatedAt, UpdatedAt, UUIDPrimaryKey


class Work(Base):
    __tablename__ = "work"
    __table_args__ = (
        CheckConstraint(
            "work_type IN ('micro_drama', 'drama', 'film', 'novel', 'other', 'unknown')",
            name="ck_work_type",
        ),
        CheckConstraint(
            "release_year IS NULL OR release_year BETWEEN 1900 AND 2100",
            name="ck_work_release_year",
        ),
        CheckConstraint(
            "episode_count IS NULL OR episode_count > 0",
            name="ck_work_episode_count",
        ),
        CheckConstraint("status IN ('active', 'merged')", name="ck_work_status"),
        CheckConstraint(
            "(status = 'active' AND merged_into_work_id IS NULL) OR "
            "(status = 'merged' AND merged_into_work_id IS NOT NULL)",
            name="ck_work_merge_state",
        ),
        CheckConstraint(
            "merged_into_work_id IS NULL OR merged_into_work_id <> id",
            name="ck_work_not_merged_into_self",
        ),
        CheckConstraint(
            "jsonb_typeof(metadata) = 'object'",
            name="ck_work_metadata_object",
        ),
        CheckConstraint(
            "btrim(canonical_title) <> '' AND btrim(normalized_title) <> '' "
            "AND btrim(work_type) <> '' AND btrim(status) <> ''",
            name="ck_work_required_text",
        ),
        Index("ix_work_normalized_title", "normalized_title"),
        {"schema": "kb_content"},
    )

    id: Mapped[UUIDPrimaryKey]
    canonical_title: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_title: Mapped[str] = mapped_column(String(200), nullable=False)
    work_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'unknown'"),
    )
    summary: Mapped[str | None] = mapped_column(Text)
    release_year: Mapped[int | None] = mapped_column(SmallInteger)
    episode_count: Mapped[int | None] = mapped_column(Integer)
    creator_name: Mapped[str | None] = mapped_column(String(200))
    producer_name: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'active'"),
    )
    merged_into_work_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_content.work.id", ondelete="RESTRICT")
    )
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]


class WorkSourceLink(Base):
    __tablename__ = "work_source_link"
    __table_args__ = (
        CheckConstraint(
            "match_status IN ('auto_matched', 'pending_review', 'confirmed', 'rejected')",
            name="ck_work_source_link_status",
        ),
        CheckConstraint(
            "match_method IN ('external_id', 'url', 'file_hash', 'metadata', 'semantic', 'manual')",
            name="ck_work_source_link_method",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR confidence_score BETWEEN 0 AND 100",
            name="ck_work_source_link_confidence",
        ),
        CheckConstraint(
            "jsonb_typeof(match_evidence) = 'object'",
            name="ck_work_source_link_evidence_object",
        ),
        CheckConstraint(
            "match_status NOT IN ('confirmed', 'rejected') OR "
            "(decided_by IS NOT NULL AND decided_at IS NOT NULL)",
            name="ck_work_source_link_decision_fields",
        ),
        CheckConstraint(
            "match_status <> 'auto_matched' OR "
            "match_method NOT IN ('metadata', 'semantic')",
            name="ck_work_source_link_auto_match_method",
        ),
        CheckConstraint(
            "btrim(match_status) <> '' AND btrim(match_method) <> ''",
            name="ck_work_source_link_required_text",
        ),
        Index(
            "uq_work_source_link_current_pair",
            "work_id",
            "source_item_id",
            unique=True,
            postgresql_where=text("match_status <> 'rejected'"),
        ),
        Index(
            "uq_work_source_link_confirmed_item",
            "source_item_id",
            unique=True,
            postgresql_where=text("match_status IN ('auto_matched', 'confirmed')"),
        ),
        {"schema": "kb_content"},
    )

    id: Mapped[UUIDPrimaryKey]
    work_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_content.work.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_item_id: Mapped[UUID] = mapped_column(
        ForeignKey("kb_source.source_item.id", ondelete="RESTRICT"),
        nullable=False,
    )
    match_status: Mapped[str] = mapped_column(String(24), nullable=False)
    match_method: Mapped[str] = mapped_column(String(24), nullable=False)
    confidence_score: Mapped[int | None] = mapped_column(SmallInteger)
    match_evidence: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    decided_by: Mapped[str | None] = mapped_column(String(100))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]


class ContentAsset(Base):
    __tablename__ = "content_asset"
    __table_args__ = (
        UniqueConstraint("sha256", name="uq_content_asset_sha256"),
        CheckConstraint(
            "asset_type IN ('video', 'script', 'novel', 'other')",
            name="ck_content_asset_type",
        ),
        CheckConstraint("size_bytes > 0", name="ck_content_asset_size"),
        CheckConstraint(
            "sha256 ~ '^[0-9a-f]{64}$'",
            name="ck_content_asset_sha256_format",
        ),
        CheckConstraint(
            "jsonb_typeof(metadata) = 'object'",
            name="ck_content_asset_metadata_object",
        ),
        CheckConstraint(
            "btrim(asset_type) <> '' AND btrim(display_name) <> '' "
            "AND btrim(object_key) <> '' AND btrim(mime_type) <> '' "
            "AND btrim(sha256) <> ''",
            name="ck_content_asset_required_text",
        ),
        {"schema": "kb_content"},
    )

    id: Mapped[UUIDPrimaryKey]
    work_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_content.work.id", ondelete="RESTRICT")
    )
    source_item_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("kb_source.source_item.id", ondelete="RESTRICT")
    )
    asset_type: Mapped[str] = mapped_column(String(24), nullable=False)
    display_name: Mapped[str] = mapped_column(String(240), nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(500))
    object_key: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(160), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )
    created_by: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]
