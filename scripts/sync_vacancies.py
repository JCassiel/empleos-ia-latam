#!/usr/bin/env python3
"""Sincronización diaria: revisión de vacantes -> sitio Empleos IA LATAM.

Lee workspace/goals/ai-training-job-search-and-linkedin-networking-plan/
hidden_files/seen_vacancies.json (lo que la revisión diaria ya verificó
para Cassiel), filtra los roles publicables, agrega los nuevos a
data/roles.json con ingest.py --add-only, reconstruye el sitio, lo
despliega a Cloudflare Pages y hace commit+push a GitHub. Solo actúa
cuando hay roles nuevos; si no hay nada, no toca nada.

Reglas de publicación (conservadoras: ante la duda, no se publica y se
anota el motivo en el log):
- Solo roles con status ALERTADO, "applied" o sin status (lista base).
  Nunca: "not alerted", "reviewed", "not applied", DECLINED, REJECTED /
  Not selected, DROPPED, PAUSED, "not found", "low priority", ni motivos
  duros (México no elegible, solo EE. UU. / España, título o licencia que
  no tiene, etc.). "EXCLUDED - below floor" SOLO por paga se re-evalúa
  con la regla laxa de abajo.
- Paga: piso $10/hora. Roles SENCILLOS (sin experiencia, tareas simples)
  se publican desde $6/hora (regla laxa, 1 dic 2026: Cassiel señaló que
  los roles sencillos de $6 de Outlier los puede hacer mucha gente).
  Paga no publicada -> pay null. Paga por tarea/problema (no por hora)
  -> pay null y el texto va en pay_note.
- Dificultad: sencilla / media / alta, derivada de la entrada (ver
  derive_difficulty y DATA_SCHEMA). Por defecto media.
- URL: debe ser el link específico del rol, no un índice (p. ej.
  aitrainerhq.com/jobs/spanish no vale; aitrainerhq.com/job/<id>-... sí).
- La plataforma debe existir en platforms.json (si no, se anota para
  agregarla después con su homepage verificada).
- Nunca se cierran roles: la ausencia en la revisión no significa que el
  rol cerró (la revisión no re-verifica los roles viejos).

Uso:
  python3 scripts/sync_vacancies.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

REPO_DIR = Path(__file__).resolve().parent.parent
SEEN_PATH = (
    Path.home()
    / "workspace"
    / "goals"
    / "ai-training-job-search-and-linkedin-networking-plan"
    / "hidden_files"
    / "seen_vacancies.json"
)
LOG_DIR = SEEN_PATH.parent
DEPLOY_SCRIPT = (
    Path.home()
    / "workspace"
    / "custom-connectors"
    / "custom.cloudflare"
    / "bin"
    / "deploy_site.py"
)
PROJECT = "empleos-ia-latam"
PAY_FLOOR_HOURLY = 10
PAY_FLOOR_EASY_HOURLY = 6  # Roles sencillos pueden publicarse desde $6/hora.

# Motivos duros de exclusión (en status o nota). "EXCLUDED - below floor" ya
# NO es motivo duro: con la regla laxa (1 dic 2026, Cassiel: los roles
# sencillos de $6 de Outlier los puede hacer mucha gente) se re-evalúa con
# la regla de paga de abajo.
HARD_SKIP_WORDS = (
    "mexico not eligible",
    "us only",
    "us-only",
    "spain only",
    "argentina/colombia only",
    "master",
    "cfa",
    "jd +",
    "md +",
    "mba+",
    "wrong background",
    "declined",
    "rejected",
    "not selected",
    "dropped",
    "paused",
    "not found",
    "low priority",
)
SKIP_NOTE_WORDS = ("does not have it", "low priority")
SKIP_STATUS_PREFIXES = ("reviewed", "not applied", "not found", "not submitted")

# Señales de que el rol es sencillo (tareas simples, sin experiencia).
EASY_SIGNALS = (
    "sin experiencia",
    "no experience",
    "sin título",
    "no degree",
    "qa rater",
    "quality assurance rater",
    "android ai evaluator",
    "search engine evaluator",
    "data annotator",
)


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("&", "")
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")


def norm_name(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_url(url: str) -> str:
    parsed = urlparse(url)
    kept = [(k, v) for k, v in parse_qsl(parsed.query) if not k.startswith("utm_")]
    return urlunparse(parsed._replace(query=urlencode(kept)))


def parse_pay(raw: str) -> tuple[str | None, str | None, float | None]:
    """Devuelve (pay, pay_note, min_por_hora).

    min_por_hora es None si no hay paga por hora (o no hay paga). Si el
    texto dice BELOW, min_por_hora es -1. Paga por tarea/problema (no por
    hora) -> pay None y el texto crudo va en pay_note (no inventar /hora).
    """
    text = (raw or "").strip()
    numbers = [float(n) for n in re.findall(r"\$(\d+(?:\.\d+)?)", text)]
    if not numbers:
        # Sin números: solo se descarta si el texto dice BELOW (paga bajo
        # el piso sin cifra); si no, es paga no publicada.
        low = -1.0 if "below" in text.lower() else None
        return None, "No publicada.", low
    hourly = "/hr" in text or "/hora" in text
    if not hourly or len(numbers) > 2:
        return None, text, min(numbers) if hourly else None

    def fmt(n: float) -> str:
        return f"${n:g}"

    if len(numbers) == 1:
        pay = f"{fmt(numbers[0])}/hora"
    else:
        pay = f"{fmt(numbers[0])}–{fmt(numbers[1])}/hora"
    note = None
    extra = re.sub(r"\$[\d.]+(?:\s*-\s*\$[\d.]+)?\s*/\s*hr", "", text).strip(" ,")
    if extra:
        note = extra
    return pay, note, min(numbers)


def derive_difficulty(entry: dict) -> str:
    """Dificultad del rol: sencilla / media / alta (ver DATA_SCHEMA).

    A más dificultad, más paga. Señales de la entrada; por defecto media
    (no prometer que es fácil sin evidencia).
    """
    text = " ".join(
        str(entry.get(k) or "") for k in ("status", "note", "title")
    ).lower()
    if "difícil" in text:
        return "alta"
    if any(
        k in text
        for k in ("3+ años", "5+ años", "3+ yrs", "5+ yrs", "cpa", "cfa", "licencia", "phd")
    ):
        return "alta"
    if any(k in text for k in EASY_SIGNALS):
        return "sencilla"
    return "media"


def derive_type(title: str) -> str:
    t = title.lower()
    if "rubric" in t:
        return "Rúbricas / evaluación"
    if "spanish" in t or "español" in t:
        return "Evaluación en español"
    if "generalist" in t:
        return "Evaluación generalista"
    if "finance" in t or "financial" in t or "accounting" in t:
        return "Finanzas / contabilidad"
    if "market research" in t:
        return "Investigación de mercado"
    if "data analysis" in t:
        return "Evaluación de datos"
    if "tutor" in t:
        return "Tutoría"
    if "voice" in t:
        return "Voz / audio"
    return "Entrenamiento de IA"


def is_index_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.netloc.endswith("aitrainerhq.com"):
        return re.fullmatch(r"/jobs(/[^/]+)?/?", parsed.path or "") is not None
    return False


def decide(entry: dict, platform_by_norm: dict[str, dict]) -> tuple[dict | None, str]:
    """Devuelve (rol para ingest, '') o (None, motivo de salto)."""
    title = (entry.get("title") or "").strip()
    platform_seen = (entry.get("platform") or "").strip()
    url = (entry.get("url") or "").strip()
    status = entry.get("status") or ""
    note = entry.get("note") or ""
    status_l = status.lower()
    note_l = note.lower()

    # Motivos duros: se revisan SIEMPRE, incluso en roles "applied"
    # (p. ej. el Rubric Reviewer: aplicado y RECHAZADO, nunca se publica).
    if any(w in status_l or w in note_l for w in HARD_SKIP_WORDS):
        return None, f"status no publicable ({status[:60]})"
    if status and not (
        status.startswith("ALERTADO") or status.startswith("applied")
    ):
        if status_l.startswith(SKIP_STATUS_PREFIXES):
            return None, f"status no publicable ({status[:60]})"
        if "excluded" in status_l and "below floor" not in status_l:
            return None, f"status no publicable ({status[:60]})"
        # "EXCLUDED - below floor" solo por paga: se re-evalúa abajo.
    if any(w in note_l for w in SKIP_NOTE_WORDS):
        return None, "nota marca baja prioridad / requisito que no tiene"
    if not title or not platform_seen or not url:
        return None, "falta título, plataforma o URL"
    if is_index_url(url):
        return None, "URL es un índice, no el link del rol"
    if not url.startswith("https://"):
        return None, "URL no es https"

    platform = platform_by_norm.get(norm_name(platform_seen))
    if platform is None:
        for norm, cand in platform_by_norm.items():
            if norm_name(platform_seen).startswith(norm):
                platform = cand
                break
    if platform is None:
        return None, f"plataforma '{platform_seen}' no está en platforms.json"

    # Paga: piso $10/hora; roles sencillos desde $6/hora.
    difficulty = derive_difficulty(entry)
    pay, pay_note, low = parse_pay(entry.get("pay") or "")
    if low is not None and low < 0:
        return None, "paga bajo el piso (texto BELOW)"
    if low is not None and low < PAY_FLOOR_EASY_HOURLY:
        return None, f"paga bajo el piso (${low:g}/hora)"
    if low is not None and low < PAY_FLOOR_HOURLY and difficulty != "sencilla":
        return None, f"paga bajo el piso (${low:g}/hora, dificultad {difficulty})"

    first_seen = entry.get("first_seen") or ""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", first_seen):
        return None, f"first_seen inválido ({first_seen})"

    rid = f"{slugify(title)}-{slugify(platform['id'])}"
    role = {
        "id": rid,
        "title": title,
        "platform": platform["name"],
        "platform_id": platform["id"],
        "pay": pay,
        "pay_note": pay_note,
        "url": clean_url(url),
        "location": "Remoto",
        "mexico_eligible": True,
        "published": None,
        "closes": None,
        "type": derive_type(title),
        "difficulty": difficulty,
        "hours_per_week": None,
        "summary": (
            f"{title} en {platform['name']}: rol remoto de entrenamiento "
            "de IA, elegible desde México."
        ),
        "first_seen": first_seen,
        "source": f"Revisión diaria de vacantes {first_seen}",
        "status": "open",
    }
    return role, ""


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    print("+", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, cwd=cwd or REPO_DIR, capture_output=True, text=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sincroniza seen_vacancies.json con el sitio.")
    parser.add_argument("--dry-run", action="store_true", help="No escribe nada.")
    args = parser.parse_args(argv)

    today = date.today().isoformat()
    seen = json.loads(SEEN_PATH.read_text(encoding="utf-8"))
    seen_roles = seen["roles"] if isinstance(seen, dict) else seen
    platforms = json.loads((REPO_DIR / "data" / "platforms.json").read_text(encoding="utf-8"))
    platform_by_norm = {norm_name(p["name"]): p for p in platforms}
    existing = json.loads((REPO_DIR / "data" / "roles.json").read_text(encoding="utf-8"))
    existing_ids = {r["id"] for r in existing}
    existing_urls = {clean_url(r.get("url") or "") for r in existing}

    new_roles: list[dict] = []
    decisions: list[str] = []
    for entry in seen_roles:
        role, reason = decide(entry, platform_by_norm)
        label = f"{entry.get('platform', '?')} | {entry.get('title', '?')}"
        if role is None:
            decisions.append(f"SKIP {label} — {reason}")
            continue
        if role["id"] in existing_ids:
            decisions.append(f"SKIP {label} — ya en roles.json")
            continue
        if role["url"] in existing_urls:
            decisions.append(f"SKIP {label} — misma URL que un rol existente")
            continue
        new_roles.append(role)
        decisions.append(f"ADD  {label} — id {role['id']}")

    print(f"Revisión: {len(seen_roles)} roles en seen_vacancies.json, "
          f"{len(new_roles)} nuevos para el sitio.")
    for line in decisions:
        print(" ", line)

    log_lines = [
        f"# Sync {today}",
        "",
        f"- Roles revisados: {len(seen_roles)}",
        f"- Nuevos para el sitio: {len(new_roles)}",
        "",
        "## Decisiones",
        "",
    ] + [f"- {d}" for d in decisions] + [""]

    if not new_roles:
        print("Sin roles nuevos: no se toca nada.")
        log_lines += ["- Sin cambios: no se hizo ingest, build ni deploy.", ""]
        if not args.dry_run:
            (LOG_DIR / f"sync-log-{today}.md").write_text(
                "\n".join(log_lines), encoding="utf-8"
            )
        return 0

    if args.dry_run:
        print("[simulación] No se escribe nada.")
        return 0

    tmp_input = REPO_DIR / "site" / ".sync-input.json"
    tmp_input.parent.mkdir(exist_ok=True)
    tmp_input.write_text(
        json.dumps(new_roles, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    try:
        ing = run([sys.executable, "scripts/ingest.py", str(tmp_input), "--add-only"])
        print(ing.stdout, end="")
        if ing.returncode != 0:
            print(ing.stderr, file=sys.stderr)
            return 1
        log_lines.append(f"- Ingest: {ing.stdout.strip()}")
        check = run([sys.executable, "scripts/build.py", "--check"])
        print(check.stdout, end="")
        if check.returncode != 0:
            print(check.stderr, file=sys.stderr)
            run(["git", "checkout", "--", "data/roles.json"])
            print("Build --check falló: roles.json restaurado.")
            return 1
        run([sys.executable, "scripts/build.py"])
        site = json.loads((REPO_DIR / "data" / "site.json").read_text(encoding="utf-8"))
        dep = run([
            sys.executable,
            str(DEPLOY_SCRIPT),
            PROJECT,
            str(REPO_DIR / "site"),
            site["domain"],
        ])
        print(dep.stdout, end="")
        if dep.returncode != 0:
            print(dep.stderr, file=sys.stderr)
            return 1
        log_lines.append("- Deploy: OK (Cloudflare Pages)")
        commit_msg = f"datos: {len(new_roles)} roles nuevos de la revisión diaria ({today})"
        run(["git", "add", "data/roles.json"])
        com = run(["git", "commit", "-m", commit_msg])
        print(com.stdout, end="")
        if com.returncode != 0:
            print(com.stderr, file=sys.stderr)
            return 1
        push = run(["git", "push"])
        print(push.stdout, end="")
        if push.returncode != 0:
            print(push.stderr, file=sys.stderr)
            return 1
        log_lines.append(f"- Commit+push: {commit_msg}")
    finally:
        tmp_input.unlink(missing_ok=True)

    log_lines.append("")
    (LOG_DIR / f"sync-log-{today}.md").write_text("\n".join(log_lines), encoding="utf-8")
    print(f"Sincronización completa: {len(new_roles)} roles nuevos publicados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
