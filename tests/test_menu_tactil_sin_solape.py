"""Menú móvil sin solape táctil (loop 20 dic ronda 19:27).

AntiGravity 390 en vivo (ronda 18:57): enlaces del panel 46.94px
iniciando cada 30.94px por el margin-block:-8px heredado de la fila
del header; breadcrumb 21.81px, mailto footer 18px visual, EN
39.92px y activo «Empleos» incorrecto en /detector-estafas/.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build.py").read_text(encoding="utf-8")


def test_panel_menu_sin_margen_negativo():
    bloque = CSS.split(".site-nav--menu a.nav-link {", 1)[1].split("}", 1)[0]
    assert "margin-block: 0" in bloque
    assert "min-height: 44px" in bloque


def test_breadcrumb_y_seg_44px():
    bloque = CSS.split("\n.breadcrumb a {", 1)[1].split("}", 1)[0]
    assert "min-height: 44px" in bloque
    assert ".seg a,.seg .seg-on{" in CSS and "height:44px" in CSS


def test_mailto_footer_area_44px():
    assert "inset: -13px 0" in CSS


def test_detector_sin_activo_falso():
    bloque = BUILD.split('canonical_path="/detector-estafas/"', 1)[1][:200]
    assert 'active_nav=""' in bloque
