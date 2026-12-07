# Security

This document states the actual threat model and security posture of this codebase as it stands —
verified by reading `backend/app/core/security.py`, `backend/app/core/deps.py`,
`backend/app/core/config.py`, `backend/app/api/v1/auth.py`, and `backend/app/main.py` directly — not
an aspirational security policy. Where something is not yet production-ready, this document says so
plainly and names the remediation, consistent with `docs/KNOWN_LIMITATIONS.md`.

## Safety by design (the non-negotiable part)

This is the one area treated as a permanent constraint on the schema and API, not just a policy
statement — see `docs/DATABASE_SCHEMA.md` for the full detail:

- **No identity-group field exists anywhere in the schema.** `incident_reports` has no column for an
  alleged perpetrator's religion, caste, or ethnicity — not hidden, not nullable-and-unused, simply
  absent. This cannot be worked around by a client because there is nowhere in the data model to put
  that information.
- **Public API responses structurally omit sensitive fields.** `IncidentReportPublicOut` and
  `OrganisationOut` are Pydantic schemas that don't declare reporter-identifying or contact fields —
  this is enforced by what the response model serializes, not by a runtime filter a different query
  parameter could bypass.
- **Publication requires a moderator decision**, gated server-side in `app/api/v1/reports.py` by an
  allow-listed set of statuses — `is_public` cannot be set to `true` by client input alone.
- **Server-authoritative roles** (see "Authentication & authorization" below).
- Automated tests assert these properties directly (e.g. scanning `IncidentReportPublicOut`'s field
  names), not just the policy intent.

## Authentication

- **Password hashing:** bcrypt via `passlib.context.CryptContext` (`app/core/security.py`).
  Passwords are never logged or stored in plaintext anywhere in the codebase.
- **Tokens:** JSON Web Tokens (`PyJWT`), signed with `JWT_SECRET_KEY` using `HS256`. Access tokens
  expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 30); refresh tokens after
  `REFRESH_TOKEN_EXPIRE_DAYS` (default 14). A `type` claim (`"access"` vs `"refresh"`) prevents a
  refresh token from being used in place of an access token or vice versa — `decode_token()` checks
  this explicitly.
- **Login does not leak which emails are registered:** `authenticate_user()` returns the identical
  error message ("Incorrect email or password") whether the email doesn't exist or the password is
  wrong — a deliberate choice to resist account enumeration.
- **`POST /auth/logout` is a server-side no-op.** JWTs here are stateless, and there is no
  revocation/denylist table. Logging out works only because the client discards its stored tokens;
  a previously issued access token remains valid until it naturally expires regardless of a logout
  call. The endpoint doesn't even require a valid token (verified: `def logout():` has no
  `Depends(get_current_user)`). **This was previously documented incorrectly** in an earlier draft
  of `docs/API_DOCUMENTATION.md`, which claimed server-side invalidation — that was a documentation
  bug, now corrected, not a feature that regressed. A production deployment wanting real revocation
  should add a `jti` claim to issued tokens and a short-lived denylist (e.g. Redis) checked in
  `get_current_user`.
- **Rate limiting on authentication endpoints, added during this project and verified working.**
  `/auth/login` and `/auth/reset-password` are limited to 10 requests/minute per client IP,
  `/auth/register` and `/auth/forgot-password` to 5/minute (`app/api/v1/auth.py`, using
  `slowapi`/`app/core/rate_limit.py`). This was not just written but actually exercised: both
  `backend/tests/test_rate_limiting.py` (re-enabling the limiter, which is disabled for the rest of
  the test suite — see that file's comment for why) and a live `uvicorn` process hit with 12
  sequential real HTTP requests confirmed the 11th `/auth/login` attempt correctly receives `429` —
  see `docs/TESTING_REPORT.md`. **What this does and doesn't close:** it stops the simplest
  single-instance brute-force or credential-stuffing attempt and buys time against automated
  signup/reset abuse. It is still an **in-process, per-instance** limiter with no failed-attempt
  counting tied to a specific account and no lockout — it resets on every restart and does not share
  state across more than one backend instance. A production deployment running more than one backend
  instance should move `Limiter`'s storage to a shared backend (slowapi supports Redis via
  `storage_uri`) rather than relying on the current in-memory store, which is the same upgrade path
  already needed for the `JOB_QUEUE_BACKEND=redis` work noted elsewhere in this document.
- **Password reset and email verification tokens are generated but never emailed.**
  `secrets.token_urlsafe(32)` tokens are stored on the `User` row
  (`password_reset_token` / `email_verification_token`) with expiries
  (`PASSWORD_RESET_TOKEN_TTL_MINUTES = 30`, `EMAIL_VERIFICATION_TOKEN_TTL_HOURS = 48`), but no
  SMTP/email-provider integration exists to deliver them (see `docs/KNOWN_LIMITATIONS.md`). In this
  deployment state, completing either flow requires an operator to read the token directly from the
  database — a real gap for self-serve use, not a security weakness in the token mechanism itself
  (the tokens are cryptographically random and time-limited; they are just undeliverable today).

## Authorization (RBAC)

Seven roles (`app/models/enums.py::UserRole`): `public_visitor`, `registered_user`,
`verified_contributor`, `temple_representative`, `researcher`, `moderator`, `administrator`.

**The single rule that matters most:** a JWT's `role` claim is read for convenience on
non-privileged paths, but it is never trusted as the sole gate for a privileged action. Every
`require_roles(...)`-gated dependency in `app/core/deps.py` re-fetches the `User` row from the
database and checks its *current* `role` and `is_active` status on every request. Concretely, this
means:

- A role change made by an administrator takes effect on the user's very next request — not when
  their existing token happens to expire.
- A deactivated account (`is_active=False` or `deactivated_at` set) is rejected immediately, even if
  its access token hasn't expired yet, because `get_current_user()` checks `is_active` on every call,
  not only at login.
- An account cannot deactivate itself (`PATCH /admin/users/{id}/deactivate` explicitly blocks
  self-deactivation — see `docs/API_DOCUMENTATION.md`), preventing an accidental or malicious
  administrator lockout of the whole admin pool down to zero.

Role-gated access levels used across the API (`require_moderator`, `require_admin`,
`require_temple_rep_or_above`, `require_analyst`) are documented endpoint-by-endpoint in
`docs/API_DOCUMENTATION.md`.

## Input validation and injection resistance

- **SQL injection:** all database access goes through SQLAlchemy's ORM query builder
  (`db.query(...)`, `select(...)`) with parameter binding — no raw string-interpolated SQL exists
  anywhere in `backend/app/`. This was not spot-checked only; it's a structural property of using the
  ORM exclusively for application queries.
- **Request validation:** every endpoint's request body is a Pydantic v2 schema, so malformed types,
  missing required fields, and out-of-range values are rejected with a `422` before any handler code
  runs.
- **Mass-assignment protection:** a user's `role` is never accepted from `POST /auth/register` or
  `PATCH /users/me` — it's a server-controlled default (`UserRole.REGISTERED_USER`) and can only be
  changed via the dedicated, admin-only `PATCH /admin/users/{id}/role` endpoint, which writes an
  audit log entry.

## File uploads

`STORAGE_BACKEND`, `LOCAL_STORAGE_DIR`, `MAX_UPLOAD_SIZE_MB` (default 20), and
`ALLOWED_UPLOAD_MIME_TYPES` (default `application/pdf,image/jpeg,image/png,image/webp`) exist as
configuration in `.env.example` and `app/core/config.py`, and `report_evidence` / `property_record_documents`
/ `heritage_documents` have columns ready to record a stored file's metadata (MIME type, size,
`scan_status`). **However, there is no actual upload endpoint wired to a storage backend in this
codebase today** — see `docs/KNOWN_LIMITATIONS.md`. Treat file upload, and anything that depends on
it (malware/MIME scanning via `scan_status`, OCR), as not yet functional end-to-end. This
configuration exists for forward compatibility, not as a claim that uploads work.

## Transport, CORS, and secrets

- **CORS** is configured via `CORS_ALLOWED_ORIGINS` (comma-separated), read into
  `Settings.cors_origins_list` and passed to `CORSMiddleware` with `allow_credentials=True`,
  `allow_methods=["*"]`, `allow_headers=["*"]`. The default in `.env.example` is
  `http://localhost:3000` only — a production deployment must set this explicitly to its real
  frontend origin(s); the wildcard methods/headers are intentionally permissive on the (tightly
  restricted) origin list, not on an open origin.
- **No secret ships in this repository.** `.env.example` contains only placeholder blanks and
  explicitly-fake defaults (e.g. `JWT_SECRET_KEY=CHANGE_ME_TO_A_LONG_RANDOM_SECRET`) — grep the repo
  yourself; there is no real API key, password, or credential committed anywhere, including in test
  fixtures and the dev SQLite database's seed data.
- **`JWT_SECRET_KEY` defaults to an obviously-fake placeholder** (`Settings.jwt_secret_key`'s
  Pydantic default). It is each deployer's responsibility to override it with a real random value
  (`python -c "import secrets; print(secrets.token_urlsafe(64))"`, as `.env.example` itself
  instructs) before deploying anywhere reachable by the public — the application does not currently
  refuse to start or warn at runtime if the placeholder is left in place in a non-development
  `APP_ENV`. That start-up check would be a reasonable hardening addition.
- **TLS** is not terminated by this application itself — it's expected to run behind a TLS-terminating
  reverse proxy or platform load balancer (Render/Vercel both provide this by default; see
  `docs/DEPLOYMENT_GUIDE.md`).

## Privacy-relevant mechanisms

- **Consent is append-only.** `user_consents` rows are only ever added, never edited or deleted, so
  there is always a complete history of what a user agreed to and when — see
  `docs/PRIVACY_POLICY.md` §3 and `docs/DATABASE_SCHEMA.md`.
- **Contact details are consent-gated.** `GET /community/organisations/{id}/contact` returns an
  organisation's phone/email only when `contact_publication_consent=true` on that record — checked
  server-side, not a frontend-only hide.
- **Account deletion is a reviewed request, not an instant hard delete.** `POST
  /users/me/deletion-request` creates a `data_deletion_requests` row that an administrator must
  explicitly process (`PATCH /admin/deletion-requests/{id}`) — there is currently no automated
  purge/anonymization job that runs when a request is approved; approving a request today is a
  status change that an operator must still act on manually. This is worth hardening before a real
  deployment with real user data.
- **Soft deletes.** `temples.deleted_at` (and other `SoftDeleteMixin`-based tables) exclude a record
  from listings without physically removing it — relevant for audit/legal-hold purposes, but also
  means "deleted" data is not actually erased from the database by that action alone.

## Audit trail

Every privileged mutation (role change, account deactivation, deletion-request review, report
moderation decision, temple verification decision, ML model promotion/rollback) writes an
`audit_logs` row with the actor, action, target, and a JSON detail blob — see
`docs/DATABASE_SCHEMA.md`'s `audit_logs` table and `docs/MODEL_GOVERNANCE.md` for the ML-specific
case. `GET /admin/audit-log` (admin-only) is the read surface for this. There is currently no
automated alerting on suspicious audit patterns (e.g. a burst of role changes) — the log is queryable
but not monitored by anything in this codebase.

## What's genuinely production-ready vs. what isn't

| Area | Status |
|---|---|
| Password hashing, JWT signing/verification, role re-checking on every request | Production-ready |
| SQL injection resistance (ORM-only queries), request validation (Pydantic) | Production-ready |
| Structural safety-by-design (no identity field, schema-level public-field omission, moderator-gated publication) | Production-ready — this is architecture, not configuration |
| Consent ledger, contact-detail gating, audit logging | Production-ready |
| Auth endpoint rate limiting / brute-force protection | Implemented and verified (per-IP, in-process) — needs a shared backend (Redis) before a multi-instance production deployment |
| **Server-side logout / token revocation** | **Not implemented — tokens are valid until natural expiry regardless of logout** |
| **Email delivery for password reset / verification** | **Not implemented — tokens exist but can't be delivered to users** |
| File upload storage + MIME/malware scanning | Schema and config only — no working upload endpoint yet |
| Cross-instance rate limiting / shared state | In-process only; needs Redis for multi-instance deployment |
| Automated purge on approved deletion requests | Manual today — approval doesn't trigger an automated purge job |
| Security monitoring / alerting on audit log | Not implemented — log exists, nothing watches it |

Anyone taking this platform to production should treat the bolded rows above as launch blockers, not
nice-to-haves, given what this platform is for.
