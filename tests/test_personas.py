from gitstalgia.personas import archetype, time_persona


def hours(**kw):
    h = [0] * 24
    for k, v in kw.items():
        h[int(k[1:])] = v
    return h


def wd(*vals):
    return list(vals)


def test_time_persona_thresholds():
    # 30 % between 22:00 and 04:59 → night owl
    assert time_persona(hours(h23=3, h10=7), wd(10, 0, 0, 0, 0, 0, 0), 10)["id"] == "night_owl"
    # 30 % between 05:00 and 08:59 → early bird
    assert time_persona(hours(h6=3, h14=7), wd(10, 0, 0, 0, 0, 0, 0), 10)["id"] == "early_bird"
    # 35 % on weekends → weekend warrior
    assert time_persona(hours(h14=10), wd(3, 3, 0, 0, 0, 2, 2), 10)["id"] == "weekend_warrior"
    # peak at 12-13 with ≥ 25 % → lunch breaker
    assert time_persona(hours(h12=3, h10=2, h15=2, h16=2, h17=1), wd(10, 0, 0, 0, 0, 0, 0), 10)["id"] == "lunch_breaker"
    # 70 % in 09:00-17:59 Mon-Fri → nine to five
    assert time_persona(hours(h10=4, h15=4, h20=2), wd(4, 4, 2, 0, 0, 0, 0), 10)["id"] == "nine_to_five"
    # otherwise all hours
    assert time_persona(hours(h10=2, h15=2, h19=3, h21=3), wd(3, 3, 2, 1, 1, 0, 0), 10)["id"] == "all_hours"
    assert time_persona([0] * 24, [0] * 7, 0)["id"] == "all_hours"
    p = time_persona(hours(h23=3, h10=7), wd(10, 0, 0, 0, 0, 0, 0), 10)
    assert p["title"] == "Night Owl" and "30" in p["blurb"]


def base_person(**over):
    p = {"commits": 20, "types": {"fix": 2, "feat": 5, "docs": 1, "test": 1, "revert": 0, "other": 11},
         "median_lines": 30, "one_liners": 1, "active_days": 15, "reviews_given": 0,
         "longest_streak": {"days": 3}, "languages": [{"name": "Python", "share": 0.9}, {"name": "Docs", "share": 0.1}],
         "is_newcomer": False}
    p.update(over)
    return p


def base_repo(**over):
    r = {"commits": 1000, "authors": 50, "sizes": {"median_lines": 25},
         "percentiles": {"streak": 5, "median_lines": 25, "reviews_ratio": 0.5, "fix_share": 0.3, "active_days": 20}}
    r.update(over)
    return r


def test_archetype_newcomer_override():
    a = archetype(base_person(is_newcomer=True, commits=12), base_repo())
    assert a["id"] == "newcomer" and "12" in a["blurb"]
    # fewer than 10 commits → no override
    assert archetype(base_person(is_newcomer=True, commits=3), base_repo())["id"] != "newcomer"


def test_archetype_firefighter():
    p = base_person(types={"fix": 15, "feat": 2, "docs": 0, "test": 0, "revert": 1, "other": 2})
    a = archetype(p, base_repo())
    assert a["id"] == "firefighter" and "16" in a["blurb"]


def test_archetype_marathoner_and_polyglot():
    assert archetype(base_person(longest_streak={"days": 40}), base_repo())["id"] == "marathoner"
    langs = [{"name": n, "share": 0.2} for n in ["Python", "C++", "CUDA", "Rust", "Shell"]]
    assert archetype(base_person(languages=langs), base_repo())["id"] == "polyglot"


def test_archetype_always_returns_something():
    a = archetype(base_person(commits=1, types={"other": 1}, active_days=1, longest_streak={"days": 1}, languages=[]), base_repo())
    assert a["id"] and a["title"] and a["blurb"]


def test_archetype_cameo_for_one_or_two_commits():
    a = archetype(base_person(commits=1, types={"fix": 1}), base_repo())
    assert a["id"] == "cameo"
    assert archetype(base_person(commits=2, types={"fix": 2}), base_repo())["id"] == "cameo"
    assert archetype(base_person(commits=3, types={"fix": 3}), base_repo())["id"] == "firefighter"


def test_archetype_engine_for_outsized_share():
    # mean is 1000/50 = 20 commits; 40x the mean saturates → engine beats gardener
    a = archetype(base_person(commits=800, active_days=200, median_lines=10), base_repo())
    assert a["id"] == "engine" and "800" in a["blurb"]
    assert archetype(base_person(commits=100, active_days=200, median_lines=10), base_repo())["id"] == "gardener"


def test_blurbs_pluralise_counts():
    a = archetype(base_person(commits=3, types={"fix": 0, "other": 3}, active_days=1, median_lines=1,
                              longest_streak={"days": 1}, languages=[], by_month=[3] + [0] * 11), base_repo())
    assert a["id"] == "steady"
    assert "3 commits across 1 month." in a["blurb"]
    m = archetype(base_person(longest_streak={"days": 40}), base_repo())
    assert "40-day" in m["blurb"]
    one_fix = archetype(base_person(commits=3, types={"fix": 1, "revert": 0, "other": 2}, active_days=1,
                                    median_lines=1, longest_streak={"days": 1}, languages=[]), base_repo())
    assert "fire " not in one_fix["blurb"] or "1 fire " in one_fix["blurb"]


def test_time_persona_needs_three_commits_for_a_pattern():
    p = time_persona(hours(h23=1), wd(1, 0, 0, 0, 0, 0, 0), 1)
    assert p["id"] == "all_hours" and "pattern" in p["blurb"].lower() and "Yet" in p["blurb"]
    p2 = time_persona(hours(h23=2), wd(2, 0, 0, 0, 0, 0, 0), 2)
    assert p2["id"] == "all_hours"


def test_archetype_and_persona_expose_template_vars():
    from gitstalgia.themes import ARCHETYPE_VARS, PERSONA_VARS

    a = archetype(base_person(commits=800, active_days=200, median_lines=10), base_repo())
    assert set(a["vars"]) == ARCHETYPE_VARS
    assert a["vars"]["commits"] == 800 and a["vars"]["share"] == 80 and a["vars"]["active_days"] == 200
    c = archetype(base_person(commits=1, types={"fix": 1}), base_repo())
    assert c["vars"]["commits"] == 1 and set(c["vars"]) == ARCHETYPE_VARS
    p = time_persona(hours(h23=3, h10=7), wd(10, 0, 0, 0, 0, 0, 0), 10)
    assert set(p["vars"]) == PERSONA_VARS and p["vars"]["pct"] == 30
    assert time_persona([0] * 24, [0] * 7, 0)["vars"]["pct"] == 0
