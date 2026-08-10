"""
Example: calling IngestionService directly from your own pipeline code.

Run standalone for a quick test against your local Neo4j:
    python -m scripts.example_ingest

In your real pipeline, skip this file entirely and just do:

    from app.services.ingestion_service import IngestionService
    from app.db.neo4j_driver import get_driver
    ...
    ingestion = IngestionService(get_driver())
    await ingestion.ingest_nodes(your_node_records)
    await ingestion.ingest_edges(your_edge_records)

as part of whatever async context your app/pipeline already runs in.
"""
import asyncio

from app.db.neo4j_driver import close_neo4j_connection, connect_to_neo4j, get_driver
from app.db.bootstrap import run_bootstrap
from app.services.ingestion_service import IngestionService


async def main():
    await connect_to_neo4j()
    await run_bootstrap()  # ensures constraints/index exist; safe to call repeatedly

    ingestion = IngestionService(get_driver())

    # --- Replace this block with your pipeline's actual output ---
    nodes = [
        {"id": "doc-1", "label": "Document", "properties": {"title": "Intro to Graph Search", "content": "..."}},
        {"id": "doc-2", "label": "Document", "properties": {"title": "Neo4j Basics", "content": "..."}},
        {"id": "ent-neo4j", "label": "Entity", "properties": {"name": "Neo4j"}},
        {"id": "ent-search", "label": "Entity", "properties": {"name": "Search Engines"}},
    ]
    edges = [
        {"source_id": "doc-1", "target_id": "ent-search", "relationship_type": "MENTIONS", "properties": {}},
        {"source_id": "doc-2", "target_id": "ent-neo4j", "relationship_type": "MENTIONS", "properties": {}},
        {"source_id": "doc-1", "target_id": "doc-2", "relationship_type": "RELATED_TO", "properties": {"weight": 0.8}},
    ]
    # ---------------------------------------------------------------

    node_result = await ingestion.ingest_nodes(nodes)
    print("Nodes:", node_result)

    edge_result = await ingestion.ingest_edges(edges)
    print("Edges:", edge_result)

    if node_result.skipped:
        print("Skipped node records (missing id/label):", node_result.skipped)
    if edge_result.skipped:
        print("Skipped edge records (missing source/target/type):", edge_result.skipped)

    await close_neo4j_connection()


if __name__ == "__main__":
    asyncio.run(main())
