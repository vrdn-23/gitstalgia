import pytest

from gitstalgia.personas import _n, archetype, time_persona
from gitstalgia.themes import ARCHETYPE_VARS, PERSONA_VARS


def hours(**kw):
    h = [0] * 24
    for k, v in kw.items():
        h[int(k[1:])] = v
    return h


def wd(*vals):
    return list(vals)


@pytest.mark.parametrize(
    "by_hour, by_weekday, total, expected",
    [
        pytest.param(hours(h23=3, h10=7), wd(10, 0, 0, 0, 0, 0, 0), 10, "night_owl", id="30pct-between-22-and-5"),
        pytest.param(hours(h6=3, h14=7), wd(10, 0, 0, 0, 0, 0, 0), 10, "early_bird", id="30pct-before-9"),
        pytest.param(hours(h14=10), wd(3, 3, 0, 0, 0, 2, 2), 10, "weekend_warrior", id="35pct-weekend"),
        pytest.param(hours(h12=3, h10=2, h15=2, h16=2, h17=1), wd(10, 0, 0, 0, 0, 0, 0), 10, "lunch_breaker", id="peak-at-lunch"),
        pytest.param(hours(h10=4, h15=4, h20=2), wd(4, 4, 2, 0, 0, 0, 0), 10, "nine_to_five", id="70pct-office-hours"),
        pytest.param(hours(h10=2, h15=2, h19=3, h21=3), wd(3, 3, 2, 1, 1, 0, 0), 10, "all_hours", id="no-pattern"),
        pytest.param([0] * 24, [0] * 7, 0, "all_hours", id="no-commits"),
        pytest.param(hours(h23=2), wd(2, 0, 0, 0, 0, 0, 0), 2, "all_hours", id="fewer-than-three-commits-is-no-pattern"),
    ],
)
def test_time_persona_thresholds(by_hour, by_weekday, total, expected):
    assert time_persona(by_hour, by_weekday, total)["id"] == expected


def test_time_persona_copy_and_vars():
    p = time_persona(hours(h23=3, h10=7), wd(10, 0, 0, 0, 0, 0, 0), 10)
    assert p["title"] == "Night Owl" and "30" in p["blurb"]
    assert set(p["vars"]) == PERSONA_VARS and p["vars"]["pct"] == 30
    few = time_persona(hours(h23=1), wd(1, 0, 0, 0, 0, 0, 0), 1)
    assert "Yet" in few["blurb"] and few["vars"]["pct"] == 0


def base_person(**over):
    p = {"commits": 20, "types": {"fix": 2, "feat": 5, "docs": 1, "test": 1, "revert": 0, "other": 11},
         "median_lines": 30, "active_days": 15, "reviews_given": 0,
         "longest_streak": {"days": 3}, "languages": [{"name": "Python", "share": 0.9}, {"name": "Docs", "share": 0.1}],
         "is_newcomer": False}
    p.update(over)
    return p


REPO = {"commits": 1000, "authors": 50, "sizes": {"median_lines": 25}}  # mean 20 commits per author
FIVE_LANGS = [{"name": n, "share": 0.2} for n in ["Python", "C++", "CUDA", "Rust", "Shell"]]


@pytest.mark.parametrize(
    "over, expected",
    [
        pytest.param({"is_newcomer": True, "commits": 12}, "newcomer", id="newcomer-with-10-plus-commits"),
        pytest.param({"is_newcomer": True, "commits": 3}, "firefighter", id="newcomer-under-10-scores-normally"),
        pytest.param({"types": {"fix": 15, "feat": 2, "docs": 0, "test": 0, "revert": 1, "other": 2}}, "firefighter", id="fixes"),
        pytest.param({"longest_streak": {"days": 40}}, "marathoner", id="streak"),
        pytest.param({"languages": FIVE_LANGS}, "polyglot", id="languages"),
        pytest.param({"commits": 1, "types": {"fix": 1}}, "cameo", id="one-commit"),
        pytest.param({"commits": 2, "types": {"fix": 2}}, "cameo", id="two-commits"),
        pytest.param({"commits": 3, "types": {"fix": 3}}, "firefighter", id="three-commits-score-normally"),
        pytest.param({"commits": 800, "active_days": 200, "median_lines": 10}, "engine", id="40x-the-mean-beats-gardener"),
        pytest.param({"commits": 100, "active_days": 200, "median_lines": 10}, "gardener", id="many-small-days"),
        pytest.param({"commits": 3, "types": {"other": 3}, "active_days": 1, "median_lines": 1, "longest_streak": {"days": 1},
                      "languages": []}, "steady", id="nothing-stands-out"),
    ],
)
def test_archetype_choice(over, expected):
    assert archetype(base_person(**over), REPO)["id"] == expected


def test_archetype_copy_and_vars():
    a = archetype(base_person(commits=800, active_days=200, median_lines=10), REPO)
    assert a["title"] == "The Engine" and "800" in a["blurb"]
    assert set(a["vars"]) == ARCHETYPE_VARS
    assert a["vars"]["commits"] == 800 and a["vars"]["share"] == 80 and a["vars"]["active_days"] == 200
    cameo = archetype(base_person(commits=1, types={"fix": 1}), REPO)
    assert set(cameo["vars"]) == ARCHETYPE_VARS and cameo["vars"]["commits"] == 1


def test_n_pluralises():
    assert _n(1, "commit") == "1 commit" and _n(3, "commit") == "3 commits"
    assert _n(1, "fire") == "1 fire" and _n(2, "fire") == "2 fires"
    assert _n(2, "day", "days") == "2 days"
