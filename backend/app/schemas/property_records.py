import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from app.models.enums import RecordType, VerificationStatus

class PropertyRecordCreate(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    description: str | None = None
    record_type: RecordType
    case_reference_number: str | None = Field(default=None, max_length=120)
    court_or_authority_name: str | None = Field(default=None, max_length=255)
    source_url: str | None = Field(default=None, max_length=1000)
    temple_id: uuid.UUID | None = None

class PropertyRecordStatusUpdate(BaseModel):
    verification_status: VerificationStatus
    note: str = Field(min_length=3, max_length=1000)

class PropertyRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    temple_id: uuid.UUID | None
    title: str
    description: str | None
    record_type: RecordType
    case_reference_number: str | None
    court_or_authority_name: str | None
    source_url: str | None
    verification_status: VerificationStatus
    created_at: datetime
    updated_at: datetime

class PropertyRecordListOut(BaseModel):
    items: list[PropertyRecordOut]
    total: int
    page: int
    page_size: int
