"""Agent 2: Filter — keep only relevant items using the LLM as judge."""

from __future__ import annotations

from typing import Any, Dict, List

from langchain_core.prompts import ChatPromptTemplate

from app.agents.llm import get_default_llm
from app.agents.status import tracker
from app.config import get_settings
from app.utils.helpers import extract_json, safe_agent_call, truncate
from app.utils.logger import setup_logger

logger = setup_logger("agent.filter")


FILTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a content filter for an AI research digest. "
            "Rate articles from 0-10 based on novelty, technical depth, "
            "practical applications, and industry impact. "
            "Return ONLY a JSON object: "
            '{{"score": <number 0-10>, "reason": "<short reason>"}}',
        ),
        (
            "human",
            "Article: {title}\nAbstract: {abstract}\n\nRespond with JSON only.",
        ),
    ]
)


def _score_item(item: Dict[str, Any]) -> Dict[str, Any]:
    llm = get_default_llm()
    chain = FILTER_PROMPT | llm
    response = chain.invoke(
        {
            "title": item.get("title", ""),
            "abstract": truncate(item.get("abstract") or item.get("summary"), 1500),
        }
    )
    raw = response.content if hasattr(response, "content") else str(response)
    parsed = extract_json(str(raw)) or {}
    try:
        score = float(parsed.get("score", 0))
    except (TypeError, ValueError):
        score = 0.0
    reason = str(parsed.get("reason", ""))
    return {"score": max(0.0, min(score, 10.0)), "reason": reason}


@safe_agent_call
def filter_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Rank raw_items and keep those above the configured threshold."""

    tracker.set_agent("filter", "running")
    settings = get_settings()
    raw_items: List[Dict[str, Any]] = state.get("raw_items") or []
    threshold = settings.filter_score_threshold

    filtered: List[Dict[str, Any]] = []
    for item in raw_items:
        try:
            assessment = _score_item(item)
        except Exception as exc:  # noqa: BLE001 - LLM may fail
            logger.warning("Filter LLM call failed for %s: %s", item.get("id"), exc)
            assessment = {"score": 0.0, "reason": f"llm_error: {exc}"}

        scored = {**item, "relevance_score": assessment["score"], "filter_reason": assessment["reason"]}
        if assessment["score"] >= threshold:
            filtered.append(scored)

    logger.info(
        "Filter kept %d / %d items (threshold=%.1f)",
        len(filtered),
        len(raw_items),
        threshold,
    )

    state["filtered_items"] = filtered
    tracker.set_agent("filter", "idle")
    return state
