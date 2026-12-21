import pytest
from builders import call, result, say, to_events, user

from deep_stone_crypt.analyze import analyze
from deep_stone_crypt.scrub import Scrubber, find_secrets

# Fake credentials are assembled at runtime so the repo never contains a token-shaped string.
GH = "gh" + "p_" + "a1B2c3" * 6
GH_PAT = "github" + "_pat_" + "Z9y8X7" * 5
AWS = "AK" + "IA" + "ABCDEFGH12345678"
SK = "s" + "k-" + "proj" + "-" + "Q" * 24
SLACK = "xo" + "xb-" + "1234567890-abcdefghij"
JWT = ".".join(["ey" + "J" + "h" * 12, "ey" + "J" + "p" * 12, "s" * 12])
GOOGLE = "AI" + "za" + "S" * 35
PEM_HEAD = "-----BEGIN " + "RSA PRIVATE" + " KEY-----"
PEM_TAIL = "-----END " + "RSA PRIVATE" + " KEY-----"


@pytest.mark.parametrize("secret", [GH, GH_PAT, AWS, SK, SLACK, JWT, GOOGLE])
def test_token_formats_are_redacted(secret):
    scrubber = Scrubber()
    out = scrubber.text(f"export it then call the api with {secret} now")
    assert secret not in out
    assert "<redacted>" in out
    assert scrubber.counts["secret"] == 1


def test_private_key_block_is_redacted():
    body = f"{PEM_HEAD}\nMIIEvQIBADANBgkq\nabc123\n{PEM_TAIL}"
    assert Scrubber().text(f"key:\n{body}\nend") == "key:\n<redacted>\nend"


def test_bearer_header_keeps_the_word_but_hides_the_token():
    out = Scrubber().text('curl -H "Authorization: Bearer ' + "t" * 30 + '" http://x')
    assert "Bearer <redacted>" in out and "t" * 30 not in out


def test_url_credentials_are_redacted():
    out = Scrubber().text("git clone https://alice:" + "hunter22" + "@github.com/o/r.git")
    assert out == "git clone https://<redacted>@github.com/o/r.git"


@pytest.mark.parametrize(
    "line",
    [
        "DATABASE_PASSWORD=" + "correct-horse",
        'export API_KEY="' + "abc123xyz" + '"',
        "stripe_secret: " + "value12345",
        '{"access_token": "' + "opaque-value" + '"}',
    ],
)
def test_secret_looking_assignments_keep_the_name_only(line):
    out = Scrubber().text(line)
    assert "<redacted>" in out
    for leaked in ("correct-horse", "abc123xyz", "value12345", "opaque-value"):
        assert leaked not in out


def test_flags_with_secret_values_are_redacted():
    out = Scrubber().text("mytool login --password " + "swordfish" + " --user bob")
    assert out == "mytool login --password <redacted> --user bob"


def test_references_and_placeholders_are_not_redacted():
    text = "API_KEY=$API_KEY and TOKEN=${TOKEN} and PASSWORD=<redacted> and SECRET=x"
    assert Scrubber().text(text) == text


def test_ordinary_text_is_untouched():
    text = "author: me\nsk-learn is a library; ghost_town = 1; token count is high"
    assert Scrubber().text(text) == text


def test_emails_and_home_paths():
    scrubber = Scrubber(home="/Users/ashwin")
    out = scrubber.text("mail bob.smith@corp.io about /Users/ashwin/code/x and /home/carol/y")
    assert out == "mail <email> about ~/code/x and ~/y"
    assert scrubber.summary() == "1 email, 2 path"


def test_generalize_replaces_project_names_hosts_and_ips():
    scrubber = Scrubber(cwd="/work/shop-api", generalize=True, home="/Users/ashwin")
    out = scrubber.text(
        "cd /work/shop-api && curl https://staging.shop-api.dev/v1 http://localhost:8000 10.1.2.3"
    )
    assert out == "cd <project-root> && curl https://<host>/v1 http://localhost:8000 <ip>"


def test_generalize_replaces_bare_project_word_only_on_boundaries():
    scrubber = Scrubber(cwd="/work/shop", generalize=True, home="")
    assert scrubber.text("the shop module, not workshop") == "the <project> module, not workshop"


def test_without_generalize_project_names_stay():
    out = Scrubber(cwd="/work/shop", home="").text("the shop module at 10.1.2.3")
    assert out == "the shop module at 10.1.2.3"


def test_trace_is_scrubbed_recursively_without_mutating_the_input():
    use = call("Bash", command=f"git push https://x:{GH}@github.com/o/r.git")
    trace = analyze(
        to_events(
            user("Push it. My email is dev@corp.io"),
            say("Pushing.", use),
            result(use, "denied for dev@corp.io", error=True),
        )
    )
    clean = Scrubber(cwd="/work/shop", home="").trace(trace)
    blob = repr(clean)
    assert GH not in blob and "dev@corp.io" not in blob
    assert GH in repr(trace)
    assert clean.steps[0].intent == "Push it. My email is <email>"


def test_find_secrets_names_what_matched():
    assert find_secrets("clean text") == []
    assert find_secrets(f"token {GH}") == ["github-token"]
    assert "secret-assignment" in find_secrets("DB_PASSWORD=" + "hunter2hunter2")


def test_system_paths_keep_only_the_file_name():
    out = Scrubber(home="").text("/usr/bin/python: No module named x; run /opt/tools/bin/foo --a")
    assert out == "python: No module named x; run foo --a"
    assert Scrubber(home="").text("see https://x.dev/usr/bin/a and src/usr/b") == (
        "see https://x.dev/usr/bin/a and src/usr/b"
    )
