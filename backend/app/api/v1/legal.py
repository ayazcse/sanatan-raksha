import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_moderator
from app.models.enums import VerificationStatus
from app.models.legal import LegalResource
from app.schemas.legal import LegalResourceCreate, LegalResourceListOut, LegalResourceOut

router = APIRouter(prefix="/legal", tags=["legal"])


@router.get("/resources", response_model=LegalResourceListOut)
def list_legal_resources(
    db: Session = Depends(get_db),
    category: str | None = None,
    jurisdiction: str | None = None,
    q: str | None = Query(default=None, description="Free-text search over title"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(LegalResource)
    if category:
        query = query.where(LegalResource.category == category)
    if jurisdiction:
        query = query.where(LegalResource.jurisdiction.ilike(f"%{jurisdiction}%"))
    if q:
        query = query.where(LegalResource.title.ilike(f"%{q}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = (
        db.execute(
            query.order_by(LegalResource.title.asc()).offset((page - 1) * page_size).limit(page_size)
        )
        .scalars()
        .all()
    )
    return LegalResourceListOut(
        items=[LegalResourceOut.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/resources/{resource_id}", response_model=LegalResourceOut)
def get_legal_resource(resource_id: uuid.UUID, db: Session = Depends(get_db)):
    resource = db.get(LegalResource, resource_id)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Legal resource not found")
    return resource


@router.post("/resources", response_model=LegalResourceOut, status_code=status.HTTP_201_CREATED)
def create_legal_resource(
    payload: LegalResourceCreate,
    db: Session = Depends(get_db),
    moderator=Depends(require_moderator),
):
    """
    Restricted to moderators/administrators: legal resources carry
    significant authority on this platform, so unlike temple submissions
    they are not opened to arbitrary registered users — see
    docs/KNOWN_LIMITATIONS.md for the planned "suggest a correction" flow
    for researchers.
    """
    resource = LegalResource(
        title=payload.title,
        category=payload.category,
        source_organisation=payload.source_organisation,
        original_url=payload.original_url,
        publication_date=payload.publication_date,
        last_verified_date=date.today(),
        short_explanation=payload.short_explanation,
        jurisdiction=payload.jurisdiction,
        verification_status=VerificationStatus.VERIFIED,
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


@router.get("/categories", response_model=list[str])
def list_categories(db: Session = Depends(get_db)):
    rows = db.execute(select(LegalResource.category).distinct()).scalars().all()
    return sorted(rows)
