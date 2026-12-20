"""Buscador por CV local (/busca-con-tu-cv/, loop 20 dic 2026).

Privacidad: la plantilla no usa fetch/storage; solo vacantes abiertas con
referido verificado; sin % de encaje."""

import json
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_cv_solo_referido_verificado():
    roles = [r for r in _load("roles.json") if r.get("status") == "open"]
    platforms = {p["id"]: p for p in _load("platforms.json")}
    data = B.cv_roles_data(roles, platforms, _load("glossary.json"))
    expected = sum(1 for r in roles if B.has_referral(r, platforms.get(r["platform_id"])))
    assert len(data) == expected > 0
    assert all(d["href"].startswith("/empleos/") and "utm_source=busca-cv" in d["href"]
               for d in data)
    assert all(d["keywords"] for d in data)


def test_cv_plantilla_sin_envio_ni_storage():
    tpl = (REPO / "src" / "templates" / "busca-cv.html").read_text(encoding="utf-8")
    for forbidden in ("fetch(", "localStorage", "sessionStorage", "XMLHttpRequest",
                      "sendBeacon"):
        assert forbidden not in tpl
    assert "no se envía ni se guarda" in tpl
    assert "referido verificado" in tpl
    assert "% de compatibilidad" not in tpl and "% de encaje" not in tpl
