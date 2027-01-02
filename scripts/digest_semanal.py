#!/usr/bin/env python3
"""Digest semanal listo para Telegram/WhatsApp/Buttondown (distribución).

Adaptado de la competencia (RobotTraining.jobs, escaneo 19 dic 2026):
correo semanal + canal diario con conteo, mediana de paga y top roles.
Aquí los enlaces van SIEMPRE a la ficha de TrabajaIA con UTM (la ficha
lleva el referido verificado), nunca directo al agregador/plataforma.

Uso: python3 scripts/digest_semanal.py [--canal telegram|whatsapp|email]
"""
import argparse
import json
import re
import statistics
from datetime import timedelta
from pathlib import Path

try:
    from fechas import hoy_mexico
except ImportError:  # importado como scripts.digest_semanal
    from scripts.fechas import hoy_mexico

REPO = Path(__file__).resolve().parent.parent
BASE = "https://trabajaia.com"


def pay_top(pay):
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", pay or "")]
    return max(nums) if nums else None


def build_digest(roles, platforms, today=None, canal="telegram", top_n=5):
    today = today or hoy_mexico()
    active = {p["id"] for p in platforms
              if p.get("status") == "active" and p.get("mexico_eligible") is not False}
    plat_ref = {p["id"]: p.get("referral_url") for p in platforms if p.get("id")}
    open_roles = [r for r in roles if r.get("status") == "open"
                  and r.get("mexico_eligible") and r.get("platform_id") in active
                  and (r.get("referral_url") or plat_ref.get(r.get("platform_id")))]
    with_pay = [(pay_top(r.get("pay")), r) for r in open_roles]
    with_pay = [(p, r) for p, r in with_pay if p]
    with_pay.sort(key=lambda pr: (-pr[0], pr[1]["id"]))
    median = statistics.median([p for p, _ in with_pay]) if with_pay else None
    cutoff = (today - timedelta(days=7)).isoformat()
    new = [r for r in open_roles if (r.get("first_seen") or "") >= cutoff]
    utm = f"utm_source={canal}&utm_medium=digest&utm_campaign=semanal"
    lines = [
        f"TrabajaIA — vacantes de entrenamiento de IA desde México ({today.isoformat()})",
        f"{len(open_roles)} roles abiertos elegibles desde México"
        + (f" · {len(new)} nuevos esta semana" if new else "")
        + (f" · mediana de la paga máxima publicada: US${median:g}/hora" if median else ""),
        "",
        "Las mejor pagadas de hoy:",
    ]
    for pay, r in with_pay[:top_n]:
        lines.append(
            f"• {r['title']} — {r['platform']} — {r.get('pay') or ''} "
            f"(dificultad {r.get('difficulty') or 'sin marcar'})\n"
            f"  {BASE}/empleos/{r['id']}/?{utm}")
    lines += [
        "",
        f"Ranking completo: {BASE}/mejor-pagadas/?{utm}",
        f"Recibe este resumen por correo: {BASE}/novedades/?{utm}",
        "Pagas publicadas por cada plataforma; verifica elegibilidad en la ficha antes de postularte.",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canal", default="telegram",
                    choices=["telegram", "whatsapp", "email"])
    args = ap.parse_args()
    roles = json.loads((REPO / "data/roles.json").read_text(encoding="utf-8"))
    platforms = json.loads((REPO / "data/platforms.json").read_text(encoding="utf-8"))
    print(build_digest(roles, platforms, canal=args.canal))


if __name__ == "__main__":
    main()
