"""Agent 7: Delivery — persist the digest and notify external channels."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import httpx

from app.agents.status import tracker
from app.config import get_settings
from app.db import upsert_digest, upsert_items
from app.retrievers.chroma_store import add_items
from app.utils.helpers import safe_agent_call, today_iso, truncate
from app.utils.logger import setup_logger

logger = setup_logger("agent.delivery")


def _send_telegram(message: str) -> None:
    settings = get_settings()
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        # Telegram caps at 4096 characters per message
        truncated = truncate(message, 3800)
        httpx.post(
            url,
            json={
                "chat_id": settings.telegram_chat_id,
                "text": truncated,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True,
            },
            timeout=15.0,
        ).raise_for_status()
        logger.info("Telegram notification sent")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Telegram delivery failed: %s", exc)


def _extract_trend_summary(digest: str) -> str:
    in_trends = False
    bullets: List[str] = []
    for line in digest.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("## top trends"):
            in_trends = True
            continue
        if in_trends and stripped.startswith("## "):
            break
        if in_trends and stripped.startswith("-"):
            bullets.append(stripped.lstrip("- ").strip())
    return " | ".join(bullets[:3])


@safe_agent_call
def delivery_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Save digest to disk + SQLite + Chroma and optionally notify Telegram."""

    tracker.set_agent("delivery", "running")
    settings = get_settings()
    date = state.get("target_date") or today_iso()
    digest = state.get("final_digest") or ""
    items: List[Dict[str, Any]] = state.get("enriched_items") or state.get("summaries") or []

    # Save markdown file
    digest_path = settings.digests_path / f"{date}.md"
    digest_path.write_text(digest, encoding="utf-8")
    logger.info("Digest saved to %s", digest_path)

    trend_summary = _extract_trend_summary(digest)

    # Persist to SQLite
    try:
        upsert_digest(date=date, content=digest, trend_summary=trend_summary, item_count=len(items))
        upsert_items(
            [
                {
                    "id": item["id"],
                    "digest_date": date,
                    "title": item.get("title", ""),
                    "source": item.get("source", "unknown"),
                    "url": item.get("url", ""),
                    "content_type": "paper" if item.get("source") == "arxiv" else "article",
                    "summary": item.get("summary"),
                    "category": ",".join(item.get("categories", []) or []) or None,
                    "relevance_score": item.get("relevance_score"),
                    "metadata": {
                        "key_points": item.get("key_points", []),
                        "related_papers": item.get("related_papers", []),
                    },
                }
                for item in items
            ]
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("SQLite persistence failed: %s", exc)

    # Add embeddings to Chroma
    try:
        add_items(items)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Chroma persistence failed: %s", exc)

    # Notify Telegram (optional)
    _send_telegram(digest)

    state["digest_path"] = str(digest_path)
    state["trend_summary"] = trend_summary
    tracker.set_agent("delivery", "idle")
    return state
