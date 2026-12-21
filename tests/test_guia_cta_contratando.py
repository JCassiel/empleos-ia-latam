"""Loop 21 dic 2026: el pie de cada guía enlaza a /contratando/ (quién
contrata hoy) además de /mejor-pagadas/ y /empleos/, para convertir la
lectura orgánica en clic a vacante con referido."""
from pathlib import Path

GUIA = Path(__file__).resolve().parents[1] / "src" / "templates" / "guia.html"


def test_pie_guia_enlaza_contratando_y_mejor_pagadas():
    html = GUIA.read_text(encoding="utf-8")
    assert 'href="/contratando/"' in html
    assert 'href="/mejor-pagadas/"' in html
    assert 'href="/empleos/"' in html
