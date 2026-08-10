"""
Bulk ingestion for pipeline output already in memory as Python objects.

Designed to be imported and called directly from your pipeline code —
no intermediate file format required. Uses batched UNWIND + MERGE so
loading tens/hundreds of thousands of records stays fast (a handful of
round trips instead of one query per record).

Typical usage from your own pipeline:

    import asyncio
    from app.db.neo4j_driver import connect_to_neo4j, close_neo4j_connection, get_driver
    from app.services.ingestion_service import IngestionService

    async def main():
        await connect_to_neo4j()
        ingestion = IngestionService(get_driver())

        nodes = [
            {"id": "doc-1", "label": "Document", "properties": {"title": "...", "content": "..."}},
            {"id": "ent-1", "label": "Entity", "properties": {"name": "Neo4j"}},
        ]
        edges = [
            {"source_id": "doc-1", "target_id": "ent-1", "relationship_type": "MENTIONS", "properties": {}},
        ]

        result = await ingestion.ingest_nodes(nodes)
        print(result)
        result = await ingestion.ingest_edges(edges)
        print(result)

        await close_neo4j_connection()

    asyncio.run(main())

Or, if your pipeline is itself synchronous, see `run_ingestion_sync()`
at the bottom of this file for a blocking wrapper.
"""
import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable

from neo4j import AsyncDriver

from app.core.config import get_settings
from app.services.graph_service import _sanitize_identifier

settings = get_settings()

DEFAULT_BATCH_SIZE = 1000


@dataclass
class IngestionResult:
    total_input: int = 0
    batches: int = 0
    written: int = 0
    skipped: list[dict[str, Any]] = field(default_factory=list)  # records missing required fields

    def __repr__(self) -> str:
        return (
            f"IngestionResult(total_input={self.total_input}, batches={self.batches}, "
            f"written={self.written}, skipped={len(self.skipped)})"
        )


class IngestionService:
    """
    Node record shape:
        {"id": str, "label": str, "properties": dict}
        - "id" is required (or a KeyError-safe fallback under properties["id"])
        - "label" determines the Neo4j label; records are grouped by label
          internally so mixed-label lists are fine to pass in together.

    Edge record shape:
        {"source_id": str, "target_id": str, "relationship_type": str, "properties": dict}
        - both endpoint nodes must already exist (ingest nodes first)
    """

    def __init__(self, driver: AsyncDriver, batch_size: int = DEFAULT_BATCH_SIZE):
        self.driver = driver
        self.batch_size = batch_size

    async def ingest_nodes(self, nodes: Iterable[dict[str, Any]]) -> IngestionResult:
        result = IngestionResult()
        by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for record in nodes:
            result.total_input += 1
            node_id = record.get("id") or record.get("properties", {}).get("id")
            label = record.get("label")
            if not node_id or not label:
                result.skipped.append(record)
                continue
            props = {**record.get("properties", {}), "id": node_id}
            by_label[label].append(props)

        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            for label, records in by_label.items():
                for batch in _chunk(records, self.batch_size):
                    query = f"""
                    UNWIND $batch AS row
                    MERGE (n:{_sanitize_identifier(label)} {{id: row.id}})
                    SET n += row
                    """
                    await session.run(query, batch=batch)
                    result.batches += 1
                    result.written += len(batch)

        return result

    async def ingest_edges(self, edges: Iterable[dict[str, Any]]) -> IngestionResult:
        result = IngestionResult()
        by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for record in edges:
            result.total_input += 1
            source_id = record.get("source_id")
            target_id = record.get("target_id")
            rel_type = record.get("relationship_type")
            if not source_id or not target_id or not rel_type:
                result.skipped.append(record)
                continue
            by_type[rel_type].append(
                {
                    "source_id": source_id,
                    "target_id": target_id,
                    "properties": record.get("properties", {}),
                }
            )

        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            for rel_type, records in by_type.items():
                safe_type = _sanitize_identifier(rel_type)
                for batch in _chunk(records, self.batch_size):
                    query = f"""
                    UNWIND $batch AS row
                    MATCH (a {{id: row.source_id}}), (b {{id: row.target_id}})
                    MERGE (a)-[r:{safe_type}]->(b)
                    SET r += row.properties
                    """
                    summary = await session.run(query, batch=batch)
                    await summary.consume()
                    result.batches += 1
                    result.written += len(batch)

        return result


def _chunk(items: list[Any], size: int) -> Iterable[list[Any]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def run_ingestion_sync(
    nodes: Iterable[dict[str, Any]] | None = None,
    edges: Iterable[dict[str, Any]] | None = None,
) -> tuple[IngestionResult | None, IngestionResult | None]:
    """
    Blocking convenience wrapper for synchronous pipelines that don't want
    to deal with asyncio directly. Opens its own driver connection and
    closes it when done — not for use inside an already-running event loop
    (e.g. don't call this from inside the FastAPI app itself).
    """
    from app.db.neo4j_driver import close_neo4j_connection, connect_to_neo4j, get_driver

    async def _run():
        await connect_to_neo4j()
        try:
            service = IngestionService(get_driver())
            node_result = await service.ingest_nodes(nodes) if nodes is not None else None
            edge_result = await service.ingest_edges(edges) if edges is not None else None
            return node_result, edge_result
        finally:
            await close_neo4j_connection()

    return asyncio.run(_run())
