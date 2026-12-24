"""Táctiles >=44px en header home y resto de páginas (loop 20 dic 16:27)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")


def test_home_header_botones_44px():
    assert ".site-header .icon-btn,.site-header .btn{min-height:44px;min-width:44px}" in HOME
    assert ".site-header .btn.sm{min-height:44px}" in HOME


def test_home_logo_y_capsula_44px():
    assert ".logo{display:inline-flex;align-items:center;min-height:44px" in HOME
    assert "min-height:44px;min-width:44px;padding:0 10px" in HOME
    assert "min-height:38px;min-width:38px" not in HOME


def test_home_trust_y_seg_44px():
    assert "min-height:44px;margin-block:-4px" in HOME
    assert ".seg a,.seg button,.seg .seg-on{display:inline-flex;align-items:center;justify-content:center;min-height:44px" in HOME


def test_main_css_capsula_seg_nav_44px():
    bloque = CSS.split(".lang-capsule {", 1)[1].split("}", 1)[0]
    assert "min-height: 44px" in bloque and "min-width: 44px" in bloque
    assert "min-height:36px" not in CSS
    bloque = CSS.split(".nav-link {", 1)[1].split("}", 1)[0]
    assert "min-height: 44px" in bloque


def test_header_movil_separacion_y_aria_mesa():
    assert ".header-actions{gap:8px}" in HOME
    assert ".header-actions{gap:3px}" not in HOME
    assert 'id="mesa-header-btn" class="btn sm" data-open="mesa" aria-label="Abrir Mi cuenta, vacantes guardadas"' in HOME
