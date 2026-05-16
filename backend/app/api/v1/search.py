"""RAG search endpoint backed by Chroma."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter

from app.chains.rag_chain import search as run_search
from app.models.schemas import SearchHit, SearchRequest, SearchResponse

router = APIRouter(tags=["search"])


def _build_filters(payload: SearchRequest) -> Dict[str, Any] | None:
    if not payload.filters:
        return None
    filters: Dict[str, Any] = {}
    f = payload.filters
    if f.date_from and f.date_to:
        filters["date"] = {"$gte": f.date_from, "$lte": f.date_to}
    elif f.date_from:
        filters["date"] = {"$gte": f.date_from}
    elif f.date_to:
        filters["date"] = {"$lte": f.date_to}
    if f.source:
        filters["source"] = f.source
    if f.category:
        filters["category"] = f.category
    return filters or None


@router.post("/search", response_model=SearchResponse)
async def search_endpoint(payload: SearchRequest) -> SearchResponse:
    """Run a similarity search and optionally an LLM-grounded answer."""

    filters = _build_filters(payload)
    result = run_search(payload.query, k=payload.k, filters=filters, answer=False)
    return SearchResponse(
        query=result["query"],
        answer=result.get("answer"),
        results=[SearchHit(**hit) for hit in result["results"]],
    )


@router.post("/search/answer", response_model=SearchResponse)
async def search_with_answer(payload: SearchRequest) -> SearchResponse:
    """Same as `/search` but also returns an LLM-generated answer."""

    filters = _build_filters(payload)
    result = run_search(payload.query, k=payload.k, filters=filters, answer=True)
    return SearchResponse(
        query=result["query"],
        answer=result.get("answer"),
        results=[SearchHit(**hit) for hit in result["results"]],
    )
