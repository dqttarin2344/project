"""Streamlit sidebar component."""

from __future__ import annotations

from datetime import date

import streamlit as st


def render_sidebar(api_url: str) -> tuple[date, bool]:
    """Render the sidebar and return (selected_date, run_now)."""

    st.sidebar.title("AI Digest")
    st.sidebar.caption(f"Backend: `{api_url}`")
    selected = st.sidebar.date_input("Select digest date", value=date.today())
    run_now = st.sidebar.button("Trigger pipeline", use_container_width=True)
    st.sidebar.divider()
    st.sidebar.markdown(
        "**Stack**\n"
        "- FastAPI + LangGraph\n"
        "- ChromaDB + sentence-transformers\n"
        "- Ollama (Mistral 7B / Qwen 2.5 14B)\n"
        "- SQLite metadata store"
    )
    return selected, run_now
