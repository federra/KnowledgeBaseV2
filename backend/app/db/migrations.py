from collections.abc import Mapping

from sqlalchemy import MetaData

from app.core.config import Settings
from app.db import models  # noqa: F401
from app.db.base import Base

BUSINESS_SCHEMAS = frozenset({"kb_source", "kb_content", "kb_analysis", "kb_decision"})


def get_target_metadata() -> MetaData:
    return Base.metadata


def get_migration_url(app_settings: Settings) -> str:
    if app_settings.database_migration_url:
        return app_settings.database_migration_url
    if app_settings.app_env.lower() in {"development", "test"}:
        return app_settings.database_url
    raise ValueError("DATABASE_MIGRATION_URL is required outside development and test")


def include_name(
    name: str | None,
    type_: str,
    parent_names: Mapping[str, str | None],
) -> bool:
    if type_ == "schema":
        return name is None or name in BUSINESS_SCHEMAS
    if type_ == "table":
        return parent_names.get("schema_name") in BUSINESS_SCHEMAS
    return True
