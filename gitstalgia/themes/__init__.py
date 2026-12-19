"""Themes: a skin (CSS), a voice (vocabulary) and a stage (layout engine + JS hooks).

Each theme is a directory ``gitstalgia/themes/<slug>/`` holding ``theme.toml``
(metadata, vocabulary, archetype and persona copy), ``theme.css`` and an optional
``theme.js``. The default theme (``wrapped``) defines every vocabulary key; other themes
override the ones they re-voice. ``VOCAB_VARS`` is the contract listing which
placeholders each key may use. Layout engines are the files in ``template/engines/``.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

THEMES_DIR = Path(__file__).parent
TEMPLATE_DIR = THEMES_DIR.parent / "template"
DEFAULT_THEME = "wrapped"
DEFAULT_VOCAB_TOML = THEMES_DIR / DEFAULT_THEME / "theme.toml"
ENGINES_DIR = TEMPLATE_DIR / "engines"
ENGINES = tuple(sorted(p.stem for p in ENGINES_DIR.glob("*.js")))
PROGRESS_STYLES = ("segments", "route", "dots", "none")

# Placeholders every vocabulary string may use.
COMMON_VARS = frozenset({"name", "period", "year", "yearword", "this"})
# Placeholders the archetype / persona blurbs may use (filled from the model's ``vars``).
ARCHETYPE_VARS = frozenset(
    {"commits", "share", "fixes", "active_days", "median", "streak", "langs", "docs_tests", "reviews", "months"}
)
PERSONA_VARS = frozenset({"pct"})
# Placeholders that carry HTML built by the page (inserted raw with ``{!var}``); everything else is escaped text.
HTML_VARS = frozenset(
    {"brand", "dirs", "link", "mix", "names", "others", "quiet", "ranknote", "second", "sleep", "subject", "top", "tz"}
)

_S = frozenset  # terse table below
VOCAB_VARS: dict[str, frozenset[str]] = {
    # cover
    "cover.eyebrow": _S(), "cover.lede": _S(), "cover.play": _S(), "cover.find": _S(),
    "cover.foot": _S({"commits", "authors"}),
    # repo deck
    "headline.eyebrow": _S(), "headline.unit": _S({"commits"}), "headline.lede": _S({"authors", "tz"}),
    "headline.tz": _S({"zones"}), "headline.prs": _S({"n"}), "headline.merges": _S({"n"}),
    "headline.files": _S({"n"}),
    "rhythm.eyebrow": _S(), "rhythm.lede": _S({"commits", "quiet"}), "rhythm.quiet": _S({"month"}),
    "bigday.eyebrow": _S(), "bigday.lede": _S({"commits"}), "bigday.foot": _S({"subject"}),
    "streak.eyebrow": _S(), "streak.unit": _S({"n"}), "streak.lede": _S({"start", "end"}),
    "streak.lede_long": _S({"start", "end"}), "streak.newyear": _S({"n"}), "streak.christmas": _S({"n"}),
    "clocks.eyebrow": _S(), "clocks.none": _S(), "clocks.lede": _S({"peak"}), "clocks.lede_none": _S({"peak"}),
    "clocks.weekends": _S(), "clocks.spread": _S(),
    "words.eyebrow": _S(), "words.lede": _S({"n"}), "words.foot": _S({"mix"}), "words.reverts": _S({"n"}),
    "languages.eyebrow": _S(), "languages.lede": _S({"share", "second"}), "languages.second": _S({"lang", "share"}),
    "languages.foot": _S({"added", "removed", "net"}),
    "hotspots.eyebrow": _S(), "hotspots.lede": _S({"share"}),
    "ai.eyebrow": _S(), "ai.lede": _S({"commits"}), "ai.foot": _S(),
    "robots.eyebrow": _S(), "robots.unit": _S({"commits"}), "robots.lede": _S({"share"}),
    "newcomers.eyebrow": _S(), "newcomers.unit": _S({"n"}), "newcomers.lede": _S(), "newcomers.foot": _S({"names"}),
    "shoutouts.eyebrow": _S(), "shoutouts.hero": _S(), "shoutouts.commits": _S(), "shoutouts.reviews": _S(),
    "shoutouts.duo": _S(), "shoutouts.duo_lede": _S({"a", "b", "commits"}),
    "shipped.eyebrow": _S(), "shipped.unit": _S({"n"}), "shipped.lede": _S({"first", "month", "last"}),
    "shipped.more": _S({"n"}),
    # picker
    "picker.eyebrow": _S(), "picker.hero": _S(), "picker.placeholder": _S(), "picker.hint": _S(),
    "picker.count": _S({"n", "top"}), "picker.top": _S({"n"}), "picker.no_email": _S(), "picker.no_name": _S(),
    "picker.browse": _S(), "picker.commits": _S({"n"}),
    # outro
    "outro.eyebrow": _S(), "outro.lede": _S({"commits", "authors", "span"}), "outro.find": _S(),
    "outro.replay": _S(), "outro.foot": _S({"date"}),
    # personal deck
    "hello.eyebrow": _S({"brand"}), "hello.hero": _S({"first"}), "hello.lede": _S({"first"}),
    "hello.lede_cameo": _S({"first"}), "hello.switch": _S({"link"}), "hello.switch_link": _S(),
    "number.eyebrow": _S(), "number.unit": _S({"n"}), "number.lede_cameo": _S({"people"}),
    "number.lede_rank": _S({"percentile", "people", "ranknote"}), "number.rank": _S({"rank"}),
    "number.lede_share": _S({"share"}), "number.foot": _S({"share", "prs"}),
    "footprint.eyebrow": _S(), "footprint.unit": _S(), "footprint.lede": _S({"added", "removed", "files"}),
    "footprint.biggest": _S(), "footprint.foot": _S({"lines"}),
    "glance.eyebrow": _S(), "glance.unit": _S({"n"}), "glance.lede": _S({"date", "commits"}),
    "myrhythm.eyebrow": _S(), "myrhythm.foot": _S({"day", "hour"}),
    "mystreak.eyebrow": _S(), "mystreak.unit": _S({"n"}), "mystreak.lede": _S({"start", "end", "sleep"}),
    "mystreak.sleep": _S(),
    "mylanguages.eyebrow": _S(), "mylanguages.lede": _S({"share", "others"}), "mylanguages.others": _S({"n"}),
    "mylanguages.foot": _S({"dirs"}),
    "mywords.eyebrow": _S(), "mywords.mix": _S(), "mywords.lede": _S({"n"}), "mywords.lede_mix": _S(),
    "mywords.foot": _S({"mix"}), "mywords.free": _S(),
    "people.eyebrow": _S(), "people.coauthor": _S({"commits", "others"}), "people.others": _S({"names", "were"}),
    "people.reviews_unit": _S({"n"}), "people.reviews": _S({"n"}), "people.ai_unit": _S({"n"}),
    "people.ai": _S({"share"}), "people.foot_reviews": _S({"n"}), "people.foot_ai": _S({"n", "share"}),
    "firsts.eyebrow": _S(), "firsts.welcome": _S(), "firsts.hero": _S(), "firsts.badge": _S(), "firsts.lede": _S(),
    "firsts.first": _S(), "firsts.last": _S(),
    "archetype.eyebrow": _S(), "archetype.mask": _S(),
    # share
    "share.eyebrow": _S(), "share.copy": _S(), "share.link": _S(), "share.png": _S(), "share.repo": _S(),
    "share.other": _S(), "share.brand": _S(),
    "share.text": _S({"commits", "lines", "days", "archetype", "persona"}),
    "share.k_commits": _S({"n"}), "share.k_lines": _S(), "share.k_days": _S(), "share.k_streak": _S(),
    "share.k_lang": _S(), "share.k_rhythm": _S(),
    # chrome
    "menu.repo": _S(), "menu.find": _S(), "menu.switch": _S(), "menu.replay": _S({"first"}), "menu.copy": _S(),
    "menu.restart": _S(),
    "toast.copied": _S(), "toast.link": _S(), "toast.png": _S(), "toast.notfound": _S(),
    "nav.prev": _S(), "nav.next": _S(), "nav.menu": _S(), "nav.slide": _S({"i", "n"}),
}


class ThemeNotFound(ValueError):
    def __init__(self, name: str, available: list[str]):
        super().__init__(f"unknown theme {name!r}; available: {', '.join(available)}")
        self.name, self.available = name, available


@dataclass
class Theme:
    name: str
    title: str
    tagline: str
    engine: str = "stories"
    palettes: list[str] = field(default_factory=list)
    fixed: dict[str, str] = field(default_factory=dict)
    progress: str = "segments"
    vocab: dict[str, str] = field(default_factory=dict)
    archetypes: dict[str, dict[str, str]] = field(default_factory=dict)  # id → {title, blurb}
    personas: dict[str, dict[str, str]] = field(default_factory=dict)
    css: str = ""
    js: str = ""
    engine_js: str = ""

    def client_config(self) -> dict:
        """What the page's JavaScript needs to know about the theme."""
        return {
            "name": self.name, "title": self.title, "engine": self.engine, "palettes": self.palettes,
            "fixed": self.fixed, "progress": self.progress, "vocab": self.vocab,
            "archetypes": self.archetypes, "personas": self.personas,
        }


def available_themes() -> list[str]:
    names = sorted(p.name for p in THEMES_DIR.iterdir() if (p / "theme.toml").is_file())
    return sorted(names, key=lambda n: (n != DEFAULT_THEME, n))


def _read_toml(path: Path) -> dict:
    with path.open("rb") as fh:
        return tomllib.load(fh)


@cache
def default_vocab() -> dict[str, str]:
    """The default voice: every flat vocabulary key, from the wrapped theme."""
    return dict(_read_toml(DEFAULT_VOCAB_TOML).get("vocab", {}))


def load_theme(name: str = DEFAULT_THEME) -> Theme:
    # exact directory names only: no paths, no case games
    if not isinstance(name, str) or name not in available_themes():
        raise ThemeNotFound(str(name), available_themes())
    folder = THEMES_DIR / name
    data = _read_toml(folder / "theme.toml")
    meta = data.get("theme", {})
    engine = meta.get("engine", "stories")
    if engine not in ENGINES:
        raise ValueError(f"theme {name}: engine must be one of {', '.join(ENGINES)}; got {engine!r}")
    progress = meta.get("progress", "segments")
    if progress not in PROGRESS_STYLES:
        raise ValueError(f"theme {name}: progress must be one of {', '.join(PROGRESS_STYLES)}; got {progress!r}")
    vocab = dict(data.get("vocab", {}))
    for key in vocab:
        if key not in VOCAB_VARS:
            raise ValueError(f"theme {name}: unknown vocab key {key!r}")
    css_path, js_path = folder / "theme.css", folder / "theme.js"
    return Theme(
        name=name,
        title=meta.get("title", name),
        tagline=meta.get("tagline", ""),
        engine=engine,
        palettes=list(meta.get("palettes", ["noir"])),
        fixed=dict(meta.get("fixed", {})),
        progress=progress,
        vocab={**default_vocab(), **vocab},
        archetypes=dict(data.get("archetypes", {})),
        personas=dict(data.get("personas", {})),
        css=css_path.read_text(encoding="utf-8") if css_path.is_file() else "",
        js=js_path.read_text(encoding="utf-8") if js_path.is_file() else "",
        engine_js=(ENGINES_DIR / f"{engine}.js").read_text(encoding="utf-8"),
    )


def list_themes() -> list[Theme]:
    return [load_theme(n) for n in available_themes()]
