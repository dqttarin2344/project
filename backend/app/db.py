"""SQLite metadata store for digests and items."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, List, Optional

from app.config import get_settings


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS digests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT UNIQUE NOT NULL,
    content TEXT NOT NULL,
    trend_summary TEXT,
    item_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    digest_date TEXT NOT NULL,
    title TEXT NOT NULL,
    source TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    content_type TEXT,
    summary TEXT,
    category TEXT,
    relevance_score REAL,
    metadata TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (digest_date) REFERENCES digests(date)
);

CREATE INDEX IF NOT EXISTS idx_items_date ON items(digest_date);
CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
CREATE INDEX IF NOT EXISTS idx_items_source ON items(source);
"""


_INITIALIZED_PATHS: set[str] = set()


def _db_path() -> Path:
    settings = get_settings()
    path = Path(settings.sqlite_db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect() -> sqlite3.Connection:
    path = _db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_schema(conn: sqlite3.Connection, path: Path) -> None:
    key = str(path.resolve())
    if key in _INITIALIZED_PATHS:
        return
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    _INITIALIZED_PATHS.add(key)


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Context manager that yields a SQLite connection with row factory.

    The schema is materialized on first use per database file so callers
    never hit `no such table` errors when running outside the FastAPI
    lifespan (e.g. from scripts or background tasks).
    """

    path = _db_path()
    conn = _connect()
    try:
        _ensure_schema(conn, path)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Initialize the SQLite database schema (idempotent)."""

    path = _db_path()
    conn = _connect()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        _INITIALIZED_PATHS.add(str(path.resolve()))
    finally:
        conn.close()


def upsert_digest(
    date: str,
    content: str,
    trend_summary: Optional[str],
    item_count: int,
) -> None:
    """Insert or update a digest row keyed by date."""

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO digests (date, content, trend_summary, item_count)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                content = excluded.content,
                trend_summary = excluded.trend_summary,
                item_count = excluded.item_count
            """,
            (date, content, trend_summary, item_count),
        )


def get_digest(date: str) -> Optional[dict[str, Any]]:
    """Fetch a digest by date or return None."""

    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM digests WHERE date = ?", (date,)
        ).fetchone()
        if row is None:
            return None
        return dict(row)


def list_digests(limit: int = 30) -> List[dict[str, Any]]:
    """Return the most recent digests."""

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT date, trend_summary, item_count, created_at "
            "FROM digests ORDER BY date DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def upsert_items(items: Iterable[dict[str, Any]]) -> None:
    """Insert or update items records."""

    rows = []
    for item in items:
        metadata = item.get("metadata") or {}
        if isinstance(metadata, dict):
            metadata_json = json.dumps(metadata, ensure_ascii=False)
        else:
            metadata_json = str(metadata)
        rows.append(
            (
                item["id"],
                item["digest_date"],
                item["title"],
                item.get("source", "unknown"),
                item["url"],
                item.get("content_type"),
                item.get("summary"),
                item.get("category"),
                item.get("relevance_score"),
                metadata_json,
            )
        )

    if not rows:
        return

    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO items (
                id, digest_date, title, source, url, content_type,
                summary, category, relevance_score, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                digest_date = excluded.digest_date,
                title = excluded.title,
                source = excluded.source,
                url = excluded.url,
                content_type = excluded.content_type,
                summary = excluded.summary,
                category = excluded.category,
                relevance_score = excluded.relevance_score,
                metadata = excluded.metadata
            """,
            rows,
        )


def get_items_for_date(date: str) -> List[dict[str, Any]]:
    """Return all items associated with a digest date."""

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM items WHERE digest_date = ? ORDER BY relevance_score DESC",
            (date,),
        ).fetchall()
        return [dict(row) for row in rows]


def health_check() -> str:
    """Return a short health status string for the SQLite database."""

    try:
        with get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
        return "ok"
    except sqlite3.Error as exc:  # pragma: no cover - environment dependent
        return f"error: {exc}"
