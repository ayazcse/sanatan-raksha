# Database Schema

This document is generated from the actual SQLAlchemy models (`backend/app/models/`) and the
applied Alembic migration (`backend/alembic/versions/4928be74285e_initial_schema.py`) — it
describes what the database really contains, not an aspirational design. 26 tables, grouped by
module below. Every table has `id` (UUID primary key), `created_at` and `updated_at`
(`backend/app/models/mixins.py`'s `UUIDPKMixin`/`TimestampMixin`) even where not listed explicitly.

**Portability note:** types shown are the ones SQLite reports in this dev environment. On
PostgreSQL, `CHAR(36)` columns are native `UUID`, and `document_chunks.embedding` is a real
`pgvector` column instead of a JSON-encoded text fallback — see `backend/app/models/mixins.py`
(`GUID` type) and `backend/app/models/vector_type.py` (`Vector` type) for exactly how this works on
both databases from the same model code.

## Users & access control

### `users`
Account record and the single source of truth for authorization.
- `email`, `hashed_password` (bcrypt via passlib), `full_name`, `phone_number`
- `role` — one of `public_visitor`, `registered_user`, `verified_contributor`,
  `temple_representative`, `researcher`, `moderator`, `administrator`
  (`app/models/enums.py::UserRole`). **The JWT's role claim is advisory only** — every privileged
  endpoint re-reads this column from the database (`app/core/deps.py`).
- `is_active`, `deactivated_at` — a deactivated account can no longer authenticate for new actions
- `is_email_verified`, `email_verification_token`, `email_verification_sent_at`
- `password_reset_token`, `password_reset_expires_at`
- `last_login_at`

### `user_consents`
Append-only consent ledger — never updated in place, only added to, so there's always a full
history of what a user agreed to and when (see `docs/PRIVACY_POLICY.md` §3).
- `user_id` → `users.id`, `consent_type`, `granted`, `policy_version`, `ip_address`

### `data_deletion_requests`
- `user_id` → `users.id`, `reason`, `status` (`pending` / `processed` / `rejected`),
  `processed_at`, `processed_by_admin_id` → `users.id`

### `audit_logs`
Every privileged action (role change, deactivation, moderation decision, ML model promotion,
deletion-request review) writes one row here. `actor_user_id` is nullable because some entries are
written by trusted operator scripts (`ml/training/*/promote.py`) rather than an authenticated
HTTP request.
- `actor_user_id` → `users.id`, `action`, `target_table`, `target_id`, `details_json`, `ip_address`

## Temples & heritage (Module C, H)

### `temples`
- `name`, `slug` (unique, URL-safe), `state`, `district`, `address`, `latitude`/`longitude`,
  `coordinates_verified`
- `heritage_category` — e.g. `ancient_temple`, `medieval_temple`, `heritage_monument`
  (`app/models/enums.py::HeritageCategory`)
- `historical_period`, `historical_background`, `architecture_details`, `accessibility_info`,
  `facilities`, `official_website`
- `verification_status` — `unverified` / `pending_review` / `verified` / `rejected` /
  `needs_more_evidence` (`VerificationStatus`, shared with other submittable record types)
- `submitted_by_user_id`, `verified_by_user_id` → `users.id`
- `deleted_at` — soft delete (`SoftDeleteMixin`); deleted temples are excluded from all listing
  queries but not physically removed

### `record_sources`
Citation rows for a temple — a temple can (and generally should) have several.
- `temple_id` → `temples.id`, `source_name`, `source_url`, `note`

### `heritage_documents` *(schema only — no API/frontend yet, see `docs/KNOWN_LIMITATIONS.md`)*
- `temple_id` → `temples.id`, `title`, `document_type`, `language`, `file_path`, `ocr_text`,
  `source_attribution`, `license`, `copyright_notes`, `contributor_user_id` → `users.id`,
  `verification_status`, `research_notes`

## Property & legal (Module D, G)

### `property_records` *(schema only — no API/frontend yet)*
- `temple_id` → `temples.id`, `title`, `description`, `record_type`, `case_reference_number`,
  `court_or_authority_name`, `source_url`, `submitted_by_user_id` → `users.id`,
  `verification_status`

### `property_record_documents` *(schema only)*
- `property_record_id` → `property_records.id`, `file_path`, `extracted_text`,
  `extracted_metadata`

### `property_record_audit` *(schema only)*
- `property_record_id` → `property_records.id`, `changed_by_user_id` → `users.id`,
  `change_description`

### `legal_resources`
Built and live — the Legal Awareness Centre's content.
- `title`, `category`, `source_organisation`, `original_url`, `publication_date`,
  `last_verified_date`, `short_explanation`, `jurisdiction`, `verification_status`

### `legal_cases`
- `case_reference_number`, `court_or_authority_name`, `title`, `summary`, `source_url`, `status`

## Incident reporting & moderation (Module E) — the safety-critical module

### `incident_reports`
Read `backend/app/models/report.py`'s docstring in full before modifying this table. Key points:
- **There is no field for an alleged perpetrator's identity group (religion, caste, ethnicity) —
  this is intentional and permanent, not an oversight.** Adding one would reverse a core safety
  commitment of this project.
- `reporter_user_id` → `users.id` (nullable — anonymous reports have no reporter link),
  `is_anonymous`, `reporter_consent_given`
- `category` (`ReportCategory` — e.g. `damage_to_heritage_structure`, `theft_or_vandalism`,
  `land_encroachment`, `religious_discrimination`, `access_restriction`, `other`)
- `incident_date`, `approximate_location`, `state`, `district`, `latitude`/`longitude`
- `description` — free text, never structured to invite naming a group
- `official_complaint_reference`, `relevant_authority`, `temple_id` → `temples.id`
- `status` (`ReportStatus` — `submitted` / `under_moderation` / `needs_more_evidence` / `verified`
  / `rejected` / `duplicate` / `resolved`)
- `duplicate_of_report_id` → `incident_reports.id` — set by a moderator, optionally informed by
  the ML duplicate-detection suggestion (`GET /reports/{id}/similar`), never set automatically
- `is_public` — **can only become `true` via a moderator decision under an allow-listed status
  set**, enforced in `app/api/v1/reports.py`, not left to client input

### `report_evidence`
- `report_id` → `incident_reports.id`, `file_path`, `mime_type`, `file_size_bytes`, `scan_status`

### `report_verification`
One row per moderation decision — an audit trail specific to reports, separate from the general
`audit_logs` table so a report's full review history can be queried on its own.
- `report_id` → `incident_reports.id`, `moderator_user_id` → `users.id`, `previous_status`,
  `new_status`, `notes`

## Community (Module I)

### `organisations`
- `name`, `category`, `description`, `state`, `district`, `website`
- `contact_email`, `contact_phone`, `contact_publication_consent` — **contact details are only
  returned by `GET /organisations/{id}/contact` when this is `true`**
- `source_url`, `verification_status`, `submitted_by_user_id` → `users.id`

## Dharma AI / RAG (Module F)

### `document_chunks`
The retrieval corpus — built by `ai/ingestion/ingest_documents.py` from `temples` and
`legal_resources`.
- `source_table`, `source_id`, `source_title`, `source_url` — always enough to cite the original
  record
- `chunk_index`, `content`, `language`
- `embedding` (pgvector `VECTOR` / SQLite JSON-text fallback), `embedding_model`, `embedded_at` —
  all nullable; a `NULL` embedding means this chunk is retrieved lexically (TF-IDF) instead of
  semantically — see `docs/AI_RAG_GUIDE.md`

### `ai_conversations`
- `user_id` → `users.id` (nullable — anonymous chat sessions are allowed), `title`, `language`

### `ai_messages`
- `conversation_id` → `ai_conversations.id`, `role` (`user`/`assistant`), `content`,
  `citations_json`, `model_provider`, `model_name`, `prompt_tokens`, `completion_tokens`

## ML governance (Module J support)

### `datasets` / `dataset_versions`
Provenance records for anything used to train a model — including the synthetic evaluation set
used by the duplicate-detection model (see `docs/ML_TRAINING_GUIDE.md`). `license` includes
`INTERNAL_SYNTHETIC_DEMO` specifically so a synthetic dataset can never be mistaken for a real one
in a query or a report.
- `datasets`: `name`, `description`, `source_name`, `source_url`, `license`, `collection_date`
- `dataset_versions`: `dataset_id` → `datasets.id`, `version_label`, `file_path`, `row_count`,
  `quality_score`, `eligible_for_training`, `notes`

### `ml_models`
One row per **trained version** of a model — never overwritten, so any version can be rolled back
to.
- `task_name` (e.g. `duplicate_detection`), `version_label` (e.g. `v1`, `v2`), `artifact_path`,
  `dataset_version_id` → `dataset_versions.id`, `algorithm`, `hyperparameters_json`
- `is_active` — **exactly one row per `task_name` should be `true`** at a time; flipped only by
  `ml/training/*/promote.py` or `rollback.py`, never by application code at request time
- `trained_at`, `promoted_at`

### `ml_model_metrics`
- `model_id` → `ml_models.id`, `metric_name`, `metric_value`, `split` (`train` / `test`)

### `ml_training_jobs`
A log of every training run, successful or not.
- `task_name`, `dataset_version_id` → `dataset_versions.id`, `status`
  (`running`/`succeeded`/`failed`), `triggered_by_user_id` → `users.id`, `log_output`,
  `resulting_model_id` → `ml_models.id`, `started_at`, `finished_at`

## Misc

### `notifications` *(schema exists; not yet wired to any delivery mechanism — see
`docs/KNOWN_LIMITATIONS.md`)*
- `user_id` → `users.id`, `title`, `body`, `notification_type`, `is_read`, `link`

### `feedback`
Generic feedback-on-anything table (e.g. "was this AI answer helpful").
- `user_id` → `users.id`, `context_type`, `context_id`, `rating`, `comment`

## Entity-relationship summary

```
users ──┬─< user_consents
        ├─< data_deletion_requests
        ├─< audit_logs (as actor)
        ├─< temples (as submitter / verifier)
        ├─< incident_reports (as reporter)
        ├─< report_verification (as moderator)
        ├─< organisations (as submitter)
        ├─< ai_conversations
        └─< ml_training_jobs (as trigger)

temples ──┬─< record_sources
          ├─< heritage_documents
          ├─< property_records
          └─< incident_reports (optional link)

incident_reports ──┬─< report_evidence
                    ├─< report_verification
                    └── duplicate_of_report_id → incident_reports.id (self-referential)

property_records ──┬─< property_record_documents
                    └─< property_record_audit

datasets ──< dataset_versions ──< ml_models ──┬─< ml_model_metrics
                                               └─< ml_training_jobs (resulting_model)

ai_conversations ──< ai_messages
```

## Migrations

Managed with Alembic (`backend/alembic/`). The schema above corresponds to the single applied
migration `4928be74285e_initial_schema.py`. To generate a new migration after changing a model:

```bash
cd backend
alembic revision --autogenerate -m "describe the change"
alembic upgrade head   # apply it
alembic downgrade -1   # verify the downgrade path actually works before committing
```

Two project-specific gotchas are worth knowing before you do this (both already fixed in the repo,
documented here so they aren't re-discovered the hard way):
1. A custom `TypeDecorator` that takes a constructor argument needs an explicit `__repr__` for
   Alembic's autogenerate to serialise that argument correctly into the generated migration.
   `Vector` takes a `dim` argument (`Vector(dim=768)`) and has one
   (`app/models/vector_type.py::Vector.__repr__`); `GUID` takes no constructor arguments at all, so
   it doesn't need one — the default repr is already enough to regenerate `GUID()` correctly.
2. `alembic/script.py.mako` is patched to unconditionally import `app.models.mixins` and
   `app.models.vector_type`, since autogenerate doesn't infer those imports on its own.
