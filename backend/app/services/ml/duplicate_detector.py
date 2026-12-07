"""
Inference-side loader for the `duplicate_detection` model trained by
ml/training/duplicate_detection/train.py and activated by its promote.py.

Honest degradation (same principle as the AI module's /ai/status): if no
model has been trained and promoted yet, `find_similar_reports` reports
`configured=False` and an empty candidate list — the API and frontend must
show that plainly rather than pretending duplicate suggestions are available
with nothing trained.

This is a moderator-assist tool only. It never changes a report's status,
never merges reports, and never runs automatically on submission — a human
moderator always makes the final call (see api/v1/reports.py).
"""
import json
from pathlib import Path

import joblib
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ml import MLModel
from app.models.report import IncidentReport

TASK_NAME = "duplicate_detection"
DEFAULT_THRESHOLD = 0.3
REPO_ROOT = Path(__file__).resolve().parents[4]


def _active_model(db: Session) -> MLModel | None:
    return db.scalar(select(MLModel).where(MLModel.task_name == TASK_NAME, MLModel.is_active.is_(True)))


def _load_vectorizer(artifact_path: str):
    full_path = Path(artifact_path)
    if not full_path.is_absolute():
        full_path = REPO_ROOT / artifact_path
    return joblib.load(full_path)


def find_similar_reports(
    db: Session, report: IncidentReport, top_k: int = 5
) -> tuple[bool, str | None, float | None, list[tuple[IncidentReport, float]]]:
    """
    Returns (configured, model_version, threshold, [(candidate_report, score), ...])
    ordered by descending similarity, scored only above `threshold`.
    """
    model = _active_model(db)
    if model is None:
        return False, None, None, []

    try:
        vectorizer = _load_vectorizer(model.artifact_path)
    except FileNotFoundError:
        # Model row exists but its artifact is missing from this deployment
        # (e.g. a fresh checkout without ml/models/ carried over). Degrade
        # honestly rather than crashing the moderation queue.
        return False, None, None, []

    hyperparameters = json.loads(model.hyperparameters_json or "{}")
    threshold = hyperparameters.get("similarity_threshold", DEFAULT_THRESHOLD)

    # Candidate pool: other reports in the same category only — comparing
    # across unrelated categories (e.g. a facility complaint vs. a theft
    # report) is both noisy and pointless for duplicate detection.
    candidates = db.scalars(
        select(IncidentReport).where(
            IncidentReport.id != report.id,
            IncidentReport.category == report.category,
        )
    ).all()
    if not candidates:
        return True, model.version_label, threshold, []

    target_vector = vectorizer.transform([report.description])
    candidate_vectors = vectorizer.transform([c.description for c in candidates])
    scores = cosine_similarity(target_vector, candidate_vectors)[0]

    scored = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
    above_threshold = [(c, float(score)) for c, score in scored if score >= threshold]
    return True, model.version_label, threshold, above_threshold[:top_k]
