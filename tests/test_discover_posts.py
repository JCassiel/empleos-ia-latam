"""Tests para plantillas Discover y linter bloqueante en TrabajaIA."""
from pathlib import Path
import tempfile
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.build as B
import scripts.discover_posts as DP


def test_discover_helpers_empty_for_legacy_post():
    legacy = {"title": "Legacy", "body_html": "<p>Hola</p>"}
    assert B.discover_apply_top_html(legacy, {}) == ""
    assert B.discover_pros_contras_html(legacy) == ""
    assert B.discover_faq_html(legacy) == ""
    assert B.discover_faq_jsonld(legacy) == ""


def test_discover_helpers_render_cta_and_faq():
    item = {
        "platform": "demo",
        "platform_name": "DemoIA",
        "cta_url": "https://example.com/ref",
        "pay_summary": "15-25 USD/h",
        "eligibility": "México y LATAM",
        "pros": ["Paga en USD"],
        "contras": ["Volumen variable"],
        "faq": [{"q": "¿Acepta México?", "a": "Sí."}],
    }
    cta = B.discover_apply_top_html(item, {})
    assert "DemoIA" in cta and "15-25 USD/h" in cta and "Enlace de referido" in cta
    pc = B.discover_pros_contras_html(item)
    assert "Paga en USD" in pc and "Volumen variable" in pc
    fq = B.discover_faq_html(item)
    assert "¿Acepta México?" in fq
    assert '"@type": "FAQPage"' in B.discover_faq_jsonld(item)


def test_linter_blocks_incomplete_draft():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "bad.md"
        p.write_text(
            "---\nslug: bad\npay_verified: 2020-01-01\nimage: null\n---\n"
            "Texto corto sin enlace ni aviso.\n",
            encoding="utf-8",
        )
        errs = DP.lint_post(p, today="2026-12-29")
        assert any("pay_verified" in e for e in errs)
        assert any("imagen grande" in e for e in errs)
        assert any("enlace de referido" in e for e in errs)
        assert any("aviso de referido" in e for e in errs)
        assert any("pros y contras" in e for e in errs)
        assert any("FAQ" in e for e in errs)
