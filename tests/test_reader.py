from pathlib import Path

import pytest

from deep_stone_crypt.reader import TranscriptError, parse_lines, read_transcript

FIXTURES = Path(__file__).parent / "fixtures"


def test_messy_fixture_never_raises_and_counts_skips():
    events, stats = read_transcript(FIXTURES / "messy.jsonl")
    assert [e.uuid for e in events] == ["u1", "a1", "u2", "a2", "u3", "u4"]
    assert stats.malformed == 4  # bad json, bare list, missing message, non-str content
    assert stats.sidechain == 1
    assert stats.meta == 1
    assert stats.ignored_types == {
        "summary": 1,
        "file-history-snapshot": 1,
        "queue-operation": 1,
        "unknown": 1,
        "system": 1,
    }
    assert stats.events == len(events)


def test_assistant_blocks_are_flattened_and_thinking_dropped():
    events, _ = read_transcript(FIXTURES / "messy.jsonl")
    first = events[1]
    assert first.text == "I will run the test first."
    assert [(u.id, u.name) for u in first.tool_uses] == [("t1", "Bash")]
    assert first.tool_uses[0].input == {"command": "pytest tests/test_login.py -x"}


def test_invalid_tool_uses_are_dropped_and_bad_input_becomes_empty():
    events, _ = read_transcript(FIXTURES / "messy.jsonl")
    uses = events[3].tool_uses
    assert [u.name for u in uses] == ["Read", "Grep"]
    assert uses[1].input == {}


def test_tool_results_accept_string_list_and_missing_content():
    events, _ = read_transcript(FIXTURES / "messy.jsonl")
    assert events[2].tool_results[0].is_error is True
    assert events[2].tool_results[0].content == "1 failed"
    joined, missing = events[4].tool_results
    assert joined.content == "line one\nline two"
    assert missing.content == "" and missing.is_error is False


def test_human_turn_detection():
    events, _ = read_transcript(FIXTURES / "messy.jsonl")
    assert [e.is_human_turn for e in events] == [True, False, False, False, False, True]


def test_parse_lines_skips_blank_lines_and_summarizes():
    events, stats = parse_lines(["", "  ", '{"type":"user","message":{"content":"hi"}}'])
    assert len(events) == 1
    assert stats.lines == 1
    assert stats.summary() == "1 lines, 1 events"


def test_missing_file_raises_transcript_error(tmp_path):
    with pytest.raises(TranscriptError, match="cannot read"):
        read_transcript(tmp_path / "nope.jsonl")


def test_invalid_utf8_is_replaced_not_fatal(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_bytes(b'{"type":"user","message":{"content":"caf\xe9"}}\n')
    events, _ = read_transcript(path)
    assert events[0].text.startswith("caf")


def test_cwd_is_carried_when_present():
    events, _ = read_transcript(FIXTURES / "messy.jsonl")
    assert events[0].cwd == "/work/shop"
    assert events[1].cwd == ""
