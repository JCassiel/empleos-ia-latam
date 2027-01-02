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
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
BASE = "https://trabajaia.com"


def hoy_mexico():
    """Hoy en America/Mexico_City, no en UTC de la VM: sin esto, desde
    las 18:00 CST el script ya cree que es manana y silencia la alerta
    de una vacante nueva de hoy (visto 31 dic 2026 19:54 CST, rc=3)."""
    return datetime.now(ZoneInfo("America/Mexico_City")).date()


def pay_top(pay):
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", pay or "")]
    return max(nums) if nums else None


def _plat_refs(platforms=None):
    return {p["id"]: p.get("referral_url") for p in (platforms or []) if p.get("id")}


def _has_referral(role, plat_refs=None):
    return bool(role.get("referral_url") or (plat_refs and plat_refs.get(role.get("platform_id"))))


def qualifying(roles, today=None, platforms=None):
    today = (today or hoy_mexico()).isoformat()
    refs = _plat_refs(platforms)
    out = [r for r in roles
           if r.get("status") == "open"
           and r.get("mexico_eligible")
           and _has_referral(r, refs)
           and r.get("first_seen") == today
           and r.get("last_verified") == today]
    out.sort(key=lambda r: (-(pay_top(r.get("pay")) or 0), r["id"]))
    return out


def _nuevas_7d(roles, today, platforms=None):
    lo = (today - timedelta(days=6)).isoformat()
    hi = today.isoformat()
    refs = _plat_refs(platforms)
    return [r for r in roles
            if r.get("status") == "open"
            and r.get("mexico_eligible")
            and _has_referral(r, refs)
            and lo <= (r.get("first_seen") or "") <= hi]


def pulso_semanal(roles, today=None, platforms=None):
    """Pulso 7 dias para el canal (loop 31 dic 2026 11:53,
    competencia aitrainers.jobs/es/hiring en vivo hoy: «18
    plataformas publicaron 105 vacantes nuevas en 7 dias»).
    Solo abiertas, elegibles MX, con referido y first_seen real
    dentro de los ultimos 7 dias (hoy incluido); devuelve
    (plataformas, vacantes) y el aviso lo nombra solo con
    >=2 plataformas, nunca una sola disfrazada de tendencia."""
    today = today or hoy_mexico()
    new = _nuevas_7d(roles, today, platforms)
    return len({r.get("platform") for r in new if r.get("platform")}), len(new)


def plataforma_que_mas_agrego(roles, today=None, platforms=None):
    """Plataforma que mas vacantes nuevas sumo en 7 dias (loop
    31 dic 2026 15:53, idea ronda 11:53; competencia
    aitrainers.jobs/es/hiring nombra de donde vino la mayoria).
    Solo n>=3 sin empate, mismas reglas del pulso; si no
    califica devuelve None y el aviso lo omite honesto."""
    today = today or hoy_mexico()
    counts = {}
    for r in _nuevas_7d(roles, today, platforms):
        if r.get("platform"):
            counts[r["platform"]] = counts.get(r["platform"], 0) + 1
    if not counts:
        return None
    top = max(counts.values())
    winners = [p for p, n in counts.items() if n == top]
    if top < 3 or len(winners) != 1:
        return None
    return winners[0], top


def segunda_plataforma_que_mas_agrego(roles, today=None, platforms=None):
    """Segunda plataforma que mas agrego en 7 dias (loop 1 ene
    2027 13:53 CST, idea ronda 09:53; competencia aitrainers.jobs
    /es/hiring en vivo hoy nombra su top 3: Turing 26, Weekday 17,
    micro1 13). Solo n>=3, sin empate en el primer ni en el
    segundo lugar y mismas reglas del pulso; si no califica
    devuelve None y el aviso lo omite honesto."""
    today = today or hoy_mexico()
    counts = {}
    for r in _nuevas_7d(roles, today, platforms):
        if r.get("platform"):
            counts[r["platform"]] = counts.get(r["platform"], 0) + 1
    niveles = sorted(set(counts.values()), reverse=True)
    if len(niveles) < 2 or niveles[1] < 3:
        return None
    for nivel in niveles[:2]:
        if sum(1 for n in counts.values() if n == nivel) != 1:
            return None
    segunda = next(p for p, n in counts.items() if n == niveles[1])
    return segunda, niveles[1]


def mejor_pagada_nueva_7d(roles, today=None, excluir_id=None, platforms=None):
    """Mejor pagada entre las nuevas de 7 dias (loop 31 dic 2026
    17:53): gancho de conversion del canal, solo paga publicada
    parseable, distinta a la vacante de hoy y sin empate en el
    tope; si no califica devuelve None y se omite honesto."""
    today = today or hoy_mexico()
    cand = [(pay_top(r.get("pay")), r) for r in _nuevas_7d(roles, today, platforms)
            if r.get("id") != excluir_id and pay_top(r.get("pay"))]
    if not cand:
        return None
    top = max(c[0] for c in cand)
    winners = [r for pay, r in cand if pay == top]
    return winners[0] if len(winners) == 1 else None


def nuevas_50_mas_7d(roles, today=None, platforms=None):
    """Cuantas nuevas de 7 dias pagan US$50+/h (loop 1 ene 2027
    03:53, idea 31 dic 17:53): gancho de paga alta del canal,
    solo paga publicada parseable y mismas reglas del pulso;
    el aviso lo nombra solo si son >=2."""
    today = today or hoy_mexico()
    return sum(1 for r in _nuevas_7d(roles, today, platforms)
               if (pay_top(r.get("pay")) or 0) >= 50)


def cerradas_7d(roles, today=None):
    """Vacantes cerradas en 7 dias segun closed_on registrado
    (loop 1 ene 2027 05:53, idea 31 dic 23:53; competencia
    aitrainers.jobs/es/hiring «941 cerradas»): urgencia honesta
    para postular pronto, solo cierres con fecha registrada en
    ventana, nunca inferidos de ausencias en el pipeline."""
    today = today or hoy_mexico()
    lo = (today - timedelta(days=6)).isoformat()
    hi = today.isoformat()
    return sum(1 for r in roles if r.get("status") == "closed"
               and lo <= (r.get("closed_on") or "") <= hi)


def plataforma_cerrada_mas_reciente(roles, today=None):
    """Plataforma de la vacante cerrada mas reciente en 7 dias
    (loop 1 ene 2027 07:53 CST, idea ronda 05:53): urgencia
    concreta con nombre, solo closed_on registrado en ventana y
    sin empate de plataformas en la fecha mas reciente; si no
    califica devuelve None y se omite honesto."""
    today = today or hoy_mexico()
    lo = (today - timedelta(days=6)).isoformat()
    hi = today.isoformat()
    cerradas = [r for r in roles if r.get("status") == "closed"
                and lo <= (r.get("closed_on") or "") <= hi
                and r.get("platform")]
    if not cerradas:
        return None
    fecha = max(r["closed_on"] for r in cerradas)
    plats = {r["platform"] for r in cerradas if r["closed_on"] == fecha}
    return plats.pop() if len(plats) == 1 else None


def fecha_cerrada_mas_reciente(roles, today=None):
    """Fecha de la vacante cerrada mas reciente en 7 dias (loop
    1 ene 2027 09:53 CST, idea ronda 07:53): urgencia con dia
    concreto, solo closed_on registrado en ventana; si no hay
    devuelve None y se omite honesto."""
    today = today or hoy_mexico()
    lo = (today - timedelta(days=6)).isoformat()
    hi = today.isoformat()
    fechas = [r["closed_on"] for r in roles
              if r.get("status") == "closed"
              and lo <= (r.get("closed_on") or "") <= hi]
    return max(fechas) if fechas else None


def build_alert(roles, today=None, canal="whatsapp", platforms=None):
    today = today or hoy_mexico()
    new = qualifying(roles, today, platforms)
    if not new:
        return None
    r = new[0]
    utm = f"utm_source={canal}&utm_medium=alerta&utm_campaign=nueva-hoy"
    total_open = sum(1 for x in roles if x.get("status") == "open")
    plat, n_semana = pulso_semanal(roles, today, platforms)
    top = plataforma_que_mas_agrego(roles, today, platforms)
    segunda = segunda_plataforma_que_mas_agrego(roles, today, platforms)
    segunda_txt = (f"; la segunda: {segunda[0]} ({segunda[1]})"
                   if segunda else "")
    top_txt = (f"; la que más agregó: {top[0]} ({top[1]}){segunda_txt}"
               if top else "")
    n_cerr = cerradas_7d(roles, today)
    plat_cerr = plataforma_cerrada_mas_reciente(roles, today)
    fecha_cerr = fecha_cerrada_mas_reciente(roles, today)
    detalle_cerr = ", ".join(x for x in [
        f"en {plat_cerr}" if plat_cerr else "",
        f"el {fecha_cerr}" if fecha_cerr else ""] if x)
    pulso = ([f"Pulso semanal: {plat} plataformas agregaron {n_semana} "
              f"vacantes nuevas en 7 días{top_txt}: {BASE}/pulso/?{utm}"]
             if plat >= 2 else
             [f"La que más agregó en 7 días: {top[0]} ({top[1]} vacantes "
              f"nuevas){segunda_txt}: {BASE}/pulso/?{utm}"] if top else [])
    lines = [
        f"🆕 Nueva vacante de IA hoy: {r['title']}",
        f"{r.get('pay') or 'Paga en la ficha'} · {r['platform']} · remoto, elegible desde México",
        "",
        f"Dificultad: {r.get('difficulty') or 'sin marcar'} · verificada hoy {today.isoformat()} en TrabajaIA.",
        f"Postúlate desde la ficha (enlace de referido): {BASE}/empleos/{r['id']}/?{utm}",
        "",
        # Las demas nuevas de hoy tambien convierten (loop 31 dic
        # 23:53): antes solo se anunciaba la primera y el resto se
        # perdia; se listan hasta 2 mas, ya ordenadas por paga.
        *([f"➕ {len(new) - 1} vacante(s) nueva(s) más hoy:"] +
          [f"• {x['title']} ({x.get('pay') or 'paga en la ficha'} · "
           f"{x['platform']}): {BASE}/empleos/{x['id']}/?{utm}"
           for x in new[1:3]] if len(new) > 1 else []),
        f"Hay {total_open} vacantes IA abiertas hoy: {BASE}/empleos/?{utm}",
        *([f"💰 La mejor pagada nueva en 7 días: {mejor['title']} "
           f"({mejor.get('pay')} · {mejor['platform']}): "
           f"{BASE}/empleos/{mejor['id']}/?{utm}"]
          if (mejor := mejor_pagada_nueva_7d(roles, today, r["id"], platforms)) else []),
        *([f"🔥 {n50} vacantes nuevas de US$50+/h en 7 días."]
          if (n50 := nuevas_50_mas_7d(roles, today, platforms)) >= 2 else []),
        *pulso,
        *([f"⏳ {n_cerr} vacante(s) cerraron en 7 días"
           + (f" (la más reciente, {detalle_cerr})" if detalle_cerr else "")
           + ": las buenas no duran, postúlate pronto."]
          if n_cerr >= 2 else []),
        "⚠️ Nunca pagues por conseguir un trabajo; postúlate solo desde la ficha oficial.",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canal", default="whatsapp",
                    choices=["whatsapp", "telegram"])
    args = ap.parse_args()
    roles = json.loads((REPO / "data/roles.json").read_text(encoding="utf-8"))
    platforms_path = REPO / "data/platforms.json"
    platforms = json.loads(platforms_path.read_text(encoding="utf-8")) if platforms_path.exists() else []
    alert = build_alert(roles, canal=args.canal, platforms=platforms)
    if alert is None:
        sys.exit(3)
    print(alert)


if __name__ == "__main__":
    main()
