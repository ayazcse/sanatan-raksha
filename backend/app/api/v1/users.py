from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import DataDeletionRequest, User, UserConsent
from app.schemas.user import AccountDeletionRequestIn, ConsentIn, UserOut, UserProfileUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_my_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.phone_number is not None:
        current_user.phone_number = payload.phone_number
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/me/consents", status_code=201)
def record_consent(
    payload: ConsentIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consent = UserConsent(
        user_id=current_user.id,
        consent_type=payload.consent_type,
        granted=payload.granted,
        policy_version=payload.policy_version,
    )
    db.add(consent)
    db.commit()
    return {"message": "Consent recorded."}


@router.post("/me/deletion-request", status_code=201)
def request_account_deletion(
    payload: AccountDeletionRequestIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Creates a pending deletion request for admin/legal review rather than
    deleting immediately — some data (audit logs, records referenced in
    legal/property disputes) may need to be retained or anonymised rather
    than hard-deleted. See docs/PRIVACY_POLICY.md for the retention policy
    and docs/SECURITY.md for the admin-side processing workflow.
    """
    deletion_request = DataDeletionRequest(user_id=current_user.id, reason=payload.reason)
    db.add(deletion_request)
    db.commit()
    return {"message": "Deletion request submitted. Our team will process it per our data retention policy."}
