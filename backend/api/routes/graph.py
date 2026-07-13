"""
Graph API routes.
GET /api/graph/{repo_id}          — full graph as JSON
GET /api/graph/{repo_id}/dead-code — detect unused functions
"""
from fastapi import APIRouter, HTTPException

from models.schemas import GraphResponse, GraphNode, GraphEdge, DeadCodeResponse
from models.graph_types import NodeType, EdgeRelation
from services.graph.graph_store import graph_store
from services.graph.dead_code import find_dead_code

router = APIRouter(prefix="/api", tags=["graph"])


@router.get("/graph/{repo_id}", response_model=GraphResponse)
async def get_graph(repo_id: str):
    graph = graph_store.load(repo_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found. Has the repo been parsed?")

    nodes = []
    for node_id, data in graph.nodes(data=True):
        nodes.append(GraphNode(
            id=node_id,
            type=str(data.get("type", NodeType.FUNCTION)),
            name=data.get("name", ""),
            file=data.get("file"),
            language=data.get("language"),
            line_start=data.get("line_start"),
            line_end=data.get("line_end"),
            metadata={k: v for k, v in data.items()
                       if k not in ("type", "name", "file", "language", "line_start", "line_end", "code")},
        ))

    edges = []
    for u, v, data in graph.edges(data=True):
        edges.append(GraphEdge(
            source=u,
            target=v,
            relation=str(data.get("relation", EdgeRelation.CALLS)),
        ))

    stats = {
        "total_nodes": graph.number_of_nodes(),
        "total_edges": graph.number_of_edges(),
        "functions": sum(1 for _, d in graph.nodes(data=True) if d.get("type") == NodeType.FUNCTION),
        "classes": sum(1 for _, d in graph.nodes(data=True) if d.get("type") == NodeType.CLASS),
        "files": sum(1 for _, d in graph.nodes(data=True) if d.get("type") == NodeType.FILE),
    }

    return GraphResponse(repo_id=repo_id, nodes=nodes, edges=edges, stats=stats)


@router.get("/graph/{repo_id}/dead-code", response_model=DeadCodeResponse)
async def get_dead_code(repo_id: str):
    graph = graph_store.load(repo_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found.")

    dead = find_dead_code(graph)
    return DeadCodeResponse(repo_id=repo_id, dead_nodes=dead, total=len(dead))
