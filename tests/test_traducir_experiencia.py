"""Traducir experiencia /traducir-experiencia-a-ia/ (loop 20 dic 2026
ronda 21:57).

Selector local: solo experiencia real, frases en inglés copiables,
nunca inventa experiencia ni promete selección.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/traducir-experiencia-a-ia.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["traducir-experiencia-a-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/traducir-experiencia-a-ia/")' in BUILD


def test_selector_local_sin_red():
    for v in ("cliente", "docencia", "redaccion", "programacion",
              "salud", "finanzas", "ventas", "traduccion", "ninguna"):
        assert f'data-v="{v}"' in TPL
    assert "fetch(" not in TPL
    assert "localStorage" not in TPL
    assert "min-height:52px" in TPL  # opciones y botón táctiles
    assert "min-height:50px" in TPL  # CTA táctiles
    assert "aria-pressed" in TPL and "aria-live" in TPL
    assert "Copiar frase en inglés" in TPL
    assert "{{ total_count }}" in TPL


def test_honestidad_y_enlazado_interno():
    assert "inventar experiencia" in TPL
    assert "no garantiza selección" in TPL
    assert "comisión" in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/en-espanol/"' in TPL
    assert 'href="/entrada-sencilla/"' in TPL
    assert 'href="/cv-ia/"' in TPL
    assert 'href="/traducir-experiencia-a-ia/"' in HOME
