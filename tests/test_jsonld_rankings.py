"""ItemList JSON-LD en /mejor-pagadas/ y landings por umbral (21 dic)."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build  # noqa: E402


def test_roles_collection_jsonld_solo_fichas_internas():
    roles = [{"id": "a-1", "title": "Experto en español", "platform": "X"},
             {"id": "b-2", "title": "Evaluador", "platform": "Y"}]
    block = build.roles_collection_jsonld(
        roles, "trabajaia.com", "Ranking", "/mejor-pagadas/", "Desc")
    data = json.loads(block.split(">", 1)[1].rsplit("<", 1)[0])
    assert data["@type"] == "CollectionPage"
    items = data["mainEntity"]["itemListElement"]
    assert [i["position"] for i in items] == [1, 2]
    assert items[0]["url"] == "https://trabajaia.com/empleos/a-1/"
    assert "JobPosting" not in block and "baseSalary" not in block


def test_rankings_usan_el_helper():
    src = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert src.count("roles_collection_jsonld(") >= 3  # def + 2 usos


def test_pay_median_midpoint_muestra_minima():
    roles = [{"platform_id": "x", "pay": f"${i}–${i + 10}/hora",
              "referral_url": "https://example.com/?ref=x"} for i in range(10, 110, 10)]
    med, n = build.pay_median_midpoint(roles, {"x": {}})
    assert n == 10 and med == 60
    assert build.pay_median_midpoint(roles[:5], {"x": {}}) == (None, 5)
