"""Enlazado interno /mejor-pagadas/ -> swipe (loop 21 dic ronda 03:57).

El top convierte a referido; quien no encaja en el ranking debe caer
en el mazo /descubre/ o el diagnóstico, no salir del sitio. Mismo
patrón landing-actions (44px) que las landings por chip.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_mejor_pagadas_enlaza_descubre_y_diagnostico():
    html = (ROOT / "src/templates/mejor-pagadas.html").read_text(encoding="utf-8")
    assert 'href="/descubre/?utm_source=mejor-pagadas&utm_medium=interno"' in html
    assert "Haz match con vacantes" in html
    assert 'href="/diagnostico/?utm_source=mejor-pagadas&utm_medium=interno"' in html
    # Tras el ranking y los chips: no empuja la primera vacante del fold.
    assert html.index("pay_threshold_chips") < html.index("/descubre/")


def test_mejor_pagadas_enlaza_contratando_hoy():
    html = (ROOT / "src/templates/mejor-pagadas.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=mejor-pagadas&utm_medium=interno"' in html
    assert "Qué plataformas contratan hoy" in html
    assert html.index("pay_threshold_chips") < html.index("/contratando/")
