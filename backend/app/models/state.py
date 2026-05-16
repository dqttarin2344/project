"""LangGraph agent state definition."""

from __future__ import annotations

from typing import Any, Dict, List, TypedDict


class AgentState(TypedDict, total=False):
    """Shared state passed between agents.

    All keys are optional so that early agents can populate them lazily.
    """

    target_date: str
    sources_config: Dict[str, Any]
    raw_items: List[Dict[str, Any]]
    filtered_items: List[Dict[str, Any]]
    summaries: List[Dict[str, Any]]
    enriched_items: List[Dict[str, Any]]
    fact_check_results: List[Dict[str, Any]]
    final_digest: str
    retry_count: int
    errors: List[Dict[str, Any]]
    agent_status: Dict[str, str]
