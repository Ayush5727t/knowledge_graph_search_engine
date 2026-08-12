"""
Centralized exception handlers so DB/driver errors return clean JSON
instead of a raw 500 with an internal stack trace. Registered in
app/main.py via register_exception_handlers(app).
"""
import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from neo4j.exceptions import ClientError, Neo4jError, ServiceUnavailable
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

logger = logging.getLogger("app.errors")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ServiceUnavailable)
    async def neo4j_unavailable_handler(request: Request, exc: ServiceUnavailable):
        logger.error("Neo4j unavailable: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Graph database is unavailable. Please try again shortly."},
        )

    @app.exception_handler(ClientError)
    async def neo4j_client_error_handler(request: Request, exc: ClientError):
        # Bad Cypher, constraint violations, etc. — client-caused, so 400 not 500.
        logger.warning("Neo4j client error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "Invalid graph query or constraint violation."},
        )

    @app.exception_handler(Neo4jError)
    async def neo4j_generic_error_handler(request: Request, exc: Neo4jError):
        logger.error("Neo4j error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={"detail": "An unexpected graph database error occurred."},
        )

    @app.exception_handler(IntegrityError)
    async def db_integrity_error_handler(request: Request, exc: IntegrityError):
        # e.g. unique constraint violations that slipped past app-level checks
        logger.warning("Postgres integrity error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "A record with conflicting unique data already exists."},
        )

    @app.exception_handler(SQLAlchemyError)
    async def db_error_handler(request: Request, exc: SQLAlchemyError):
        logger.error("Postgres error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Database is unavailable. Please try again shortly."},
        )

    @app.exception_handler(Exception)
    async def catch_all_handler(request: Request, exc: Exception):
        # Safety net for anything not explicitly handled above (e.g. a
        # RuntimeError from a service not being initialized, a bug in new
        # code, a library raising something we haven't seen yet). Without
        # this, FastAPI's default behavior on an unhandled exception is
        # controlled by the DEBUG flag — and if DEBUG is ever accidentally
        # True in production, that means a full stack trace gets rendered
        # to whoever triggered the bug. This handler always returns a
        # generic message regardless of DEBUG, while still logging the
        # real exception server-side (with traceback) so it's debuggable.
        logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected error occurred."},
        )
