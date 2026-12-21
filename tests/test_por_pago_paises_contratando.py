"""Loop 21 dic 2026 ronda 08:57: /por-pago/ y /paises/ enlazan a
/contratando/ (patrón aitrainers.jobs pagos por país/método con
respuesta rápida) para convertir lectura orgánica en clic a vacante
con referido."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_por_pago_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "por-pago.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=por-pago' in html
    assert 'href="/mejor-pagadas/"' in html


def test_paises_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "paises.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=paises' in html
    assert 'href="/mejor-pagadas/"' in html
