"""Autodiscovery RSS (loop 21 dic ronda 03:12): /mejor-pagadas/ anuncia
/top10.xml y cada landing por chip anuncia su feed propio en el head,
para que lectores y bots se suscriban al criterio exacto."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)


def test_autodiscovery_top10_y_landings(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "mejor-pagadas" / "index.html").read_text(encoding="utf-8")
    head = page.split("</head>")[0]
    assert 'type="application/rss+xml"' in head
    assert 'href="https://trabajaia.com/top10.xml"' in head
    for slug in ("desde-15-usd", "desde-30-usd", "desde-50-usd",
                 "desde-100-usd", "en-espanol", "entrada-sencilla"):
        landing = (out / slug / "index.html").read_text(encoding="utf-8")
        lhead = landing.split("</head>")[0]
        assert f'href="https://trabajaia.com/{slug}.xml"' in lhead, slug
