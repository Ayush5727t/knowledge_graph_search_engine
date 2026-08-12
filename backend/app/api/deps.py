from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.neo4j_driver import get_driver
from app.db.postgres import get_session
from app.models.orm import User
from app.services.graph_algorithms_service import GraphAlgorithmsService
from app.services.graph_service import GraphService
from app.services.search_service import SearchService
from app.services.user_service import UserService

settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")


def get_graph_service() -> GraphService:
    return GraphService(get_driver())


def get_graph_algorithms_service() -> GraphAlgorithmsService:
    return GraphAlgorithmsService(get_driver())


def get_search_service() -> SearchService:
    return SearchService(get_driver())


def get_user_service(session: Annotated[AsyncSession, Depends(get_session)]) -> UserService:
    return UserService(session)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    service: Annotated[UserService, Depends(get_user_service)],
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    subject = decode_access_token(token)
    if subject is None:
        raise credentials_error
    try:
        user_id = UUID(subject)
    except ValueError:
        raise credentials_error
    user = await service.get_user(user_id)
    if user is None:
        raise credentials_error
    return user


def require_self(user_id: UUID, current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Use as a route dependency to ensure the token owner matches the {user_id} in the path.
    Parameter name must be `user_id` to match the path parameter FastAPI injects it from."""
    if current_user.id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this user")
    return current_user
