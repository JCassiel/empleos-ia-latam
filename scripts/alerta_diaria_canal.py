#!/usr/bin/env python3
"""Alerta diaria lista para WhatsApp/Telegram: solo vacantes NUEVAS de hoy.

Reglas (formato de canal 29 dic 2026): titular + cifra clave en las
primeras 2 líneas, una vacante por aviso, enlace a la ficha de TrabajaIA
(que lleva el referido verificado) con UTM, y silencio si nada califica.
Califica solo si: abierta, elegible desde México, con enlace de referido,
primera vez vista HOY y reverificada HOY. Nunca se anuncia una vacante
vieja como nueva ni una paga sin fecha de verificación de hoy.

Uso: python3 scripts/alerta_diaria_canal.py [--canal whatsapp|telegram]
Sin vacantes que califiquen: no imprime nada y sale con código 3
(silencio honesto para que el cron no publique relleno).
"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BASE = "https://trabajaia.com"


def pay_top(pay):
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", pay or "")]
    return max(nums) if nums else None


def qualifying(roles, today=None):
    today = (today or date.today()).isoformat()
    out = [r for r in roles
           if r.get("status") == "open"
           and r.get("mexico_eligible")
           and r.get("referral_url")
           and r.get("first_seen") == today
           and r.get("last_verified") == today]
    out.sort(key=lambda r: (-(pay_top(r.get("pay")) or 0), r["id"]))
    return out


def pulso_semanal(roles, today=None):
    """Pulso 7 dias para el canal (loop 31 dic 2026 11:53,
    competencia aitrainers.jobs/es/hiring en vivo hoy: «18
    plataformas publicaron 105 vacantes nuevas en 7 dias»).
    Solo abiertas, elegibles MX, con referido y first_seen real
    dentro de los ultimos 7 dias (hoy incluido); devuelve
    (plataformas, vacantes) y el aviso lo nombra solo con
    >=2 plataformas, nunca una sola disfrazada de tendencia."""
    today = today or date.today()
    lo = (today - timedelta(days=6)).isoformat()
    hi = today.isoformat()
    new = [r for r in roles
           if r.get("status") == "open"
           and r.get("mexico_eligible")
           and r.get("referral_url")
           and lo <= (r.get("first_seen") or "") <= hi]
    return len({r.get("platform") for r in new if r.get("platform")}), len(new)


def build_alert(roles, today=None, canal="whatsapp"):
    today = today or date.today()
    new = qualifying(roles, today)
    if not new:
        return None
    r = new[0]
    utm = f"utm_source={canal}&utm_medium=alerta&utm_campaign=nueva-hoy"
    total_open = sum(1 for x in roles if x.get("status") == "open")
    plat, n_semana = pulso_semanal(roles, today)
    pulso = ([f"Pulso semanal: {plat} plataformas agregaron {n_semana} "
              f"vacantes nuevas en 7 días: {BASE}/pulso/?{utm}"]
             if plat >= 2 else [])
    lines = [
        f"🆕 Nueva vacante de IA hoy: {r['title']}",
        f"{r.get('pay') or 'Paga en la ficha'} · {r['platform']} · remoto, elegible desde México",
        "",
        f"Dificultad: {r.get('difficulty') or 'sin marcar'} · verificada hoy {today.isoformat()} en TrabajaIA.",
        f"Postúlate desde la ficha (enlace de referido): {BASE}/empleos/{r['id']}/?{utm}",
        "",
        f"Hay {total_open} vacantes IA abiertas hoy: {BASE}/empleos/?{utm}",
        *pulso,
        "⚠️ Nunca pagues por conseguir un trabajo; postúlate solo desde la ficha oficial.",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canal", default="whatsapp",
                    choices=["whatsapp", "telegram"])
    args = ap.parse_args()
    roles = json.loads((REPO / "data/roles.json").read_text(encoding="utf-8"))
    alert = build_alert(roles, canal=args.canal)
    if alert is None:
        sys.exit(3)
    print(alert)


if __name__ == "__main__":
    main()
