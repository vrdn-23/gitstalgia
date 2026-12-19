"""Assemble the JSON model that gets embedded in the page, applying privacy settings."""
from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

from gitstalgia import __version__
from gitstalgia.config import Config
from gitstalgia.gitlog import Commit
from gitstalgia.identity import Person
from gitstalgia.personal import build_index, person_stats, rank_people
from gitstalgia.stats import repo_stats

EMAIL_RE = re.compile(r"<?[\w.+-]+@[\w-]+\.[\w.-]+>?")


def scrub_emails(obj):
    """Remove email addresses from every string in a JSON-like structure.

    A string that *is* an email keeps its local part (so the person stays
    identifiable); an email inside other text is removed."""
    if isinstance(obj, str):
        if EMAIL_RE.fullmatch(obj.strip()):
            return obj.strip().strip("<>").split("@", 1)[0]
        out = EMAIL_RE.sub("", obj)
        return re.sub(r"\s{2,}", " ", out).strip() if out != obj else obj
    if isinstance(obj, list):
        return [scrub_emails(v) for v in obj]
    if isinstance(obj, dict):
        return {k: scrub_emails(v) for k, v in obj.items()}
    return obj


def _strip_subject(d: dict | None) -> dict | None:
    if d is None:
        return None
    return {k: v for k, v in d.items() if k != "subject"}


def build_model(
    cfg: Config,
    repo_path: Path,
    *,
    commits: list[Commit],
    people: dict[str, Person],
    lookup: dict[str, Person],
    merges: int,
    tags: list[tuple[str, datetime]],
    first_seen: dict[str, datetime],
    history_complete: bool,
) -> dict:
    repo = repo_stats(
        cfg.year, commits, people, lookup,
        merges=merges, tags=tags, first_seen=first_seen,
        history_complete=history_complete, paths_mode=cfg.paths, ai_patterns=cfg.ai, bot_patterns=cfg.bots,
        start=cfg.start, end=cfg.end,
    )

    index = build_index(commits, lookup, cfg.ai, cfg.bots)
    humans = [p for p in people.values() if not p.is_bot and id(p) in index and index[id(p)].commits]
    entries = [person_stats(p, index, repo, first_seen, history_complete) for p in humans]
    entries.sort(key=lambda e: (-e["commits"], e["name"].lower()))
    rank_people(entries)

    if cfg.show_emails:
        by_name = {p.name: p for p in humans}
        for e in entries:
            e["emails"] = sorted(by_name[e["name"]].emails)

    if not cfg.show_messages:
        repo["busiest_day"] = _strip_subject(repo.get("busiest_day"))
        if repo.get("sizes"):
            repo["sizes"]["biggest"] = _strip_subject(repo["sizes"].get("biggest"))
        repo.pop("words", None)
        for e in entries:
            for key in ("first_commit", "last_commit", "biggest_commit"):
                e[key] = _strip_subject(e.get(key))
            e.pop("top_words", None)

    if not cfg.show_emails:
        repo = scrub_emails(repo)
        entries = scrub_emails(entries)

    return {
        "meta": {
            "name": cfg.name or Path(repo_path).resolve().name,
            "year": cfg.year,
            "range": {"start": cfg.start.isoformat(), "end": cfg.end.isoformat()},
            "period": cfg.period_label,
            "full_year": cfg.full_year,
            "generated_at": date.today().isoformat(),
            "history_complete": history_complete,
            "show_messages": cfg.show_messages,
            "paths": cfg.paths,
            "tool_version": __version__,
        },
        "repo": repo,
        "people": entries,
    }
