"""
SQLAlchemy engine/session setup.

Supports both PostgreSQL (production — required for the pgvector-backed RAG
features and PostGIS-backed geo queries) and SQLite (local dev / CI, where
vector and geo features gracefully degrade — see app/models/ai.py).
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

is_sqlite = settings.sqlalchemy_database_url.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(settings.sqlalchemy_database_url, connect_args=connect_args, future=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
