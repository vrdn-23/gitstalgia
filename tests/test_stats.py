from datetime import date, datetime

from gitstalgia.gitlog import Commit, FileChange
from gitstalgia.identity import DEFAULT_CLASSIFIER, resolve_people
from gitstalgia.stats import busiest_day, longest_streak, repo_stats, time_buckets


def mk(name, email, when, subject="work", files=None, body=""):
    files = files or [FileChange(5, 2, "src/app.py")]
    return Commit(sha=f"{abs(hash((name, when, subject))):040x}"[:40], name=name, email=email,
                  authored=datetime.fromisoformat(when), committed=datetime.fromisoformat(when),
                  parents=["p"], subject=subject, body=body, files=files)


def sample_commits():
    return [
        mk("Ana", "ana@x.com", "2026-01-05T09:00:00+01:00", "feat: start", [FileChange(100, 0, "src/app.py")]),
        mk("Ana", "ana@x.com", "2026-01-06T22:30:00+01:00", "fix: late night (#1)", [FileChange(3, 1, "src/app.py")]),
        mk("Ana", "ana@x.com", "2026-01-07T23:10:00+01:00", "fix: again (#2)", [FileChange(1, 0, "docs/README.md")]),
        mk("Bo", "bo@x.com", "2026-01-07T02:00:00-08:00", "[Perf] kernels", [FileChange(40, 10, "csrc/k.cu")],
           body="Co-authored-by: Ana <ana@x.com>\nReviewed-by: Cy <cy@x.com>"),
        mk("Bo", "bo@x.com", "2026-03-14T12:00:00-08:00", "Revert \"kernels\" (#3)", [FileChange(10, 40, "csrc/k.cu")],
           body="Co-authored-by: mergify[bot] <mergify@users.noreply.github.com>"),
        mk("Cy", "cy@x.com", "2026-06-20T15:00:00+09:00", "docs: guide", [FileChange(30, 0, "docs/guide.md")]),
        mk("Cy", "cy@x.com", "2026-06-21T15:00:00+09:00", "docs: more guide", [FileChange(12, 2, "docs/guide.md")]),
        mk("Cy", "cy@x.com", "2026-12-25T10:00:00+09:00", "chore: holiday bump", [FileChange(1, 1, "pyproject.toml")]),
        mk("dependabot[bot]", "dep@github.com", "2026-07-01T04:00:00+00:00", "chore(deps): bump x",
           [FileChange(2, 2, "requirements.txt")]),
        mk("Cy", "cy@x.com", "2026-01-01T00:30:00+09:00", "feat: new year 🎉", [FileChange(8, 0, "src/ny.py")],
           body="Co-authored-by: Claude Opus 5.5 <noreply@anthropic.com>"),
    ]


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


def test_busiest_day():
    assert busiest_day({"2026-01-07": 2, "2026-01-05": 1}) == {"date": "2026-01-07", "commits": 2}
    assert busiest_day({}) is None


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
    assert r["emoji_commits"] == 1
    assert r["holiday_commits"] == {"new_year": 1, "christmas": 1}
    assert r["newcomers"]["count"] == 2 and set(r["newcomers"]["names"]) == {"Bo", "Cy"}
    assert r["tags"] == [{"name": "v1.0", "date": "2026-03-01"}]
    assert r["longest_streak"]["days"] == 3
    assert r["busiest_day"]["date"] == "2026-01-07" and r["busiest_day"]["commits"] == 2
    assert r["busiest_day"]["subject"] in {"fix: again (#2)", "[Perf] kernels"}
    assert r["timezones"]["count"] == 3  # +01:00, -08:00, +09:00 (humans only)
    assert r["timezones"]["span_hours"] == 17
    assert r["night_share"] == round(4 / 9, 3)  # 22:30, 23:10, 02:00 and 00:30
    assert r["quietest_month"] == "February"  # ties resolve to first zero month? Feb has 0 → Feb
    assert r["languages"][0]["name"] in {"Python", "Docs", "CUDA"}
    assert sum(lang["share"] for lang in r["languages"]) > 0.99
    assert [d["name"] for d in r["directories"]][:1] in (["src"], ["csrc"], ["docs"])
    assert r["sizes"]["one_liners"] == 1
    assert r["sizes"]["biggest"]["lines"] == 100 and r["sizes"]["biggest"]["author"] == "Ana"
    assert dict(r["words"])["guide"] == 2


def test_directories_depth_escalation():
    commits = [mk("A", "a@x.com", f"2026-01-{d:02d}T10:00:00+00:00", "w", [FileChange(10, 0, f"vllm/{sub}/x.py")])
               for d, sub in zip(range(1, 11), ["core", "core", "core", "model", "model", "attn", "attn", "ops", "ops", "ops"], strict=True)]
    commits.append(mk("A", "a@x.com", "2026-02-01T10:00:00+00:00", "w", [FileChange(5, 0, "tests/t.py")]))
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    r = repo_stats(commits, people, lookup, start=date(2026, 1, 1), end=date(2026, 12, 31), merges=0, tags=[], first_seen={}, history_complete=False, paths_mode="dirs", rules=DEFAULT_CLASSIFIER)
    names = [d["name"] for d in r["directories"]]
    assert "vllm/core" in names and "tests" in names and "vllm" not in names


def test_paths_none_omits_directories():
    commits = sample_commits()
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    r = repo_stats(commits, people, lookup, start=date(2026, 1, 1), end=date(2026, 12, 31), merges=0, tags=[], first_seen={}, history_complete=False, paths_mode="none", rules=DEFAULT_CLASSIFIER)
    assert "directories" not in r and "hot_files" not in r
    assert "newcomers" not in r  # history incomplete
