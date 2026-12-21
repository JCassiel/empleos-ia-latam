"""Loop 21 dic 2026 ronda 10:12: /como-verificamos/ y /alternativas/
enlazan a /contratando/ (patrón aitrainers.jobs: respuesta rápida por
plataforma con aperturas hoy, indexado 21 dic)."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_como_verificamos_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "como-verificamos.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=como-verificamos' in html
    assert 'href="/mejor-pagadas/"' in html


def test_alternativas_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "alternativas.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=alternativas' in html
    assert 'href="/mejor-pagadas/"' in html
