import json
from datetime import datetime
from pathlib import Path

import pytest
from test_stats import sample_commits

from gitstalgia.config import Config, load_config
from gitstalgia.identity import DEFAULT_BOT_PATTERNS, resolve_people
from gitstalgia.model import build_model


def test_load_config_defaults_and_overrides(tmp_path):
    cfg = load_config(None, {"year": 2026})
    assert cfg.year == 2026 and cfg.branch == "HEAD" and cfg.show_emails is False
    assert cfg.show_messages is True and cfg.paths == "dirs" and cfg.bots == DEFAULT_BOT_PATTERNS
    assert cfg.tag_pattern == r"^v?\d+(\.\d+)+"

    toml = tmp_path / "gitstalgia.toml"
    toml.write_text(
        '[gitstalgia]\nyear = 2025\nname = "vLLM"\nbranch = "main"\ntag_pattern = "^release-"\n'
        '[privacy]\nshow_emails = true\nshow_messages = false\npaths = "none"\n'
        '[authors]\nbots = ["^robo"]\nexclude = ["ghost@"]\n'
        '[authors.aliases]\n"Jane Doe" = ["jane@old.com", "github:janedoe"]\n'
    )
    cfg = load_config(toml, {"year": None, "name": None, "out": "x.html"})
    assert cfg.year == 2025 and cfg.name == "vLLM" and cfg.branch == "main" and cfg.out == "x.html"
    assert cfg.tag_pattern == "^release-"
    assert cfg.show_emails is True and cfg.show_messages is False and cfg.paths == "none"
    assert cfg.bots == ["^robo"] and cfg.exclude == ["ghost@"]
    assert cfg.aliases == {"Jane Doe": ["jane@old.com", "github:janedoe"]}
    # CLI override wins over file
    assert load_config(toml, {"year": 2026}).year == 2026


def test_bad_paths_mode_raises(tmp_path):
    toml = tmp_path / "g.toml"
    toml.write_text('[privacy]\npaths = "everything"\n')
    with pytest.raises(ValueError):
        load_config(toml, {})


def _model(**cfg_over):
    commits = sample_commits()
    cfg = Config(year=2026, name="Sample", **cfg_over)
    people, lookup = resolve_people(commits, cfg.aliases, cfg.bots, cfg.exclude)
    first = {"ana@x.com": datetime.fromisoformat("2024-01-01T00:00:00+00:00")}
    return build_model(cfg, Path("/tmp/sample"), commits=commits, people=people, lookup=lookup, merges=0,
                       tags=[], first_seen=first, history_complete=True)


def _strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)
    elif isinstance(obj, str):
        yield obj


def test_model_shape():
    m = _model()
    assert m["meta"]["name"] == "Sample" and m["meta"]["year"] == 2026 and m["meta"]["history_complete"] is True
    assert m["repo"]["commits"] == 9
    assert [p["name"] for p in m["people"]] == ["Cy", "Ana", "Bo"]  # humans only, by commits
    assert m["people"][0]["rank"] == 1 and m["people"][0]["percentile"] == 34
    assert "subject" in m["repo"]["busiest_day"]
    json.dumps(m)  # serialisable


def test_model_hides_subjects_when_messages_off():
    m = _model(show_messages=False)
    assert "subject" not in m["repo"]["busiest_day"]
    assert "subject" not in m["repo"]["sizes"]["biggest"]
    assert "words" not in m["repo"]
    for p in m["people"]:
        assert p["first_commit"] == {"date": p["first_commit"]["date"]}
        assert "subject" not in p["biggest_commit"]
        assert "top_words" not in p


EMAIL_RE = __import__("re").compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def test_model_never_has_emails_by_default():
    m = _model()
    assert not any(EMAIL_RE.search(s) for s in _strings(m)), [s for s in _strings(m) if EMAIL_RE.search(s)]
    assert "emails" not in m["people"][0]
    assert m["people"][0]["email_hashes"]
    m2 = _model(show_emails=True)
    assert m2["people"][0]["emails"] == ["cy@x.com"]


def test_model_paths_none_strips_directories():
    m = _model(paths="none")
    assert "directories" not in m["repo"]
    assert all("directories" not in p for p in m["people"])


def test_model_scrubs_emails_from_trailer_names_and_author_names():
    from test_stats import mk

    from gitstalgia.gitlog import FileChange
    commits = sample_commits() + [
        mk("first.last@amd.com", "first.last@amd.com", "2026-02-02T10:00:00+00:00", "feat: raw email author",
           [FileChange(2, 0, "src/a.py")], body="Co-authored-by: Pat Lee pat.lee@amd.com\nReviewed-by: <rev@x.com>"),
    ]
    cfg = Config(year=2026, name="Sample")
    people, lookup = resolve_people(commits, cfg.aliases, cfg.bots, cfg.exclude)
    m = build_model(cfg, Path("/tmp/sample"), commits=commits, people=people, lookup=lookup, merges=0,
                    tags=[], first_seen={}, history_complete=False)
    leaks = [s for s in _strings(m) if EMAIL_RE.search(s)]
    assert leaks == []
    assert any(p["name"] == "first.last" for p in m["people"])  # local part keeps the person identifiable


def test_model_excludes_people_with_no_commits():
    from test_stats import mk

    from gitstalgia.gitlog import FileChange
    commits = sample_commits() + [mk("Ana", "ana@x.com", "2026-03-03T10:00:00+00:00", "feat: approved",
                                     [FileChange(1, 0, "src/a.py")], body="Approved by: https://github.com/revonly")]
    cfg = Config(year=2026, name="Sample", aliases={"Reviewer Only": ["github:revonly"]})
    people, lookup = resolve_people(commits, cfg.aliases, cfg.bots, cfg.exclude)
    m = build_model(cfg, Path("/tmp/sample"), commits=commits, people=people, lookup=lookup, merges=0,
                    tags=[], first_seen={}, history_complete=False)
    assert all(p["commits"] > 0 for p in m["people"])


def test_config_range_from_toml_and_overrides(tmp_path):
    from datetime import date
    toml = tmp_path / "g.toml"
    toml.write_text('[gitstalgia]\nsince = "2026-04-01"\nuntil = "2026-09-30"\n')
    cfg = load_config(toml, {})
    assert (cfg.start, cfg.end) == (date(2026, 4, 1), date(2026, 9, 30))
    assert cfg.year == 2026
    assert cfg.period_label == "1 Apr – 30 Sep 2026"
    assert cfg.full_year is False
    # a plain year is a full calendar year
    cfg = load_config(None, {"year": 2025})
    assert (cfg.start, cfg.end) == (date(2025, 1, 1), date(2025, 12, 31))
    assert cfg.full_year is True and cfg.period_label == "2025"
    # only since → until today; only until → one year ending there
    cfg = load_config(None, {"since": "2026-02-01"})
    assert cfg.start == date(2026, 2, 1) and cfg.end == date.today()
    cfg = load_config(None, {"until": "2026-06-30"})
    assert (cfg.start, cfg.end) == (date(2025, 7, 1), date(2026, 6, 30))
    assert cfg.period_label == "1 Jul 2025 – 30 Jun 2026"
    with pytest.raises(ValueError):
        load_config(None, {"since": "2026-09-01", "until": "2026-01-01"})
    with pytest.raises(ValueError):
        load_config(None, {"since": "2024-01-01", "until": "2026-01-01"})  # longer than 366 days


def test_model_meta_carries_range():
    from datetime import date
    m = _model()
    assert m["meta"]["range"] == {"start": "2026-01-01", "end": "2026-12-31"}
    assert m["meta"]["period"] == "2026" and m["meta"]["full_year"] is True
    commits = sample_commits()
    cfg = Config(name="Sample", start=date(2026, 6, 1), end=date(2026, 12, 31))
    people, lookup = resolve_people(commits, cfg.aliases, cfg.bots, cfg.exclude)
    in_range = [c for c in commits if date(2026, 6, 1) <= c.authored.date() <= date(2026, 12, 31)]
    m = build_model(cfg, Path("/tmp/sample"), commits=in_range, people=people, lookup=lookup, merges=0,
                    tags=[], first_seen={}, history_complete=False)
    assert m["meta"]["period"] == "1 Jun – 31 Dec 2026" and m["meta"]["full_year"] is False
    assert m["repo"]["commits"] == len([c for c in in_range if "dep@" not in c.email])
    assert m["repo"]["quietest_month"] in {"July", "August", "September", "October", "November"}  # only months in range
