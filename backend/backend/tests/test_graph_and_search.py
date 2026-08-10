"""
Neo4j-backed routes (search, graph) can't hit a real Neo4j instance in
CI/this sandbox, so these tests override the service dependencies with
in-memory stubs. This still exercises real route logic — request
validation, status codes, response shaping — just not real Cypher.

If you have a Neo4j instance available (e.g. in CI via a service
container), point NEO4J_URI at it and write true integration tests
alongside these instead of/in addition to the stubs.
"""
import pytest

from app.api.deps import get_graph_service, get_search_service
from app.models.schemas import (
    EdgeCreate,
    EdgeOut,
    NeighborsResponse,
    NodeCreate,
    NodeOut,
    SearchResponse,
    SearchResult,
)

pytestmark = pytest.mark.asyncio


class StubGraphService:
    def __init__(self):
        self.nodes: dict[str, NodeOut] = {}

    async def create_node(self, payload: NodeCreate) -> NodeOut:
        node_id = payload.properties.get("id", "generated-id")
        node = NodeOut(id=node_id, label=payload.label, properties={**payload.properties, "id": node_id})
        self.nodes[node_id] = node
        return node

    async def get_node(self, node_id: str) -> NodeOut | None:
        return self.nodes.get(node_id)

    async def delete_node(self, node_id: str) -> bool:
        return self.nodes.pop(node_id, None) is not None

    async def create_edge(self, payload: EdgeCreate) -> EdgeOut:
        if payload.source_id not in self.nodes or payload.target_id not in self.nodes:
            raise ValueError("Source or target node not found")
        return EdgeOut(**payload.model_dump())

    async def get_neighbors(self, node_id: str, depth: int = 1, limit: int = 50) -> NeighborsResponse:
        return NeighborsResponse(node_id=node_id, depth=depth, nodes=[], edges=[])


class StubSearchService:
    async def fulltext_search(self, query: str, limit: int | None = None) -> SearchResponse:
        results = [SearchResult(id="doc-1", label="Document", score=1.0, properties={"title": query})]
        return SearchResponse(query=query, count=len(results), results=results)

    async def graph_expanded_search(self, query: str, limit: int | None = None, hops: int = 1) -> SearchResponse:
        base = await self.fulltext_search(query, limit)
        base.results.append(SearchResult(id="ent-1", label="Entity", score=0.0, properties={"name": "related"}))
        base.count = len(base.results)
        return base


@pytest.fixture
def graph_client(client):
    from app.main import app

    stub = StubGraphService()
    app.dependency_overrides[get_graph_service] = lambda: stub
    yield client
    app.dependency_overrides.pop(get_graph_service, None)


@pytest.fixture
def search_client(client):
    from app.main import app

    app.dependency_overrides[get_search_service] = lambda: StubSearchService()
    yield client
    app.dependency_overrides.pop(get_search_service, None)


async def test_create_and_get_node(graph_client):
    r = await graph_client.post(
        "/api/v1/graph/nodes", json={"label": "Document", "properties": {"id": "doc-1", "title": "Test"}}
    )
    assert r.status_code == 201
    assert r.json()["id"] == "doc-1"

    r = await graph_client.get("/api/v1/graph/nodes/doc-1")
    assert r.status_code == 200
    assert r.json()["label"] == "Document"


async def test_get_missing_node_404s(graph_client):
    r = await graph_client.get("/api/v1/graph/nodes/does-not-exist")
    assert r.status_code == 404


async def test_create_edge_requires_existing_nodes(graph_client):
    r = await graph_client.post(
        "/api/v1/graph/edges",
        json={"source_id": "missing-a", "target_id": "missing-b", "relationship_type": "RELATED_TO"},
    )
    assert r.status_code == 404


async def test_create_edge_between_existing_nodes(graph_client):
    await graph_client.post("/api/v1/graph/nodes", json={"label": "Document", "properties": {"id": "a"}})
    await graph_client.post("/api/v1/graph/nodes", json={"label": "Document", "properties": {"id": "b"}})
    r = await graph_client.post(
        "/api/v1/graph/edges", json={"source_id": "a", "target_id": "b", "relationship_type": "RELATED_TO"}
    )
    assert r.status_code == 201


async def test_search_basic(search_client):
    r = await search_client.get("/api/v1/search", params={"q": "graphs"})
    assert r.status_code == 200
    body = r.json()
    assert body["query"] == "graphs"
    assert body["count"] == 1


async def test_search_expand(search_client):
    r = await search_client.get("/api/v1/search", params={"q": "graphs", "expand": True})
    assert r.status_code == 200
    assert r.json()["count"] == 2


async def test_search_requires_query_param(search_client):
    r = await search_client.get("/api/v1/search")
    assert r.status_code == 422
