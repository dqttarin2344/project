"""Tests for the RAG chain (with Chroma stubbed)."""

from __future__ import annotations

from langchain_core.documents import Document


def test_search_returns_hits(monkeypatch):
    import app.chains.rag_chain as rag

    fake_docs = [
        (Document(page_content="LLMs are advancing", metadata={"title": "X", "url": "u"}), 0.12),
    ]
    monkeypatch.setattr(rag, "similarity_search_with_score", lambda *a, **k: fake_docs)

    result = rag.search("recent LLM trends", k=3)
    assert result["query"] == "recent LLM trends"
    assert len(result["results"]) == 1
    assert result["results"][0]["metadata"]["title"] == "X"
