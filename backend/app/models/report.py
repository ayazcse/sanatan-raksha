import uuid
from datetime import date

from sqlalchemy import Boolean, Date, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ReportCategory, ReportStatus
from app.models.mixins import GUID, TimestampMixin, UUIDPKMixin


class IncidentReport(Base, UUIDPKMixin, TimestampMixin):
    """
    Module E — Community Incident Reporting.

    SAFETY-BY-DESIGN, enforced in the schema itself (not only in docs/policy):
      - There is NO column here, and must never be one, that records an
        alleged perpetrator's religion, caste, ethnicity, or community.
        This table records events (what/where/when) with evidence, not
        accusations against identity groups.
      - `status` defaults to SUBMITTED and can only reach VERIFIED through
        the moderation workflow (see services/report_service.py) — an
        allegation never becomes "verified" by the act of submission alone.
      - `is_public` is false until a moderator explicitly approves the
        record for anonymised analytics; reporter PII is never included in
        anything exposed publicly (see api/v1/analytics.py).
    """
    __tablename__ = "incident_reports"

    reporter_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    is_anonymous: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reporter_consent_given: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    category: Mapped[ReportCategory] = mapped_column(Enum(ReportCategory, native_enum=False, length=40), nullable=False)
    incident_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    approximate_location: Mapped[str] = mapped_column(String(300), nullable=False)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    official_complaint_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    relevant_authority: Mapped[str | None] = mapped_column(String(255), nullable=True)

    temple_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("temples.id"), nullable=True)

    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, native_enum=False, length=32), default=ReportStatus.SUBMITTED, nullable=False, index=True
    )
    duplicate_of_report_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("incident_reports.id"), nullable=True)

    # Only true once a moderator approves it for anonymised, aggregate analytics.
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    evidence: Mapped[list["ReportEvidence"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    verifications: Mapped[list["ReportVerification"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class ReportEvidence(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "report_evidence"

    report_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("incident_reports.id"), nullable=False, index=True)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(nullable=False)
    scan_status: Mapped[str] = mapped_column(String(32), default="pending")  # pending|clean|flagged

    report: Mapped["IncidentReport"] = relationship(back_populates="evidence")


class ReportVerification(Base, UUIDPKMixin, TimestampMixin):
    """Immutable moderation trail — every status change on a report, by whom and why."""
    __tablename__ = "report_verification"

    report_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("incident_reports.id"), nullable=False, index=True)
    moderator_user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id"), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    report: Mapped["IncidentReport"] = relationship(back_populates="verifications")
