"""Interpretador /que-significa-esta-vacante/ (loop 20 dic 2026 ronda
22:12).

Solo palabras clave en el navegador: nunca garantiza elegibilidad ni
legitimidad, el texto no sale del dispositivo.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/que-significa-esta-vacante.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["que-significa-esta-vacante/index.html"]' in BUILD
    assert 'sitemap_paths.append("/que-significa-esta-vacante/")' in BUILD


def test_analisis_local_sin_red():
    assert "fetch(" not in TPL
    assert "localStorage" not in TPL
    assert "min-height:52px" in TPL  # CTA táctiles
    assert "min-height:50px" in TPL  # enlaces táctiles
    assert "aria-live" in TPL
    assert "prefers-reduced-motion" in TPL
    assert "{{ total_count }}" in TPL
    for term in ("up to", "talent pool", "W-8BEN", "independent contractor"):
        assert term in TPL


def test_honestidad_y_enlazado_interno():
    assert "no garantiza elegibilidad ni legitimidad" in TPL
    assert "no lo enviamos ni guardamos" in TPL
    assert "comisión" in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/en-espanol/"' in TPL
    assert 'href="/detector-estafas/"' in TPL
    assert 'href="/que-significa-esta-vacante/"' in HOME
