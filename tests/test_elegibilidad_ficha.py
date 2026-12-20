"""Semáforo de elegibilidad por país en ficha (loop 20 dic 2026):
solo desde lo registrado (mexico_eligible / país único en location),
sin prometer aceptación ni rojo alarmista."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

ROLE = {"location": "Remoto", "mexico_eligible": True}


def test_elegible_mexico():
    html = build.eligibility_html(ROLE)
    assert "eligibility-line--ok" in html
    assert "Elegible desde México según lo registrado" in html
    assert "la plataforma confirma al postular" in html


def test_solo_otro_pais():
    html = build.eligibility_html({"location": "Remoto · Ecuador", "mexico_eligible": False})
    assert "eligibility-line--warn" in html
    assert "Solo Ecuador según lo registrado" in html
    assert "si estás en México, esta no es para ti" in html
    assert "/acepta-mexico/" in html


def test_en():
    assert "Mexico-eligible as recorded" in build.eligibility_html(ROLE, lang="en")
    html = build.eligibility_html({"location": "Remoto · Perú", "mexico_eligible": False}, lang="en")
    assert "Only Peru as recorded" in html
    assert "this one isn&#x27;t for you" in html


def test_plantillas_bajo_subtitulo():
    for tpl in ("src/templates/empleo.html", "src/templates/en/empleo.html"):
        text = (ROOT / tpl).read_text(encoding="utf-8")
        assert text.index("page-subtitle") < text.index("eligibility_html")


# Alternativa MX en hero (ronda 08:42): mismo tipo + referido, materia primero.
ALT_ROLE = {"id": "chemistry-expert-ai-trainer-ecuador-anyoneai",
            "location": "Remoto · Ecuador", "mexico_eligible": False,
            "type": "Especialista STEM", "platform_id": "anyoneai"}
CANDS = [
    {"id": "astronomy-expert-anyoneai", "title": "Astronomy Expert",
     "platform": "AnyoneAI", "platform_id": "anyoneai",
     "type": "Especialista STEM", "mexico_eligible": True,
     "pay": "$30–$80/hora", "referral_url": "https://example.com/?via=test",
     "last_verified": "2026-12-20"},
    {"id": "chemistry-expert-anyoneai", "title": "Chemistry Expert",
     "platform": "AnyoneAI", "platform_id": "anyoneai",
     "type": "Especialista STEM", "mexico_eligible": True,
     "pay": "$80–$150/hora", "referral_url": "https://example.com/?via=test",
     "last_verified": "2026-12-20"},
    {"id": "sin-referido-anyoneai", "title": "Sin Referido",
     "platform": "AnyoneAI", "platform_id": "anyoneai",
     "type": "Especialista STEM", "mexico_eligible": True,
     "pay": "$200/hora", "last_verified": "2026-12-20"},
    {"id": "otro-tipo-anyoneai", "title": "Otro Tipo",
     "platform": "AnyoneAI", "platform_id": "anyoneai",
     "type": "Evaluación generalista", "mexico_eligible": True,
     "pay": "$200/hora", "referral_url": "https://example.com/?via=test",
     "last_verified": "2026-12-20"},
]


def test_alternativa_mx_misma_materia_y_referido():
    html = build.eligibility_html(ALT_ROLE, open_roles=CANDS, platform_by_id={})
    assert "Alternativa que admite México, mismo tipo de rol" in html
    assert "/empleos/chemistry-expert-anyoneai/?utm_source=ficha&utm_medium=alternativa-mx" in html
    assert "Sin Referido" not in html and "Otro Tipo" not in html
    assert "también calificas" not in html


def test_alternativa_mx_sin_candidatos_solo_enlace():
    html = build.eligibility_html(ALT_ROLE, open_roles=[], platform_by_id={})
    assert "mx-alternative" not in html
    assert "/acepta-mexico/" in html


def test_alternativa_mx_no_en_ficha_elegible():
    html = build.eligibility_html({**ALT_ROLE, "mexico_eligible": True},
                                  open_roles=CANDS, platform_by_id={})
    assert "mx-alternative" not in html


def test_alternativa_mx_en():
    html = build.eligibility_html(ALT_ROLE, lang="en", open_roles=CANDS,
                                  platform_by_id={})
    assert "Alternative open to applicants in Mexico" in html
    assert "/en/jobs/chemistry-expert-anyoneai/" in html
