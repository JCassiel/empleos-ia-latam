"""Haz match /descubre/: mazo swipe solo con referido + botón hero."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_descubre_template_y_hero():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ("ME INTERESA", "PASO", "btn-undo", "trabajaia:mesa",
                   "prefers-reduced-motion", "pointerdown", "Tus matches"):
        assert needle in tpl
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "Haz match con vacantes" in home and "/descubre/" in home
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["descubre/index.html"]' in build
    assert "has_referral" in build.split("Haz match (/descubre/)")[1][:600]
