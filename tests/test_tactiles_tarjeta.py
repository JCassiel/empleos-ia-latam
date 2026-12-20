"""Táctiles >=44px en tarjeta/footer sin mover el layout (loop 20 dic 13:27)."""
from pathlib import Path

CSS = (Path(__file__).resolve().parent.parent / "src/styles/main.css").read_text(encoding="utf-8")


def test_plataforma_tarjeta_44px_sin_empujar():
    assert ".card-platform-link { min-height: 44px; margin-block: -2px; }" in CSS


def test_titulo_tarjeta_area_expandida():
    assert ".card-title a::after" in CSS
    assert "inset: -12px 0" in CSS


def test_como_verificamos_44px():
    assert ".como-verificamos-link a {" in CSS
    bloque = CSS.split(".como-verificamos-link a {", 1)[1].split("}", 1)[0]
    assert "min-height: 44px" in bloque
    assert "margin-block: -11px" in bloque


def test_footer_nav_44px():
    bloque = CSS.split(".footer-nav a {", 1)[1].split("}", 1)[0]
    assert "min-height: 44px" in bloque


def test_foco_visible_en_tactiles_expandidos():
    assert ".como-verificamos-link a:focus-visible" in CSS
    assert "outline-offset: 3px" in CSS
