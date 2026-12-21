"""Validate a SKILL.md against the Agent Skills format and basic hygiene rules."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from deep_stone_crypt.render import DESCRIPTION_MAX, NAME_MAX
from deep_stone_crypt.scrub import find_secrets

MAX_LINES = 500
KNOWN_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_ABSOLUTE_PATH = re.compile(
    r"(?<![\w.~<$/-])/(?:Users|home|tmp|var|etc|opt|usr|private|root|mnt|srv|Volumes)/[^\s`'\"]+"
    r"|\b[A-Za-z]:\\[^\s`'\"]+"
)


@dataclass(frozen=True)
class Issue:
    level: str  # error or warning
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.message}"


def lint_file(path: str | Path) -> list[Issue]:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [Issue("error", f"cannot read {path}: {exc}")]
    return lint_text(text, directory=path.parent.name if path.name == "SKILL.md" else None)


def lint_text(text: str, directory: str | None = None) -> list[Issue]:
    issues: list[Issue] = []
    fields, body = split_frontmatter(text)
    if fields is None:
        issues.append(Issue("error", "frontmatter missing: the file must start with a --- block"))
        fields = {}
    issues.extend(_check_name(fields.get("name"), directory))
    issues.extend(_check_description(fields.get("description")))
    issues.extend(
        Issue("warning", f"field '{key}' is not part of the Agent Skills spec")
        for key in fields
        if key not in KNOWN_FIELDS
    )
    if not body.strip():
        issues.append(Issue("error", "the body is empty"))
    if text.count("\n") + 1 > MAX_LINES:
        issues.append(Issue("error", f"file is longer than {MAX_LINES} lines"))
    issues.extend(Issue("error", f"possible secret in the file ({n})") for n in find_secrets(text))
    for match in _ABSOLUTE_PATH.finditer(text):
        issues.append(Issue("error", f"absolute path in the file: {match.group(0)}"))
        break
    return issues


def has_errors(issues: list[Issue]) -> bool:
    return any(i.level == "error" for i in issues)


def split_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    """Return the top-level scalar fields and the body, or (None, text) without frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            return _parse_fields(lines[1:end]), "\n".join(lines[end + 1 :])
    return None, text


def _parse_fields(lines: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in lines:
        if not line.strip() or line[0] in " \t#":
            continue
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = _unquote(value.strip())
    return fields


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return str(json.loads(value))
        except json.JSONDecodeError:
            return value[1:-1]
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def _check_name(name: str | None, directory: str | None) -> list[Issue]:
    if not name:
        return [Issue("error", "frontmatter field 'name' is missing")]
    issues = []
    if len(name) > NAME_MAX:
        issues.append(Issue("error", f"name is longer than {NAME_MAX} characters"))
    if not _NAME.match(name):
        issues.append(
            Issue(
                "error",
                "name must be lowercase letters, digits and single hyphens, no edge hyphens",
            )
        )
    if directory and directory != name:
        issues.append(Issue("error", f"name '{name}' does not match its directory '{directory}'"))
    return issues


def _check_description(description: str | None) -> list[Issue]:
    if not description or not description.strip():
        return [Issue("error", "frontmatter field 'description' is missing or empty")]
    if len(description) > DESCRIPTION_MAX:
        return [Issue("error", f"description is longer than {DESCRIPTION_MAX} characters")]
    return []
