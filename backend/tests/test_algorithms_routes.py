"""
Route-level tests for the Phase 4 algorithm endpoints. A live Neo4j
instance isn't available in this environment, so these use a stub
GraphAlgorithmsService via dependency_overrides — this still exercises
real route logic (validation, status codes, response shaping), just not
real Cypher execution. Kahn's algorithm itself (topological sort's core
logic) IS tested against real inputs — see test_graph_algorithms.py.
"""
import pytest

from app.api.deps import get_graph_algorithms_service

pytestmark = pytest.mark.asyncio


class StubAlgorithmsService:
    async def bfs(self, start_id, max_depth=3, limit=100):
        return ["b", "c", "d"][:limit]

    async def dfs(self, start_id, max_depth=3, limit=100):
        return ["e", "f"][:limit]

    async def shortest_path(self, source_id, target_id):
        if source_id == "no-path":
            return []
        return [source_id, "middle", target_id]

    async def directed_traversal(self, start_id, limit=50):
        return ["out-1", "out-2"][:limit]

    async def reverse_traversal(self, start_id, limit=50):
        return ["in-1"][:limit]

    async def relationship_filtered(self, start_id, relationship_type, limit=50):
        if not relationship_type.replace("_", "").isalnum():
            raise ValueError("Invalid relationship_type")
        return ["filtered-1"][:limit]

    async def combined_traversal(self, start_id, minimum_results=5, limit=100):
        return [start_id, "combined-1"][:limit]

    async def topological_sort(self, relationship_type, label=None):
        if relationship_type == "CYCLIC":
            raise ValueError("Graph contains a cycle")
        return ["topic-1", "topic-2", "topic-3"]


@pytest.fixture
def algo_client(client):
    from app.main import app

    app.dependency_overrides[get_graph_algorithms_service] = lambda: StubAlgorithmsService()
    yield client
    app.dependency_overrides.pop(get_graph_algorithms_service, None)


async def test_bfs(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/bfs/start-node")
    assert r.status_code == 200
    body = r.json()
    assert body["method"] == "bfs"
    assert body["count"] == 3


async def test_bfs_depth_validated(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/bfs/start-node", params={"max_depth": 10})
    assert r.status_code == 422  # exceeds le=5


async def test_dfs(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/dfs/start-node")
    assert r.status_code == 200
    assert r.json()["method"] == "dfs"


async def test_shortest_path_found(algo_client):
    r = await algo_client.get(
        "/api/v1/graph/algorithms/shortest-path", params={"source_id": "a", "target_id": "z"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["found"] is True
    assert body["path"] == ["a", "middle", "z"]
    assert body["length"] == 2


async def test_shortest_path_not_found(algo_client):
    r = await algo_client.get(
        "/api/v1/graph/algorithms/shortest-path", params={"source_id": "no-path", "target_id": "z"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["found"] is False
    assert body["path"] == []


async def test_directed(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/directed/start-node")
    assert r.status_code == 200
    assert r.json()["node_ids"] == ["out-1", "out-2"]


async def test_reverse(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/reverse/start-node")
    assert r.status_code == 200
    assert r.json()["node_ids"] == ["in-1"]


async def test_relationship_filtered(algo_client):
    r = await algo_client.get(
        "/api/v1/graph/algorithms/relationship-filtered/start-node",
        params={"relationship_type": "MENTIONS"},
    )
    assert r.status_code == 200
    assert r.json()["node_ids"] == ["filtered-1"]


async def test_relationship_filtered_requires_param(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/relationship-filtered/start-node")
    assert r.status_code == 422  # relationship_type is required


async def test_combined(algo_client):
    r = await algo_client.get("/api/v1/graph/algorithms/combined/start-node")
    assert r.status_code == 200
    assert "start-node" in r.json()["node_ids"]


async def test_topological_sort(algo_client):
    r = await algo_client.get(
        "/api/v1/graph/algorithms/topological-sort", params={"relationship_type": "PREREQUISITE_OF"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["order"] == ["topic-1", "topic-2", "topic-3"]
    assert body["count"] == 3


async def test_topological_sort_cycle_returns_409(algo_client):
    r = await algo_client.get(
        "/api/v1/graph/algorithms/topological-sort", params={"relationship_type": "CYCLIC"}
    )
    assert r.status_code == 409
