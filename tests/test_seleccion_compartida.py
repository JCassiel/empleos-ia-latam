"""Selección compartida /seleccion/?ids= desde Mi Mesa (loop 20 dic
2026): noindex + no-referrer, fuera del sitemap, lee /vacantes.json
(solo referido verificado), avisa cerradas y nunca enlaza al referido
directo; el botón de Mi Mesa comparte máx. 5 con referido."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_seleccion_noindex_noreferrer_fuera_sitemap():
    build = (ROOT / "scripts/build.py").read_text()
    assert 'pages["seleccion/index.html"]' in build
    assert 'canonical_path="/seleccion/"' in build
    assert '<meta name="referrer" content="no-referrer">' in build
    assert 'sitemap_paths.append("/seleccion/")' not in build


def test_seleccion_lee_feed_referido_y_avisa_cerradas():
    tpl = (ROOT / "src/templates/seleccion.html").read_text()
    assert "fetch('/vacantes.json')" in tpl
    assert "slice(0,5)" in tpl
    assert "utm_source=seleccion&utm_medium=compartida" in tpl
    assert "Aviso: " in tpl and "ya no tiene referido verificado" in tpl
    assert "no garantiza horas, ingresos" in tpl
    # Sin ids / todas cerradas: estado vacío honesto con CTA.
    assert "Este enlace no trae vacantes" in tpl
    assert "ya no están abiertas con referido verificado" in tpl
    # El receptor puede guardarlas en su Mi Mesa local.
    assert "trabajaia:mesa" in tpl and "Guardar estas" in tpl


def test_boton_mesa_comparte_solo_referido_max5():
    index = (ROOT / "src/templates/index.html").read_text()
    assert "data-mesa-share" in index
    assert "Compartir selección (" in index
    assert ".partner).map(([id]) => id).slice(0, 5)" in index
    assert "https://trabajaia.com/seleccion/?ids=" in index
    assert "sin tus notas ni estados" in index
    assert "navigator.share" in index
