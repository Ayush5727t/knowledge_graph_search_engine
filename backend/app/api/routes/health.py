from fastapi import APIRouter
from neo4j.exceptions import ServiceUnavailable
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.neo4j_driver import get_driver
from app.db.postgres import get_session_factory

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """Liveness check — process is up. Doesn't verify dependencies."""
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness_check():
    """
    Readiness check — actually verifies Neo4j and Postgres are reachable.
    Use this one for deploy health checks / demo sanity checks, not /health.
    """
    checks = {"neo4j": "unknown", "postgres": "unknown"}
    healthy = True

    try:
        driver = get_driver()
        await driver.verify_connectivity()
        checks["neo4j"] = "ok"
    except (ServiceUnavailable, RuntimeError) as e:
        checks["neo4j"] = f"error: {e}"
        healthy = False

    try:
        session_factory = get_session_factory()
        async with session_factory() as session:
            await session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except (SQLAlchemyError, RuntimeError) as e:
        checks["postgres"] = f"error: {e}"
        healthy = False

    return {"status": "ok" if healthy else "degraded", "checks": checks}

