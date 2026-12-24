# Identity reel

`reel.svg` is the motion identity of deep-stone-crypt: 10 scenes in 28 seconds, looping. It is drawn
in code (SVG and CSS, no video, no script), so GitHub plays it inline. `reel.mp4` is the same reel
at 2560x1440 and 30 fps for sharing, and `poster.png` is its closing frame. With reduced motion
turned on, the SVG shows the closing frame as a still.

Scenes:
1. Intro: about 40 fragments of the synthetic sample sessions (tags `you`, `agent`, `Read`, `Edit`, `Grep`, `Bash`, file names, commands) drift, snap into a lattice and condense into the `dsc` mark.
2. Crystal: scribbles resolve into a faceted crystal with the mark in its centre.
3. Session to skill: the "correction" sample session (synthetic) on the left, failed and dropped events struck through, the resulting `SKILL.md` on the right.
4. Scrub: a project path, an email and a key become `<project-root>`, `<email>` and `<redacted>`.
5. CLI: `dsc distill`, `dsc distill --latest` and `dsc list --sessions`.
6. What it keeps (steps, pitfalls, preferences, verification) and what it drops (abandoned approaches).
7. Lint limits: name at most 64 characters, description 1-1024, 500 lines max.
8. Zero runtime dependencies.
9. Spec sheet.
10. Outro: a SKILL.md frontmatter block, two `---` rules close around the mark, `name: deep-stone-crypt`, the description and the URL.

Every figure in the reel comes from this repository: `README.md` (commands, extraction rules, lint
limits, providers), `pyproject.toml` (no runtime dependencies, Python 3.12 or newer, the `dsc`
script), `src/deep_stone_crypt/scrub.py` and `tests/test_scrub.py` (placeholders and the
generalize example), and `site/src/data/samples.json` (synthetic sample sessions, their skill output
and the `read 20 lines, 20 events` and `scrubbed 1 path` log lines). Colors come from
`site/src/tokens.css`. All sessions shown are synthetic.

Type is Geist Mono (SIL Open Font License 1.1), converted to outlines.
