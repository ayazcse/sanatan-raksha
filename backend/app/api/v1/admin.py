"""
Admin endpoints — user management, account-deletion review, and ML model
governance visibility. Report moderation (GET /reports/moderation-queue,
PATCH /reports/{id}/status) and temple verification
(PATCH /temples/{id}/verification-status) live in their own routers since
they're also reachable by MODERATOR, not just ADMINISTRATOR; this module
covers the actions that require full administrator privilege.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin
from app.core.timeutils import utcnow
from app.models.audit import AuditLog
from app.models.enums import UserRole
from app.models.ml import MLModel, MLModelMetric
from app.models.user import DataDeletionRequest, User
from app.schemas.user import RoleUpdateRequest, UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    role: UserRole | None = None,
    q: str | None = Query(default=None, description="Free-text search over name or email"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    admin: User = Depends(require_admin),
):
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if q:
        query = query.where((User.full_name.ilike(f"%{q}%")) | (User.email.ilike(f"%{q}%")))

    users = (
        db.execute(query.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    return users


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: uuid.UUID,
    payload: RoleUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    previous_role = target.role
    target.role = payload.role
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="user_role_updated",
            target_table="users",
            target_id=str(target.id),
            details_json=f'{{"previous_role": "{previous_role.value}", "new_role": "{payload.role.value}"}}',
        )
    )
    db.commit()
    db.refresh(target)
    return target


@router.patch("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot deactivate your own account.")

    target.is_active = False
    target.deactivated_at = utcnow()
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="user_deactivated",
            target_table="users",
            target_id=str(target.id),
        )
    )
    db.commit()
    db.refresh(target)
    return target


@router.get("/deletion-requests")
def list_deletion_requests(
    db: Session = Depends(get_db),
    status_filter: str = Query(default="pending", alias="status"),
    admin: User = Depends(require_admin),
):
    rows = (
        db.execute(
            select(DataDeletionRequest, User.email)
            .join(User, User.id == DataDeletionRequest.user_id)
            .where(DataDeletionRequest.status == status_filter)
            .order_by(DataDeletionRequest.created_at.asc())
        )
        .all()
    )
    return [
        {
            "id": str(req.id),
            "user_id": str(req.user_id),
            "user_email": email,
            "reason": req.reason,
            "status": req.status,
            "created_at": req.created_at,
        }
        for req, email in rows
    ]


@router.patch("/deletion-requests/{request_id}")
def process_deletion_request(
    request_id: uuid.UUID,
    new_status: str = Query(..., pattern="^(processed|rejected)$"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Marks a deletion request as processed/rejected. This records the
    governance decision; the actual data-erasure or anonymisation workflow
    (per docs/PRIVACY_POLICY.md's retention rules — audit logs and records
    referenced in legal/property disputes may need redaction rather than
    hard deletion) is an operational runbook step, not a single DB write, and
    is documented in docs/SECURITY.md rather than auto-executed here.
    """
    req = db.get(DataDeletionRequest, request_id)
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deletion request not found")

    req.status = new_status
    req.processed_at = utcnow()
    req.processed_by_admin_id = admin.id
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="deletion_request_processed",
            target_table="data_deletion_requests",
            target_id=str(req.id),
            details_json=f'{{"new_status": "{new_status}"}}',
        )
    )
    db.commit()
    return {"message": f"Deletion request marked {new_status}."}


@router.get("/ml-models")
def list_ml_models(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """
    Full model governance view — every trained version for every task,
    active or not, with its recorded metrics. Pairs with
    ml/training/*/train.py and ml/training/*/promote.py: nothing here is
    hardcoded, and inactive versions stay queryable so a rollback decision
    can be made with real evidence (see docs/MODEL_GOVERNANCE.md).
    """
    models = db.scalars(select(MLModel).order_by(MLModel.task_name, MLModel.created_at.desc())).all()
    out = []
    for m in models:
        metrics = db.scalars(select(MLModelMetric).where(MLModelMetric.model_id == m.id)).all()
        out.append(
            {
                "id": str(m.id),
                "task_name": m.task_name,
                "version_label": m.version_label,
                "algorithm": m.algorithm,
                "is_active": m.is_active,
                "trained_at": m.trained_at,
                "promoted_at": m.promoted_at,
                "artifact_path": m.artifact_path,
                "metrics": [
                    {"metric_name": mm.metric_name, "metric_value": mm.metric_value, "split": mm.split}
                    for mm in metrics
                ],
            }
        )
    return out


@router.get("/audit-log")
def list_audit_log(
    db: Session = Depends(get_db),
    action: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    admin: User = Depends(require_admin),
):
    query = select(AuditLog)
    if action:
        query = query.where(AuditLog.action == action)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = (
        db.execute(query.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    return {
        "total": total,
        "items": [
            {
                "id": str(r.id),
                "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
                "action": r.action,
                "target_table": r.target_table,
                "target_id": r.target_id,
                "details_json": r.details_json,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    }
