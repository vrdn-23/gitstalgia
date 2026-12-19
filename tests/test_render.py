import base64
import gzip
import json
import re

from gitstalgia.render import render_html

DATA_RE = re.compile(r'<script type="application/octet-stream" id="gitstalgia-data" data-encoding="gzip\+base64">([^<]*)</script>')


def embedded_model(html: str) -> dict:
    m = DATA_RE.search(html)
    assert m, "compressed data block missing"
    return json.loads(gzip.decompress(base64.b64decode(m.group(1))).decode("utf-8"))

EXTERNAL = re.compile(r"<script[^>]+src=|<link[^>]+href=\"?https?:|@import\s+url\(\s*[\"']?https?:|fetch\(", re.I)


def tiny_model(**over):
    m = {"meta": {"name": "Demo", "year": 2026, "generated_at": "2026-12-18", "history_complete": True, "tool_version": "0.1.0"},
         "repo": {"commits": 1, "busiest_day": {"date": "2026-01-01", "commits": 1, "subject": "evil </script><!--   x"}},
         "people": []}
    m.update(over)
    return m


def test_render_compresses_model_by_default():
    model = tiny_model()
    html = render_html(model)
    assert embedded_model(html) == model
    assert "evil </script>" not in html  # the model is not present in plain text
    assert "data-encoding=\"gzip+base64\"" in html


def test_render_compressed_is_much_smaller_for_big_models():
    from gitstalgia.render import data_block
    big = tiny_model(people=[{"name": f"Person {i}", "by_hour": [0] * 24, "by_month": [0] * 12, "types": {"fix": i}} for i in range(500)])
    assert len(data_block(big)) < len(data_block(big, compress=False)) / 4


def test_render_escapes_script_close():
    html = render_html(tiny_model(), compress=False)
    assert "</script><!--" not in html.split('id="gitstalgia-data"')[1].split("</script>")[0]
    m = re.search(r'<script type="application/json" id="gitstalgia-data">(.*?)</script>', html, re.S)
    assert m
    payload = m.group(1)
    assert "<\\/script>" in payload and "\\u2028" in payload
    assert json.loads(payload)["repo"]["busiest_day"]["subject"] == "evil </script><!--   x"


def test_render_inlines_assets_and_has_no_external_loads():
    html = render_html(tiny_model())
    assert not EXTERNAL.search(render_html(tiny_model(), compress=False))
    assert "<title>Demo 2026</title>" in html
    assert "<style>" in html and "<script>" in html
    assert "/*__CSS__*/" not in html and "/*__JS__*/" not in html and "__DATA__" not in html
    assert not EXTERNAL.search(html)


def test_render_escapes_title():
    html = render_html(tiny_model(meta={"name": "<b>x</b>", "year": 2026}))
    assert "<title>&lt;b&gt;x&lt;/b&gt; 2026</title>" in html
