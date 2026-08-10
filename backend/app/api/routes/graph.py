from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_graph_service
from app.models.schemas import EdgeCreate, EdgeOut, NeighborsResponse, NodeCreate, NodeOut
from app.services.graph_service import GraphService

router = APIRouter(prefix="/graph", tags=["graph"])


@router.post("/nodes", response_model=NodeOut, status_code=201)
async def create_node(payload: NodeCreate, service: GraphService = Depends(get_graph_service)):
    return await service.create_node(payload)


@router.get("/nodes/{node_id}", response_model=NodeOut)
async def get_node(node_id: str, service: GraphService = Depends(get_graph_service)):
    node = await service.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return node


@router.delete("/nodes/{node_id}", status_code=204)
async def delete_node(node_id: str, service: GraphService = Depends(get_graph_service)):
    deleted = await service.delete_node(node_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Node not found")


@router.post("/edges", response_model=EdgeOut, status_code=201)
async def create_edge(payload: EdgeCreate, service: GraphService = Depends(get_graph_service)):
    try:
        return await service.create_edge(payload)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/nodes/{node_id}/neighbors", response_model=NeighborsResponse)
async def get_neighbors(
    node_id: str,
    depth: int = Query(1, ge=1, le=3),
    limit: int = Query(50, ge=1, le=200),
    service: GraphService = Depends(get_graph_service),
):
    return await service.get_neighbors(node_id, depth, limit)
