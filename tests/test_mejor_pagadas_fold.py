"""Aplicar de la 1ª vacante dentro del fold 390×844 (loop 21 dic 02:42).

AntiGravity en vivo: Aplicar y=853 en /mejor-pagadas/. Se recorta aire
de cabecera/sección y compartir expande su área sin empujar layout.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")


def test_fold_mejor_pagadas():
    assert ".page-header--compact { padding-bottom: 0.55rem; }" in CSS
    assert ".section--compact { padding-top: 0.6rem; }" in CSS
    assert ".page-header--compact .share-line a { margin-block: -6px; }" in CSS
    # Los táctiles de compartir siguen siendo 44px.
    assert ".share-line a {\n  display: inline-flex; align-items: center; min-height: 44px;" in CSS
