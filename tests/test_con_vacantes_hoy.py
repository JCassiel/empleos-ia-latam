"""Hub /plataformas/con-vacantes-hoy/ (loop 20 dic 2026): solo
plataformas con vacantes abiertas con referido verificado, orden
conteo + última verificación, filas a la ficha interna con UTM,
nunca directo al referido; fila final en el bloque de alternativas."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build as B  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = [
    {"id": "mercor", "name": "Mercor", "focus": "Evaluación generalista",
     "referral_url": "https://mercor.example/?via=ref"},
    {"id": "anyoneai", "name": "AnyoneAI", "focus": "Finanzas",
     "referral_url": "https://anyone.example/?via=ref"},
    {"id": "terac", "name": "Terac", "focus": "Anotación",
     "referral_url": None},
    {"id": "prolific", "name": "Prolific", "focus": "Estudios",
     "referral_url": "https://prolific.example/?via=ref"},
]
BY_ID = {p["id"]: p for p in PLATFORMS}
ROLES = [
    {"id": "m1", "platform_id": "mercor", "type": "Generalista",
     "last_verified": "2026-12-18", "referral_url": None},
    {"id": "a1", "platform_id": "anyoneai", "type": "Finanzas",
     "last_verified": "2026-12-19", "referral_url": None},
    {"id": "a2", "platform_id": "anyoneai", "type": "Finanzas",
     "last_verified": "2026-12-20", "referral_url": None},
    {"id": "t1", "platform_id": "terac", "type": "Generalista",
     "last_verified": "2026-12-20", "referral_url": None},
]


def test_solo_con_referido_y_orden_conteo():
    rows = B.con_vacantes_hoy_rows(PLATFORMS, ROLES, BY_ID)
    assert [r["id"] for r in rows] == ["anyoneai", "mercor"]
    assert rows[0]["referral_count"] == 2
    assert rows[0]["last_verified"] == "2026-12-20"


def test_filas_enlace_interno_utm_sin_referido_directo():
    html = B.con_vacantes_hoy_rows_html(
        B.con_vacantes_hoy_rows(PLATFORMS, ROLES, BY_ID))
    assert "/plataformas/anyoneai/?utm_source=con-vacantes-hoy" in html
    assert "2 vacantes con referido" in html
    assert "via=ref" not in html
    assert "Terac" not in html and "Prolific" not in html


def test_alternativas_fila_final_al_hub():
    html = B.platform_alternatives_html(
        PLATFORMS[0], PLATFORMS, ROLES, BY_ID)
    assert "/plataformas/con-vacantes-hoy/" in html
    assert "Ver todas las plataformas con vacantes hoy" in html


def test_template_honesto_y_fila_56px():
    tpl = (ROOT / "src/templates/con-vacantes-hoy.html").read_text(
        encoding="utf-8")
    assert "min-height:56px" in tpl
    assert "no garantiza admisión ni tareas" in tpl
    assert "{{{ rows_html }}}" in tpl
