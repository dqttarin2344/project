"""Smoke tests for the FastAPI endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch):
    # Stub Chroma + Ollama to avoid heavy initialization in unit tests
    import app.retrievers.chroma_store as chroma_store
    import app.main as main_module

    monkeypatch.setattr(chroma_store, "health_check", lambda: "stubbed")

    async def _stub_ollama() -> str:
        return "stubbed"

    monkeypatch.setattr(main_module, "_ollama_status", _stub_ollama)

    from app.db import init_db, upsert_digest

    init_db()
    upsert_digest("2024-01-15", "# Hello", "trend a", 2)

    return TestClient(main_module.app)


def test_health_endpoint_returns_ok(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["sqlite"] == "ok"


def test_get_digest_returns_stored_record(client: TestClient):
    response = client.get("/digest/2024-01-15")
    assert response.status_code == 200
    payload = response.json()
    assert payload["date"] == "2024-01-15"
    assert payload["content"] == "# Hello"


def test_get_digest_404(client: TestClient):
    response = client.get("/digest/2099-12-31")
    assert response.status_code == 404


def test_agents_status_endpoint(client: TestClient):
    response = client.get("/agents/status")
    assert response.status_code == 200
    payload = response.json()
    assert "agents" in payload
    assert "crawler" in payload["agents"]


def test_unknown_job_404(client: TestClient):
    response = client.get("/agents/jobs/unknown")
    assert response.status_code == 404
