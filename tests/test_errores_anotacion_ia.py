"""Biblioteca /errores-anotacion-ia/ (loop 20 dic 2026 ronda 20:12).

5 errores originales con ejemplo mal/bien; nunca reproduce evaluaciones
privadas ni promete contratación; CTA a práctica y vacantes internas.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/errores-anotacion-ia.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()
PRACTICA = (ROOT / "src/templates/practica-entrenamiento-ia.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["errores-anotacion-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/errores-anotacion-ia/")' in BUILD


def test_cinco_errores_con_ejemplo_mal_bien():
    assert TPL.count('class="ea-card" id=') == 5
    assert TPL.count("ea-bad") >= 5
    assert TPL.count("ea-good") >= 5
    assert "min-height:52px" in TPL  # índice táctil
    assert "min-height:48px" in TPL  # CTA táctiles
    assert "fetch(" not in TPL


def test_honestidad_y_enlazado_interno():
    assert "no son preguntas de ninguna plataforma" in TPL
    assert "no garantiza selección" in TPL
    assert 'href="/practica-entrenamiento-ia/"' in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/errores-anotacion-ia/"' in HOME
    assert "/errores-anotacion-ia/" in PRACTICA
