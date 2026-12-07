"""
Module E — Community Incident Reporting.

Safety design enforced here (see also app/models/report.py and
app/schemas/report.py):
  - Submission never accepts an alleged perpetrator's identity group.
  - A report is never publicly visible until (a) a moderator explicitly
    approves it AND (b) its status is one a moderator assigned, never the
    submission default. `is_public` and `status` can only change through
    `update_report_status`, which requires MODERATOR or ADMINISTRATOR.
  - Public listing/detail endpoints use IncidentReportPublicOut, which omits
    description text, evidence, and any reporter-identifying field.
  - A report's full detail (including description/evidence) is visible only
    to the reporter themself or to moderators/admins.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_current_user_optional, require_moderator
from app.models.audit import AuditLog
from app.models.enums import ReportCategory, ReportStatus
from app.models.report import IncidentReport, ReportVerification
from app.models.user import User
from app.schemas.report import (
    IncidentReportCreate,
    IncidentReportListOut,
    IncidentReportOut,
    IncidentReportPublicOut,
    ModerationDecision,
    SimilarReportItem,
    SimilarReportsOut,
)
from app.services.ml import duplicate_detector

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", response_model=IncidentReportOut, status_code=status.HTTP_201_CREATED)
def submit_report(
    payload: IncidentReportCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """
    Anonymous submission is allowed (current_user may be None) — the spec
    requires an anonymous reporting option where legally/technically
    feasible. When anonymous, reporter_user_id is left null entirely rather
    than merely hidden, so there is nothing to leak later.
    """
    if payload.is_anonymous:
        reporter_user_id = None
    else:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Log in to submit a non-anonymous report, or set is_anonymous to true.",
            )
        reporter_user_id = current_user.id

    report = IncidentReport(
        reporter_user_id=reporter_user_id,
        is_anonymous=payload.is_anonymous,
        reporter_consent_given=payload.reporter_consent_given,
        category=payload.category,
        incident_date=payload.incident_date,
        approximate_location=payload.approximate_location,
        state=payload.state,
        district=payload.district,
        description=payload.description,
        official_complaint_reference=payload.official_complaint_reference,
        relevant_authority=payload.relevant_authority,
        temple_id=payload.temple_id,
        status=ReportStatus.SUBMITTED,
        is_public=False,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("", response_model=IncidentReportListOut)
def list_public_reports(
    db: Session = Depends(get_db),
    category: ReportCategory | None = None,
    state: str | None = None,
    status_filter: ReportStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    """
    Public endpoint. Only ever returns reports a moderator has approved for
    public, anonymised display — never raw submissions. Status filter is
    restricted to the public-safe set (VERIFIED/RESOLVED/REJECTED) even if a
    caller requests otherwise, since showing a filterable "SUBMITTED" queue
    publicly would expose unmoderated allegations.
    """
    PUBLIC_SAFE_STATUSES = {ReportStatus.VERIFIED, ReportStatus.RESOLVED, ReportStatus.REJECTED}

    query = select(IncidentReport).where(IncidentReport.is_public.is_(True))
    if status_filter and status_filter in PUBLIC_SAFE_STATUSES:
        query = query.where(IncidentReport.status == status_filter)
    if category:
        query = query.where(IncidentReport.category == category)
    if state:
        query = query.where(IncidentReport.state.ilike(f"%{state}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = (
        db.execute(
            query.order_by(IncidentReport.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
        .scalars()
        .all()
    )
    return IncidentReportListOut(
        items=[IncidentReportPublicOut.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/mine", response_model=list[IncidentReportOut])
def list_my_reports(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    reports = (
        db.execute(
            select(IncidentReport)
            .where(IncidentReport.reporter_user_id == current_user.id)
            .order_by(IncidentReport.created_at.desc())
        )
        .scalars()
        .all()
    )
    return reports


@router.get("/moderation-queue", response_model=list[IncidentReportOut])
def moderation_queue(db: Session = Depends(get_db), moderator: User = Depends(require_moderator)):
    reports = (
        db.execute(
            select(IncidentReport)
            .where(
                IncidentReport.status.in_(
                    [ReportStatus.SUBMITTED, ReportStatus.UNDER_MODERATION, ReportStatus.NEEDS_MORE_EVIDENCE]
                )
            )
            .order_by(IncidentReport.created_at.asc())
        )
        .scalars()
        .all()
    )
    return reports


@router.get("/{report_id}/similar", response_model=SimilarReportsOut)
def similar_reports(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    moderator: User = Depends(require_moderator),
):
    """
    Moderator-assist duplicate-candidate suggestions from the trained
    TF-IDF/cosine model (see ml/training/duplicate_detection/ and
    app/services/ml/duplicate_detector.py). Purely advisory: nothing here
    changes a report's status or visibility. If no model has been trained
    and promoted yet, this says so honestly rather than returning fake or
    empty-by-coincidence results.
    """
    report = db.get(IncidentReport, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    configured, version, threshold, results = duplicate_detector.find_similar_reports(db, report)

    if not configured:
        return SimilarReportsOut(
            model_configured=False,
            note=(
                "No duplicate-detection model has been trained and promoted yet. "
                "Run ml/training/duplicate_detection/train.py and promote.py, or "
                "review this report for duplicates manually in the meantime."
            ),
        )

    items = [
        SimilarReportItem(
            report_id=candidate.id,
            similarity_score=round(score, 4),
            category=candidate.category,
            status=candidate.status,
            state=candidate.state,
            description=candidate.description,
            created_at=candidate.created_at,
        )
        for candidate, score in results
    ]
    return SimilarReportsOut(
        model_configured=True,
        model_version=version,
        threshold=threshold,
        items=items,
        note=(
            "Candidates are suggestions for your review only — nothing is merged "
            "or re-flagged automatically."
            if items
            else "No other report in the same category scored above the similarity threshold."
        ),
    )


@router.get("/{report_id}", response_model=IncidentReportOut)
def get_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.get(IncidentReport, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    is_owner = report.reporter_user_id is not None and report.reporter_user_id == current_user.id
    is_privileged = current_user.role.value in ("moderator", "administrator")
    if not (is_owner or is_privileged):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised to view this report")
    return report


@router.patch("/{report_id}/status", response_model=IncidentReportOut)
def update_report_status(
    report_id: uuid.UUID,
    payload: ModerationDecision,
    db: Session = Depends(get_db),
    moderator: User = Depends(require_moderator),
):
    report = db.get(IncidentReport, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    previous_status = report.status

    if payload.new_status == ReportStatus.DUPLICATE:
        if payload.duplicate_of_report_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="duplicate_of_report_id is required when marking a report as a duplicate.",
            )
        report.duplicate_of_report_id = payload.duplicate_of_report_id

    report.status = payload.new_status
    # A report can only become publicly visible if it has reached a
    # public-safe status AND a moderator explicitly opted it in — defence in
    # depth alongside the listing endpoint's own status filter above.
    PUBLIC_SAFE_STATUSES = {ReportStatus.VERIFIED, ReportStatus.RESOLVED, ReportStatus.REJECTED}
    report.is_public = bool(payload.make_public and payload.new_status in PUBLIC_SAFE_STATUSES)

    db.add(
        ReportVerification(
            report_id=report.id,
            moderator_user_id=moderator.id,
            previous_status=previous_status.value,
            new_status=payload.new_status.value,
            notes=payload.notes,
        )
    )
    db.add(
        AuditLog(
            actor_user_id=moderator.id,
            action="report_status_updated",
            target_table="incident_reports",
            target_id=str(report.id),
            details_json=f'{{"previous_status": "{previous_status.value}", "new_status": "{payload.new_status.value}"}}',
        )
    )
    db.commit()
    db.refresh(report)
    return report
