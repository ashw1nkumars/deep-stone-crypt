"""Deterministic SKILL.md renderer.

Frontmatter follows the Agent Skills format: `name` (lowercase letters, digits, hyphens,
at most 64 characters) and `description` (at most 1024 characters).
"""

from __future__ import annotations

import json
import re

from deep_stone_crypt.commands import is_trivial
from deep_stone_crypt.trace import Step, Trace

NAME_MAX = 64
DESCRIPTION_MAX = 1024
_STOPWORDS = {
    "a", "an", "the", "to", "of", "for", "and", "or", "in", "on", "at", "it", "is", "this",
    "that", "with", "my", "our", "we", "i", "you", "please", "can", "could", "would", "will",
    "should", "need", "want", "so", "be", "do", "me", "us", "now", "then", "just", "some",
}  # fmt: skip
_LEAD_IN = re.compile(
    r"^\W*(?:(?:please|now|ok|okay|so|hey|next|then|also|and)\b[\s,]*|"
    r"(?:can|could|would|will) you\b[\s,]*(?:please\b[\s,]*)?|"
    r"i (?:want|need|would like) (?:you )?to\b[\s,]*|let'?s\b[\s,]*|"
    r"we (?:need|should) to?\b[\s,]*)+",
    re.I,
)
_MAX_COMMANDS = 15
_MAX_STEP_ITEMS = 5


def slugify(text: str, fallback: str = "session-skill") -> str:
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOPWORDS]
    slug = "-".join(words[:5])[:NAME_MAX].strip("-")
    return slug or fallback


def render_skill(trace: Trace, name: str | None = None) -> str:
    name = name or slugify(trace.goal)
    goal = _imperative(trace.goal) or "Repeat the workflow from a finished session."
    sections = [
        _frontmatter(name, _description(goal)),
        f"# {goal.rstrip('.!?')}",
        _when_to_use(trace, goal),
        _steps(trace),
        _commands(trace),
        _pitfalls(trace),
        _verification(trace),
    ]
    return "\n\n".join(part for part in sections if part).rstrip() + "\n"


def _frontmatter(name: str, description: str) -> str:
    return f"---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---"


def _description(goal: str) -> str:
    text = f"{goal.rstrip('.!?')}. Use when a similar task comes up. Covers the steps that worked, "
    text += "the commands, the pitfalls to avoid and how to verify the result."
    text = text.replace("<", "[").replace(">", "]")
    return text if len(text) <= DESCRIPTION_MAX else text[: DESCRIPTION_MAX - 3].rstrip() + "..."


def _when_to_use(trace: Trace, goal: str) -> str:
    lines = [
        "## When to use",
        "",
        f"- A request looks like this one: {goal.rstrip('.!?').lower()}.",
    ]
    if trace.files:
        shown = ", ".join(f"`{f}`" for f in trace.files[:6])
        lines.append(f"- The change touches files such as {shown}.")
    return "\n".join(lines)


def _steps(trace: Trace) -> str:
    steps = [s for s in trace.steps if s.actions]
    if not steps:
        return ""
    dead = {d.failed for d in trace.dead_ends}
    lines = ["## Steps", ""]
    for number, step in enumerate(steps, 1):
        lines.append(f"{number}. {_imperative(step.intent).rstrip('.!?')}.")
        lines.extend(f"   - {item}" for item in _step_items(step, dead))
    return "\n".join(lines)


def _step_items(step: Step, dead: set[str]) -> list[str]:
    items: list[str] = []
    reads = step.of_kind("read")[:3]
    if reads:
        items.append("Read " + _code_list(reads) + " first.")
    edits = step.of_kind("edit")
    if edits:
        items.append("Change " + _code_list(edits[:_MAX_STEP_ITEMS]) + ".")
    commands = [c for c in step.of_kind("command") if c not in dead and not is_trivial(c)]
    items.extend(f"Run `{c}`." for c in commands[:_MAX_STEP_ITEMS])
    items.extend(f"Preference: {_sentence(c)}" for c in step.corrections[:2])
    return items


def _commands(trace: Trace) -> str:
    commands = [c for c in trace.commands if c not in trace.verification]
    if not commands:
        return ""
    body = "\n".join(commands[:_MAX_COMMANDS])
    return f"## Commands\n\n```bash\n{body}\n```"


def _pitfalls(trace: Trace) -> str:
    lines: list[str] = []
    for dead in trace.dead_ends:
        reason = f" ({dead.error})" if dead.error else ""
        if dead.kind == "edit":
            lines.append(
                f"- Edits to `{dead.failed}` can fail{reason}; read the file again before editing."
            )
        else:
            lines.append(f"- `{dead.failed}` fails{reason}. Use `{dead.worked}` instead.")
    lines.extend(f"- {p}" for p in trace.preferences)
    if not lines:
        return ""
    return "## Pitfalls\n\n" + "\n".join(lines)


def _verification(trace: Trace) -> str:
    if not trace.verification:
        return ""
    body = "\n".join(trace.verification)
    return (
        "## Verification\n\nRun these after the last change and confirm they pass:\n\n"
        f"```bash\n{body}\n```"
    )


def _imperative(text: str) -> str:
    text = " ".join(text.split())
    stripped = _LEAD_IN.sub("", text).strip()
    return stripped[:1].upper() + stripped[1:] if stripped else text


def _sentence(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _code_list(items: list[str]) -> str:
    return ", ".join(f"`{i}`" for i in items)
