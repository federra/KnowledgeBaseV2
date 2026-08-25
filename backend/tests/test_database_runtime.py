from sqlalchemy import text

from app.core.config import Settings
from app.db.session import create_engine_from_settings


def test_database_engine_uses_the_configured_url() -> None:
    settings = Settings(database_url="sqlite+pysqlite:///:memory:")

    engine = create_engine_from_settings(settings)

    with engine.connect() as connection:
        assert connection.scalar(text("select 1")) == 1
