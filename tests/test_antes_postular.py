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


def _similar_pool():
    base = dict(ROLE)
    pool = [base]
    # 3 del bloque país + 3 de otras plataformas (deduplicados) y 2
    # similares reales de otra plataforma, mismo tipo y geografía.
    for i in range(12):
        pool.append(dict(ROLE, id=f"r{i}", title=f"Rol {i}",
                         platform=f"P{i}", platform_id=f"p{i}",
                         pay=f"${90 - i}/hora", referral_url="https://x/?via=y",
                         first_seen="2026-12-19", last_verified="2026-12-20"))
    return pool


def test_similares_ocultas_hasta_completar_checklist():
    pool = _similar_pool()
    plats = {r["platform_id"]: {"eligible_countries": ["MX"]} for r in pool}
    html = build.antes_de_postular_html(ROLE, open_roles=pool, platform_by_id=plats)
    assert "Vacantes con requisitos similares" in html
    assert "data-req-similar hidden" in html
    assert "utm_medium=requisitos-similares" in html
    assert "La similitud no confirma que cumplas los requisitos" in html
    # Dedupe: las top del bloque país/otras plataformas no se repiten.
    assert "/empleos/r0/" not in html and "/empleos/r3/" not in html
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert "data-req-similar" in js and "similar.hidden" in js
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".req-similar[hidden] { display: none; }" in css
    assert ".btn.track-btn { min-height: 44px; }" in css


def test_similares_sin_pool_no_muestra_bloque():
    html = build.antes_de_postular_html(ROLE, open_roles=[ROLE], platform_by_id={})
    assert "data-req-similar" not in html


def test_segunda_postulacion_plan_b_sin_duplicar_similares():
    pool = _similar_pool()
    plats = {r["platform_id"]: {"eligible_countries": ["MX"]} for r in pool}
    planb = build.segunda_postulacion_html(ROLE, pool, plats)
    assert "Deja lista una opción en otra plataforma" in planb
    assert 'data-planb="x" hidden' in planb
    assert planb.count("data-planb-row=") == 3
    assert "utm_medium=segunda-postulacion" in planb
    assert "confirma elegibilidad y disponibilidad de tareas" in planb
    # Ninguna candidata del plan B se repite en requisitos similares.
    similar = build.antes_de_postular_html(ROLE, open_roles=pool, platform_by_id=plats)
    import re
    planb_ids = re.findall(r'data-planb-row="([^"]+)"', planb)
    for rid in planb_ids:
        assert f"/empleos/{rid}/" not in similar
    en = build.segunda_postulacion_html(ROLE, pool, plats, lang="en")
    assert "Line up a backup option on another platform" in en
    assert "/en/jobs/" in en
    # Sin candidatas no hay bloque; JS rota a la primera no postulada.
    assert build.segunda_postulacion_html(ROLE, [ROLE], {}) == ""
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert "data-planb-row" in js and "planb.hidden = !shown" in js
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".planb[hidden] { display: none; }" in css
    for tpl in ("src/templates/empleo.html", "src/templates/en/empleo.html"):
        assert "segunda_postulacion_html" in (ROOT / tpl).read_text(encoding="utf-8")
