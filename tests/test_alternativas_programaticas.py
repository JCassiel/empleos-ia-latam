"""Alternativas programáticas /alternativas/<plataforma>/ (loop
20 dic 2026 ronda 22:57, Gemini Helio Alto + Astra 6.3 Light).

Solo datos del catálogo, indexable solo con >=3 alternativas, sin
canibalizar las editoriales de Mercor/Outlier, nunca promete pagos.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/alternativas.html").read_text()


def test_patron_existente_sin_canibalizar_editoriales():
    assert '_al_editorial = {"mercor", "outlier"}' in BUILD
    assert 'pages[f"alternativas/{_pid}/index.html"]' in BUILD
    assert "alternativas-a-" not in BUILD


def test_solo_referido_y_umbral_indexacion():
    assert "_ref = [r for r in _ors if has_referral(" in BUILD
    assert "len(_alts) >= 3" in BUILD
    assert "noindex, follow" in BUILD
    assert "Comparte con" in BUILD  # explica cada recomendación


def test_honestidad_y_tactiles():
    assert "no una promesa de pago" in TPL
    assert "podemos recibir una comisión" in TPL
    assert "Ninguna plataforma legítima te pide dinero por WhatsApp" in TPL
    assert "min-height:52px" in TPL
    assert "min-height:44px" in TPL
    assert 'href="/descubre/' in TPL
