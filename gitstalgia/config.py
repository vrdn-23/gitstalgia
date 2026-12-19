"""Configuration: gitstalgia.toml merged with command-line overrides."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from gitstalgia.identity import DEFAULT_AI_PATTERNS, DEFAULT_BOT_PATTERNS

PATH_MODES = ("none", "dirs", "files")
DEFAULT_TAG_PATTERN = r"^v?\d+(\.\d+)+"  # v1.2, 2.3.0rc1 — not viable/strict/…, ciflow/…, nightly


def _parse_date(v, what: str) -> date:
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError as e:
        raise ValueError(f"{what} must be a date like 2026-04-01; got {v!r}") from e


def period_label(start: date, end: date) -> str:
    """"2026" for a calendar year, "1 Apr – 30 Sep 2026" within a year, else both years."""
    if (start.month, start.day, end.month, end.day) == (1, 1, 12, 31) and start.year == end.year:
        return str(start.year)
    if start.year == end.year:
        return f"{start.day} {start:%b} – {end.day} {end:%b} {end.year}"
    return f"{start.day} {start:%b} {start.year} – {end.day} {end:%b} {end.year}"


@dataclass
class Config:
    year: int | None = None
    start: date | None = None  # inclusive, author-local
    end: date | None = None
    name: str | None = None
    branch: str = "HEAD"
    out: str | None = None
    tag_pattern: str = DEFAULT_TAG_PATTERN
    theme: str = "wrapped"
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
        if self.start is not None:
            self.start = _parse_date(self.start, "since")
        if self.end is not None:
            self.end = _parse_date(self.end, "until")
        if self.start is None and self.end is None:
            year = self.year or date.today().year
            self.start, self.end = date(year, 1, 1), date(year, 12, 31)
        elif self.end is None:
            self.end = date.today()
        elif self.start is None:
            self.start = date(self.end.year - 1, self.end.month, self.end.day) + timedelta(days=1)
        if self.end < self.start:
            raise ValueError(f"until ({self.end}) is before since ({self.start})")
        if (self.end - self.start).days > 366:
            raise ValueError("the range may cover at most 366 days")
        self.year = self.start.year

    @property
    def full_year(self) -> bool:
        starts_jan1 = (self.start.month, self.start.day) == (1, 1)
        ends_dec31 = (self.end.month, self.end.day) == (12, 31)
        return self.start.year == self.end.year and starts_jan1 and ends_dec31

    @property
    def period_label(self) -> str:
        return period_label(self.start, self.end)


def _from_toml(path: Path) -> dict:
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    g = data.get("gitstalgia", {})
    privacy = data.get("privacy", {})
    authors = data.get("authors", {})
    out: dict = {}
    for key in ("year", "name", "branch", "out", "tag_pattern", "theme"):
        if key in g:
            out[key] = g[key]
    if "since" in g:
        out["start"] = g["since"]
    if "until" in g:
        out["end"] = g["until"]
    for key in ("show_emails", "show_messages", "paths"):
        if key in privacy:
            out[key] = privacy[key]
    for key in ("bots", "exclude", "ai", "aliases"):
        if key in authors:
            out[key] = authors[key]
    return out


def load_config(path: Path | None, overrides: dict) -> Config:
    """Build a Config: defaults ← TOML file (if any) ← overrides whose value is not None."""
    values: dict = {}
    if path is not None:
        values.update(_from_toml(Path(path)))
    overrides = dict(overrides)
    if overrides.get("since") is not None:
        overrides["start"] = overrides.pop("since")
    if overrides.get("until") is not None:
        overrides["end"] = overrides.pop("until")
    overrides.pop("since", None)
    overrides.pop("until", None)
    values.update({k: v for k, v in overrides.items() if v is not None})
    if "aliases" in values:
        values["aliases"] = {k: list(v) for k, v in dict(values["aliases"]).items()}
    return Config(**values)
