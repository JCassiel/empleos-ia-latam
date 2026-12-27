"""Loop 27 dic 2026: landings por criterio enlazan a /por-pago/.

aitrainers.jobs actualizo su pagina de pagos en Mexico el 27 dic;
la duda de cobro es previa al clic de referido, asi que cada landing
por criterio lleva a metodos de pago con UTM propio por slug.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_landing_chip_enlaza_por_pago_con_utm_por_slug():
    html = (ROOT / "src/templates/landing-chip.html").read_text(encoding="utf-8")
    assert 'href="/por-pago/?utm_source={{ slug }}&amp;utm_medium=landing"' in html
    assert "cómo te pagan" in html
