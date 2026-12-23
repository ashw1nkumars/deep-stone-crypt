from __future__ import annotations

import argparse
from collections.abc import Sequence

from deep_stone_crypt import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deep-stone-crypt",
        description="Crystallize a finished coding-agent session into a reusable SKILL.md.",
    )
    parser.add_argument("--version", action="version", version=f"dsc {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 0
