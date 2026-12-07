# Testing Report

What's tested, how, and the actual output of the last real run of each — not a description of what
testing *should* exist. Every number and PASS/FAIL line below came from actually executing the
command shown, during this project's development, not from memory or estimation.

## Backend: automated test suite (pytest)

```bash
cd backend
DATABASE_URL=sqlite:///./final_test.db python3 -m pytest -v
```

**Result: 87 passed, 0 failed, 1 warning (pytest-asyncio deprecation notice, not a bug), 32.93s.**

| File | Tests | What it covers |
|---|---|---|
| `test_admin.py` | 7 | User list/search, role change (audited), deactivation (incl. self-deactivation block), deletion-request workflow, ML model governance list, audit log |
| `test_ai_chat.py` | 9 | Dharma AI conversation lifecycle, TF-IDF lexical retrieval with citations, honest `503` when no provider configured |
| `test_analytics.py` | 4 | `/analytics/overview` real aggregate counts, role gating |
| `test_auth.py` | 13 | Register/login/refresh/logout, email verification, password reset, role defaults to `registered_user` regardless of client input |
| `test_community.py` | 6 | Organisation directory, consent-gated contact details |
| `test_config_env_file.py` | 1 | Regression test for the `.env`-at-repo-root resolution bug described in `docs/LOCAL_SETUP.md` (fixed during this project; this test guards against it recurring) |
| `test_health.py` | 2 | `/health` and root liveness |
| `test_legal.py` | 4 | Legal resource search/filter, moderator-only creation |
| `test_ml_duplicate_detection.py` | 3 | In-process TF-IDF train → persist → register-as-active → inference round trip; confirms a near-duplicate is found and an unrelated report excluded |
| `test_public_stats.py` | 2 | Public, coarse aggregate stats endpoint |
| `test_rate_limiting.py` | 3 | Auth-endpoint rate limiter actually trips at the documented thresholds; confirms an unrelated endpoint is unaffected (see "Rate limiting" below) |
| `test_rbac.py` | 5 | Role-gated dependencies reject insufficient roles; DB role takes precedence over a JWT's (now-stale) role claim |
| `test_reports.py` | 15 | Incident report submission (anon + attributed), moderation queue, status transitions, `IncidentReportPublicOut` structurally omits reporter-identifying fields (scans the schema's own field list, not just a sample response) |
| `test_temples.py` | 10 | Temple directory, submission, source citations, verification queue and decisions |
| `test_users.py` | 3 | Profile update, consent recording, deletion request |

## Frontend: production build

```bash
cd frontend
rm -rf .next && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run build
```

**Result: compiled successfully (13.9s), TypeScript check passed (3.8s), all 22 routes generated with
no errors** — 15 statically prerendered (`○`), 5 server-rendered on demand (`ƒ`: `/`, `/community`,
`/legal`, `/reports`, `/temples`, `/temples/[id]`), plus the framework's `/_not-found`.

No automated frontend unit/component test suite exists (Vitest is installed and configured but no
test files have been written) — see `docs/KNOWN_LIMITATIONS.md`. Frontend correctness is verified by
the build itself (TypeScript catches a large class of errors) plus the end-to-end browser checks
below, which exercise real rendered pages, not by unit tests of individual components.

## End-to-end: real browser, real backend, real frontend

```bash
cd backend && DATABASE_URL=sqlite:///./e2e_final.db alembic upgrade head
DATABASE_URL=sqlite:///./e2e_final.db JWT_SECRET_KEY=test-secret uvicorn app.main:app --port 8000 &
cd frontend && npm run build && NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 npm start -- --port 3000 &
API_BASE_URL=http://127.0.0.1:8000 WEB_BASE_URL=http://127.0.0.1:3000 \
    DATABASE_URL=sqlite:///./backend/e2e_final.db python3 tests/e2e/verify_dashboard.py
```

**Result, against a freshly migrated, empty database: 22/22 checks passed.**

```
PASS - submitted test report via API
PASS - plain user sees dashboard welcome
PASS - plain user dashboard has no Admin nav link
PASS - plain user blocked from /admin
PASS - plain user blocked from analytics
PASS - moderator sees Moderation queue heading
PASS - moderator sees the submitted test report in queue
PASS - duplicate-check reflects real model state honestly
PASS - report removed from queue after moderation decision
PASS - submitted test temple via API
PASS - moderator sees Verification queue heading
PASS - moderator sees the submitted test temple in queue
PASS - admin sees Platform analytics heading
PASS - admin analytics shows real temple total
PASS - admin sees Admin panel heading
PASS - admin sees Users tab by default
PASS - ML models tab shows either a real trained model or an honest empty state
PASS - settings page shows account email
PASS - settings page shows data-use preferences
PASS - profile update form saved successfully
PASS - profile update persisted server-side
PASS - consent toggle saved successfully
```

Screenshots from this run are in `tests/e2e/screenshots/` (overwritten on each run): dashboard
overview, moderator's report and temple queues, admin analytics, admin panel (users/ML
models/audit log tabs), and the settings page.

**Reported honestly, not smoothed over:** an earlier run of this same script, immediately after the
backend and frontend processes had just been started (cold), failed on the very first
`wait_for_selector("text=Welcome back", ...)` with a 20-second timeout. Re-running it seconds later
against the same already-warm servers passed 22/22, and a subsequent run against a completely fresh
database also passed 22/22 on the first try. This looks like first-request cold-start latency (first
real hit to a just-started `uvicorn`/`next start` process) rather than an application defect — but it
is reported here rather than silently retried-until-green, because "ran it until it passed" is not
the same claim as "it works reliably." If this script is automated (e.g. in CI), add a brief
health-check-and-wait loop against both `/health` and the frontend's root before the first real
assertion, rather than relying on the first test's own timeout to absorb cold-start time.

## ML pipeline: train → promote → rollback

Run against a fresh database as part of this same final verification pass:

```bash
DATABASE_URL=sqlite:///./backend/e2e_final.db python3 ml/training/duplicate_detection/train.py
DATABASE_URL=sqlite:///./backend/e2e_final.db python3 ml/training/duplicate_detection/promote.py
```

```
Vectorizer fit on 23 documents, vocabulary size 420.
Selected threshold=0.2 from 14 train pairs (F1=1.000).
Held-out test metrics on 7 pairs: {'precision': 1.0, 'recall': 1.0, 'f1': 1.0, 'accuracy': 1.0}
Trained duplicate_detection model v3 (artifact: ml/models/duplicate_detection/v3/vectorizer.joblib).

Promoted duplicate_detection v3: promoted (no currently active model for this task)
```

(Version numbering — `v3` here — comes from scanning the shared `ml/models/` directory on disk,
which already held `v1`/`v2` from earlier training runs during development against a different
database file; each database's own `ml_models` table is independent of that shared directory. This
is expected behavior, not a bug, but worth knowing if you see version numbers that don't start at
`v1` against a database you just created.) See `docs/ML_TRAINING_GUIDE.md` for the full train →
promote → rollback walkthrough, including the previously recorded verification that a tied/non-improving
candidate is correctly refused promotion, and that rollback correctly reactivates an earlier version.

**What F1 = 1.0 means here, restated plainly because it's easy to misread:** this is the correct,
honestly computed score on a small, hand-authored synthetic evaluation set (`[SYNTHETIC EVAL]`-tagged
— see `docs/ML_TRAINING_GUIDE.md`), reflecting how cleanly separable that small synthetic set is. It
is not a claim about real-world duplicate-detection accuracy.

## Rate limiting: verified at two levels

1. **Automated**: `backend/tests/test_rate_limiting.py` (3 tests, included in the 87 above) confirms
   `/auth/login` and `/auth/register` return `429` once their documented thresholds are exceeded, and
   that an unrelated endpoint is unaffected.
2. **Live, real HTTP, during this project's development**: a running `uvicorn` process (not the test
   client) was sent 12 real sequential `POST /api/v1/auth/login` requests via `curl`. The first 10
   returned `401` (wrong password, as expected); the 11th and 12th returned `429`. Exact output:
   ```
   attempt 1 -> 401     attempt 7 -> 401
   attempt 2 -> 401     attempt 8 -> 401
   attempt 3 -> 401     attempt 9 -> 401
   attempt 4 -> 401     attempt 10 -> 401
   attempt 5 -> 401     attempt 11 -> 429
   attempt 6 -> 401     attempt 12 -> 429
   ```

## Manual verification not captured by an automated script

A few things were checked directly rather than through a test file, because they're one-time
structural facts rather than ongoing behavior to regression-test:

- `database/schema.sql`'s 26 `CREATE TABLE` statements were generated by actually running
  `scripts/export_schema.py` against the live model metadata (not hand-written) — see
  `database/README.md`.
- `docs/DATABASE_SCHEMA.md` and `docs/API_DOCUMENTATION.md`'s table/endpoint lists and counts (26
  tables, 50 endpoints) were produced by live Python introspection of `Base.metadata.tables` and
  `app.routes` respectively, not from memory, and were re-verified during this final pass.
- `requirements.txt` was checked for unused/misleading dependencies: `python-jose` was pinned but
  never imported anywhere (the app uses `pyjwt` exclusively) and has been removed; `slowapi` was
  pinned but unused until the auth rate limiter above was added during this project, at which point
  it became genuinely used.

## What "all tests pass" does and doesn't tell you

Passing tests confirm the behavior they actually exercise. They do not confirm:
- Real-world ML accuracy (see the synthetic-evaluation caveat above and `docs/ML_TRAINING_GUIDE.md`).
- Production readiness of the gaps listed in `docs/SECURITY.md`'s readiness table (email delivery,
  cross-instance rate limiting, file upload storage) — none of these have passing tests because the
  underlying functionality doesn't exist yet, not because it's untested.
- Behavior under real concurrent load — all testing here is functional/correctness testing, not load
  or performance testing, and no load test exists in this repository.

`docs/KNOWN_LIMITATIONS.md` remains the complete, authoritative list of what isn't done or isn't fully
tested; this document is the record of what was actually run and what it actually returned.
