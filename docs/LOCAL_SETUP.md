# Local Setup

Full, step-by-step instructions for running Sanatan Raksha locally — every command below was
actually run during this project's development to verify it works, not copied from a template.

## Prerequisites

- Python 3.11+
- Node.js 20+ and npm
- SQLite needs nothing extra (Python's standard library handles it); PostgreSQL is only needed if
  you want to run against it locally instead of SQLite (see "Using PostgreSQL instead" below)

## 1. Clone and configure environment variables

```bash
git clone <this-repo-url> sanatan-raksha
cd sanatan-raksha
cp .env.example .env
```

**Edit `.env`** at minimum:
- `JWT_SECRET_KEY` — replace the placeholder with a real random value:
  `python3 -c "import secrets; print(secrets.token_urlsafe(64))"`
- Leave `DATABASE_URL` as its SQLite default to start — no database server to install.
- Leave `AI_PROVIDER=none` and `EMBEDDING_PROVIDER=none` to start — Dharma AI works with real,
  citable lexical (TF-IDF) retrieval even with zero AI credentials configured; see
  `docs/AI_RAG_GUIDE.md` before adding a real provider.

**Important, verified directly during this project's development:** `.env` must live at the **repo
root** (next to `.env.example`), exactly where `cp .env.example .env` above puts it —
`backend/app/core/config.py` resolves it to an absolute path at the repo root regardless of which
directory you later run `uvicorn`/`alembic`/a script from. (This wasn't always true: an earlier
version of `config.py` read `env_file=".env"` as a literal relative path, which silently broke once
commands were run from inside `backend/` — a real bug, caught by testing this exact setup flow
end-to-end, not a hypothetical one. It's fixed now; this note exists so nobody "fixes" it back by
moving `.env` into `backend/`.)

## 2. Backend

```bash
cd backend
pip install -r requirements.txt --break-system-packages   # omit the flag if you're in a venv
alembic upgrade head
python ../scripts/create_admin.py      # one-time, interactive: prompts for email + password, no hardcoded credentials
python ../scripts/seed_data.py         # optional: real + clearly-labelled synthetic demo data — see docs/DATA_SOURCES.md
python ../ai/ingestion/ingest_documents.py   # optional: builds the Dharma AI retrieval corpus from what you just seeded
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive API documentation (Swagger UI), or
`http://localhost:8000/health` for a liveness check.

### Running the backend test suite

```bash
cd backend
DATABASE_URL=sqlite:///./test.db python3 -m pytest
```

See `docs/TESTING_REPORT.md` for the current count and what's covered. Tests use their own SQLite
file (via `DATABASE_URL` above) so they never touch your `dev.db`.

## 3. Frontend

In a separate terminal:

```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Visit `http://localhost:3000`.

**Verified gotcha:** `NEXT_PUBLIC_*` environment variables are inlined into the JavaScript bundle at
build time. If you change `NEXT_PUBLIC_API_URL` after already building/running once, a plain restart
of `npm run dev` is not always enough to pick it up cleanly — delete `.next/` first
(`rm -rf .next`) and start again.

**Verified gotcha, specific to a heavily network-restricted/proxied sandbox (documented in
`docs/KNOWN_LIMITATIONS.md`):** if pages appear to hang indefinitely on a loading state when running
`npm run dev`, check the browser console for a WebSocket handshake failure on `/_next/hmr` — in that
specific situation, Turbopack's dev-mode hot-reload client can prevent the page from ever finishing
hydration. The fix is to run a production build instead:

```bash
npm run build
NEXT_PUBLIC_API_URL=http://localhost:8000 npm start
```

This is also what `tests/e2e/verify_dashboard.py` is run against (see below), and it's what a real
deployment (Vercel) serves anyway — if `npm run dev` ever seems broken in your environment, trying
this is a fast way to tell a real application bug from a dev-server quirk.

## 4. Running the end-to-end browser checks

With the backend and frontend both running (production mode frontend recommended — see the gotcha
above):

```bash
pip install -r tests/e2e/requirements.txt --break-system-packages
playwright install chromium
API_BASE_URL=http://127.0.0.1:8000 WEB_BASE_URL=http://127.0.0.1:3000 \
    DATABASE_URL=sqlite:///./backend/dev.db \
    python tests/e2e/verify_dashboard.py
```

This registers test accounts at each role level and drives a real Chromium browser through the
dashboard, moderation queue, temple verification queue, admin panel, and settings page, printing a
PASS/FAIL line per check. See `docs/TESTING_REPORT.md` for the last recorded run. Screenshots land in
`tests/e2e/screenshots/`.

## Using PostgreSQL instead of SQLite

Production uses PostgreSQL + pgvector + PostGIS (see `docs/DATABASE_SCHEMA.md`'s portability note —
the same model code and migrations run on both). To use it locally:

```bash
# Example using Docker — adjust to however you run Postgres locally:
docker run -d --name sanatan-raksha-pg -e POSTGRES_PASSWORD=devpassword -p 5432:5432 pgvector/pgvector:pg16

# In .env:
DATABASE_URL=postgresql+psycopg://postgres:devpassword@localhost:5432/sanatan_raksha

# Then, same as the SQLite flow:
cd backend
alembic upgrade head
```

The `pgvector/pgvector` image ships the `vector` extension already available; PostGIS isn't currently
used by any query in this codebase (it's provisioned for future geography/geometry use — see
`docs/KNOWN_LIMITATIONS.md`), so it's not required locally unless you're testing
`database/schema.sql`'s `CREATE EXTENSION postgis` line directly.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `alembic upgrade head` fails with an import error mentioning `app.models.mixins` or `vector_type` | You're not running it from inside `backend/` — `alembic.ini`'s paths are relative to that directory. |
| Settings seem to ignore your `.env` edits | Confirm `.env` is at the **repo root**, not inside `backend/` — see the note in step 1. |
| Login/register suddenly returns `429` during manual testing | You've hit the rate limiter (`docs/SECURITY.md`) — 10/minute for login, 5/minute for register. Wait a minute, or restart the backend process to reset the in-process counter. |
| `GET /ai/status` shows `configured: false` and you expected a real provider | Check `AI_PROVIDER`/`GEMINI_API_KEY` (or the OpenAI-compatible equivalents) are actually set in `.env` — see `docs/AI_RAG_GUIDE.md`. This is the honest default, not a bug. |
| `npm run build` fails on a font or asset fetch | This project self-hosts its fonts as npm packages specifically to avoid needing network access to `fonts.googleapis.com` at build time (see `docs/KNOWN_LIMITATIONS.md`) — if you've modified font imports, keep this in mind for restricted-network environments. |
