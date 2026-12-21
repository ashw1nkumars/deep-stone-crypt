"""Normalized transcript events. Everything downstream works on these, never on raw JSON."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolUse:
    id: str
    name: str
    input: dict[str, Any]


@dataclass(frozen=True)
class ToolResult:
    tool_use_id: str
    content: str
    is_error: bool = False


@dataclass(frozen=True)
class Event:
    """One user or assistant message with its blocks flattened."""

    role: str
    uuid: str = ""
    timestamp: str = ""
    cwd: str = ""
    text: str = ""
    tool_uses: tuple[ToolUse, ...] = ()
    tool_results: tuple[ToolResult, ...] = ()

    @property
    def is_human_turn(self) -> bool:
        """A user message that carries typed text rather than only tool output."""
        return self.role == "user" and bool(self.text.strip()) and not self.tool_results


@dataclass
class ReadStats:
    lines: int = 0
    events: int = 0
    malformed: int = 0
    sidechain: int = 0
    meta: int = 0
    ignored_types: dict[str, int] = field(default_factory=dict)

    @property
    def skipped(self) -> int:
        return self.malformed + self.sidechain + self.meta + sum(self.ignored_types.values())

    def summary(self) -> str:
        parts = [f"{self.lines} lines", f"{self.events} events"]
        if self.malformed:
            parts.append(f"{self.malformed} malformed")
        if self.sidechain:
            parts.append(f"{self.sidechain} sidechain")
        if self.meta:
            parts.append(f"{self.meta} meta")
        ignored = sum(self.ignored_types.values())
        if ignored:
            parts.append(f"{ignored} of other types")
        return ", ".join(parts)
