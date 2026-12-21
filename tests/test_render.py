import json

from builders import call, result, say, to_events, user

from deep_stone_crypt.analyze import analyze
from deep_stone_crypt.lint import lint_text, split_frontmatter
from deep_stone_crypt.render import DESCRIPTION_MAX, render_skill, slugify
from deep_stone_crypt.trace import Trace


def sample_trace() -> Trace:
    bad = call("Bash", command="pytest -q")
    good = call("Bash", command="uv run pytest -q")
    read = call("Read", file_path="/work/shop/app.py")
    edit = call("Edit", file_path="/work/shop/app.py", old_string="a", new_string="b")
    lint = call("Bash", command="uv run ruff check .")
    add = call("Bash", command="uv run python scripts/gen.py")
    return analyze(
        to_events(
            user("Please add a health endpoint to the shop API."),
            say("Reading.", read),
            result(read, "code"),
            user("No, don't add a new dependency. Use the standard library instead."),
            say("Editing.", edit),
            result(edit, "ok"),
            say("Staging.", add),
            result(add, ""),
            say("Testing.", bad),
            result(bad, "Exit code 127\nzsh: command not found: pytest", error=True),
            say("Retrying.", good),
            result(good, "4 passed"),
            say("Linting.", lint),
            result(lint, "All checks passed"),
        )
    )


def test_slugify_drops_stopwords_and_caps_length():
    assert slugify("Please add a health endpoint to the shop API") == "add-health-endpoint-shop-api"
    assert slugify("!!!") == "session-skill"
    assert len(slugify("word " * 100)) <= 64


def test_rendered_skill_has_valid_frontmatter_and_sections():
    text = render_skill(sample_trace())
    fields, body = split_frontmatter(text)
    assert fields["name"] == "add-health-endpoint-shop-api"
    assert 0 < len(fields["description"]) <= DESCRIPTION_MAX
    for heading in ("## When to use", "## Steps", "## Commands", "## Pitfalls", "## Verification"):
        assert heading in body
    assert lint_text(text) == []


def test_render_reads_like_instructions_not_a_log():
    text = render_skill(sample_trace())
    assert "1. Add a health endpoint to the shop API." in text
    assert "Please" not in text.split("---", 2)[2]
    assert (
        "- `pytest -q` fails (zsh: command not found: pytest). Use `uv run pytest -q` instead."
        in text
    )
    assert "- Preference: Don't add a new dependency. Use the standard library instead." in text
    assert "Run `uv run python scripts/gen.py`." in text


def test_failed_commands_are_not_listed_as_steps_and_verification_is_not_duplicated():
    text = render_skill(sample_trace())
    assert "Run `pytest -q`." not in text
    commands_block = text.split("## Commands")[1].split("## Pitfalls")[0]
    assert "uv run python scripts/gen.py" in commands_block
    assert "ruff" not in commands_block
    assert "uv run ruff check ." in text.split("## Verification")[1]


def test_name_override_and_empty_trace():
    text = render_skill(Trace(), name="my-skill")
    assert "name: my-skill" in text
    assert "## Steps" not in text
    assert lint_text(text, directory="my-skill") == []


def test_description_is_json_quoted_and_angle_brackets_replaced():
    trace = Trace(goal='Fix: the "x" <thing> # now')
    fields, _ = split_frontmatter(render_skill(trace))
    assert "<" not in fields["description"]
    assert fields["description"].startswith('Fix: the "x" [thing] # now')
    assert json.loads(f'"{fields["name"]}"') == fields["name"]


def test_very_long_goal_keeps_description_within_limit():
    fields, _ = split_frontmatter(render_skill(Trace(goal="word " * 600)))
    assert len(fields["description"]) <= DESCRIPTION_MAX
