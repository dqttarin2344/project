"""Agent 4: RAG Enrich — attach related papers from Chroma to each summary."""

from __future__ import annotations

from typing import Any, Dict, List

from app.agents.status import tracker
from app.retrievers.chroma_store import similarity_search_with_score
from app.utils.helpers import safe_agent_call
from app.utils.logger import setup_logger

logger = setup_logger("agent.rag_enrich")


def _format_related(docs_with_scores) -> List[Dict[str, Any]]:
    related = []
    for doc, score in docs_with_scores:
        related.append(
            {
                "title": doc.metadata.get("title"),
                "url": doc.metadata.get("url"),
                "date": doc.metadata.get("date"),
                "source": doc.metadata.get("source"),
                "similarity": float(score),
            }
        )
    return related


@safe_agent_call
def rag_enrich_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """For each summary, query Chroma for the top related historical items."""

    tracker.set_agent("rag_enrich", "running")
    summaries: List[Dict[str, Any]] = state.get("summaries") or []

    enriched: List[Dict[str, Any]] = []
    for item in summaries:
        query = item.get("summary") or item.get("title") or ""
        related: List[Dict[str, Any]] = []
        if query.strip():
            try:
                results = similarity_search_with_score(query, k=3)
                related = _format_related(results)
                # Filter out self-references by id/url
                related = [
                    r
                    for r in related
                    if r.get("url") and r.get("url") != item.get("url")
                ]
            except Exception as exc:  # noqa: BLE001
                logger.warning("RAG enrichment failed for %s: %s", item.get("id"), exc)
        enriched.append({**item, "related_papers": related})

    logger.info("RAG enrich produced %d enriched items", len(enriched))
    state["enriched_items"] = enriched
    tracker.set_agent("rag_enrich", "idle")
    return state
