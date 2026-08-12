import uuid

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_user_service, require_self
from app.models.orm import User
from app.models.user_schemas import (
    BookmarkCreate,
    BookmarkOut,
    KnowledgeScoreOut,
    KnowledgeScoreUpsert,
    SearchHistoryCreate,
    SearchHistoryOut,
    UserOut,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])

# All routes below require the request's bearer token to belong to the
# `{user_id}` in the path (see app/api/deps.py::require_self). Create an
# account via POST /auth/register and get a token via POST /auth/login.


@router.get("/{user_id}", response_model=UserOut)
async def get_profile(user_id: uuid.UUID, current_user: User = Depends(require_self)):
    return current_user


# --- search history ---

@router.post("/{user_id}/history", response_model=SearchHistoryOut, status_code=201)
async def log_search(
    user_id: uuid.UUID,
    payload: SearchHistoryCreate,
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    return await service.log_search(user_id, payload.search_query)


@router.get("/{user_id}/history", response_model=list[SearchHistoryOut])
async def get_history(
    user_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    return await service.get_history(user_id, limit)


# --- knowledge / progress ---

@router.post("/{user_id}/knowledge", response_model=KnowledgeScoreOut, status_code=201)
async def upsert_knowledge(
    user_id: uuid.UUID,
    payload: KnowledgeScoreUpsert,
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    return await service.upsert_knowledge_score(user_id, payload)


@router.get("/{user_id}/progress", response_model=list[KnowledgeScoreOut])
async def get_progress(
    user_id: uuid.UUID,
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    return await service.get_progress(user_id, limit)


# --- bookmarks ---

@router.post("/{user_id}/bookmarks", response_model=BookmarkOut, status_code=201)
async def add_bookmark(
    user_id: uuid.UUID,
    payload: BookmarkCreate,
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    return await service.add_bookmark(user_id, payload.topic_id)


@router.get("/{user_id}/bookmarks", response_model=list[BookmarkOut])
async def list_bookmarks(
    user_id: uuid.UUID,
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    return await service.list_bookmarks(user_id, limit)


@router.delete("/{user_id}/bookmarks/{topic_id}", status_code=204)
async def remove_bookmark(
    user_id: uuid.UUID,
    topic_id: str,
    current_user: User = Depends(require_self),
    service: UserService = Depends(get_user_service),
):
    removed = await service.remove_bookmark(user_id, topic_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Bookmark not found")

