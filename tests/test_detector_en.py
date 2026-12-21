"""Detector EN /en/scam-detector/ (loop 20 dic 2026 ronda 19:42).

El botón EN desde /detector-estafas/ mandaba a la home EN y perdía la
página. La versión EN usa las mismas reglas locales traducidas (más
patrones check/gift-card), hreflang recíproco y nunca declara estafa
ni legitimidad.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/en/scam-detector.html").read_text()
EN_HOME = (ROOT / "src/templates/en/index.html").read_text()


def test_pagina_en_registrada_con_hreflang_reciproco():
    assert 'pages["en/scam-detector/index.html"]' in BUILD
    assert 'sitemap_paths.append("/en/scam-detector/")' in BUILD
    assert BUILD.count('hreflang_html("/detector-estafas/", "/en/scam-detector/"') == 2
    assert 'lang_switch_url="/en/scam-detector/"' in BUILD
    assert 'lang_switch_url="/detector-estafas/"' in BUILD


def test_reglas_locales_sin_red_ni_storage():
    assert "fetch(" not in TPL
    assert "localStorage" not in TPL
    for patron in ("gift card", "deposit (the|this|a) check", "wire transfer",
                   "verification code", "bit\\.ly", "telegram|whatsapp"):
        assert patron in TPL, patron


def test_no_declara_estafa_ni_legitimidad():
    assert "does not prove it is a scam or that it is legitimate" in TPL
    assert "does not guarantee it is legitimate" in TPL
    assert "min-height:44px" in TPL  # compartir/enlaces táctiles


def test_enlace_interno_desde_home_en_sin_referido_directo():
    assert 'href="/en/scam-detector/"' in EN_HOME
    assert "Explore AI job openings" in TPL
