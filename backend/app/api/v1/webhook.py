"""Webhook endpoint that triggers the digest pipeline in the background."""

from __future__ import annotations

import uuid
from typing import Any, Dict

from fastapi import APIRouter, BackgroundTasks, Depends

from app.agents.orchestrator import run_pipeline
from app.agents.status import tracker
from app.api.deps import require_api_key
from app.models.schemas import TriggerRequest, TriggerResponse
from app.utils.helpers import today_iso
from app.utils.logger import setup_logger

router = APIRouter(tags=["pipeline"])
logger = setup_logger("api.webhook")


def _run_job(job_id: str, target_date: str, sources_config: Dict[str, Any]) -> None:
    """Background task wrapper that records job state."""

    tracker.start_job(job_id, target_date)
    try:
        run_pipeline(target_date=target_date, sources_config=sources_config)
        tracker.finish_job(job_id, "succeeded")
        logger.info("Job %s completed", job_id)
    except Exception as exc:  # noqa: BLE001 - capture pipeline failure
        tracker.finish_job(job_id, "failed", error=str(exc))
        logger.exception("Job %s failed: %s", job_id, exc)


@router.post(
    "/webhook/digest",
    response_model=TriggerResponse,
    dependencies=[Depends(require_api_key)],
)
async def trigger_digest(
    payload: TriggerRequest | None,
    background_tasks: BackgroundTasks,
) -> TriggerResponse:
    """Trigger an asynchronous digest pipeline run."""

    body = payload or TriggerRequest()
    target_date = body.target_date or today_iso()
    sources_config: Dict[str, Any] = body.sources_config.model_dump(exclude_none=True) if body.sources_config else {}
    job_id = str(uuid.uuid4())
    logger.info("Scheduling job %s for date=%s", job_id, target_date)
    background_tasks.add_task(_run_job, job_id, target_date, sources_config)
    return TriggerResponse(status="pipeline_triggered", job_id=job_id)
