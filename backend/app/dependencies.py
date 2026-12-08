"""Shared application dependencies."""

from __future__ import annotations

from functools import lru_cache

from app.config import Settings, get_settings
from app.services.vector_store import CareerStore


@lru_cache(maxsize=1)
def _cached_store(db_path_str: str) -> CareerStore:
    from pathlib import Path

    return CareerStore(Path(db_path_str))


def get_store() -> CareerStore:
    settings: Settings = get_settings()
    return _cached_store(str(settings.data_path / "career_rag.db"))
