"""Compartir táctil 44px en /mejor-pagadas/ y /pulso/ (loop 21 dic 2026).

La fila «Compartir» era texto section-meta con enlaces de ~20px: en móvil
390px se fallaba el toque justo en la acción de distribución. Ahora usa
.share-line (min-height 44px ya auditado en ficha).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_compartir_44px_en_mejor_pagadas_y_pulso():
    for tpl in ("mejor-pagadas.html", "pulso.html"):
        html = (ROOT / "src/templates" / tpl).read_text(encoding="utf-8")
        assert '<p class="share-line"><span>Compartir:</span>' in html, tpl
        assert '<p class="section-meta">Compartir:' not in html, tpl
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".share-line a" in css and "min-height: 44px" in css
