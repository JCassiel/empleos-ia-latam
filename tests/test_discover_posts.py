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


def test_discover_comparison_html_honest_verb_and_disclosure():
    item = {
        "template": "expansion_comparativo",
        "title": "Comparé postular en A vs B",
        "pay_verified": "2026-12-30",
        "platform_a": {"name": "Plataforma A", "pay_summary": "10-15 USD/h", "pay_verified": "2026-12-30", "cta_url": "https://example.com/a"},
        "platform_b": {"name": "Plataforma B", "pay_summary": "20-30 USD/h", "pay_verified": "2026-12-30", "cta_url": "https://example.com/b"},
        "market_context": {"text": "La demanda de anotadores en español creció.", "source": "Índice TrabajaIA"},
        "comparison_table": [{"feature": "Paga", "a": "10-15 USD/h", "b": "20-30 USD/h"}],
        "big_difference": "El tiempo de evaluación inicial y consistencia de tareas define tu paga real por hora.",
        "verdict_profiles": [
            {"profile": "Principiante", "pick": "Plataforma A", "reason": "entrada más rápida"},
            {"profile": "Con inglés avanzado", "pick": "Plataforma B", "reason": "tarifa más alta"},
        ],
    }
    html_out = B.discover_comparison_html(item, {})
    assert "Comparé lado a lado" in html_out
    assert "Probé lado a lado" not in html_out
    assert "Contexto de mercado" in html_out
    assert "La gran diferencia por tu tiempo" in html_out
    assert "Veredicto por perfil" in html_out
    assert "Enlaces de referido" in html_out
    assert "https://example.com/a" in html_out and "https://example.com/b" in html_out


def test_linter_blocks_comparison_without_today_pay_or_unrecorded_probe():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "cmp_bad.md"
        p.write_text(
            "---\nslug: cmp-bad\ntemplate: expansion_comparativo\ntitle: \"Probé A vs B\"\n"
            "pay_verified: 2026-12-30\nimage: null\n---\n"
            "Probé ambas plataformas.\n",
            encoding="utf-8",
        )
        errs = DP.lint_post(p, today="2026-12-30")
        assert any("probé" in e for e in errs)
        assert any("platform_a" in e for e in errs)
        assert any("platform_b" in e for e in errs)
        assert any("market_context" in e for e in errs)
        assert any("big_difference" in e for e in errs)
        assert any("verdict_profiles" in e for e in errs)
        assert any("comparison_table" in e for e in errs)

