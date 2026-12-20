"""«Antes de postular» en ficha (loop 20 dic 2026, idea Astra 6.3):
solo condiciones explícitas registradas; horas solo si constan (3/77),
sin inferir flexibilidad ni rellenar lo no publicado."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

ROLE = {
    "id": "x", "title": "T", "platform": "Mercor", "platform_id": "mercor",
    "type": "Generalista", "location": "Remoto", "difficulty": "media",
    "pay": "$40/hora", "hours_per_week": None, "last_verified": "2026-12-19",
    "summary": "s", "status": "open", "mexico_eligible": True,
}


def test_sin_horas_no_infiere_flexibilidad():
    html = build.antes_de_postular_html(ROLE)
    assert "Antes de postular, revisa esto" in html
    assert "Dificultad estimada en TrabajaIA" in html
    assert "Horas semanales <strong>no publicadas</strong>" in html
    assert "no asumimos horario flexible" in html
    assert "h/semana</strong>" not in html


def test_con_horas_y_paga_publicadas():
    role = dict(ROLE, hours_per_week=25)
    html = build.antes_de_postular_html(role)
    assert "<strong>25 h/semana</strong>" in html
    assert "Paga publicada" in html
    assert "19 de diciembre de 2026" in html


def test_sin_paga_se_dice_no_publicada():
    html = build.antes_de_postular_html(dict(ROLE, pay=None))
    assert "Paga <strong>no publicada</strong>" in html


def test_en():
    html = build.antes_de_postular_html(ROLE, lang="en")
    assert "Before you apply, check this" in html
    assert "not published" in html
    assert "don't assume a flexible schedule" in html


def test_plantillas_lo_incluyen_antes_del_boton():
    for tpl in ("src/templates/empleo.html", "src/templates/en/empleo.html"):
        text = (ROOT / tpl).read_text(encoding="utf-8")
        assert text.index("antes_postular_html") < text.index('class="btn btn--accent" href="{{ apply_url }}"', text.index("antes_postular_html"))


def test_checklist_local_marcable_sin_bloquear():
    html = build.antes_de_postular_html(ROLE)
    assert 'data-req-role="x"' in html
    assert html.count('type="checkbox"') == 5
    assert "Se guarda solo en este navegador" in html
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert "trabajaia:requisitos:" in js
    assert "confirma elegibilidad y paga final" in js
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".antes-postular-item" in css and "min-height: 44px" in css
