"""Tests for the SQLite layer."""

from __future__ import annotations

from app.db import (
    get_digest,
    get_items_for_date,
    health_check,
    init_db,
    list_digests,
    upsert_digest,
    upsert_items,
)


def test_init_and_upsert_digest():
    init_db()
    upsert_digest("2024-01-15", "# Hello", "trend a", 3)
    record = get_digest("2024-01-15")
    assert record is not None
    assert record["content"] == "# Hello"
    assert record["trend_summary"] == "trend a"
    assert record["item_count"] == 3


def test_upsert_digest_updates_existing_row():
    init_db()
    upsert_digest("2024-01-15", "v1", None, 0)
    upsert_digest("2024-01-15", "v2", "new", 5)
    record = get_digest("2024-01-15")
    assert record["content"] == "v2"
    assert record["trend_summary"] == "new"
    assert record["item_count"] == 5


def test_list_digests_returns_recent_first():
    init_db()
    upsert_digest("2024-01-14", "a", None, 0)
    upsert_digest("2024-01-16", "b", None, 0)
    digests = list_digests(limit=5)
    assert digests[0]["date"] == "2024-01-16"
    assert any(d["date"] == "2024-01-14" for d in digests)


def test_upsert_and_get_items():
    init_db()
    upsert_digest("2024-01-15", "x", None, 1)
    upsert_items(
        [
            {
                "id": "arxiv-1",
                "digest_date": "2024-01-15",
                "title": "Paper",
                "source": "arxiv",
                "url": "https://example.com/1",
                "content_type": "paper",
                "summary": "Short",
                "category": "cs.AI",
                "relevance_score": 8.5,
                "metadata": {"key_points": ["a", "b"]},
            }
        ]
    )
    items = get_items_for_date("2024-01-15")
    assert len(items) == 1
    assert items[0]["title"] == "Paper"


def test_health_check_ok():
    init_db()
    assert health_check() == "ok"
