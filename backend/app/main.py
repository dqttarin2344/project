"""FastAPI application entrypoint for the AI Digest backend."""

from __future__ import annotations

from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.v1 import api_router
from app.config import get_settings
from app.db import health_check as sqlite_health, init_db
from app.models.schemas import HealthResponse
from app.retrievers.chroma_store import health_check as chroma_health
from app.utils.logger import setup_logger

logger = setup_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB and warm up Chroma on startup."""

    logger.info("Starting AI Digest backend v%s", __version__)
    try:
        init_db()
        logger.info("SQLite schema ready")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to initialize SQLite: %s", exc)
    yield
    logger.info("Shutting down AI Digest backend")


app = FastAPI(
    title="AI Digest",
    version=__version__,
    description="Daily AI digest pipeline powered by LangGraph + Ollama + ChromaDB.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


async def _ollama_status() -> str:
    settings = get_settings()
    url = f"{settings.ollama_base_url.rstrip('/')}/api/tags"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(url)
            response.raise_for_status()
        return "ok"
    except Exception as exc:  # noqa: BLE001 - reachability is best-effort
        return f"unavailable: {exc}"


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Aggregate health of dependent components."""

    return HealthResponse(
        status="ok",
        version=__version__,
        chroma=chroma_health(),
        ollama=await _ollama_status(),
        sqlite=sqlite_health(),
    )


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {"name": "AI Digest", "version": __version__, "docs": "/docs"}
