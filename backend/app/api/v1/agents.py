"""Agent status endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.agents.status import tracker
from app.models.schemas import AgentStatus, AgentsStatusResponse, JobStatus

router = APIRouter(tags=["agents"])


@router.get("/agents/status", response_model=AgentsStatusResponse)
async def get_agents_status() -> AgentsStatusResponse:
    """Return current orchestrator and per-agent status."""

    snapshot = tracker.snapshot()
    agents = {
        name: AgentStatus(**data) for name, data in snapshot["agents"].items()  # type: ignore[arg-type]
    }
    return AgentsStatusResponse(
        orchestrator=str(snapshot["orchestrator"]),
        last_run=snapshot["last_run"],  # type: ignore[arg-type]
        current_job_id=snapshot["current_job_id"],  # type: ignore[arg-type]
        agents=agents,
    )


@router.get("/agents/jobs/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str) -> JobStatus:
    """Return job status by id."""

    job = tracker.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown job {job_id}")
    return JobStatus(**job)  # type: ignore[arg-type]
