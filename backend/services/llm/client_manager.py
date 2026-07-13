from __future__ import annotations
import asyncio
from typing import AsyncGenerator, Callable, Any, List

from openai import AsyncOpenAI, OpenAI
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

class KeyPool:
    def __init__(self, keys: List[str], base_url: str | None = None, is_async: bool = True):
        self.keys = keys
        self.base_url = base_url
        self.is_async = is_async
        self.current_index = 0
        self.clients = [self._create_client(k) for k in keys]
        
    def _create_client(self, key: str) -> OpenAI | AsyncOpenAI:
        if self.is_async:
            return AsyncOpenAI(api_key=key, base_url=self.base_url, timeout=120.0, max_retries=0)
        else:
            return OpenAI(api_key=key, base_url=self.base_url, timeout=120.0, max_retries=0)

    def get_current_client(self) -> OpenAI | AsyncOpenAI | None:
        if not self.clients:
            return None
        return self.clients[self.current_index]

    def cycle_key(self) -> None:
        if self.clients:
            self.current_index = (self.current_index + 1) % len(self.clients)
            logger.warning(f"Cycled to next API key (index {self.current_index}) due to failure.")


class ClientManager:
    """Manages the fallback logic across Gemini and OpenAI keys."""
    
    def __init__(self):
        self.async_gemini_pool = KeyPool(settings.gemini_api_keys_list, settings.gemini_base_url, is_async=True)
        self.async_openai_pool = KeyPool(settings.openai_api_keys_list, None, is_async=True)
        
        self.sync_gemini_pool = KeyPool(settings.gemini_api_keys_list, settings.gemini_base_url, is_async=False)
        self.sync_openai_pool = KeyPool(settings.openai_api_keys_list, None, is_async=False)
        
        # Determine fallback order
        self.is_ollama = settings.is_ollama

    def get_pools(self, is_async: bool) -> List[tuple[KeyPool, str, str]]:
        """Returns the fallback sequence of (pool, chat_model, embedding_model)."""
        pools = []
        
        if self.is_ollama:
            # We don't support rotating Ollama instances for now
            return []

        # Gemini keys first
        if is_async:
            if self.async_gemini_pool.clients:
                pools.append((self.async_gemini_pool, settings.gemini_chat_model, settings.gemini_embedding_model))
            if self.async_openai_pool.clients:
                pools.append((self.async_openai_pool, settings.openai_chat_model, settings.openai_embedding_model))
        else:
            if self.sync_gemini_pool.clients:
                pools.append((self.sync_gemini_pool, settings.gemini_chat_model, settings.gemini_embedding_model))
            if self.sync_openai_pool.clients:
                pools.append((self.sync_openai_pool, settings.openai_chat_model, settings.openai_embedding_model))
                
        return pools

    async def execute_async(self, func: Callable[[AsyncOpenAI, str], Any]) -> Any:
        pools = self.get_pools(is_async=True)
        if not pools:
            raise RuntimeError("No API keys configured for LLM.")

        last_exception = None
        for pool, chat_model, _ in pools:
            for _ in range(len(pool.clients)):
                client = pool.get_current_client()
                try:
                    return await func(client, chat_model)
                except Exception as e:
                    last_exception = e
                    logger.warning(f"Async LLM execution failed on current key: {e}")
                    pool.cycle_key()
        
        logger.error("All API keys in all pools have failed.")
        raise last_exception or Exception("Unknown execution failure.")

    async def stream_async(self, func: Callable[[AsyncOpenAI, str], AsyncGenerator[str, None]]) -> AsyncGenerator[str, None]:
        pools = self.get_pools(is_async=True)
        if not pools:
            raise RuntimeError("No API keys configured for LLM.")
            
        last_exception = None
        for pool, chat_model, _ in pools:
            for _ in range(len(pool.clients)):
                client = pool.get_current_client()
                try:
                    # To effectively handle errors before streaming starts, we can just yield from the function
                    # But if the error occurs in the middle of streaming, we might not be able to retry cleanly.
                    # Usually, quota or rate limits occur on creation.
                    stream = func(client, chat_model)
                    first_chunk_received = False
                    
                    async for chunk in stream:
                        first_chunk_received = True
                        yield chunk
                        
                    # If we complete the stream successfully, return early
                    return
                except Exception as e:
                    last_exception = e
                    logger.warning(f"Async LLM stream failed on current key: {e}")
                    if first_chunk_received:
                        # Cannot retry if we already yielded partial response
                        raise
                    pool.cycle_key()
                    
        logger.error("All API keys in all pools have failed.")
        raise last_exception or Exception("Unknown execution failure.")

    def execute_sync_embedding(self, func: Callable[[OpenAI, str], Any]) -> Any:
        pools = self.get_pools(is_async=False)
        if not pools:
            raise RuntimeError("No API keys configured for LLM.")
            
        last_exception = None
        for pool, _, embedding_model in pools:
            for _ in range(len(pool.clients)):
                client = pool.get_current_client()
                try:
                    return func(client, embedding_model)
                except Exception as e:
                    last_exception = e
                    logger.warning(f"Sync embedding execution failed on current key: {e}")
                    pool.cycle_key()
                    
        logger.error("All API keys in all pools have failed.")
        raise last_exception or Exception("Unknown execution failure.")

# Global instance
client_manager = ClientManager()
