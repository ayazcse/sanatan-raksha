import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import VerificationStatus


class OrganisationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    category: str
    description: str | None
    state: str | None
    district: str | None
    website: str | None
    # Contact details are intentionally excluded from this schema entirely —
    # not just nulled — so there is no risk of ever serialising them to a
    # public response regardless of future field additions upstream. See
    # OrganisationContactOut below for the separate, consent-gated view.
    source_url: str | None
    verification_status: VerificationStatus


class OrganisationContactOut(OrganisationOut):
    """Only returned when the organisation has given contact_publication_consent."""
    contact_email: str | None
    contact_phone: str | None


class OrganisationListOut(BaseModel):
    items: list[OrganisationOut]
    total: int
    page: int
    page_size: int


class OrganisationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=300)
    category: str = Field(max_length=100)
    description: str | None = None
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    website: str | None = Field(default=None, max_length=500)
    contact_email: str | None = Field(default=None, max_length=255)
    contact_phone: str | None = Field(default=None, max_length=32)
    contact_publication_consent: bool = False
    source_url: str | None = Field(default=None, max_length=1000)
