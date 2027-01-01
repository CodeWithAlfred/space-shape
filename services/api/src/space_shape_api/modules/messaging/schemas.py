import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class MessageIn(StrictModel):
    body: str = Field(min_length=1, max_length=20000)


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str | None
    username: str | None


class ListingRef(BaseModel):
    id: uuid.UUID
    slug: str
    title: str


class MessageOut(BaseModel):
    id: int
    conversation_id: uuid.UUID
    sender_id: uuid.UUID
    body: str
    created_at: datetime
    mine: bool


class LastMessageOut(BaseModel):
    id: int
    sender_id: uuid.UUID
    preview: str
    created_at: datetime
    mine: bool


class ConversationOut(BaseModel):
    id: uuid.UUID
    listing: ListingRef | None
    other: PersonOut | None
    last_message: LastMessageOut | None
    unread_count: int
    last_message_at: datetime


class ConversationPage(BaseModel):
    items: list[ConversationOut]
    next_cursor: str | None


class MessagePage(BaseModel):
    items: list[MessageOut]  # newest first
    next_cursor: str | None


class InquiryOut(BaseModel):
    conversation_id: uuid.UUID
    message: MessageOut


class BlockIn(StrictModel):
    user_id: uuid.UUID


class BlockOut(BaseModel):
    user: PersonOut
    created_at: datetime
