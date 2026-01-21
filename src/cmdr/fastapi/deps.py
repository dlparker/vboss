"""Dependencies for FastAPI application."""
from pathlib import Path
from typing import Generator
from functools import lru_cache

from cmdr.store.models import ModelDB


class Settings:
    """Application settings."""
    def __init__(self, db_dir: str = ".", db_name: str = "cmdr.sqlite"):
        self.db_dir = db_dir
        self.db_name = db_name


_settings: Settings | None = None
_db: ModelDB | None = None


def configure(db_dir: str = ".", db_name: str = "cmdr.sqlite") -> None:
    """Configure the application settings."""
    global _settings, _db
    _settings = Settings(db_dir=db_dir, db_name=db_name)
    _db = None  # Reset db so it gets recreated with new settings


def get_settings() -> Settings:
    """Get application settings."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def get_db() -> ModelDB:
    """Get database instance. Creates if needed."""
    global _db
    if _db is None:
        settings = get_settings()
        _db = ModelDB(
            store_dir=settings.db_dir,
            name_override=settings.db_name,
            autocreate=True
        )
    return _db


def close_db() -> None:
    """Close database connection."""
    global _db
    if _db is not None:
        _db.close()
        _db = None
