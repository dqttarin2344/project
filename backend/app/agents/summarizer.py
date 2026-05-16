"""Agent 3: Summarizer — produce 2-3 sentence summaries with key points."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from langchain_core.prompts import ChatPromptTemplate

from app.agents.llm import get_default_llm
from app.agents.status import tracker
from app.utils.helpers import safe_agent_call, truncate
from app.utils.logger import setup_logger

logger = setup_logger("agent.summarizer")


SUMMARY_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an AI research summarizer. Produce a 2-3 sentence summary "
            "of the paper or article, focusing on the problem, approach, and "
            "key results. Then list 2-4 short bullet key points. "
            "Format strictly as:\n"
            "Summary: <2-3 sentences>\n"
            "Key Points:\n- <point 1>\n- <point 2>",
        ),
        (
            "human",
            "Title: {title}\nContent: {abstract}",
        ),
    ]
)


_BULLET_RE = re.compile(r"^\s*[-*]\s*(.+)$")


def _parse_summary_block(text: str) -> tuple[str, List[str]]:
    summary = ""
    key_points: List[str] = []
    in_points = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        lower = stripped.lower()
        if lower.startswith("summary:"):
            summary = stripped.split(":", 1)[1].strip()
            in_points = False
            continue
        if lower.startswith("key points"):
            in_points = True
            continue
        if in_points:
            match = _BULLET_RE.match(stripped)
            if match:
                key_points.append(match.group(1).strip())
        elif not summary:
            summary = stripped
    if not summary:
        summary = text.strip().splitlines()[0] if text.strip() else ""
    return summary, key_points


def _summarize_item(item: Dict[str, Any]) -> Dict[str, Any]:
    llm = get_default_llm()
    chain = SUMMARY_PROMPT | llm
    response = chain.invoke(
        {
            "title": item.get("title", ""),
            "abstract": truncate(item.get("abstract") or item.get("summary"), 3000),
        }
    )
    text = response.content if hasattr(response, "content") else str(response)
    summary, key_points = _parse_summary_block(str(text))
    return {
        "id": item["id"],
        "title": item.get("title", ""),
        "url": item.get("url", ""),
        "source": item.get("source", ""),
        "published_date": item.get("published_date"),
        "abstract": item.get("abstract"),
        "relevance_score": item.get("relevance_score"),
        "categories": item.get("categories", []),
        "summary": summary,
        "key_points": key_points,
    }


@safe_agent_call
def summarizer_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize every filtered item."""

    tracker.set_agent("summarizer", "running")
    items: List[Dict[str, Any]] = state.get("filtered_items") or []

    summaries: List[Dict[str, Any]] = []
    for item in items:
        try:
            summaries.append(_summarize_item(item))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Summarizer failed for %s: %s", item.get("id"), exc)
            summaries.append(
                {
                    "id": item["id"],
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "source": item.get("source", ""),
                    "abstract": item.get("abstract"),
                    "summary": truncate(item.get("abstract") or "", 400),
                    "key_points": [],
                    "relevance_score": item.get("relevance_score"),
                }
            )

    logger.info("Summarizer produced %d summaries", len(summaries))
    state["summaries"] = summaries
    tracker.set_agent("summarizer", "idle")
    return state
