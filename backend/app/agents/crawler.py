"""Agent 1: Crawler — collect raw items from configured sources."""

from __future__ import annotations

from typing import Any, Dict, List

from app.agents.status import tracker
from app.config import get_settings
from app.crawlers.arxiv_crawler import crawl_arxiv
from app.crawlers.rss_crawler import crawl_rss
from app.utils.helpers import dedupe_by_key, safe_agent_call
from app.utils.logger import setup_logger

logger = setup_logger("agent.crawler")


@safe_agent_call
def crawler_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Aggregate items from ArXiv + RSS based on `sources_config`."""

    tracker.set_agent("crawler", "running")
    settings = get_settings()
    sources_config: Dict[str, Any] = state.get("sources_config") or {}

    items: List[Dict[str, Any]] = []

    arxiv_cfg = sources_config.get("arxiv")
    if arxiv_cfg is None:
        arxiv_cfg = {
            "categories": settings.arxiv_categories_list,
            "max_results": settings.arxiv_max_results,
        }
    if arxiv_cfg:
        categories = arxiv_cfg.get("categories") or settings.arxiv_categories_list
        max_results = int(arxiv_cfg.get("max_results", settings.arxiv_max_results))
        items.extend(crawl_arxiv(categories=categories, max_results=max_results))

    rss_cfg = sources_config.get("rss")
    if rss_cfg is None and settings.rss_feeds_list:
        rss_cfg = {"feeds": settings.rss_feeds_list}
    if rss_cfg:
        feeds = rss_cfg.get("feeds") or settings.rss_feeds_list
        if feeds:
            items.extend(crawl_rss(feed_urls=feeds))

    deduped = dedupe_by_key(items, key="url")
    logger.info(
        "Crawler collected %d raw / %d deduped items", len(items), len(deduped)
    )

    state["raw_items"] = deduped
    tracker.set_agent("crawler", "idle")
    return state
