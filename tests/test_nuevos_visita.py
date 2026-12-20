"""Nuevos desde tu última visita (loop 20 dic 2026): local-first.

Solo vacantes IA con referido verificado (partner), primera visita
oculta la línea, comparativa conservada en sessionStorage y tope de
30 días para no anunciar backlog como nuevo.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_linea_oculta_y_logica_en_home():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert 'id="nuevos-visita" hidden' in home
    assert "trabajaia:visto-v1" in home
    assert "trabajaia:nuevos-sesion" in home
    assert "JOBS.filter(j => j.partner)" in home  # solo referido verificado
    assert "nuevas desde tu última visita" in home
    assert "30*864e5" in home  # tope 30 días
    assert "state.quick.nuevosVisita" in home
