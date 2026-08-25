from app.db.base import Base
from app.db.migrations import get_target_metadata


def test_alembic_uses_application_metadata_without_business_tables() -> None:
    metadata = get_target_metadata()

    assert metadata is Base.metadata
    assert list(metadata.sorted_tables) == []
