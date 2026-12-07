import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    language: str = Field(default="en", pattern="^(en|hi)$")
    title: str | None = None


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    language: str
    created_at: datetime


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class CitationOut(BaseModel):
    title: str
    url: str | None
    chunk_id: str


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list[CitationOut] = Field(default_factory=list)
    model_provider: str | None = None
    model_name: str | None = None


class ConversationHistoryOut(BaseModel):
    conversation: ConversationOut
    messages: list[MessageOut]
