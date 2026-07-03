"""Database engine, session factory, and declarative base."""

from collections.abc import Generator
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
SQLITE_FALLBACK_URL = f"sqlite:///{BACKEND_DIR / 'dev.db'}"


def get_database_url() -> str:
    """DATABASE_URL from settings, or a local SQLite file so the app runs
    with zero credentials. Alembic (env.py) uses this too — one source of truth.

    Bare postgres:// or postgresql:// schemes (what the Supabase dashboard
    hands out) are normalized to postgresql+psycopg:// — only psycopg 3 is
    installed, and SQLAlchemy would otherwise try to load psycopg2.
    """
    url = settings.database_url or SQLITE_FALLBACK_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def is_postgres() -> bool:
    return get_database_url().startswith("postgresql")


engine = create_engine(
    get_database_url(),
    connect_args={} if is_postgres() else {"check_same_thread": False},
)

if not is_postgres():

    @event.listens_for(engine, "connect")
    def _sqlite_enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
        # SQLite ships with FK enforcement OFF per connection; without this the
        # fallback DB silently allows orphan rows that Postgres would reject.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
