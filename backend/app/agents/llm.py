"""Shared Ollama LLM factory for the agents."""

from __future__ import annotations

from functools import lru_cache

from langchain_ollama import ChatOllama

from app.config import get_settings


@lru_cache(maxsize=4)
def get_llm(model: str | None = None, temperature: float = 0.2) -> ChatOllama:
    """Return a cached ChatOllama instance for the configured base URL."""

    settings = get_settings()
    return ChatOllama(
        model=model or settings.ollama_model_default,
        base_url=settings.ollama_base_url,
        temperature=temperature,
    )


def get_default_llm() -> ChatOllama:
    return get_llm()


def get_synthesizer_llm() -> ChatOllama:
    settings = get_settings()
    return get_llm(model=settings.ollama_model_synthesizer, temperature=0.4)
