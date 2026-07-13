"""
Pydantic schemas for all API request and response bodies.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ── Ingestion ──────────────────────────────────────────────────────────────

class RepoUploadRequest(BaseModel):
    github_url: Optional[str] = Field(None, description="Public or private GitHub repo URL")
    github_token: Optional[str] = Field(None, description="GitHub PAT for private repos")

    model_config = {"json_schema_extra": {"examples": [
        {"github_url": "https://github.com/owner/repo", "github_token": "ghp_..."}
    ]}}


class RepoUploadResponse(BaseModel):
    repo_id: str
    task_id: str
    message: str


class ParseStatusResponse(BaseModel):
    task_id: str
    repo_id: str
    status: str
    progress: int
    message: str
    error: Optional[str] = None


# ── Graph ──────────────────────────────────────────────────────────────────

class GraphNode(BaseModel):
    id: str
    type: str          # function | class | file | module
    name: str
    file: Optional[str] = None
    language: Optional[str] = None
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    metadata: Dict[str, Any] = {}


class GraphEdge(BaseModel):
    source: str
    target: str
    relation: str      # CALLS | IMPORTS | CONTAINS | DEPENDS_ON


class GraphResponse(BaseModel):
    repo_id: str
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    stats: Dict[str, int]


# ── Search ─────────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    repo_id: str
    query: str
    top_k: int = Field(10, ge=1, le=50)


class SearchResult(BaseModel):
    chunk_id: str
    score: float
    file: str
    name: str
    language: str
    line_start: int
    line_end: int
    code: str


class SearchResponse(BaseModel):
    repo_id: str
    query: str
    results: List[SearchResult]


# ── Query (LLM) ────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    repo_id: str
    question: str
    mode: str = Field("hybrid", description="hybrid | graph | vector")

    model_config = {"json_schema_extra": {"examples": [
        {"repo_id": "abc123", "question": "How does authentication work?", "mode": "hybrid"}
    ]}}


class QuerySource(BaseModel):
    file: str
    name: str
    line_start: int
    line_end: int
    relevance: float


class QueryResponse(BaseModel):
    """Used only for non-streaming fallback."""
    answer: str
    sources: List[QuerySource]
    diagram: Optional[str] = None   # Mermaid/Graphviz SVG string
    trace: Optional[List[str]] = None


# ── Diagram ────────────────────────────────────────────────────────────────

class DiagramRequest(BaseModel):
    repo_id: str
    focus: Optional[str] = Field(None, description="Optional function/class name to focus on")
    format: str = Field("svg", description="svg | png")


class DiagramResponse(BaseModel):
    repo_id: str
    format: str
    data: str   # base64-encoded SVG/PNG or raw SVG string


# ── Dead Code ──────────────────────────────────────────────────────────────

class DeadCodeItem(BaseModel):
    node_id: str
    name: str
    file: str
    line_start: int
    type: str


class DeadCodeResponse(BaseModel):
    repo_id: str
    dead_nodes: List[DeadCodeItem]
    total: int
