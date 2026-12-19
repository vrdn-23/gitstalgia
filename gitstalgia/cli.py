"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import NoReturn

from gitstalgia import __version__
from gitstalgia.config import Config, load_config
from gitstalgia.gitlog import (
    NotARepo,
    first_seen,
    is_shallow,
    merge_count_between,
    read_commits_between,
    tags_between,
)
from gitstalgia.identity import resolve_people
from gitstalgia.model import build_model
from gitstalgia.render import render_html
from gitstalgia.themes import DEFAULT_THEME, Theme, ThemeNotFound, list_themes, load_theme

EXIT_OK, EXIT_NOT_A_REPO, EXIT_NO_COMMITS, EXIT_USAGE = 0, 1, 2, 3


class NoCommits(Exception):
    """The repository has no commits in the requested range."""


class _Parser(argparse.ArgumentParser):
    """argparse exits 2 on a bad flag, which is our "no commits" code; usage errors are 3."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(EXIT_USAGE, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    p = _Parser(
        prog="gitstalgia",
        description="Turn a local git repository's year into a wrapped-style HTML story.",
    )
    p.add_argument("repo", nargs="?", default=".", help="path to a local git repository (default: .)")
    p.add_argument("--year", type=int, help="calendar year to review (default: current year)")
    p.add_argument("--since", help="start date YYYY-MM-DD (inclusive); with --until, replaces --year")
    p.add_argument("--until", help="end date YYYY-MM-DD (inclusive); alone, means the year ending there")
    p.add_argument("--name", help="display name for the repo (default: directory name)")
    p.add_argument("--out", help="output HTML path (default: <name>-<year>.html)")
    p.add_argument("--config", help="path to a gitstalgia.toml (default: <repo>/gitstalgia.toml if present)")
    p.add_argument("--json", dest="json_out", help="also write the computed model as JSON to this path")
    p.add_argument("--from-json", dest="from_json",
                   help="skip git: render the HTML from a model written earlier with --json")
    p.add_argument("--branch", help="ref to walk (default: HEAD)")
    p.add_argument("--theme", help="look and voice of the page (default: wrapped; see --list-themes)")
    p.add_argument("--list-themes", dest="list_themes", action="store_true", help="list the themes and exit")
    p.add_argument("--no-compress", dest="no_compress", action="store_true",
                   help="embed the model as plain JSON instead of gzip+base64 (bigger, but greppable)")
    p.add_argument("--quiet", action="store_true", help="suppress progress output")
    p.add_argument("--version", action="store_true", help="print version and exit")
    return p


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "repo"


def default_out_path(model: dict) -> Path:
    """``<slug>-<year>.html``, or ``<slug>-<since>-<until>.html`` for a partial range."""
    meta = model["meta"]
    rng = meta.get("range")
    suffix = f"{rng['start']}-{rng['end']}" if rng and not meta.get("full_year", True) else str(meta["year"])
    return Path(f"{slugify(meta['name'])}-{suffix}.html")


def _human_size(n: int) -> str:
    return f"{n / 1_000_000:.1f} MB" if n >= 1_000_000 else f"{n / 1000:.0f} KB"


def config_for(args: argparse.Namespace, repo: Path) -> Config:
    """The repo-local gitstalgia.toml (or --config) merged with the command line."""
    local_toml = repo / "gitstalgia.toml"
    config_path = Path(args.config) if args.config else (local_toml if local_toml.is_file() else None)
    return load_config(
        config_path,
        {"year": args.year, "since": args.since, "until": args.until,
         "name": args.name, "out": args.out, "branch": args.branch, "theme": args.theme},
    )


def analyse(cfg: Config, repo: Path, say: Callable[[str], None]) -> dict:
    """Read the repository and compute the model. Raises NotARepo, RuntimeError (git failed) or NoCommits."""
    t0 = time.perf_counter()
    say(f"Reading commits for {cfg.period_label} from {repo} ({cfg.branch})…")
    commits = read_commits_between(repo, cfg.since, cfg.until, cfg.branch)
    if not commits:
        raise NoCommits(f"No commits found in {cfg.period_label} on {cfg.branch}")
    say(f"  {len(commits):,} commits in {time.perf_counter() - t0:.1f}s")
    merges = merge_count_between(repo, cfg.since, cfg.until, cfg.branch)
    tags = tags_between(repo, cfg.since, cfg.until, cfg.tag_pattern)
    seen = first_seen(repo, cfg.branch)
    history_complete = not is_shallow(repo)

    people, lookup = resolve_people(commits, cfg.aliases, cfg.rules)
    n_bots = sum(1 for p in people.values() if p.is_bot)
    say(f"  {len(people) - n_bots:,} people, {n_bots} bots")
    if not history_complete:
        say("  shallow clone: newcomer stats skipped")
    model = build_model(
        cfg, repo, commits=commits, people=people, lookup=lookup,
        merges=merges, tags=tags, first_seen=seen, history_complete=history_complete,
    )
    say(f"  stats computed in {time.perf_counter() - t0:.1f}s")
    return model


def write_page(model: dict, theme: Theme, out: Path, compress: bool) -> int:
    """Render and write the page; returns the size in bytes."""
    html = render_html(model, theme, compress=compress)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return len(html.encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.version:
        print(f"gitstalgia {__version__}")
        return EXIT_OK

    def say(msg: str) -> None:
        if not args.quiet:
            print(msg, file=sys.stderr)

    def fail(msg: str, code: int) -> int:
        print(f"gitstalgia: {msg}", file=sys.stderr)
        return code

    # usage: flags, config file, theme, JSON model
    cfg: Config | None = None
    try:
        if args.list_themes:
            for t in list_themes():
                print(f"{t.name:<16} {t.title:<16} {t.tagline}")
            return EXIT_OK
        if args.from_json:
            model = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
            theme, out = load_theme(args.theme or DEFAULT_THEME), args.out
        else:
            repo = Path(args.repo).expanduser().resolve()
            cfg = config_for(args, repo)
            theme, out = load_theme(cfg.theme), cfg.out
    except ThemeNotFound as e:
        return fail(str(e), EXIT_USAGE)
    except (ValueError, OSError) as e:
        return fail(f"bad config: {e}", EXIT_USAGE)

    # the repository itself
    if cfg is not None:
        try:
            model = analyse(cfg, repo, say)
        except NotARepo as e:
            return fail(f"{repo} is not a git repository ({e})", EXIT_NOT_A_REPO)
        except RuntimeError as e:
            return fail(str(e), EXIT_NOT_A_REPO)
        except NoCommits as e:
            return fail(str(e), EXIT_NO_COMMITS)

    out_path = Path(out) if out else default_out_path(model)
    try:
        size = write_page(model, theme, out_path, compress=not args.no_compress)
        say(f"Wrote {out_path} ({_human_size(size)}, theme {theme.name})")
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")
            say(f"Wrote {args.json_out}")
    except OSError as e:
        return fail(f"cannot write {out_path}: {e.strerror or e}", EXIT_USAGE)
    return EXIT_OK
