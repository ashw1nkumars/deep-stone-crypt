# Identity reel

`reel.svg` is the motion identity of deep-stone-crypt: 11 scenes in 28 seconds, looping. It is drawn
in code (SVG and CSS, no video, no script), so GitHub plays it inline. `reel.mp4` is the same reel
at 1920x1080 and 30 fps for sharing, and `poster.png` is its closing frame. With reduced motion
turned on, the SVG shows the closing frame as a still.

Scenes:
1. Wordmark: `dsc` types on.
2. Lockups: the mark on paper and on ink.
3. Crystal: scribbles resolve into a faceted crystal with the mark in its centre.
4. Session to skill: the "correction" sample session (synthetic) on the left, failed and dropped events struck through, the resulting `SKILL.md` on the right.
5. Scrub: a project path, an email and a key become `<project-root>`, `<email>` and `<redacted>`.
6. CLI: `dsc distill`, `dsc distill --latest` and `dsc list --sessions`.
7. What it keeps (steps, pitfalls, preferences, verification) and what it drops (abandoned approaches).
8. Lint limits: name at most 64 characters, description 1-1024, 500 lines max.
9. Zero runtime dependencies.
10. Spec sheet.
11. Lockup with the tagline.

Every figure in the reel comes from this repository: `README.md` (commands, extraction rules, lint
limits, providers), `pyproject.toml` (no runtime dependencies, Python 3.12 or newer, the `dsc`
script), `src/deep_stone_crypt/scrub.py` and `tests/test_scrub.py` (placeholders and the
generalize example), and `site/src/data/samples.json` (synthetic sample sessions, their skill output
and the `read 20 lines, 20 events` and `scrubbed 1 path` log lines). Colors come from
`site/src/tokens.css`. All sessions shown are synthetic.

Type is Geist Mono (SIL Open Font License 1.1), converted to outlines.
