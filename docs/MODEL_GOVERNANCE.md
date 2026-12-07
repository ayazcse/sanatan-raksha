# ML Model Governance

This document states the governance policy itself — the rules that make it safe to let an ML model
influence a moderator's workflow — separately from `docs/ML_TRAINING_GUIDE.md`'s how-to-run
instructions. It applies to every ML task this platform ever adds, not only the one currently
implemented (`duplicate_detection`); the schema and workflow below were built task-agnostic on
purpose (`ml_models.task_name` is a string, not an enum of one value).

## The five governance rules

### 1. Nothing is ever deleted

`datasets`, `dataset_versions`, `ml_models`, `ml_model_metrics`, and `ml_training_jobs` rows are
never deleted by any script in this codebase (verified: no `DELETE`/`.delete()` call touches these
tables outside of test fixtures). A failed training run, a model that was promoted and later rolled
back, an old dataset version — all stay queryable forever. This is what makes rollback, audit, and
"why did we decide this in March" questions answerable without needing to have anticipated them in
advance.

### 2. Training never activates a model

`ml/training/duplicate_detection/train.py` always writes a new `MLModel` row with `is_active=False`.
There is no code path, anywhere in the backend or the training scripts, that sets `is_active=True`
except `promote.py` and `rollback.py`. A freshly trained model sits inert — fully evaluated, fully
recorded, zero effect on production behavior — until a separate, explicit decision promotes it.

### 3. Promotion requires beating the incumbent, not just existing

`promote.py` activates a candidate only if:
- there is no currently active model for that `task_name` (first-ever promotion), **or**
- the candidate's `test`-split value of the task's primary metric (`f1` for `duplicate_detection`)
  is **strictly greater than** the active model's value of the same metric.

A tie does not promote. A candidate with no recorded test metric is refused outright
("refusing to promote blind") rather than defaulting to promote-anyway. This was exercised, not just
written: a second trained version that scored identically to the already-active first version was
correctly refused during development (see `docs/ML_TRAINING_GUIDE.md`).

Exactly one `ml_models` row per `task_name` should have `is_active=True` at any time; promotion
atomically flips the old active row to `False` in the same transaction it flips the new one to
`True`, so there is no window where two models are simultaneously active or none is.

### 4. Rollback is always available and always explicit

`rollback.py` reactivates a named earlier version on direct operator request — no metric comparison
gates it, because a rollback is typically a response to something the metrics didn't capture (a
production regression, a complaint pattern, a decision to pause a feature). Because rule 1 holds,
every previously trained version remains available to roll back to indefinitely.

### 5. Every state change is audited, and the audit trail is append-only

Promotion and rollback each write an `AuditLog` row (`action="ml_model_promoted"` /
`"ml_model_rolled_back"`) recording the task, the version, the decision, and — for rollback — the
operator-supplied reason. `AuditLog.actor_user_id` is `None` for these specifically because
`train.py`/`promote.py`/`rollback.py` are run as trusted operator/CI scripts outside any HTTP
request context, not because the action is unattributed in principle — the script's log output and
the surrounding deployment process (who ran the command, from where) are the attribution record for
these entries. Every other privileged action in the system that does go through an authenticated
endpoint (role changes, deactivations, moderation decisions, deletion-request review) does carry a
real `actor_user_id` — see `docs/DATABASE_SCHEMA.md`'s `audit_logs` entry and
`docs/API_DOCUMENTATION.md`'s Admin section.

## Who can see what

| View | Endpoint / surface | Shows |
|---|---|---|
| Full model governance history | `GET /admin/ml-models` (Admin only) → Admin panel "ML models" tab | Every trained version for every task, active or not, with its metrics and `promoted_at` |
| Moderator-facing duplicate suggestions | `GET /reports/{id}/similar` (Moderator+) | Only the currently active model's output for one report — never raw model internals, never a list of other models |
| Audit trail | `GET /admin/audit-log` (Admin only) → Admin panel "Audit log" tab | All `AuditLog` rows, including `ml_model_promoted`/`ml_model_rolled_back` entries alongside role changes, deactivations, and moderation/verification decisions |
| Aggregate summary | `GET /analytics/overview` (Analyst+) | `ml_models` summary counts only (e.g. how many models exist, which are active) — no per-metric drill-down; see `docs/DATABASE_SCHEMA.md`'s `MLModelSummary` schema |

No ML governance data is exposed on any public, unauthenticated endpoint. A plain registered user
sees the moderator-assist feature's *effect* (a duplicate flagged by a moderator) only if a
moderator acts on it — never the model, its version, or its metrics directly.

## Why this matters for a safety-critical reporting platform specifically

The master requirement this governance structure exists to satisfy is that **no ML model is allowed
to make a unilateral, unreviewed decision that affects a real incident report**. Concretely:

- The duplicate-detection model never sets `incident_reports.status` or `duplicate_of_report_id`
  itself — only a moderator, acting through `PATCH /reports/{id}/status`, can do that (enforced in
  `app/api/v1/reports.py`, not left to convention).
- A model being "active" means its suggestions are *shown to a moderator*, not that it has any write
  access to report data.
- Promotion/rollback both happen outside the request path entirely (operator-run scripts), so there
  is no way for model governance decisions to be triggered by end-user traffic or an API call a
  non-operator could reach.

This mirrors the same design principle used elsewhere in the platform (see `docs/SECURITY.md`'s
"Safety by design" section and `docs/DATABASE_SCHEMA.md`'s note on `incident_reports` having no
identity-group field): automation is allowed to assist a human decision-maker, never to replace or
bypass one.

## Extending this to a future second model

Nothing above is specific to TF-IDF or to duplicate detection. Adding a second ML task (say, a
future classification model) means: give it its own `task_name`, write a `train.py` that follows the
same "never auto-activate" contract, decide its primary metric, and reuse `promote.py`/`rollback.py`
unchanged except for the `TASK_NAME` constant (or generalize them to take `--task` as an argument,
which is a small, low-risk change given the schema is already task-agnostic). The one thing that
must never change: rule 2 (training never activates) and rule 3 (promotion must beat the incumbent)
are the load-bearing guarantees, not implementation details.
