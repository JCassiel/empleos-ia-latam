"""Bloque de alternativas en ficha de plataforma (loop 20 dic 2026):
solo plataformas con vacantes abiertas con referido verificado,
enlace a ficha interna con UTM, nunca al referido; Mercor/Outlier
con título diferenciado y puente a su guía manual."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build as B  # noqa: E402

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
     "last_verified": "2026-12-20", "referral_url": None},
    {"id": "a1", "platform_id": "anyoneai", "type": "Finanzas",
     "last_verified": "2026-12-19", "referral_url": None},
    {"id": "a2", "platform_id": "anyoneai", "type": "Finanzas",
     "last_verified": "2026-12-20", "referral_url": None},
    {"id": "t1", "platform_id": "terac", "type": "Generalista",
     "last_verified": "2026-12-20", "referral_url": None},
]


def test_solo_con_referido_y_enlace_interno():
    html = B.platform_alternatives_html(
        PLATFORMS[0], PLATFORMS, ROLES, BY_ID)
    assert "AnyoneAI" in html and "2 vacantes con referido" in html
    assert "Terac" not in html  # sin referido verificado
    assert "Prolific" not in html  # sin vacantes hoy
    assert "/plataformas/anyoneai?utm_source=plataforma" in html
    assert "via=ref" not in html


def test_mercor_titulo_diferenciado_y_puente_manual():
    html = B.platform_alternatives_html(
        PLATFORMS[0], PLATFORMS, ROLES, BY_ID)
    assert "Otras opciones abiertas hoy" in html
    assert 'href="/alternativas/mercor/"' in html


def test_sin_candidatas_bloque_oculto():
    html = B.platform_alternatives_html(
        PLATFORMS[1], PLATFORMS, [ROLES[1]], BY_ID)
    assert html == ""


def test_template_doble_posicion_y_fila_56px():
    tpl = (Path(__file__).resolve().parents[1] / "src" / "templates"
           / "plataforma.html").read_text(encoding="utf-8")
    assert "{{{ alternatives_top_html }}}" in tpl
    assert "{{{ alternatives_html }}}" in tpl
    assert "min-height:56px" in tpl
