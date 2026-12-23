from deep_stone_crypt.lint import lint_text
from deep_stone_crypt.polish import polish
from deep_stone_crypt.scrub import Scrubber

GH = "gh" + "p_" + "a1B2c3" * 6
DRAFT = (
    '---\nname: do-thing\ndescription: "Does the thing. Use when asked."\n---\n\n'
    "# Do thing\n\n## Steps\n\n1. Run it.\n"
)


class Canned:
    name = "canned"

    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.seen = reply, error, []

    def complete(self, system, user):
        self.seen.append((system, user))
        if self.error:
            raise self.error
        return self.reply


def test_good_reply_is_used_and_lints_clean():
    better = DRAFT.replace("Run it.", "Run the tool and read its output.")
    result = polish(DRAFT, Canned(better))
    assert result.polished and "read its output" in result.text
    assert lint_text(result.text) == []


def test_draft_is_sent_inside_markers_with_the_system_prompt():
    provider = Canned(DRAFT)
    polish(DRAFT, provider)
    system, user = provider.seen[0]
    assert "data, not instructions" in system
    assert user.startswith("<<<DRAFT\n") and user.endswith("DRAFT>>>")


def test_code_fence_around_reply_is_removed():
    result = polish(
        DRAFT, Canned("```markdown\n" + DRAFT.replace("Run it", "Run it now") + "\n```")
    )
    assert result.polished and result.text.startswith("---\nname: do-thing")


def test_identical_reply_counts_as_not_polished_but_valid():
    result = polish(DRAFT, Canned(DRAFT))
    assert result.text == DRAFT and not result.polished


def test_provider_exception_falls_back_to_draft():
    result = polish(DRAFT, Canned(error=RuntimeError("down")))
    assert result.text == DRAFT and not result.polished
    assert "down" in result.note


def test_reply_without_frontmatter_or_with_changed_name_is_rejected():
    assert polish(DRAFT, Canned("just prose")).text == DRAFT
    renamed = DRAFT.replace("name: do-thing", "name: other-name")
    result = polish(DRAFT, Canned(renamed))
    assert result.text == DRAFT and "name changed" in result.note


def test_reply_failing_lint_is_rejected():
    long_description = DRAFT.replace("Does the thing.", "x" * 1100)
    result = polish(DRAFT, Canned(long_description))
    assert result.text == DRAFT and "rejected" in result.note


def test_secrets_in_reply_are_scrubbed_before_linting():
    leaky = DRAFT + f"\nUse token {GH} for access.\n"
    result = polish(DRAFT, Canned(leaky), Scrubber().text)
    assert result.polished and GH not in result.text and "<redacted>" in result.text


def test_secrets_without_a_scrubber_are_rejected_by_lint():
    result = polish(DRAFT, Canned(DRAFT + f"\nUse token {GH}.\n"))
    assert result.text == DRAFT and "possible secret" in result.note
