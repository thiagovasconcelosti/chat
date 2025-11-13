"""Pydantic schemas for chat domain."""
from datetime import datetime

from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str


class MessageUpdate(BaseModel):
    content: str


class MessageCreateInternal(BaseModel):
    channel_id: int
    content: str


class AuthorRead(BaseModel):
    """Nested schema for message author."""
    id: int
    username: str
    email: str

    class Config:
        from_attributes = True


class MessageRead(BaseModel):
    id: int
    channel_id: int
    author_id: int
    content: str
    created_at: datetime
    edited_at: datetime | None = None
    author: AuthorRead | None = None

    class Config:
        from_attributes = True
