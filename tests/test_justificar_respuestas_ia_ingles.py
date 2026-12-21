"""Justificar /justificar-respuestas-ia-ingles/ (loop 20 dic 2026
ronda 20:57).

21 frases originales por criterio con traducción y copiar local;
nunca reproduce guías de plataformas ni promete contratación.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/justificar-respuestas-ia-ingles.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["justificar-respuestas-ia-ingles/index.html"]' in BUILD
    assert 'sitemap_paths.append("/justificar-respuestas-ia-ingles/")' in BUILD


def test_veintiuna_frases_por_criterio():
    assert TPL.count('data-criterio="') == 21
    for criterio in ("precision", "instrucciones", "completitud",
                     "tono", "formato", "comparacion", "seguridad"):
        assert TPL.count(f'data-criterio="{criterio}"') == 3
    assert TPL.count('class="jr-copy"') == 21
    assert "min-height:48px" in TPL  # copiar táctil
    assert "min-height:50px" in TPL  # CTA táctiles
    assert "min-height:44px" in TPL  # chips táctiles
    assert "aria-live" in TPL
    assert "fetch(" not in TPL


def test_honestidad_y_enlazado_interno():
    assert "no texto de ninguna plataforma" in TPL
    assert "no garantiza selección" in TPL
    assert "material confidencial" in TPL
    assert 'href="/practica-entrenamiento-ia/"' in TPL
    assert 'href="/instrucciones-entrenamiento-ia-ingles/"' in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/justificar-respuestas-ia-ingles/"' in HOME
