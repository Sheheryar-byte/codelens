"""
Repository ingestion routes.
POST /upload-repo  — accept GitHub URL or ZIP file, trigger async indexing
GET  /parse-status — poll task progress
GET  /repos        — list indexed repos
DELETE /repos/{repo_id} — remove repo data
"""
import asyncio
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from models.schemas import ParseStatusResponse, RepoUploadResponse
from services.ingestion.git_cloner import clone_repo
from services.ingestion.zip_handler import extract_zip
from services.ingestion.file_indexer import index_repo
from services.parsing.ast_parser import parse_file
from services.graph.graph_builder import build_graph
from services.graph.graph_store import graph_store
from services.vector.chunker import chunk_parsed_files
from services.vector.vector_store import index_chunks
from utils.task_store import task_store, TaskStatus
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["repository"])


async def _run_pipeline(repo_id: str, repo_path: Path, task_id: str):
    """
    Full ingestion → parse → graph → vector pipeline, run in background.
    """
    try:
        # Step 1: Index files
        task_store.update(task_id, status=TaskStatus.RUNNING, progress=10, message="Indexing files...")
        indexed_files = await asyncio.to_thread(index_repo, repo_path)

        if not indexed_files:
            task_store.update(task_id, status=TaskStatus.FAILED, message="No supported source files found.", error="Empty repo")
            return

        # Step 2: Parse ASTs
        task_store.update(task_id, progress=25, message=f"Parsing {len(indexed_files)} files...")
        parsed_files = []
        for idx_file in indexed_files:
            source = await asyncio.to_thread(idx_file.read)
            pf = await asyncio.to_thread(parse_file, idx_file.relative_path, idx_file.language, source)
            parsed_files.append(pf)

        # Step 3: Build graph
        task_store.update(task_id, progress=55, message="Building dependency graph...")
        graph = await asyncio.to_thread(build_graph, parsed_files)
        graph_store.save(repo_id, graph)

        # Step 4: Chunk + embed + index
        task_store.update(task_id, progress=70, message="Generating embeddings...")
        chunks = chunk_parsed_files(repo_id, parsed_files)
        if chunks:
            await asyncio.to_thread(index_chunks, repo_id, chunks)

        task_store.update(
            task_id,
            status=TaskStatus.DONE,
            progress=100,
            message=f"Done — {graph.number_of_nodes()} nodes, {len(chunks)} chunks indexed.",
        )
        logger.info(f"Pipeline complete for repo {repo_id}")

    except Exception as exc:
        logger.exception(f"Pipeline failed for repo {repo_id}: {exc}")
        task_store.update(task_id, status=TaskStatus.FAILED, message="Pipeline error.", error=str(exc))


@router.post("/upload-repo", response_model=RepoUploadResponse)
async def upload_repo(
    background_tasks: BackgroundTasks,
    github_url: Optional[str] = Form(None),
    github_token: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    """
    Ingest a GitHub repository (public or private) or a ZIP upload.
    Returns a task_id to poll for progress.
    """
    if not github_url and not file:
        raise HTTPException(status_code=400, detail="Provide either github_url or a ZIP file.")

    if github_url:
        try:
            repo_id, repo_path = await asyncio.to_thread(clone_repo, github_url, github_token)
        except RuntimeError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
    else:
        zip_bytes = await file.read()
        repo_id, repo_path = await asyncio.to_thread(extract_zip, zip_bytes)

    task = task_store.create(repo_id)
    background_tasks.add_task(_run_pipeline, repo_id, repo_path, task.task_id)

    return RepoUploadResponse(
        repo_id=repo_id,
        task_id=task.task_id,
        message="Repository ingestion started.",
    )


@router.get("/parse-status/{task_id}", response_model=ParseStatusResponse)
async def parse_status(task_id: str):
    task = task_store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return ParseStatusResponse(**task.to_dict())
