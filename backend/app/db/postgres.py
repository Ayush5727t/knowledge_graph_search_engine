"""
Async SQLAlchemy engine/session setup for Postgres (users, search history,
knowledge scores, bookmarks). Mirrors the pattern used in neo4j_driver.py
so both stores are managed consistently through the app's lifespan.
"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    pass


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


async def connect_to_postgres() -> None:
    global _engine, _session_factory
    _engine = create_async_engine(settings.POSTGRES_URL, echo=settings.DEBUG, future=True)
    _session_factory = async_sessionmaker(_engine, expire_on_commit=False)

    # Schema is managed by Alembic (see migrations/), not created here.
    # Run `alembic upgrade head` before starting the app for the first time
    # or after pulling schema changes. See README's "Postgres migrations"
    # section for the full workflow.


async def close_postgres_connection() -> None:
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    if _session_factory is None:
        raise RuntimeError("Postgres session factory not initialized. Did app startup run?")
    return _session_factory


def get_engine() -> AsyncEngine:
    """Exposed mainly for test setup (e.g. Base.metadata.create_all against
    an ephemeral test DB) — production schema changes go through Alembic."""
    if _engine is None:
        raise RuntimeError("Postgres engine not initialized. Did app startup run?")
    return _engine


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    if _session_factory is None:
        raise RuntimeError("Postgres session factory not initialized. Did app startup run?")
    async with _session_factory() as session:
        yield session
