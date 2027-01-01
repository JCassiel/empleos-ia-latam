#!/usr/bin/env python3
"""Auditoría, generación de borradores y linter Discover para TrabajaIA.

Subcomandos:
  audit
  generate [--platform <id>] [--today YYYY-MM-DD] [--publish] [--max-weekly 4]
  lint <archivo.md> [--today YYYY-MM-DD] [--max-weekly 4] [--check-weekly]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo


def hoy_mexico() -> dt.date:
    """Hoy en America/Mexico_City, no UTC de la VM (de noche UTC ya es manana
    y el linter rechazaba/aceptaba posts con la fecha equivocada)."""
    return dt.datetime.now(ZoneInfo("America/Mexico_City")).date()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
POSTS_DIR = DATA_DIR / "posts"
NOTICIAS_DIR = DATA_DIR / "noticias"
DRAFTS_DIR = DATA_DIR / "drafts"
IMG_DIRS = (ROOT / "src" / "assets" / "guias", ROOT / "src" / "assets" / "blog", ROOT / "src" / "assets")

TEMPLATES = ("vacante_plataforma", "expansion_comparativo")
REFERRAL_NOTE_RE = re.compile(r"referido|comisi[oó]n.*sin (?:un )?costo extra", re.I)
TESTED_CLAIM_RE = re.compile(r"\b(prob[eé]|probamos|he probado|lo prob[eé]|las prob[eé])\b", re.I)
MAX_WEEKLY_COMBINED = 5


def parse_frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("sin frontmatter '---'")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter sin cierre '---'")
    raw = text[4:end]
    body = text[end + 4:].lstrip("\n")
    fm: dict = {}
    for line in raw.splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        if val in ("null", "~"):
            fm[key] = None
        elif (val.startswith("[") and val.endswith("]")) or (val.startswith("{") and val.endswith("}")):
            try:
                fm[key] = json.loads(val)
            except json.JSONDecodeError:
                fm[key] = val
        elif len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            fm[key] = val[1:-1]
        else:
            fm[key] = val
    return fm, body


def image_width(name: str | None) -> int:
    if not name or not isinstance(name, str):
        return 0
    for base in IMG_DIRS:
        p = base / name
        if p.is_file():
            try:
                from PIL import Image
                with Image.open(p) as im:
                    return im.size[0]
            except Exception:
                return 0
    return 0


def count_weekly_new_posts(today: dt.date, posts_dir: Path = POSTS_DIR) -> int:
    iso_year, iso_week, _ = today.isocalendar()
    count = 0
    for p in posts_dir.glob("*.md"):
        try:
            fm, _ = parse_frontmatter(p)
        except Exception:
            continue
        if str(fm.get("draft", "")).lower() == "true":
            continue
        d_str = fm.get("date")
        if not isinstance(d_str, str):
            continue
        try:
            d = dt.date.fromisoformat(d_str)
        except ValueError:
            continue
        if d.isocalendar()[:2] == (iso_year, iso_week):
            count += 1
    return count


def audit_dir(directory: Path) -> dict:
    total = 0
    metrics = {
        "image_1200plus": 0,
        "pay_verified": 0,
        "referral_or_platform": 0,
        "referral_disclosure": 0,
        "pros_contras": 0,
        "faq": 0,
        "updated_date": 0,
    }
    for p in sorted(directory.glob("*.md")):
        try:
            fm, body = parse_frontmatter(p)
        except Exception:
            continue
        total += 1
        if image_width(fm.get("image") or fm.get("cover")) >= 1200:
            metrics["image_1200plus"] += 1
        if fm.get("pay_verified"):
            metrics["pay_verified"] += 1
        if fm.get("platform") or fm.get("referral_id") or fm.get("cta_url"):
            metrics["referral_or_platform"] += 1
        if REFERRAL_NOTE_RE.search(body):
            metrics["referral_disclosure"] += 1
        if (fm.get("pros") and fm.get("contras")) or re.search(r"lo bueno|pros|ventajas", body, re.I):
            metrics["pros_contras"] += 1
        if fm.get("faq") or re.search(r"preguntas frecuentes|\bfaq\b", body, re.I):
            metrics["faq"] += 1
        if fm.get("updated"):
            metrics["updated_date"] += 1
    return {"total": total, "metrics": metrics}


def lint_post(path: Path, today: str | None = None, max_weekly: int = 4, check_weekly: bool = False) -> list[str]:
    today_str = today or hoy_mexico().isoformat()
    today_date = dt.date.fromisoformat(today_str)
    errors: list[str] = []
    fm, body = parse_frontmatter(path)

    # 1. Paga verificada hoy
    if fm.get("pay_verified") != today_str:
        errors.append(f"pay_verified ({fm.get('pay_verified')!r}) no es de hoy ({today_str})")

    # 2. Imagen grande >= 1200px
    w = image_width(fm.get("image") or fm.get("cover"))
    if w < 1200:
        errors.append(f"imagen grande ausente o menor a 1200px (ancho actual: {w}px)")

    # 3. Enlace de referido / plataforma
    if not (fm.get("cta_url") or fm.get("platform") or fm.get("referral_id")):
        errors.append("falta enlace de referido o plataforma verificada")

    # 4. Aviso de referido junto al enlace
    if not REFERRAL_NOTE_RE.search(body):
        errors.append("falta aviso de referido junto al enlace en el cuerpo")

    # 5. Estructura mínima Discover
    if not (isinstance(fm.get("pros"), list) and fm.get("pros")) or not (isinstance(fm.get("contras"), list) and fm.get("contras")):
        errors.append("faltan listas breves de pros y contras")
    if not (isinstance(fm.get("faq"), list) and fm.get("faq")):
        errors.append("falta sección FAQ estructurada")

    # 5b. Reglas bloqueantes Modelo 4 (Expansión: comparativo A vs B por tu tiempo)
    has_real_test = bool(fm.get("tested_real")) and bool(str(fm.get("test_record") or "").strip())
    title_and_body = f"{fm.get('title') or ''}\n{body}"
    if TESTED_CLAIM_RE.search(title_and_body) and not has_real_test:
        errors.append("no se puede afirmar «probé» sin prueba real registrada (tested_real + test_record); usa «comparé»")

    if fm.get("template") == "expansion_comparativo":
        for key, label in (("platform_a", "A"), ("platform_b", "B")):
            p = fm.get(key)
            if not isinstance(p, dict):
                errors.append(f"falta {key} (plataforma {label}) en comparativo")
                continue
            if p.get("pay_verified") != today_str:
                errors.append(f"{key}.pay_verified ({p.get('pay_verified')!r}) no es de hoy ({today_str})")
            if not p.get("pay_summary"):
                errors.append(f"falta {key}.pay_summary (paga verificada)")
            if not (p.get("cta_url") or p.get("referral_url") or p.get("url")):
                errors.append(f"falta enlace de referido en {key}")
        mc = fm.get("market_context")
        if not (isinstance(mc, dict) and mc.get("text") and mc.get("source")):
            errors.append("falta market_context con texto y fuente citada")
        if not (isinstance(fm.get("big_difference"), str) and fm.get("big_difference", "").strip()):
            errors.append("falta big_difference (la gran diferencia por tu tiempo)")
        vp = fm.get("verdict_profiles")
        if not (isinstance(vp, list) and len(vp) >= 2):
            errors.append("faltan verdict_profiles (mínimo 2 perfiles sin ganador único)")
        ct = fm.get("comparison_table")
        if not (isinstance(ct, list) and ct):
            errors.append("falta comparison_table (tabla breve)")

    # 6. Tope semanal (máx 5 posts editoriales/semana entre ambos sitios)
    if check_weekly:
        weekly = count_weekly_new_posts(today_date)
        if weekly >= max_weekly:
            errors.append(f"tope semanal TrabajaIA alcanzado ({weekly}/{max_weekly}; máximo {MAX_WEEKLY_COMBINED} entre ambos sitios)")

    return errors


def _load_platforms() -> list[dict]:
    data = json.loads((DATA_DIR / "platforms.json").read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("platforms", [])


def generate_draft(platform_id: str | None = None, today: str | None = None, publish: bool = False, max_weekly: int = 4) -> tuple[Path, list[str]]:
    today_str = today or hoy_mexico().isoformat()
    platforms = _load_platforms()
    target = None
    for p in platforms:
        if platform_id and p.get("id") == platform_id:
            target = p
            break
        if not platform_id and (p.get("referral_url") or p.get("url")):
            target = p
            break
    if not target:
        raise RuntimeError("no se encontró plataforma verificada con enlace")

    pid = target["id"]
    name = target.get("name", pid)
    url = target.get("referral_url") or target.get("url") or ""
    pay = target.get("pay_range") or "Consultar tarifa publicada en la ficha"
    elig = target.get("eligibility") or "Revisar elegibilidad por país en la ficha"
    slug = f"borrador-vacante-{pid}"

    fm = {
        "slug": slug,
        "template": "vacante_plataforma",
        "title": f"{name}: cuánto paga, qué países acepta y cómo aplicar desde Latinoamérica",
        "deck": f"Guía directa con tarifa publicada ({pay}), elegibilidad y pros/contras reales antes de postular.",
        "date": today_str,
        "updated": today_str,
        "pay_verified": target.get("last_verified") or "",
        "platform": pid,
        "cta_url": url,
        "pay_summary": pay,
        "eligibility": elig,
        "image": None,
        "draft": "true",
        "key_points": [
            f"Paga publicada: {pay}.",
            f"Elegibilidad: {elig}.",
            "Verifica la tarifa y los requisitos el mismo día antes de postular.",
        ],
        "pros": ["Tarifa publicada y enlace oficial verificado", "Proceso de registro en línea desde Latinoamérica"],
        "contras": ["El volumen de tareas puede variar según idioma y perfil"],
        "faq": [
            {
                "q": f"¿Cuánto paga {name} desde Latinoamérica?",
                "a": f"La referencia verificada más reciente indica: {pay}. Confirma el monto exacto en la vacante vigente.",
            }
        ],
    }

    lines = ["---"]
    for k, v in fm.items():
        if isinstance(v, (list, dict)):
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
        elif v is None:
            lines.append(f"{k}: null")
        elif k in ("title", "deck", "pay_summary", "eligibility"):
            lines.append(f'{k}: "{str(v).replace(chr(34), chr(39))}"')
        else:
            lines.append(f"{k}: {v}")
    lines.append("---\n")
    body = (
        f"**{name}** ofrece roles remotos de entrenamiento de IA con referencia de paga de **{pay}** "
        f"({elig}). Revisa la ficha oficial y las condiciones vigentes antes de invertir tiempo en la prueba.\n\n"
        "Aviso de referido: si te registras usando el enlace de esta página, TrabajaIA puede recibir "
        "una comisión sin costo extra para ti.\n"
    )
    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    draft_path = DRAFTS_DIR / f"{slug}.md"
    draft_path.write_text("\n".join(lines) + body, encoding="utf-8")

    errors = lint_post(draft_path, today=today_str, max_weekly=max_weekly, check_weekly=publish)
    if publish and not errors:
        POSTS_DIR.mkdir(parents=True, exist_ok=True)
        published_text = draft_path.read_text(encoding="utf-8").replace("draft: true\n", "")
        out_path = POSTS_DIR / f"{slug}.md"
        out_path.write_text(published_text, encoding="utf-8")
        draft_path.unlink()
        return out_path, []
    return draft_path, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditoría, generación y linter Discover para TrabajaIA")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit")

    p_gen = sub.add_parser("generate")
    p_gen.add_argument("--platform", default=None)
    p_gen.add_argument("--today", default=None)
    p_gen.add_argument("--publish", action="store_true")
    p_gen.add_argument("--max-weekly", type=int, default=4)

    p_lint = sub.add_parser("lint")
    p_lint.add_argument("path")
    p_lint.add_argument("--today", default=None)
    p_lint.add_argument("--max-weekly", type=int, default=4)
    p_lint.add_argument("--check-weekly", action="store_true")

    args = parser.parse_args()
    if args.cmd == "audit":
        print(json.dumps({
            "guias": audit_dir(POSTS_DIR),
            "noticias": audit_dir(NOTICIAS_DIR),
        }, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "generate":
        path, errors = generate_draft(
            platform_id=args.platform, today=args.today,
            publish=args.publish, max_weekly=args.max_weekly,
        )
        print(json.dumps({"path": str(path), "errors": errors, "published": bool(args.publish and not errors)}, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    if args.cmd == "lint":
        errors = lint_post(Path(args.path), today=args.today, max_weekly=args.max_weekly, check_weekly=args.check_weekly)
        print(json.dumps({"path": args.path, "errors": errors, "ok": not errors}, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
