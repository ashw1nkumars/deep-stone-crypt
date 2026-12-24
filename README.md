# deep-stone-crypt

Crystallize a finished coding-agent session into a reusable `SKILL.md`.

<p align="center"><img src="docs/identity/v2/reel.svg" alt="deep-stone-crypt identity reel" width="100%"></p>

Identity reel, also as [MP4](docs/identity/v2/reel.mp4). The first cut is kept in [docs/identity](docs/identity).

You spend a session getting a task right: the commands that work in this repo, the first
attempts that failed, the corrections you had to make. deep-stone-crypt reads the session transcript and
keeps what mattered as a skill file an agent can load next time. It needs no LLM and no
network; an LLM pass is optional polish.

Site: https://ashw1nkumars.github.io/deep-stone-crypt/ (real output of the tool on synthetic
sessions; source in `site/`, samples built by `scripts/make_site_samples.py`).

![deep-stone-crypt site](docs/img/site-desktop.png)

## Install

Python 3.12 or newer, no runtime dependencies.

```
uv sync
uv run dsc --help   # also available as `deep-stone-crypt`
```

## Usage

```
dsc distill session.jsonl -o skills/add-rate-limit/SKILL.md
dsc distill session.jsonl -o skills/add-rate-limit/SKILL.md --generalize
dsc distill session.jsonl -o skills/add-rate-limit/SKILL.md --llm openai-compatible
dsc lint skills/add-rate-limit/SKILL.md
dsc distill --latest
dsc list --sessions
dsc list --dir skills
```

`distill` reads a Claude Code style JSONL transcript, writes the skill, then lints it. The skill
name comes from the output directory, because the Agent Skills format requires the two to match.
Exit codes: 0 success, 1 the result is unusable (lint errors, or no user requests in the
session), 2 a file or provider problem.

`dsc distill --latest` takes the newest transcript of the current project and writes
`skills/<derived name>/SKILL.md`, so after a session it is one command. Transcripts are looked
up in the documented Claude Code layout, `<root>/<working directory with every non-alphanumeric
character replaced by "-">/<session>.jsonl`. The root is `DSC_SESSIONS_DIR` if set, else
`$CLAUDE_CONFIG_DIR/projects`, else `~/.claude/projects`. `dsc list` shows the skills in
`./skills` of the current project; `dsc list --sessions` shows its transcripts, newest first.
Both accept `--project PATH`.

### What it extracts

- Steps: one per request you made, with the files read, the files changed and the commands run.
- Pitfalls: a call that was wrong in itself (command not found, stale edit, wrong flag)
  followed by the call that worked becomes "do X instead of Y". Failing tests and lint runs
  are normal iteration and are not reported.
- Preferences: when you correct the agent ("no, don't add a dependency, write it by hand"),
  the correction is kept as a preference, and work done before the correction on files you
  did not touch again is treated as an abandoned approach and left out.
- Verification: the last passing run of each test, lint or build command.

Transcripts are parsed tolerantly. Unknown line types, malformed lines, sidechain and meta
messages are skipped and counted, and the counts are printed.

### Scrubbing

Before anything is written, deep-stone-crypt redacts common token formats (GitHub, AWS, Slack, Google,
JWT, bearer headers, `sk-` style keys, private key blocks), secret-looking `NAME=value` pairs
and `--password` style flags, credentials in URLs, email addresses, and home-directory paths.
`--generalize` also replaces the project name and root, URL hosts and IPv4 addresses with
placeholders. Redaction is pattern based and best effort: read the result before you share it.
`dsc lint` runs the secret and absolute-path checks again as a second line of defence.

### Optional LLM polish

`--llm PROVIDER` sends the deterministic draft to a model to tighten the wording. The reply is
scrubbed and must pass `lint` with the same skill name, otherwise the draft is written instead.

| Provider | Configuration |
| --- | --- |
| `mock` | none; returns the draft unchanged, useful for testing the plumbing |
| `anthropic` | `ANTHROPIC_API_KEY`, `DSC_ANTHROPIC_MODEL`, optional `DSC_ANTHROPIC_BASE_URL` |
| `openai-compatible` | `DSC_OPENAI_BASE_URL` (for example `http://localhost:8080/v1`), `DSC_OPENAI_MODEL`, optional `DSC_OPENAI_API_KEY` |

The last one works with a local llama.cpp or Ollama server. Network providers use only the
standard library HTTP client. The draft contains text from your session, so only point a
network provider at a service you are happy to send it to.

## The SKILL.md format

Output follows the Agent Skills specification (agentskills.io) as used by Claude Code: YAML
frontmatter with `name` (lowercase letters, digits and single hyphens, at most 64 characters,
equal to the directory name) and `description` (1 to 1024 characters), followed by markdown.
Only those two fields are written, so the file is also valid for claude.ai uploads. `lint`
checks the format, secrets, absolute paths and a 500-line limit.

## Development

```
uv sync
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

The site is a Vite app: `cd site && npm ci && npm run typecheck && npm run lint && npm test &&
npm run build`. After a change to the tool's output, run `uv run python scripts/make_site_samples.py`
to refresh `site/src/data/samples.json` (a test fails when it is stale).

All fixtures are synthetic. `tests/fixtures/make_long_session.py` writes the 220-line session used by the end-to-end
test into a temp directory at test time, so the fake credentials in it are assembled at runtime
and never stored in the repo. Network providers are tested against a local stub server;
nothing in the test suite calls a real API.

## Limitations

- The analysis is heuristic and English-centric (correction and acknowledgement detection).
- It describes what was done, not why. The deterministic output lists files and commands but
  does not summarize the content of edits; the LLM pass or a human edit is what adds that.
- Transcript formats can change; unfamiliar lines are skipped rather than interpreted.
