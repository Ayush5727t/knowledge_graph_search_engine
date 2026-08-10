"""
Search logic: Neo4j full-text index queries, with room to extend to
hybrid (fulltext + vector/embedding) search later.
"""
from neo4j import AsyncDriver

from app.core.config import get_settings
from app.models.schemas import SearchResponse, SearchResult

settings = get_settings()


class SearchService:
    def __init__(self, driver: AsyncDriver):
        self.driver = driver

    async def fulltext_search(self, query: str, limit: int | None = None) -> SearchResponse:
        limit = min(limit or settings.DEFAULT_SEARCH_LIMIT, settings.MAX_SEARCH_LIMIT)

        cypher = f"""
        CALL db.index.fulltext.queryNodes($index_name, $query) YIELD node, score
        RETURN node, labels(node) AS labels, score
        ORDER BY score DESC
        LIMIT $limit
        """
        results: list[SearchResult] = []
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(
                cypher,
                index_name=settings.FULLTEXT_INDEX_NAME,
                query=query,
                limit=limit,
            )
            async for record in result:
                node = record["node"]
                label = record["labels"][0] if record["labels"] else "Unknown"
                results.append(
                    SearchResult(
                        id=node["id"],
                        label=label,
                        score=record["score"],
                        properties=dict(node),
                    )
                )

        return SearchResponse(query=query, count=len(results), results=results)

    async def graph_expanded_search(self, query: str, limit: int | None = None, hops: int = 1) -> SearchResponse:
        """
        Full-text search seeded results, then pulls in directly connected
        neighbors to surface graph context around top hits. Useful for
        'search this AND what's related to it' style queries.
        """
        base = await self.fulltext_search(query, limit)
        if not base.results:
            return base

        seed_ids = [r.id for r in base.results]
        cypher = f"""
        MATCH (seed) WHERE seed.id IN $seed_ids
        MATCH (seed)-[*1..{max(1, min(hops, 2))}]-(neighbor)
        RETURN DISTINCT neighbor, labels(neighbor) AS labels
        LIMIT $limit
        """
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(cypher, seed_ids=seed_ids, limit=limit or settings.DEFAULT_SEARCH_LIMIT)
            existing_ids = {r.id for r in base.results}
            async for record in result:
                node = record["neighbor"]
                if node["id"] in existing_ids:
                    continue
                label = record["labels"][0] if record["labels"] else "Unknown"
                base.results.append(
                    SearchResult(id=node["id"], label=label, score=0.0, properties=dict(node))
                )
                existing_ids.add(node["id"])

        base.count = len(base.results)
        return base
