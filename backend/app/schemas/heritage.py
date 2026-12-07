import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class HeritageDocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    document_type: str = Field(min_length=2, max_length=64)
    language: str | None = Field(default=None, max_length=64)
    source_url: str = Field(min_length=8, max_length=1000, description="Link to an existing public source; file uploads are not enabled.")
    source_attribution: str = Field(min_length=3, max_length=500)
    license: str = Field(min_length=2, max_length=64)
    copyright_notes: str | None = None
    research_notes: str | None = None
    temple_id: uuid.UUID | None = None

class HeritageDocumentStatusUpdate(BaseModel):
    verification_status: str
    note: str = Field(min_length=3, max_length=1000)

class HeritageDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    temple_id: uuid.UUID | None
    title: str
    document_type: str
    language: str | None
    source_attribution: str
    license: str
    copyright_notes: str | None
    research_notes: str | None
    verification_status: str
    created_at: datetime
    updated_at: datetime

class HeritageDocumentListOut(BaseModel):
    items: list[HeritageDocumentOut]
    total: int
    page: int
    page_size: int
