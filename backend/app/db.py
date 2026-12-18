"""SQLAlchemy engine, session factory, and initialization for app data (not memory)."""

from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for PulseMind SQLite models."""


def _make_engine():
    settings = get_settings()
    is_sqlite = settings.database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False, "timeout": 30} if is_sqlite else {}
    eng = create_engine(settings.database_url, connect_args=connect_args, future=True)
    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _conn_record):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA busy_timeout=10000")
            cur.close()
    return eng


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    """Create database tables and apply lightweight column migrations for SQLite."""
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Lightweight additive migrations for existing Phase 2 SQLite databases
    expected_draft_cols = {
        "judge_model": "VARCHAR(120)",
        "why": "TEXT NOT NULL DEFAULT ''",
        "memory_refs": "JSON NOT NULL DEFAULT '[]'",
        "decided_by": "VARCHAR(32) NOT NULL DEFAULT 'human'",
        "experiment_run_id": "VARCHAR(64)",
        "experiment_arm": "VARCHAR(8)",
        "edit_distance": "FLOAT",
        "voice_lesson": "TEXT",
    }
    with engine.begin() as conn:
        cols = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(drafts)")).fetchall()
        }
        for col_name, col_ddl in expected_draft_cols.items():
            if col_name not in cols:
                conn.execute(text(f"ALTER TABLE drafts ADD COLUMN {col_name} {col_ddl}"))


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
