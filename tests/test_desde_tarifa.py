"""Chips y landings por tarifa mínima publicada (loop 21 dic ronda 02:27,
Astra 6.3): conteo vivo en /mejor-pagadas/, landings /desde-<n>-usd/
con el criterio honesto de /desde-100-usd/ (mínimo del rango, solo
referido verificado) y RSS por umbral."""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)


def test_landings_y_chips_por_tarifa(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "mejor-pagadas" / "index.html").read_text(encoding="utf-8")
    assert "Por tarifa mínima publicada:" in page
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    for umbral in (15, 30, 50):
        slug = f"desde-{umbral}-usd"
        # Chip con conteo vivo (número tras el ·) enlazando a la landing.
        assert f'href="/{slug}/">Desde US${umbral}/h · ' in page
        landing = (out / slug / "index.html").read_text(encoding="utf-8")
        assert f"Vacantes de IA desde US${umbral} por hora" in landing
        assert f"paga mínima publicada de US${umbral}/h o más" in landing
        assert "un rango «hasta» no cuenta" in landing
        assert f"trabajaia-{slug}-es" in landing
        assert f"https://trabajaia.com/{slug}/" not in sitemap
        feed = (out / f"{slug}.xml").read_text(encoding="utf-8")
        assert "<rss" in feed and feed.count("<item>") >= 3
        assert f"utm_medium={slug}" in feed
    # Los chips van tras el ranking: no empujan la primera vacante.
    assert page.index("ledger ledger--standalone") < page.index(
        "Por tarifa mínima publicada:")
