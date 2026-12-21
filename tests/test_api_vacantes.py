"""API JSON pública /api/vacantes.json (loop 20 dic 2026): solo
vacantes con referido verificado, enlaces a la ficha interna con UTM
(nunca al referido), atribución CC BY y CORS solo en /api/."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build as B  # noqa: E402

ROLES = [
    {"id": "a", "title": "Rol A", "platform": "Plat", "platform_id": "p",
     "type": "Generalista", "pay": "$20–$40/hora", "difficulty": "baja",
     "location": "Remoto", "mexico_eligible": True,
     "first_seen": "2026-12-19", "last_verified": "2026-12-20",
     "referral_url": "https://plat.example/?via=ref"},
    {"id": "b", "title": "Rol B sin referido", "platform": "Otra",
     "platform_id": "q", "type": "Generalista", "pay": "$50/hora",
     "difficulty": "media", "location": "Remoto",
     "mexico_eligible": True, "first_seen": "2026-12-19",
     "last_verified": "2026-12-20", "referral_url": None},
    {"id": "c", "title": "Rol C hasta", "platform": "Plat",
     "platform_id": "p", "type": "Especialista", "pay": "Hasta $30/hora",
     "difficulty": "alta", "location": "Remoto",
     "mexico_eligible": False, "first_seen": "2026-12-18",
     "last_verified": "2026-12-20", "referral_url": None},
]
BY_ID = {"p": {"referral_url": "https://plat.example/?via=ref"},
         "q": {"referral_url": None}}


def test_api_solo_referido_y_enlaza_a_ficha():
    data = json.loads(B.api_vacantes_json(
        ROLES, BY_ID, "trabajaia.com", "2026-12-20"))
    assert data["total"] == 2
    assert data["version_esquema"] == "1.0"
    assert data["licencia"] == "CC BY 4.0"
    assert "TrabajaIA" in data["atribucion_obligatoria"]
    ids = {v["id"] for v in data["vacantes"]}
    assert ids == {"a", "c"}  # b sin referido queda fuera
    for v in data["vacantes"]:
        assert v["url"].startswith(
            f"https://trabajaia.com/empleos/{v['id']}/?utm_source=api")
        assert "via=ref" not in v["url"]
    a = next(v for v in data["vacantes"] if v["id"] == "a")
    assert (a["paga_min_usd_hora"], a["paga_max_usd_hora"]) == (20.0, 40.0)
    c = next(v for v in data["vacantes"] if v["id"] == "c")
    assert c["paga_min_usd_hora"] is None
    assert c["paga_max_usd_hora"] == 30.0


def test_cors_solo_api_en_headers_y_worker():
    headers = B.build_headers()
    assert "/api/*" in headers
    assert "Access-Control-Allow-Origin: *" in headers
    assert headers.index("/api/*") < headers.index(
        "Access-Control-Allow-Origin")
    worker = (Path(__file__).resolve().parents[1]
              / "src" / "worker" / "_worker.js").read_text(encoding="utf-8")
    assert 'path.startsWith("/api/")' in worker
    assert "Access-Control-Allow-Origin" in worker


def test_datos_abiertos_enlaza_api_y_compartir_44px():
    tpl = (Path(__file__).resolve().parents[1] / "src" / "templates"
           / "datos-abiertos.html").read_text(encoding="utf-8")
    assert 'href="/api/vacantes.json"' in tpl
    assert "datos-share" in tpl and "min-height:44px" in tpl
    # Distribución (21 dic): movimientos/cambios enlazados + copiar
    # cita y fórmula Sheets, sin enlaces directos al referido.
    assert 'href="/data/movimientos.json"' in tpl
    assert 'href="/cambios/?utm_source=datos-abiertos' in tpl
    assert "copiar-cita-datos" in tpl and "copiar-sheets-datos" in tpl
    assert "IMPORTDATA" in tpl and "pulso/vacantes.csv" in tpl
    assert "via=" not in tpl
