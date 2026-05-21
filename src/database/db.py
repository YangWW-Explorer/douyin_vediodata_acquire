from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from src.utils.config_loader import ROOT_DIR, get_database_url


class Base(DeclarativeBase):
    pass


def _normalize_sqlite_path(database_url: str) -> str:
    if database_url.startswith("sqlite:///"):
        relative = database_url.removeprefix("sqlite:///")
        path = ROOT_DIR / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{path}"
    return database_url


DATABASE_URL = _normalize_sqlite_path(get_database_url())
engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
