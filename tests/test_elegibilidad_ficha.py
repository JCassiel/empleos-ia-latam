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
