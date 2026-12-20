"""Bloque bajo CTA «Más vacantes para ti en <país>» (loop 20 dic 2026):
solo vivas elegibles del mismo país con referido, máx. 3, bajo Aplicar."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

PLATS = {
    "a": {"eligible_countries": ["MX"], "referral_url": "https://x.example/?ref=cassiel"},
    "b": {"eligible_countries": ["MX"], "referral_url": None},
    "c": {"eligible_countries": ["CO"], "referral_url": "https://y.example/?ref=cassiel"},
}
def role(rid, plat, pay, loc="Remoto"):
    return {"id": rid, "platform_id": plat, "platform": plat.upper(),
            "title": f"Rol {rid}", "pay": pay, "location": loc,
            "first_seen": "2026-12-19", "referral_url": None}

def test_solo_mismo_pais_con_referido_y_max3():
    base = role("base", "a", "$10 USD/hora")
    roles = [base, role("r1", "a", "$30 USD/hora"), role("r2", "a", "$20 USD/hora"),
             role("r3", "a", "$15 USD/hora"), role("r4", "a", "$12 USD/hora"),
             role("sinref", "b", "$99 USD/hora"),
             role("colombia", "c", "$99 USD/hora", "Remoto · Colombia")]
    html = B.country_roles_html(base, roles, PLATS)
    assert "Más vacantes para ti en México" in html
    assert html.count("cta-more-row") == 3
    assert "Rol r1" in html and "Rol r4" not in html
    assert "sinref" not in html and "colombia" not in html
    assert "utm_medium=bloque-pais" in html

def test_sin_candidatas_se_oculta():
    base = role("base", "a", "$10 USD/hora")
    assert B.country_roles_html(base, [base], PLATS) == ""

def test_bloque_bajo_cta_en_plantillas():
    for tpl in ("src/templates/empleo.html", "src/templates/en/empleo.html"):
        s = (ROOT / tpl).read_text(encoding="utf-8")
        assert s.index("{{{ country_roles_html }}}") > s.index("Cómo aplicar") if "Cómo" in s else True
        assert "{{{ country_roles_html }}}" in s
