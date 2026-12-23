"""Optional LLM pass over the deterministic draft. The draft always wins on any doubt."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from deep_stone_crypt.lint import has_errors, lint_text, split_frontmatter
from deep_stone_crypt.llm import Provider
from deep_stone_crypt.llm.prompts import SYSTEM, build_user_prompt

_FENCE = re.compile(r"\A\s*```[a-zA-Z]*\n(.*?)\n```\s*\Z", re.S)


@dataclass
class Polished:
    text: str
    polished: bool
    note: str


def polish(draft: str, provider: Provider, scrub: Callable[[str], str] | None = None) -> Polished:
    try:
        reply = provider.complete(SYSTEM, build_user_prompt(draft))
    except Exception as exc:  # any provider failure must fall back to the draft
        return Polished(
            draft, False, f"{provider.name} failed ({exc}); kept the deterministic draft"
        )
    candidate = _unfence(reply)
    if scrub:
        candidate = scrub(candidate)
    candidate = candidate.strip() + "\n"
    reason = _reject(draft, candidate)
    if reason:
        return Polished(draft, False, f"{provider.name} output rejected ({reason}); kept the draft")
    return Polished(candidate, candidate != draft, f"polished with {provider.name}")


def _unfence(reply: str) -> str:
    match = _FENCE.match(reply)
    return match.group(1) if match else reply


def _reject(draft: str, candidate: str) -> str:
    draft_fields, _ = split_frontmatter(draft)
    fields, _ = split_frontmatter(candidate)
    name = (draft_fields or {}).get("name", "")
    if fields is None:
        return "no frontmatter"
    if fields.get("name") != name:
        return "name changed"
    issues = lint_text(candidate)
    if has_errors(issues):
        return next(str(i) for i in issues if i.level == "error")
    return ""
