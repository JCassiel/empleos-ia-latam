"""Consignas /instrucciones-entrenamiento-ia-ingles/ (loop 20 dic 2026
ronda 20:42).

8 consignas originales en inglés con traducción contextual y entrega;
nunca reproduce evaluaciones privadas ni promete contratación.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/instrucciones-entrenamiento-ia-ingles.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["instrucciones-entrenamiento-ia-ingles/index.html"]' in BUILD
    assert 'sitemap_paths.append("/instrucciones-entrenamiento-ia-ingles/")' in BUILD


def test_ocho_consignas_con_entrega():
    assert TPL.count('class="ii-card" id=') == 8
    assert TPL.count("Qué se entrega") >= 8
    assert TPL.count("Error típico") >= 8
    assert TPL.count("<details") == 8
    assert "min-height:48px" in TPL  # summary táctil
    assert "min-height:50px" in TPL  # CTA táctiles
    assert "min-height:44px" in TPL  # índice táctil
    assert "fetch(" not in TPL


def test_honestidad_y_enlazado_interno():
    assert "no son preguntas de ninguna plataforma" in TPL
    assert "no garantiza selección" in TPL
    assert 'href="/practica-entrenamiento-ia/"' in TPL
    assert 'href="/ejemplos-tareas-entrenamiento-ia/"' in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/instrucciones-entrenamiento-ia-ingles/"' in HOME
