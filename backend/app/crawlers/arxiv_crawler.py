"""ArXiv paper crawler."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import arxiv

from app.crawlers.base import BaseCrawler
from app.utils.helpers import parse_date, stable_id
from app.utils.logger import setup_logger

logger = setup_logger("arxiv_crawler")


class ArxivCrawler(BaseCrawler):
    """Fetch recent papers from ArXiv categories."""

    source_name = "arxiv"

    def crawl(
        self,
        categories: Optional[List[str]] = None,
        max_results: int = 20,
        **_: Any,
    ) -> List[Dict[str, Any]]:
        categories = categories or ["cs.AI"]
        query = " OR ".join(f"cat:{cat}" for cat in categories)
        logger.info("ArXiv query=%s max_results=%d", query, max_results)

        client = arxiv.Client(page_size=min(max_results, 100), delay_seconds=3, num_retries=2)
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
        )

        papers: List[Dict[str, Any]] = []
        try:
            for result in client.results(search):
                paper_id = result.entry_id.rsplit("/", 1)[-1]
                papers.append(
                    {
                        "id": f"arxiv-{paper_id}",
                        "title": result.title.strip(),
                        "abstract": result.summary.strip(),
                        "url": result.pdf_url or result.entry_id,
                        "source": "arxiv",
                        "published_date": parse_date(result.published),
                        "authors": [a.name for a in result.authors],
                        "categories": list(result.categories),
                    }
                )
        except Exception as exc:  # noqa: BLE001 - network errors
            logger.warning("ArXiv crawl failed: %s", exc)

        logger.info("ArXiv returned %d papers", len(papers))
        return papers


def crawl_arxiv(
    categories: List[str],
    max_results: int = 20,
    **kwargs: Any,
) -> List[Dict[str, Any]]:
    """Functional wrapper used by the crawler agent."""

    return ArxivCrawler().crawl(
        categories=categories, max_results=max_results, **kwargs
    )
