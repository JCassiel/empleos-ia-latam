"""Umbral Top 10% honesto en /mejor-pagadas/ (loop 20 dic 2026):
percentil 90 del punto medio publicado, solo referido, muestra explícita."""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def role(rid, pay, ref="https://x.example/?via=cassiel"):
    return {"id": rid, "title": rid, "platform_id": "plat", "pay": pay,
            "first_seen": "2026-12-19", "last_verified": "2026-12-19",
            "referral_url": ref}

PLAT = {"plat": {"name": "Plat", "referral_url": None}}

def test_percentil_90_solo_referido():
    roles = [role(f"r{i}", f"${i * 10}–${i * 10}/hora") for i in range(1, 21)]
    roles.append(role("sin-ref", "$999/hora", ref=None))
    threshold, n = B.top_decile_threshold(roles, PLAT)
    assert n == 20
    assert threshold == 180  # rango más cercano: ceil(.9*20)=18º valor

def test_sin_muestra_no_afirma_umbral():
    roles = [role(f"r{i}", "$50/hora") for i in range(5)]
    assert B.top_decile_threshold(roles, PLAT) == (None, 5)

def test_pagina_muestra_umbral_y_muestra(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "mejor-pagadas" / "index.html").read_text(encoding="utf-8")
    assert "Top 10% desde US$" in page
    assert "percentil 90 del punto medio" in page
    assert "roles con paga y referido" in page
    assert "Alerta del top 10% por correo, gratis" in page

def test_rss_top10_solo_referido_sobre_umbral(tmp_path):
    roles = [role(f"r{i}", f"${i * 10}–${i * 10}/hora") for i in range(1, 21)]
    roles.append(role("sin-ref", "$999/hora", ref=None))
    got = [r["id"] for r in B.top_decile_roles(roles, PLAT)]
    assert got == ["r20", "r19"]  # punto medio > 180, empate fuera
    out = tmp_path / "site"
    B.build_site(out)
    feed = (out / "top10.xml").read_text(encoding="utf-8")
    assert "<rss" in feed and "Top 10% mejor pagado" in feed
    assert "utm_source=rss" in feed and "utm_medium=top10" in feed
    assert "top10.xml" not in (out / "sitemap.xml").read_text(encoding="utf-8")
    page = (out / "mejor-pagadas" / "index.html").read_text(encoding="utf-8")
    assert 'href="/top10.xml"' in page

def test_banda_p25_p75_solo_referido_y_muestra():
    roles = [role(f"r{i}", f"${i * 10}–${i * 10}/hora") for i in range(1, 21)]
    roles.append(role("sin-ref", "$999/hora", ref=None))
    assert B.pay_percentile_band(roles, PLAT) == (50, 150, 20)
    assert B.pay_percentile_band(roles[:10], PLAT) == (None, None, 10)

def test_pagina_respuesta_rapida_con_banda_y_corte(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "mejor-pagadas" / "index.html").read_text(encoding="utf-8")
    assert "En corto:" in page and "rango habitual US$" in page
    assert "mitad central" in page and "corte " in page and "n=" in page
