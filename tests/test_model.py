import json
from datetime import date, datetime
from pathlib import Path

from test_stats import sample_commits

from gitstalgia.config import load_config
from gitstalgia.identity import resolve_people
from gitstalgia.model import build_model


def _model(**cfg_over):
    commits = sample_commits()
    cfg = load_config(None, {"year": 2026, "name": "Sample", **cfg_over})
    people, lookup = resolve_people(commits, cfg.aliases, cfg.classifier())
    first = {"ana@x.com": datetime.fromisoformat("2024-01-01T00:00:00+00:00")}
    return build_model(cfg, Path("/tmp/sample"), commits=commits, people=people, lookup=lookup, rules=cfg.classifier(), merges=0,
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
    cfg = load_config(None, {"year": 2026, "name": "Sample"})
    people, lookup = resolve_people(commits, cfg.aliases, cfg.classifier())
    m = build_model(cfg, Path("/tmp/sample"), commits=commits, people=people, lookup=lookup, rules=cfg.classifier(), merges=0,
                    tags=[], first_seen={}, history_complete=False)
    leaks = [s for s in _strings(m) if EMAIL_RE.search(s)]
    assert leaks == []
    assert any(p["name"] == "first.last" for p in m["people"])  # local part keeps the person identifiable


def test_model_excludes_people_with_no_commits():
    from test_stats import mk

    from gitstalgia.gitlog import FileChange
    commits = sample_commits() + [mk("Ana", "ana@x.com", "2026-03-03T10:00:00+00:00", "feat: approved",
                                     [FileChange(1, 0, "src/a.py")], body="Approved by: https://github.com/revonly")]
    cfg = load_config(None, {"year": 2026, "name": "Sample", "aliases": {"Reviewer Only": ["github:revonly"]}})
    people, lookup = resolve_people(commits, cfg.aliases, cfg.classifier())
    m = build_model(cfg, Path("/tmp/sample"), commits=commits, people=people, lookup=lookup, rules=cfg.classifier(), merges=0,
                    tags=[], first_seen={}, history_complete=False)
    assert all(p["commits"] > 0 for p in m["people"])


def test_model_meta_carries_range():
    m = _model()
    assert m["meta"]["range"] == {"start": "2026-01-01", "end": "2026-12-31"}
    assert m["meta"]["period"] == "2026" and m["meta"]["full_year"] is True
    commits = sample_commits()
    cfg = load_config(None, {"name": "Sample", "since": date(2026, 6, 1), "until": date(2026, 12, 31)})
    people, lookup = resolve_people(commits, cfg.aliases, cfg.classifier())
    in_range = [c for c in commits if date(2026, 6, 1) <= c.authored.date() <= date(2026, 12, 31)]
    m = build_model(cfg, Path("/tmp/sample"), commits=in_range, people=people, lookup=lookup, rules=cfg.classifier(), merges=0,
                    tags=[], first_seen={}, history_complete=False)
    assert m["meta"]["period"] == "1 Jun – 31 Dec 2026" and m["meta"]["full_year"] is False
    assert m["repo"]["commits"] == len([c for c in in_range if "dep@" not in c.email])
    assert m["repo"]["quietest_month"] in {"July", "August", "September", "October", "November"}  # only months in range
