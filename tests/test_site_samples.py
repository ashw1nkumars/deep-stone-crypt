"""The site only shows real tool output: regenerate samples.json and fail if it drifted."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

from deep_stone_crypt.scrub import SECRET_PATTERNS, find_secrets

SCRIPT = Path(__file__).parent.parent / "scripts" / "make_site_samples.py"


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("make_site_samples", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def generated(script):
    return script.render()


def test_committed_samples_match_a_fresh_run(script, generated):
    committed = script.OUT.read_text(encoding="utf-8")
    assert committed == generated, "run `uv run python scripts/make_site_samples.py` and commit"


def test_samples_hold_no_token_shaped_string(generated):
    assert find_secrets(generated) == []
    for name, pattern in SECRET_PATTERNS:
        assert not pattern.search(generated), name
    for leaked in ("hunter2hunter2", str(Path.home()), "/Users/dev"):
        assert leaked not in generated
    assert not re.search(r"gh[pousr]_[A-Za-z0-9]{20,}", generated)


def test_samples_show_the_expected_cases(generated):
    samples = {s["id"]: s for s in json.loads(generated)["samples"]}
    assert list(samples) == ["clean", "retries", "correction"]
    assert not any(e["failed"] or e["dropped"] for e in samples["clean"]["events"])
    reasons = {e["dropped"] for s in samples.values() for e in s["events"]} - {None}
    assert reasons == {"dead end", "abandoned approach"}
    kinds = {p["kind"] for p in samples["correction"]["scrubbed"]}
    assert {"secret", "email"} <= kinds
    assert any("<redacted>" in e["text"] for e in samples["correction"]["events"])
    for sample in samples.values():
        assert sample["skill"].startswith("---\nname: ")
