#!/usr/bin/env python3
"""
Regenerate database/schema.sql: a human-readable PostgreSQL DDL dump of the
current SQLAlchemy models, for inspection without needing to read Alembic's
migration history.

This is a convenience export only. It is NOT applied by any deployment path
and is NOT itself a migration — `alembic upgrade head` (backend/alembic/)
remains the one source of truth that actually creates or changes the live
schema (dev SQLite or production PostgreSQL). Run this script and commit the
result whenever a model changes, so database/schema.sql stays an accurate
mirror of what Alembic would produce on PostgreSQL.

Usage (from repo root, with the backend venv active):
    python scripts/export_schema.py
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.dialects import postgresql  # noqa: E402
from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402

import app.models  # noqa: E402,F401 — import side effect registers every table on Base.metadata
from app.core.database import Base  # noqa: E402

OUTPUT_PATH = REPO_ROOT / "database" / "schema.sql"

HEADER = """\
-- Sanatan Raksha — reference PostgreSQL schema
-- GENERATED from backend/app/models/ SQLAlchemy metadata by scripts/export_schema.py.
-- This file is NOT applied directly in any deployment path — Alembic
-- (backend/alembic/versions/4928be74285e_initial_schema.py) is the source of truth
-- that actually creates the schema. Regenerate this file with
-- `python scripts/export_schema.py` whenever a model changes, and commit the result.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;   -- pgvector, for document_chunks.embedding
CREATE EXTENSION IF NOT EXISTS postgis;  -- for future geography/geometry use (see docs/KNOWN_LIMITATIONS.md)
"""


def main() -> int:
    dialect = postgresql.dialect()
    lines = [HEADER]

    # sorted_tables orders by foreign-key dependency, so the DDL below is
    # actually runnable top-to-bottom against a fresh database.
    for table in Base.metadata.sorted_tables:
        lines.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";")
        lines.append("")
        for index in table.indexes:
            try:
                lines.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
            except Exception as exc:  # pragma: no cover - defensive, surfaces loudly instead of silently dropping an index
                lines.append(f"-- (could not render index {index.name}: {exc})")
        if table.indexes:
            lines.append("")

    OUTPUT_PATH.write_text("\n".join(lines))
    print(f"Wrote {OUTPUT_PATH} ({len(Base.metadata.sorted_tables)} tables).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
