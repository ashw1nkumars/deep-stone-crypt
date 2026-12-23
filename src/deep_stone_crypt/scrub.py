"""Remove secrets and personal details before anything is written to disk.

Redaction is pattern based, so it is best effort. `lint` runs the same secret patterns again
as a second line of defence.
"""

from __future__ import annotations

import dataclasses
import os
import re
from collections import Counter
from collections.abc import Callable
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import urlsplit

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "private-key",
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S
        ),
    ),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("aws-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("api-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("bearer", re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._~+/=-]{20,}")),
    ("url-credentials", re.compile(r"(?<=://)[^\s/:@]+:[^\s/@]+(?=@)")),
)  # fmt: skip

_SECRET_NAME = (
    r"[A-Za-z0-9_]*(?:API_?KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIALS?|PRIVATE_?KEY|ACCESS_?KEY)"
    r"[A-Za-z0-9_]*"
)
_ASSIGNMENT = re.compile(
    rf"(?i)(?P<name>\b{_SECRET_NAME})(?P<sep>[\"']?\s*[=:]\s*)"
    r"(?P<val>\"[^\"\n]*\"|'[^'\n]*'|[^\s\"',;]+)"
)
_FLAG = re.compile(
    r"(?i)(?P<flag>--(?:password|passwd|token|secret|api-key|apikey)(?:=|\s+))(?P<val>[^\s-][^\s]*)"
)
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\b")
_HOME = re.compile(r"(?:/Users|/home)/[^/\s\"'`:]+|[A-Za-z]:\\Users\\[^\\\s\"'`]+")
_SYSTEM_PATH = re.compile(
    r"(?<![\w.~<$/-])/(?:usr|opt|var|etc|tmp|private|Volumes|Library|System|bin|sbin)"
    r"(?:/[\w.@+-]+)*/([\w.@+-]+)"
)
_URL = re.compile(r"https?://[^\s\"'`<>)]+")
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "example.com"}


def find_secrets(text: str) -> list[str]:
    """Names of the secret patterns that match, used by lint."""
    hits = [name for name, pattern in SECRET_PATTERNS if pattern.search(text)]
    for match in _ASSIGNMENT.finditer(text):
        if _is_literal(match.group("val")):
            hits.append("secret-assignment")
            break
    return hits


class Scrubber:
    def __init__(self, cwd: str = "", generalize: bool = False, home: str | None = None) -> None:
        self.cwd = cwd.rstrip("/")
        self.generalize = generalize
        self.home = (home if home is not None else os.path.expanduser("~")).rstrip("/")
        self.project = PurePosixPath(self.cwd).name if self.cwd else ""
        self.counts: Counter[str] = Counter()

    def text(self, value: str) -> str:
        value = self._secrets(value)
        value = self._sub(_EMAIL, "<email>", value, "email")
        if self.generalize and self.cwd:
            value = self._literal(self.cwd, "<project-root>", value, "name")
        value = self._paths(value)
        if self.generalize:
            value = self._generalize(value)
        return value

    def trace(self, trace: Any) -> Any:
        return _walk(trace, self.text)

    def summary(self) -> str:
        return ", ".join(f"{n} {kind}" for kind, n in sorted(self.counts.items()))

    def _secrets(self, value: str) -> str:
        for name, pattern in SECRET_PATTERNS:
            repl = r"\1<redacted>" if name == "bearer" else "<redacted>"
            value = self._sub(pattern, repl, value, "secret")
        value = _ASSIGNMENT.sub(self._assignment, value)
        return _FLAG.sub(self._flag, value)

    def _assignment(self, match: re.Match[str]) -> str:
        if not _is_literal(match.group("val")):
            return match.group(0)
        self.counts["secret"] += 1
        return f"{match.group('name')}{match.group('sep')}<redacted>"

    def _flag(self, match: re.Match[str]) -> str:
        if not _is_literal(match.group("val")):
            return match.group(0)
        self.counts["secret"] += 1
        return f"{match.group('flag')}<redacted>"

    def _paths(self, value: str) -> str:
        if self.home:
            value = self._literal(self.home, "~", value, "path")
        value = self._sub(_HOME, "~", value, "path")
        return self._sub(_SYSTEM_PATH, r"\1", value, "path")

    def _generalize(self, value: str) -> str:
        value = _URL.sub(self._url, value)
        if len(self.project) >= 3:
            pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(self.project)}(?![A-Za-z0-9])")
            value = self._sub(pattern, "<project>", value, "name")
        return self._sub(_IPV4, "<ip>", value, "name")

    def _url(self, match: re.Match[str]) -> str:
        url = match.group(0)
        host = urlsplit(url).hostname or ""
        if host in _LOCAL_HOSTS or host.endswith(".example.com"):
            return url
        self.counts["name"] += 1
        return url.replace(host, "<host>", 1)

    def _sub(self, pattern: re.Pattern[str], repl: str, value: str, kind: str) -> str:
        value, n = pattern.subn(repl, value)
        if n:
            self.counts[kind] += n
        return value

    def _literal(self, needle: str, repl: str, value: str, kind: str) -> str:
        n = value.count(needle)
        if n:
            self.counts[kind] += n
        return value.replace(needle, repl)


def _is_literal(raw: str) -> bool:
    value = raw.strip("\"'")
    return bool(value) and not value.startswith(("<", "$", "{", "%")) and len(value) >= 4


def _walk(obj: Any, fn: Callable[[str], str]) -> Any:
    if isinstance(obj, str):
        return fn(obj)
    if isinstance(obj, list):
        return [_walk(item, fn) for item in obj]
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return dataclasses.replace(
            obj, **{f.name: _walk(getattr(obj, f.name), fn) for f in dataclasses.fields(obj)}
        )
    return obj
