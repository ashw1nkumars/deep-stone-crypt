import pytest

from deep_stone_crypt.lint import has_errors, lint_file, lint_text

GOOD = (
    '---\nname: do-thing\ndescription: "Does the thing. Use when asked."\n---\n\n'
    "# Do thing\n\nBody.\n"
)
GH = "gh" + "p_" + "a1B2c3" * 6


def messages(text, directory=None):
    return [str(i) for i in lint_text(text, directory)]


def test_valid_skill_has_no_issues():
    assert lint_text(GOOD, directory="do-thing") == []


def test_missing_frontmatter():
    out = messages("# just a heading\n")
    assert any("frontmatter missing" in m for m in out)


@pytest.mark.parametrize(
    "name", ["Do-Thing", "-lead", "trail-", "double--hyphen", "has space", "x" * 65]
)
def test_bad_names_are_rejected(name):
    text = GOOD.replace("name: do-thing", f"name: {name}")
    assert has_errors(lint_text(text))


def test_name_must_match_directory():
    assert any("does not match its directory" in m for m in messages(GOOD, directory="other"))


def test_description_missing_empty_and_too_long():
    assert has_errors(
        lint_text(GOOD.replace('description: "Does the thing. Use when asked."\n', ""))
    )
    assert has_errors(lint_text(GOOD.replace('"Does the thing. Use when asked."', '""')))
    long = GOOD.replace("Does the thing. Use when asked.", "x" * 1025)
    assert any("longer than 1024" in m for m in messages(long))


def test_secret_and_absolute_path_are_errors():
    assert any("possible secret" in m for m in messages(GOOD + f"token {GH}\n"))
    assert any("absolute path" in m for m in messages(GOOD + "see /Users/someone/code\n"))


def test_relative_and_home_paths_are_allowed():
    assert lint_text(GOOD + "see ~/code and ./src and src/a.py and https://x.dev/home/a\n") == []


def test_unknown_field_is_only_a_warning():
    text = GOOD.replace("---\n\n#", "color: red\n---\n\n#", 1)
    issues = lint_text(text)
    assert [i.level for i in issues] == ["warning"]
    assert not has_errors(issues)


def test_size_limit_and_empty_body():
    assert any("longer than 500 lines" in m for m in messages(GOOD + "line\n" * 600))
    assert any("body is empty" in m for m in messages('---\nname: a\ndescription: "b"\n---\n'))


def test_lint_file_checks_directory_name_and_reports_unreadable(tmp_path):
    skill = tmp_path / "do-thing" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text(GOOD)
    assert lint_file(skill) == []
    wrong = tmp_path / "wrong" / "SKILL.md"
    wrong.parent.mkdir()
    wrong.write_text(GOOD)
    assert has_errors(lint_file(wrong))
    assert has_errors(lint_file(tmp_path / "missing.md"))


def test_single_quoted_and_plain_values_parse():
    text = "---\nname: a-b\ndescription: 'It''s fine'\n---\nbody\n"
    assert lint_text(text) == []
