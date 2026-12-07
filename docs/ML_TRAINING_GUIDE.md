# ML Training Guide

This covers the one real ML subsystem currently in the codebase: **duplicate-report detection**
(TF-IDF + cosine similarity), used to give moderators a "possible duplicates" assist when reviewing
`incident_reports`. Everything described here was verified by reading
`ml/training/duplicate_detection/{train,promote,rollback,eval_pairs}.py` and
`backend/app/services/ml/duplicate_detector.py` directly, and by actually running the full
train → promote → rollback cycle against the project's dev database during development (see
`docs/TESTING_REPORT.md` for the recorded results of those runs).

**Scope, stated plainly:** this is one model for one narrow task, not a general ML platform. There
is no classification model, no anomaly-detection model, and no broader automated-learning pipeline
beyond what's described below. See `docs/KNOWN_LIMITATIONS.md`.

## Why TF-IDF + cosine similarity, not a learned classifier

Two reports are flagged as possible duplicates by comparing the cosine similarity of their
TF-IDF-vectorized `description` text against a tuned threshold. "Training" for this task does not
mean learning weights from labelled examples the way a classifier would — it means:

1. Fit a `TfidfVectorizer` over a representative text corpus (this determines the vocabulary and
   IDF weights).
2. Sweep a set of candidate similarity thresholds against a labelled evaluation set and pick the
   one that maximizes F1.
3. Report precision/recall/F1/accuracy for that chosen threshold on a **held-out** split of the
   evaluation set, honestly computed.

This approach was chosen because it requires no real labelled duplicate pairs to produce a working,
explainable first version — appropriate for a platform that doesn't yet have real moderator-
confirmed duplicate history to train a supervised classifier against.

## The honesty problem this module exists to solve, and how it's handled

At the time this was built, Sanatan Raksha had no real, moderator-confirmed duplicate-report pairs
to evaluate against. That leaves three options: skip evaluation (dishonest — the project's execution
rules require real, run metrics for anything that claims to be "trained"), fabricate metrics
(explicitly forbidden), or build a small, honestly-labelled synthetic evaluation set and say exactly
that. This codebase takes the third option.

`ml/training/duplicate_detection/eval_pairs.py` hand-authors **8 duplicate pairs** (two paraphrased
descriptions of the same invented incident each) plus a set of **distinct, unrelated templates**
used as negative examples, for a labelled set genuinely large enough to compute real precision/
recall/F1 against a real train/test split. Every string in it is prefixed with the `[SYNTHETIC EVAL]`
tag — a different, deliberately distinct marker from the `[SYNTHETIC DEMO DATA]` tag used for the UI
demo incident reports (see `docs/DATA_SOURCES.md` §5) — and it is never written to the
`incident_reports` table, so it can never leak into a real listing.

**What the resulting metrics mean, and what they don't:** every training run to date has reported
**F1 = 1.0** (perfect precision and recall) on the held-out test split of this synthetic set. This
is an honest, correctly computed number — but it reflects how cleanly separable 8 hand-written
paraphrase pairs are from a handful of unrelated templates, not real-world duplicate-detection
accuracy on messy, varied, real incident descriptions. **Treat this model as a moderator-assist
suggestion tool, not a validated classifier**, until it has been re-evaluated against a real labelled
set (see "Swapping in real evaluation data" below).

## Running the pipeline

All three scripts take `DATABASE_URL` as an environment variable and are run from the repo root with
the backend virtualenv active.

### 1. Train a new candidate version

```bash
DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/train.py
```

What this does, in order (from `train.py`):

1. Writes an `MLTrainingJob` row with `status="running"` and commits it **immediately** — before
   any other work — so a crash partway through is still recorded as a failed job, never silently
   lost. (This is a deliberate fix: an earlier version of this script created the job row inside
   the same transaction as the rest of the work, so a rollback on failure would also discard the
   job record.)
2. Records dataset provenance: a `Dataset` row named `duplicate_detection_synthetic_eval` with
   `license = INTERNAL_SYNTHETIC_DEMO` (so a query can never mistake it for a real-world dataset),
   and a `DatasetVersion` row for this run's labelled pairs.
3. Builds the vectorizer's fitting corpus from the synthetic eval texts **plus** every real
   `incident_reports.description` currently in the database — only for vocabulary coverage, never
   added to the labelled ground truth.
4. Fits `TfidfVectorizer(lowercase=True, stop_words="english", ngram_range=(1, 2), max_features=5000, min_df=1)`.
5. Scores all labelled pairs by cosine similarity, splits them 70/30 (`train_test_split(test_size=0.3, random_state=42, stratify=labels)`), sweeps `THRESHOLD_CANDIDATES` (0.20 to 0.80 in steps of 0.05) on the **train** split to pick the F1-maximizing threshold, then evaluates that fixed threshold on the **test** split and reports those numbers — the reported test metrics are never the same numbers used to choose the threshold.
6. Persists the fitted vectorizer to `{ML_MODELS_DIR}/duplicate_detection/v{N}/vectorizer.joblib` plus a `metadata.json` alongside it, and writes an `MLModel` row with **`is_active=False`** — a newly trained model is never automatically active.
7. Writes `MLModelMetric` rows for both the `train` and `test` splits.
8. Marks the job `succeeded` (or `failed`, with the exception message in `log_output`, if anything above raised).

The version number (`v1`, `v2`, …) is assigned by scanning existing version directories under
`ML_MODELS_DIR`, so re-running `train.py` always produces a new, additively-numbered version — it
never overwrites a previous one.

### 2. Promote a candidate

```bash
# Promote the most recently trained version:
DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/promote.py

# Or promote a specific version explicitly:
DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/promote.py --version v2
```

Promotion logic (`promote.py`): the candidate's `test`-split F1 is compared against the currently
active model's `test`-split F1 (if one exists). The candidate is promoted **only if it strictly
beats** the active model's F1, or if there is no active model yet for this task. A tie does **not**
promote — this was verified during development: training a second version (`v2`) that scored the
same F1 = 1.0 as the already-active `v1` was correctly refused ("Candidate does not beat the active
model… NOT promoted"). Promotion deactivates the previously active model (`is_active=False`) and
activates the candidate (`is_active=True`, `promoted_at` set) — the previous model's row and
artifact are never deleted. Every promotion (and refusal to promote) writes an `AuditLog` row with
`actor_user_id=None`, because this is an operator/CI-run script, not a user-facing endpoint — see
`docs/MODEL_GOVERNANCE.md` for the full governance policy this enforces.

### 3. Roll back to an earlier version

```bash
DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/rollback.py --version v1 --reason "v2 showing false positives in production"
```

`rollback.py` deactivates whatever is currently active and reactivates the named version
explicitly — no metric comparison is involved, because a rollback is a deliberate operator decision
(e.g. a regression noticed after promotion), not a data-driven one. Rolling back to the
already-active version is a safe no-op. This was exercised during development: rollback correctly
handled an "already active" no-op, then correctly switched active status back and forth between
`v1` and `v2` on explicit request. Every rollback writes its own `AuditLog` row, including the
`--reason` text if given.

## How the trained model is actually used at request time

`backend/app/services/ml/duplicate_detector.py::find_similar_reports()` is called from
`GET /reports/{report_id}/similar` (moderator-only, see `docs/API_DOCUMENTATION.md`). It:

1. Looks up the currently active `MLModel` for `task_name="duplicate_detection"`. If none exists
   (nothing trained+promoted yet), or if the artifact file is missing from this deployment's disk
   (e.g. a checkout without `ml/models/` carried over), it returns `configured=False` and an empty
   list — **never** a crash, and never a fabricated "no duplicates found" that could be mistaken for
   a real negative result.
2. Loads the persisted `vectorizer.joblib` and reads `similarity_threshold` from the model's stored
   hyperparameters.
3. Restricts candidates to other reports in the **same `category`** — comparing a facility complaint
   against a theft report is both noisy and semantically pointless for this task.
4. Vectorizes the target report's description and all candidates, scores by cosine similarity,
   and returns those at or above the threshold, sorted descending, capped at `top_k` (default 5).

This is a **moderator-assist suggestion only**. It never changes a report's `status` or
`duplicate_of_report_id` by itself — a human moderator reviews the suggestion and makes the actual
decision (enforced in `app/api/v1/reports.py`; see `docs/MODEL_GOVERNANCE.md`).

## Swapping in real evaluation data later

Once enough real, moderator-confirmed duplicate pairs exist (tracked via
`incident_reports.duplicate_of_report_id`), replace the synthetic evaluation set without changing
the rest of the pipeline:

1. Query confirmed duplicate pairs (`report A, report B` where `B.duplicate_of_report_id = A.id`)
   and an equal-ish number of confirmed **non**-duplicate pairs (same category, reviewed and
   explicitly not linked) as negative examples.
2. Replace `build_labelled_pairs()`'s return value in `eval_pairs.py` with these real pairs — or,
   better, add a second, selectable dataset source so both synthetic and real evaluation remain
   available for comparison during the transition.
3. Register the new data as its own `Dataset`/`DatasetVersion` with a real `license`/`source_name`
   (not `INTERNAL_SYNTHETIC_DEMO`), so the provenance trail in `docs/DATABASE_SCHEMA.md`'s
   `datasets`/`dataset_versions` tables stays honest.
4. Re-run `train.py` — nothing else in the threshold-sweep, split, or persistence logic needs to
   change — and expect materially different (almost certainly lower) F1 than the synthetic set's
   1.0, which is itself a sign the new evaluation is measuring something real.

## Testing

`backend/tests/test_ml_duplicate_detection.py` covers the inference path end-to-end: it trains a
small TF-IDF vectorizer in-process, persists it via `joblib`, registers it as an active `MLModel`
row, and confirms `find_similar_reports()` both finds a genuine near-duplicate and correctly excludes
an unrelated report. It does not re-run the full `train.py` CLI script (that was verified manually
during development, as described above) — see `docs/TESTING_REPORT.md` for the full test inventory.
