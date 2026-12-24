import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import guide_roles_html

ROLES = [
    {"id": "a", "title": "Rol A", "platform": "Mercor", "platform_id": "mercor",
     "pay": "$40/hora", "referral_url": "https://x.co/r?ref=1", "summary_en": "Role A", "type_en": "General"},
    {"id": "b", "title": "Rol B", "platform": "TELUS", "platform_id": "telus",
     "pay": "$90/hora", "referral_url": ""},
    {"id": "c", "title": "Rol C", "platform": "Outlier", "platform_id": "outlier",
     "pay": "$50/hora", "referral_url": "https://x.co/r?ref=2", "summary_en": "Role C", "type_en": "General"},
]

def test_solo_referido_y_plataforma_primero():
    out = guide_roles_html({"slug": "guia-mercor", "platform": "mercor"}, ROLES, {})
    assert "Vacantes abiertas con referido" in out
    assert "/empleos/a/?utm_source=trabajaia&amp;utm_medium=internal_guide&amp;utm_campaign=guia_guia-mercor" in out
    assert "Rol B" not in out  # sin referido no entra
    assert out.index("Rol A") < out.index("Rol C")
    assert "/calculadora/?" in out

def test_en_y_vacio():
    out = guide_roles_html({"slug": "g"}, ROLES, {}, "en")
    assert "/en/jobs/" in out and "/en/calculator/?" in out
    assert guide_roles_html({"slug": "g"}, [ROLES[1]], {}) == ""


def test_guia_mexico_prioriza_fichas_citadas_y_exige_elegibilidad():
    roles = [
        dict(ROLES[0], mexico_eligible=True, pay="$100/hora"),
        dict(ROLES[1], mexico_eligible=True),
        dict(ROLES[2], mexico_eligible=True),
        dict(ROLES[2], id="unavailable", title="Rol fuera de México", mexico_eligible=False),
    ]
    post = {
        "slug": "guia-mexico",
        "platform": "mercor",
        "body_html": '<a href="/en/jobs/c/?source=guide">Relevant role</a>',
    }
    out = guide_roles_html(post, roles, {}, "en")
    assert out.index("/en/jobs/c/") < out.index("/en/jobs/a/")
    assert "/en/jobs/b/" not in out
    assert "/en/jobs/unavailable/" not in out
