"""Per-person statistics for the personal chapter."""
from __future__ import annotations

import math
import statistics
from collections import Counter
from datetime import datetime

from gitstalgia.gitlog import Commit
from gitstalgia.identity import Person, fnv1a32
from gitstalgia.personas import archetype, time_persona
from gitstalgia.stats import (
    biggest_commit,
    busiest_day,
    day_key,
    directory_shares,
    extract_trailers,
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
    type_counts,
)


def _commit_ref(c: Commit) -> dict:
    return {"date": day_key(c), "subject": c.subject}


def person_stats(
    person: Person,
    commits: list[Commit],
    lookup: dict[str, Person],
    repo: dict,
    first_seen: dict[str, datetime],
    history_complete: bool,
) -> dict:
    """Stats for one person. ``commits`` is the whole year's list; co-author and
    review credit come from other people's commits."""
    mine = [c for c in commits if person_for(c, lookup) is person]
    mine_chrono = sorted(mine, key=lambda c: c.authored)
    buckets = time_buckets(mine)
    by_day = buckets["by_day"]
    total = len(mine)
    sizes = [c.lines for c in mine]

    coauthors: Counter[str] = Counter()
    reviews_given = 0
    for c in commits:
        t = extract_trailers(c.body)
        author = person_for(c, lookup)
        co_names = [resolve_trailer_name(v, lookup) for v in t.get("co-authored-by", [])]
        if author is person:
            for n in co_names:
                if n != person.name and not is_bot_name(n, lookup):
                    coauthors[n] += 1
        elif author is not None and person.name in co_names and not author.is_bot:
            coauthors[author.name] += 1
        for v in t.get("reviewed-by", []) + t.get("approved-by", []):
            if resolve_trailer_name(v, lookup) == person.name and author is not person:
                reviews_given += 1

    repo_total = max(repo.get("commits", 0), 1)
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
        "reviews_given": reviews_given,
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
        "coauthors": [{"name": n, "commits": k} for n, k in coauthors.most_common(3)],
        "first_commit": _commit_ref(mine_chrono[0]) if mine_chrono else None,
        "last_commit": _commit_ref(mine_chrono[-1]) if mine_chrono else None,
        "biggest_commit": {"lines": big.lines, "subject": big.subject, "date": day_key(big)} if big else None,
        "is_newcomer": bool(history_complete and seen is not None and mine_chrono and seen.year == mine_chrono[0].authored.year),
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
