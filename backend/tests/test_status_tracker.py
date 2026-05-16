"""Tests for the in-memory status tracker."""

from __future__ import annotations

from app.agents.status import AGENT_NAMES, StatusTracker


def test_initial_snapshot_lists_all_agents_idle():
    tracker = StatusTracker()
    snapshot = tracker.snapshot()
    assert snapshot["orchestrator"] == "ready"
    for name in AGENT_NAMES:
        assert snapshot["agents"][name]["status"] == "idle"


def test_job_lifecycle_records_state():
    tracker = StatusTracker()
    tracker.start_job("job-1", "2024-01-15")
    snapshot = tracker.snapshot()
    assert snapshot["orchestrator"] == "running"
    assert snapshot["current_job_id"] == "job-1"

    tracker.set_agent("crawler", "running")
    assert tracker.snapshot()["agents"]["crawler"]["status"] == "running"

    tracker.finish_job("job-1", "succeeded")
    snapshot = tracker.snapshot()
    assert snapshot["orchestrator"] == "ready"
    assert snapshot["current_job_id"] is None
    job = tracker.get_job("job-1")
    assert job["status"] == "succeeded"  # type: ignore[index]
