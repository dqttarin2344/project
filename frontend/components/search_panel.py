"""RAG search panel component."""

from __future__ import annotations

import requests
import streamlit as st


def render_search_panel(api_url: str, headers: dict) -> None:
    st.divider()
    st.subheader("Search past digests")
    query = st.text_input("Ask about prior digests")
    col_k, col_btn = st.columns([1, 1])
    with col_k:
        k = st.slider("Results", min_value=1, max_value=10, value=5)
    with col_btn:
        with_answer = st.checkbox("Generate LLM answer", value=False)

    if not query:
        return

    endpoint = "/search/answer" if with_answer else "/search"
    try:
        response = requests.post(
            f"{api_url}{endpoint}",
            json={"query": query, "k": k},
            headers=headers,
            timeout=60,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        st.error(f"Search failed: {exc}")
        return

    payload = response.json()
    if payload.get("answer"):
        st.markdown("**Answer**")
        st.write(payload["answer"])

    for idx, hit in enumerate(payload.get("results", []), start=1):
        with st.expander(
            f"{idx}. {hit['metadata'].get('title', 'Untitled')} "
            f"(score={hit.get('score', 0):.2f})"
        ):
            st.markdown(hit.get("content", ""))
            url = hit["metadata"].get("url")
            if url:
                st.markdown(f"[Source]({url})")
