"""Ahora incluye México (loop 20 dic 2026): local-first.

Solo vacantes IA con referido verificado vistas antes no elegibles
desde México que hoy sí lo son; sin mapa previo, snapshot silencioso.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_linea_oculta_y_logica_en_home():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert 'id="ahora-pais" hidden' in home
    assert "trabajaia:ahora-pais-sesion" in home
    assert "prevPais.mx[j.id] === false && j.mexicoEligible" in home
    assert "ahora incluye México" in home
    assert "state.quick.ahoraPais" in home
    assert "mx: mxMap" in home
