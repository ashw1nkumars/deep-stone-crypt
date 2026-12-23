"""Turn a flat event list into a structured trace of what worked.

The heuristics here are deliberately simple and explainable: steps follow human turns,
dead ends are failed calls followed by a changed call that succeeded, and corrections
are recognised by phrasing.
"""

from __future__ import annotations

import re
from collections import Counter

from deep_stone_crypt.commands import is_trivial, is_verification, program
from deep_stone_crypt.events import Event, ToolResult
from deep_stone_crypt.trace import Action, DeadEnd, Step, Trace

_EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
_READ_TOOLS = {"Read", "LS", "NotebookRead"}
_SEARCH_TOOLS = {"Grep", "Glob"}
_NOISE_PREFIXES = (
    "<command-",
    "<local-command",
    "<system-reminder",
    "[Request interrupted",
    "Caveat:",
)
_ACK = re.compile(
    r"^\W*(thanks|thank you|thx|great|perfect|nice|good|looks good|lgtm|ok|okay|cool|yes|yep"
    r"|awesome|done|nice work)\b[\w\s,.!'-]{0,30}$",
    re.I,
)
_CORRECTION_START = re.compile(
    r"^\W*(no|nope|wrong|stop|wait|actually|don't|do not|dont|never|not that|that's not|"
    r"that is not|undo|revert|instead)\b",
    re.I,
)
_CORRECTION_ANYWHERE = re.compile(
    r"\b(instead of|rather than|don't use|do not use|should be|i said|i meant|always use|"
    r"never use|please don't|please do not|prefer|not the right)\b",
    re.I,
)
_LEADING_INTERJECTION = re.compile(r"^\W*(no|nope|wait|actually|stop|wrong)\b[\s,.:;!-]*", re.I)
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_ERROR_HINT = re.compile(
    r"error|not found|no such|failed|denied|cannot|invalid|unable|exception", re.I
)
_EXIT_CODE = re.compile(r"^Exit code (\d+)", re.I)
_LOOKAHEAD = 6


def analyze(events: list[Event]) -> Trace:
    trace = Trace(cwd=_dominant_cwd(events))
    results = {r.tool_use_id: r for e in events for r in e.tool_results}
    step: Step | None = None
    for event in events:
        if event.is_human_turn:
            text = event.text.strip()
            if text.startswith(_NOISE_PREFIXES):
                continue
            if step is not None and _is_correction(text):
                step.corrections.append(_clip(text, 300))
                continue
            if _ACK.match(text) and len(text) < 60:
                continue
            step = Step(intent=_clip(_first_sentences(text), 240))
            trace.steps.append(step)
        elif event.role == "assistant" and step is not None:
            if event.text.strip():
                step.outcome = _clip(event.text.strip(), 300)
            for use in event.tool_uses:
                step.actions.append(_action(use.name, use.input, results.get(use.id), trace.cwd))
    _finish(trace)
    return trace


def _finish(trace: Trace) -> None:
    trace.goal = trace.steps[0].intent if trace.steps else ""
    all_actions = [a for s in trace.steps for a in s.actions]
    trace.dead_ends = _dead_ends(trace.steps)
    trace.preferences = _unique(_preference(c) for s in trace.steps for c in s.corrections)
    trace.files = _unique(a.detail for a in all_actions if a.kind == "edit" and a.ok and a.detail)
    commands = [a for a in all_actions if a.kind == "command" and a.ok and a.detail]
    trace.commands = _unique(a.detail for a in commands if not is_trivial(a.detail))
    trace.verification = _verification(all_actions)


def _action(name: str, args: dict, result: ToolResult | None, cwd: str) -> Action:
    if name == "Bash":
        kind, detail = "command", _relative(str(args.get("command", "")).strip(), cwd)
    elif name in _EDIT_TOOLS:
        kind, detail = (
            "edit",
            _relative(str(args.get("file_path") or args.get("notebook_path") or ""), cwd),
        )
    elif name in _READ_TOOLS:
        kind, detail = "read", _relative(str(args.get("file_path") or args.get("path") or ""), cwd)
    elif name in _SEARCH_TOOLS:
        kind, detail = "search", str(args.get("pattern", ""))
    else:
        kind, detail = "other", name
    ok, error = True, ""
    if result is not None:
        content = _ANSI.sub("", result.content)
        code = _EXIT_CODE.match(content)
        ok = not result.is_error and not (code and code.group(1) != "0")
        if not ok:
            error = _error_line(content)
    return Action(tool=name, kind=kind, detail=detail, ok=ok, error=error)


def _dead_ends(steps: list[Step]) -> list[DeadEnd]:
    found: list[DeadEnd] = []
    for step in steps:
        actions = step.actions
        used: set[int] = set()
        for i, bad in enumerate(actions):
            if bad.ok or i in used or bad.kind not in {"command", "edit"} or not bad.detail:
                continue
            for j in range(i + 1, min(i + 1 + _LOOKAHEAD, len(actions))):
                good = actions[j]
                if j in used or not good.ok or good.kind != bad.kind:
                    continue
                if not _same_target(bad, good) or _is_plain_retry(bad, good):
                    continue
                used.update({i, j})
                found.append(DeadEnd(bad.detail, good.detail, bad.error, bad.kind))
                break
    return _dedupe_dead_ends(found)


def _is_plain_retry(bad: Action, good: Action) -> bool:
    return bad.kind == "command" and bad.detail == good.detail


def _same_target(bad: Action, good: Action) -> bool:
    if bad.kind == "edit":
        return bad.detail == good.detail
    return program(bad.detail) == program(good.detail)


def _dedupe_dead_ends(items: list[DeadEnd]) -> list[DeadEnd]:
    seen: set[tuple[str, str]] = set()
    out = []
    for item in items:
        key = (item.failed, item.worked)
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def _verification(actions: list[Action]) -> list[str]:
    last_edit = max((i for i, a in enumerate(actions) if a.kind == "edit" and a.ok), default=-1)
    candidates = [
        (i, a.detail)
        for i, a in enumerate(actions)
        if a.kind == "command" and a.ok and is_verification(a.detail)
    ]
    after = [c for c in candidates if c[0] > last_edit]
    chosen = after or candidates[-1:]
    latest: dict[str, str] = {}
    for _, command in chosen:
        latest[program(command)] = command
    return list(latest.values())


def _is_correction(text: str) -> bool:
    return bool(_CORRECTION_START.match(text) or _CORRECTION_ANYWHERE.search(text))


def _preference(correction: str) -> str:
    text = _LEADING_INTERJECTION.sub("", _first_sentences(correction, 2)).strip()
    text = _clip(text, 200)
    return text[:1].upper() + text[1:] if text else ""


def _first_sentences(text: str, count: int = 2) -> str:
    flat = " ".join(text.split())
    parts = re.split(r"(?<=[.!?])\s+", flat)
    return " ".join(parts[:count])


def _error_line(content: str) -> str:
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    lines = [ln for ln in lines if not _EXIT_CODE.match(ln)]
    for line in lines:
        if _ERROR_HINT.search(line):
            return _clip(line, 160)
    return _clip(lines[0], 160) if lines else ""


def _relative(value: str, cwd: str) -> str:
    if not cwd or not value:
        return value
    root = cwd.rstrip("/")
    value = value.replace(root + "/", "")
    return "." if value == root else re.sub(rf"{re.escape(root)}(?=\s|$)", ".", value)


def _dominant_cwd(events: list[Event]) -> str:
    counts = Counter(e.cwd for e in events if e.cwd)
    return counts.most_common(1)[0][0] if counts else ""


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def _unique(items) -> list[str]:
    out: list[str] = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out
