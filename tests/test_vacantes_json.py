"""Feed JSON público /vacantes.json (loop 20 dic 2026): solo roles
abiertos con referido verificado, enlace a ficha con UTM, sin URLs
de referido crudas ni entrada en sitemap."""
import importlib.util
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def role(rid, ref="https://x.example/?via=cassiel"):
    return {"id": rid, "title": rid, "platform": "Plat",
            "platform_id": "plat", "pay": "$20/hora",
            "difficulty": "media", "location": "México",
            "mexico_eligible": True, "first_seen": "2026-12-19",
            "last_verified": "2026-12-20", "referral_url": ref}

PLAT = {"plat": {"name": "Plat", "referral_url": None}}

def test_json_solo_referido_y_enlace_a_ficha():
    payload = json.loads(B.build_vacantes_json(
        "trabajaia.com",
        [role("con-ref"), role("sin-ref", ref=None)], PLAT))
    assert payload["count"] == 1
    item = payload["roles"][0]
    assert item["id"] == "con-ref"
    assert item["url"] == ("https://trabajaia.com/empleos/con-ref/"
                           "?utm_source=json&utm_medium=vacantes")
    assert "via=cassiel" not in json.dumps(payload)

def test_build_escribe_vacantes_json_fuera_del_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    payload = json.loads((out / "vacantes.json").read_text(encoding="utf-8"))
    assert payload["count"] == len(payload["roles"]) > 0
    assert all("utm_source=json" in r["url"] for r in payload["roles"])
    assert "vacantes.json" not in (out / "sitemap.xml").read_text(
        encoding="utf-8")
