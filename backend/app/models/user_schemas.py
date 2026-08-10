import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.orm import KnowledgeStatus


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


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
