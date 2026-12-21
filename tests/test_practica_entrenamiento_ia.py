"""Práctica /practica-entrenamiento-ia/ (loop 20 dic 2026 ronda 19:57).

5 ejercicios originales locales; nunca reproduce evaluaciones privadas
ni promete contratación; CTA a vacantes internas, sin referido directo.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/practica-entrenamiento-ia.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["practica-entrenamiento-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/practica-entrenamiento-ia/")' in BUILD


def test_cinco_ejercicios_locales_sin_red():
    assert TPL.count("skill:'") == 5
    assert "fetch(" not in TPL
    assert "localStorage" not in TPL
    assert "min-height:56px" in TPL  # opciones táctiles
    assert "prefers-reduced-motion" in TPL


def test_honestidad_sin_promesas():
    assert "No son preguntas de ninguna plataforma" in TPL
    assert "no predicen si te contratarán" in TPL
    assert 'href="/practica-entrenamiento-ia/"' in HOME
    assert "Haz match con vacantes" in TPL
