"""Diccionario de puestos equivalentes /diccionario-puestos-ia/
(loop 20 dic 2026 ronda 23:12, idea Astra 6.3 Light 22:42).

Puesto tradicional -> título EN usado en ofertas IA; entrada solo
con vacantes abiertas con referido verificado cuyo título coincide;
nunca promete equivalencia, selección, elegibilidad ni pago.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/diccionario-puestos-ia.html").read_text()
TE = (ROOT / "src/templates/traducir-experiencia-a-ia.html").read_text()


def test_pagina_registrada_y_sitemap():
    assert 'pages["diccionario-puestos-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/diccionario-puestos-ia/")' in BUILD
    assert "noindex, follow" in BUILD  # sin entradas no indexa


def test_solo_referido_y_coincidencia_real():
    assert "_dp_entries" in BUILD
    assert "has_referral(r, platform_by_id.get" in BUILD
    assert "if not _dp_roles:" in BUILD  # puesto sin vacantes no sale
    assert "utm_source=diccionario-puestos" in BUILD
    assert "garantiza selección, horas ni pagos" in TPL
    assert "Ninguna plataforma legítima te pide dinero por WhatsApp" in TPL
    assert "fetch(" not in TPL and "localStorage" not in TPL


def test_buscador_tactiles_y_enlazado():
    assert 'id="dp-q"' in TPL and "data-search" in TPL
    assert "min-height:52px" in TPL  # buscador
    assert "min-height:44px" in TPL  # filas de vacante
    assert ".dp-card[hidden]" in TPL  # hidden gana a display propio
    assert 'href="/diccionario-puestos-ia/"' in TE
    assert 'href="/descubre/' in TPL
