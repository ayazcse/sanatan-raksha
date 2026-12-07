"""
Import every model module here so that `Base.metadata` is fully populated
for Alembic autogeneration and for `Base.metadata.create_all()` in tests.
"""
from app.core.database import Base  # noqa: F401
from app.models.ai import AIConversation, AIMessage, DocumentChunk  # noqa: F401
from app.models.audit import AuditLog, Notification  # noqa: F401
from app.models.legal import LegalCase, LegalResource, PropertyRecord, PropertyRecordAudit, PropertyRecordDocument  # noqa: F401,E501
from app.models.ml import Dataset, DatasetVersion, Feedback, MLModel, MLModelMetric, MLTrainingJob  # noqa: F401
from app.models.organisation import Organisation  # noqa: F401
from app.models.report import IncidentReport, ReportEvidence, ReportVerification  # noqa: F401
from app.models.temple import HeritageDocument, RecordSource, Temple  # noqa: F401
from app.models.user import DataDeletionRequest, User, UserConsent  # noqa: F401

__all__ = [
    "Base",
    "User",
    "UserConsent",
    "DataDeletionRequest",
    "Temple",
    "RecordSource",
    "HeritageDocument",
    "LegalResource",
    "LegalCase",
    "PropertyRecord",
    "PropertyRecordDocument",
    "PropertyRecordAudit",
    "IncidentReport",
    "ReportEvidence",
    "ReportVerification",
    "Organisation",
    "AIConversation",
    "AIMessage",
    "DocumentChunk",
    "Dataset",
    "DatasetVersion",
    "MLModel",
    "MLModelMetric",
    "MLTrainingJob",
    "Feedback",
    "AuditLog",
    "Notification",
]
