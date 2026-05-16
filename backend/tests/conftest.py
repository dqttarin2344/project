"""Shared pytest fixtures."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Ensure `app` is importable when tests are run from repo root
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(autouse=True)
def isolate_env(tmp_path, monkeypatch):
    """Point SQLite, Chroma, digests and logs at temporary directories."""

    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "digest.db"))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(tmp_path / "chroma_data"))
    monkeypatch.setenv("DIGESTS_DIR", str(tmp_path / "digests"))
    monkeypatch.setenv("LOG_FILE", str(tmp_path / "app.log"))
    monkeypatch.setenv("API_KEY", "")  # disable auth in tests
    monkeypatch.setenv("RSS_FEEDS", "")
    monkeypatch.setenv("FILTER_SCORE_THRESHOLD", "5")

    # Clear cached settings
    from app.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
