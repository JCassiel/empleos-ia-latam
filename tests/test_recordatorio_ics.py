"""Recordatorio .ics postular en escritorio (loop 20 dic 2026).

Solo Mi Mesa + estado Guardada + referido verificado (partner); el
evento enlaza a la ficha con UTM, nunca al referido directo.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_ics_solo_referido_y_enlace_a_ficha():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "data-mesa-ics" in home
    assert "job.partner && rec.status === 'Guardada'" in home
    assert "if (!job || !job.partner) return;" in home
    assert "utm_source=recordatorio-ics" in home
    assert "trabajaia.com/empleos/' + job.id" in home
    assert "BEGIN:VCALENDAR" in home and "TRIGGER:-PT15M" in home
    assert "Recordarme postular" in home
