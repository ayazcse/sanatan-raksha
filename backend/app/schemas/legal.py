import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import VerificationStatus


class LegalResourceCreate(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    category: str = Field(max_length=100)
    source_organisation: str = Field(max_length=255)
    original_url: str = Field(max_length=1000)
    publication_date: date | None = None
    short_explanation: str
    jurisdiction: str = Field(max_length=120)


class LegalResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    category: str
    source_organisation: str
    original_url: str
    publication_date: date | None
    last_verified_date: date | None
    short_explanation: str
    jurisdiction: str
    verification_status: VerificationStatus


class LegalResourceListOut(BaseModel):
    items: list[LegalResourceOut]
    total: int
    page: int
    page_size: int
