"""ItemList de destacados en home ES/EN (loop 28 dic 2026).

La home declara solo los destacados visibles, enlazando a la ficha
interna: nunca JobPosting ni paga en schema (la paga vive en la
ficha con su fecha de revisión).
"""
import json
from pathlib import Path

import build as B

ROOT = Path(__file__).resolve().parents[1]

ROLE = {"id": "rol-x", "title": "Rol X", "platform": "Mercor"}


def _parse(html):
    return json.loads(
        html.removeprefix('<script type="application/ld+json">')
        .removesuffix("</script>"))


def test_home_itemlist_es_solo_fichas_internas():
    data = _parse(B.home_roles_jsonld([ROLE], "trabajaia.com"))
    assert data["@type"] == "ItemList"
    assert data["numberOfItems"] == 1
    item = data["itemListElement"][0]
    assert item["url"] == "https://trabajaia.com/empleos/rol-x/"
    assert "JobPosting" not in json.dumps(data)
    assert "Cassiel" not in json.dumps(data)


def test_home_itemlist_en_y_vacio():
    data = _parse(B.home_roles_jsonld([ROLE], "trabajaia.com", "en"))
    assert data["itemListElement"][0]["url"] == \
        "https://trabajaia.com/en/jobs/rol-x/"
    assert B.home_roles_jsonld([], "trabajaia.com") == ""


def test_home_featured_exige_referido_y_frescura():
    platform = {"id": "mercor",
                "referral_url": "https://example.com/?ref=prueba"}
    fresh = dict(ROLE, platform_id="mercor", pay="$40–60/hora",
                 last_verified="2026-12-27")
    stale = dict(fresh, id="rol-viejo", last_verified="2026-11-25")
    out = B.home_featured_roles([fresh, stale], {"mercor": platform})
    assert [r["id"] for r in out] == ["rol-x"]


def test_plantilla_home_incluye_itemlist():
    tpl = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
    assert "{{{ home_roles_jsonld_html }}}" in tpl
