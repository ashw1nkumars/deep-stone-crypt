from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from deep_stone_crypt import __version__
from deep_stone_crypt.lint import has_errors, lint_file, split_frontmatter
from deep_stone_crypt.listing import DEFAULT_DIR, list_skills
from deep_stone_crypt.llm import PROVIDER_NAMES, ProviderError, get_provider
from deep_stone_crypt.pipeline import distill
from deep_stone_crypt.reader import TranscriptError
from deep_stone_crypt.render import slugify
from deep_stone_crypt.sessions import (
    SessionNotFound,
    latest_session,
    project_sessions,
    sessions_root,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deep-stone-crypt",
        description="Crystallize a finished coding-agent session into a reusable SKILL.md.",
    )
    parser.add_argument("--version", action="version", version=f"dsc {__version__}")
    sub = parser.add_subparsers(dest="command")

    distill_cmd = sub.add_parser("distill", help="turn a session transcript into a SKILL.md")
    distill_cmd.add_argument("session", nargs="?", help="path to the session .jsonl transcript")
    distill_cmd.add_argument(
        "--latest",
        action="store_true",
        help="use the newest transcript of the current project (see DSC_SESSIONS_DIR)",
    )
    distill_cmd.add_argument(
        "-o",
        "--output",
        help="e.g. skills/<name>/SKILL.md (default with --latest: skills/<derived name>/SKILL.md)",
    )
    distill_cmd.add_argument(
        "--generalize", action="store_true", help="replace project-specific names with placeholders"
    )

    distill_cmd.add_argument(
        "--llm",
        metavar="PROVIDER",
        help=f"optional polish pass; one of: {', '.join(PROVIDER_NAMES)}",
    )

    lint_cmd = sub.add_parser("lint", help="check a SKILL.md")
    lint_cmd.add_argument("file")

    list_cmd = sub.add_parser("list", help="list the skills in a directory")
    list_cmd.add_argument(
        "--dir", help=f"skills folder (default: ./{DEFAULT_DIR} in the current project)"
    )
    list_cmd.add_argument(
        "--sessions", action="store_true", help="list this project's session transcripts instead"
    )
    list_cmd.add_argument("--project", help="project directory (default: the current one)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "distill":
        return _distill(args)
    if args.command == "lint":
        return _lint(args.file)
    if args.command == "list":
        return _list(args)
    parser.print_help()
    return 0


def _distill(args: argparse.Namespace) -> int:
    if bool(args.session) == args.latest:
        return _fail("give a session file or --latest, not both and not neither", 2)
    if not args.latest and not args.output:
        return _fail("-o/--output is required unless --latest is used", 2)
    session = args.session
    if args.latest:
        try:
            session = str(latest_session(sessions_root(), Path.cwd()).path)
        except SessionNotFound as exc:
            return _fail(str(exc), 2)
        print(f"using {session}", file=sys.stderr)
    out = Path(args.output) if args.output else None
    if out and (out.is_dir() or args.output.endswith("/")):
        out = out / "SKILL.md"
    name = None
    if out and out.name == "SKILL.md":
        name = slugify(out.parent.name, "") or None
    try:
        provider = get_provider(args.llm) if args.llm else None
        result = distill(session, name=name, generalize=args.generalize, provider=provider)
    except (ProviderError, TranscriptError) as exc:
        return _fail(str(exc), 2)
    print(f"read {result.stats.summary()}", file=sys.stderr)
    if not result.trace.steps:
        return _fail(
            "no user requests found in the session; is this a Claude Code JSONL transcript?", 1
        )
    if out is None:
        fields, _ = split_frontmatter(result.text)
        out = Path(DEFAULT_DIR) / (fields or {}).get("name", "session-skill") / "SKILL.md"
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(result.text, encoding="utf-8")
    except OSError as exc:
        return _fail(f"cannot write {out}: {exc.strerror or exc}", 2)
    if result.scrubbed:
        print(f"scrubbed {result.scrubbed}", file=sys.stderr)
    if result.note:
        print(result.note, file=sys.stderr)
    print(f"wrote {out}")
    return _lint(out)


def _list(args: argparse.Namespace) -> int:
    project = Path(args.project) if args.project else Path.cwd()
    if args.sessions:
        return _list_sessions(project.resolve())
    directory = args.dir or str(project / DEFAULT_DIR)
    try:
        skills = list_skills(directory)
    except NotADirectoryError:
        return _fail(
            f"no such directory: {directory} (use --dir to point at your skills folder)", 2
        )
    if not skills:
        print(f"no skills found in {directory} (looking for <name>/SKILL.md)")
        return 0
    width = max(len(s.name) for s in skills)
    for skill in skills:
        mark = " " if skill.valid else "!"
        summary = (
            skill.description if len(skill.description) <= 70 else skill.description[:67] + "..."
        )
        print(f"{mark} {skill.name.ljust(width)}  {summary}")
    if not all(s.valid for s in skills):
        print("! marks skills that fail lint; run `dsc lint <file>` for details", file=sys.stderr)
    return 0


def _list_sessions(project: Path) -> int:
    sessions = project_sessions(sessions_root(), project)
    if not sessions:
        print(f"no session transcripts for {project} under {sessions_root()}")
        return 0
    for session in sessions:
        stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(session.modified))
        print(f"{stamp}  {session.size // 1024:>6} KB  {session.path.name}")
    return 0


def _fail(message: str, code: int) -> int:
    print(f"dsc: {message}", file=sys.stderr)
    return code


def _lint(path: str | Path) -> int:
    issues = lint_file(path)
    for issue in issues:
        print(f"{path}: {issue}", file=sys.stderr)
    if not issues:
        print(f"{path}: ok")
    return 1 if has_errors(issues) else 0
