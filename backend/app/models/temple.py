import uuid

from sqlalchemy import Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import HeritageCategory, VerificationStatus
from app.models.mixins import GUID, SoftDeleteMixin, TimestampMixin, UUIDPKMixin


class Temple(Base, UUIDPKMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "temples"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(300), unique=True, nullable=False, index=True)

    state: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Coordinates stored as plain floats for portability (SQLite dev / CI).
    # On PostgreSQL + PostGIS, a `geography(Point)` generated column/view can
    # be added via a later migration without changing this model's API —
    # see database/schema.sql for the PostGIS-enabled reference DDL.
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    coordinates_verified: Mapped[bool] = mapped_column(default=False)

    heritage_category: Mapped[HeritageCategory] = mapped_column(
        Enum(HeritageCategory, native_enum=False, length=32), nullable=False
    )
    historical_period: Mapped[str | None] = mapped_column(String(120), nullable=True)

    historical_background: Mapped[str | None] = mapped_column(Text, nullable=True)
    architecture_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessibility_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    facilities: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON-encoded list, kept simple for MVP

    official_website: Mapped[str | None] = mapped_column(String(500), nullable=True)

    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=32), default=VerificationStatus.UNVERIFIED
    )

    submitted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)

    documents: Mapped[list["HeritageDocument"]] = relationship(back_populates="temple", cascade="all, delete-orphan")
    sources: Mapped[list["RecordSource"]] = relationship(back_populates="temple", cascade="all, delete-orphan")


class RecordSource(Base, UUIDPKMixin, TimestampMixin):
    """
    Citation trail for a Temple record. Every factual claim about a temple
    should be traceable to at least one of these — enforced at the API layer
    (temples.py) rather than the database, since citations are added
    incrementally as research continues.
    """
    __tablename__ = "record_sources"

    temple_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("temples.id"), nullable=False, index=True)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    temple: Mapped["Temple"] = relationship(back_populates="sources")


class HeritageDocument(Base, UUIDPKMixin, TimestampMixin):
    """Manuscripts, inscriptions, historical photographs, etc. (Module H archive)."""
    __tablename__ = "heritage_documents"

    temple_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("temples.id"), nullable=True, index=True)

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)  # manuscript|inscription|photo|book|other
    language: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    source_attribution: Mapped[str] = mapped_column(String(500), nullable=False)
    license: Mapped[str] = mapped_column(String(64), nullable=False)  # see DatasetLicense
    copyright_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    contributor_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=32), default=VerificationStatus.UNVERIFIED
    )
    research_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    temple: Mapped["Temple | None"] = relationship(back_populates="documents")
