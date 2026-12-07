import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import RecordType, VerificationStatus
from app.models.mixins import GUID, TimestampMixin, UUIDPKMixin


class LegalResource(Base, UUIDPKMixin, TimestampMixin):
    """Module G — Legal Awareness Centre entries. Facts only, never advice."""
    __tablename__ = "legal_resources"

    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # e.g. constitutional_provision | central_law | state_law | court_judgment |
    #      government_notification | procedure | faq

    source_organisation: Mapped[str] = mapped_column(String(255), nullable=False)
    original_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    short_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. "India", "Tamil Nadu"

    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=32), default=VerificationStatus.UNVERIFIED
    )


class LegalCase(Base, UUIDPKMixin, TimestampMixin):
    """Tracks a referenced court/authority matter at a high level — facts, not opinions."""
    __tablename__ = "legal_cases"

    case_reference_number: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    court_or_authority_name: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[str] = mapped_column(String(64), default="unknown")  # pending|disposed|unknown (public record only)


class PropertyRecord(Base, UUIDPKMixin, TimestampMixin):
    """Module D — Property and Legal Records. Deliberately never asserts ownership/encroachment."""
    __tablename__ = "property_records"

    temple_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("temples.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    record_type: Mapped[RecordType] = mapped_column(Enum(RecordType, native_enum=False, length=40), nullable=False)
    case_reference_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    court_or_authority_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    submitted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=32), default=VerificationStatus.PENDING_REVIEW
    )

    documents: Mapped[list["PropertyRecordDocument"]] = relationship(
        back_populates="property_record", cascade="all, delete-orphan"
    )
    audit_entries: Mapped[list["PropertyRecordAudit"]] = relationship(
        back_populates="property_record", cascade="all, delete-orphan"
    )


class PropertyRecordDocument(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "property_record_documents"

    property_record_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("property_records.id"), nullable=False, index=True
    )
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)  # OCR output
    extracted_metadata: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON-encoded

    property_record: Mapped["PropertyRecord"] = relationship(back_populates="documents")


class PropertyRecordAudit(Base, UUIDPKMixin, TimestampMixin):
    """Immutable trail of status/field changes for a property record."""
    __tablename__ = "property_record_audit"

    property_record_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("property_records.id"), nullable=False, index=True
    )
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
    change_description: Mapped[str] = mapped_column(Text, nullable=False)

    property_record: Mapped["PropertyRecord"] = relationship(back_populates="audit_entries")
