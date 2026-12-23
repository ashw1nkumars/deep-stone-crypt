import os
from pathlib import Path

import pytest
from test_cli import _write_session

from deep_stone_crypt.cli import main
from deep_stone_crypt.sessions import (
    SessionNotFound,
    encode_cwd,
    latest_session,
    project_dir,
    project_sessions,
    sessions_root,
)


def touch(path, mtime):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}\n")
    os.utime(path, (mtime, mtime))
    return path


def test_encode_cwd_replaces_every_non_alphanumeric_character():
    assert encode_cwd("/Users/me/proj") == "-Users-me-proj"
    assert encode_cwd("/work/my.app_v2") == "-work-my-app-v2"


def test_sessions_root_precedence(tmp_path):
    assert sessions_root({"DSC_SESSIONS_DIR": str(tmp_path / "a"), "CLAUDE_CONFIG_DIR": "/x"}) == (
        tmp_path / "a"
    )
    assert sessions_root({"CLAUDE_CONFIG_DIR": str(tmp_path)}) == tmp_path / "projects"
    default = sessions_root({})
    assert default.parts[-2:] == (".claude", "projects")


def test_latest_is_newest_by_mtime_and_ignores_other_projects_and_orphans(tmp_path):
    cwd = "/work/shop"
    mine = tmp_path / encode_cwd(cwd)
    touch(mine / "old.jsonl", 1000)
    newest = touch(mine / "new.jsonl", 3000)
    touch(mine / "new.orphaned-1-abc.jsonl", 9000)
    touch(mine / "notes.txt", 9000)
    touch(tmp_path / encode_cwd("/work/other") / "newer.jsonl", 9999)
    assert latest_session(tmp_path, cwd).path == newest
    assert [s.path.name for s in project_sessions(tmp_path, cwd)] == ["new.jsonl", "old.jsonl"]


def test_missing_project_raises_helpful_error(tmp_path):
    with pytest.raises(SessionNotFound, match="DSC_SESSIONS_DIR"):
        latest_session(tmp_path, "/work/shop")
    assert project_sessions(tmp_path / "missing", "/work/shop") == []


def test_long_paths_match_on_the_first_200_characters(tmp_path):
    cwd = "/" + "a" * 250
    truncated = tmp_path / (encode_cwd(cwd)[:200] + "-1a2b3c")
    touch(truncated / "s.jsonl", 1)
    assert project_dir(tmp_path, cwd) == truncated
    assert latest_session(tmp_path, cwd).path.name == "s.jsonl"


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "projects"
    cwd = tmp_path / "work" / "shop"
    cwd.mkdir(parents=True)
    monkeypatch.chdir(cwd)
    monkeypatch.setenv("DSC_SESSIONS_DIR", str(root))
    return root / encode_cwd(os.getcwd())


def test_distill_latest_writes_into_skills_directory(project, capsys):
    older = project / "a.jsonl"
    older.parent.mkdir(parents=True)
    older.write_text("not a transcript\n")
    os.utime(older, (1000, 1000))
    newer = project / "b.jsonl"
    _write_session(newer)
    assert main(["distill", "--latest"]) == 0
    assert "b.jsonl" in capsys.readouterr().err
    written = list(Path("skills").glob("*/SKILL.md"))
    assert [p.parent.name for p in written] == ["add-health-endpoint"]


def test_distill_latest_without_sessions_is_a_clean_error(project, capsys):
    assert main(["distill", "--latest"]) == 2
    assert "no session transcripts" in capsys.readouterr().err


def test_distill_argument_checks(project, capsys):
    assert main(["distill"]) == 2
    assert main(["distill", "x.jsonl", "--latest"]) == 2
    assert main(["distill", "x.jsonl"]) == 2
    assert "-o/--output is required" in capsys.readouterr().err


def test_list_defaults_to_the_current_project_and_can_list_sessions(project, capsys):
    project.mkdir(parents=True)
    _write_session(project / "b.jsonl")
    assert main(["distill", "--latest"]) == 0
    capsys.readouterr()
    assert main(["list"]) == 0
    assert "Use when a similar task comes up" in capsys.readouterr().out
    assert main(["list", "--sessions"]) == 0
    assert "b.jsonl" in capsys.readouterr().out
