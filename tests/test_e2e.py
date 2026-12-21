"""End to end on a synthetic 220-line session with retries, a dead end and a user correction."""

import subprocess
import sys
from pathlib import Path

import pytest

from deep_stone_crypt.cli import main
from deep_stone_crypt.lint import lint_file
from deep_stone_crypt.pipeline import distill

GENERATOR = Path(__file__).parent / "fixtures" / "make_long_session.py"
FAKE_TOKEN = "gh" + "p_" + "Qw3rTy" * 6


@pytest.fixture(scope="module")
def SESSION(tmp_path_factory):
    path = tmp_path_factory.mktemp("session") / "long_session.jsonl"
    subprocess.run([sys.executable, str(GENERATOR), str(path)], check=True, capture_output=True)
    return path


def test_long_session_distills_into_a_clean_readable_skill(tmp_path, SESSION):
    out = tmp_path / "skills" / "add-login-rate-limiting" / "SKILL.md"
    assert main(["distill", str(SESSION), "-o", str(out)]) == 0
    assert lint_file(out) == []
    text = out.read_text()

    for leaked in (FAKE_TOKEN, "hunter2hunter2", "dev@example.org", "/Users/dev", "evt-"):
        assert leaked not in text
    assert "<redacted>" in text

    steps = text.split("## Steps")[1].split("## Commands")[0]
    assert "flask-limiter" not in steps
    assert "1. Add rate limiting to the login endpoint." in steps
    assert "3. The 429 response should carry a Retry-After header" in steps
    assert "Commit it" not in text

    pitfalls = text.split("## Pitfalls")[1].split("## Verification")[0]
    assert "`pytest -q` fails" in pitfalls and "Use `uv run pytest -q` instead" in pitfalls
    assert "An edit was rejected" in pitfalls
    assert "Preference: Don't add flask-limiter" in pitfalls

    verification = text.split("## Verification")[1]
    for command in ("uv run pytest -q", "uv run ruff check .", "uv run ruff format --check ."):
        assert command in verification
    assert len(text.splitlines()) < 80


def test_trace_counts_for_the_long_session(SESSION):
    result = distill(SESSION)
    assert result.stats.malformed == 1 and result.stats.sidechain == 1 and result.stats.meta == 1
    assert len(result.trace.steps) == 4
    assert len(result.trace.dead_ends) == 4
    assert result.trace.files == [
        "auth/routes.py",
        "tests/test_rate_limit.py",
        "auth/limiter.py",
        "tests/test_limiter.py",
        "config.py",
        "README.md",
    ]


def test_generalize_hides_project_names(tmp_path, SESSION):
    out = tmp_path / "x" / "SKILL.md"
    assert main(["distill", str(SESSION), "-o", str(out), "--generalize"]) == 0
    assert "notes-api" not in out.read_text() and "localhost:5000" in out.read_text()
