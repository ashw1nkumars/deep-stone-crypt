"""Result types of the trace analysis."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Action:
    tool: str
    kind: str  # command, read, search, edit or other
    detail: str
    ok: bool = True
    error: str = ""
    invocation: bool = False  # the call itself was wrong, not the code it ran


@dataclass
class DeadEnd:
    """An approach that failed, the form that worked instead, and why it failed."""

    failed: str
    worked: str
    error: str
    kind: str = "command"


@dataclass
class Step:
    intent: str
    actions: list[Action] = field(default_factory=list)
    corrections: list[str] = field(default_factory=list)
    abandoned: list[Action] = field(default_factory=list)
    outcome: str = ""

    def of_kind(self, kind: str, *, ok_only: bool = True) -> list[str]:
        seen: list[str] = []
        for action in self.actions:
            if action.kind == kind and (action.ok or not ok_only) and action.detail not in seen:
                seen.append(action.detail)
        return seen


@dataclass
class Trace:
    goal: str = ""
    cwd: str = ""
    steps: list[Step] = field(default_factory=list)
    dead_ends: list[DeadEnd] = field(default_factory=list)
    preferences: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    verification: list[str] = field(default_factory=list)
