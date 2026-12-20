"""Táctiles >=44px home/descubre (loop 20 dic ronda 17:42).

AntiGravity 390 en vivo ronda 17:27: .plat-btn 17.5px, FAQ 32px,
footer 21px, solape 2px Ver ficha/Aplicar, placeholder recortado.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
DESCUBRE = (ROOT / "src/templates/descubre.html").read_text(encoding="utf-8")
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")


def test_plat_btn_area_expandida_44px():
    assert ".plat-btn{position:relative" in INDEX
    assert ".plat-btn::after{content:\"\";position:absolute;inset:-13px 0}" in INDEX
    assert ".plat-btn:focus-visible" in INDEX


def test_faq_summary_44px():
    bloque = INDEX.split("details.faq-item summary{", 1)[1].split("}", 1)[0]
    assert "min-height:44px" in bloque
    assert "min-height:32px" not in bloque


def test_placeholder_buscador_no_se_recorta():
    assert 'placeholder="Busca: español, código, voz…"' in INDEX
    assert "voz, Mercor…" not in INDEX


def test_descubre_sin_solape_ver_ficha_aplicar():
    bloque = DESCUBRE.split(".detail-link{", 1)[1].split("}", 1)[0]
    assert "min-height:44px" in bloque
    assert "margin:-8px 0 -6px" in bloque


def test_footer_enlaces_en_linea_44px():
    assert ".site-footer p a::after" in CSS
    assert "inset: -11px 0" in CSS
    assert ".site-footer p a:focus-visible" in CSS
