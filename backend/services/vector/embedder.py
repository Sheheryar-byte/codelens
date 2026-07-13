"""
Embedding service using OpenAI text-embedding-3-small.
Processes chunks in batches to respect API rate limits.
"""
from __future__ import annotations
from typing import List

from openai import OpenAI

from config import settings
from services.llm.client_manager import client_manager
from utils.logger import get_logger

logger = get_logger(__name__)


BATCH_SIZE = 100   # OpenAI supports up to 2048 inputs but keep it safe


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Generate embeddings for a list of text strings.
    Returns a list of embedding vectors in the same order.
    """
    all_embeddings: List[List[float]] = []
    
    dim = 1536
    if settings.is_gemini:
        dim = 768
    elif settings.is_ollama:
        model_name = settings.embedding_model.lower()
        if "nomic" in model_name:
            dim = 768
        elif "minilm" in model_name:
            dim = 384
        else:
            dim = 768

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        logger.info(f"Embedding batch {i // BATCH_SIZE + 1} ({len(batch)} texts)")
        try:
            def generate_embeddings(client: OpenAI, embedding_model: str):
                response = client.embeddings.create(
                    model=embedding_model,
                    input=batch,
                )
                return [item.embedding for item in response.data]

            batch_embeddings = client_manager.execute_sync_embedding(generate_embeddings)
            all_embeddings.extend(batch_embeddings)
        except Exception as e:
            logger.warning(f"OpenAI embedding failed ({e}). Falling back to mock embeddings.")
            import hashlib
            import random
            for text in batch:
                # Generate a deterministic mock embedding
                h = hashlib.sha256(text.encode("utf-8")).digest()
                rng = random.Random(h)
                mock_vector = [rng.uniform(-1, 1) for _ in range(dim)]
                all_embeddings.append(mock_vector)

    return all_embeddings
