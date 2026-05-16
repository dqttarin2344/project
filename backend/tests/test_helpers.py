"""Unit tests for utility helpers."""

from __future__ import annotations

from app.utils.helpers import (
    dedupe_by_key,
    extract_json,
    parse_date,
    safe_agent_call,
    stable_id,
    truncate,
)


def test_stable_id_is_deterministic():
    assert stable_id("hello") == stable_id("hello")
    assert stable_id("hello") != stable_id("world")
    assert len(stable_id("hello")) == 16


def test_parse_date_handles_iso_and_datetime():
    assert parse_date("2024-01-15") == "2024-01-15"
    assert parse_date("2024-01-15T12:00:00Z") == "2024-01-15"
    assert parse_date("") != ""


def test_extract_json_finds_object_in_messy_text():
    text = 'Sure, here you go:\n```json\n{"score": 8, "reason": "novel"}\n```'
    parsed = extract_json(text)
    assert parsed == {"score": 8, "reason": "novel"}


def test_extract_json_handles_garbage():
    assert extract_json("not a json") is None


def test_dedupe_by_key_preserves_order():
    items = [
        {"url": "a"},
        {"url": "b"},
        {"url": "a"},
        {"url": "c"},
    ]
    assert [i["url"] for i in dedupe_by_key(items, "url")] == ["a", "b", "c"]


def test_truncate_keeps_short_strings():
    assert truncate("hello", 100) == "hello"
    assert truncate("hello world", 5).startswith("hell")


def test_safe_agent_call_captures_errors():
    @safe_agent_call
    def boom(state):
        raise RuntimeError("boom")

    state = {"errors": []}
    result = boom(state)
    assert result["errors"]
    assert result["errors"][0]["error"] == "boom"
