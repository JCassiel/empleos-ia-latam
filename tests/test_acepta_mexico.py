"""Acepta México /acepta-mexico/ (loop 20 dic 2026): estado solo
desde mexico_eligible registrado; sin dato = sin confirmar, nunca
«no acepta»; conteo solo con referido verificado."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

PLATS = [
    {"id": "mercor", "name": "Mercor", "mexico_eligible": True},
    {"id": "anyoneai", "name": "AnyoneAI", "mexico_eligible": True},
    {"id": "dataannotation", "name": "DataAnnotation",
     "mexico_eligible": "unverified"},
]
BY_ID = {p["id"]: p for p in PLATS}


def _role(rid, pid, ref="https://x.example/?via=cassiel",
          fecha="2026-12-20"):
    return {"id": rid, "platform_id": pid, "referral_url": ref,
            "last_verified": fecha}


def test_estado_solo_registrado_y_conteo_referido():
    roles = [_role("a", "mercor"), _role("b", "anyoneai", ref=None),
             _role("c", "dataannotation", fecha="2026-12-19")]
    acepta, sin = B.acepta_mexico_rows(PLATS, roles, BY_ID)
    assert [r["id"] for r in acepta] == ["mercor", "anyoneai"]
    assert [r["id"] for r in sin] == ["dataannotation"]
    assert acepta[0]["referral_count"] == 1
    assert acepta[1]["referral_count"] == 0  # sin referido no cuenta
    assert acepta[0]["last_verified"] == "2026-12-20"


def test_html_honesto_sin_inventar_rechazo():
    acepta, sin = B.acepta_mexico_rows(PLATS, [_role("a", "mercor")], BY_ID)
    html_acepta = B.acepta_mexico_rows_html(acepta, "✓ Acepta México")
    html_sin = B.acepta_mexico_rows_html(sin, "Disponibilidad sin confirmar")
    assert "✓ Acepta México" in html_acepta
    assert "Ver 1 vacante con referido" in html_acepta
    assert 'class="mx-cta mx-cta--vacio">Sin vacantes' in html_acepta
    assert "Disponibilidad sin confirmar" in html_sin
    assert "No acepta" not in html_sin
    assert "utm_source=acepta-mexico" in html_acepta
    tpl = (ROOT / "src/templates/acepta-mexico.html").read_text()
    assert "no garantiza proyectos activos" in tpl
    assert tpl.index("Compártela:") > tpl.index("sin_confirmar_rows_html")
