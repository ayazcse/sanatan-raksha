#!/usr/bin/env python3
"""
Controlled promotion workflow for the duplicate-detection model.

Promotion rule (docs/MODEL_GOVERNANCE.md): the newest untested-for-promotion
model for a task is only activated if it beats the currently active model
(if any) on the primary metric (F1, on the "test" split), or if there is no
active model yet. The previously active model is deactivated — never
deleted — so a rollback is always a single `rollback.py` call away.

Usage:
    DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/promote.py
    # or promote a specific version explicitly:
    DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/promote.py --version v2
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.models.audit import AuditLog  # noqa: E402
from app.models.ml import MLModel, MLModelMetric  # noqa: E402

TASK_NAME = "duplicate_detection"
PRIMARY_METRIC = "f1"


def _metric(db, model_id, split=PRIMARY_METRIC) -> float | None:
    row = (
        db.query(MLModelMetric)
        .filter(MLModelMetric.model_id == model_id, MLModelMetric.metric_name == PRIMARY_METRIC, MLModelMetric.split == "test")
        .first()
    )
    return row.metric_value if row else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=None, help="Version label to evaluate for promotion (default: most recently trained).")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        query = db.query(MLModel).filter(MLModel.task_name == TASK_NAME)
        if args.version:
            candidate = query.filter(MLModel.version_label == args.version).first()
            if candidate is None:
                print(f"No trained model found for task={TASK_NAME} version={args.version}.")
                return 1
        else:
            candidate = query.order_by(MLModel.trained_at.desc()).first()
            if candidate is None:
                print(f"No trained models found for task={TASK_NAME}. Run train.py first.")
                return 1

        if candidate.is_active:
            print(f"{candidate.version_label} is already the active model for {TASK_NAME}. Nothing to do.")
            return 0

        candidate_metric = _metric(db, candidate.id)
        if candidate_metric is None:
            print(f"Candidate {candidate.version_label} has no recorded test {PRIMARY_METRIC} metric — refusing to promote blind.")
            return 1

        active = db.query(MLModel).filter(MLModel.task_name == TASK_NAME, MLModel.is_active.is_(True)).first()

        if active is None:
            decision = "promoted (no currently active model for this task)"
        else:
            active_metric = _metric(db, active.id)
            print(
                f"Candidate {candidate.version_label} {PRIMARY_METRIC}={candidate_metric:.3f} vs "
                f"active {active.version_label} {PRIMARY_METRIC}={active_metric if active_metric is not None else 'unknown'}"
            )
            if active_metric is not None and candidate_metric <= active_metric:
                print(
                    f"Candidate does not beat the active model on {PRIMARY_METRIC} "
                    f"({candidate_metric:.3f} <= {active_metric:.3f}). NOT promoted."
                )
                return 0
            decision = f"promoted (beat {active.version_label}: {candidate_metric:.3f} > {active_metric:.3f})"
            active.is_active = False

        candidate.is_active = True
        candidate.promoted_at = datetime.now(timezone.utc)

        db.add(
            AuditLog(
                actor_user_id=None,  # run from a trusted operator/CI context, not a user-facing endpoint
                action="ml_model_promoted",
                target_table="ml_models",
                target_id=str(candidate.id),
                details_json=f'{{"task_name": "{TASK_NAME}", "version_label": "{candidate.version_label}", "decision": "{decision}"}}',
            )
        )
        db.commit()
        print(f"Promoted {TASK_NAME} {candidate.version_label}: {decision}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
