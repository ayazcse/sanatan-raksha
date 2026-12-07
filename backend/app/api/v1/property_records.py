import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, require_moderator
from app.models.audit import AuditLog
from app.models.enums import RecordType, VerificationStatus
from app.models.legal import PropertyRecord, PropertyRecordAudit
from app.models.user import User
from app.schemas.property_records import PropertyRecordCreate, PropertyRecordListOut, PropertyRecordOut, PropertyRecordStatusUpdate

router = APIRouter(prefix="/property-records", tags=["property-records"])

@router.get("", response_model=PropertyRecordListOut)
def list_property_records(
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, max_length=200),
    record_type: RecordType | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(PropertyRecord).where(
        PropertyRecord.verification_status == VerificationStatus.VERIFIED,
        PropertyRecord.record_type == RecordType.VERIFIED_OFFICIAL_RECORD,
    )
    if q:
        query = query.where(PropertyRecord.title.ilike(f"%{q}%"))
    if record_type:
        query = query.where(PropertyRecord.record_type == record_type)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(PropertyRecord.created_at.desc()).offset((page-1)*page_size).limit(page_size)).scalars().all()
    return PropertyRecordListOut(items=[PropertyRecordOut.model_validate(x) for x in rows], total=total, page=page, page_size=page_size)

@router.post("", response_model=PropertyRecordOut, status_code=status.HTTP_201_CREATED)
def submit_property_record(payload: PropertyRecordCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.source_url and (urlparse(payload.source_url).scheme != "https" or not urlparse(payload.source_url).netloc):
        raise HTTPException(status_code=422, detail="Source URL must be a public HTTPS URL")
    record = PropertyRecord(**payload.model_dump(), submitted_by_user_id=user.id, verification_status=VerificationStatus.PENDING_REVIEW)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.get("/mine", response_model=list[PropertyRecordOut])
def my_property_records(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.execute(select(PropertyRecord).where(PropertyRecord.submitted_by_user_id == user.id).order_by(PropertyRecord.created_at.desc())).scalars().all()

@router.get("/moderation-queue", response_model=list[PropertyRecordOut])
def property_record_queue(db: Session = Depends(get_db), moderator: User = Depends(require_moderator)):
    return db.execute(select(PropertyRecord).where(PropertyRecord.verification_status.in_([VerificationStatus.PENDING_REVIEW, VerificationStatus.NEEDS_MORE_EVIDENCE])).order_by(PropertyRecord.created_at.asc())).scalars().all()

@router.patch("/{record_id}/verification-status", response_model=PropertyRecordOut)
def update_property_record_status(record_id: uuid.UUID, payload: PropertyRecordStatusUpdate, db: Session = Depends(get_db), moderator: User = Depends(require_moderator)):
    record = db.get(PropertyRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Property record not found")
    previous = record.verification_status
    record.verification_status = payload.verification_status
    db.add(PropertyRecordAudit(property_record_id=record.id, changed_by_user_id=moderator.id, change_description=f"{previous.value} -> {payload.verification_status.value}: {payload.note}"))
    db.add(AuditLog(actor_user_id=moderator.id, action="property_record_verification_updated", target_table="property_records", target_id=str(record.id), details_json=payload.model_dump_json()))
    db.commit()
    db.refresh(record)
    return record
