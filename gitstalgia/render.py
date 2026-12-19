"""Render the single-file HTML: template + inlined CSS/JS + embedded JSON model."""
from __future__ import annotations

import html
import json
from pathlib import Path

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


def render_html(model: dict) -> str:
    page = (TEMPLATE_DIR / "index.html").read_text(encoding="utf-8")
    css = (TEMPLATE_DIR / "app.css").read_text(encoding="utf-8")
    js = (TEMPLATE_DIR / "app.js").read_text(encoding="utf-8")
    meta = model.get("meta", {})
    title = html.escape(f"{meta.get('name', 'repo')} {meta.get('year', '')}".strip())
    return (
        page.replace("__TITLE__", title)
        .replace("/*__CSS__*/", css)
        .replace("/*__JS__*/", js)
        .replace("__DATA__", embed_json(model))
    )
