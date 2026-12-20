"""Bloque «Otras plataformas buscan este perfil» (loop 20 dic 2026):
otra plataforma, mismo tipo declarado, mismo país, referido verificado,
sin rellenar ni repetir el bloque de país; sesgo de referido declarado."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

PLATS = {
    "a": {"eligible_countries": ["MX"], "referral_url": "https://x.example/?ref=cassiel"},
    "b": {"eligible_countries": ["MX"], "referral_url": "https://y.example/?ref=cassiel"},
    "c": {"eligible_countries": ["MX"], "referral_url": None},
    "d": {"eligible_countries": ["CO"], "referral_url": "https://z.example/?ref=cassiel"},
}


def role(rid, plat, pay, rtype="Especialista STEM", loc="Remoto"):
    return {"id": rid, "platform_id": plat, "platform": plat.upper(),
            "title": f"Rol {rid}", "pay": pay, "location": loc,
            "type": rtype, "first_seen": "2026-12-19",
            "last_verified": "2026-12-19", "referral_url": None}


def test_otra_plataforma_mismo_tipo_sin_repetir_pais():
    base = role("base", "a", "$10 USD/hora")
    roles = [base,
             # top 3 del bloque de país (se excluyen aquí)
             role("p1", "b", "$90 USD/hora"), role("p2", "a", "$80 USD/hora"),
             role("p3", "b", "$70 USD/hora"),
             role("cruce", "b", "$60 USD/hora"),
             role("mismaplat", "a", "$59 USD/hora"),
             role("otrotipo", "b", "$58 USD/hora", "Evaluación generalista"),
             role("sinref", "c", "$57 USD/hora"),
             role("colombia", "d", "$56 USD/hora", loc="Remoto · Colombia")]
    html = B.cross_platform_roles_html(base, roles, PLATS)
    assert "Otras plataformas buscan este perfil" in html
    assert "Rol cruce" in html
    for fuera in ("p1", "mismaplat", "otrotipo", "sinref", "colombia"):
        assert f"Rol {fuera}" not in html
    assert "solo se listan" in html and "referido verificado" in html
    assert "utm_medium=otras-plataformas" in html
    assert "calificas" not in html and "%" not in html


def test_sin_candidatas_se_oculta_sin_rellenar():
    base = role("base", "a", "$10 USD/hora")
    assert B.cross_platform_roles_html(base, [base], PLATS) == ""
    assert B.cross_platform_roles_html(
        {**base, "type": None}, [base, role("x", "b", "$9 USD/hora")], PLATS) == ""


def test_bloque_en_plantillas_es_en():
    for tpl in ("src/templates/empleo.html", "src/templates/en/empleo.html"):
        s = (ROOT / tpl).read_text(encoding="utf-8")
        assert "{{{ cross_platform_html }}}" in s
