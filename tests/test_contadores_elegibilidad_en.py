"""Checklist GPT-6.3 #3 (22 dic): contadores de elegibilidad ES/EN honestos.

«Elegibles desde México» nunca incluye fichas solo EC/CO/AR/PE, y los
destacados EN (leyenda «eligible from Mexico») son solo mexico_eligible.
"""

import json
import re
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent


def test_contadores_elegibilidad_es_en_y_destacados_en_solo_mx(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = json.loads((REPO / "data" / "roles.json").read_text(encoding="utf-8"))
    platforms = json.loads((REPO / "data" / "platforms.json").read_text(encoding="utf-8"))
    active_ids = {
        p["id"] for p in platforms
        if p["status"] == "active" and p.get("mexico_eligible") is not False
    }
    open_roles = [
        r for r in roles
        if r["status"] == "open" and r["platform_id"] in active_ids
        and (r["mexico_eligible"] or str(r.get("location", "")).startswith("Remoto · "))
    ]
    mx = {r["id"] for r in open_roles if r["mexico_eligible"] is True}
    non_mx = {r["id"] for r in open_roles if r["mexico_eligible"] is not True}
    assert non_mx, "sin roles no-MX el test no prueba nada"

    home_es = (out / "index.html").read_text(encoding="utf-8")
    assert f"{len(mx)} de {len(open_roles)} vacantes abiertas" in home_es

    jobs_en = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"(\d+) of (\d+) open roles on this page are listed as eligible from Mexico", jobs_en)
    assert m, "falta contador EN en /en/jobs/"
    en_mx, en_total = int(m.group(1)), int(m.group(2))
    assert en_mx <= len(mx) and en_total <= len(open_roles)
    assert en_total - en_mx <= len(non_mx)

    home_en = (out / "en" / "index.html").read_text(encoding="utf-8")
    featured = home_en.split('id="en-featured"', 1)[1].split("</section>", 1)[0]
    featured_ids = set(re.findall(r'href="/en/jobs/([^/"]+)/"', featured))
    assert featured_ids, "destacados EN vacíos"
    assert featured_ids <= mx, f"destacados EN no elegibles desde México: {featured_ids - mx}"
