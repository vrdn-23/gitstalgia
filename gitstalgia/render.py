"""Render the single-file HTML: template + inlined CSS/JS + embedded JSON model."""
from __future__ import annotations

import base64
import gzip
import html
import json
import re
from pathlib import Path

from gitstalgia.themes import Theme, load_theme

TEMPLATE_DIR = Path(__file__).parent / "template"


def embed_json(model: dict) -> str:
    """JSON that is safe inside a <script> element: no ``</``, no ``<!--``, no raw line separators."""
    payload = json.dumps(model, ensure_ascii=False, separators=(",", ":"))
    return (
        payload.replace("</", "<\\/")
        .replace("<!--", "<\\u0021--")
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


def data_block(model: dict, compress: bool = True) -> str:
    """The <script> element that carries the model.

    Compressed (default): gzip + base64, decoded in the browser with
    DecompressionStream. Roughly 8× smaller for big repos, and base64 cannot
    contain ``<`` so no escaping is needed. Plain: JSON with ``</`` escaped."""
    if compress:
        raw = json.dumps(model, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        b64 = base64.b64encode(gzip.compress(raw, compresslevel=9)).decode("ascii")
        attrs = 'type="application/octet-stream" id="gitstalgia-data" data-encoding="gzip+base64"'
        return f"<script {attrs}>{b64}</script>"
    return f'<script type="application/json" id="gitstalgia-data">{embed_json(model)}</script>'


def theme_block(theme: Theme) -> str:
    """The <script> element carrying the theme's client configuration (engine, palettes, vocabulary)."""
    return f'<script type="application/json" id="gitstalgia-theme">{embed_json(theme.client_config())}</script>'


def render_html(model: dict, theme: Theme | None = None, compress: bool = True) -> str:
    theme = theme or load_theme()
    page = (TEMPLATE_DIR / "index.html").read_text(encoding="utf-8")
    css = (TEMPLATE_DIR / "app.css").read_text(encoding="utf-8")
    js = (TEMPLATE_DIR / "app.js").read_text(encoding="utf-8")
    engine_js = (TEMPLATE_DIR / "engines" / f"{theme.engine}.js").read_text(encoding="utf-8")
    meta = model.get("meta", {})
    title = html.escape(f"{meta.get('name', 'repo')} {meta.get('year', '')}".strip())
    parts = page.split("__DATA_BLOCK__")
    assert len(parts) == 2, "template must contain exactly one __DATA_BLOCK__ marker"
    head, tail = parts

    table = {
        "/*__CSS__*/": css, "/*__THEME_CSS__*/": theme.css, "/*__JS__*/": js, "/*__THEME_JS__*/": theme.js,
        "/*__ENGINE_JS__*/": engine_js,
        "__SKIN__": html.escape(theme.name), "__ENGINE__": html.escape(theme.engine), "__TITLE__": title,
    }
    marker = re.compile("|".join(re.escape(k) for k in table))

    def fill(t: str) -> str:  # one pass: inserted text is never scanned for markers again
        return marker.sub(lambda m: table[m.group(0)], t)

    return fill(head) + data_block(model, compress) + theme_block(theme) + fill(tail)
