"""LangGraph orchestrator wiring all agents together."""

from __future__ import annotations

from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from app.agents.crawler import crawler_agent
from app.agents.delivery import delivery_agent
from app.agents.fact_checker import fact_checker_agent
from app.agents.filter import filter_agent
from app.agents.rag_enrich import rag_enrich_agent
from app.agents.summarizer import summarizer_agent
from app.agents.synthesizer import synthesizer_agent
from app.config import get_settings
from app.db import init_db
from app.models.state import AgentState
from app.utils.helpers import today_iso
from app.utils.logger import setup_logger

logger = setup_logger("orchestrator")


def _route_after_fact_check(state: Dict[str, Any]) -> str:
    """Decide whether to retry summarizer or move on to synthesizer."""

    settings = get_settings()
    results = state.get("fact_check_results") or []
    invalid = [r for r in results if not r.get("is_valid", True)]
    retry_count = int(state.get("retry_count", 0))
    if invalid and retry_count < settings.max_retries:
        state["retry_count"] = retry_count + 1
        logger.info(
            "Fact check found %d invalid items, retrying summarizer (attempt %d)",
            len(invalid),
            state["retry_count"],
        )
        return "summarizer"
    return "synthesizer"


def build_graph():
    """Compile the LangGraph state graph."""

    graph = StateGraph(AgentState)

    graph.add_node("crawler", crawler_agent)
    graph.add_node("filter", filter_agent)
    graph.add_node("summarizer", summarizer_agent)
    graph.add_node("rag_enrich", rag_enrich_agent)
    graph.add_node("fact_checker", fact_checker_agent)
    graph.add_node("synthesizer", synthesizer_agent)
    graph.add_node("delivery", delivery_agent)

    graph.add_edge(START, "crawler")
    graph.add_edge("crawler", "filter")
    graph.add_edge("filter", "summarizer")
    graph.add_edge("summarizer", "rag_enrich")
    graph.add_edge("rag_enrich", "fact_checker")
    graph.add_conditional_edges(
        "fact_checker",
        _route_after_fact_check,
        {"summarizer": "summarizer", "synthesizer": "synthesizer"},
    )
    graph.add_edge("synthesizer", "delivery")
    graph.add_edge("delivery", END)

    return graph.compile()


def run_pipeline(
    target_date: str | None = None,
    sources_config: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Run the full digest pipeline and return the final state."""

    # Ensure SQLite schema exists when invoked outside the FastAPI lifespan
    try:
        init_db()
    except Exception as exc:  # noqa: BLE001
        logger.warning("init_db failed at pipeline start: %s", exc)

    initial: Dict[str, Any] = {
        "target_date": target_date or today_iso(),
        "sources_config": sources_config or {},
        "raw_items": [],
        "filtered_items": [],
        "summaries": [],
        "enriched_items": [],
        "fact_check_results": [],
        "final_digest": "",
        "retry_count": 0,
        "errors": [],
    }
    graph = build_graph()
    logger.info("Pipeline starting for date=%s", initial["target_date"])
    final_state = graph.invoke(initial)
    logger.info("Pipeline finished for date=%s", initial["target_date"])
    return final_state
