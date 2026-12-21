from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from deep_stone_crypt import __version__
from deep_stone_crypt.lint import has_errors, lint_file
from deep_stone_crypt.llm import PROVIDER_NAMES, ProviderError, get_provider
from deep_stone_crypt.pipeline import distill
from deep_stone_crypt.render import slugify


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deep-stone-crypt",
        description="Crystallize a finished coding-agent session into a reusable SKILL.md.",
    )
    parser.add_argument("--version", action="version", version=f"dsc {__version__}")
    sub = parser.add_subparsers(dest="command")

    distill_cmd = sub.add_parser("distill", help="turn a session transcript into a SKILL.md")
    distill_cmd.add_argument("session", help="path to the session .jsonl transcript")
    distill_cmd.add_argument("-o", "--output", required=True, help="e.g. skills/<name>/SKILL.md")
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
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "distill":
        return _distill(args)
    if args.command == "lint":
        return _lint(args.file)
    parser.print_help()
    return 0


def _distill(args: argparse.Namespace) -> int:
    out = Path(args.output)
    name = slugify(out.parent.name, "") or None if out.name == "SKILL.md" else None
    try:
        provider = get_provider(args.llm) if args.llm else None
    except ProviderError as exc:
        print(f"dsc: {exc}", file=sys.stderr)
        return 2
    result = distill(args.session, name=name, generalize=args.generalize, provider=provider)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(result.text, encoding="utf-8")
    print(f"read {result.stats.summary()}", file=sys.stderr)
    if result.scrubbed:
        print(f"scrubbed {result.scrubbed}", file=sys.stderr)
    if result.note:
        print(result.note, file=sys.stderr)
    print(f"wrote {out}")
    return _lint(out)


def _lint(path: str | Path) -> int:
    issues = lint_file(path)
    for issue in issues:
        print(f"{path}: {issue}", file=sys.stderr)
    if not issues:
        print(f"{path}: ok")
    return 1 if has_errors(issues) else 0
