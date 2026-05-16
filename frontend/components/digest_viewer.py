"""Digest viewer component."""

from __future__ import annotations

from datetime import date

import streamlit as st


def render_digest(digest: dict | None, selected_date: date) -> None:
    if digest is None:
        st.info(
            f"No digest stored for {selected_date.isoformat()} yet. "
            "Trigger the pipeline from the sidebar to generate one."
        )
        return
    st.markdown(f"### Digest for {digest['date']}")
    st.caption(f"Items: {digest.get('item_count', 0)} • Trends: {digest.get('trend_summary') or '—'}")
    st.markdown(digest.get("content", ""))
