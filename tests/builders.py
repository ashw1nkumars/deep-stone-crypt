"""Helpers to write synthetic transcripts by hand without repeating JSON boilerplate."""

from __future__ import annotations

import itertools
import json

from deep_stone_crypt.events import Event
from deep_stone_crypt.reader import parse_lines

_ids = itertools.count(1)


def user(text: str, cwd: str = "/work/shop") -> dict:
    return {"type": "user", "cwd": cwd, "message": {"role": "user", "content": text}}


def say(text: str, *calls: dict, cwd: str = "/work/shop") -> dict:
    blocks: list[dict] = [{"type": "text", "text": text}] if text else []
    blocks.extend(calls)
    return {"type": "assistant", "cwd": cwd, "message": {"role": "assistant", "content": blocks}}


def call(name: str, **args) -> dict:
    return {"type": "tool_use", "id": f"toolu_{next(_ids):04d}", "name": name, "input": args}


def result(use: dict, content: str = "", *, error: bool = False) -> dict:
    block = {
        "type": "tool_result",
        "tool_use_id": use["id"],
        "content": content,
        "is_error": error,
    }
    return {"type": "user", "message": {"role": "user", "content": [block]}}


def to_events(*lines: dict) -> list[Event]:
    events, _ = parse_lines(json.dumps(line) for line in lines)
    return events
