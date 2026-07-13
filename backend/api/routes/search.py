"""
Semantic search route.
GET /api/search?repo_id=...&query=...&top_k=10
"""
from fastapi import APIRouter, HTTPException, Query

from models.schemas import SearchResponse
from services.vector.vector_store import search
from services.graph.graph_store import graph_store

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=SearchResponse)
async def semantic_search(
    repo_id: str = Query(...),
    query: str = Query(...),
    top_k: int = Query(10, ge=1, le=50),
):
    if not graph_store.has(repo_id):
        raise HTTPException(status_code=404, detail="Repository not indexed yet.")

    try:
        results = search(repo_id, query, top_k=top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Search failed: {exc}")

    return SearchResponse(repo_id=repo_id, query=query, results=results)
