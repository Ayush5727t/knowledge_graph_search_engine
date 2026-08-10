"""
Graph CRUD operations. Keeps Cypher out of the API route layer.
"""
import uuid
from typing import Any

from neo4j import AsyncDriver

from app.core.config import get_settings
from app.models.schemas import EdgeCreate, EdgeOut, NodeCreate, NodeOut, NeighborsResponse

settings = get_settings()


class GraphService:
    def __init__(self, driver: AsyncDriver):
        self.driver = driver

    async def create_node(self, payload: NodeCreate) -> NodeOut:
        node_id = payload.properties.get("id") or str(uuid.uuid4())
        props = {**payload.properties, "id": node_id}

        query = f"""
        MERGE (n:{payload.label} {{id: $id}})
        SET n += $props
        RETURN n
        """
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=node_id, props=props)
            record = await result.single()
            node = record["n"]
            return NodeOut(id=node["id"], label=payload.label, properties=dict(node))

    async def get_node(self, node_id: str) -> NodeOut | None:
        query = "MATCH (n {id: $id}) RETURN n, labels(n) AS labels"
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=node_id)
            record = await result.single()
            if not record:
                return None
            node = record["n"]
            label = record["labels"][0] if record["labels"] else "Unknown"
            return NodeOut(id=node["id"], label=label, properties=dict(node))

    async def delete_node(self, node_id: str) -> bool:
        query = "MATCH (n {id: $id}) DETACH DELETE n RETURN count(n) AS deleted"
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=node_id)
            record = await result.single()
            return bool(record and record["deleted"] > 0)

    async def create_edge(self, payload: EdgeCreate) -> EdgeOut:
        # relationship_type is interpolated (not parameterized) since Cypher
        # doesn't support parameterized relationship types. It's constrained
        # to a safe identifier pattern to avoid injection.
        rel_type = _sanitize_identifier(payload.relationship_type)

        query = f"""
        MATCH (a {{id: $source_id}}), (b {{id: $target_id}})
        MERGE (a)-[r:{rel_type}]->(b)
        SET r += $props
        RETURN r
        """
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(
                query,
                source_id=payload.source_id,
                target_id=payload.target_id,
                props=payload.properties,
            )
            record = await result.single()
            if not record:
                raise ValueError("Source or target node not found")
            return EdgeOut(
                source_id=payload.source_id,
                target_id=payload.target_id,
                relationship_type=payload.relationship_type,
                properties=dict(record["r"]),
            )

    async def get_neighbors(self, node_id: str, depth: int = 1, limit: int = 50) -> NeighborsResponse:
        depth = max(1, min(depth, 3))  # guard against runaway traversals
        query = f"""
        MATCH (start {{id: $id}})
        CALL {{
            WITH start
            MATCH path = (start)-[*1..{depth}]-(neighbor)
            RETURN path
            LIMIT $limit
        }}
        WITH collect(path) AS paths
        UNWIND paths AS p
        WITH [n IN nodes(p) | n] AS ns, [r IN relationships(p) | r] AS rs
        RETURN ns, rs
        """
        nodes_by_id: dict[str, NodeOut] = {}
        edges: list[EdgeOut] = []

        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            result = await session.run(query, id=node_id, limit=limit)
            async for record in result:
                for n in record["ns"]:
                    n_id = n["id"]
                    if n_id not in nodes_by_id:
                        label = list(n.labels)[0] if n.labels else "Unknown"
                        nodes_by_id[n_id] = NodeOut(id=n_id, label=label, properties=dict(n))
                for r in record["rs"]:
                    edges.append(
                        EdgeOut(
                            source_id=r.start_node["id"],
                            target_id=r.end_node["id"],
                            relationship_type=r.type,
                            properties=dict(r),
                        )
                    )

        return NeighborsResponse(
            node_id=node_id,
            depth=depth,
            nodes=list(nodes_by_id.values()),
            edges=edges,
        )


def _sanitize_identifier(value: str) -> str:
    """Allow only alnum + underscore for use as a Cypher label/rel-type identifier."""
    cleaned = "".join(ch for ch in value if ch.isalnum() or ch == "_")
    if not cleaned:
        raise ValueError("Invalid relationship_type")
    return cleaned.upper()
