"""Requisitos de equipo /requisitos-equipo-entrenamiento-ia/ (loop
20 dic 2026 ronda 21:27).

Selector local: clasifica solo por tipo de rol publicado (voz/video),
declara desconocido lo no publicado y no promete compatibilidad.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/requisitos-equipo-entrenamiento-ia.html"
       ).read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["requisitos-equipo-entrenamiento-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/requisitos-equipo-entrenamiento-ia/")' \
        in BUILD


def test_selector_local_sin_red():
    for q in ('data-q="equipo"', 'data-q="mic"', 'data-q="cam"',
              'data-q="net"'):
        assert q in TPL
    assert "fetch(" not in TPL
    assert "localStorage" not in TPL
    assert "min-height:52px" in TPL  # opciones y botón táctiles
    assert "min-height:50px" in TPL  # CTA táctiles
    assert "aria-pressed" in TPL and "aria-live" in TPL
    assert "✓ Puedes intentar" in TPL and "✕ Evita por ahora" in TPL
    assert "{{ voice_count }}" in TPL and "{{ video_count }}" in TPL
    assert "{{ total_count }}" in TPL


def test_honestidad_y_enlazado_interno():
    assert "desconocido" in TPL
    assert "manda la ficha oficial" in TPL
    assert "garantiza selección" in TPL
    assert "comisión" in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/en-espanol/"' in TPL
    assert 'href="/entrada-sencilla/"' in TPL
    assert 'href="/requisitos-equipo-entrenamiento-ia/"' in HOME
