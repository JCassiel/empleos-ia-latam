"""Widget /embed/ + /incrustar/ (loop 20 dic 2026): solo vacantes
con referido verificado y rango completo, una por plataforma,
enlaces a la ficha interna y excepción de framing solo en /embed/."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

BY_ID = {p: {"id": p} for p in ("mercor", "anyoneai", "terac")}


def _role(rid, pid, pay, ref="https://x.example/?via=cassiel"):
    return {"id": rid, "platform_id": pid, "platform": pid.title(),
            "title": f"Rol {rid}", "pay": pay, "referral_url": ref,
            "last_verified": "2026-12-20"}


def test_embed_solo_referido_rango_completo_una_por_plataforma():
    roles = [
        _role("a", "mercor", "$80–100 USD/hora"),
        _role("b", "mercor", "$90–110 USD/hora"),   # misma plataforma
        _role("c", "anyoneai", "Hasta $200 USD/hora"),  # solo tope: fuera
        _role("d", "terac", "$50–60 USD/hora", ref=None),  # sin referido
        _role("e", "anyoneai", "$40–50 USD/hora"),
    ]
    out = B.embed_roles(roles, BY_ID)
    assert [r["id"] for r in out] == ["b", "e"]


def test_embed_html_noindex_y_enlaza_a_ficha_no_al_referido():
    roles = [_role("a", "mercor", "$80–100 USD/hora")]
    page = B.build_embed_html(roles, "20 de diciembre de 2026",
                              "trabajaia.com")
    assert 'content="noindex, follow"' in page
    assert "/empleos/a/?utm_source=embed" in page
    assert "via=cassiel" not in page
    assert "no garantiza horas ni elegibilidad" in page
    assert "prefers-color-scheme:dark" in page
    vacio = B.build_embed_html([], "20 de diciembre de 2026",
                               "trabajaia.com")
    assert "Hoy no hay vacantes" in vacio


def test_excepcion_framing_solo_embed():
    headers = B.build_headers()
    assert "X-Frame-Options: DENY" in headers
    assert "/embed/*" in headers
    assert "frame-ancestors *" in headers
    worker = (ROOT / "src/worker/_worker.js").read_text()
    assert 'path.startsWith("/embed/")' in worker
    assert 'headers.delete("X-Frame-Options")' in worker


def test_incrustar_template_codigo_copiable_y_honesto():
    tpl = (ROOT / "src/templates/incrustar.html").read_text()
    assert 'src="/embed/"' in tpl
    assert "embed-code" in tpl and "Copiar código" in tpl
    assert "nunca enlaza directo a la plataforma" in tpl
    assert "no garantiza horas" in tpl
    datos = (ROOT / "src/templates/datos-abiertos.html").read_text()
    assert "/incrustar/?utm_source=datos-abiertos" in datos


def test_incrustar_compartir_tactil_44px():
    tpl = (ROOT / "src/templates/incrustar.html").read_text()
    assert "embed-share" in tpl and "min-height:44px" in tpl
    assert "border-radius:var(--radius)" in tpl
    assert "999px" not in tpl.split("embed-share")[1].split("</style>")[0]


def test_embed_tema_forzable_y_selector_incrustar():
    page = B.build_embed_html([], "20 de diciembre de 2026",
                              "trabajaia.com")
    assert 'get("theme")' in page
    assert 't==="light"||t==="dark"' in page
    assert 'html[data-theme="dark"] body' in page
    assert 'html[data-theme="light"] body' in page
    tpl = (ROOT / "src/templates/incrustar.html").read_text()
    for th in ("auto", "light", "dark"):
        assert f'data-embed-theme="{th}"' in tpl
    assert "aria-pressed" in tpl and "?theme=" in tpl
    assert ".embed-theme button{min-height:44px" in tpl
