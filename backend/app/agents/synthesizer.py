"""Agent 6: Synthesizer — produce the final markdown digest."""

from __future__ import annotations

from typing import Any, Dict, List

from langchain_core.prompts import ChatPromptTemplate

from app.agents.llm import get_synthesizer_llm
from app.agents.status import tracker
from app.utils.helpers import safe_agent_call, today_iso, truncate
from app.utils.logger import setup_logger

logger = setup_logger("agent.synthesizer")


SYNTHESIZER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an expert AI research analyst. Produce a daily AI research "
            "digest in Markdown. Always structure it as:\n"
            "# AI Digest — {date}\n\n"
            "## Top Trends\n- 2 to 3 emerging themes (one bullet each)\n\n"
            "## Key Papers\n- 5 to 7 highlights with a 1-2 sentence summary and link\n\n"
            "## Notable Mentions\n- 3 to 5 brief bullet items with links\n\n"
            "Use only the provided sources. Keep it tight and informative.",
        ),
        (
            "human",
            "Date: {date}\n\nSources:\n{sources}\n\nReturn pure Markdown only.",
        ),
    ]
)


def _format_sources(items: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    for idx, item in enumerate(items, start=1):
        related_lines = []
        for rel in item.get("related_papers", [])[:2]:
            if rel.get("title"):
                related_lines.append(f"  - related: {rel['title']} ({rel.get('url', '')})")
        related_block = ("\n" + "\n".join(related_lines)) if related_lines else ""
        summary = truncate(item.get("summary") or item.get("abstract") or "", 600)
        key_points = item.get("key_points") or []
        key_block = (
            "\n  Key points: " + "; ".join(key_points[:4]) if key_points else ""
        )
        lines.append(
            f"{idx}. {item.get('title', '')}\n"
            f"  URL: {item.get('url', '')}\n"
            f"  Source: {item.get('source', '')}\n"
            f"  Summary: {summary}"
            f"{key_block}{related_block}"
        )
    return "\n\n".join(lines)


def _fallback_digest(date: str, items: List[Dict[str, Any]]) -> str:
    lines = [f"# AI Digest — {date}", "", "## Top Trends", "- Auto-generated fallback digest", ""]
    lines.append("## Key Papers")
    for item in items[:7]:
        lines.append(f"- **{item.get('title', '')}** — {truncate(item.get('summary', ''), 200)} ({item.get('url', '')})")
    if len(items) > 7:
        lines.append("")
        lines.append("## Notable Mentions")
        for item in items[7:12]:
            lines.append(f"- {item.get('title', '')} — {item.get('url', '')}")
    return "\n".join(lines)


@safe_agent_call
def synthesizer_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Combine summaries into a final markdown digest."""

    tracker.set_agent("synthesizer", "running")
    date = state.get("target_date") or today_iso()
    items: List[Dict[str, Any]] = state.get("enriched_items") or state.get("summaries") or []

    if not items:
        digest = f"# AI Digest — {date}\n\nNo relevant items were found today."
        state["final_digest"] = digest
        tracker.set_agent("synthesizer", "idle")
        return state

    try:
        llm = get_synthesizer_llm()
        chain = SYNTHESIZER_PROMPT | llm
        response = chain.invoke({"date": date, "sources": _format_sources(items)})
        digest = response.content if hasattr(response, "content") else str(response)
        digest = str(digest).strip()
        if not digest:
            digest = _fallback_digest(date, items)
    except Exception as exc:  # noqa: BLE001 - LLM may fail
        logger.warning("Synthesizer LLM failed: %s", exc)
        digest = _fallback_digest(date, items)

    logger.info("Synthesizer produced digest (%d chars)", len(digest))
    state["final_digest"] = digest
    tracker.set_agent("synthesizer", "idle")
    return state
