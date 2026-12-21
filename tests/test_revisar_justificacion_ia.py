"""Revisar justificación /revisar-justificacion-ia/ (loop 20 dic 2026
ronda 21:12).

Editor local por reglas: no envía ni almacena el texto, no simula
calificación oficial ni promete contratación.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/revisar-justificacion-ia.html").read_text()
HOME = (ROOT / "src/templates/index.html").read_text()
JUSTIFICAR = (
    ROOT / "src/templates/justificar-respuestas-ia-ingles.html").read_text()


def test_pagina_registrada_en_sitemap():
    assert 'pages["revisar-justificacion-ia/index.html"]' in BUILD
    assert 'sitemap_paths.append("/revisar-justificacion-ia/")' in BUILD


def test_nueve_reglas_locales_sin_red():
    assert TPL.count("{name:'") == 9
    for senal in ("Veredicto claro", "Criterio nombrado",
                  "Evidencia concreta", "Diferencia decisiva",
                  "adjetivos genéricos", "corchetes",
                  "afirmaciones absolutas", "Oraciones claras",
                  "Extensión razonable"):
        assert senal in TPL
    assert "fetch(" not in TPL
    assert "localStorage" not in TPL
    assert "min-height:52px" in TPL  # botón principal táctil
    assert "min-height:50px" in TPL  # CTA táctiles
    assert "aria-live" in TPL
    assert "✓ Presente" in TPL and "△ Revisar" in TPL  # no solo color


def test_honestidad_y_enlazado_interno():
    assert "sin enviarse a TrabajaIA" in TPL
    assert 'autocomplete="off"' in TPL
    assert "no es calificación oficial" in TPL
    assert "ni garantiza selección" in TPL
    assert "material confidencial" in TPL
    assert 'href="/justificar-respuestas-ia-ingles/"' in TPL
    assert 'href="/practica-entrenamiento-ia/"' in TPL
    assert 'href="/descubre/"' in TPL
    assert 'href="/revisar-justificacion-ia/"' in HOME
    assert 'href="/revisar-justificacion-ia/"' in JUSTIFICAR

def test_movil_390_cta_y_resultado():
    # Ronda 21:42: CTA en fold, resultado visible, ejemplo limpia error.
    assert "@media (max-width:640px)" in TPL
    assert ".rj-btn-primary{flex:1 1 100%}" in TPL
    assert TPL.count("scrollIntoView") == 2
    assert "result.hidden=true;list.innerHTML=''" in TPL
