"""Command-line entry point."""
from __future__ import annotations

import argparse
import sys

from gitstalgia import __version__


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="gitstalgia",
        description="Turn a local git repository's year into a wrapped-style HTML story.",
    )
    p.add_argument("repo", nargs="?", default=".", help="path to a local git repository (default: .)")
    p.add_argument("--year", type=int, help="calendar year to review (default: current year)")
    p.add_argument("--name", help="display name for the repo (default: directory name)")
    p.add_argument("--out", help="output HTML path (default: <name>-<year>.html)")
    p.add_argument("--config", help="path to a gitstalgia.toml (default: <repo>/gitstalgia.toml if present)")
    p.add_argument("--json", dest="json_out", help="also write the computed model as JSON to this path")
    p.add_argument("--branch", help="ref to walk (default: HEAD)")
    p.add_argument("--quiet", action="store_true", help="suppress progress output")
    p.add_argument("--version", action="store_true", help="print version and exit")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.version:
        print(f"gitstalgia {__version__}")
        return 0
    print("not implemented yet", file=sys.stderr)
    return 1
