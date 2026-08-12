from typing import Any, Optional

from pydantic import BaseModel, Field


class NodeCreate(BaseModel):
    label: str = Field(..., description="Node label, e.g. Document, Entity, Topic")
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary node properties. Must include a unique 'id' or one will be generated.",
    )


class NodeOut(BaseModel):
    id: str
    label: str
    properties: dict[str, Any]


class EdgeCreate(BaseModel):
    source_id: str
    target_id: str
    relationship_type: str = Field(..., description="e.g. LINKS_TO, MENTIONS, RELATED_TO")
    properties: dict[str, Any] = Field(default_factory=dict)


class EdgeOut(BaseModel):
    source_id: str
    target_id: str
    relationship_type: str
    properties: dict[str, Any]


class SearchResult(BaseModel):
    id: str
    label: str
    score: float
    properties: dict[str, Any]


class SearchResponse(BaseModel):
    query: str
    count: int
    results: list[SearchResult]


class NeighborsResponse(BaseModel):
    node_id: str
    depth: int
    nodes: list[NodeOut]
    edges: list[EdgeOut]


class TraversalResponse(BaseModel):
    """Generic response shape for BFS/DFS/Directed/Reverse/Relationship-Filtered/Combined."""
    method: str
    start_id: str
    count: int
    node_ids: list[str]


class ShortestPathResponse(BaseModel):
    source_id: str
    target_id: str
    found: bool
    path: list[str]
    length: int


class TopologicalSortResponse(BaseModel):
    relationship_type: str
    label: Optional[str] = None
    count: int
    order: list[str]
