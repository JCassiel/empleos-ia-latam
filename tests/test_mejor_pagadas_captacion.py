"""Captación tras la #3 en /mejor-pagadas/ (loop 21 dic ronda 01:27)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_correo_tras_tercera_vacante_no_en_cabecera():
    html = (ROOT / "src/templates/mejor-pagadas.html").read_text(encoding="utf-8")
    header, _, rest = html.partition("</section>")
    assert "buttondown" not in header
    assert html.index("top_roles_first_html") < html.index("buttondown") < html.index("top_roles_rest_html")
    assert 'class="capture-inline"' in html

def test_build_parte_top_en_tres_y_resto():
    build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    assert "cards[:3]" in build and "cards[3:]" in build
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".capture-inline" in css
    assert ".page-header--compact .section-meta a" in css

def test_ir_al_1_tactil_44px():
    html = (ROOT / "src/templates/mejor-pagadas.html").read_text(encoding="utf-8")
    assert 'class="jump-link" href="#titulo-mejor-pagadas"' in html
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".page-header--compact .jump-link" in css
    assert "min-height: 44px" in css.split(".page-header--compact .jump-link")[1][:200]

def test_gaps_tarjeta_compacta_min_8px():
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".section--compact .ledger-top { margin-bottom: 0.65rem; }" in css
    assert ".section--compact .ledger-action { margin-top: 0.5rem; }" in css
