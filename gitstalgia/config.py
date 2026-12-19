"""Configuration: gitstalgia.toml merged with command-line overrides."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import cached_property
from pathlib import Path

from gitstalgia.identity import DEFAULT_AI_PATTERNS, DEFAULT_BOT_PATTERNS, Classifier
from gitstalgia.themes import DEFAULT_THEME

PATH_MODES = ("none", "dirs")
DEFAULT_TAG_PATTERN = r"^v?\d+(\.\d+)+"  # v1.2, 2.3.0rc1 — not viable/strict/…, ciflow/…, nightly
MAX_RANGE_DAYS = 366

# [table] → keys that map straight onto Config fields
_SECTIONS = {
    "gitstalgia": ("year", "since", "until", "name", "branch", "out", "tag_pattern", "theme"),
    "privacy": ("show_emails", "show_messages", "paths"),
    "authors": ("bots", "exclude", "ai", "aliases"),
}


def _parse_date(v: date | str, what: str) -> date:
    if isinstance(v, datetime):  # TOML `since = 2026-04-01T10:00:00`
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError as e:
        raise ValueError(f"{what} must be a date like 2026-04-01; got {v!r}") from e


def resolve_range(
    year: int | None, since: date | str | None, until: date | str | None, today: date | None = None
) -> tuple[date, date]:
    """The inclusive date range to review.

    Neither bound: the calendar ``year`` (default: the current one). ``since`` alone runs to today;
    ``until`` alone is the year ending on that day. At most 366 days."""
    today = today or date.today()
    if since is None and until is None:
        y = year or today.year
        return date(y, 1, 1), date(y, 12, 31)
    end = _parse_date(until, "until") if until is not None else today
    try:
        year_before = end.replace(year=end.year - 1) + timedelta(days=1)
    except ValueError:  # 29 February: the year before had no such day
        year_before = end.replace(year=end.year - 1, day=28) + timedelta(days=1)
    start = _parse_date(since, "since") if since is not None else year_before
    if end < start:
        raise ValueError(f"until ({end}) is before since ({start})")
    if (end - start).days > MAX_RANGE_DAYS:
        raise ValueError(f"the range may cover at most {MAX_RANGE_DAYS} days")
    return start, end


def is_calendar_year(start: date, end: date) -> bool:
    return start.year == end.year and (start.month, start.day, end.month, end.day) == (1, 1, 12, 31)


def period_label(start: date, end: date) -> str:
    """"2026" for a calendar year, "1 Apr – 30 Sep 2026" within a year, else both years."""
    if is_calendar_year(start, end):
        return str(start.year)
    if start.year == end.year:
        return f"{start.day} {start:%b} – {end.day} {end:%b} {end.year}"
    return f"{start.day} {start:%b} {start.year} – {end.day} {end:%b} {end.year}"


@dataclass
class Config:
    since: date  # inclusive, author-local
    until: date
    name: str | None = None
    branch: str = "HEAD"
    out: str | None = None
    tag_pattern: str = DEFAULT_TAG_PATTERN
    theme: str = DEFAULT_THEME
    show_emails: bool = False
    show_messages: bool = True
    paths: str = "dirs"
    bots: list[str] = field(default_factory=lambda: list(DEFAULT_BOT_PATTERNS))
    exclude: list[str] = field(default_factory=list)
    ai: list[str] = field(default_factory=lambda: list(DEFAULT_AI_PATTERNS))
    aliases: dict[str, list[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.paths not in PATH_MODES:
            raise ValueError(f"privacy.paths must be one of {', '.join(PATH_MODES)}; got {self.paths!r}")
        for what, patterns in (("tag_pattern", [self.tag_pattern]), ("bots", self.bots), ("ai", self.ai),
                               ("exclude", self.exclude)):
            for pattern in patterns:
                try:
                    re.compile(pattern)
                except re.error as e:
                    raise ValueError(f"{what}: {pattern!r} is not a valid regular expression ({e})") from e

    @property
    def year(self) -> int:
        return self.since.year

    @property
    def full_year(self) -> bool:
        return is_calendar_year(self.since, self.until)

    @property
    def period_label(self) -> str:
        return period_label(self.since, self.until)

    @cached_property
    def rules(self) -> Classifier:
        return Classifier.from_patterns(self.bots, self.ai, self.exclude)


def _from_toml(path: Path) -> dict:
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    unknown = [s for s in data if s not in _SECTIONS]
    out: dict = {}
    for section, keys in _SECTIONS.items():
        table = data.get(section, {})
        unknown += [f"{section}.{k}" for k in table if k not in keys]
        out.update({k: table[k] for k in keys if k in table})
    if unknown:
        raise ValueError(f"unknown key(s) in {path}: {', '.join(unknown)}")
    return out


def load_config(path: Path | None, overrides: dict) -> Config:
    """Build a Config: defaults ← TOML file (if any) ← overrides whose value is not None."""
    values: dict = _from_toml(Path(path)) if path is not None else {}
    out = values.get("out")
    if out is not None and (Path(out).is_absolute() or ".." in Path(out).parts):
        # the file may come from the analysed repository; it must not choose where we write
        raise ValueError(f"gitstalgia.out in the config file must be a relative path without '..'; got {out!r}")
    values.update({k: v for k, v in overrides.items() if v is not None})
    since, until = resolve_range(values.pop("year", None), values.pop("since", None), values.pop("until", None))
    if "aliases" in values:
        values["aliases"] = {k: list(v) for k, v in dict(values["aliases"]).items()}
    return Config(since=since, until=until, **values)
