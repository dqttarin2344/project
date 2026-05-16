"""End-to-end test of the LangGraph orchestrator with stubbed dependencies."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture()
def stubbed_pipeline(monkeypatch):
    """Replace external dependencies (LLM, crawlers, Chroma) with simple stubs."""

    fake_items = [
        {
            "id": "arxiv-1",
            "title": "Paper One",
            "abstract": "A novel approach to AI.",
            "url": "https://example.com/1",
            "source": "arxiv",
            "published_date": "2024-01-15",
            "categories": ["cs.AI"],
        },
        {
            "id": "arxiv-2",
            "title": "Paper Two",
            "abstract": "Another solid contribution.",
            "url": "https://example.com/2",
            "source": "arxiv",
            "published_date": "2024-01-15",
            "categories": ["cs.LG"],
        },
    ]

    import app.agents.crawler as crawler_mod
    import app.agents.filter as filter_mod
    import app.agents.summarizer as summarizer_mod
    import app.agents.rag_enrich as rag_mod
    import app.agents.fact_checker as fact_mod
    import app.agents.synthesizer as synth_mod
    import app.agents.delivery as delivery_mod

    monkeypatch.setattr(crawler_mod, "crawl_arxiv", lambda **kwargs: fake_items)
    monkeypatch.setattr(crawler_mod, "crawl_rss", lambda **kwargs: [])

    class _FakeResponse:
        def __init__(self, content: str):
            self.content = content

    class _FakeChain:
        def __init__(self, content: str):
            self._content = content

        def invoke(self, _: dict) -> _FakeResponse:
            return _FakeResponse(self._content)

    def _filter_chain(_inputs):
        return json.dumps({"score": 8, "reason": "novel"})

    monkeypatch.setattr(
        filter_mod,
        "_score_item",
        lambda item: {"score": 8.0, "reason": "novel"},
    )

    def _fake_summarize(item):
        return {
            "id": item["id"],
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "source": item.get("source", ""),
            "published_date": item.get("published_date"),
            "abstract": item.get("abstract"),
            "relevance_score": 8.0,
            "categories": item.get("categories", []),
            "summary": f"Summary of {item['title']}.",
            "key_points": ["k1", "k2"],
        }

    monkeypatch.setattr(summarizer_mod, "_summarize_item", _fake_summarize)
    monkeypatch.setattr(rag_mod, "similarity_search_with_score", lambda *a, **k: [])
    monkeypatch.setattr(
        fact_mod,
        "_check_item",
        lambda item: {"id": item["id"], "is_valid": True, "issues": []},
    )

    def _fake_synth_llm():
        prompt_pipe = _FakeChain(
            "# AI Digest — 2024-01-15\n\n## Top Trends\n- Trend A\n\n"
            "## Key Papers\n- Paper One — Summary (https://example.com/1)\n"
        )
        return prompt_pipe

    class _FakePromptChain:
        def __or__(self, _other):
            return self

        def invoke(self, _inputs):
            return _FakeResponse(
                "# AI Digest — 2024-01-15\n\n## Top Trends\n- Trend A\n\n"
                "## Key Papers\n- Paper One — Summary (https://example.com/1)\n"
            )

    monkeypatch.setattr(synth_mod, "get_synthesizer_llm", lambda: _FakePromptChain())
    monkeypatch.setattr(synth_mod, "SYNTHESIZER_PROMPT", _FakePromptChain())

    monkeypatch.setattr(delivery_mod, "add_items", lambda items: len(items))
    monkeypatch.setattr(delivery_mod, "_send_telegram", lambda message: None)

    yield


def test_pipeline_runs_end_to_end(stubbed_pipeline, tmp_path, monkeypatch):
    from app.agents.orchestrator import run_pipeline
    from app.config import get_settings
    from app.db import get_digest

    settings = get_settings()
    final_state = run_pipeline(target_date="2024-01-15", sources_config={})

    assert final_state["raw_items"]
    assert final_state["filtered_items"]
    assert final_state["summaries"]
    assert final_state["enriched_items"]
    assert final_state["final_digest"].startswith("# AI Digest")

    digest_file = Path(settings.digests_dir) / "2024-01-15.md"
    assert digest_file.exists()

    record = get_digest("2024-01-15")
    assert record is not None
    assert record["item_count"] == 2
