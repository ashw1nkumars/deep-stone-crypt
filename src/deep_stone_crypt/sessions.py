"""Locate Claude Code session transcripts from the documented directory layout.

Transcripts live in `<root>/<encoded-cwd>/<session-id>.jsonl`, where the encoded name is the
absolute working directory with every non-alphanumeric character replaced by `-`, and the
root is `$CLAUDE_CONFIG_DIR/projects` or `~/.claude/projects`.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

MAX_ENCODED = 200  # longer names are truncated and get a hash suffix


class SessionNotFound(Exception):
    pass


@dataclass(frozen=True)
class SessionFile:
    path: Path
    modified: float
    size: int


def sessions_root(env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    if env.get("DSC_SESSIONS_DIR"):
        return Path(env["DSC_SESSIONS_DIR"]).expanduser()
    if env.get("CLAUDE_CONFIG_DIR"):
        return Path(env["CLAUDE_CONFIG_DIR"]).expanduser() / "projects"
    return Path.home() / ".claude" / "projects"


def encode_cwd(cwd: str | Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(cwd))


def project_dir(root: Path, cwd: str | Path) -> Path:
    encoded = encode_cwd(cwd)
    exact = root / encoded
    if len(encoded) <= MAX_ENCODED or exact.is_dir():
        return exact
    prefix = encoded[:MAX_ENCODED]
    matches = sorted(p for p in root.glob(prefix + "*") if p.is_dir()) if root.is_dir() else []
    return matches[0] if matches else exact


def project_sessions(root: Path, cwd: str | Path) -> list[SessionFile]:
    """Transcripts of one project, newest first. Set-aside `.orphaned` copies are skipped."""
    directory = project_dir(root, cwd)
    if not directory.is_dir():
        return []
    found = []
    for path in directory.glob("*.jsonl"):
        if ".orphaned-" in path.name or not path.is_file():
            continue
        stat = path.stat()
        found.append(SessionFile(path, stat.st_mtime, stat.st_size))
    return sorted(found, key=lambda s: (s.modified, s.path.name), reverse=True)


def latest_session(root: Path, cwd: str | Path) -> SessionFile:
    sessions = project_sessions(root, cwd)
    if not sessions:
        raise SessionNotFound(
            f"no session transcripts for {cwd} under {root} "
            "(set DSC_SESSIONS_DIR if your transcripts live elsewhere)"
        )
    return sessions[0]
