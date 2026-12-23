"""Deterministic SKILL.md renderer.

Frontmatter follows the Agent Skills format: `name` (lowercase letters, digits, hyphens,
at most 64 characters) and `description` (at most 1024 characters).
"""

from __future__ import annotations

import json
import re

from deep_stone_crypt.commands import is_trivial, is_verification
from deep_stone_crypt.trace import Step, Trace

NAME_MAX = 64
DESCRIPTION_MAX = 1024
_STOPWORDS = {
    "a", "an", "the", "to", "of", "for", "and", "or", "in", "on", "at", "it", "is", "this",
    "that", "with", "my", "our", "we", "i", "you", "please", "can", "could", "would", "will",
    "should", "need", "want", "so", "be", "do", "me", "us", "now", "then", "just", "some",
}  # fmt: skip
_LEAD_IN = re.compile(
    r"^\W*(?:(?:please|now|ok|okay|so|hey|next|then|also|and|additionally|btw)\b[\s,]*|"
    r"one more thing\b[\s:,]*|"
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
    goal = _imperative(_first_sentence(trace.goal)) or "Repeat the workflow from a finished session"
    goal = goal.rstrip(".!?")
    name = name or slugify(goal)
    sections = [
        _frontmatter(name, _description(goal, trace)),
        f"# {goal}",
        _when_to_use(trace, goal),
        _steps(trace),
        _commands(trace),
        _pitfalls(trace),
        _verification(trace),
    ]
    return "\n\n".join(part for part in sections if part).rstrip() + "\n"


def _frontmatter(name: str, description: str) -> str:
    return f"---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---"


def _description(goal: str, trace: Trace) -> str:
    text = f"{goal}. Use when a similar task comes up. "
    if trace.files:
        text += f"Last time it touched {', '.join(trace.files[:3])}. "
    text += "Covers the steps that worked, the commands, the pitfalls to avoid and how to verify."
    text = text.replace("<", "[").replace(">", "]")
    return text if len(text) <= DESCRIPTION_MAX else text[: DESCRIPTION_MAX - 3].rstrip() + "..."


def _when_to_use(trace: Trace, goal: str) -> str:
    lines = [
        "## When to use",
        "",
        f"- A request looks like this one: {goal[:1].lower() + goal[1:]}.",
    ]
    if trace.files:
        shown = ", ".join(f"`{f}`" for f in trace.files[:6])
        lines.append(f"- The change touches files such as {shown}.")
    return "\n".join(lines)


def _steps(trace: Trace) -> str:
    dead = {d.failed for d in trace.dead_ends}
    blocks = [(s, _step_items(s, dead)) for s in trace.steps]
    blocks = [(s, items) for s, items in blocks if items]
    if not blocks:
        return ""
    lines = ["## Steps", ""]
    for number, (step, items) in enumerate(blocks, 1):
        lines.append(f"{number}. {_imperative(step.intent).rstrip('.!?')}.")
        lines.extend(f"   - {item}" for item in items)
    return "\n".join(lines)


def _step_items(step: Step, dead: set[str]) -> list[str]:
    items: list[str] = []
    reads = step.of_kind("read")[:3]
    if reads:
        items.append("Read " + _code_list(reads) + " first.")
    edits = step.of_kind("edit")
    if edits:
        more = f" and {len(edits) - _MAX_STEP_ITEMS} more" if len(edits) > _MAX_STEP_ITEMS else ""
        items.append("Change " + _code_list(edits[:_MAX_STEP_ITEMS]) + more + ".")
    commands = [c for c in step.of_kind("command") if c not in dead and _is_instruction(c)]
    items.extend(f"Run `{c}`." for c in commands[:_MAX_STEP_ITEMS])
    return items


def _is_instruction(command: str) -> bool:
    return not is_trivial(command) and not is_verification(command)


def _commands(trace: Trace) -> str:
    commands = [c for c in trace.commands if _is_instruction(c)]
    if not commands:
        return ""
    body = "\n".join(commands[:_MAX_COMMANDS])
    return f"## Commands\n\n```bash\n{body}\n```"


def _pitfalls(trace: Trace) -> str:
    lines: list[str] = []
    edit_errors: dict[str, list[str]] = {}
    for dead in trace.dead_ends:
        if dead.kind == "edit":
            edit_errors.setdefault(dead.error, []).append(dead.failed)
            continue
        reason = f" ({_trim(dead.error)})" if dead.error else ""
        lines.append(f"- `{dead.failed}` fails{reason}. Use `{dead.worked}` instead.")
    for error, files in edit_errors.items():
        where = _code_list(sorted(set(files))[:3])
        lines.append(
            f"- An edit was rejected ({_trim(error)}), seen on {where}. "
            "Read the file again right before editing it."
        )
    lines.extend(f"- Preference: {_sentence(p)}" for p in trace.preferences)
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
    if stripped != text:  # "can you X?" is a request, not a question
        stripped = re.sub(r"\?(\s|$)", r".\1", stripped, count=1)
    return stripped[:1].upper() + stripped[1:] if stripped else text


def _first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s+", " ".join(text.split()), maxsplit=1)[0]


def _trim(text: str) -> str:
    return text.rstrip(".")


def _sentence(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _code_list(items: list[str]) -> str:
    return ", ".join(f"`{i}`" for i in items)
