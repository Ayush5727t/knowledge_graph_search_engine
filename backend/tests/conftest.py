"""
Shared fixtures.

- Postgres-backed routes (auth, users) run against a real (SQLite) async
  DB via connect_to_postgres, so their actual logic is exercised.
- Neo4j-backed routes (search, graph) can't spin up a real Neo4j instance
  in CI, so those tests use dependency_overrides with a stub GraphService/
  SearchService instead — see test_graph.py / test_search.py.
"""
import asyncio
import os

os.environ.setdefault("POSTGRES_URL", "sqlite+aiosqlite:///./test_ci.db")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

import app.core.config as config

config.get_settings.cache_clear()


@pytest_asyncio.fixture
async def client():
    from app.core.rate_limit import limiter
    from app.db.postgres import close_postgres_connection, connect_to_postgres, get_engine
    from app.main import app
    from app.models.orm import Base

    # Rate limiter storage is process-global (in-memory by default — see
    # app/core/rate_limit.py), so without this, request counts would leak
    # across tests within the same run and cause unrelated tests to fail
    # with 429s once earlier tests exhaust the auth endpoints' limits.
    limiter.reset()

    await connect_to_postgres()

    # Tests use create_all against an ephemeral SQLite DB for speed —
    # production schema changes go through Alembic (see migrations/),
    # this is test-only setup, not a replacement for that.
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await close_postgres_connection()

    # Clean up the SQLite file between test modules so state doesn't leak.
    db_path = "./test_ci.db"
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest_asyncio.fixture
async def authed_client(client):
    """Registers a fresh user and returns (client, user_id, headers)."""
    r = await client.post(
        "/api/v1/auth/register",
        json={"name": "Test User", "email": "test@example.com", "password": "testpass123"},
    )
    assert r.status_code == 201, r.text
    user_id = r.json()["id"]

    r = await client.post(
        "/api/v1/auth/login", data={"username": "test@example.com", "password": "testpass123"}
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]

    return client, user_id, {"Authorization": f"Bearer {token}"}
