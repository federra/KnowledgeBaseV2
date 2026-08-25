from sqlalchemy import MetaData

from app.db.base import Base


def get_target_metadata() -> MetaData:
    return Base.metadata
