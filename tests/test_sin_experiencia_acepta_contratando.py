"""Loop 21 dic 2026 ronda 08:42: /sin-experiencia/ y /acepta-mexico/
enlazan a /contratando/ para convertir lectura orgánica en clic a
vacante con referido (patrón aitrainers.jobs sin-experiencia México)."""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "templates"


def test_sin_experiencia_enlaza_contratando():
    html = (TEMPLATES / "sin-experiencia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=sin-experiencia' in html


def test_acepta_mexico_enlaza_contratando_y_mejor_pagadas():
    html = (TEMPLATES / "acepta-mexico.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=acepta-mexico' in html
    assert 'href="/mejor-pagadas/"' in html


def test_sin_experiencia_nuevas_semana_honesto():
    build = (TEMPLATES.parents[1] / "scripts" / "build.py").read_text(encoding="utf-8")
    assert "vistos por primera vez en nuestro " in build
    assert "sin_exp_new_week" in build


def test_sin_experiencia_combo_espanol():
    html = (TEMPLATES / "sin-experiencia.html").read_text(encoding="utf-8")
    build = (TEMPLATES.parents[1] / "scripts" / "build.py").read_text(encoding="utf-8")
    assert "{{{ spanish_combo_html }}}" in html
    assert "sin_exp_spanish" in build
    assert "/en-espanol/?utm_source=sin-experiencia" in build
