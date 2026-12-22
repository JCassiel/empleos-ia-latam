"""Mini-tarjeta real del hero (loop 20 dic 2026): mejor pagada por
punto medio publicado, solo referido verificado, a ficha interna."""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def role(rid, pay, ref="https://x.example/?via=cassiel"):
    return {"id": rid, "title": f"Rol {rid}", "platform_id": "plat",
            "pay": pay, "first_seen": "2026-12-19",
            "last_verified": "2026-12-19", "referral_url": ref}

PLAT = {"plat": {"name": "Plat", "referral_url": None}}

def test_elige_punto_medio_solo_referido():
    roles = [role("a", "$10–$30/hora"), role("b", "$40–$60/hora"),
             role("sin-ref", "$999/hora", ref=None),
             role("sin-rango", None)]
    out = B.hero_top_role_html(roles, PLAT)
    assert "/empleos/b/?utm_source=home" in out
    assert "MAYOR TARIFA PUBLICADA" in out and "$40–$60/hora" in out
    assert "via=cassiel" not in out  # nunca directo al referido

def test_sin_candidata_vacio():
    assert B.hero_top_role_html([role("x", "$9/hora", ref=None)], PLAT) == ""

def test_home_sin_paga_inventada(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "AI Trainer · Remoto" not in home
    assert '<a class="hero-match-btn" href="/empleos/">Explorar vacantes</a>' in home
    assert '<a class="mini-card" href="/empleos/' not in home
    assert "MAYOR TARIFA PUBLICADA" not in home
