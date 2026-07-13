from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_keys: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o"

    # Gemini support
    gemini_api_keys: str = ""
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_chat_model: str = "gemini-1.5-flash"

    # Ollama support
    ollama_base_url: str = ""  # e.g., "http://host.docker.internal:11434"
    ollama_chat_model: str = "llama3"
    ollama_embedding_model: str = "nomic-embed-text"

    repo_storage_path: str = "/app/repos"
    chroma_persist_path: str = "/app/chroma_db"
    diagram_output_path: str = "/app/diagrams"

    cors_origins: str = "http://localhost:3000"

    @property
    def is_ollama(self) -> bool:
        return bool(self.ollama_base_url)

    @property
    def gemini_api_keys_list(self) -> List[str]:
        return [k.strip() for k in self.gemini_api_keys.split(",") if k.strip()]

    @property
    def openai_api_keys_list(self) -> List[str]:
        return [k.strip() for k in self.openai_api_keys.split(",") if k.strip()]

    @property
    def is_gemini(self) -> bool:
        if self.is_ollama:
            return False
        return len(self.gemini_api_keys_list) > 0 or any(k.startswith("AIzaSy") for k in self.openai_api_keys_list)

    @property
    def chat_model(self) -> str:
        if self.is_ollama:
            return self.ollama_chat_model
        return self.gemini_chat_model if self.is_gemini else self.openai_chat_model

    @property
    def embedding_model(self) -> str:
        if self.is_ollama:
            return self.ollama_embedding_model
        return self.gemini_embedding_model if self.is_gemini else self.openai_embedding_model

    @property
    def gemini_base_url(self) -> str:
        return "https://generativelanguage.googleapis.com/v1beta/openai/"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


settings = Settings()
