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
