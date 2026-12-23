import subprocess
import sys

import pytest

from deep_stone_crypt import __version__
from deep_stone_crypt.cli import main


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_args_prints_help(capsys):
    assert main([]) == 0
    assert "usage: deep-stone-crypt" in capsys.readouterr().out


def test_module_entrypoint_runs():
    out = subprocess.run(
        [sys.executable, "-m", "deep_stone_crypt", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.startswith("dsc ")


def _write_session(path):
    import json

    from builders import call, result, say, user

    edit = call("Edit", file_path="/work/shop/app.py", old_string="a", new_string="b")
    run = call("Bash", command="uv run pytest -q")
    lines = [
        user("Please add a health endpoint."),
        say("Editing.", edit),
        result(edit, "ok"),
        say("Testing.", run),
        result(run, "2 passed"),
    ]
    path.write_text("\n".join(json.dumps(line) for line in lines) + "\n")


def test_distill_then_lint_roundtrip(tmp_path, capsys):
    session = tmp_path / "s.jsonl"
    _write_session(session)
    out = tmp_path / "skills" / "health-endpoint" / "SKILL.md"
    assert main(["distill", str(session), "-o", str(out)]) == 0
    text = out.read_text()
    assert text.startswith("---\nname: health-endpoint\n")
    assert "uv run pytest -q" in text
    capsys.readouterr()
    assert main(["lint", str(out)]) == 0
    assert "ok" in capsys.readouterr().out


def test_lint_reports_errors_with_exit_code_1(tmp_path, capsys):
    bad = tmp_path / "SKILL.md"
    bad.write_text("no frontmatter here\n")
    assert main(["lint", str(bad)]) == 1
    assert "frontmatter missing" in capsys.readouterr().err


def test_distill_with_mock_llm_matches_deterministic_output(tmp_path):
    session = tmp_path / "s.jsonl"
    _write_session(session)
    plain = tmp_path / "plain" / "SKILL.md"
    mocked = tmp_path / "mock" / "SKILL.md"
    assert main(["distill", str(session), "-o", str(plain)]) == 0
    assert main(["distill", str(session), "-o", str(mocked), "--llm", "mock"]) == 0
    assert plain.read_text().replace("plain", "x") == mocked.read_text().replace("mock", "x")


def test_unknown_llm_provider_is_a_clean_error(tmp_path, capsys):
    session = tmp_path / "s.jsonl"
    _write_session(session)
    code = main(["distill", str(session), "-o", str(tmp_path / "o" / "SKILL.md"), "--llm", "nope"])
    assert code == 2
    assert "unknown provider" in capsys.readouterr().err
