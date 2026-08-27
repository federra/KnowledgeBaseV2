from sqlalchemy import CheckConstraint, Index, UniqueConstraint

from app.db.migrations import get_target_metadata

EXPECTED_COLUMNS = {
    "kb_source.source_batch": {
        "id",
        "batch_type",
        "ingestion_method",
        "source_hash",
        "source_reference",
        "is_demo",
        "imported_by",
        "created_at",
    },
    "kb_source.source_item": {
        "id",
        "source_platform",
        "item_type",
        "source_key",
        "identity_method",
        "external_id",
        "canonical_url",
        "canonical_url_hash",
        "display_title",
        "summary",
        "metadata",
        "first_seen_at",
        "last_seen_at",
        "created_at",
        "updated_at",
    },
    "kb_source.ranking_observation": {
        "id",
        "source_batch_id",
        "source_item_id",
        "record_key",
        "board_type",
        "rank",
        "observed_title",
        "observed_summary",
        "metric_name",
        "metric_value",
        "metric_display",
        "observed_url",
        "collected_at",
        "raw_payload",
        "created_at",
    },
    "kb_content.work": {
        "id",
        "canonical_title",
        "normalized_title",
        "work_type",
        "summary",
        "release_year",
        "episode_count",
        "creator_name",
        "producer_name",
        "status",
        "merged_into_work_id",
        "metadata",
        "created_at",
        "updated_at",
    },
    "kb_content.work_source_link": {
        "id",
        "work_id",
        "source_item_id",
        "match_status",
        "match_method",
        "confidence_score",
        "match_evidence",
        "decided_by",
        "decided_at",
        "created_at",
        "updated_at",
    },
    "kb_content.content_asset": {
        "id",
        "work_id",
        "source_item_id",
        "asset_type",
        "display_name",
        "original_filename",
        "object_key",
        "mime_type",
        "size_bytes",
        "sha256",
        "source_url",
        "metadata",
        "created_by",
        "created_at",
        "updated_at",
    },
    "kb_analysis.analysis_run": {
        "id",
        "analysis_type",
        "scope_key",
        "idempotency_key",
        "source_batch_id",
        "work_id",
        "content_asset_id",
        "status",
        "calculation_version",
        "model_provider",
        "model_name",
        "prompt_version",
        "output_schema_version",
        "is_current",
        "requested_by",
        "error_code",
        "error_message",
        "created_at",
        "started_at",
        "heartbeat_at",
        "completed_at",
        "activated_at",
        "updated_at",
    },
    "kb_analysis.topic_signal": {
        "id",
        "analysis_run_id",
        "ranking_observation_id",
        "audience",
        "primary_emotion",
        "secondary_emotion",
        "mother_theme",
        "mother_theme_status",
        "core_conflict",
        "narrative_mechanism",
        "reasoning",
        "review_status",
        "reviewed_by",
        "reviewed_at",
        "raw_output",
        "created_at",
        "updated_at",
    },
    "kb_decision.topic_candidate": {
        "id",
        "analysis_run_id",
        "candidate_key",
        "title",
        "audience",
        "base_desires",
        "primary_emotion",
        "secondary_emotion",
        "emotion_experience",
        "mother_theme",
        "genre_shell",
        "narrative_mechanism",
        "protagonist_identity",
        "current_conflict",
        "counter_action",
        "long_track",
        "ultimate_payoff",
        "logline",
        "differentiation_mechanism",
        "social_heat",
        "content_heat",
        "story_completeness",
        "evidence_coverage",
        "saturation_score",
        "saturation_level",
        "priority_score",
        "future_window",
        "future_window_reasoning",
        "counter_evidence_status",
        "eligibility_status",
        "eligibility_reasons",
        "metric_explanations",
        "candidate_status",
        "review_note",
        "reviewed_by",
        "reviewed_at",
        "raw_output",
        "created_at",
        "updated_at",
    },
    "kb_decision.candidate_evidence": {
        "id",
        "candidate_id",
        "evidence_type",
        "ranking_observation_id",
        "work_id",
        "content_asset_id",
        "locator",
        "note",
        "sort_order",
        "created_at",
    },
    "kb_decision.selected_topic": {
        "id",
        "candidate_id",
        "selection_status",
        "selected_by",
        "selected_at",
        "selection_note",
        "cancelled_by",
        "cancelled_at",
        "cancellation_note",
        "updated_at",
    },
}


def test_alembic_metadata_contains_the_shared_data_foundation() -> None:
    metadata = get_target_metadata()

    assert set(metadata.tables) == set(EXPECTED_COLUMNS)
    for table_name, expected_columns in EXPECTED_COLUMNS.items():
        assert set(metadata.tables[table_name].columns.keys()) == expected_columns


def test_all_business_tables_use_an_explicit_data_domain() -> None:
    metadata = get_target_metadata()

    assert {table.schema for table in metadata.sorted_tables} == {
        "kb_source",
        "kb_content",
        "kb_analysis",
        "kb_decision",
    }
    assert all(table.schema != "public" for table in metadata.sorted_tables)


def test_cross_domain_foreign_keys_are_fully_qualified() -> None:
    metadata = get_target_metadata()
    foreign_keys = {
        foreign_key.target_fullname
        for table in metadata.sorted_tables
        for foreign_key in table.foreign_keys
    }

    assert {
        "kb_source.source_batch.id",
        "kb_source.source_item.id",
        "kb_content.work.id",
        "kb_content.content_asset.id",
        "kb_analysis.analysis_run.id",
        "kb_decision.topic_candidate.id",
    } <= foreign_keys
    assert all(target.count(".") == 2 for target in foreign_keys)


def test_models_declare_named_checks_uniques_and_partial_indexes() -> None:
    metadata = get_target_metadata()
    checks = {
        constraint.name
        for table in metadata.sorted_tables
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    }
    uniques = {
        constraint.name
        for table in metadata.sorted_tables
        for constraint in table.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    indexes = {
        index.name: index
        for table in metadata.sorted_tables
        for index in table.indexes
        if isinstance(index, Index)
    }

    assert {
        "ck_source_batch_source_hash_format",
        "ck_source_item_identity_fields",
        "ck_source_item_required_text",
        "ck_ranking_observation_rank",
        "ck_work_merge_state",
        "ck_work_source_link_auto_match_method",
        "ck_analysis_run_single_target",
        "ck_topic_candidate_scores",
        "ck_topic_candidate_required_text",
        "ck_candidate_evidence_single_target",
        "ck_selected_topic_status_fields",
    } <= checks
    assert {
        "uq_source_batch_type_hash",
        "uq_ranking_observation_batch_record",
        "uq_content_asset_sha256",
        "uq_analysis_run_idempotency_key",
        "uq_topic_candidate_run_key",
    } <= uniques
    partial_index_names = {
        "uq_source_item_external_id",
        "uq_source_item_url_hash",
        "uq_work_source_link_confirmed_item",
        "uq_analysis_run_running_scope",
        "uq_analysis_run_current_scope",
        "uq_selected_topic_active_candidate",
    }
    assert partial_index_names <= set(indexes)
    assert "ix_candidate_evidence_candidate_sort_order" in indexes
    assert all(
        indexes[name].dialect_options["postgresql"].get("where") is not None
        for name in partial_index_names
    )
