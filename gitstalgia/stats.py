"""Repository-level statistics. Everything here is JSON-ready."""
from __future__ import annotations

import calendar
import statistics
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date, datetime, timedelta

from gitstalgia.gitlog import Commit
from gitstalgia.identity import DEFAULT_AI_PATTERNS, DEFAULT_BOT_PATTERNS, Person, ai_label, is_bot
from gitstalgia.langs import language_of, top_dir
from gitstalgia.textstats import (
    TYPES,
    classify_type,
    extract_trailers,
    has_emoji,
    pr_number,
    top_words,
    trailer_identity,
)

MONTHS = list(calendar.month_name)[1:]
NIGHT_HOURS = {22, 23, 0, 1, 2, 3, 4}  # same window as the Night Owl persona
# Commits touching more than this are vendored dumps or mass reformatting, not "the biggest commit".
BIGGEST_MAX_FILES = 1000
BIGGEST_MAX_LINES = 200_000


_TRAILERS: dict[str, dict[str, list[str]]] = {}


def trailers_of(c: Commit) -> dict[str, list[str]]:
    """Parsed trailers, memoised per commit (repo and personal passes both need them)."""
    t = _TRAILERS.get(c.sha)
    if t is None:
        t = _TRAILERS[c.sha] = extract_trailers(c.body)
    return t


def months_in_range(start: date, end: date) -> list[int]:
    """Calendar month indices (0 = January) touched by the range, in order, at most 12."""
    out: list[int] = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month) and len(out) < 12:
        out.append(m - 1)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def day_key(c: Commit) -> str:
    return c.authored.date().isoformat()


def time_buckets(commits: Iterable[Commit]) -> dict:
    by_month = [0] * 12
    by_weekday = [0] * 7
    by_hour = [0] * 24
    by_day: dict[str, int] = defaultdict(int)
    for c in commits:
        d = c.authored
        by_month[d.month - 1] += 1
        by_weekday[d.weekday()] += 1
        by_hour[d.hour] += 1
        by_day[day_key(c)] += 1
    return {"by_month": by_month, "by_weekday": by_weekday, "by_hour": by_hour, "by_day": dict(sorted(by_day.items()))}


def longest_streak(days: Iterable[str]) -> dict:
    ds = sorted({date.fromisoformat(d) for d in days})
    if not ds:
        return {"days": 0, "start": None, "end": None}
    best = (1, ds[0], ds[0])
    run_start, prev = ds[0], ds[0]
    for d in ds[1:]:
        if d - prev == timedelta(days=1):
            prev = d
        else:
            run_start, prev = d, d
        length = (prev - run_start).days + 1
        if length > best[0]:
            best = (length, run_start, prev)
    return {"days": best[0], "start": best[1].isoformat(), "end": best[2].isoformat()}


def busiest_day(by_day: dict[str, int]) -> dict | None:
    if not by_day:
        return None
    d, n = max(by_day.items(), key=lambda kv: kv[1])  # ties → earliest date (dict is date-sorted)
    return {"date": d, "commits": n}


def person_for(c: Commit, lookup: dict[str, Person]) -> Person | None:
    return lookup.get(c.email) or lookup.get(c.name.lower())


def resolve_trailer_name(value: str, lookup: dict[str, Person]) -> str:
    """Trailer value → the person's display name, or a readable fallback."""
    name, email = trailer_identity(value)
    p = None
    if email:
        p = lookup.get(email)
    if p is None:
        p = lookup.get(name.lower())
    if p is not None:
        return p.name
    if name.startswith("github:"):
        return "@" + name[len("github:"):]
    return name


def is_bot_name(name: str, lookup: dict[str, Person], bot_patterns: list[str] | None = None) -> bool:
    """A trailer name is a bot if it resolves to a bot person, or (when it is
    not an author at all) if it matches the bot patterns itself."""
    p = lookup.get(name.lower())
    if p is not None:
        return p.is_bot
    return is_bot(name, "", DEFAULT_BOT_PATTERNS if bot_patterns is None else bot_patterns)


def offset_label(d: datetime) -> str:
    off = d.utcoffset() or timedelta(0)
    total = int(off.total_seconds() // 60)
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return f"{sign}{total // 60:02d}:{total % 60:02d}"


def language_shares(commits: Iterable[Commit], n: int) -> list[dict]:
    weight: Counter[str] = Counter()
    for c in commits:
        for f in c.files:
            lang = language_of(f.path)
            if lang:
                weight[lang] += (f.added + f.removed) or 1
    total = sum(weight.values())
    if not total:
        return []
    top = weight.most_common(n)
    out = [{"name": k, "share": round(v / total, 3)} for k, v in top]
    rest = total - sum(v for _, v in top)
    if rest > 0:
        out.append({"name": "Other", "share": round(rest / total, 3)})
    return out


def directory_shares(commits: list[Commit], n: int) -> list[dict]:
    def shares(depth: int) -> list[tuple[str, int]]:
        w: Counter[str] = Counter()
        for c in commits:
            for f in c.files:
                w[top_dir(f.path, depth)] += (f.added + f.removed) or 1
        return w.most_common()

    ranked = shares(1)
    total = sum(v for _, v in ranked)
    if not total:
        return []
    if ranked[0][1] / total > 0.8 and ranked[0][0] != "(root)":
        ranked = shares(2)
    return [{"name": k, "share": round(v / total, 3)} for k, v in ranked[:n]]


def hot_files(commits: Iterable[Commit], n: int) -> list[dict]:
    touches: Counter[str] = Counter()
    for c in commits:
        for p in {f.path for f in c.files}:
            touches[p] += 1
    return [{"path": p, "commits": k} for p, k in touches.most_common(n)]


def type_counts(commits: Iterable[Commit]) -> dict[str, int]:
    counts = {t: 0 for t in TYPES}
    for c in commits:
        counts[classify_type(c.subject)] += 1
    return counts


def biggest_commit(commits: Iterable[Commit]) -> Commit | None:
    candidates = [c for c in commits if c.files and len(c.files) <= BIGGEST_MAX_FILES and c.lines <= BIGGEST_MAX_LINES]
    return max(candidates, key=lambda c: c.lines, default=None)


def size_stats(commits: list[Commit]) -> dict:
    sizes = [c.lines for c in commits]
    median = int(statistics.median(sizes)) if sizes else 0
    big = biggest_commit(commits)
    out = {"median_lines": median, "one_liners": sum(1 for s in sizes if s == 1), "biggest": None}
    if big is not None:
        out["biggest"] = {"lines": big.lines, "subject": big.subject, "author": big.name, "date": day_key(big)}
    return out


def coauthor_pairs(
    commits: Iterable[Commit], lookup: dict[str, Person], n: int, ai_patterns: list[str], bot_patterns: list[str]
) -> tuple[list[dict], dict]:
    """Human co-author pairs, plus the AI-assistant summary gathered on the same pass."""
    pairs: Counter[tuple[str, str]] = Counter()
    ai_by_label: Counter[str] = Counter()
    ai_commits = 0
    total = 0
    for c in commits:
        total += 1
        author = person_for(c, lookup)
        if author is None:
            continue
        had_ai = False
        for value in trailers_of(c).get("co-authored-by", []):
            other = resolve_trailer_name(value, lookup)
            label = ai_label(other, ai_patterns, trailer_identity(value)[1])
            if label:
                had_ai = True
                ai_by_label[label] += 1
                continue
            if other == author.name or is_bot_name(other, lookup, bot_patterns):
                continue
            pairs[tuple(sorted((author.name, other)))] += 1
        if had_ai:
            ai_commits += 1
    ai = {
        "commits": ai_commits,
        "share": round(ai_commits / total, 3) if total else 0,
        "top": [{"name": k, "commits": v} for k, v in ai_by_label.most_common(5)],
    }
    return [{"names": list(k), "commits": v} for k, v in pairs.most_common(n)], ai


def review_counts(
    commits: Iterable[Commit], lookup: dict[str, Person], bot_patterns: list[str] | None = None
) -> Counter[str]:
    reviews: Counter[str] = Counter()
    for c in commits:
        t = trailers_of(c)
        for value in t.get("reviewed-by", []) + t.get("approved-by", []):
            name = resolve_trailer_name(value, lookup)
            if not is_bot_name(name, lookup, bot_patterns):
                reviews[name] += 1
    return reviews


def first_seen_for(person: Person, first_seen: dict[str, datetime]) -> datetime | None:
    dates = [first_seen[e] for e in person.emails if e in first_seen]
    return min(dates) if dates else None


def repo_stats(
    year: int,
    commits: list[Commit],
    people: dict[str, Person],
    lookup: dict[str, Person],
    *,
    merges: int,
    tags: list[tuple[str, datetime]],
    first_seen: dict[str, datetime],
    history_complete: bool,
    paths_mode: str,
    ai_patterns: list[str] | None = None,
    bot_patterns: list[str] | None = None,
    start: date | None = None,
    end: date | None = None,
) -> dict:
    start = start or date(year, 1, 1)
    end = end or date(year, 12, 31)
    ai_patterns = DEFAULT_AI_PATTERNS if ai_patterns is None else ai_patterns
    bot_patterns = DEFAULT_BOT_PATTERNS if bot_patterns is None else bot_patterns
    humans: list[Commit] = []
    bot_commits = 0
    per_person: Counter[str] = Counter()
    for c in commits:
        p = person_for(c, lookup)
        if p is None:
            continue  # excluded by config
        if p.is_bot:
            bot_commits += 1
            continue
        humans.append(c)
        per_person[p.name] += 1

    total = len(humans)
    buckets = time_buckets(humans)
    by_day = buckets["by_day"]
    busy = busiest_day(by_day)
    if busy:
        day_commits = [c for c in humans if day_key(c) == busy["date"]]
        busy["subject"] = max(day_commits, key=lambda c: c.lines).subject
    by_month = buckets["by_month"]
    in_range = months_in_range(start, end)
    quietest = MONTHS[min(in_range, key=lambda m: by_month[m])] if total else None

    offsets: Counter[str] = Counter(offset_label(c.authored) for c in humans)
    offset_minutes = [int((c.authored.utcoffset() or timedelta(0)).total_seconds() // 60) for c in humans]
    span_hours = round((max(offset_minutes) - min(offset_minutes)) / 60, 1) if offset_minutes else 0
    if span_hours == int(span_hours):
        span_hours = int(span_hours)

    reviews = review_counts(humans, lookup, bot_patterns)
    pairs, ai_assist = coauthor_pairs(humans, lookup, 3, ai_patterns, bot_patterns)
    paths: set[str] = set()
    for c in humans:
        paths.update(f.path for f in c.files)
    types = type_counts(humans)

    out: dict = {
        "range": {"start": start.isoformat(), "end": end.isoformat()},
        "commits": total,
        "merges": merges,
        "authors": len(per_person),
        "bots": {
            "commits": bot_commits,
            "share": round(bot_commits / (total + bot_commits), 3) if total + bot_commits else 0,
        },
        "lines": {
            "added": sum(f.added for c in humans for f in c.files),
            "removed": sum(f.removed for c in humans for f in c.files),
        },
        "files_touched": len(paths),
        "prs": sum(1 for c in humans if pr_number(c.subject) is not None),
        "tags": [{"name": n, "date": d.date().isoformat()} for n, d in tags],
        **buckets,
        "busiest_day": busy,
        "quietest_month": quietest,
        "longest_streak": longest_streak(by_day),
        "timezones": {
            "count": len(offsets),
            "span_hours": span_hours,
            "top": [{"offset": k, "commits": v} for k, v in offsets.most_common(5)],
        },
        "weekend_share": round(sum(buckets["by_weekday"][5:]) / total, 3) if total else 0,
        "night_share": round(sum(buckets["by_hour"][h] for h in NIGHT_HOURS) / total, 3) if total else 0,
        "holiday_commits": {
            "new_year": sum(1 for c in humans if (c.authored.month, c.authored.day) == (1, 1)),
            "christmas": sum(1 for c in humans if (c.authored.month, c.authored.day) == (12, 25)),
        },
        "top_committers": [
            {"name": n, "commits": k, "share": round(k / total, 3)} for n, k in per_person.most_common(5)
        ],
        "top_reviewers": [{"name": n, "reviews": k} for n, k in reviews.most_common(5)],
        "top_coauthor_pairs": pairs,
        "ai_assist": ai_assist,
        "types": types,
        "reverts": types["revert"],
        "words": [list(w) for w in top_words((c.subject for c in humans), 30)],
        "emoji_commits": sum(1 for c in humans if has_emoji(c.subject)),
        "sizes": size_stats(humans),
        "languages": language_shares(humans, 8),
    }
    out["lines"]["net"] = out["lines"]["added"] - out["lines"]["removed"]

    if paths_mode != "none":
        out["directories"] = directory_shares(humans, 8)
    if paths_mode == "files":
        out["hot_files"] = hot_files(humans, 5)

    if history_complete:
        newcomers = []
        for name, _count in per_person.most_common():
            person = people.get(name)
            if person is None:
                continue
            seen = first_seen_for(person, first_seen)
            if seen is not None and start <= seen.date() <= end:
                newcomers.append(name)
        out["newcomers"] = {"count": len(newcomers), "names": newcomers[:5]}
    return out
