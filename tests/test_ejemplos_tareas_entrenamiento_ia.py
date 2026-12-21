"""Banco /ejemplos-tareas-entrenamiento-ia/ (loop 20 dic 2026 ronda 20:27).

5 muestras originales consigna/entrega/calidad; nunca reproduce
evaluaciones privadas ni promete contratación; CTA a práctica y
vacantes internas.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/ejemplos-tareas-entrenamiento-ia.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["ejemplos-tareas-entrenamiento-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/ejemplos-tareas-entrenamiento-ia/")' in BUILD


def test_cinco_tareas_con_entrega_y_calidad():
    assert TPL.count('class="et-card" id=') == 5
    assert TPL.count("Qué se entrega") >= 5
    assert TPL.count("Qué mira calidad") >= 5
    assert TPL.count("<details") == 5
    assert "min-height:48px" in TPL  # summary táctil
    assert "min-height:50px" in TPL  # CTA táctiles
    assert "fetch(" not in TPL


def test_honestidad_y_enlazado_interno():
    assert "no son preguntas de ninguna plataforma" in TPL
    assert "no garantiza selección" in TPL
    assert 'href="/practica-entrenamiento-ia/"' in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/ejemplos-tareas-entrenamiento-ia/"' in HOME
