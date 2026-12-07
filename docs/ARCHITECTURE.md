# Architecture

A map of how Sanatan Raksha is put together, why it's split the way it is, and how a request
actually flows through the system — written from the real code, not a target design.

## System shape

```
┌─────────────────────┐        HTTPS/JSON         ┌──────────────────────────┐
│   frontend/          │  ───────────────────────▶ │   backend/                │
│   Next.js 16 App     │                            │   FastAPI                 │
│   Router, React 19   │  ◀─────────────────────── │   (app/main.py)           │
└─────────────────────┘                            └──────────────┬───────────┘
                                                                    │
                     ┌──────────────────────────────────────────────┼─────────────────────┐
                     ▼                                               ▼                      ▼
          ┌────────────────────┐                     ┌───────────────────────┐   ┌──────────────────┐
          │ PostgreSQL          │                     │ app/services/ai/      │   │ app/services/ml/ │
          │ (+ pgvector, PostGIS│                     │ (RAG + LLM providers) │   │ (duplicate-       │
          │  in production;     │                     │  → Gemini / OpenAI-   │   │  detection        │
          │  SQLite for dev)    │                     │    compatible, or     │   │  inference)       │
          └────────────────────┘                     │    TF-IDF fallback    │   └────────┬──────────┘
                     ▲                                 └───────────────────────┘            │
                     │                                                                       │
                     │                                   ml/models/ (joblib artifacts, read by services/ml)
                     │
          ┌──────────┴──────────┐
          │ ml/training/*/      │  — offline, operator-run: train.py / promote.py / rollback.py
          │ ai/ingestion/        │  — offline, operator-run: ingest_documents.py
          │ scripts/seed_data.py │  — offline, operator-run, one-time
          └──────────────────────┘
```

**Why this split:** the request-serving path (FastAPI + its in-process service modules) is kept
strictly separate from everything that writes a new model artifact or reindexes the retrieval
corpus. Training, promotion, rollback, and document ingestion are all standalone scripts run by a
trusted operator — never triggered by an API call a regular user (or even a moderator) can reach.
This is the same principle stated in `docs/MODEL_GOVERNANCE.md`: automation assists requests, it
never decides or rebuilds itself from inside the request path.

## Backend layout (`backend/app/`)

```
api/v1/        One router module per resource area (auth, users, admin, public, temples, legal,
               reports, community, ai_chat, analytics) — thin: parses the request, calls a
               dependency for auth, calls a service/model layer, returns a Pydantic response model.
core/          Cross-cutting: config (env-driven Settings), database (engine/session), security
               (password hashing, JWT), deps (auth/RBAC dependencies), timeutils (UTC helpers).
models/        SQLAlchemy ORM models, one module per domain area (user, temple, legal, report,
               organisation, ai, ml, audit, enums), plus mixins.py (UUIDPKMixin, TimestampMixin,
               SoftDeleteMixin, the portable GUID TypeDecorator) and vector_type.py (the portable
               Vector TypeDecorator).
schemas/       Pydantic v2 request/response models — kept separate from ORM models so a public
               response schema can structurally omit fields (see "Safety by design" below)
               independently of what the database stores.
services/      Business logic that doesn't belong in a route handler: auth_service.py (testable
               without FastAPI), services/ai/ (provider-agnostic RAG + LLM), services/ml/
               (trained-model inference, loaded read-only from ml/models/).
```

**Why services are separate from routes:** `auth_service.py`'s functions take a `Session` and plain
arguments, not a `Request` — they're unit-tested directly, and `scripts/create_admin.py` reuses
`register_user()` without going through HTTP at all. The same pattern holds for
`services/ai/chat_service.py` and `services/ml/duplicate_detector.py`.

## Frontend layout (`frontend/`)

```
app/            Next.js App Router pages. Public pages (/, /about, /explore, /temples, /legal,
                /reports, /community, /ai-assistant, /privacy, /terms, /login, /register) and an
                authenticated area (/dashboard/*, /admin) that client-side-gates by role via
                useCurrentUser() — a UX convenience, never the real access control (that's the
                backend's job; see below).
components/     layout/ (SiteHeader, PageShell, DashboardShell, AuthGate), dashboard/ (role-specific
                widgets: BreakdownList, ModerationQueueItem, VerificationQueueItem), admin/ (the four
                admin-panel tabs), home/, temples/, ui/ (shared primitives).
lib/            One *-api.ts module per backend resource area, each a thin typed fetch wrapper
                (reports-api.ts, temples-api.ts, analytics-api.ts, admin-api.ts, api.ts for
                auth/profile/consent), plus use-current-user.ts and roles.ts.
```

**Why client-side role gating is explicitly not security:** `DashboardShell` and `AuthGate` hide
nav links and show "Not available for your account" based on the JWT's decoded role, purely so a
user without permission doesn't see controls that would just 403 anyway. The actual enforcement is
server-side, in `app/core/deps.py`'s `require_roles(...)`, which re-checks the database on every
request — a user could rewrite the frontend's JavaScript entirely and gain nothing, because the API
doesn't trust the client's idea of its own role.

## A request's life: moderating an incident report

Concrete walk-through, because it touches most of the architecture's safety-relevant decisions at
once:

1. A citizen submits `POST /reports` (optionally anonymous — `reporter_user_id` is nullable).
   `IncidentReportCreate`'s Pydantic schema has no field for an alleged perpetrator's identity group,
   because `incident_reports` has no such column to populate in the first place.
2. The report is created with `status=submitted`, `is_public=false`. It is invisible on the public
   `GET /reports` listing (which filters `is_public=true` only) until a moderator acts.
3. A moderator opens `/dashboard/reports`, which calls `GET /reports/moderation-queue`
   (`require_moderator`-gated, re-checked server-side regardless of what the frontend shows).
4. The moderator can click "Check for possible duplicates" →
   `GET /reports/{id}/similar` → `services/ml/duplicate_detector.find_similar_reports()` loads the
   currently *active* `MLModel` for `duplicate_detection` (if any — see `docs/MODEL_GOVERNANCE.md`)
   and returns candidate matches as a **suggestion only**. Nothing here writes to the report.
5. The moderator submits a decision via `PATCH /reports/{id}/status`. The handler enforces that
   `is_public` can only become `true` under an allow-listed set of resulting statuses — this check
   lives in the route handler itself, not in a reusable "can this become public" helper the client
   could call directly, which is deliberate: the one and only path to publication is this one
   server-side check.
6. The decision writes a `report_verification` row (report-specific history) **and** an `audit_logs`
   row (platform-wide privileged-action history) — two different tables for two different audiences
   (a report's own review trail vs. a system-wide security/compliance log).
7. If now public, the report appears on `GET /reports` via `IncidentReportPublicOut` — a schema that
   structurally has no field for the reporter's identity, so there is no runtime check to forget or
   bypass.

## Key architectural decisions and why

- **Portable types over two codebases.** `app/models/mixins.py`'s `GUID` and
  `app/models/vector_type.py`'s `Vector` are SQLAlchemy `TypeDecorator`s that render as native
  `UUID`/`pgvector VECTOR` on PostgreSQL and as `CHAR(36)`/JSON-text on SQLite. This means the exact
  same model code and the exact same Alembic migration run against both a zero-setup local SQLite
  file and a production Postgres+pgvector+PostGIS database — there is no "dev schema" vs. "prod
  schema" drift to manage. See `docs/DATABASE_SCHEMA.md`'s portability note.
- **Provider-agnostic AI from day one.** `services/ai/base.py`'s `LLMProvider`/`EmbeddingProvider`
  interfaces mean the orchestration code (`chat_service.py`, `retriever.py`) never imports a vendor
  SDK. Combined with the TF-IDF lexical fallback, the whole Dharma AI feature — including real,
  citable retrieval — works with zero AI credentials configured, and upgrading to a real provider
  later is additive, not a rewrite. See `docs/AI_RAG_GUIDE.md`.
- **ML governance as a schema, not a convention.** `datasets`/`dataset_versions`/`ml_models`/
  `ml_model_metrics`/`ml_training_jobs` exist so that "never auto-activate, only promote if strictly
  better, never delete a version" are facts the database itself can be queried to confirm, not just
  a rule a script happens to follow today. See `docs/MODEL_GOVERNANCE.md`.
- **Pydantic response schemas as the safety boundary, not a view filter.** `IncidentReportPublicOut`
  and `OrganisationOut` are separate classes from their full/authenticated counterparts, declaring
  only the fields that are safe to expose publicly. A future developer adding a new sensitive column
  to `IncidentReport` does not need to remember to also update a filtering function somewhere — the
  public schema simply doesn't have the new field unless someone deliberately adds it there too.
- **Server-authoritative RBAC everywhere.** Covered in `docs/SECURITY.md` in full; architecturally,
  the consequence is that the frontend can be treated as untrusted by the backend at all times, which
  simplifies reasoning about every other security property in the system.

## What's deliberately not in this architecture (yet)

- No message queue or background worker (`apscheduler` is installed but unused) — everything runs
  synchronously within a request or as a manually invoked script. See `docs/KNOWN_LIMITATIONS.md`.
- No caching layer (Redis is referenced in configuration for a future rate-limiter/queue upgrade, not
  currently used for caching or anything else).
- No API gateway or service mesh — this is a single FastAPI application and a single Next.js
  application, intentionally, at this stage of the project. `docs/DEPLOYMENT_GUIDE.md` covers how
  each deploys independently (Render for the backend, Vercel for the frontend) without needing either.
