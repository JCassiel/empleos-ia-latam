"""Ahora publica su paga (loop 20 dic 2026): local-first.

Solo vacantes IA con referido verificado vistas antes sin tarifa que
hoy publican paga; sin mapa previo no se anuncia nada (snapshot
silencioso) y nunca se dice que pagan más, solo que ahora publican.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_linea_oculta_y_logica_en_home():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert 'id="ahora-paga" hidden' in home
    assert "trabajaia:ahora-paga-sesion" in home
    assert "prevP.pay[j.id] === false && j.payStatus === 'published'" in home
    assert "ahora publica su paga" in home
    assert "state.quick.ahoraPaga" in home
    assert "pay: payMap" in home  # snapshot para la próxima visita
