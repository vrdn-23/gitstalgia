from datetime import date, datetime

from conftest import mk, sample_commits

from gitstalgia.gitlog import FileChange
from gitstalgia.identity import DEFAULT_CLASSIFIER, resolve_people
from gitstalgia.stats import longest_streak, months_in_range, repo_stats, time_buckets


def test_time_buckets_local():
    b = time_buckets(sample_commits()[:4])
    assert b["by_month"][0] == 4
    assert b["by_hour"][9] == 1 and b["by_hour"][22] == 1 and b["by_hour"][23] == 1 and b["by_hour"][2] == 1
    assert b["by_weekday"][0] == 1  # 2026-01-05 is a Monday
    assert b["by_day"]["2026-01-07"] == 2


def test_longest_streak_and_empty():
    s = longest_streak(["2026-01-05", "2026-01-06", "2026-01-07", "2026-03-14", "2026-06-20", "2026-06-21"])
    assert s == {"days": 3, "start": "2026-01-05", "end": "2026-01-07"}
    assert longest_streak([]) == {"days": 0, "start": None, "end": None}
    assert longest_streak(["2026-02-02"]) == {"days": 1, "start": "2026-02-02", "end": "2026-02-02"}


def _repo():
    commits = sample_commits()
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    first = {"ana@x.com": datetime.fromisoformat("2024-01-01T00:00:00+00:00"),
             "bo@x.com": datetime.fromisoformat("2026-01-07T02:00:00-08:00"),
             "cy@x.com": datetime.fromisoformat("2026-01-01T00:30:00+09:00"),
             "dep@github.com": datetime.fromisoformat("2026-07-01T04:00:00+00:00")}
    return repo_stats(commits, people, lookup, start=date(2026, 1, 1), end=date(2026, 12, 31), merges=2,
                      tags=[("v1.0", datetime.fromisoformat("2026-03-01T00:00:00+00:00"))],
                      first_seen=first, history_complete=True, paths_mode="dirs", rules=DEFAULT_CLASSIFIER)


def test_repo_stats_without_history_has_no_newcomers():
    commits = sample_commits()
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    r = repo_stats(commits, people, lookup, start=date(2026, 1, 1), end=date(2026, 12, 31), merges=0, tags=[],
                   first_seen={}, history_complete=False, paths_mode="none", rules=DEFAULT_CLASSIFIER)
    assert "newcomers" not in r and "directories" not in r


def test_repo_stats_shares_and_top5():
    r = _repo()
    assert r["commits"] == 9  # bots excluded from the headline count
    assert r["bots"] == {"commits": 1, "share": round(1 / 10, 3)}
    assert r["authors"] == 3
    assert r["merges"] == 2
    assert r["prs"] == 3
    assert r["lines"] == {"added": 205, "removed": 54, "net": 151}
    assert r["files_touched"] == 6
    assert r["top_committers"][0] == {"name": "Cy", "commits": 4, "share": round(4 / 9, 3)}
    assert [p["name"] for p in r["top_committers"]] == ["Cy", "Ana", "Bo"]
    assert r["top_reviewers"] == [{"name": "Cy", "reviews": 1}]
    assert r["top_coauthor_pairs"] == [{"names": ["Ana", "Bo"], "commits": 1}]  # AI and bot co-authors excluded
    assert r["ai_assist"] == {"commits": 1, "share": round(1 / 9, 3), "top": [{"name": "Claude", "commits": 1}]}
    assert r["types"]["fix"] == 2 and r["types"]["feat"] == 2 and r["types"]["docs"] == 2
    assert r["types"]["revert"] == 1 and r["reverts"] == 1
    assert r["holiday_commits"] == {"new_year": 1, "christmas": 1}
    assert r["newcomers"]["count"] == 2 and set(r["newcomers"]["names"]) == {"Bo", "Cy"}
    assert r["tags"] == [{"name": "v1.0", "date": "2026-03-01"}]
    assert r["longest_streak"]["days"] == 3
    assert r["busiest_day"]["date"] == "2026-01-07" and r["busiest_day"]["commits"] == 2
    assert r["busiest_day"]["subject"] == "[Perf] kernels"  # the biggest commit of the day
    assert r["timezones"]["count"] == 3  # +01:00, -08:00, +09:00 (humans only)
    assert r["timezones"]["span_hours"] == 17
    assert r["night_share"] == round(4 / 9, 3)  # 22:30, 23:10, 02:00 and 00:30
    assert r["quietest_month"] == "February"  # the first month with the fewest commits
    assert [lang["name"] for lang in r["languages"]] == ["Python", "CUDA", "Docs", "Config"]
    assert sum(lang["share"] for lang in r["languages"]) > 0.99
    assert [d["name"] for d in r["directories"]] == ["src", "csrc", "docs", "(root)"]
    assert r["sizes"] == {"median_lines": 14}
    assert dict(r["words"])["guide"] == 2


def test_directories_depth_escalation():
    commits = [mk("A", "a@x.com", f"2026-01-{d:02d}T10:00:00+00:00", "w", [FileChange(10, 0, f"vllm/{sub}/x.py")])
               for d, sub in zip(range(1, 11), ["core", "core", "core", "model", "model", "attn", "attn", "ops", "ops", "ops"], strict=True)]
    commits.append(mk("A", "a@x.com", "2026-02-01T10:00:00+00:00", "w", [FileChange(5, 0, "tests/t.py")]))
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    r = repo_stats(commits, people, lookup, start=date(2026, 1, 1), end=date(2026, 12, 31), merges=0, tags=[], first_seen={}, history_complete=False, paths_mode="dirs", rules=DEFAULT_CLASSIFIER)
    names = [d["name"] for d in r["directories"]]
    assert "vllm/core" in names and "tests" in names and "vllm" not in names


def test_months_in_range():
    assert months_in_range(date(2026, 1, 1), date(2026, 12, 31)) == list(range(12))
    assert months_in_range(date(2025, 11, 1), date(2026, 2, 28)) == [10, 11, 0, 1]
    assert len(months_in_range(date(2025, 1, 1), date(2026, 12, 31))) == 12  # capped
