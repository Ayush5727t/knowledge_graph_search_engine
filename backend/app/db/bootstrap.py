"""
Idempotent schema bootstrap: uniqueness constraints + a full-text search index.

Run manually:
    python -m app.db.bootstrap

Or it's called automatically on app startup (see app/main.py).
"""
import asyncio

from app.core.config import get_settings
from app.db.neo4j_driver import connect_to_neo4j, close_neo4j_connection, get_driver

settings = get_settings()

# Add/remove node labels here as your graph schema grows.
INDEXED_LABELS = ["Document", "Entity", "Topic"]
INDEXED_PROPERTIES = ["title", "name", "content", "description"]


async def run_bootstrap() -> None:
    driver = get_driver()
    async with driver.session(database=settings.NEO4J_DATABASE) as session:
        # Uniqueness constraint on id per label (idempotent: IF NOT EXISTS)
        for label in INDEXED_LABELS:
            await session.run(
                f"""
                CREATE CONSTRAINT {label.lower()}_id_unique IF NOT EXISTS
                FOR (n:{label}) REQUIRE n.id IS UNIQUE
                """
            )

        # Full-text index across labels/properties for search
        labels_str = "|".join(INDEXED_LABELS)
        props_str = ", ".join(f"n.{p}" for p in INDEXED_PROPERTIES)
        await session.run(
            f"""
            CREATE FULLTEXT INDEX {settings.FULLTEXT_INDEX_NAME} IF NOT EXISTS
            FOR (n:{labels_str}) ON EACH [{props_str}]
            """
        )
    print("Bootstrap complete: constraints + fulltext index ensured.")


async def _main() -> None:
    await connect_to_neo4j()
    try:
        await run_bootstrap()
    finally:
        await close_neo4j_connection()


if __name__ == "__main__":
    asyncio.run(_main())
