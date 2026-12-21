"""Loop 21 dic 2026 ronda 09:42: /academia/ y /practica-entrenamiento-ia/
enlazan a /contratando/ para convertir lectura orgánica en clic a vacante
con referido."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_academia_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "academia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=academia' in html
    assert 'href="/mejor-pagadas/"' in html


def test_practica_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "practica-entrenamiento-ia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=practica' in html
    assert 'href="/mejor-pagadas/"' in html
