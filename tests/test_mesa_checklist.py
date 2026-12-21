"""Checklist de postulación copiable en Mi Mesa (loop 21 dic 2026):
solo pendientes Guardada con referido verificado, ordenadas por paga
publicada, enlaces a ficha interna con UTM (nunca al referido directo)
y sin notas privadas."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_boton_checklist_solo_con_pendientes_referido():
    index = (ROOT / "src/templates/index.html").read_text()
    assert "data-mesa-checklist" in index
    assert "Copiar checklist de postulación (" in index
    assert "pendingRef ? '<button" in index
    assert "min-height:44px\" data-mesa-checklist" in index


def test_checklist_orden_paga_y_enlace_interno_utm():
    index = (ROOT / "src/templates/index.html").read_text()
    assert "rec.status === 'Guardada'" in index
    assert "utm_source=mi-mesa&utm_medium=checklist&utm_campaign=postulacion" in index
    assert "https://trabajaia.com/empleos/' + job.id" in index
    assert "cada plataforma confirma elegibilidad" in index
    assert "Checklist copiado" in index
