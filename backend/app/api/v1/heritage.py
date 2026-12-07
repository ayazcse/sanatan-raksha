import uuid
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, require_moderator
from app.models.audit import AuditLog
from app.models.enums import VerificationStatus
from app.models.temple import HeritageDocument
from app.models.user import User
from app.schemas.heritage import HeritageDocumentCreate, HeritageDocumentListOut, HeritageDocumentOut, HeritageDocumentStatusUpdate

router = APIRouter(prefix="/heritage", tags=["heritage-archive"])

def _valid_public_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)

@router.get("/documents", response_model=HeritageDocumentListOut)
def list_heritage_documents(
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, max_length=200),
    document_type: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(HeritageDocument).where(HeritageDocument.verification_status == VerificationStatus.VERIFIED)
    if q:
        query = query.where(HeritageDocument.title.ilike(f"%{q}%"))
    if document_type:
        query = query.where(HeritageDocument.document_type == document_type)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(HeritageDocument.created_at.desc()).offset((page-1)*page_size).limit(page_size)).scalars().all()
    return HeritageDocumentListOut(items=[HeritageDocumentOut.model_validate(x) for x in rows], total=total, page=page, page_size=page_size)

@router.post("/documents", response_model=HeritageDocumentOut, status_code=status.HTTP_201_CREATED)
def submit_heritage_document(payload: HeritageDocumentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not _valid_public_url(payload.source_url):
        raise HTTPException(status_code=422, detail="A public HTTPS source URL is required. Direct uploads are not enabled.")
    record = HeritageDocument(
        temple_id=payload.temple_id, title=payload.title, document_type=payload.document_type,
        language=payload.language, file_path=payload.source_url, source_attribution=payload.source_attribution,
        license=payload.license, copyright_notes=payload.copyright_notes, research_notes=payload.research_notes,
        contributor_user_id=user.id, verification_status=VerificationStatus.PENDING_REVIEW,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return HeritageDocumentOut(
        id=record.id, temple_id=record.temple_id, title=record.title, document_type=record.document_type,
        language=record.language, source_url=record.file_path, source_attribution=record.source_attribution, license=record.license,
        copyright_notes=record.copyright_notes, research_notes=record.research_notes,
        verification_status=record.verification_status.value, created_at=record.created_at, updated_at=record.updated_at,
    )

@router.get("/documents/mine", response_model=list[HeritageDocumentOut])
def my_heritage_documents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.execute(select(HeritageDocument).where(HeritageDocument.contributor_user_id == user.id).order_by(HeritageDocument.created_at.desc())).scalars().all()
    return [HeritageDocumentOut(
        id=x.id, temple_id=x.temple_id, title=x.title, document_type=x.document_type, language=x.language,
        source_attribution=x.source_attribution, license=x.license, copyright_notes=x.copyright_notes,
        research_notes=x.research_notes, verification_status=x.verification_status.value, created_at=x.created_at, updated_at=x.updated_at
    ) for x in rows]

@router.get("/documents/moderation-queue", response_model=list[HeritageDocumentOut])
def heritage_queue(db: Session = Depends(get_db), moderator: User = Depends(require_moderator)):
    rows = db.execute(select(HeritageDocument).where(HeritageDocument.verification_status.in_([VerificationStatus.PENDING_REVIEW, VerificationStatus.NEEDS_MORE_EVIDENCE])).order_by(HeritageDocument.created_at.asc())).scalars().all()
    return [HeritageDocumentOut(
        id=x.id, temple_id=x.temple_id, title=x.title, document_type=x.document_type, language=x.language,
        source_attribution=x.source_attribution, license=x.license, copyright_notes=x.copyright_notes,
        research_notes=x.research_notes, verification_status=x.verification_status.value, created_at=x.created_at, updated_at=x.updated_at
    ) for x in rows]

@router.patch("/documents/{document_id}/verification-status", response_model=HeritageDocumentOut)
def update_heritage_status(document_id: uuid.UUID, payload: HeritageDocumentStatusUpdate, db: Session = Depends(get_db), moderator: User = Depends(require_moderator)):
    record = db.get(HeritageDocument, document_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Heritage document not found")
    try:
        new_status = VerificationStatus(payload.verification_status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid verification status") from exc
    previous = record.verification_status
    record.verification_status = new_status
    db.add(AuditLog(actor_user_id=moderator.id, action="heritage_document_verification_updated", target_table="heritage_documents", target_id=str(record.id), details_json=payload.model_dump_json() + f" previous={previous.value}"))
    db.commit()
    db.refresh(record)
    return HeritageDocumentOut(
        id=record.id, temple_id=record.temple_id, title=record.title, document_type=record.document_type, language=record.language,
        source_attribution=record.source_attribution, license=record.license, copyright_notes=record.copyright_notes,
        research_notes=record.research_notes, verification_status=record.verification_status.value, created_at=record.created_at, updated_at=record.updated_at
    )
