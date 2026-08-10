"""
Manages the Neo4j async driver as a singleton, wired into FastAPI's lifespan.
"""
from neo4j import AsyncDriver, AsyncGraphDatabase

from app.core.config import get_settings

settings = get_settings()

_driver: AsyncDriver | None = None


async def connect_to_neo4j() -> None:
    global _driver
    _driver = AsyncGraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )
    await _driver.verify_connectivity()


async def close_neo4j_connection() -> None:
    global _driver
    if _driver is not None:
        await _driver.close()
        _driver = None


def get_driver() -> AsyncDriver:
    if _driver is None:
        raise RuntimeError(
            "Neo4j driver not initialized. Did the app startup lifespan run?"
        )
    return _driver
