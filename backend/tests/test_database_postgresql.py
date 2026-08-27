import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, Engine, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, IntegrityError

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
TEST_APPLICATION_DATABASE_URL = os.getenv("TEST_APPLICATION_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    TEST_DATABASE_URL is None,
    reason="set TEST_DATABASE_URL to an isolated PostgreSQL test database",
)


@pytest.fixture(scope="module")
def postgres_engine() -> Iterator[Engine]:
    assert TEST_DATABASE_URL is not None
    database_name = make_url(TEST_DATABASE_URL).database or ""
    if not database_name.lower().endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point to a database whose name ends with '_test'")

    backend_root = Path(__file__).resolve().parents[1]
    environment = os.environ.copy()
    environment["DATABASE_URL"] = TEST_DATABASE_URL
    environment["DATABASE_MIGRATION_URL"] = TEST_DATABASE_URL
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_root,
        env=environment,
        check=True,
    )

    engine = create_engine(TEST_DATABASE_URL)
    try:
        yield engine
    finally:
        engine.dispose()


def _create_topic_analysis_run(connection: Connection) -> UUID:
    source_batch_id = uuid4()
    connection.execute(
        text(
            """
            INSERT INTO kb_source.source_batch
                (id, batch_type, ingestion_method, source_hash)
            VALUES (:id, 'ranking_snapshot', 'manual', :source_hash)
            """
        ),
        {
            "id": source_batch_id,
            "source_hash": f"sha256:{uuid4().hex}{uuid4().hex}",
        },
    )
    analysis_run_id = uuid4()
    connection.execute(
        text(
            """
            INSERT INTO kb_analysis.analysis_run
                (id, analysis_type, scope_key, idempotency_key, source_batch_id,
                 prompt_version, output_schema_version)
            VALUES
                (:id, 'topic_decision', :scope_key, :idempotency_key, :source_batch_id,
                 'v1', 'v1')
            """
        ),
        {
            "id": analysis_run_id,
            "scope_key": f"topic-decision:{uuid4()}",
            "idempotency_key": str(uuid4()),
            "source_batch_id": source_batch_id,
        },
    )
    return analysis_run_id


def _insert_topic_candidate(
    connection: Connection,
    analysis_run_id: UUID,
    *,
    social_heat: int,
) -> UUID:
    candidate_id = uuid4()
    connection.execute(
        text(
            """
            INSERT INTO kb_decision.topic_candidate
                (id, analysis_run_id, candidate_key, title, audience, base_desires,
                 primary_emotion, emotion_experience, mother_theme, genre_shell,
                 narrative_mechanism, protagonist_identity, current_conflict,
                 counter_action, long_track, ultimate_payoff, logline,
                 differentiation_mechanism, social_heat, content_heat,
                 story_completeness, evidence_coverage, saturation_score,
                 saturation_level, priority_score, future_window,
                 future_window_reasoning, counter_evidence_status,
                 eligibility_status)
            VALUES
                (:id, :analysis_run_id, :candidate_key, '测试选题', '城市女性',
                 '["重新获得自我价值"]'::jsonb, '爽感', '压抑后的反击爽感',
                 '守护自己', '都市职场', '身份反差', '全职妈妈转型职场骨干',
                 '丈夫暗中阻挠她重返职场', '加入丈夫的竞争对手',
                 '逐步夺回事业和家庭话语权', '在行业峰会上完成反击',
                 '她不再求理解，而是成为对手', '家庭关系与职场竞争绑定',
                 :social_heat, 80, 90, 80, 34, 'low', 90, 'weeks_4_8',
                 '依据当前榜单结构推理', 'found', 'eligible')
            """
        ),
        {
            "id": candidate_id,
            "analysis_run_id": analysis_run_id,
            "candidate_key": f"topic-{uuid4().hex}",
            "social_heat": social_heat,
        },
    )
    return candidate_id


def test_migration_creates_four_data_domains_and_eleven_tables(
    postgres_engine: Engine,
) -> None:
    inspector = inspect(postgres_engine)
    expected_tables = {
        "kb_source": {"source_batch", "source_item", "ranking_observation"},
        "kb_content": {"work", "work_source_link", "content_asset"},
        "kb_analysis": {"analysis_run", "topic_signal"},
        "kb_decision": {"topic_candidate", "candidate_evidence", "selected_topic"},
    }

    assert set(expected_tables) <= set(inspector.get_schema_names())
    for schema, tables in expected_tables.items():
        assert set(inspector.get_table_names(schema=schema)) == tables


def test_database_rejects_an_analysis_run_with_multiple_targets(
    postgres_engine: Engine,
) -> None:
    source_hash = f"sha256:{uuid4().hex}{uuid4().hex}"
    with postgres_engine.begin() as connection:
        source_batch_id = connection.scalar(
            text(
                """
                INSERT INTO kb_source.source_batch
                    (id, batch_type, ingestion_method, source_hash)
                VALUES
                    (:id, 'ranking_snapshot', 'manual', :source_hash)
                RETURNING id
                """
            ),
            {"id": uuid4(), "source_hash": source_hash},
        )
        work_id = connection.scalar(
            text(
                """
                INSERT INTO kb_content.work
                    (id, canonical_title, normalized_title)
                VALUES (:id, '测试作品', '测试作品')
                RETURNING id
                """
            ),
            {"id": uuid4()},
        )

    with (
        pytest.raises(IntegrityError, match="ck_analysis_run_single_target"),
        postgres_engine.begin() as connection,
    ):
        connection.execute(
            text(
                """
                INSERT INTO kb_analysis.analysis_run
                    (id, analysis_type, scope_key, idempotency_key,
                     source_batch_id, work_id, prompt_version, output_schema_version)
                    VALUES
                    (:id, 'topic_decision', :scope_key, :idempotency_key,
                     :source_batch_id, :work_id, 'v1', 'v1')
                """
            ),
            {
                "id": uuid4(),
                "scope_key": f"invalid:multi-target:{uuid4()}",
                "idempotency_key": str(uuid4()),
                "source_batch_id": source_batch_id,
                "work_id": work_id,
            },
        )


def test_database_rejects_duplicate_rank_in_the_same_board(
    postgres_engine: Engine,
) -> None:
    source_hash = f"sha256:{uuid4().hex}{uuid4().hex}"
    with postgres_engine.begin() as connection:
        source_batch_id = connection.scalar(
            text(
                """
                INSERT INTO kb_source.source_batch
                    (id, batch_type, ingestion_method, source_hash)
                VALUES (:id, 'ranking_snapshot', 'manual', :source_hash)
                RETURNING id
                """
            ),
            {"id": uuid4(), "source_hash": source_hash},
        )
        source_item_ids = []
        for sequence in (1, 2):
            source_item_ids.append(
                connection.scalar(
                    text(
                        """
                        INSERT INTO kb_source.source_item
                            (id, source_platform, item_type, source_key, identity_method,
                             display_title, first_seen_at, last_seen_at)
                        VALUES
                            (:id, 'douyin', 'hot_topic', :source_key, 'generated',
                             :title, now(), now())
                        RETURNING id
                        """
                    ),
                    {
                        "id": uuid4(),
                        "source_key": f"generated:{uuid4()}",
                        "title": f"测试热点{sequence}",
                    },
                )
            )
        connection.execute(
            text(
                """
                INSERT INTO kb_source.ranking_observation
                    (id, source_batch_id, source_item_id, record_key, board_type, rank,
                     observed_title, observed_summary, metric_name, metric_display,
                     collected_at)
                VALUES
                    (:id, :batch_id, :item_id, :record_key, 'douyin_hot', 1,
                     '测试热点1', '测试摘要', 'hot_value', '100', now())
                """
            ),
            {
                "id": uuid4(),
                "batch_id": source_batch_id,
                "item_id": source_item_ids[0],
                "record_key": f"record-{uuid4()}",
            },
        )

    with (
        pytest.raises(
            IntegrityError,
            match="uq_ranking_observation_batch_board_rank",
        ),
        postgres_engine.begin() as connection,
    ):
        connection.execute(
            text(
                """
                INSERT INTO kb_source.ranking_observation
                    (id, source_batch_id, source_item_id, record_key, board_type, rank,
                     observed_title, observed_summary, metric_name, metric_display,
                     collected_at)
                VALUES
                    (:id, :batch_id, :item_id, :record_key, 'douyin_hot', 1,
                     '测试热点2', '测试摘要', 'hot_value', '90', now())
                """
            ),
            {
                "id": uuid4(),
                "batch_id": source_batch_id,
                "item_id": source_item_ids[1],
                "record_key": f"record-{uuid4()}",
            },
        )


def test_database_rejects_an_out_of_range_candidate_score(
    postgres_engine: Engine,
) -> None:
    with postgres_engine.begin() as connection:
        analysis_run_id = _create_topic_analysis_run(connection)

    with (
        pytest.raises(IntegrityError, match="ck_topic_candidate_scores"),
        postgres_engine.begin() as connection,
    ):
        _insert_topic_candidate(connection, analysis_run_id, social_heat=101)


def test_database_rejects_required_text_containing_only_spaces(
    postgres_engine: Engine,
) -> None:
    with (
        pytest.raises(IntegrityError, match="ck_source_item_required_text"),
        postgres_engine.begin() as connection,
    ):
        connection.execute(
            text(
                """
                INSERT INTO kb_source.source_item
                    (id, source_platform, item_type, source_key, identity_method,
                     display_title, first_seen_at, last_seen_at)
                VALUES
                    (:id, 'douyin', 'hot_topic', '   ', 'generated',
                     '测试热点', now(), now())
                """
            ),
            {"id": uuid4()},
        )


def test_database_rejects_semantic_auto_matching(
    postgres_engine: Engine,
) -> None:
    with postgres_engine.begin() as connection:
        work_id = uuid4()
        source_item_id = uuid4()
        connection.execute(
            text(
                """
                INSERT INTO kb_content.work (id, canonical_title, normalized_title)
                VALUES (:id, '测试作品', '测试作品')
                """
            ),
            {"id": work_id},
        )
        connection.execute(
            text(
                """
                INSERT INTO kb_source.source_item
                    (id, source_platform, item_type, source_key, identity_method,
                     display_title, first_seen_at, last_seen_at)
                VALUES
                    (:id, 'redfruit', 'work', :source_key, 'generated',
                     '测试作品', now(), now())
                """
            ),
            {"id": source_item_id, "source_key": f"generated:{uuid4()}"},
        )

    with (
        pytest.raises(IntegrityError, match="ck_work_source_link_auto_match_method"),
        postgres_engine.begin() as connection,
    ):
        connection.execute(
            text(
                """
                INSERT INTO kb_content.work_source_link
                    (id, work_id, source_item_id, match_status, match_method)
                VALUES (:id, :work_id, :source_item_id, 'auto_matched', 'semantic')
                """
            ),
            {"id": uuid4(), "work_id": work_id, "source_item_id": source_item_id},
        )


def test_database_rejects_blank_base_desires(
    postgres_engine: Engine,
) -> None:
    with postgres_engine.begin() as connection:
        analysis_run_id = _create_topic_analysis_run(connection)
        candidate_id = _insert_topic_candidate(connection, analysis_run_id, social_heat=80)

    with (
        pytest.raises(IntegrityError, match="ck_topic_candidate_base_desires"),
        postgres_engine.begin() as connection,
    ):
        connection.execute(
            text(
                """
                UPDATE kb_decision.topic_candidate
                SET base_desires = '["   "]'::jsonb
                WHERE id = :candidate_id
                """
            ),
            {"candidate_id": candidate_id},
        )


def test_database_rejects_active_selection_with_cancellation_fields(
    postgres_engine: Engine,
) -> None:
    with postgres_engine.begin() as connection:
        analysis_run_id = _create_topic_analysis_run(connection)
        candidate_id = _insert_topic_candidate(connection, analysis_run_id, social_heat=80)

    with (
        pytest.raises(IntegrityError, match="ck_selected_topic_status_fields"),
        postgres_engine.begin() as connection,
    ):
        connection.execute(
            text(
                """
                INSERT INTO kb_decision.selected_topic
                    (id, candidate_id, selection_status, selected_by,
                     cancelled_by, cancelled_at)
                VALUES
                    (:id, :candidate_id, 'active', 'writer-1', 'writer-2', now())
                """
            ),
            {"id": uuid4(), "candidate_id": candidate_id},
        )


@pytest.mark.skipif(
    TEST_APPLICATION_DATABASE_URL is None,
    reason="set TEST_APPLICATION_DATABASE_URL to verify the low-privilege role",
)
def test_application_role_can_read_and_write_but_cannot_delete_or_run_ddl(
    postgres_engine: Engine,
) -> None:
    assert TEST_DATABASE_URL is not None
    assert TEST_APPLICATION_DATABASE_URL is not None
    assert make_url(TEST_APPLICATION_DATABASE_URL).database == make_url(TEST_DATABASE_URL).database

    application_engine = create_engine(TEST_APPLICATION_DATABASE_URL)
    batch_id = uuid4()
    try:
        with application_engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO kb_source.source_batch
                        (id, batch_type, ingestion_method, source_hash)
                    VALUES (:id, 'ranking_snapshot', 'manual', :source_hash)
                    """
                ),
                {
                    "id": batch_id,
                    "source_hash": f"sha256:{uuid4().hex}{uuid4().hex}",
                },
            )
            connection.execute(
                text("UPDATE kb_source.source_batch SET is_demo = true WHERE id = :id"),
                {"id": batch_id},
            )
            assert connection.scalar(
                text("SELECT is_demo FROM kb_source.source_batch WHERE id = :id"),
                {"id": batch_id},
            ) is True

        with (
            pytest.raises(DBAPIError, match="permission denied"),
            application_engine.begin() as connection,
        ):
            connection.execute(
                text("DELETE FROM kb_source.source_batch WHERE id = :id"),
                {"id": batch_id},
            )

        with (
            pytest.raises(DBAPIError, match="permission denied"),
            application_engine.begin() as connection,
        ):
            connection.execute(text("CREATE TABLE kb_source.forbidden_table (id integer)"))
    finally:
        application_engine.dispose()
