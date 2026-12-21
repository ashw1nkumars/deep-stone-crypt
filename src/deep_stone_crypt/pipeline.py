"""Transcript in, SKILL.md text out."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from deep_stone_crypt.analyze import analyze
from deep_stone_crypt.events import ReadStats
from deep_stone_crypt.llm import Provider
from deep_stone_crypt.polish import polish
from deep_stone_crypt.reader import read_transcript
from deep_stone_crypt.render import render_skill
from deep_stone_crypt.scrub import Scrubber
from deep_stone_crypt.trace import Trace


@dataclass
class Distilled:
    text: str
    trace: Trace
    stats: ReadStats
    scrubbed: str
    note: str = ""


def distill(
    path: str | Path,
    *,
    name: str | None = None,
    generalize: bool = False,
    provider: Provider | None = None,
) -> Distilled:
    events, stats = read_transcript(path)
    trace = analyze(events)
    scrubber = Scrubber(cwd=trace.cwd, generalize=generalize)
    clean = scrubber.trace(trace)
    text = scrubber.text(render_skill(clean, name=name))
    note = ""
    if provider is not None:
        polished = polish(text, provider, scrubber.text)
        text, note = polished.text, polished.note
    return Distilled(text=text, trace=clean, stats=stats, scrubbed=scrubber.summary(), note=note)
