from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.routes import algorithms, auth, graph, health, search, users
from app.core.config import get_settings
from app.core.error_handlers import register_exception_handlers
from app.core.rate_limit import limiter
from app.db.bootstrap import run_bootstrap
from app.db.neo4j_driver import close_neo4j_connection, connect_to_neo4j
from app.db.postgres import close_postgres_connection, connect_to_postgres

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_neo4j()
    await run_bootstrap()
    await connect_to_postgres()
    yield
    await close_neo4j_connection()
    await close_postgres_connection()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(health.router, prefix=settings.API_V1_PREFIX)
app.include_router(search.router, prefix=settings.API_V1_PREFIX)
app.include_router(graph.router, prefix=settings.API_V1_PREFIX)
app.include_router(algorithms.router, prefix=settings.API_V1_PREFIX)
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(users.router, prefix=settings.API_V1_PREFIX)
