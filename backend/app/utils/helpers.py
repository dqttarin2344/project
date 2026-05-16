"""Generic helper utilities."""

from __future__ import annotations

import hashlib
import json
import re
import traceback
from datetime import date, datetime
from functools import wraps
from typing import Any, Callable


def stable_id(value: str) -> str:
    """Return a deterministic short hash for a string."""

    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:16]


def today_iso() -> str:
    """ISO-formatted current date."""

    return date.today().isoformat()


def parse_date(value: str | datetime | date | None) -> str:
    """Normalize a value into an ISO date string (YYYY-MM-DD)."""

    if value is None:
        return today_iso()
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return today_iso()
    # Try common formats
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(text[: len(fmt) + 2], fmt).date().isoformat()
        except ValueError:
            continue
    # Try fromisoformat with truncation
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return today_iso()


_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


def extract_json(text: str) -> dict[str, Any] | None:
    """Best-effort JSON extraction from a free-form LLM response."""

    if not text:
        return None
    text = text.strip()
    # Strip markdown code fences
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_BLOCK.search(text)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None


def safe_agent_call(func: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """Decorator that records any exception inside `state['errors']`."""

    @wraps(func)
    def wrapper(state: dict[str, Any]) -> dict[str, Any]:
        try:
            return func(state)
        except Exception as exc:  # noqa: BLE001 - surface to state
            errors = state.setdefault("errors", [])
            errors.append(
                {
                    "agent": func.__name__,
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                }
            )
            return state

    return wrapper


def dedupe_by_key(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """Deduplicate dictionaries by a key, preserving order."""

    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in items:
        value = item.get(key)
        if not value:
            continue
        if value in seen:
            continue
        seen.add(value)
        result.append(item)
    return result


def truncate(text: str | None, max_chars: int = 800) -> str:
    """Truncate `text` to at most `max_chars` characters."""

    if not text:
        return ""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"
