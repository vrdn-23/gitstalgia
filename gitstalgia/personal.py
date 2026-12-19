"""Per-person statistics for the personal chapter.

``build_index`` walks the year's commits once and records, per person, their
own commits plus the credit they received on other people's commits
(co-authorship, reviews). ``person_stats`` then only touches that person's
slice, so the whole personal pass is linear in commits, not people × commits.
"""
from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime

from gitstalgia.gitlog import Commit
from gitstalgia.identity import DEFAULT_AI_PATTERNS, Person, ai_label, fnv1a32
from gitstalgia.personas import archetype, time_persona
from gitstalgia.stats import (
    biggest_commit,
    busiest_day,
    day_key,
    directory_shares,
    first_seen_for,
    hot_files,
    is_bot_name,
    language_shares,
    longest_streak,
    person_for,
    pr_number,
    resolve_trailer_name,
    time_buckets,
    top_words,
    trailer_identity,
    trailers_of,
    type_counts,
)


@dataclass
class PersonIndex:
    commits: list[Commit] = field(default_factory=list)
    coauthors: Counter = field(default_factory=Counter)  # human co-authors, either direction
    reviews_given: int = 0
    ai_assisted: int = 0  # own commits with an AI co-author


def build_index(
    commits: list[Commit],
    lookup: dict[str, Person],
    ai_patterns: list[str] | None = None,
    bot_patterns: list[str] | None = None,
) -> dict[int, PersonIndex]:
    """One pass over all commits → ``{id(person): PersonIndex}``."""
    ai_patterns = DEFAULT_AI_PATTERNS if ai_patterns is None else ai_patterns
    idx: dict[int, PersonIndex] = defaultdict(PersonIndex)
    by_name: dict[str, Person] = {}
    for p in lookup.values():
        by_name.setdefault(p.name, p)
    for c in commits:
        author = person_for(c, lookup)
        if author is None or author.is_bot:
            continue
        me = idx[id(author)]
        me.commits.append(c)
        t = trailers_of(c)
        had_ai = False
        for v in t.get("co-authored-by", []):
            other = resolve_trailer_name(v, lookup)
            if ai_label(other, ai_patterns, trailer_identity(v)[1]):
                had_ai = True
                continue
            if other == author.name or is_bot_name(other, lookup, bot_patterns):
                continue
            me.coauthors[other] += 1
            op = by_name.get(other)
            if op is not None:
                idx[id(op)].coauthors[author.name] += 1
        if had_ai:
            me.ai_assisted += 1
        for v in t.get("reviewed-by", []) + t.get("approved-by", []):
            reviewer = by_name.get(resolve_trailer_name(v, lookup))
            if reviewer is not None and reviewer is not author and not reviewer.is_bot:
                idx[id(reviewer)].reviews_given += 1
    return idx


def _commit_ref(c: Commit) -> dict:
    return {"date": day_key(c), "subject": c.subject}


def person_stats(
    person: Person,
    index: dict[int, PersonIndex],
    repo: dict,
    first_seen: dict[str, datetime],
    history_complete: bool,
) -> dict:
    me = index.get(id(person), PersonIndex())
    mine = me.commits
    mine_chrono = sorted(mine, key=lambda c: c.authored)
    buckets = time_buckets(mine)
    by_day = buckets["by_day"]
    total = len(mine)
    sizes = [c.lines for c in mine]
    repo_total = max(repo.get("commits", 0), 1)
    rng = repo.get("range", {})
    seen = first_seen_for(person, first_seen)
    big = biggest_commit(mine)
    paths = {f.path for c in mine for f in c.files}

    p: dict = {
        "name": person.name,
        "email_hashes": sorted(fnv1a32(e) for e in person.emails),
        "commits": total,
        "share": round(total / repo_total, 3),
        "lines": {
            "added": sum(f.added for c in mine for f in c.files),
            "removed": sum(f.removed for c in mine for f in c.files),
        },
        "files": len(paths),
        "prs": sum(1 for c in mine if pr_number(c.subject) is not None),
        "reviews_given": me.reviews_given,
        "ai_assisted": me.ai_assisted,
        "active_days": len(by_day),
        "longest_streak": longest_streak(by_day),
        "busiest_day": busiest_day(by_day),
        **buckets,
        "favorite_hour": max(range(24), key=lambda h: (buckets["by_hour"][h], -h)) if total else None,
        "favorite_weekday": max(range(7), key=lambda d: (buckets["by_weekday"][d], -d)) if total else None,
        "median_lines": int(statistics.median(sizes)) if sizes else 0,
        "one_liners": sum(1 for s in sizes if s == 1),
        "types": type_counts(mine),
        "top_words": [list(w) for w in top_words((c.subject for c in mine), 5)],
        "languages": language_shares(mine, 5),
        "coauthors": [{"name": n, "commits": k} for n, k in me.coauthors.most_common(3)],
        "first_commit": _commit_ref(mine_chrono[0]) if mine_chrono else None,
        "last_commit": _commit_ref(mine_chrono[-1]) if mine_chrono else None,
        "biggest_commit": {"lines": big.lines, "subject": big.subject, "date": day_key(big)} if big else None,
        "is_newcomer": bool(
            history_complete and seen is not None and mine_chrono
            and rng.get("start", "0000") <= seen.date().isoformat() <= rng.get("end", "9999")
        ),
    }
    p["lines"]["net"] = p["lines"]["added"] - p["lines"]["removed"]
    if "directories" in repo:
        p["directories"] = directory_shares(mine, 5)
    if "hot_files" in repo:
        p["hot_files"] = hot_files(mine, 5)
    p["time_persona"] = time_persona(p["by_hour"], p["by_weekday"], total)
    p["archetype"] = archetype(p, repo)
    return p


def rank_people(entries: list[dict]) -> None:
    """Set ``rank`` (1-based, ties share) and ``percentile`` (top X %, rounded up) in place."""
    ordered = sorted(entries, key=lambda e: -e["commits"])
    n = len(ordered)
    rank = 0
    prev = None
    for i, e in enumerate(ordered, start=1):
        if e["commits"] != prev:
            rank = i
            prev = e["commits"]
        e["rank"] = rank
        e["percentile"] = math.ceil(rank / n * 100) if n else 100
