"""
ChromaDB vector store wrapper.
One ChromaDB collection per repository (keyed by repo_id).
"""
from __future__ import annotations
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from config import settings as app_settings
from services.vector.chunker import CodeChunk
from services.vector.embedder import embed_texts
from models.schemas import SearchResult
from utils.logger import get_logger

logger = get_logger(__name__)

_chroma_client: chromadb.Client | None = None


def _get_client() -> chromadb.Client:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=app_settings.chroma_persist_path,
        )
    return _chroma_client


def _collection_name(repo_id: str) -> str:
    # ChromaDB collection names must be alphanumeric + dashes/underscores
    return f"repo_{repo_id.replace('-', '_')}"


def index_chunks(repo_id: str, chunks: List[CodeChunk]):
    """
    Embed and index a list of CodeChunks into a ChromaDB collection.
    Creates or replaces the collection for the given repo.
    """
    client = _get_client()
    col_name = _collection_name(repo_id)

    # Drop existing collection for this repo (re-index)
    try:
        client.delete_collection(col_name)
    except Exception:
        pass

    collection = client.create_collection(col_name)

    # Prepare data
    texts = [c.to_embed_text() for c in chunks]
    embeddings = embed_texts(texts)
    ids = [c.chunk_id for c in chunks]
    metadatas = [c.to_metadata() for c in chunks]
    documents = [c.code[:2000] for c in chunks]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        metadatas=metadatas,
        documents=documents,
    )
    logger.info(f"Indexed {len(chunks)} chunks for repo {repo_id}")


def search(repo_id: str, query: str, top_k: int = 10) -> List[SearchResult]:
    """
    Semantic search over the repo's vector collection.
    """
    client = _get_client()
    col_name = _collection_name(repo_id)
    collection = client.get_collection(col_name)

    query_embedding = embed_texts([query])[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    search_results: List[SearchResult] = []
    for i, doc_id in enumerate(results["ids"][0]):
        meta = results["metadatas"][0][i]
        dist = results["distances"][0][i]
        score = max(0.0, 1.0 - dist)   # Convert distance → similarity
        search_results.append(SearchResult(
            chunk_id=doc_id,
            score=round(score, 4),
            file=meta.get("file", ""),
            name=meta.get("name", ""),
            language=meta.get("language", ""),
            line_start=meta.get("line_start", 0),
            line_end=meta.get("line_end", 0),
            code=results["documents"][0][i],
        ))

    return search_results
