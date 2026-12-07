import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.enums import VerificationStatus
from app.models.organisation import Organisation
from app.models.user import User
from app.schemas.organisation import (
    OrganisationContactOut,
    OrganisationCreate,
    OrganisationListOut,
    OrganisationOut,
)

router = APIRouter(prefix="/community", tags=["community"])


@router.get("/organisations", response_model=OrganisationListOut)
def list_organisations(
    db: Session = Depends(get_db),
    category: str | None = None,
    state: str | None = None,
    q: str | None = Query(default=None, description="Free-text search over organisation name"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(Organisation)
    if category:
        query = query.where(Organisation.category == category)
    if state:
        query = query.where(Organisation.state.ilike(f"%{state}%"))
    if q:
        query = query.where(Organisation.name.ilike(f"%{q}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = (
        db.execute(
            query.order_by(Organisation.name.asc()).offset((page - 1) * page_size).limit(page_size)
        )
        .scalars()
        .all()
    )
    return OrganisationListOut(
        items=[OrganisationOut.model_validate(i) for i in items], total=total, page=page, page_size=page_size
    )


@router.get("/organisations/{org_id}", response_model=OrganisationOut)
def get_organisation(org_id: uuid.UUID, db: Session = Depends(get_db)):
    """
    Deliberately uses OrganisationOut (no contact fields) for the public
    response model regardless of what's stored — contact details only ever
    surface via get_organisation_contact below, which checks consent first.
    """
    org = db.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organisation not found")
    return org


@router.get("/organisations/{org_id}/contact", response_model=OrganisationContactOut)
def get_organisation_contact(
    org_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Requires authentication, and still only returns contact details if the
    organisation itself consented to publishing them."""
    org = db.get(Organisation, org_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organisation not found")
    if not org.contact_publication_consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This organisation has not consented to publish its contact details.",
        )
    return org


@router.post("/organisations", response_model=OrganisationOut, status_code=status.HTTP_201_CREATED)
def submit_organisation(
    payload: OrganisationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    org = Organisation(
        name=payload.name,
        category=payload.category,
        description=payload.description,
        state=payload.state,
        district=payload.district,
        website=payload.website,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        contact_publication_consent=payload.contact_publication_consent,
        source_url=payload.source_url,
        verification_status=VerificationStatus.PENDING_REVIEW,
        submitted_by_user_id=current_user.id,
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


@router.get("/categories", response_model=list[str])
def list_categories(db: Session = Depends(get_db)):
    rows = db.execute(select(Organisation.category).distinct()).scalars().all()
    return sorted(rows)
