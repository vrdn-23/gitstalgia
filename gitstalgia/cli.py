"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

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
from gitstalgia.personas import archetype, time_persona
from gitstalgia.render import render_html
from gitstalgia.themes import ThemeNotFound, list_themes, load_theme

EXIT_OK, EXIT_NOT_A_REPO, EXIT_NO_COMMITS = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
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


def backfill_persona_vars(model: dict) -> None:
    """Models written by 0.1.x carry archetypes without template ``vars``; recompute so themes can re-voice them."""
    repo = model.get("repo", {})
    for p in model.get("people", []):
        if "vars" not in p.get("archetype", {}):
            p["archetype"] = archetype(p, repo)
        if "vars" not in p.get("time_persona", {}):
            p["time_persona"] = time_persona(p["by_hour"], p["by_weekday"], p.get("commits", 0))


def _human_size(n: int) -> str:
    return f"{n / 1_000_000:.1f} MB" if n >= 1_000_000 else f"{n / 1000:.0f} KB"


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.version:
        print(f"gitstalgia {__version__}")
        return EXIT_OK
    if args.list_themes:
        try:
            for t in list_themes():
                print(f"{t.name:<16} {t.title:<16} {t.tagline}")
        except (ValueError, OSError) as e:
            print(f"gitstalgia: broken theme: {e}", file=sys.stderr)
            return EXIT_NOT_A_REPO
        return EXIT_OK

    def say(msg: str) -> None:
        if not args.quiet:
            print(msg, file=sys.stderr)

    if args.from_json:
        try:
            model = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"gitstalgia: cannot read {args.from_json}: {e}", file=sys.stderr)
            return EXIT_NOT_A_REPO
        meta = model["meta"]
        out_path = Path(args.out) if args.out else Path(f"{slugify(meta['name'])}-{meta['year']}.html")
        try:
            theme = load_theme(args.theme or "wrapped")
        except (ThemeNotFound, ValueError, OSError) as e:
            print(f"gitstalgia: {e}", file=sys.stderr)
            return EXIT_NOT_A_REPO
        backfill_persona_vars(model)
        html = render_html(model, theme, compress=not args.no_compress)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
        say(f"Wrote {out_path} ({_human_size(len(html.encode('utf-8')))})")
        return EXIT_OK

    repo = Path(args.repo).expanduser().resolve()
    local_toml = repo / "gitstalgia.toml"
    config_path = Path(args.config) if args.config else (local_toml if local_toml.is_file() else None)
    try:
        cfg: Config = load_config(
            config_path,
            {"year": args.year, "since": args.since, "until": args.until,
             "name": args.name, "out": args.out, "branch": args.branch, "theme": args.theme},
        )
        theme = load_theme(cfg.theme)
    except ThemeNotFound as e:
        print(f"gitstalgia: {e}", file=sys.stderr)
        return EXIT_NOT_A_REPO
    except (ValueError, OSError) as e:
        print(f"gitstalgia: bad config: {e}", file=sys.stderr)
        return EXIT_NOT_A_REPO

    t0 = time.perf_counter()
    try:
        say(f"Reading commits for {cfg.period_label} from {repo} ({cfg.branch})…")
        commits = read_commits_between(repo, cfg.since, cfg.until, cfg.branch)
        if not commits:
            print(f"gitstalgia: No commits found in {cfg.period_label} on {cfg.branch}", file=sys.stderr)
            return EXIT_NO_COMMITS
        say(f"  {len(commits):,} commits in {time.perf_counter() - t0:.1f}s")
        merges = merge_count_between(repo, cfg.since, cfg.until, cfg.branch)
        tags = tags_between(repo, cfg.since, cfg.until, cfg.tag_pattern)
        seen = first_seen(repo, cfg.branch)
        history_complete = not is_shallow(repo)
    except NotARepo as e:
        print(f"gitstalgia: {repo} is not a git repository ({e})", file=sys.stderr)
        return EXIT_NOT_A_REPO
    except RuntimeError as e:
        print(f"gitstalgia: {e}", file=sys.stderr)
        return EXIT_NOT_A_REPO

    rules = cfg.classifier()
    people, lookup = resolve_people(commits, cfg.aliases, rules)
    n_bots = sum(1 for p in people.values() if p.is_bot)
    say(f"  {len(people) - n_bots:,} people, {n_bots} bots")
    if not history_complete:
        say("  shallow clone: newcomer stats skipped")

    model = build_model(
        cfg, repo, commits=commits, people=people, lookup=lookup, rules=rules,
        merges=merges, tags=tags, first_seen=seen, history_complete=history_complete,
    )
    say(f"  stats computed in {time.perf_counter() - t0:.1f}s")

    suffix = str(cfg.year) if cfg.full_year else f"{cfg.since.isoformat()}-{cfg.until.isoformat()}"
    out_path = Path(cfg.out) if cfg.out else Path(f"{slugify(model['meta']['name'])}-{suffix}.html")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html = render_html(model, theme, compress=not args.no_compress)
    out_path.write_text(html, encoding="utf-8")
    say(f"Wrote {out_path} ({_human_size(len(html.encode('utf-8')))}, theme {theme.name})")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")
        say(f"Wrote {args.json_out}")
    return EXIT_OK
