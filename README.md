# सनातन रक्षा · Sanatan Raksha

**Protecting Our Heritage. Preserving Our Rights. Empowering Our Future.**

Sanatan Raksha is a full-stack platform for documenting Hindu/Sanatan heritage sites, tracking
their legal and property context, reporting incidents of damage or encroachment, and giving
communities a trustworthy, source-cited reference for relevant law — built with hard technical
safeguards against communal profiling and vigilante misuse (see
[`docs/SECURITY.md`](docs/SECURITY.md) and the "Safety by design" section below).

This README is a map of what actually exists in this repository today, how to run it, and where
to read more. **[`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md) is required reading**
before you treat anything here as more complete than it is.

---

## What's actually built

| Module | Status |
|---|---|
| A — Homepage & platform shell | Done — `/`, `/about`, `/explore` |
| B — Auth & RBAC | Done — register/login/refresh/logout, email verification & password reset flows, 7-role RBAC enforced server-side |
| C — Temple & Heritage Directory | Done — directory, detail pages, submission, source citations, moderator verification workflow |
| D — Property & Legal Records | **Partial** — database schema exists (`property_records`, `property_record_documents`, `property_record_audit`); no API or frontend yet |
| E — Community Incident Reporting | Done — submission, evidence upload records, moderation queue, duplicate-detection assist, structural safety guarantees |
| F — Dharma AI assistant | Done — RAG chat with real provider integration (Gemini / OpenAI-compatible) and an honest "not configured" state with zero AI credentials |
| G — Legal Awareness Centre | Done — categorised, source-cited legal resources |
| H — Heritage Preservation Archive | **Not built** — `heritage_documents` table exists; no OCR pipeline, API or frontend |
| I — Community Resource Directory | Done — organisation directory with consent-gated contact info |
| J — National Intelligence Dashboard | Done — `/dashboard/analytics`, real aggregate queries only, role-gated, no identity-group breakdowns (there is no such field in the schema) |
| Admin panel | Done — `/admin`: user/role management, moderation & verification queues, deletion-request review, ML model governance, audit log |
| ML (duplicate detection) | Done, narrow scope — TF-IDF + cosine similarity, real training/eval/promotion/rollback scripts, evaluated on a documented synthetic set (see [`docs/ML_TRAINING_GUIDE.md`](docs/ML_TRAINING_GUIDE.md)) |

Full detail, including everything **not** built, is in
[`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md).

## Safety by design

This is the one area of the spec treated as non-negotiable, enforced in code and schema — not
just in a policy document:

- **No identity-group field exists anywhere in the schema.** `IncidentReport` has no column for an
  alleged perpetrator's religion, caste or ethnicity, and never will — see the docstring in
  `backend/app/models/report.py`.
- **Public API responses structurally omit sensitive fields.** `IncidentReportPublicOut` and
  `OrganisationOut` don't carry fields that could re-identify a reporter; this is enforced by the
  Pydantic response schema itself, not by a view-layer filter that could be bypassed.
- **Publication requires a moderator decision**, gated server-side by an allow-listed status set —
  a client cannot make a report public by passing a query parameter.
- **Server-authoritative roles.** A JWT's role claim is a convenience only; every privileged
  endpoint re-checks the user's role from the database on every request.
- Automated tests assert these properties (e.g. `tests/test_reports.py` scans the public schema's
  field names).

## Repository layout

```
sanatan-raksha/
├── frontend/          Next.js 16 / React 19 / TypeScript / Tailwind app
├── backend/           FastAPI / SQLAlchemy 2.0 / Alembic / Pydantic v2 API
├── database/          Reference SQL schema (PostGIS-enabled) for inspection outside Alembic
├── ai/                RAG ingestion pipeline (ai/ingestion/ingest_documents.py)
├── ml/                Duplicate-detection training, evaluation, promotion & rollback
├── data-ingestion/    Guidance + scaffolding for pulling real public-source data at scale
├── scripts/           One-off operational scripts (admin bootstrap, dev seed data)
├── tests/e2e/         Playwright end-to-end checks against a running frontend+backend
├── deployment/        Render (backend) and Vercel (frontend) deployment configuration
├── docs/              The 15 documents listed below
├── .env.example       Every environment variable the app reads, with no real secrets
└── LICENSE
```

## Quickstart (local development)

Full, step-by-step instructions are in [`docs/LOCAL_SETUP.md`](docs/LOCAL_SETUP.md). Short version:

```bash
# Backend
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env      # edit values as needed; SQLite works out of the box
alembic upgrade head
python ../scripts/create_admin.py      # one-time, interactive, no hardcoded password
python ../scripts/seed_data.py         # optional: real + clearly-labelled synthetic demo data
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Visit `http://localhost:3000`. API docs are auto-generated at `http://localhost:8000/docs`.

## Tech stack

- **Frontend:** Next.js 16 (App Router) · React 19 · TypeScript · Tailwind CSS · self-hosted fonts
  (Martel / Hind)
- **Backend:** Python 3.11+ · FastAPI · SQLAlchemy 2.0 · Alembic · Pydantic v2
- **Database:** PostgreSQL + pgvector + PostGIS in production; SQLite for local dev/tests (the
  same models and migrations run on both — see `backend/app/models/mixins.py` and
  `backend/app/models/vector_type.py`)
- **AI:** Provider-agnostic RAG — Gemini or an OpenAI-compatible API, with automatic graceful
  fallback to TF-IDF lexical retrieval when no AI provider is configured
- **ML:** scikit-learn (TF-IDF + cosine similarity for duplicate-report detection)
- **Testing:** Pytest (backend, 87 passing tests), Playwright (scripted E2E checks — see `tests/e2e/`)
- **Deployment target:** Vercel (frontend) + Render (backend + Postgres)

## Documentation index

| Doc | Covers |
|---|---|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System design, request flow, key architectural decisions |
| [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md) | All 26 tables, relationships, and the safety-by-design constraints |
| [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) | Every endpoint, grouped by module, with auth requirements |
| [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) | Where every seeded fact comes from; what's synthetic and how it's labelled |
| [`docs/AI_RAG_GUIDE.md`](docs/AI_RAG_GUIDE.md) | How Dharma AI's retrieval and generation work, and how to configure a provider |
| [`docs/ML_TRAINING_GUIDE.md`](docs/ML_TRAINING_GUIDE.md) | How to train, evaluate, promote and roll back the duplicate-detection model |
| [`docs/MODEL_GOVERNANCE.md`](docs/MODEL_GOVERNANCE.md) | The promotion/rollback policy and audit trail for ML models |
| [`docs/SECURITY.md`](docs/SECURITY.md) | Threat model, auth, RBAC, rate limiting, what's production-ready vs. what isn't |
| [`docs/PRIVACY_POLICY.md`](docs/PRIVACY_POLICY.md) | The policy also served at `/privacy` |
| [`docs/TERMS_OF_SERVICE.md`](docs/TERMS_OF_SERVICE.md) | The terms also served at `/terms` |
| [`docs/DEPLOYMENT_GUIDE.md`](docs/DEPLOYMENT_GUIDE.md) | Deploying to Render + Vercel, or any other host |
| [`docs/LOCAL_SETUP.md`](docs/LOCAL_SETUP.md) | Full local development setup, troubleshooting |
| [`docs/TESTING_REPORT.md`](docs/TESTING_REPORT.md) | What's tested, how, and the actual last-run results |
| [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md) | Everything this platform does **not** yet do, honestly |

## License

Code is MIT-licensed — see [`LICENSE`](LICENSE). Seeded content carries its own source licensing
(public government/heritage-body sources); see [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md)
before reusing seeded data outside this project.
