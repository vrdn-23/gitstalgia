import re

import pytest
from conftest import tiny_model

from gitstalgia.personas import ARCHETYPE_IDS, PERSONA_IDS
from gitstalgia.render import render_html
from gitstalgia.themes import (
    ARCHETYPE_VARS,
    COMMON_VARS,
    ENGINES,
    HTML_VARS,
    PERSONA_VARS,
    TEMPLATE_DIR,
    VOCAB_VARS,
    ThemeNotFound,
    list_themes,
    load_theme,
)

NAMES = [t.name for t in list_themes()]
PLACEHOLDER = re.compile(r"\{!?([a-z_]+)(?:\|[^}]*)?\}")


def test_list_themes_default_first_then_alphabetical():
    assert NAMES[0] == "wrapped" and NAMES[1:] == sorted(NAMES[1:])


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


def test_wrapped_vocab_is_the_contract():
    """The default theme's vocabulary defines every key; VOCAB_VARS says which placeholders each may use."""
    wrapped = load_theme("wrapped").vocab
    assert set(wrapped) == set(VOCAB_VARS)
    assert set(re.findall(r"\{!([a-z_]+)", " ".join(wrapped.values()))) == HTML_VARS


@pytest.mark.parametrize("name", NAMES)
def test_theme_vocab_is_merged_over_the_default(name):
    assert set(VOCAB_VARS) <= set(load_theme(name).vocab)


def test_app_js_carries_no_copy():
    js = (TEMPLATE_DIR / "app.js").read_text(encoding="utf-8")
    assert "const BASE" not in js


def test_render_injects_theme_assets_and_metadata():
    html = render_html(tiny_model(), theme=load_theme("one-piece"))
    assert '<html lang="en" data-skin="one-piece" data-engine="stories">' in html
    assert 'id="gitstalgia-theme"' in html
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


@pytest.mark.parametrize("bad", ["../wrapped", "Wrapped", "", 7])
def test_load_theme_rejects_anything_but_a_known_name(bad):
    with pytest.raises(ThemeNotFound) as e:
        load_theme(bad)
    assert "one-piece" in str(e.value)  # the error lists what is available


def test_load_theme_rejects_unknown_vocab_keys(tmp_path, monkeypatch):
    import gitstalgia.themes as themes

    bad = tmp_path / "themes" / "odd"
    bad.mkdir(parents=True)
    (bad / "theme.toml").write_text('[theme]\ntitle = "Odd"\ntagline = "x"\n[vocab]\n"cover.nope" = "?"\n')
    (bad / "theme.css").write_text("")
    monkeypatch.setattr(themes, "THEMES_DIR", tmp_path / "themes")
    with pytest.raises(ValueError, match="cover.nope"):
        load_theme("odd")


def test_render_single_pass_markers_in_user_text():
    html = render_html(tiny_model(meta={"name": "__TITLE__ ${x} /*__JS__*/", "year": 2026}))
    assert "<title>__TITLE__ ${x} /*__JS__*/ 2026</title>" in html
    assert html.count("/*__JS__*/") == 1  # the one inside the title, not an unfilled marker


@pytest.mark.parametrize("engine", ENGINES)
def test_every_engine_has_a_file_that_cannot_break_out_of_its_tag(engine):
    js = (TEMPLATE_DIR / "engines" / f"{engine}.js").read_text(encoding="utf-8")
    assert f"gitstalgiaEngines ??= {{}}).{engine} =" in js
    assert "</script" not in js.lower()


def test_render_inlines_only_the_themes_engine():
    html = render_html(tiny_model(), theme=load_theme("broadsheet"))
    assert "gitstalgiaEngines ??= {}).scroll =" in html
    assert ").stories =" not in html and "/*__ENGINE_JS__*/" not in html
