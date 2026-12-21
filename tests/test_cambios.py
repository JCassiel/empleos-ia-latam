"""Bitácora /cambios/ (loop 20 dic 2026): aperturas día a día solo
con fechas reales, solo roles con referido verificado, sin cierres."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build as B  # noqa: E402

BY_ID = {
    "mercor": {"id": "mercor", "name": "Mercor",
               "referral_url": "https://mercor.example/?via=ref"},
    "terac": {"id": "terac", "name": "Terac", "referral_url": None},
}
ROLES = [
    {"id": "m1", "platform_id": "mercor", "first_seen": "2026-12-19",
     "last_verified": "2026-12-20", "referral_url": None},
    {"id": "m2", "platform_id": "mercor", "first_seen": "2026-12-19",
     "last_verified": "2026-12-10", "referral_url": None},
    {"id": "m3", "platform_id": "mercor", "first_seen": "2026-12-01",
     "last_verified": "2026-12-19", "referral_url": None},
    {"id": "t1", "platform_id": "terac", "first_seen": "2026-12-20",
     "last_verified": "2026-12-20", "referral_url": None},
]


def test_solo_referido_y_dias_reales():
    data = B.cambios_data(ROLES, BY_ID)
    assert data["total"] == 3
    assert data["days"] == [("2026-12-19", 2), ("2026-12-01", 1)]
    assert data["new_7d"] == 2
    assert data["verified_7d"] == 2


def test_filas_enlazan_interno_sin_cierres():
    html = B.cambios_rows_html([("2026-12-19", 2)])
    assert 'href="/novedades/?utm_source=cambios' in html
    assert "+2" in html
    assert "cerr" not in html.lower()


def test_movimientos_json_solo_referido_sin_cierres():
    import json
    roles = [dict(r, title=f"Rol {r['id']}", platform="Mercor",
                  pay="$20/hora") for r in ROLES]
    payload = json.loads(B.movimientos_json(
        B.cambios_data(roles, BY_ID), "trabajaia.com", "2026-12-20"))
    assert payload["total_activas_con_referido"] == 3
    assert payload["aperturas_por_dia"][0] == {
        "fecha": "2026-12-19", "vistas_por_primera_vez": 2}
    ids = [r["id"] for r in payload["roles_recientes"]]
    assert ids == ["m2", "m1", "m3"]  # t1 sin referido queda fuera
    assert all("utm_source=movimientos" in r["url"]
               for r in payload["roles_recientes"])
    assert "No contamos cierres" in payload["aviso"]

def test_recientes_enlazan_ficha_interna_con_utm():
    roles = [dict(r, title=f"Rol {r['id']}", platform="Mercor",
                  pay="$20/hora") for r in ROLES]
    html = B.cambios_recent_html(B.cambios_data(roles, BY_ID)["roles"])
    assert 'href="/empleos/m2/?utm_source=cambios&utm_medium=recien-vista"' in html
    assert "t1" not in html  # sin referido queda fuera
    assert "mercor.example" not in html  # nunca referido directo
