from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_rss_landing_lleva_pais_declarado():
    build = (ROOT / "scripts/build.py").read_text()
    assert "_rss_country_label" in build
    assert "País declarado:" in build
    assert "Elegible desde México. " in build
    assert "_landing_latam_label(lroles)" in build

def test_rss_plataforma_y_categoria_llevan_pais():
    build = (ROOT / "scripts/build.py").read_text()
    assert "def rss_country_label(role" in build
    assert build.count("rss_country_label(r)") >= 3
    assert "alerta-plataforma" in build
