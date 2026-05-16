"""Streamlit UI for the AI Digest backend."""

from __future__ import annotations

import os
from datetime import date

import requests
import streamlit as st
from dotenv import load_dotenv

from components.digest_viewer import render_digest
from components.search_panel import render_search_panel
from components.sidebar import render_sidebar

load_dotenv()

API_URL = os.environ.get("API_URL", "http://localhost:8000")
API_KEY = os.environ.get("API_KEY", "")


def _auth_headers() -> dict:
    if not API_KEY or API_KEY == "change-me-to-a-secret-key":
        return {}
    return {"Authorization": f"Bearer {API_KEY}"}


def fetch_digest(target_date: date) -> dict | None:
    try:
        response = requests.get(
            f"{API_URL}/digest/{target_date.isoformat()}",
            headers=_auth_headers(),
            timeout=10,
        )
    except requests.RequestException as exc:
        st.error(f"Backend unreachable: {exc}")
        return None
    if response.status_code == 404:
        return None
    if response.status_code >= 400:
        st.error(f"API error {response.status_code}: {response.text}")
        return None
    return response.json()


def trigger_pipeline(target_date: date) -> None:
    try:
        response = requests.post(
            f"{API_URL}/webhook/digest",
            json={"target_date": target_date.isoformat()},
            headers=_auth_headers(),
            timeout=10,
        )
        response.raise_for_status()
        st.success(f"Pipeline started: job {response.json().get('job_id')}")
    except requests.RequestException as exc:
        st.error(f"Failed to trigger pipeline: {exc}")


def fetch_agents_status() -> dict | None:
    try:
        response = requests.get(
            f"{API_URL}/agents/status",
            headers=_auth_headers(),
            timeout=5,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def main() -> None:
    st.set_page_config(page_title="AI Digest", page_icon="🧠", layout="wide")
    selected_date, run_now = render_sidebar(API_URL)

    if run_now:
        trigger_pipeline(selected_date)

    col_digest, col_status = st.columns([3, 1], gap="large")

    with col_digest:
        st.title("AI Digest")
        st.caption("Daily AI research digest with local LLMs and ChromaDB-powered RAG")
        digest = fetch_digest(selected_date)
        render_digest(digest, selected_date)
        render_search_panel(API_URL, _auth_headers())

    with col_status:
        st.subheader("Agents")
        status = fetch_agents_status()
        if status is None:
            st.info("Backend not reachable")
        else:
            st.caption(f"Orchestrator: **{status.get('orchestrator', '?')}**")
            for name, info in status.get("agents", {}).items():
                badge = "🟢" if info.get("status") == "running" else "⚪"
                st.write(f"{badge} {name}: {info.get('status')}")
            last_run = status.get("last_run")
            if last_run:
                st.caption(f"Last run: {last_run}")


if __name__ == "__main__":
    main()
