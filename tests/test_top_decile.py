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
    assert "top 10% mejor pagado nuevo por correo" in page
