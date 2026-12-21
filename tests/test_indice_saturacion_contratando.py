"""Loop 21 dic 2026 ronda 09:12: /indice-ia/ y /saturacion/ enlazan a
/contratando/ para convertir lectura orgánica (datos citables) en clic
a vacante con referido."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_indice_ia_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "indice-ia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=indice-ia' in html
    assert 'href="/mejor-pagadas/"' in html


def test_saturacion_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "saturacion.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=saturacion' in html
    assert 'href="/mejor-pagadas/"' in html
