"""Application settings, loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Database. Production uses PostgreSQL (postgresql+asyncpg://...). The default
    # below is SQLite so the app runs with no external services for dev and tests.
    database_url: str = "sqlite+aiosqlite:///./drone_id.db"
    sql_echo: bool = False

    # Simple shared-secret gate for mutating endpoints (X-Admin-Key header).
    admin_api_key: str = "dev-admin-key-change-me"

    # ChromaDB (semantic search).
    chroma_mode: str = "persistent"  # persistent | http | memory
    chroma_path: str = "./chroma_data"
    chroma_host: str = "localhost"
    chroma_port: int = 8000
    chroma_collection: str = "drone_models"

    # Embedding backend: sentence_transformers | default | hash
    embedding_backend: str = "sentence_transformers"
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
