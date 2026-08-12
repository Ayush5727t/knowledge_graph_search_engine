"""
Phase 4: Graph Algorithms.

Adapts the traversal methods your team already researched and benchmarked
in GRAPH-DESIGN/phase3.ipynb into real, callable backend endpoints —
rewritten for our async Neo4j driver and `id`-based node matching (the
notebook version matched by a `name` property and used the synchronous
driver, since it was written for standalone research/evaluation, not to
run inside the API).

Kept as a separate service from graph_service.py on purpose: graph_service
is basic CRUD + generic neighbor traversal (used by day-to-day API
consumers), this file is the specific named algorithms from your Phase 4
plan (BFS, DFS, Shortest Path, Topological Sort, + the extra traversal
strategies your team's evaluation notebook found useful).
"""
from collections import deque

from neo4j import AsyncDriver

from app.core.config import get_settings
from app.services.graph_service import _sanitize_identifier

settings = get_settings()

DEFAULT_MAX_DEPTH = 3
DEFAULT_LIMIT = 100


class GraphAlgorithmsService:
    def __init__(self, driver: AsyncDriver):
        self.driver = driver

    # ------------------------------------------------------------------
    # BFS — level-by-level, one query per depth (not one query per node)
    # ------------------------------------------------------------------
    async def bfs(self, start_id: str, max_depth: int = DEFAULT_MAX_DEPTH, limit: int = DEFAULT_LIMIT) -> list[str]:
        max_depth = max(1, min(max_depth, 5))
        visited = {start_id}
        results: list[str] = []
        current_level = [start_id]

        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            for _ in range(max_depth):
                if not current_level:
                    break

                query = """
                MATCH (n)-[]-(m)
                WHERE n.id IN $ids
                RETURN DISTINCT m.id AS id
                """
                result = await session.run(query, ids=current_level)
                next_level: list[str] = []

                async for record in result:
                    neighbor = record["id"]
                    if neighbor in visited:
                        continue
                    visited.add(neighbor)
                    results.append(neighbor)
                    next_level.append(neighbor)
                    if len(results) >= limit:
                        return results[:limit]

                current_level = next_level

        return results

    # ------------------------------------------------------------------
    # DFS — iterative stack (not recursive — avoids Python recursion
    # limits on deep/dense graphs), one query per node visited
    # ------------------------------------------------------------------
    async def dfs(self, start_id: str, max_depth: int = DEFAULT_MAX_DEPTH, limit: int = DEFAULT_LIMIT) -> list[str]:
        max_depth = max(1, min(max_depth, 5))
        visited: set[str] = set()
        results: list[str] = []
        stack: list[tuple[str, int]] = [(start_id, 0)]

        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            while stack:
                current, depth = stack.pop()
                if current in visited:
                    continue
                visited.add(current)
                if depth >= max_depth:
                    continue

                query = "MATCH (n {id: $id})-[]-(m) RETURN DISTINCT m.id AS id"
                result = await session.run(query, id=current)
                neighbors = [record["id"] async for record in result]

                for neighbor in reversed(neighbors):
                    if neighbor not in visited:
                        results.append(neighbor)
                        if len(results) >= limit:
                            return results[:limit]
                        stack.append((neighbor, depth + 1))

        return results

    # ------------------------------------------------------------------
    # Shortest Path — Neo4j's built-in shortestPath()
    # ------------------------------------------------------------------
    async def shortest_path(self, source_id: str, target_id: str) -> list[str]:
        query = """
        MATCH p = shortestPath((a {id: $source_id})-[*]-(b {id: $target_id}))
        RETURN [node IN nodes(p) | node.id] AS path
        LIMIT 1
        """
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, source_id=source_id, target_id=target_id)
            record = await result.single()
            return record["path"] if record else []

    # ------------------------------------------------------------------
    # Directed — outgoing relationships only
    # ------------------------------------------------------------------
    async def directed_traversal(self, start_id: str, limit: int = 50) -> list[str]:
        query = "MATCH (n {id: $id})-[]->(m) RETURN DISTINCT m.id AS id LIMIT $limit"
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=start_id, limit=limit)
            return [record["id"] async for record in result]

    # ------------------------------------------------------------------
    # Reverse — incoming relationships only
    # ------------------------------------------------------------------
    async def reverse_traversal(self, start_id: str, limit: int = 50) -> list[str]:
        query = "MATCH (n {id: $id})<-[]-(m) RETURN DISTINCT m.id AS id LIMIT $limit"
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=start_id, limit=limit)
            return [record["id"] async for record in result]

    # ------------------------------------------------------------------
    # Relationship-Filtered — only follow one specific relationship type
    # ------------------------------------------------------------------
    async def relationship_filtered(self, start_id: str, relationship_type: str, limit: int = 50) -> list[str]:
        rel_type = _sanitize_identifier(relationship_type)
        query = f"""
        MATCH (n {{id: $id}})-[:{rel_type}]-(m)
        RETURN DISTINCT m.id AS id
        LIMIT $limit
        """
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=start_id, limit=limit)
            return [record["id"] async for record in result]

    # ------------------------------------------------------------------
    # Combined / Adaptive — start narrow (exact match), widen only if
    # there aren't enough results yet. Cheaper than always doing a full
    # 2-hop traversal when a 0-hop or 1-hop answer would've sufficed.
    # ------------------------------------------------------------------
    async def combined_traversal(self, start_id: str, minimum_results: int = 5, limit: int = 100) -> list[str]:
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            exists_query = "MATCH (n {id: $id}) RETURN n.id AS id LIMIT 1"
            result = await session.run(exists_query, id=start_id)
            record = await result.single()
            results: list[str] = [record["id"]] if record else []

        if len(results) < minimum_results:
            results.extend(await self.directed_traversal(start_id, limit=limit))

        if len(results) < minimum_results:
            hop2_query = """
            MATCH (n {id: $id})-[*1..2]-(m)
            RETURN DISTINCT m.id AS id
            LIMIT $limit
            """
            async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
                result = await session.run(hop2_query, id=start_id, limit=limit)
                results.extend([record["id"] async for record in result])

        # de-dupe while preserving order
        return list(dict.fromkeys(results))[:limit]

    # ------------------------------------------------------------------
    # Topological Sort — Kahn's algorithm. Not in the research notebook;
    # built fresh for this backend. Useful for e.g. ordering topics by
    # prerequisite relationships (DEPENDS_ON, PREREQUISITE_OF, etc.) so
    # a learning path can be generated in a valid dependency order.
    # ------------------------------------------------------------------
    async def topological_sort(self, relationship_type: str, label: str | None = None) -> list[str]:
        """
        Orders nodes such that for every edge (a)-[REL]->(b), `a` comes
        before `b` in the result. Requires the subgraph formed by
        `relationship_type` to be a DAG — raises ValueError if it
        contains a cycle (a real possibility in an auto-extracted
        knowledge graph, so this is a real failure mode to expect, not
        just a theoretical one).
        """
        rel_type = _sanitize_identifier(relationship_type)
        label_clause = f":{_sanitize_identifier(label)}" if label else ""

        query = f"""
        MATCH (a{label_clause})-[:{rel_type}]->(b{label_clause})
        RETURN a.id AS source, b.id AS target
        """
        edges: list[tuple[str, str]] = []
        node_ids: set[str] = set()

        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query)
            async for record in result:
                edges.append((record["source"], record["target"]))
                node_ids.add(record["source"])
                node_ids.add(record["target"])

        return kahn_topological_sort(node_ids, edges)


def kahn_topological_sort(node_ids: set[str], edges: list[tuple[str, str]]) -> list[str]:
    """
    Pure-Python Kahn's algorithm — separated from the Neo4j fetch above
    so the actual sorting logic can be unit-tested without a database
    connection (see tests/test_graph_algorithms.py).

    `edges` are (source, target) pairs meaning source -> target
    (source must come first in the output).
    """
    in_degree: dict[str, int] = {node_id: 0 for node_id in node_ids}
    adjacency: dict[str, list[str]] = {node_id: [] for node_id in node_ids}

    for source, target in edges:
        adjacency[source].append(target)
        in_degree[target] += 1

    queue: deque[str] = deque(sorted(n for n, deg in in_degree.items() if deg == 0))
    order: list[str] = []

    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbor in sorted(adjacency[node]):
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    if len(order) != len(node_ids):
        raise ValueError(
            "Graph contains a cycle — topological sort is undefined for "
            f"the '{'/'.join(sorted(node_ids))[:80]}...' subgraph. "
            "This can happen in auto-extracted knowledge graphs; consider "
            "cycle detection/cleanup in your graph construction pipeline."
        )

    return order
