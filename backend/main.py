"""
AI Codebase Understanding Engine — FastAPI Backend
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from api.routes import repo, graph, query, search, diagram
from utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure storage directories exist
    for path in [
        settings.repo_storage_path,
        settings.chroma_persist_path,
        settings.diagram_output_path,
    ]:
        Path(path).mkdir(parents=True, exist_ok=True)
        logger.info(f"Storage dir ready: {path}")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="AI Codebase Understanding Engine",
    description="Upload a Git repo and ask natural language questions about your codebase.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(repo.router)
app.include_router(graph.router)
app.include_router(query.router)
app.include_router(search.router)
app.include_router(diagram.router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
