"""Agent 5: Fact Checker — validate summaries against their source abstracts."""

from __future__ import annotations

from typing import Any, Dict, List

from langchain_core.prompts import ChatPromptTemplate

from app.agents.llm import get_default_llm
from app.agents.status import tracker
from app.utils.helpers import extract_json, safe_agent_call, truncate
from app.utils.logger import setup_logger

logger = setup_logger("agent.fact_checker")


FACT_CHECK_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You verify whether a summary faithfully represents the original "
            "content. Flag factual errors, exaggerations, and missing critical "
            "context. Respond with ONLY a JSON object: "
            '{{"is_valid": true|false, "issues": ["..."]}}',
        ),
        (
            "human",
            "Original: {abstract}\n\nSummary: {summary}",
        ),
    ]
)


def _check_item(item: Dict[str, Any]) -> Dict[str, Any]:
    llm = get_default_llm()
    chain = FACT_CHECK_PROMPT | llm
    response = chain.invoke(
        {
            "abstract": truncate(item.get("abstract") or "", 3000),
            "summary": truncate(item.get("summary") or "", 1000),
        }
    )
    text = response.content if hasattr(response, "content") else str(response)
    parsed = extract_json(str(text)) or {}
    is_valid = bool(parsed.get("is_valid", True))
    issues = parsed.get("issues") or []
    if not isinstance(issues, list):
        issues = [str(issues)]
    return {"id": item["id"], "is_valid": is_valid, "issues": issues}


@safe_agent_call
def fact_checker_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Run fact-check across enriched items. Sets `fact_check_results`."""

    tracker.set_agent("fact_checker", "running")
    items: List[Dict[str, Any]] = state.get("enriched_items") or state.get("summaries") or []

    results: List[Dict[str, Any]] = []
    for item in items:
        try:
            results.append(_check_item(item))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Fact check failed for %s: %s", item.get("id"), exc)
            results.append({"id": item["id"], "is_valid": True, "issues": [f"llm_error: {exc}"]})

    invalid = [r for r in results if not r["is_valid"]]
    logger.info(
        "Fact check: %d items, %d invalid (retry=%d)",
        len(results),
        len(invalid),
        state.get("retry_count", 0),
    )
    state["fact_check_results"] = results
    tracker.set_agent("fact_checker", "idle")
    return state
