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
  Nunca: EXCLUDED, "not alerted", "reviewed", "not applied", DECLINED,
  REJECTED / Not selected, DROPPED, PAUSED, "not found", "low priority".
- Paga: si el mínimo por hora es menor a $10, no se publica. Si la paga
  dice BELOW/EXCLUDED, tampoco. Paga no publicada -> pay null.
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

SKIP_STATUS_WORDS = (
    "excluded",
    "not alerted",
    "reviewed",
    "not applied",
    "declined",
    "rejected",
    "not selected",
    "dropped",
    "paused",
    "not found",
    "low priority",
)
SKIP_NOTE_WORDS = ("does not have it", "low priority")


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


def parse_pay(raw: str) -> tuple[str | None, str | None, str | None]:
    """Devuelve (pay, pay_note, skip_reason)."""
    text = (raw or "").strip()
    if "below" in text.lower():
        return None, None, "paga bajo el piso"
    numbers = [float(n) for n in re.findall(r"\$(\d+(?:\.\d+)?)", text)]
    if not numbers:
        return None, "No publicada.", None
    hourly = "/hr" in text or "/hora" in text
    if hourly and min(numbers) < PAY_FLOOR_HOURLY:
        return None, None, f"paga bajo el piso (${min(numbers):g}/hora)"
    if len(numbers) > 2:
        return None, text, None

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
    return pay, note, None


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

    if status and not (
        status.startswith("ALERTADO") or status.startswith("applied")
    ):
        return None, f"status no publicable ({status[:60]})"
    if any(w in status_l for w in SKIP_STATUS_WORDS):
        return None, f"status excluido ({status[:60]})"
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

    pay, pay_note, skip = parse_pay(entry.get("pay") or "")
    if skip:
        return None, skip

    first_seen = entry.get("first_seen") or ""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", first_seen):
        return None, f"first_seen inválido ({first_seen})"

    rid = f"{slugify(title)}-{slugify(platform['id'])}"
    difficulty = (
        "difícil, listón alto" if "difícil" in (status_l + " " + note_l) else "directo"
    )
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
