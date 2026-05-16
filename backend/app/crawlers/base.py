"""Base crawler protocol."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseCrawler(ABC):
    """All crawlers must return a list of normalized item dicts."""

    source_name: str = "unknown"

    @abstractmethod
    def crawl(self, **kwargs: Any) -> List[Dict[str, Any]]:
        """Fetch items and return them as a list of dicts."""
