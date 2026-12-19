from datetime import date, datetime

from test_stats import sample_commits

from gitstalgia.identity import DEFAULT_CLASSIFIER, resolve_people
from gitstalgia.personal import build_index, person_stats, rank_people
from gitstalgia.stats import repo_stats


def _setup():
    commits = sample_commits()
    people, lookup = resolve_people(commits, {}, DEFAULT_CLASSIFIER)
    first = {"ana@x.com": datetime.fromisoformat("2024-01-01T00:00:00+00:00"),
             "bo@x.com": datetime.fromisoformat("2026-01-07T02:00:00-08:00"),
             "cy@x.com": datetime.fromisoformat("2026-01-01T00:30:00+09:00")}
    repo = repo_stats(commits, people, lookup, start=date(2026, 1, 1), end=date(2026, 12, 31), merges=0, tags=[], first_seen=first,
                      history_complete=True, paths_mode="dirs", rules=DEFAULT_CLASSIFIER)
    return commits, people, lookup, repo, first


def test_person_stats_ana():
    commits, people, lookup, repo, first = _setup()
    p = person_stats(people["Ana"], build_index(commits, lookup, DEFAULT_CLASSIFIER), repo, first, history_complete=True)
    assert p["name"] == "Ana"
    from gitstalgia.identity import fnv1a32
    assert p["email_hashes"] == [fnv1a32("ana@x.com")]
    assert p["commits"] == 3
    assert p["share"] == round(3 / 9, 3)
    assert p["lines"] == {"added": 104, "removed": 1, "net": 103}
    assert p["files"] == 2
    assert p["prs"] == 2
    assert p["active_days"] == 3
    assert p["longest_streak"] == {"days": 3, "start": "2026-01-05", "end": "2026-01-07"}
    assert p["busiest_day"]["commits"] == 1
    assert p["by_month"][0] == 3
    assert p["favorite_hour"] in (9, 22, 23)
    assert p["favorite_weekday"] in (0, 1, 2)
    assert p["types"]["fix"] == 2 and p["types"]["feat"] == 1
    assert p["languages"][0]["name"] == "Python"
    assert p["directories"][0]["name"] == "src"
    assert p["first_commit"] == {"date": "2026-01-05", "subject": "feat: start"}
    assert p["last_commit"] == {"date": "2026-01-07", "subject": "fix: again (#2)"}
    assert p["biggest_commit"] == {"lines": 100, "subject": "feat: start", "date": "2026-01-05"}
    assert p["coauthors"] == [{"name": "Bo", "commits": 1}]  # Bo's commit credited Ana as co-author
    assert p["reviews_given"] == 0
    assert p["ai_assisted"] == 0
    assert p["is_newcomer"] is False
    assert p["time_persona"]["id"] == "night_owl"
    assert "archetype" in p and p["archetype"]["id"]
    assert "@" not in str(p)


def test_person_single_commit():
    commits, people, lookup, repo, first = _setup()
    bo_commits = [c for c in commits if c.email == "bo@x.com"][:1]
    p = person_stats(people["Bo"], build_index(bo_commits, lookup, DEFAULT_CLASSIFIER), repo, first, history_complete=True)
    assert p["commits"] == 1
    assert p["longest_streak"]["days"] == 1
    assert p["active_days"] == 1
    assert len(p["by_day"]) == 1
    assert p["archetype"]["id"]
    assert p["time_persona"]["id"]
    assert p["is_newcomer"] is True
    assert p["coauthors"] == [{"name": "Ana", "commits": 1}]


def test_rank_ties_and_percentile():
    entries = [{"name": "a", "commits": 10}, {"name": "b", "commits": 5}, {"name": "c", "commits": 5}, {"name": "d", "commits": 1}]
    rank_people(entries)
    assert [e["rank"] for e in entries] == [1, 2, 2, 4]
    assert entries[0]["percentile"] == 25
    assert entries[1]["percentile"] == 50 and entries[2]["percentile"] == 50
    assert entries[3]["percentile"] == 100


def test_person_ai_assisted_count_and_cy_coauthors_exclude_ai():
    commits, people, lookup, repo, first = _setup()
    p = person_stats(people["Cy"], build_index(commits, lookup, DEFAULT_CLASSIFIER), repo, first, history_complete=True)
    assert p["ai_assisted"] == 1
    assert p["coauthors"] == []
