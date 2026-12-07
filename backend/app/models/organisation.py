import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import VerificationStatus
from app.models.mixins import GUID, TimestampMixin, UUIDPKMixin


class Organisation(Base, UUIDPKMixin, TimestampMixin):
    """Module I — Community Resource Directory: trusts, legal aid, conservation bodies, etc."""
    __tablename__ = "organisations"

    name: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # temple_trust | heritage_conservation | legal_aid | research_institution |
    # restoration_initiative | volunteer_program | public_facility

    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    website: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Contact details are only populated — and only ever shown publicly — when
    # `contact_publication_consent` is True, i.e. the organisation itself (or
    # an authorised representative) agreed to list it. Never scraped in.
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    contact_publication_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=32), default=VerificationStatus.UNVERIFIED
    )

    submitted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), nullable=True)
