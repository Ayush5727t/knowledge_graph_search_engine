import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.orm import KnowledgeStatus


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    # min_length=8 is a baseline, not a full policy — add complexity rules
    # (uppercase/digit/symbol) here later if your team wants stricter
    # requirements. max_length=128 caps bcrypt's hashing cost on
    # pathologically long input (bcrypt itself silently truncates at 72
    # bytes, so anything beyond that adds cost without adding security).
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: EmailStr
    created_at: datetime


class SearchHistoryCreate(BaseModel):
    search_query: str


class SearchHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    search_query: str
    timestamp: datetime


class KnowledgeScoreUpsert(BaseModel):
    topic_id: str
    score: float
    status: KnowledgeStatus | None = None


class KnowledgeScoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    topic_id: str
    score: float
    status: KnowledgeStatus
    last_accessed: datetime


class BookmarkCreate(BaseModel):
    topic_id: str


class BookmarkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    topic_id: str
    created_at: datetime
