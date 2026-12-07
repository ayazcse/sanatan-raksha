# API Documentation

The canonical, always-current reference is the auto-generated OpenAPI documentation served by the
running backend at **`/docs`** (Swagger UI) and **`/redoc`**, with the raw schema at
**`/openapi.json`**. This document is a hand-written index to navigate that by module, with the
authorization level each endpoint actually enforces (verified against
`backend/app/core/deps.py` and each router's `Depends(...)`, not assumed).

All endpoints are prefixed with `/api/v1`. 50 endpoints total (verified by enumerating
`app.routes` on the running application, excluding infrastructure routes like `/health`, `/docs`
and `/openapi.json`), grouped below.

## Authorization levels used in this document

| Level | Meaning |
|---|---|
| **Public** | No token required |
| **Public (optional auth)** | Works without a token; behaviour changes if one is sent (e.g. anonymous incident reports) |
| **Authenticated** | Any logged-in user, any role |
| **Temple rep+** | `temple_representative`, `moderator`, or `administrator` |
| **Moderator+** | `moderator` or `administrator` |
| **Analyst+** | `researcher`, `moderator`, or `administrator` |
| **Admin only** | `administrator` |

Every "privileged" level above is enforced by re-reading the user's role from the `users` table on
each request (`app/core/deps.py::require_roles`) — a JWT's role claim is never trusted on its own.

## Auth (`/auth`)

| Method & path | Auth | Purpose |
|---|---|---|
| `POST /auth/register` | Public | Create an account (role always starts as `registered_user`, never client-chosen) |
| `POST /auth/login` | Public | Returns access + refresh JWTs |
| `POST /auth/refresh` | Public (refresh token in body) | Exchange a refresh token for a new access token |
| `POST /auth/logout` | Public (no token checked) | **Server-side no-op.** JWTs are stateless and there is no revocation list, so this endpoint does not invalidate the token — logout is enforced purely by the client discarding its stored tokens. See `docs/KNOWN_LIMITATIONS.md`. |
| `GET /auth/me` | Authenticated | Current user's profile and role |
| `POST /auth/forgot-password` | Public | Generates a reset token (see `docs/KNOWN_LIMITATIONS.md` — no email delivery yet) |
| `POST /auth/reset-password` | Public (token in body) | Completes a password reset |
| `GET /auth/verify-email` | Public (token in query) | Completes email verification |

## Users (`/users`)

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /users/me` | Authenticated | Same payload as `/auth/me` |
| `PATCH /users/me` | Authenticated | Update `full_name` / `phone_number` |
| `POST /users/me/consents` | Authenticated | Append a consent record (see `docs/DATABASE_SCHEMA.md`'s `user_consents`) |
| `POST /users/me/deletion-request` | Authenticated | Submit an account-deletion request for admin review |

## Public (`/public`)

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /public/stats` | Public | Coarse, public-safe aggregate counts (homepage stat tiles) — distinct from `/analytics/overview`, which is privileged and far more detailed |

## Temples (`/temples`) — Module C

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /temples` | Public | Search/filter directory (by state, district, category, verification status, free text) |
| `POST /temples` | Authenticated | Submit a new temple record (starts `unverified`) |
| `GET /temples/mine` | Authenticated | The current user's own submissions |
| `GET /temples/verification-queue` | Moderator+ | Temples awaiting a verification decision |
| `GET /temples/slug/{slug}` | Public | Detail page lookup by slug |
| `GET /temples/{temple_id}` | Public | Detail page lookup by ID |
| `PATCH /temples/{temple_id}` | Temple rep+ | Edit a temple's details |
| `POST /temples/{temple_id}/sources` | Temple rep+ | Add a citation source |
| `PATCH /temples/{temple_id}/verification-status` | Moderator+ | Verify / reject / request more evidence |

## Legal Awareness Centre (`/legal`) — Module G

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /legal/categories` | Public | List of legal-resource categories |
| `GET /legal/resources` | Public | Search/filter legal resources |
| `POST /legal/resources` | Moderator+ | Add a new legal resource (moderator-authored/reviewed only — not open submission, since legal citations need a higher bar) |
| `GET /legal/resources/{resource_id}` | Public | Detail view |

## Property & Legal Records — Module D

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /property-records` | Public | Lists only moderator-verified official records |
| `POST /property-records` | Authenticated | Submit a record for review; starts `pending_review` |
| `GET /property-records/mine` | Authenticated | View the current user's submissions |
| `GET /property-records/moderation-queue` | Moderator+ | Review pending records |
| `PATCH /property-records/{id}/verification-status` | Moderator+ | Change status with a required note and audit trail |

This is a source index, not a title-search, title-insurance, encroachment determination or legal-advice service. No evidence uploads are enabled.

## Heritage Preservation Archive — Module H

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /heritage/documents` | Public | Lists only moderator-verified archive entries |
| `POST /heritage/documents` | Authenticated | Submit metadata and an HTTPS link to an existing public source |
| `GET /heritage/documents/mine` | Authenticated | View the current user's submissions |
| `GET /heritage/documents/moderation-queue` | Moderator+ | Review pending archive entries |
| `PATCH /heritage/documents/{id}/verification-status` | Moderator+ | Change status with a required note and audit trail |

The archive is link/metadata-only. It does not host uploads, perform OCR, or independently authenticate artefacts or copyright claims. A public listing means the entry passed platform review, not that the artefact's historical authenticity is certified.

## Incident reports (`/reports`) — Module E, the safety-critical module

| Method & path | Auth | Purpose |
|---|---|---|
| `POST /reports` | Public (optional auth) | Submit a report — anonymously (no token) or attributed (token present); `reporter_consent_given` is required either way |
| `GET /reports` | Public | Lists only reports where `is_public=true` (set exclusively by moderator decision) |
| `GET /reports/mine` | Authenticated | The current user's own submitted reports, any status |
| `GET /reports/moderation-queue` | Moderator+ | All reports awaiting a decision, regardless of `is_public` |
| `GET /reports/{report_id}/similar` | Moderator+ | ML-assisted duplicate-candidate suggestions — advisory only, see `docs/ML_TRAINING_GUIDE.md` |
| `GET /reports/{report_id}` | Authenticated | Full detail (reporter or moderator+; ownership checked in the handler) |
| `PATCH /reports/{report_id}/status` | Moderator+ | The only way a report's status or `is_public` flag changes |

`IncidentReportPublicOut` (used by `GET /reports`) structurally omits reporter-identifying fields —
this is a Pydantic schema difference from `IncidentReportOut`, not a runtime filter, so it can't be
bypassed by a different query parameter.

## Community directory (`/community`) — Module I

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /community/categories` | Public | Organisation categories |
| `GET /community/organisations` | Public | Directory listing (never includes contact details) |
| `POST /community/organisations` | Authenticated | Submit a new organisation |
| `GET /community/organisations/{org_id}` | Public | Detail view (no contact details) |
| `GET /community/organisations/{org_id}/contact` | Authenticated | Returns contact details **only if** `contact_publication_consent=true` on that record |

## Dharma AI (`/ai`) — Module F

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /ai/status` | Public | Whether an AI provider is configured — the frontend checks this before showing a chat UI, so it never fakes a response |
| `POST /ai/conversations` | Public (optional auth) | Start a conversation |
| `GET /ai/conversations/{conversation_id}` | Public (optional auth) | Conversation history |
| `POST /ai/conversations/{conversation_id}/messages` | Public (optional auth) | Send a message; returns the assistant's reply with citations. Returns `503` honestly if no AI provider is configured — never a fabricated answer |

## Analytics (`/analytics`) — Module J

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /analytics/overview` | Analyst+ | Real aggregate counts and breakdowns across temples, reports, legal resources, organisations, users, ML model governance, and moderation backlog. Deliberately returns **counts and category/state breakdowns only** — never individual report content or anything that could re-identify a reporter or enable profiling by religion/caste/ethnicity (there's no such field to aggregate by in the first place) |

## Admin (`/admin`)

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /admin/users` | Admin only | List/search users |
| `PATCH /admin/users/{user_id}/role` | Admin only | Change a user's role (audited) |
| `PATCH /admin/users/{user_id}/deactivate` | Admin only | Deactivate an account (cannot deactivate self) |
| `GET /admin/deletion-requests` | Admin only | Review pending account-deletion requests |
| `PATCH /admin/deletion-requests/{request_id}` | Admin only | Mark a deletion request processed/rejected (audited) |
| `GET /admin/ml-models` | Admin only | Full model-governance view — every trained version, active or not, with metrics |
| `GET /admin/audit-log` | Admin only | Recent privileged actions |

Report moderation (`/reports/moderation-queue`, `/reports/{id}/status`) and temple verification
(`/temples/verification-queue`, `/temples/{id}/verification-status`) are reachable by `moderator`
as well as `administrator`, so they live in their own routers rather than under `/admin` — see the
tables above.

## Error format

FastAPI's default error shape is used throughout: `{"detail": "..."}` for a single error, or
`{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` for a Pydantic validation error (422).
Authorization failures are `401` (no/invalid token) or `403` (valid token, insufficient role) —
never a `404` used to hide the existence of a resource, except where a handler explicitly chooses
to (e.g. a non-owner, non-moderator fetching someone else's private report).

## Rate limiting

Two independent limiters exist, both in-process (reset on restart, not shared across multiple
backend instances — see `docs/SECURITY.md`):

- **Auth endpoints**, per client IP, via `slowapi` (`app/core/rate_limit.py`,
  `app/api/v1/auth.py`): `POST /auth/login` and `POST /auth/reset-password` at 10/minute;
  `POST /auth/register` and `POST /auth/forgot-password` at 5/minute. A request over the limit gets
  `429 Too Many Requests`. Verified working both by `backend/tests/test_rate_limiting.py` and by
  sending 12 real sequential HTTP requests to a live running server and observing the 11th
  `/auth/login` attempt return `429` — see `docs/TESTING_REPORT.md`.
- **Dharma AI chat**, per authenticated user, hand-rolled in
  `app/services/ai/chat_service.py::_check_rate_limit`: `AI_MAX_REQUESTS_PER_MINUTE_PER_USER`
  (default 10/minute) on `POST /ai/conversations/{id}/messages`.

No other endpoint in the API has any rate limiting.
