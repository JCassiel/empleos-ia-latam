"""UX Apple v2: un solo Postularme directo, sin doble confirmación."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_ficha_postularme_directo():
    tpl = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    ficha = tpl.split("function openFicha")[1].split("function openHandoff")[0]
    # Enlace directo con la URL de postulación (referido) ya verificada.
    assert 'id="ficha-apply-btn" href="' in ficha
    assert "job.applyUrl" in ficha
    assert "openHandoff(job.id)" not in ficha
    # Aviso de socio visible según job.partner, sin tocar has_referral.
    assert "job.partner" in ficha
    assert "Enlace de socio" in ficha
    # Swipe sigue siendo la acción principal del hero.
    assert "Haz match" in tpl
