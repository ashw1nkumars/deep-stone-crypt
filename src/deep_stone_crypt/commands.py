"""Small helpers for reasoning about shell command strings."""

from __future__ import annotations

import re
import shlex

_WRAPPERS = {"sudo", "time", "npx", "env", "command", "nohup"}
_TWO_WORD_WRAPPERS = {("uv", "run"), ("poetry", "run"), ("python", "-m"), ("python3", "-m")}
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_CD_PREFIX = re.compile(r"^\s*cd\s+\S+\s*(&&|;)\s*")
_SUBCOMMAND = re.compile(r"^[a-z][a-z-]*$")

# Commands that look around, undo work or publish it: useful to run, not worth teaching.
_NAVIGATION = {
    "cd", "ls", "pwd", "cat", "echo", "head", "tail", "wc", "which", "clear", "sleep", "true",
    "mkdir", "touch", "open", "printf", "sort", "tree", "find", "grep", "rg", "sed", "awk",
    "export", "unset", "source", "rm", "rmdir",
}  # fmt: skip
_GIT_QUIET = {"status", "log", "diff", "show", "branch", "remote", "rev-parse"}
_GIT_UNDO = {"restore", "reset", "clean", "stash"}
_GIT_PUBLISH = {"add", "commit", "push", "tag", "merge", "rebase", "pull", "fetch"}
_QUIET_PREFIXES = {
    ("uv", "remove"), ("uv", "pip", "list"), ("pip", "list"), ("pip", "freeze"),
    ("pip", "show"), ("pip", "uninstall"), ("npm", "uninstall"), ("npm", "ls"),
}  # fmt: skip

VERIFY_PROGRAMS = {
    "pytest", "ruff", "mypy", "pyright", "tox", "nox", "eslint", "vitest", "jest", "tsc",
    "prettier", "flake8", "black", "clippy", "rustfmt",
}  # fmt: skip
_FORMATTERS = {"black", "prettier", "rustfmt", "ruff format", "cargo fmt"}
_VERIFY_SUBCOMMANDS = {
    "npm": {"test", "run"},
    "pnpm": {"test", "run"},
    "yarn": {"test", "run"},
    "cargo": {"test", "clippy", "fmt", "check", "build"},
    "go": {"test", "vet", "build"},
    "make": {"test", "check", "lint", "build", "ci"},
}
_VERIFY_WORDS = {"test", "tests", "lint", "check", "build", "typecheck", "fmt", "format"}
_STOP_ARGS = {"install", "add", "run", "test", "build", "check", "remove", "update", "sync"}


def tokens(command: str) -> list[str]:
    """Shell words with cd prefixes, env assignments and wrappers like `uv run` removed."""
    text = command.strip()
    while True:
        stripped = _CD_PREFIX.sub("", text, count=1)
        if stripped == text:
            break
        text = stripped
    try:
        words = shlex.split(text, posix=True)
    except ValueError:
        words = text.split()
    while words:
        if _ASSIGNMENT.match(words[0]) or words[0] in _WRAPPERS:
            words = words[1:]
        elif len(words) > 1 and (words[0], words[1]) in _TWO_WORD_WRAPPERS:
            words = words[2:]
        else:
            break
    return words


def program(command: str) -> str:
    words = tokens(command)
    return words[0].rsplit("/", 1)[-1] if words else ""


def signature(command: str) -> str:
    """Program plus its subcommand when it has one: `ruff check`, `cargo test`, `pytest`."""
    words = tokens(command)
    if not words:
        return ""
    prog = words[0].rsplit("/", 1)[-1]
    if len(words) > 1 and _SUBCOMMAND.match(words[1]):
        return f"{prog} {words[1]}"
    return prog


def is_trivial(command: str) -> bool:
    words = tokens(command)
    if not words:
        return True
    prog = program(command)
    if prog in _NAVIGATION:
        return True
    if any(tuple(words[: len(p)]) == p for p in _QUIET_PREFIXES):
        return True
    if prog in {"python", "python3"} and len(words) > 1 and words[1] == "-c":
        return True
    if prog == "git" and len(words) > 1:
        sub = words[1]
        return sub in _GIT_QUIET | _GIT_UNDO | _GIT_PUBLISH or (sub == "checkout" and "--" in words)
    return False


def is_verification(command: str) -> bool:
    words = tokens(command)
    if not words:
        return False
    prog = program(command)
    sig = signature(command)
    if (prog in _FORMATTERS or sig in _FORMATTERS) and not any("check" in w for w in words):
        return False
    if prog in VERIFY_PROGRAMS:
        return True
    subs = _VERIFY_SUBCOMMANDS.get(prog)
    if subs and len(words) > 1 and words[1] in subs:
        return bool(set(words[1:]) & _VERIFY_WORDS) or words[1] in {
            "test",
            "clippy",
            "check",
            "vet",
        }
    return False


def related(first: str, second: str) -> bool:
    """Two commands that try to do the same job: same program or a shared target argument."""
    if program(first) == program(second):
        return True
    return bool(_targets(first) & _targets(second))


def _targets(command: str) -> set[str]:
    return {
        w
        for w in tokens(command)[1:]
        if len(w) >= 4 and not w.startswith("-") and w not in _STOP_ARGS
    }
