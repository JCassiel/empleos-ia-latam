"""¿Contratando realmente? /contratando/ (loop 21 dic 2026): actividad
por plataforma solo con referido verificado y fechas reales; enlaces
internos con UTM, nunca referido directo ni cierres inventados."""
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
    {"id": "m1", "platform_id": "mercor", "title": "Rol m1",
     "first_seen": "2026-12-20", "last_verified": "2026-12-20",
     "referral_url": None},
    {"id": "m2", "platform_id": "mercor", "title": "Rol m2",
     "first_seen": "2026-12-01", "last_verified": "2026-12-19",
     "referral_url": None},
    {"id": "t1", "platform_id": "terac", "title": "Rol t1",
     "first_seen": "2026-12-20", "last_verified": "2026-12-20",
     "referral_url": None},
]


def test_solo_referido_y_actividad_real():
    data = B.contratando_data(ROLES, BY_ID)
    assert data["total"] == 2  # t1 sin referido queda fuera
    assert data["active_platforms"] == 1
    row = data["rows"][0]
    assert row["id"] == "mercor" and row["total"] == 2
    assert row["new_7d"] == 1
    assert row["latest_first"] == "2026-12-20"
    assert row["newest"]["id"] == "m1"


def test_filas_enlazan_interno_con_utm_sin_cierres():
    rows = B.contratando_data(ROLES, BY_ID)["rows"]
    rows = rows + [dict(rows[0], id="otra", name="Otra", new_7d=0)]
    html = B.contratando_rows_html(rows)
    assert 'href="/plataformas/mercor/?utm_source=contratando' in html
    assert 'href="/empleos/m1/?utm_source=contratando' in html
    assert "mercor.example" not in html
    assert "cerr" not in html.lower()


def test_captacion_email_y_enlace_home():
    tpl = (Path(__file__).resolve().parents[1]
           / "src/templates/contratando.html").read_text(encoding="utf-8")
    assert "buttondown.com/api/emails/embed-subscribe/trabajaia" in tpl
    assert "trabajaia-contratando-es" in tpl
    index = (Path(__file__).resolve().parents[1]
             / "src/templates/index.html").read_text(encoding="utf-8")
    assert '/contratando/?utm_source=home&utm_medium=footer' in index



def test_faq_jsonld_cifras_vivas_sin_garantias():
    import json as _json
    data = B.contratando_data(ROLES, BY_ID)
    html = B.contratando_faq_jsonld(data)
    payload = _json.loads(html.split(">", 1)[1].rsplit("<", 1)[0])
    assert payload["@type"] == "FAQPage"
    text = payload["mainEntity"][0]["acceptedAnswer"]["text"]
    assert "2 vacantes activas" in text and "Mercor" in html
    assert "garantía de contratación" in text
    tpl = (Path(__file__).resolve().parents[1]
           / "src/templates/contratando.html").read_text(encoding="utf-8")
    assert "Respuesta rápida" in tpl


def test_enlaces_internos_novedades_y_con_vacantes_hoy():
    root = Path(__file__).resolve().parents[1]
    novedades = (root / "src/templates/novedades.html").read_text(
        encoding="utf-8")
    hoy = (root / "src/templates/con-vacantes-hoy.html").read_text(
        encoding="utf-8")
    assert "/contratando/?utm_source=novedades&utm_medium=interno" in novedades
    assert "/contratando/?utm_source=con-vacantes-hoy" in hoy


def test_sin_activo_fuera_de_seccion_y_chevron_summary():
    root = Path(__file__).resolve().parents[1]
    build = (root / "scripts/build.py").read_text(encoding="utf-8")
    bloque = build.split('canonical_path="/contratando/"', 1)[1][:400]
    assert 'active_nav=""' in bloque
    tpl = (root / "src/templates/contratando.html").read_text(
        encoding="utf-8")
    assert "summary::after" in tpl
    assert "details[open] summary::after" in tpl


def test_contratando_total_nuevas_semana():
    ROOT = Path(__file__).resolve().parents[1]
    tpl = (ROOT / "src/templates/contratando.html").read_text(encoding="utf-8")
    assert "{{ new_week_count }} vacantes vistas por primera vez" in tpl
    build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    assert '"new_week": sum(r["new_7d"] for r in rows)' in build


def test_contratando_separa_sin_nuevas_pero_abiertas():
    rows = B.contratando_data(ROLES, BY_ID)["rows"]
    rows = rows + [dict(rows[0], id="otra", name="Otra", new_7d=0)]
    html = B.contratando_rows_html(rows)
    assert "Con aperturas vistas en los últimos 7 días" in html
    assert "Sin vacantes nuevas esta semana, pero siguen abiertas" in html
