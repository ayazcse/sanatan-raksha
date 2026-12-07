# Known Limitations

This document exists because a platform that claims to protect people's rights loses credibility
the moment it overstates what it does. Everything below is an honest account of what is **not**
done, not fully done, or done only to MVP standard, as of this writing. If something isn't listed
here, it's reasonable to assume it works as described elsewhere in `docs/` — but verify against
`docs/TESTING_REPORT.md` for anything load-bearing.

## Not built at all

- **Module D — Property & Legal Records is an MVP, not a title-verification service.** The API supports authenticated submissions, contributor-private views, moderator queues, audited status changes, and public listing of moderator-verified official records. It does not ingest land-registry data, determine ownership, establish possession, detect encroachment, or provide legal opinions. Supporting document uploads are not enabled.
- **Module H — Heritage Preservation Archive is metadata/link-only.** Contributors can submit HTTPS links to existing public source material with attribution and licence metadata; entries remain unpublished until moderator review. The archive does not upload or host files, run OCR, authenticate historical artefacts, or independently validate copyright/licence claims. The legacy `/dashboard/documents` screen may still show the earlier placeholder; public archive browsing is at `/heritage`.
- **Background job scheduling.** `apscheduler` is a pinned dependency in
  `backend/requirements.txt` but nothing currently schedules a job with it. There is no recurring
  retraining, no scheduled data-source refresh, no scheduled digest email.
- **OCR for scanned documents or inscriptions.** No OCR engine is wired in, despite
  `OCR_ENGINE`-shaped configuration being anticipated in `.env.example` comments in earlier drafts
  of this project; nothing currently calls an OCR library.
- **Redis-backed rate limiting / job queue.** `JOB_QUEUE_BACKEND` and `REDIS_URL` exist in
  configuration for forward-compatibility, but the current rate limiter is in-process only (see
  `docs/SECURITY.md`) and nothing uses a queue backend yet.
- **Frontend automated tests.** Vitest is installed and configured (`npm run test`), but no test
  files have been written. All frontend verification to date has been manual/scripted Playwright
  checks (see `docs/TESTING_REPORT.md`), not a committed, repeatable test suite.
- **A dedicated favicon and app icons.** The site currently serves Next.js's default; browsers will
  log a harmless 404 for `/favicon.ico` until one is added.

## Built, but narrower than the original spec implied

- **ML subsystem is one model, not a full suite.** Only duplicate-report detection
  (TF-IDF + cosine similarity) is implemented. There is no classification model, no anomaly
  detection model, and no broader "controlled automatic learning pipeline" beyond the
  train → evaluate → promote → (optionally) rollback scripts for this one task. See
  `docs/ML_TRAINING_GUIDE.md`.
- **Duplicate-detection evaluation set is synthetic.** There isn't yet enough real,
  moderator-confirmed duplicate-report volume to evaluate against. The model is evaluated against a
  small, hand-authored, clearly tagged synthetic paraphrase set
  (`ml/training/duplicate_detection/eval_pairs.py`). Its near-perfect metrics reflect how separable
  that small synthetic set is, **not** real-world accuracy — treat the model as a moderator-assist
  suggestion tool, not a ground truth, until it's been re-evaluated against real labelled data (the
  code path for that swap is documented in `docs/ML_TRAINING_GUIDE.md`).
- **Data acquisition is a one-time seed script, not an ingestion pipeline.** `scripts/seed_data.py`
  inserts a small, hand-curated set of real, source-cited temples/legal resources/organisations
  (5 temples, 5 legal resources, 3 organisations) plus 2 explicitly labelled synthetic demo
  incident reports. There is no scraper, no scheduled refresh, and no bulk importer for the
  "real data acquisition from ASI/Incredible India/India Code at scale" the original brief
  envisioned. `data-ingestion/README.md` describes how to build that without pretending it exists.
- **Analytics dashboard has no time-series database.** `submissions_by_month` in
  `/api/v1/analytics/overview` is computed by pulling every report's `created_at` into Python and
  bucketing it — correct, but won't scale past tens of thousands of reports without an actual
  SQL-level aggregation rewrite.
- **All rate limiting is in-process, not shared across instances.** `POST
  /ai/conversations/{id}/messages` (`app/services/ai/chat_service.py`) and the `/auth/login`,
  `/auth/register`, `/auth/forgot-password`, `/auth/reset-password` endpoints
  (`app/api/v1/auth.py`, via `slowapi`) are all rate-limited, and this was verified working both by
  an automated test (`backend/tests/test_rate_limiting.py`) and by hitting a live running server
  with real HTTP requests (see `docs/TESTING_REPORT.md`). But every one of these limiters resets on
  restart and does not share counts across more than one backend instance — a multi-instance
  production deployment needs a shared store (slowapi supports Redis) before this protection is
  meaningful at scale. See `docs/SECURITY.md`. (Earlier drafts of this document and of
  `docs/API_DOCUMENTATION.md` went back and forth on whether auth endpoints were rate-limited — at
  one point none were, which was correctly flagged here as a gap, and that gap has since been
  closed for real with the per-IP limiter described above, verified rather than assumed.)
- **`POST /auth/logout` does not invalidate anything server-side.** JWTs here are stateless and
  there is no token denylist/revocation table, so this endpoint is a no-op that doesn't even check
  for a valid token — "logging out" only works because the client discards its stored tokens. A
  stolen access token remains valid until it naturally expires (`ACCESS_TOKEN_EXPIRE_MINUTES`,
  default 30) regardless of whether the legitimate user "logged out." A production deployment
  wanting real server-side revocation should add a short-lived denylist keyed by a JWT `jti` claim
  (e.g. in Redis), which the token-issuance code does not currently include.
- **Email sending is not implemented.** `POST /auth/forgot-password` and the email-verification
  flow generate and store tokens correctly, but there is no SMTP/email-provider integration to
  actually deliver them. In this deployment state, a user would need the token handed to them
  out-of-band (e.g. read directly from the database by an operator) to complete these flows. This
  is a real gap for any deployment intending to let users self-serve password resets.
- **Evidence file storage is schema-only.** `report_evidence` records file metadata (MIME type,
  size, scan status) but there is no configured object-storage backend wired to an actual upload
  endpoint in this codebase snapshot — `STORAGE_BACKEND`-shaped settings exist for forward
  compatibility. Treat file upload as not yet functional end-to-end.

## Deliberately out of scope (by design, not oversight)

- **No identity-group field or filter, anywhere.** This is not a limitation to fix — see
  `docs/SECURITY.md`'s "Safety by design" section for why.
- **No public accusation or "wall of shame" view of any kind.** Also by design.
- **No automatic moderation or auto-publication.** Every status change that makes something public
  requires a human moderator decision, logged in the audit trail. The duplicate-detection model
  never changes a report's status by itself.

## Infrastructure caveats specific to how this was built and verified

- Development and testing in this repository's history ran inside a sandboxed cloud container with
  a few environment-specific quirks, documented inline in code comments where they mattered
  (self-hosted fonts instead of `next/font/google`, because the sandbox blocked
  `fonts.googleapis.com`; `NEXT_PUBLIC_*` env vars needing a rebuild, not just a restart, to take
  effect). None of these are production concerns, but they explain a few choices in the code that
  might otherwise look unusual (e.g. why fonts are npm packages, not Google Fonts links).
- **`next dev` (Turbopack) does not reliably hydrate client components in this sandbox.** Diagnosed
  directly during this project: running the frontend with `npm run dev` here, the Turbopack dev
  server's HMR WebSocket handshake fails (`ERR_INVALID_HTTP_RESPONSE`) on every connection attempt,
  and — specifically in this environment — client components past that point never hydrate at all
  (confirmed with temporary logging: neither a page component's render nor its `useEffect`s ever
  ran client-side; a login form fell back to a native, non-JS HTML form submission). This looked
  exactly like an application bug (a dashboard stuck on "Loading…" forever) until isolated. Running
  the identical code as a production build instead (`npm run build && npm start`) hydrates
  correctly every time — this is also what `tests/e2e/verify_dashboard.py` and every Playwright
  verification referenced in `docs/TESTING_REPORT.md` were actually run against, and it is what any
  real deployment (Vercel) serves anyway, so this is a dev-tooling quirk of this one sandbox, not a
  product defect. If you ever see a page hang on a loading state while developing in a similarly
  restricted/proxied network environment, try `npm run build && npm start` before assuming the
  application code is at fault.
- The dev SQLite database (`backend/dev.db`) accumulates test/demo data across manual verification
  runs during development. A fresh deployment should start from a clean database and run
  `alembic upgrade head` + `scripts/seed_data.py` itself, not copy this file.

## How to read this document going forward

Whoever extends this platform should update this file in the same commit that closes a gap listed
here, and add a new entry the moment a shortcut is taken under time pressure. A known limitation
that's been fixed and left listed is confusing; a real limitation that's missing from this file is
worse — it's exactly the kind of overstatement this project explicitly set out to avoid.
