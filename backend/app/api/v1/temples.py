import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from slugify import slugify
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import get_current_user, require_moderator, require_temple_rep_or_above
from app.models.audit import AuditLog
from app.models.enums import HeritageCategory, VerificationStatus
from app.models.temple import RecordSource, Temple
from app.models.user import User
from app.schemas.temple import (
    RecordSourceIn,
    TempleCreate,
    TempleDetailOut,
    TempleListOut,
    TempleSummaryOut,
    TempleUpdate,
    VerificationStatusUpdate,
)

router = APIRouter(prefix="/temples", tags=["temples"])


def _unique_slug(db: Session, name: str) -> str:
    base = slugify(name)
    candidate = base
    suffix = 1
    while db.query(Temple).filter(Temple.slug == candidate).first() is not None:
        suffix += 1
        candidate = f"{base}-{suffix}"
    return candidate


@router.get("", response_model=TempleListOut)
def list_temples(
    db: Session = Depends(get_db),
    state: str | None = None,
    district: str | None = None,
    heritage_category: HeritageCategory | None = None,
    verification_status: VerificationStatus | None = None,
    q: str | None = Query(default=None, description="Free-text search over temple name"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(Temple).where(Temple.deleted_at.is_(None))

    if state:
        query = query.where(Temple.state.ilike(f"%{state}%"))
    if district:
        query = query.where(Temple.district.ilike(f"%{district}%"))
    if heritage_category:
        query = query.where(Temple.heritage_category == heritage_category)
    if verification_status:
        query = query.where(Temple.verification_status == verification_status)
    if q:
        query = query.where(Temple.name.ilike(f"%{q}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0

    items = (
        db.execute(
            query.order_by(Temple.name.asc()).offset((page - 1) * page_size).limit(page_size)
        )
        .scalars()
        .all()
    )

    return TempleListOut(
        items=[TempleSummaryOut.model_validate(t) for t in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/mine", response_model=list[TempleSummaryOut])
def list_my_temples(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    temples = (
        db.execute(
            select(Temple)
            .where(Temple.submitted_by_user_id == current_user.id, Temple.deleted_at.is_(None))
            .order_by(Temple.created_at.desc())
        )
        .scalars()
        .all()
    )
    return temples


@router.get("/verification-queue", response_model=list[TempleSummaryOut])
def verification_queue(db: Session = Depends(get_db), moderator: User = Depends(require_moderator)):
    temples = (
        db.execute(
            select(Temple)
            .where(
                Temple.verification_status.in_(
                    [VerificationStatus.UNVERIFIED, VerificationStatus.PENDING_REVIEW, VerificationStatus.NEEDS_MORE_EVIDENCE]
                ),
                Temple.deleted_at.is_(None),
            )
            .order_by(Temple.created_at.asc())
        )
        .scalars()
        .all()
    )
    return temples


@router.get("/{temple_id}", response_model=TempleDetailOut)
def get_temple(temple_id: uuid.UUID, db: Session = Depends(get_db)):
    temple = db.scalar(
        select(Temple)
        .where(Temple.id == temple_id, Temple.deleted_at.is_(None))
        .options(selectinload(Temple.sources))
    )
    if temple is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temple not found")
    return temple


@router.get("/slug/{slug}", response_model=TempleDetailOut)
def get_temple_by_slug(slug: str, db: Session = Depends(get_db)):
    temple = db.scalar(
        select(Temple)
        .where(Temple.slug == slug, Temple.deleted_at.is_(None))
        .options(selectinload(Temple.sources))
    )
    if temple is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temple not found")
    return temple


@router.post("", response_model=TempleDetailOut, status_code=status.HTTP_201_CREATED)
def create_temple(
    payload: TempleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Any authenticated user may submit a temple record — it enters as
    UNVERIFIED and must pass moderation (see verify_temple below) before it
    counts toward public "verified temples" statistics. This matches the
    spec's instruction to allow submissions broadly while never inventing or
    auto-confirming records.
    """
    temple = Temple(
        name=payload.name,
        slug=_unique_slug(db, payload.name),
        state=payload.state,
        district=payload.district,
        address=payload.address,
        latitude=payload.latitude,
        longitude=payload.longitude,
        coordinates_verified=False,
        heritage_category=payload.heritage_category,
        historical_period=payload.historical_period,
        historical_background=payload.historical_background,
        architecture_details=payload.architecture_details,
        accessibility_info=payload.accessibility_info,
        facilities=payload.facilities,
        official_website=payload.official_website,
        verification_status=VerificationStatus.UNVERIFIED,
        submitted_by_user_id=current_user.id,
    )
    db.add(temple)
    db.flush()

    for src in payload.sources:
        db.add(
            RecordSource(
                temple_id=temple.id,
                source_name=src.source_name,
                source_url=src.source_url,
                note=src.note,
            )
        )

    db.commit()
    db.refresh(temple)
    return temple


@router.patch("/{temple_id}", response_model=TempleDetailOut)
def update_temple(
    temple_id: uuid.UUID,
    payload: TempleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_temple_rep_or_above),
):
    temple = db.get(Temple, temple_id)
    if temple is None or temple.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temple not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(temple, field, value)

    db.commit()
    db.refresh(temple)
    return temple


@router.post("/{temple_id}/sources", response_model=TempleDetailOut, status_code=status.HTTP_201_CREATED)
def add_temple_source(
    temple_id: uuid.UUID,
    payload: RecordSourceIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_temple_rep_or_above),
):
    temple = db.get(Temple, temple_id)
    if temple is None or temple.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temple not found")

    db.add(
        RecordSource(
            temple_id=temple.id,
            source_name=payload.source_name,
            source_url=payload.source_url,
            note=payload.note,
        )
    )
    db.commit()
    db.refresh(temple)
    return temple


@router.patch("/{temple_id}/verification-status", response_model=TempleDetailOut)
def update_verification_status(
    temple_id: uuid.UUID,
    payload: VerificationStatusUpdate,
    db: Session = Depends(get_db),
    moderator: User = Depends(require_moderator),
):
    temple = db.get(Temple, temple_id)
    if temple is None or temple.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Temple not found")

    previous = temple.verification_status
    temple.verification_status = payload.verification_status
    temple.verified_by_user_id = moderator.id

    db.add(
        AuditLog(
            actor_user_id=moderator.id,
            action="temple_verification_status_updated",
            target_table="temples",
            target_id=str(temple.id),
            details_json=(
                f'{{"previous_status": "{previous.value}", '
                f'"new_status": "{payload.verification_status.value}", '
                f'"note": {payload.note!r}}}'
            ),
        )
    )
    db.commit()
    db.refresh(temple)
    return temple
