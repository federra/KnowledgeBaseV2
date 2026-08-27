import pytest
from sqlalchemy import text

from app.core.config import Settings
from app.db.migrations import get_migration_url, include_name
from app.db.session import create_engine_from_settings


def test_database_engine_uses_the_configured_url() -> None:
    settings = Settings(database_url="sqlite+pysqlite:///:memory:")

    engine = create_engine_from_settings(settings)

    with engine.connect() as connection:
        assert connection.scalar(text("select 1")) == 1


def test_migrations_prefer_the_separate_privileged_database_url() -> None:
    settings = Settings(
        database_url="postgresql+psycopg://app:app@db/knowledge_base",
        database_migration_url="postgresql+psycopg://migration:migration@db/knowledge_base",
    )

    assert get_migration_url(settings) == settings.database_migration_url


def test_migrations_fall_back_to_the_application_database_url() -> None:
    settings = Settings(database_url="postgresql+psycopg://app:app@db/knowledge_base")

    assert get_migration_url(settings) == settings.database_url


def test_production_migrations_require_a_separate_privileged_url() -> None:
    settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://app:app@db/knowledge_base",
    )

    with pytest.raises(ValueError, match="DATABASE_MIGRATION_URL"):
        get_migration_url(settings)


def test_alembic_only_reflects_the_four_business_schemas() -> None:
    assert include_name("kb_source", "schema", {}) is True
    assert include_name("other_team", "schema", {}) is False
    assert include_name(None, "schema", {}) is True
    assert include_name("source_batch", "table", {"schema_name": "kb_source"}) is True
    assert include_name("unrelated", "table", {"schema_name": "other_team"}) is False
    assert include_name("unrelated", "table", {"schema_name": None}) is False
