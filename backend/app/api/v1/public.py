"""
Public, unauthenticated endpoints that back the homepage. Every number here
is a real COUNT(*) against the database — nothing hardcoded. On a freshly
seeded or empty database these legitimately return zeros; the frontend must
render that as an honest empty/early-stage state, never invented figures.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.enums import ReportStatus, VerificationStatus
from app.models.legal import LegalResource
from app.models.organisation import Organisation
from app.models.report import IncidentReport
from app.models.temple import Temple

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/stats")
def platform_stats(db: Session = Depends(get_db)):
    verified_temples = db.scalar(
        select(func.count()).select_from(Temple).where(
            Temple.verification_status == VerificationStatus.VERIFIED, Temple.deleted_at.is_(None)
        )
    ) or 0

    total_temples_tracked = db.scalar(
        select(func.count()).select_from(Temple).where(Temple.deleted_at.is_(None))
    ) or 0

    legal_resources = db.scalar(select(func.count()).select_from(LegalResource)) or 0

    verified_organisations = db.scalar(
        select(func.count()).select_from(Organisation).where(
            Organisation.verification_status == VerificationStatus.VERIFIED
        )
    ) or 0

    resolved_reports = db.scalar(
        select(func.count()).select_from(IncidentReport).where(IncidentReport.status == ReportStatus.RESOLVED)
    ) or 0

    reports_under_review = db.scalar(
        select(func.count()).select_from(IncidentReport).where(
            IncidentReport.status.in_([ReportStatus.SUBMITTED, ReportStatus.UNDER_MODERATION])
        )
    ) or 0

    return {
        "verified_temples": verified_temples,
        "total_temples_tracked": total_temples_tracked,
        "legal_resources": legal_resources,
        "verified_organisations": verified_organisations,
        "resolved_reports": resolved_reports,
        "reports_under_review": reports_under_review,
        # Lets the frontend distinguish "genuinely zero" from a fetch failure,
        # and lets it show an honest "early stage" note rather than pretend
        # these are mature, high-volume figures.
        "note": "Figures reflect live database records and will be low while the platform is newly launched.",
    }
