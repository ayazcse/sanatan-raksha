import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ReportCategory, ReportStatus


class IncidentReportCreate(BaseModel):
    """
    Deliberately has NO field for an alleged perpetrator's identity (religion,
    caste, ethnicity, community). This is enforced here, not only at the
    database layer (app/models/report.py), so that even a client sending
    extra unexpected fields cannot smuggle one in — Pydantic drops unknown
    fields by default and the ORM write only ever reads from this schema's
    declared attributes.
    """
    category: ReportCategory
    incident_date: date | None = None
    approximate_location: str = Field(min_length=3, max_length=300)
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    description: str = Field(min_length=20, max_length=5000)
    official_complaint_reference: str | None = Field(default=None, max_length=200)
    relevant_authority: str | None = Field(default=None, max_length=255)
    temple_id: uuid.UUID | None = None
    is_anonymous: bool = False
    reporter_consent_given: bool

    @field_validator("reporter_consent_given")
    @classmethod
    def must_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Reporter consent is required to submit a report.")
        return v


class ReportEvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mime_type: str
    file_size_bytes: int
    scan_status: str
    created_at: datetime


class IncidentReportOut(BaseModel):
    """
    Full detail view — returned only to the reporter themselves or to
    moderators/admins (see api/v1/reports.py access checks). Never returned
    by a public listing endpoint, which uses IncidentReportPublicOut instead.
    """
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category: ReportCategory
    incident_date: date | None
    approximate_location: str
    state: str | None
    district: str | None
    description: str
    official_complaint_reference: str | None
    relevant_authority: str | None
    temple_id: uuid.UUID | None
    status: ReportStatus
    is_anonymous: bool
    is_public: bool
    created_at: datetime
    evidence: list[ReportEvidenceOut] = Field(default_factory=list)


class IncidentReportPublicOut(BaseModel):
    """
    What anyone (including an unauthenticated visitor) may see: aggregate,
    anonymised, moderator-approved records only. No reporter identity, no
    raw evidence files, no free-text description beyond what moderation
    chose to publish verbatim (which reporters are told may be shown).
    """
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category: ReportCategory
    incident_date: date | None
    state: str | None
    district: str | None
    status: ReportStatus
    created_at: datetime


class IncidentReportListOut(BaseModel):
    items: list[IncidentReportPublicOut]
    total: int
    page: int
    page_size: int


class ModerationDecision(BaseModel):
    new_status: ReportStatus
    notes: str | None = Field(default=None, max_length=2000)
    duplicate_of_report_id: uuid.UUID | None = None
    make_public: bool = False


class SimilarReportItem(BaseModel):
    """One candidate duplicate, for a moderator's review only — never shown publicly."""
    report_id: uuid.UUID
    similarity_score: float
    category: ReportCategory
    status: ReportStatus
    state: str | None
    description: str
    created_at: datetime


class SimilarReportsOut(BaseModel):
    model_configured: bool
    model_version: str | None = None
    threshold: float | None = None
    items: list[SimilarReportItem] = Field(default_factory=list)
    note: str
