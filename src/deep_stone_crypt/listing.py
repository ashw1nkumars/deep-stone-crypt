"""Find skills on disk and summarize them."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from deep_stone_crypt.lint import has_errors, lint_file, split_frontmatter

DEFAULT_DIR = "skills"


@dataclass(frozen=True)
class SkillInfo:
    path: Path
    name: str
    description: str
    valid: bool


def list_skills(directory: str | Path = DEFAULT_DIR) -> list[SkillInfo]:
    """Every `<dir>/<name>/SKILL.md`, sorted by name. Raises NotADirectoryError."""
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    found = []
    for path in sorted(root.glob("*/SKILL.md")):
        try:
            fields, _ = split_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            fields = None
        fields = fields or {}
        found.append(
            SkillInfo(
                path=path,
                name=fields.get("name") or path.parent.name,
                description=fields.get("description", ""),
                valid=not has_errors(lint_file(path)),
            )
        )
    return found
