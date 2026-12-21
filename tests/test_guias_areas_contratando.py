"""Loop 21 dic 2026 ronda 09:57: /guias/ y /areas/ enlazan a
/contratando/ para convertir lectura orgánica en clic a vacante
con referido (patrón aitrainers.jobs: respuesta rápida + aperturas)."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_guias_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "guias.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=guias' in html
    assert 'href="/mejor-pagadas/"' in html


def test_areas_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "areas.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=areas' in html
    assert 'href="/mejor-pagadas/"' in html
