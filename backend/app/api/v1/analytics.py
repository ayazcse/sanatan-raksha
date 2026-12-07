"""
Module J — National Intelligence Dashboard.

Every figure returned here is a real aggregate query against the database —
nothing hardcoded or simulated. This endpoint deliberately returns only
COUNTS and category/state-level BREAKDOWNS, never individual report content,
reporter identity, or anything that could re-identify a person or allow
profiling by religion/caste/ethnicity (there is no such field in the schema
to begin with — see app/models/enums.py). Access is restricted to
RESEARCHER/MODERATOR/ADMINISTRATOR because aggregate incident-report
statistics are an oversight tool, not a public feature; the public-safe
subset of this data is already served separately by GET /public/stats.
"""
from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_analyst
from app.core.timeutils import utcnow
from app.models.enums import ReportStatus, VerificationStatus
from app.models.legal import LegalResource
from app.models.ml import MLModel, MLModelMetric
from app.models.organisation import Organisation
from app.models.report import IncidentReport
from app.models.temple import Temple
from app.models.user import DataDeletionRequest, User
from app.schemas.analytics import (
    AnalyticsOverview,
    BreakdownItem,
    LegalAnalytics,
    MLModelSummary,
    ModerationHealth,
    OrganisationAnalytics,
    ReportAnalytics,
    TempleAnalytics,
    TimeSeriesPoint,
    UserAnalytics,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _counts(db: Session, column) -> list[BreakdownItem]:
    rows = db.execute(select(column, func.count()).group_by(column).order_by(func.count().desc())).all()
    out = []
    for label, count in rows:
        if label is None:
            continue
        out.append(BreakdownItem(label=label.value if hasattr(label, "value") else str(label), count=count))
    return out


@router.get("/overview", response_model=AnalyticsOverview)
def analytics_overview(db: Session = Depends(get_db), _analyst: User = Depends(require_analyst)):
    # --- Temples ---
    temple_base = select(Temple).where(Temple.deleted_at.is_(None)).subquery()
    temple_total = db.scalar(select(func.count()).select_from(temple_base)) or 0
    temples = TempleAnalytics(
        total=temple_total,
        by_verification_status=_counts(db, Temple.verification_status),
        by_heritage_category=_counts(db, Temple.heritage_category),
        by_state=_counts(db, Temple.state)[:15],
    )

    # --- Incident reports ---
    report_total = db.scalar(select(func.count()).select_from(IncidentReport)) or 0
    duplicate_flagged = db.scalar(
        select(func.count()).select_from(IncidentReport).where(IncidentReport.status == ReportStatus.DUPLICATE)
    ) or 0
    anonymous_count = db.scalar(
        select(func.count()).select_from(IncidentReport).where(IncidentReport.is_anonymous.is_(True))
    ) or 0
    anonymous_share_pct = round((anonymous_count / report_total) * 100, 1) if report_total else 0.0

    created_dates = db.scalars(select(IncidentReport.created_at)).all()
    month_counts: Counter[str] = Counter()
    for dt in created_dates:
        if dt is not None:
            month_counts[dt.strftime("%Y-%m")] += 1
    submissions_by_month = [
        TimeSeriesPoint(period=period, count=count) for period, count in sorted(month_counts.items())
    ]

    reports = ReportAnalytics(
        total=report_total,
        by_status=_counts(db, IncidentReport.status),
        by_category=_counts(db, IncidentReport.category),
        by_state=_counts(db, IncidentReport.state)[:15],
        submissions_by_month=submissions_by_month,
        duplicate_flagged=duplicate_flagged,
        anonymous_share_pct=anonymous_share_pct,
    )

    # --- Legal resources ---
    legal_total = db.scalar(select(func.count()).select_from(LegalResource)) or 0
    legal_resources = LegalAnalytics(total=legal_total, by_category=_counts(db, LegalResource.category))

    # --- Organisations ---
    org_total = db.scalar(select(func.count()).select_from(Organisation)) or 0
    organisations = OrganisationAnalytics(
        total=org_total,
        by_category=_counts(db, Organisation.category),
        by_verification_status=_counts(db, Organisation.verification_status),
    )

    # --- Users ---
    user_total = db.scalar(select(func.count()).select_from(User)) or 0
    # Naive UTC so the comparison is correct on both SQLite (which stores
    # naive datetimes even for timezone-aware columns) and PostgreSQL
    # (whose session timezone is UTC per deployment convention) — see
    # app/core/timeutils.py.
    thirty_days_ago = utcnow().replace(tzinfo=None) - timedelta(days=30)
    active_recent = db.scalar(
        select(func.count()).select_from(User).where(User.last_login_at.is_not(None), User.last_login_at >= thirty_days_ago)
    ) or 0
    users = UserAnalytics(total=user_total, by_role=_counts(db, User.role), active_last_30_days=active_recent)

    # --- ML model governance snapshot ---
    active_models = db.scalars(select(MLModel).where(MLModel.is_active.is_(True))).all()
    ml_summaries: list[MLModelSummary] = []
    for m in active_models:
        primary_metric = db.scalar(
            select(MLModelMetric)
            .where(MLModelMetric.model_id == m.id, MLModelMetric.split == "test")
            .order_by(MLModelMetric.created_at.desc())
        )
        ml_summaries.append(
            MLModelSummary(
                task_name=m.task_name,
                version_label=m.version_label,
                algorithm=m.algorithm,
                is_active=m.is_active,
                trained_at=m.trained_at,
                primary_metric_name=primary_metric.metric_name if primary_metric else None,
                primary_metric_value=primary_metric.metric_value if primary_metric else None,
            )
        )

    # --- Moderation backlog ---
    pending_temples = db.scalar(
        select(func.count()).select_from(Temple).where(
            Temple.verification_status.in_([VerificationStatus.UNVERIFIED, VerificationStatus.PENDING_REVIEW]),
            Temple.deleted_at.is_(None),
        )
    ) or 0
    pending_reports = db.scalar(
        select(func.count()).select_from(IncidentReport).where(
            IncidentReport.status.in_(
                [ReportStatus.SUBMITTED, ReportStatus.UNDER_MODERATION, ReportStatus.NEEDS_MORE_EVIDENCE]
            )
        )
    ) or 0
    pending_deletions = db.scalar(
        select(func.count()).select_from(DataDeletionRequest).where(DataDeletionRequest.status == "pending")
    ) or 0
    moderation = ModerationHealth(
        pending_temple_verifications=pending_temples,
        pending_report_moderation=pending_reports,
        pending_deletion_requests=pending_deletions,
    )

    return AnalyticsOverview(
        generated_at=utcnow(),
        temples=temples,
        reports=reports,
        legal_resources=legal_resources,
        organisations=organisations,
        users=users,
        ml_models=ml_summaries,
        moderation=moderation,
    )
