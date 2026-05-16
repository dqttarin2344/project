"""RSS feed crawler."""

from __future__ import annotations

from typing import Any, Dict, List

import feedparser
from bs4 import BeautifulSoup

from app.crawlers.base import BaseCrawler
from app.utils.helpers import parse_date, stable_id, truncate
from app.utils.logger import setup_logger

logger = setup_logger("rss_crawler")


def _clean_html(html: str) -> str:
    if not html:
        return ""
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)


class RSSCrawler(BaseCrawler):
    """Fetch entries from a list of RSS/Atom feed URLs."""

    source_name = "rss"

    def crawl(self, feeds: List[str] | None = None, **_: Any) -> List[Dict[str, Any]]:
        feeds = feeds or []
        items: List[Dict[str, Any]] = []
        for url in feeds:
            try:
                parsed = feedparser.parse(url)
            except Exception as exc:  # noqa: BLE001
                logger.warning("RSS parse failed for %s: %s", url, exc)
                continue
            feed_title = parsed.feed.get("title", url) if parsed.feed else url
            for entry in parsed.entries:
                link = entry.get("link", "")
                if not link:
                    continue
                summary = _clean_html(
                    entry.get("summary") or entry.get("description") or ""
                )
                published = entry.get("published") or entry.get("updated") or ""
                items.append(
                    {
                        "id": f"rss-{stable_id(link)}",
                        "title": (entry.get("title") or "Untitled").strip(),
                        "abstract": truncate(summary, 2000),
                        "url": link,
                        "source": "rss",
                        "feed": feed_title,
                        "published_date": parse_date(published),
                        "authors": [entry.get("author")] if entry.get("author") else [],
                        "categories": [t.term for t in entry.get("tags", []) if hasattr(t, "term")],
                    }
                )
            logger.info("RSS %s -> %d entries", url, len(parsed.entries))
        return items


def crawl_rss(feed_urls: List[str]) -> List[Dict[str, Any]]:
    """Functional wrapper used by the crawler agent."""

    return RSSCrawler().crawl(feeds=feed_urls)
