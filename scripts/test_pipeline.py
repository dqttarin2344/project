"""Run the full digest pipeline end-to-end against a real Ollama server."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure backend/ is importable
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.orchestrator import run_pipeline  # noqa: E402
from app.utils.helpers import today_iso  # noqa: E402


def main() -> None:
    target_date = today_iso()
    print(f"Running pipeline for {target_date}...")
    final_state = run_pipeline(target_date=target_date)
    print(f"Raw items: {len(final_state.get('raw_items', []))}")
    print(f"Filtered: {len(final_state.get('filtered_items', []))}")
    print(f"Summarized: {len(final_state.get('summaries', []))}")
    print(f"Enriched: {len(final_state.get('enriched_items', []))}")
    if final_state.get("errors"):
        print("Errors:")
        print(json.dumps(final_state["errors"], indent=2)[:1000])
    print(f"Digest saved to: {final_state.get('digest_path', '?')}")


if __name__ == "__main__":
    main()
