from datetime import datetime

from pydantic import BaseModel


class BreakdownItem(BaseModel):
    label: str
    count: int


class TimeSeriesPoint(BaseModel):
    period: str  # "YYYY-MM"
    count: int


class TempleAnalytics(BaseModel):
    total: int
    by_verification_status: list[BreakdownItem]
    by_heritage_category: list[BreakdownItem]
    by_state: list[BreakdownItem]


class ReportAnalytics(BaseModel):
    total: int
    by_status: list[BreakdownItem]
    by_category: list[BreakdownItem]
    by_state: list[BreakdownItem]
    submissions_by_month: list[TimeSeriesPoint]
    duplicate_flagged: int
    anonymous_share_pct: float


class LegalAnalytics(BaseModel):
    total: int
    by_category: list[BreakdownItem]


class OrganisationAnalytics(BaseModel):
    total: int
    by_category: list[BreakdownItem]
    by_verification_status: list[BreakdownItem]


class UserAnalytics(BaseModel):
    total: int
    by_role: list[BreakdownItem]
    active_last_30_days: int


class MLModelSummary(BaseModel):
    task_name: str
    version_label: str
    algorithm: str
    is_active: bool
    trained_at: datetime | None
    primary_metric_name: str | None
    primary_metric_value: float | None


class ModerationHealth(BaseModel):
    pending_temple_verifications: int
    pending_report_moderation: int
    pending_deletion_requests: int


class AnalyticsOverview(BaseModel):
    generated_at: datetime
    temples: TempleAnalytics
    reports: ReportAnalytics
    legal_resources: LegalAnalytics
    organisations: OrganisationAnalytics
    users: UserAnalytics
    ml_models: list[MLModelSummary]
    moderation: ModerationHealth
    note: str = (
        "Every figure above is computed live from the database at request time. "
        "On a newly seeded or low-volume deployment, small counts and sparse "
        "breakdowns are expected and are not errors."
    )
