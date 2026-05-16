"""In-memory agent and job status tracking.

The orchestrator updates these structures as agents progress so that the
`/agents/status` and `/agents/jobs/{id}` endpoints can surface progress.
"""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from typing import Dict, Optional


AGENT_NAMES = [
    "crawler",
    "filter",
    "summarizer",
    "rag_enrich",
    "fact_checker",
    "synthesizer",
    "delivery",
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class StatusTracker:
    """Thread-safe agent + job status tracker."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._agent_status: Dict[str, Dict[str, Optional[str]]] = {
            name: {"status": "idle", "last_activity": None} for name in AGENT_NAMES
        }
        self._orchestrator_status: str = "ready"
        self._last_run: Optional[str] = None
        self._jobs: Dict[str, Dict[str, Optional[str]]] = {}
        self._current_job_id: Optional[str] = None

    # Agent status -----------------------------------------------------

    def set_agent(self, name: str, status: str) -> None:
        with self._lock:
            if name not in self._agent_status:
                self._agent_status[name] = {"status": status, "last_activity": _now()}
                return
            self._agent_status[name]["status"] = status
            self._agent_status[name]["last_activity"] = _now()

    def reset_agents(self) -> None:
        with self._lock:
            for name in AGENT_NAMES:
                self._agent_status[name] = {"status": "idle", "last_activity": None}

    # Orchestrator / jobs ---------------------------------------------

    def start_job(self, job_id: str, target_date: Optional[str]) -> None:
        with self._lock:
            self._orchestrator_status = "running"
            self._current_job_id = job_id
            self._jobs[job_id] = {
                "job_id": job_id,
                "status": "running",
                "started_at": _now(),
                "finished_at": None,
                "target_date": target_date,
                "error": None,
            }

    def finish_job(self, job_id: str, status: str, error: Optional[str] = None) -> None:
        with self._lock:
            self._orchestrator_status = "ready"
            self._last_run = _now()
            if self._current_job_id == job_id:
                self._current_job_id = None
            job = self._jobs.get(job_id)
            if job is not None:
                job["status"] = status
                job["finished_at"] = _now()
                if error:
                    job["error"] = error

    # Read --------------------------------------------------------------

    def snapshot(self) -> Dict[str, object]:
        with self._lock:
            return {
                "orchestrator": self._orchestrator_status,
                "last_run": self._last_run,
                "current_job_id": self._current_job_id,
                "agents": {
                    name: {
                        "status": data["status"],
                        "last_activity": data["last_activity"],
                    }
                    for name, data in self._agent_status.items()
                },
            }

    def get_job(self, job_id: str) -> Optional[Dict[str, Optional[str]]]:
        with self._lock:
            return dict(self._jobs.get(job_id, {})) or None


tracker = StatusTracker()
