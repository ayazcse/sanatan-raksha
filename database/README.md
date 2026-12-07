# `database/`

`schema.sql` is a generated, read-only reference: the full PostgreSQL DDL for every table in
`backend/app/models/`, produced by `scripts/export_schema.py` directly from the live SQLAlchemy
metadata (not hand-written, and not guaranteed to be hand-maintained in sync without re-running the
script).

**This file is not applied anywhere.** It exists so a reviewer, a DBA, or a tool that only reads SQL
can see the whole schema in one place without installing Alembic or running the application. The
actual schema is created and changed exclusively through Alembic migrations in `backend/alembic/`
(`alembic upgrade head`) — see `docs/DATABASE_SCHEMA.md` for the full table-by-table reference with
safety-rationale notes, and `docs/LOCAL_SETUP.md` for how to actually stand up a database.

## Regenerating

Run this after any model change, and commit the result in the same change:

```bash
python scripts/export_schema.py
```

## What's in `schema.sql`

- 26 `CREATE TABLE` statements, one per SQLAlchemy model, in foreign-key dependency order (so the
  file is runnable top-to-bottom against a fresh PostgreSQL database with the `uuid-ossp`, `vector`,
  and `postgis` extensions available).
- Native `UUID` primary/foreign keys and a native `VECTOR(768)` column on `document_chunks.embedding`
  — this is the PostgreSQL-dialect rendering of the portable `GUID`/`Vector` SQLAlchemy
  `TypeDecorator`s described in `docs/DATABASE_SCHEMA.md`'s portability note. The dev/test SQLite
  database instead stores these as `CHAR(36)` and JSON-encoded text respectively — same model code,
  different on-disk representation per backend.
- Index definitions, where a model declares one.

## What's deliberately not here

- No seed data (that's `scripts/seed_data.py`, documented in `docs/DATA_SOURCES.md`).
- No `CREATE DATABASE`/role/extension-installation statements beyond the three `CREATE EXTENSION IF
  NOT EXISTS` lines at the top — provisioning a database instance itself is a hosting-provider
  concern, covered in `docs/DEPLOYMENT_GUIDE.md`.
- No down-migrations — Alembic's `alembic downgrade -1` is the real rollback path; this file is a
  point-in-time snapshot of the "up" state only.
