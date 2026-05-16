"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the AI Digest backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_key: str = "change-me-to-a-secret-key"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model_default: str = "mistral:7b"
    ollama_model_synthesizer: str = "qwen2.5:14b"

    # Chroma
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "ai_digest"

    # Embeddings
    embeddings_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # SQLite
    sqlite_db_path: str = "digest.db"

    # Crawlers
    arxiv_categories: str = "cs.AI,cs.LG,cs.CL"
    arxiv_max_results: int = 30
    rss_feeds: str = ""

    # Filter
    filter_score_threshold: float = 6.0

    # Telegram (optional)
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # Output
    digests_dir: str = "../digests"

    # Logging
    log_level: str = "INFO"
    log_file: str = "app.log"

    # Pipeline
    max_retries: int = 2

    @property
    def arxiv_categories_list(self) -> List[str]:
        return [c.strip() for c in self.arxiv_categories.split(",") if c.strip()]

    @property
    def rss_feeds_list(self) -> List[str]:
        return [u.strip() for u in self.rss_feeds.split(",") if u.strip()]

    @property
    def digests_path(self) -> Path:
        path = Path(self.digests_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def chroma_persist_path(self) -> Path:
        path = Path(self.chroma_persist_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""

    return Settings()
