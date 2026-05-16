"""Initialize the SQLite database schema."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure backend/ is on the path when run from repo root
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db import init_db  # noqa: E402


def main() -> None:
    init_db()
    print("✅ Database initialized successfully")


if __name__ == "__main__":
    main()
