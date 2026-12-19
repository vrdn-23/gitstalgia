"""Configuration: gitstalgia.toml merged with command-line overrides."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from gitstalgia.identity import DEFAULT_AI_PATTERNS, DEFAULT_BOT_PATTERNS

PATH_MODES = ("none", "dirs", "files")


@dataclass
class Config:
    year: int = field(default_factory=lambda: date.today().year)
    name: str | None = None
    branch: str = "HEAD"
    out: str | None = None
    tag_pattern: str = r"^v?\d+(\.\d+)+"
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


def _from_toml(path: Path) -> dict:
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    g = data.get("gitstalgia", {})
    privacy = data.get("privacy", {})
    authors = data.get("authors", {})
    out: dict = {}
    for key in ("year", "name", "branch", "out", "tag_pattern"):
        if key in g:
            out[key] = g[key]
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
    values.update({k: v for k, v in overrides.items() if v is not None})
    if "aliases" in values:
        values["aliases"] = {k: list(v) for k, v in dict(values["aliases"]).items()}
    return Config(**values)
