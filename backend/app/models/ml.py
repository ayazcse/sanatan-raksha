import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import DatasetLicense
from app.models.mixins import GUID, TimestampMixin, UUIDPKMixin


class Dataset(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "datasets"

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    license: Mapped[DatasetLicense] = mapped_column(Enum(DatasetLicense, native_enum=False, length=40), nullable=False)
    collection_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    versions: Mapped[list["DatasetVersion"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")


class DatasetVersion(Base, UUIDPKMixin, TimestampMixin):
    """
    Immutable snapshot of a dataset used for training. `row_count` and
    `quality_score` are populated by the data-quality job (see
    ml/training/quality.py) before a version is eligible for training.
    """
    __tablename__ = "dataset_versions"

    dataset_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("datasets.id"), nullable=False, index=True)
    version_label: Mapped[str] = mapped_column(String(32), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quality_score: Mapped[float | None] = mapped_column(nullable=True)
    eligible_for_training: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset: Mapped["Dataset"] = relationship(back_populates="versions")


class MLModel(Base, UUIDPKMixin, TimestampMixin):
    """
    A trained model artifact + its governance metadata. Promotion to
    `is_active=True` only happens via the controlled workflow in
    ml/training/promote.py, which requires the new model to beat the
    currently active model on the evaluation metrics recorded here (see
    docs/MODEL_GOVERNANCE.md). The previously active model is never deleted —
    only deactivated — so rollback is always a single update away.
    """
    __tablename__ = "ml_models"

    task_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # duplicate_detection | text_classification | document_classification |
    # maintenance_priority | anomaly_detection | search_relevance

    version_label: Mapped[str] = mapped_column(String(32), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    dataset_version_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("dataset_versions.id"), nullable=True
    )

    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    hyperparameters_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    promoted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    metrics: Mapped[list["MLModelMetric"]] = relationship(back_populates="model", cascade="all, delete-orphan")


class MLModelMetric(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "ml_model_metrics"

    model_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("ml_models.id"), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)  # accuracy|f1|precision|recall|auc
    metric_value: Mapped[float] = mapped_column(nullable=False)
    split: Mapped[str] = mapped_column(String(16), default="test")  # train|validation|test

    model: Mapped["MLModel"] = relationship(back_populates="metrics")


class MLTrainingJob(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "ml_training_jobs"

    task_name: Mapped[str] = mapped_column(String(100), nullable=False)
    dataset_version_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("dataset_versions.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending|running|succeeded|failed|skipped
    triggered_by_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    log_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    resulting_model_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("ml_models.id"), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Feedback(Base, UUIDPKMixin, TimestampMixin):
    """Lightweight feedback on AI answers / search relevance, used for eval only."""
    __tablename__ = "feedback"

    user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    context_type: Mapped[str] = mapped_column(String(64), nullable=False)  # ai_message|search_result|temple_record
    context_id: Mapped[uuid.UUID] = mapped_column(GUID(), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # -1 | +1
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
