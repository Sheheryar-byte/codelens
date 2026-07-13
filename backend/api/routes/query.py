"""
Query route — POST /api/query
Streams SSE events: { type: "sources" }, { type: "token" }, { type: "done" }
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from models.schemas import QueryRequest
from services.llm.orchestrator import stream_query
from services.graph.graph_store import graph_store

router = APIRouter(prefix="/api", tags=["query"])


@router.post("/query")
async def query_codebase(request: QueryRequest):
    if not graph_store.has(request.repo_id):
        raise HTTPException(status_code=404, detail="Repository not indexed yet.")

    return StreamingResponse(
        stream_query(request.repo_id, request.question, request.mode),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
