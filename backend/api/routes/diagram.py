"""
Diagram generation route.
GET /api/diagram/{repo_id}?focus=...&format=svg
"""
import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from services.graph.graph_store import graph_store
from services.llm.diagram_gen import generate_diagram

router = APIRouter(prefix="/api", tags=["diagram"])


@router.get("/diagram/{repo_id}")
async def get_diagram(
    repo_id: str,
    focus: Optional[str] = Query(None),
    format: str = Query("svg"),
):
    graph = graph_store.load(repo_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Repository not indexed yet.")

    if format not in ("svg", "png"):
        raise HTTPException(status_code=400, detail="Format must be 'svg' or 'png'.")

    try:
        data = await asyncio.to_thread(generate_diagram, graph, repo_id, focus, format)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Diagram generation failed: {exc}")

    if format == "svg":
        return Response(content=data, media_type="image/svg+xml")
    else:
        import base64
        return Response(content=base64.b64decode(data), media_type="image/png")
