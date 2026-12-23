"""Writes site/src/data/samples.json from real runs of the tool on synthetic sessions.

Three sessions are generated into a temp folder (two written here, one by the repo's own
tests/fixtures/make_long_session.py), `dsc distill` is run on each in deterministic mode, and the
normalized events, the calls the analysis dropped, the scrubber's replacements and the final
SKILL.md are written out. Nothing on the site is typed by hand. Fake secrets are assembled at run
time, and the "before" side of a secret replacement is cut short, so the JSON holds no
token-shaped string.

Usage: uv run python scripts/make_site_samples.py [--check]
"""

from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from deep_stone_crypt.analyze import _action, _clip, analyze  # noqa: E402
from deep_stone_crypt.reader import read_transcript  # noqa: E402
from deep_stone_crypt.scrub import Scrubber  # noqa: E402

OUT = ROOT / "site" / "src" / "data" / "samples.json"
LONG_GENERATOR = ROOT / "tests" / "fixtures" / "make_long_session.py"
TEXT_LIMIT = 120
ERROR_LIMIT = 100
KEPT_CHARS = 8  # how much of a redacted secret the "before" side keeps


class Session:
    """Minimal writer for a Claude Code style JSONL transcript."""

    def __init__(self, cwd: str) -> None:
        self.cwd = cwd
        self.lines: list[str] = []

    def _emit(self, obj: dict) -> None:
        n = len(self.lines) + 1
        obj.update(uuid=f"evt-{n:04d}", sessionId="synthetic", cwd=self.cwd)
        obj["timestamp"] = f"2025-05-06T10:{n // 60:02d}:{n % 60:02d}Z"
        self.lines.append(json.dumps(obj))

    def user(self, text: str) -> None:
        self._emit({"type": "user", "message": {"role": "user", "content": text}})

    def say(self, text: str) -> None:
        block = [{"type": "text", "text": text}]
        self._emit({"type": "assistant", "message": {"role": "assistant", "content": block}})

    def call(self, tool: str, args: dict, output: str = "", *, error: bool = False) -> None:
        use_id = f"toolu_{len(self.lines) + 1:04d}"
        block = [{"type": "tool_use", "id": use_id, "name": tool, "input": args}]
        self._emit({"type": "assistant", "message": {"role": "assistant", "content": block}})
        result = {"type": "tool_result", "tool_use_id": use_id, "content": output}
        if error:
            result["is_error"] = True
        self._emit({"type": "user", "message": {"role": "user", "content": [result]}})

    def bash(self, command: str, output: str = "", *, error: bool = False) -> None:
        self.call("Bash", {"command": command}, output, error=error)

    def read(self, path: str, output: str = "(file contents)") -> None:
        self.call("Read", {"file_path": f"{self.cwd}/{path}"}, output)

    def grep(self, pattern: str, output: str) -> None:
        self.call("Grep", {"pattern": pattern, "path": self.cwd}, output)

    def edit(self, path: str, old: str, new: str, output: str = "The file has been updated.",
             *, error: bool = False) -> None:  # fmt: skip
        args = {"file_path": f"{self.cwd}/{path}", "old_string": old, "new_string": new}
        self.call("Edit", args, output, error=error)

    def write(self, path: str, content: str) -> None:
        args = {"file_path": f"{self.cwd}/{path}", "content": content}
        self.call("Write", args, f"File created at {self.cwd}/{path}")

    def save(self, path: Path) -> None:
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def clean_session(path: Path) -> None:
    s = Session("/Users/dev/code/greeter-cli")
    s.user("Add a --shout flag to the greet command that prints the greeting in upper case.")
    s.say("I will read the command and its tests first.")
    s.read("src/greeter/cli.py", "def greet(name): print(f'Hello, {name}')")
    s.read("tests/test_cli.py", "def test_greet(capsys): ...")
    s.grep("def greet", "src/greeter/cli.py:4:def greet(name):")
    s.edit(
        "src/greeter/cli.py",
        "def greet(name):\n    print(f'Hello, {name}')",
        "def greet(name, shout=False):\n    text = f'Hello, {name}'\n    print(text.upper() if shout else text)",
    )
    s.edit(
        "tests/test_cli.py",
        "def test_greet(capsys):",
        "def test_shout(capsys):\n    greet('Ada', shout=True)\n    assert capsys.readouterr().out == 'HELLO, ADA\\n'\n\n\ndef test_greet(capsys):",
    )
    s.bash("uv run greeter greet --shout Ada", "HELLO, ADA")
    s.bash("uv run pytest -q", "...\n3 passed")
    s.bash("uv run ruff check .", "All checks passed!")
    s.say("The flag works and the checks pass.")
    s.user("thanks")
    s.save(path)


def retries_session(path: Path) -> None:
    s = Session("/Users/dev/code/orders-api")
    s.user("Add a /health endpoint to the API that returns 200 and the app version.")
    s.say("Let me see how the routes are registered.")
    s.bash("ls", "app.py\nroutes.py\nversion.py\ntests\npyproject.toml")
    s.read("app.py", "from routes import api\n\ndef create_app(): ...")
    s.read("routes.py", "@api.get('/orders')\ndef list_orders(): ...")
    s.grep("__version__", "version.py:1:__version__ = '0.4.2'")
    s.edit(
        "routes.py",
        "@api.get('/order')\ndef list_orders():",
        "@api.get('/health')\ndef health():\n    return {'version': __version__}\n\n\n@api.get('/order')\ndef list_orders():",
        "String to replace not found in file.",
        error=True,
    )
    s.read("routes.py", "@api.get('/orders')\ndef list_orders(): ...")
    s.edit(
        "routes.py",
        "@api.get('/orders')\ndef list_orders():",
        "@api.get('/health')\ndef health():\n    return {'version': __version__}\n\n\n@api.get('/orders')\ndef list_orders():",
    )
    s.write(
        "tests/test_health.py",
        "def test_health(client):\n    assert client.get('/health').status_code == 200\n",
    )
    s.bash("pytest -q", "Exit code 127\nzsh: command not found: pytest", error=True)
    s.bash(
        "python -m pytest -q", "Exit code 1\n/usr/bin/python: No module named pytest", error=True
    )
    s.bash(
        "uv run pytest -q",
        "F....\nAssertionError: assert 404 == 200\n1 failed, 4 passed",
        error=True,
    )
    s.edit(
        "routes.py",
        "from flask import Blueprint",
        "from flask import Blueprint\nfrom version import __version__",
    )
    s.bash("uv run pytest -q", ".....\n5 passed")
    s.bash("curl -s localhost:5000/health", '{"version": "0.4.2"}')
    s.bash("uv run ruff check .", "All checks passed!")
    s.say("The endpoint returns the version and the suite is green.")
    s.user("great")
    s.save(path)


def build_sessions(folder: Path) -> list[dict]:
    clean, retries, long = folder / "clean.jsonl", folder / "retries.jsonl", folder / "long.jsonl"
    clean_session(clean)
    retries_session(retries)
    subprocess.run(
        [sys.executable, str(LONG_GENERATOR), str(long)], check=True, capture_output=True
    )
    return [
        {"id": "clean", "label": "clean", "blurb": "short, nothing went wrong",
         "path": clean, "skill": "add-shout-flag"},
        {"id": "retries", "label": "retries", "blurb": "a stale edit and a missing tool",
         "path": retries, "skill": "add-health-endpoint"},
        {"id": "correction", "label": "correction", "blurb": "a dead end, a correction, a secret",
         "path": long, "skill": "add-login-rate-limiting"},
    ]  # fmt: skip


def run_dsc(session: Path, skill: str, folder: Path) -> tuple[str, str]:
    """The real command line, in deterministic mode, with a fixed home so output is stable."""
    out = folder / "skills" / skill / "SKILL.md"
    env = {**os.environ, "HOME": "/nonexistent-home", "PYTHONPATH": str(ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-m", "deep_stone_crypt", "distill", str(session), "-o", str(out)],
        check=True, capture_output=True, text=True, env=env,
    )  # fmt: skip
    return out.read_text(encoding="utf-8"), proc.stderr.strip()


def event_rows(events, trace) -> list[dict]:
    """One row per message or tool call, with the same normalization the analysis uses."""
    results = {r.tool_use_id: r for e in events for r in e.tool_results}
    dead = {(d.failed, d.error) for d in trace.dead_ends}
    abandoned = _abandoned_keys(events, trace)
    rows: list[dict] = []
    for index, event in enumerate(events):
        if event.is_human_turn:
            rows.append(_row(index, "you", "you", event.text))
        elif event.role == "assistant":
            if event.text.strip():
                rows.append(_row(index, "agent", "agent", event.text))
            for use in event.tool_uses:
                action = _action(use.name, use.input, results.get(use.id), trace.cwd)
                row = _row(index, "tool", use.name, action.detail or use.name)
                row["failed"] = not action.ok
                if not action.ok:
                    row["error"] = action.error
                if (index, use.id) in abandoned:
                    row["dropped"] = "abandoned approach"
                elif not action.ok and (action.detail, action.error) in dead:
                    row["dropped"] = "dead end"
                rows.append(row)
    return rows


def _row(index: int, role: str, tag: str, text: str) -> dict:
    return {"role": role, "tag": tag, "text": " ".join(text.split()), "failed": False,
            "dropped": None, "_index": index}  # fmt: skip


def _abandoned_keys(events, trace) -> set[tuple[int, str]]:
    """Match the analysis's list of abandoned actions back to the calls, in order, between the
    request that started the step and the correction. Fails loudly if any cannot be matched."""
    keys: set[tuple[int, str]] = set()
    results = {r.tool_use_id: r for e in events for r in e.tool_results}
    for step in trace.steps:
        if not step.abandoned:
            continue
        correction = next(
            i for i, e in enumerate(events)
            if e.is_human_turn and _clip(e.text.strip(), 300) == step.corrections[0]
        )  # fmt: skip
        start = max(i for i in range(correction) if events[i].is_human_turn)
        wanted = [(a.tool, a.detail) for a in step.abandoned]
        for i in range(start + 1, correction):
            for use in events[i].tool_uses:
                action = _action(use.name, use.input, results.get(use.id), trace.cwd)
                if wanted and (action.tool, action.detail) == wanted[0]:
                    wanted.pop(0)
                    keys.add((i, use.id))
        if wanted:
            raise RuntimeError(f"could not match abandoned actions: {wanted}")
    return keys


def scrub_rows(rows: list[dict], cwd: str) -> list[dict]:
    """Rows show what the file looks like after scrubbing; each change is recorded as a pair."""
    scrubber = Scrubber(cwd=cwd, home="")
    pairs: list[dict] = []
    for row in rows:
        for key, limit in (("text", TEXT_LIMIT), ("error", ERROR_LIMIT)):
            raw = row.get(key)
            if not raw:
                continue
            clean = scrubber.text(raw)
            if clean != raw:
                pairs.extend(_pairs(raw, clean))
                row["redacted"] = True
            row[key] = _short(clean, limit)
        row.pop("_index")
    return pairs


def _short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "\u2026"


def _pairs(raw: str, clean: str, context: int = 24) -> list[dict]:
    """Word-level diff of one line: one pair per changed span, with some context around it."""
    split = re.compile(r"(\s+|[\"'=:,{}()])")
    old, new = split.split(raw), split.split(clean)
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    pairs = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        gone, put = "".join(old[i1:i2]), "".join(new[j1:j2])
        secret = put.strip() == "<redacted>"
        if secret and len(gone) > KEPT_CHARS + 4:
            gone = gone[:KEPT_CHARS] + "\u2026"
        kind = "secret" if secret else "email" if put.strip() == "<email>" else "path"
        pairs.append({
            "kind": kind,
            "before": [_tail("".join(old[:i1]), context), gone, _head("".join(old[i2:]), context)],
            "after": [_tail("".join(new[:j1]), context), put, _head("".join(new[j2:]), context)],
        })  # fmt: skip
    return pairs


def _tail(text: str, size: int) -> str:
    return text if len(text) <= size else "\u2026" + text[-size:]


def _head(text: str, size: int) -> str:
    return text if len(text) <= size else text[:size] + "\u2026"


def unique_pairs(pairs: list[dict]) -> list[dict]:
    seen, out = set(), []
    for pair in pairs:
        key = (pair["kind"], pair["before"][1], pair["after"][1])
        if key not in seen:
            seen.add(key)
            out.append(pair)
    return out


def build() -> dict:
    samples = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for spec in build_sessions(folder):
            skill_md, log = run_dsc(spec["path"], spec["skill"], folder)
            events, stats = read_transcript(spec["path"])
            trace = analyze(events)
            rows = event_rows(events, trace)
            pairs = unique_pairs(scrub_rows(rows, trace.cwd))
            for number, row in enumerate(rows):
                row["id"] = number
            samples.append({
                "id": spec["id"],
                "label": spec["label"],
                "blurb": spec["blurb"],
                "command": f"dsc distill session.jsonl -o skills/{spec['skill']}/SKILL.md",
                "read": stats.summary(),
                "cli_log": [ln for ln in log.splitlines() if ln.startswith(("read", "scrubbed"))],
                "events": rows,
                "scrubbed": pairs,
                "skill": skill_md,
            })  # fmt: skip
    return {"samples": samples}


def render() -> str:
    return json.dumps(build(), indent=1, ensure_ascii=False) + "\n"


def main() -> int:
    text = render()
    if "--check" in sys.argv:
        return 0 if OUT.exists() and OUT.read_text(encoding="utf-8") == text else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
