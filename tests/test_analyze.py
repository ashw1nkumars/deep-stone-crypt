from builders import call, result, say, to_events, user

from deep_stone_crypt.analyze import analyze
from deep_stone_crypt.commands import is_trivial, is_verification, program


def run(*pairs):
    """pairs: dicts in transcript order, tool results already interleaved."""
    return analyze(to_events(*pairs))


def bash(cmd, out="", error=False):
    use = call("Bash", command=cmd)
    return use, result(use, out, error=error)


def test_program_ignores_cd_env_and_wrappers():
    assert program("cd /work/shop && FOO=1 uv run pytest -q") == "pytest"
    assert program("python -m pytest tests") == "pytest"
    assert program("/usr/bin/git status") == "git"
    assert program("") == ""


def test_verification_and_trivial_classification():
    assert is_verification("uv run ruff check .")
    assert is_verification("npm test")
    assert is_verification("cargo clippy --all-targets")
    assert not is_verification("git status")
    assert not is_verification("npm install")
    assert is_trivial("ls -la")
    assert not is_trivial("git commit -m x")


def test_steps_follow_human_turns_and_skip_acknowledgements():
    use, res = bash("git status", "clean")
    trace = run(
        user("Please add a health endpoint. It should return 200."),
        say("Checking the repo.", use),
        res,
        say("Done."),
        user("thanks!"),
        user("Now add a version endpoint."),
    )
    assert [s.intent for s in trace.steps] == [
        "Please add a health endpoint. It should return 200.",
        "Now add a version endpoint.",
    ]
    assert trace.goal == trace.steps[0].intent
    assert trace.steps[0].outcome == "Done."


def test_noise_user_turns_are_ignored():
    trace = run(user("<command-name>/clear</command-name>"), user("Real request here."))
    assert [s.intent for s in trace.steps] == ["Real request here."]


def test_failed_command_then_changed_command_is_a_dead_end():
    bad, bad_res = bash("pytest -q", "Exit code 127\nzsh: command not found: pytest", error=True)
    good, good_res = bash("uv run pytest -q", "3 passed")
    trace = run(user("Run the tests."), say("", bad), bad_res, say("", good), good_res)
    assert len(trace.dead_ends) == 1
    dead = trace.dead_ends[0]
    assert (dead.failed, dead.worked) == ("pytest -q", "uv run pytest -q")
    assert "command not found" in dead.error
    assert trace.commands == ["uv run pytest -q"]


def test_exit_code_in_content_counts_as_failure_even_without_error_flag():
    bad, bad_res = bash("make build", "Exit code 2\nmake: *** no rule to make target")
    good, good_res = bash("make -C src build", "ok")
    trace = run(user("Build it."), say("", bad), bad_res, say("", good), good_res)
    assert [d.worked for d in trace.dead_ends] == ["make -C src build"]


def test_identical_retry_is_not_a_dead_end():
    first, first_res = bash("pytest", "flaky", error=True)
    again, again_res = bash("pytest", "ok")
    trace = run(user("Run tests."), say("", first), first_res, say("", again), again_res)
    assert trace.dead_ends == []


def test_unrecovered_failure_is_not_reported():
    bad, bad_res = bash("curl http://localhost:9", "refused", error=True)
    trace = run(user("Ping the server."), say("", bad), bad_res)
    assert trace.dead_ends == []


def test_failed_edit_then_successful_edit_of_same_file():
    bad = call("Edit", file_path="/work/shop/app.py", old_string="x", new_string="y")
    good = call("Edit", file_path="/work/shop/app.py", old_string="z", new_string="y")
    trace = run(
        user("Fix app.py"),
        say("", bad),
        result(bad, "String to replace not found in file", error=True),
        say("", good),
        result(good, "updated"),
    )
    assert trace.dead_ends[0].kind == "edit"
    assert trace.dead_ends[0].worked == "app.py"
    assert trace.files == ["app.py"]


def test_corrections_become_preferences_and_stay_in_the_step():
    use, res = bash("npm install left-pad", "added")
    trace = run(
        user("Add padding to the label."),
        say("Installing a helper.", use),
        res,
        user("No, don't add a dependency. Use String.padStart instead."),
    )
    assert len(trace.steps) == 1
    assert trace.preferences == ["Don't add a dependency. Use String.padStart instead."]


def test_files_commands_and_paths_are_relative_to_cwd():
    edit = call("Write", file_path="/work/shop/src/a.py", content="x")
    use, res = bash("cd /work/shop && git add /work/shop/src/a.py", "")
    trace = run(user("Create a.py"), say("", edit), result(edit, "ok"), say("", use), res)
    assert trace.files == ["src/a.py"]
    assert trace.commands == ["cd . && git add src/a.py"]
    assert trace.cwd == "/work/shop"


def test_verification_prefers_commands_after_last_edit():
    edit = call("Edit", file_path="/work/shop/a.py", old_string="a", new_string="b")
    early, early_res = bash("uv run pytest", "1 failed", error=True)
    late, late_res = bash("uv run pytest -q", "ok")
    lint, lint_res = bash("uv run ruff check .", "ok")
    trace = run(
        user("Fix it."),
        say("", early), early_res,
        say("", edit), result(edit, "ok"),
        say("", late), late_res,
        say("", lint), lint_res,
    )  # fmt: skip
    assert trace.verification == ["uv run pytest -q", "uv run ruff check ."]


def test_empty_input_is_an_empty_trace():
    trace = analyze([])
    assert trace.steps == [] and trace.goal == "" and trace.verification == []
