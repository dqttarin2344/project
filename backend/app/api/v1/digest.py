"""Digest retrieval endpoints."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, HTTPException

from app.db import get_digest, list_digests
from app.models.schemas import DigestResponse

router = APIRouter(tags=["digest"])


@router.get("/digest/{date}", response_model=DigestResponse)
async def get_digest_by_date(date: str) -> DigestResponse:
    """Return the digest stored for `date` (YYYY-MM-DD)."""

    record = get_digest(date)
    if record is None:
        raise HTTPException(status_code=404, detail=f"No digest found for {date}")
    return DigestResponse(
        date=record["date"],
        content=record["content"],
        trend_summary=record.get("trend_summary"),
        item_count=record.get("item_count") or 0,
        created_at=record.get("created_at"),
    )


@router.get("/digests", response_model=List[DigestResponse])
async def get_recent_digests(limit: int = 30) -> List[DigestResponse]:
    """List recent digests, most-recent first."""

    rows = list_digests(limit=limit)
    return [
        DigestResponse(
            date=row["date"],
            content="",
            trend_summary=row.get("trend_summary"),
            item_count=row.get("item_count") or 0,
            created_at=row.get("created_at"),
        )
        for row in rows
    ]
