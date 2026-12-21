"""Small helpers for reasoning about shell command strings."""

from __future__ import annotations

import re
import shlex

_WRAPPERS = {"sudo", "time", "npx", "env", "command", "nohup"}
_TWO_WORD_WRAPPERS = {("uv", "run"), ("poetry", "run"), ("python", "-m"), ("python3", "-m")}
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_CD_PREFIX = re.compile(r"^\s*cd\s+\S+\s*(&&|;)\s*")

TRIVIAL_PROGRAMS = {
    "cd", "ls", "pwd", "cat", "echo", "head", "tail", "wc", "which", "clear", "sleep", "true",
    "mkdir", "touch", "open", "printf", "sort", "tree", "find", "grep", "rg", "sed", "awk",
}  # fmt: skip

VERIFY_PROGRAMS = {
    "pytest", "ruff", "mypy", "pyright", "tox", "nox", "eslint", "vitest", "jest", "tsc",
    "prettier", "flake8", "black", "clippy", "rustfmt",
}  # fmt: skip
_VERIFY_SUBCOMMANDS = {
    "npm": {"test", "run"},
    "pnpm": {"test", "run"},
    "yarn": {"test", "run"},
    "cargo": {"test", "clippy", "fmt", "check", "build"},
    "go": {"test", "vet", "build"},
    "make": {"test", "check", "lint", "build", "ci"},
    "uv": {"sync"},
}
_VERIFY_WORDS = {"test", "tests", "lint", "check", "build", "typecheck", "fmt", "format"}


def program(command: str) -> str:
    """The program a command really runs, ignoring cd prefixes, env vars and wrappers."""
    tokens = _tokens(command)
    return tokens[0].rsplit("/", 1)[-1] if tokens else ""


def is_trivial(command: str) -> bool:
    return program(command) in TRIVIAL_PROGRAMS


def is_verification(command: str) -> bool:
    tokens = _tokens(command)
    if not tokens:
        return False
    prog = tokens[0].rsplit("/", 1)[-1]
    if prog in VERIFY_PROGRAMS:
        return True
    subs = _VERIFY_SUBCOMMANDS.get(prog)
    if subs and len(tokens) > 1 and tokens[1] in subs:
        rest = set(tokens[1:])
        return bool(rest & _VERIFY_WORDS) or tokens[1] in {"test", "clippy", "check", "vet"}
    return False


def _tokens(command: str) -> list[str]:
    text = command.strip()
    while True:
        stripped = _CD_PREFIX.sub("", text, count=1)
        if stripped == text:
            break
        text = stripped
    try:
        tokens = shlex.split(text, posix=True)
    except ValueError:
        tokens = text.split()
    while tokens:
        if _ASSIGNMENT.match(tokens[0]) or tokens[0] in _WRAPPERS:
            tokens = tokens[1:]
        elif len(tokens) > 1 and (tokens[0], tokens[1]) in _TWO_WORD_WRAPPERS:
            tokens = tokens[2:]
        else:
            break
    return tokens
