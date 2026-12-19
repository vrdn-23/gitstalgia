from datetime import date

import pytest

from gitstalgia.config import DEFAULT_TAG_PATTERN, load_config, resolve_range
from gitstalgia.identity import DEFAULT_BOT_PATTERNS


def test_load_config_defaults_and_overrides(tmp_path):
    cfg = load_config(None, {"year": 2026})
    assert cfg.year == 2026 and cfg.branch == "HEAD" and cfg.show_emails is False
    assert cfg.show_messages is True and cfg.paths == "dirs" and cfg.bots == DEFAULT_BOT_PATTERNS
    assert cfg.tag_pattern == DEFAULT_TAG_PATTERN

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

    toml.write_text('[privacy]\npaths = "everything"\n')
    with pytest.raises(ValueError, match="paths"):
        load_config(toml, {})


def test_config_range_from_toml_and_overrides(tmp_path):
    toml = tmp_path / "g.toml"
    toml.write_text('[gitstalgia]\nsince = "2026-04-01"\nuntil = "2026-09-30"\n')
    cfg = load_config(toml, {})
    assert (cfg.since, cfg.until) == (date(2026, 4, 1), date(2026, 9, 30))
    assert cfg.year == 2026
    assert cfg.period_label == "1 Apr – 30 Sep 2026"
    assert cfg.full_year is False
    # the flag beats the file
    assert load_config(toml, {"since": "2026-05-01"}).since == date(2026, 5, 1)
    # a plain year is a full calendar year
    cfg = load_config(None, {"year": 2025})
    assert (cfg.since, cfg.until) == (date(2025, 1, 1), date(2025, 12, 31))
    assert cfg.full_year is True and cfg.period_label == "2025"


def test_resolve_range_defaults():
    today = date(2026, 12, 19)
    assert resolve_range(None, None, None, today=today) == (date(2026, 1, 1), date(2026, 12, 31))
    assert resolve_range(2024, None, None, today=today) == (date(2024, 1, 1), date(2024, 12, 31))
    # since alone runs to today; until alone is the trailing year
    assert resolve_range(None, "2026-02-01", None, today=today) == (date(2026, 2, 1), today)
    assert resolve_range(None, None, "2026-06-30", today=today) == (date(2025, 7, 1), date(2026, 6, 30))
    assert resolve_range(None, date(2026, 1, 1), date(2026, 1, 31), today=today) == (date(2026, 1, 1), date(2026, 1, 31))
    with pytest.raises(ValueError, match="before"):
        resolve_range(None, "2026-09-01", "2026-01-01")
    with pytest.raises(ValueError, match="366"):
        resolve_range(None, "2024-01-01", "2026-01-01")
    with pytest.raises(ValueError, match="since"):
        resolve_range(None, "yesterday", None)


def test_out_from_the_config_file_must_stay_inside_the_working_directory(tmp_path):
    toml = tmp_path / "g.toml"
    for bad in ["/tmp/x.html", "../x.html", "sub/../../x.html"]:
        toml.write_text(f'[gitstalgia]\nout = "{bad}"\n')
        with pytest.raises(ValueError, match="out"):
            load_config(toml, {})
    toml.write_text('[gitstalgia]\nout = "reports/x.html"\n')
    assert load_config(toml, {}).out == "reports/x.html"
    # the command line is trusted and may point anywhere
    assert load_config(toml, {"out": "/tmp/x.html"}).out == "/tmp/x.html"


def test_toml_datetimes_are_accepted_as_dates(tmp_path):
    toml = tmp_path / "g.toml"
    toml.write_text("[gitstalgia]\nsince = 2026-04-01T10:00:00\nuntil = 2026-09-30T23:59:59+02:00\n")
    cfg = load_config(toml, {})
    assert (cfg.since, cfg.until) == (date(2026, 4, 1), date(2026, 9, 30))


@pytest.mark.parametrize("key, table", [("tag_pattern", "gitstalgia"), ("bots", "authors"), ("ai", "authors"), ("exclude", "authors")])
def test_invalid_regexes_are_config_errors(tmp_path, key, table):
    toml = tmp_path / "g.toml"
    value = '"("' if key == "tag_pattern" else '["ok", "("]'
    toml.write_text(f"[{table}]\n{key} = {value}\n")
    with pytest.raises(ValueError, match=key):
        load_config(toml, {})


def test_until_on_a_leap_day_starts_the_trailing_year_on_march_first():
    assert resolve_range(None, None, "2028-02-29") == (date(2027, 3, 1), date(2028, 2, 29))


def test_unknown_toml_keys_are_rejected(tmp_path):
    toml = tmp_path / "g.toml"
    toml.write_text('[privacy]\nshow_email = true\n')
    with pytest.raises(ValueError, match="show_email"):
        load_config(toml, {})
    toml.write_text('[gitstalgai]\nname = "x"\n')
    with pytest.raises(ValueError, match="gitstalgai"):
        load_config(toml, {})
