"""Time personas and archetypes. Thresholds come from the design spec."""
from __future__ import annotations

NIGHT = {22, 23, 0, 1, 2, 3, 4}
EARLY = {5, 6, 7, 8}
OFFICE = set(range(9, 18))
LUNCH = {12, 13}

PERSONA_IDS = ("night_owl", "early_bird", "weekend_warrior", "lunch_breaker", "nine_to_five", "all_hours")
ARCHETYPE_IDS = ("cameo", "newcomer", "engine", "firefighter", "gardener", "architect", "marathoner",
                 "polyglot", "librarian", "reviewer", "steady")


def _pct(x: float) -> int:
    return int(round(x * 100))


def _n(count: int, one: str, many: str | None = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def time_persona(by_hour: list[int], by_weekday: list[int], total: int) -> dict:
    if total < 3:
        return {"id": "all_hours", "title": "All Hours", "blurb": "Too few commits to call a pattern. Yet.",
                "vars": {"pct": 0}}
    night = sum(by_hour[h] for h in NIGHT) / total
    early = sum(by_hour[h] for h in EARLY) / total
    weekend = sum(by_weekday[5:]) / total
    peak_hour = max(range(24), key=lambda h: (by_hour[h], -h))
    lunch = sum(by_hour[h] for h in LUNCH) / total
    office = sum(by_hour[h] for h in OFFICE) / total * (sum(by_weekday[:5]) / total)

    def out(pid: str, title: str, share: float, blurb: str) -> dict:
        return {"id": pid, "title": title, "blurb": blurb, "vars": {"pct": _pct(share)}}

    if night >= 0.30:
        return out("night_owl", "Night Owl", night, f"{_pct(night)}% of your commits landed between 10pm and 5am.")
    if early >= 0.30:
        return out("early_bird", "Early Bird", early, f"{_pct(early)}% of your commits were in before 9am.")
    if weekend >= 0.35:
        return out("weekend_warrior", "Weekend Warrior", weekend,
                   f"{_pct(weekend)}% of your commits happened on a weekend.")
    if peak_hour in LUNCH and lunch >= 0.25:
        return out("lunch_breaker", "Lunch Breaker", lunch,
                   f"{_pct(lunch)}% of your commits landed at lunchtime. Bon appétit.")
    if office >= 0.70:
        return out("nine_to_five", "Nine-to-Fiver", office,
                   f"{_pct(office)}% of your commits kept office hours. Boundaries!")
    return out("all_hours", "All Hours", 0.0, "No pattern. Commits whenever inspiration struck.")


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def archetype(p: dict, repo: dict) -> dict:
    """Pick the archetype whose score is highest. Order breaks ties."""
    commits = max(p.get("commits", 0), 1)
    types = p.get("types", {})
    fixes = types.get("fix", 0) + types.get("revert", 0)
    docs_tests = types.get("docs", 0) + types.get("test", 0)
    median = p.get("median_lines", 0)
    repo_median = max(repo.get("sizes", {}).get("median_lines", 0) or 0, 1)
    active_days = p.get("active_days", 0)
    reviews = p.get("reviews_given", 0)
    streak = p.get("longest_streak", {}).get("days", 0)
    langs = [lang for lang in p.get("languages", []) if lang["share"] >= 0.10 and lang["name"] != "Other"]
    months_active = sum(1 for m in p.get("by_month", []) if m) or 1
    share = p.get("commits", 0) / max(repo.get("commits", 1), 1)
    # everything a themed blurb may want to mention (see themes.ARCHETYPE_VARS)
    vars_ = {"commits": p.get("commits", 0), "share": _pct(share), "fixes": fixes, "active_days": active_days,
             "median": median, "streak": streak, "langs": len(langs), "docs_tests": docs_tests,
             "reviews": reviews, "months": months_active}

    if p.get("commits", 0) <= 2:
        n = p.get("commits", 0)
        return {"id": "cameo", "title": "The Cameo", "vars": vars_,
                "blurb": "One commit. Made it count." if n == 1 else "Two commits. Short, sweet, shipped."}
    if p.get("is_newcomer") and p.get("commits", 0) >= 10:
        return {"id": "newcomer", "title": "The Newcomer", "vars": vars_,
                "blurb": f"New here, and already {p['commits']} commits in."}

    mean_commits = max(repo.get("commits", 0) / max(repo.get("authors", 1), 1), 1)
    scores = [
        ("engine", _clamp(commits / (mean_commits * 40))),
        ("firefighter", _clamp((fixes / commits) / 0.6)),
        ("gardener", min(_clamp(active_days / 60), _clamp(repo_median / max(median, 1)))),
        ("architect", _clamp(median / (repo_median * 4))),
        ("marathoner", _clamp(streak / 30)),
        ("polyglot", _clamp((len(langs) - 1) / 4)),
        ("librarian", _clamp((docs_tests / commits) / 0.5)),
        ("reviewer", _clamp((reviews / commits) / 2)),
    ]
    best_id, best = max(scores, key=lambda s: s[1])  # first max wins on ties
    if best < 0.3:
        best_id = "steady"

    blurbs = {
        "engine": ("The Engine",
                   f"{_n(commits, 'commit')}. {share:.1%} of everything that happened here, from one person."),
        "firefighter": ("The Firefighter", f"You put out {_n(fixes, 'fire')}."),
        "gardener": ("The Gardener",
                     f"{_n(p.get('commits', 0), 'commit')} across {_n(active_days, 'day')}. "
                     "Small, steady, constant tending."),
        "architect": ("The Architect", f"Your typical commit moved {median} lines. You think in blueprints."),
        "marathoner": ("The Marathoner", f"A {streak}-day commit streak. Did you sleep?"),
        "polyglot": ("The Polyglot", f"{_n(len(langs), 'language')} in one year. Show-off."),
        "librarian": ("The Librarian", f"{_n(docs_tests, 'commit')} on docs and tests. The unsung work."),
        "reviewer": ("The Reviewer", f"You reviewed {_n(reviews, 'change')}. Someone has to read all this."),
        "steady": ("The Steady Hand",
                   f"{_n(p.get('commits', 0), 'commit')} across {_n(months_active, 'month')}. No drama, all progress."),
    }
    title, blurb = blurbs[best_id]
    return {"id": best_id, "title": title, "blurb": blurb, "vars": vars_}
