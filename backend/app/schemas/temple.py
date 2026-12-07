import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import HeritageCategory, VerificationStatus


class RecordSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_name: str
    source_url: str | None
    note: str | None


class RecordSourceIn(BaseModel):
    source_name: str = Field(max_length=255)
    source_url: str | None = Field(default=None, max_length=1000)
    note: str | None = None


class TempleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    state: str = Field(max_length=100)
    district: str = Field(max_length=100)
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    heritage_category: HeritageCategory
    historical_period: str | None = Field(default=None, max_length=120)
    historical_background: str | None = None
    architecture_details: str | None = None
    accessibility_info: str | None = None
    facilities: str | None = None
    official_website: str | None = Field(default=None, max_length=500)
    sources: list[RecordSourceIn] = Field(default_factory=list)


class TempleUpdate(BaseModel):
    historical_background: str | None = None
    architecture_details: str | None = None
    accessibility_info: str | None = None
    facilities: str | None = None
    official_website: str | None = Field(default=None, max_length=500)
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class TempleSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    state: str
    district: str
    heritage_category: HeritageCategory
    historical_period: str | None
    verification_status: VerificationStatus
    updated_at: datetime


class TempleDetailOut(TempleSummaryOut):
    address: str | None
    latitude: float | None
    longitude: float | None
    coordinates_verified: bool
    historical_background: str | None
    architecture_details: str | None
    accessibility_info: str | None
    facilities: str | None
    official_website: str | None
    sources: list[RecordSourceOut] = Field(default_factory=list)


class TempleListOut(BaseModel):
    items: list[TempleSummaryOut]
    total: int
    page: int
    page_size: int


class VerificationStatusUpdate(BaseModel):
    verification_status: VerificationStatus
    note: str | None = None
