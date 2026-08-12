from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_graph_algorithms_service
from app.models.schemas import ShortestPathResponse, TopologicalSortResponse, TraversalResponse
from app.services.graph_algorithms_service import GraphAlgorithmsService

router = APIRouter(prefix="/graph/algorithms", tags=["graph-algorithms"])


@router.get("/bfs/{node_id}", response_model=TraversalResponse)
async def bfs(
    node_id: str,
    max_depth: int = Query(3, ge=1, le=5),
    limit: int = Query(100, ge=1, le=500),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    node_ids = await service.bfs(node_id, max_depth, limit)
    return TraversalResponse(method="bfs", start_id=node_id, count=len(node_ids), node_ids=node_ids)


@router.get("/dfs/{node_id}", response_model=TraversalResponse)
async def dfs(
    node_id: str,
    max_depth: int = Query(3, ge=1, le=5),
    limit: int = Query(100, ge=1, le=500),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    node_ids = await service.dfs(node_id, max_depth, limit)
    return TraversalResponse(method="dfs", start_id=node_id, count=len(node_ids), node_ids=node_ids)


@router.get("/shortest-path", response_model=ShortestPathResponse)
async def shortest_path(
    source_id: str = Query(...),
    target_id: str = Query(...),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    path = await service.shortest_path(source_id, target_id)
    return ShortestPathResponse(
        source_id=source_id,
        target_id=target_id,
        found=bool(path),
        path=path,
        length=max(len(path) - 1, 0),
    )


@router.get("/directed/{node_id}", response_model=TraversalResponse)
async def directed(
    node_id: str,
    limit: int = Query(50, ge=1, le=200),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    node_ids = await service.directed_traversal(node_id, limit)
    return TraversalResponse(method="directed", start_id=node_id, count=len(node_ids), node_ids=node_ids)


@router.get("/reverse/{node_id}", response_model=TraversalResponse)
async def reverse(
    node_id: str,
    limit: int = Query(50, ge=1, le=200),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    node_ids = await service.reverse_traversal(node_id, limit)
    return TraversalResponse(method="reverse", start_id=node_id, count=len(node_ids), node_ids=node_ids)


@router.get("/relationship-filtered/{node_id}", response_model=TraversalResponse)
async def relationship_filtered(
    node_id: str,
    relationship_type: str = Query(..., description="e.g. MENTIONS, RELATED_TO"),
    limit: int = Query(50, ge=1, le=200),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    try:
        node_ids = await service.relationship_filtered(node_id, relationship_type, limit)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return TraversalResponse(
        method="relationship_filtered", start_id=node_id, count=len(node_ids), node_ids=node_ids
    )


@router.get("/combined/{node_id}", response_model=TraversalResponse)
async def combined(
    node_id: str,
    minimum_results: int = Query(5, ge=1, le=100),
    limit: int = Query(100, ge=1, le=500),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    node_ids = await service.combined_traversal(node_id, minimum_results, limit)
    return TraversalResponse(method="combined", start_id=node_id, count=len(node_ids), node_ids=node_ids)


@router.get("/topological-sort", response_model=TopologicalSortResponse)
async def topological_sort(
    relationship_type: str = Query(..., description="e.g. PREREQUISITE_OF, DEPENDS_ON"),
    label: str | None = Query(None, description="Optional: restrict to a single node label"),
    service: GraphAlgorithmsService = Depends(get_graph_algorithms_service),
):
    try:
        order = await service.topological_sort(relationship_type, label)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return TopologicalSortResponse(
        relationship_type=relationship_type, label=label, count=len(order), order=order
    )
