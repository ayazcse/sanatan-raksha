#!/usr/bin/env python3
"""
Controlled rollback: deactivate the currently active duplicate-detection
model and reactivate a specific earlier version. Nothing is ever deleted by
train.py or promote.py, so any previously-trained version can always be
restored this way (docs/MODEL_GOVERNANCE.md).

Usage:
    DATABASE_URL=sqlite:///./backend/dev.db python ml/training/duplicate_detection/rollback.py --version v1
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
from app.models.ml import MLModel  # noqa: E402

TASK_NAME = "duplicate_detection"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Version label to roll back to.")
    parser.add_argument("--reason", default=None, help="Why this rollback is being performed (recorded in the audit log).")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        target = (
            db.query(MLModel)
            .filter(MLModel.task_name == TASK_NAME, MLModel.version_label == args.version)
            .first()
        )
        if target is None:
            print(f"No model found for task={TASK_NAME} version={args.version}.")
            return 1
        if target.is_active:
            print(f"{args.version} is already active. Nothing to do.")
            return 0

        currently_active = db.query(MLModel).filter(MLModel.task_name == TASK_NAME, MLModel.is_active.is_(True)).first()
        if currently_active is not None:
            currently_active.is_active = False

        target.is_active = True
        target.promoted_at = datetime.now(timezone.utc)

        db.add(
            AuditLog(
                actor_user_id=None,
                action="ml_model_rolled_back",
                target_table="ml_models",
                target_id=str(target.id),
                details_json=(
                    f'{{"task_name": "{TASK_NAME}", "rolled_back_to": "{args.version}", '
                    f'"previous_active": "{currently_active.version_label if currently_active else None}", '
                    f'"reason": {args.reason!r}}}'
                ),
            )
        )
        db.commit()
        print(f"Rolled back {TASK_NAME} to {args.version}.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
