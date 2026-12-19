import re

import pytest
from test_render import tiny_model

from gitstalgia.personas import ARCHETYPE_IDS, PERSONA_IDS
from gitstalgia.render import render_html
from gitstalgia.themes import (
    ARCHETYPE_VARS,
    COMMON_VARS,
    ENGINES,
    PERSONA_VARS,
    VOCAB_VARS,
    ThemeNotFound,
    list_themes,
    load_theme,
)

NAMES = [t.name for t in list_themes()]
PLACEHOLDER = re.compile(r"\{!?([a-z_]+)(?:\|[^}]*)?\}")


def test_list_themes_default_first_and_one_piece_present():
    assert NAMES[0] == "wrapped"
    assert "one-piece" in NAMES
    assert len(NAMES) == 11
    assert NAMES == sorted(NAMES, key=lambda n: (n != "wrapped", n))


def test_unknown_theme_lists_the_available_ones():
    with pytest.raises(ThemeNotFound) as e:
        load_theme("bogus")
    assert "bogus" in str(e.value) and "one-piece" in str(e.value)


@pytest.mark.parametrize("name", NAMES)
def test_theme_is_well_formed(name):
    t = load_theme(name)
    assert t.name == name and t.title and t.tagline
    assert t.engine in ENGINES
    assert t.palettes and all(re.fullmatch(r"[a-z][a-z0-9-]*", p) for p in t.palettes)
    assert set(t.fixed) <= {"cover", "picker", "outro", "hello", "archetype", "share"}
    assert t.progress in {"segments", "route", "dots", "none"}
    if name != "wrapped":
        assert len(t.css) > 500, "a theme needs a real skin"
        assert set(t.vocab["archetypes"]) == set(ARCHETYPE_IDS)
        assert set(t.vocab["personas"]) == set(PERSONA_IDS)
        for group in ("archetypes", "personas"):
            for entry in t.vocab[group].values():
                assert entry["title"] and entry["blurb"]
        # every palette the theme rotates through is defined in its CSS
        for p in [*t.palettes, *t.fixed.values()]:
            assert f'[data-theme="{p}"]' in t.css, f"{name}: palette {p} missing from theme.css"


@pytest.mark.parametrize("name", NAMES)
def test_vocab_keys_and_placeholders_are_known(name):
    t = load_theme(name)
    for key, value in t.vocab.items():
        if key in ("archetypes", "personas"):
            allowed = (ARCHETYPE_VARS if key == "archetypes" else PERSONA_VARS) | COMMON_VARS
            for aid, entry in value.items():
                for field in ("title", "blurb"):
                    used = set(PLACEHOLDER.findall(entry[field]))
                    assert used <= allowed, f"{name}: {key}.{aid}.{field} uses {used - allowed}"
            continue
        assert key in VOCAB_VARS, f"{name}: unknown vocab key {key}"
        assert isinstance(value, str)
        used = set(PLACEHOLDER.findall(value))
        allowed = VOCAB_VARS[key] | COMMON_VARS
        assert used <= allowed, f"{name}: {key} uses {used - allowed}"


def test_app_js_defines_every_vocab_key():
    js = (load_theme("wrapped").template_dir / "app.js").read_text(encoding="utf-8")
    base = js.split("const BASE = {", 1)[1].split("\n  };", 1)[0]
    defined = set(re.findall(r'^\s*"([a-z_.]+)":', base, re.M))
    assert defined == set(VOCAB_VARS), f"missing in app.js: {set(VOCAB_VARS) - defined}; extra: {defined - set(VOCAB_VARS)}"


def test_render_injects_theme_assets_and_metadata():
    html = render_html(tiny_model(), theme=load_theme("one-piece"))
    assert '<html lang="en" data-skin="one-piece" data-engine="stories">' in html
    assert 'id="gitstalgia-theme"' in html
    assert "WANTED" in html  # the wanted-poster painter travels with the page
    assert "/*__THEME_CSS__*/" not in html and "/*__THEME_JS__*/" not in html
    default = render_html(tiny_model())
    assert 'data-skin="wrapped" data-engine="stories"' in default


def test_render_theme_block_is_script_safe():
    t = load_theme("wrapped")
    t.vocab["cover.lede"] = "evil </script><!-- x"
    html = render_html(tiny_model(), theme=t)
    block = html.split('id="gitstalgia-theme">', 1)[1].split("</script>", 1)[0]
    assert "</script>" not in block and "<!--" not in block


@pytest.mark.parametrize("name", NAMES)
def test_raw_placeholders_only_for_html_vars(name):
    from gitstalgia.themes import HTML_VARS

    t = load_theme(name)
    raw = re.compile(r"\{!([a-z_]+)")
    escaped = re.compile(r"\{([a-z_]+)(?:\|[^}]*)?\}")
    for key, value in t.vocab.items():
        if key in ("archetypes", "personas"):
            for entry in value.values():
                assert not raw.findall(entry["title"] + entry["blurb"]), f"{name}: {key} must not insert raw HTML"
            continue
        for v in raw.findall(value):
            assert v in HTML_VARS, f"{name}: {key} inserts {v!r} raw, but it is user text"
        for v in escaped.findall(value):
            assert v not in HTML_VARS, f"{name}: {key} escapes {v!r}, which carries HTML"


@pytest.mark.parametrize("name", NAMES)
def test_theme_assets_cannot_break_out_of_their_tags(name):
    t = load_theme(name)
    assert "</script" not in t.js.lower() and "</style" not in t.css.lower()
    for marker in ("__TITLE__", "__SKIN__", "__ENGINE__", "/*__CSS__*/", "/*__JS__*/", "__DATA_BLOCK__"):
        assert marker not in t.js and marker not in t.css, f"{name}: asset contains {marker}"


def test_app_js_defines_html_vars_as_in_contract():
    from gitstalgia.themes import HTML_VARS

    js = (load_theme("wrapped").template_dir / "app.js").read_text(encoding="utf-8")
    base = js.split("const BASE = {", 1)[1].split("\n  };", 1)[0]
    raw = set(re.findall(r"\{!([a-z_]+)", base))
    assert raw == HTML_VARS


@pytest.mark.parametrize("bad", ["../wrapped", "..\\..\\x", "C:\\x", "\\\\host\\share", "Wrapped", "", 7, None])
def test_load_theme_rejects_anything_but_a_known_name(bad):
    with pytest.raises(ThemeNotFound):
        load_theme(bad)


def test_render_single_pass_markers_in_user_text():
    html = render_html(tiny_model(meta={"name": "__TITLE__ ${x} /*__JS__*/", "year": 2026}))
    assert "<title>__TITLE__ ${x} /*__JS__*/ 2026</title>" in html
    assert html.count("/*__JS__*/") == 1  # the one inside the title, not an unfilled marker
