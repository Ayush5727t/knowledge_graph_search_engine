"""
Centralized app configuration, loaded from environment variables / .env
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Graph Search Engine"
    ENV: str = "development"
    # Defaults to False on purpose: FastAPI's debug mode renders full HTML
    # stack traces to the CLIENT on any unhandled exception. Defaulting to
    # True would mean anyone who forgets to set DEBUG=false in production
    # leaks internals (file paths, code, possibly env values in locals) to
    # whoever triggers a bug. Opt into True explicitly for local dev only
    # (see .env.example).
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "changeme"
    NEO4J_DATABASE: str = "neo4j"

    # Postgres (users, search history, knowledge scores, bookmarks)
    POSTGRES_URL: str = "postgresql+asyncpg://postgres:changeme@localhost:5432/graph_search"

    # Auth (JWT)
    SECRET_KEY: str = "changeme-generate-a-real-random-secret-for-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h

    # Search
    FULLTEXT_INDEX_NAME: str = "nodeSearchIndex"
    DEFAULT_SEARCH_LIMIT: int = 20
    MAX_SEARCH_LIMIT: int = 100

    # CORS
    ALLOWED_ORIGINS: list[str] = ["*"]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
