"""Pydantic schemas used by the public API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SourcesConfig(BaseModel):
    """Configuration controlling which sources the crawler hits."""

    arxiv: Optional[Dict[str, Any]] = None
    rss: Optional[Dict[str, Any]] = None


class TriggerRequest(BaseModel):
    """Payload for triggering a digest pipeline run."""

    target_date: Optional[str] = Field(default=None, description="YYYY-MM-DD")
    sources_config: Optional[SourcesConfig] = None


class TriggerResponse(BaseModel):
    status: str
    job_id: str
    estimated_time: str = "3-5 minutes"


class DigestResponse(BaseModel):
    date: str
    content: str
    trend_summary: Optional[str] = None
    item_count: int = 0
    created_at: Optional[datetime] = None


class SearchFilters(BaseModel):
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    source: Optional[str] = None
    category: Optional[str] = None


class SearchRequest(BaseModel):
    query: str
    k: int = 5
    filters: Optional[SearchFilters] = None


class SearchHit(BaseModel):
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    score: Optional[float] = None


class SearchResponse(BaseModel):
    query: str
    answer: Optional[str] = None
    results: List[SearchHit] = Field(default_factory=list)


class AgentStatus(BaseModel):
    status: str
    last_activity: Optional[str] = None


class AgentsStatusResponse(BaseModel):
    orchestrator: str
    last_run: Optional[str] = None
    current_job_id: Optional[str] = None
    agents: Dict[str, AgentStatus]


class JobStatus(BaseModel):
    job_id: str
    status: str
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    target_date: Optional[str] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    chroma: str
    ollama: str
    sqlite: str
