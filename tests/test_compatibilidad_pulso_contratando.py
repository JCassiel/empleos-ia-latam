"""Loop 21 dic 2026 ronda 09:27: /compatibilidad/ y /pulso/ enlazan a
/contratando/ para convertir lectura orgánica en clic a vacante con referido."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_compatibilidad_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "compatibilidad.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=compatibilidad' in html
    assert 'href="/mejor-pagadas/"' in html


def test_pulso_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "pulso.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=pulso' in html
    assert 'href="/mejor-pagadas/"' in html
