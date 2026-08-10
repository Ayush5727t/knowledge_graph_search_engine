import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.security import OAuth2PasswordBearer

from app.api.deps import get_search_service, get_user_service
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.models.schemas import SearchResponse
from app.services.search_service import SearchService
from app.services.user_service import UserService

settings = get_settings()
router = APIRouter(prefix="/search", tags=["search"])

# Separate scheme with auto_error=False: search stays usable without login,
# but if a valid token IS present, we log the query to that user's history.
_optional_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login", auto_error=False
)


@router.get("", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, description="Search query text"),
    limit: int | None = Query(None, ge=1, le=100),
    expand: bool = Query(False, description="Include directly-connected graph neighbors in results"),
    hops: int = Query(1, ge=1, le=2),
    token: Annotated[str | None, Depends(_optional_oauth2_scheme)] = None,
    service: SearchService = Depends(get_search_service),
    user_service: UserService = Depends(get_user_service),
):
    if expand:
        result = await service.graph_expanded_search(q, limit, hops)
    else:
        result = await service.fulltext_search(q, limit)

    if token:
        subject = decode_access_token(token)
        if subject:
            try:
                await user_service.log_search(uuid.UUID(subject), q)
            except ValueError:
                pass  # malformed subject in token — don't fail the search over it

    return result

