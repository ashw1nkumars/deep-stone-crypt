"""Tolerant JSONL transcript reader.

The transcript schema is not a stable contract, so every access is defensive: an
unexpected line is counted and skipped, never raised.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from deep_stone_crypt.events import Event, ReadStats, ToolResult, ToolUse

_ROLES = {"user", "assistant"}


class TranscriptError(Exception):
    """The file cannot be read at all (missing, unreadable)."""


def read_transcript(path: str | Path) -> tuple[list[Event], ReadStats]:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return parse_lines(handle)
    except OSError as exc:
        raise TranscriptError(f"cannot read {path}: {exc.strerror or exc}") from exc


def parse_lines(lines: Iterable[str]) -> tuple[list[Event], ReadStats]:
    stats = ReadStats()
    events: list[Event] = []
    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        stats.lines += 1
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            stats.malformed += 1
            continue
        if not isinstance(obj, dict):
            stats.malformed += 1
            continue
        kind = obj.get("type")
        if kind not in _ROLES:
            label = kind if isinstance(kind, str) else "unknown"
            stats.ignored_types[label] = stats.ignored_types.get(label, 0) + 1
            continue
        if obj.get("isSidechain") is True:
            stats.sidechain += 1
            continue
        if obj.get("isMeta") is True:
            stats.meta += 1
            continue
        event = _to_event(kind, obj)
        if event is None:
            stats.malformed += 1
            continue
        events.append(event)
        stats.events += 1
    return events, stats


def _to_event(role: str, obj: dict[str, Any]) -> Event | None:
    message = obj.get("message")
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    texts: list[str] = []
    uses: list[ToolUse] = []
    results: list[ToolResult] = []
    if isinstance(content, str):
        texts.append(content)
    elif isinstance(content, list):
        for block in content:
            if not isinstance(block, dict):
                continue
            btype = block.get("type")
            if btype == "text" and isinstance(block.get("text"), str):
                texts.append(block["text"])
            elif btype == "tool_use":
                use = _tool_use(block)
                if use:
                    uses.append(use)
            elif btype == "tool_result":
                results.append(_tool_result(block))
    else:
        return None
    return Event(
        role=role,
        uuid=_str(obj.get("uuid")),
        timestamp=_str(obj.get("timestamp")),
        cwd=_str(obj.get("cwd")),
        text="\n".join(t for t in texts if t),
        tool_uses=tuple(uses),
        tool_results=tuple(results),
    )


def _tool_use(block: dict[str, Any]) -> ToolUse | None:
    name = block.get("name")
    if not isinstance(name, str) or not name:
        return None
    args = block.get("input")
    return ToolUse(
        id=_str(block.get("id")),
        name=name,
        input=args if isinstance(args, dict) else {},
    )


def _tool_result(block: dict[str, Any]) -> ToolResult:
    content = block.get("content")
    if isinstance(content, list):
        content = "\n".join(
            part.get("text", "") for part in content if isinstance(part, dict) and part.get("text")
        )
    return ToolResult(
        tool_use_id=_str(block.get("tool_use_id")),
        content=content if isinstance(content, str) else "",
        is_error=block.get("is_error") is True,
    )


def _str(value: object) -> str:
    return value if isinstance(value, str) else ""
