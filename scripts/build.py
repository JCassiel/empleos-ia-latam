# scripts/build.py
#!/usr/bin/env python3
"""Generador estático para Empleos IA LATAM.

Lee los archivos JSON de data/, valida el esquema definido en docs/DATA_SCHEMA.md,
renderiza las plantillas HTML de src/templates/ y escribe el sitio final en site/.
Usa únicamente la biblioteca estándar de Python 3.11+.
"""

from __future__ import annotations

import argparse
from datetime import date
import html
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SRC_DIR = ROOT_DIR / "src"
TEMPLATES_DIR = SRC_DIR / "templates"
PARTIALS_DIR = TEMPLATES_DIR / "partials"
STYLES_FILE = SRC_DIR / "styles" / "main.css"
JS_FILE = TEMPLATES_DIR / "main.js"
FAVICON_FILE = SRC_DIR / "assets" / "favicon.svg"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# Detecta únicamente una tarifa fija por hora (p. ej. "$35/hora", "$40.50/hora").
# Rangos como "$30–60/hora" o pagos por tarea no coinciden a propósito.
SINGLE_HOURLY_PAY_RE = re.compile(r"^\$\s*(\d+(?:\.\d{1,2})?)\s*/\s*hora$", re.IGNORECASE)

RAW_TOKEN_RE = re.compile(r"\{\{\{\s*([a-zA-Z0-9_]+)\s*\}\}\}")
ESC_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")

MESES_ES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def load_json(path: Path) -> Any:
    if not path.exists():
        raise ValueError(f"Archivo requerido no encontrado: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido en {path}: {exc}") from exc


def is_valid_date(value: Any) -> bool:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_https_url(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("https://") and len(value) > 8


def validate_site(site: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(site, dict):
        return ["data/site.json debe ser un objeto JSON."]

    required_fields = ("site_name", "tagline", "h1", "subtitle", "domain", "language")
    for field in required_fields:
        if not is_non_empty_str(site.get(field)):
            errors.append(f"site.json: falta el campo requerido '{field}' o está vacío.")

    domain = site.get("domain", "")
    if isinstance(domain, str) and (domain.startswith("http://") or domain.startswith("https://")):
        errors.append("site.json: 'domain' no debe incluir protocolo (usa solo el dominio).")

    for opt_field in ("contact_email", "updated_note"):
        val = site.get(opt_field)
        if val is not None and not isinstance(val, str):
            errors.append(f"site.json: '{opt_field}' debe ser texto o null.")

    return errors


def validate_platforms(platforms: Any) -> tuple[list[str], set[str]]:
    errors: list[str] = []
    ids: set[str] = set()

    if not isinstance(platforms, list):
        return ["data/platforms.json debe ser un arreglo JSON."], ids

    for idx, item in enumerate(platforms):
        prefix = f"platforms.json[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: debe ser un objeto JSON.")
            continue

        pid = item.get("id")
        if not is_non_empty_str(pid) or not SLUG_ID_RE.match(pid):
            errors.append(f"{prefix}: 'id' debe ser minúsculas sin espacios (slug).")
        elif pid in ids:
            errors.append(f"{prefix}: 'id' duplicado '{pid}'.")
        else:
            ids.add(pid)

        for field in ("name", "pay_range", "focus"):
            if not is_non_empty_str(item.get(field)):
                errors.append(f"{prefix} ({pid}): falta el campo requerido '{field}'.")

        for url_field in ("website", "apply_url"):
            if not is_https_url(item.get(url_field)):
                errors.append(f"{prefix} ({pid}): '{url_field}' debe ser una URL https:// válida.")

        if "referral_url" not in item:
            errors.append(f"{prefix} ({pid}): falta el campo requerido 'referral_url' (puede ser null).")
        else:
            ref = item.get("referral_url")
            if ref is not None and not is_https_url(ref):
                errors.append(f"{prefix} ({pid}): 'referral_url' debe ser null o una URL https:// válida.")

        mx = item.get("mexico_eligible")
        if mx not in (True, False, "unverified"):
            errors.append(f"{prefix} ({pid}): 'mexico_eligible' debe ser true, false o 'unverified'.")

        notes = item.get("notes")
        if notes is not None and not isinstance(notes, str):
            errors.append(f"{prefix} ({pid}): 'notes' debe ser texto o null.")

        status = item.get("status")
        if status not in ("active", "paused"):
            errors.append(f"{prefix} ({pid}): 'status' debe ser 'active' o 'paused'.")

    return errors, ids


def validate_roles(roles: Any, platform_ids: set[str]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()

    if not isinstance(roles, list):
        return ["data/roles.json debe ser un arreglo JSON."]

    for idx, item in enumerate(roles):
        prefix = f"roles.json[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: debe ser un objeto JSON.")
            continue

        rid = item.get("id")
        if not is_non_empty_str(rid) or not SLUG_ID_RE.match(rid):
            errors.append(f"{prefix}: 'id' debe ser un slug válido en minúsculas.")
        elif rid in seen_ids:
            errors.append(f"{prefix}: 'id' duplicado '{rid}'.")
        else:
            seen_ids.add(rid)

        for field in ("title", "platform", "platform_id", "location", "type", "difficulty", "summary", "source"):
            if not is_non_empty_str(item.get(field)):
                errors.append(f"{prefix} ({rid}): falta el campo requerido '{field}'.")

        pid = item.get("platform_id")
        if is_non_empty_str(pid) and pid not in platform_ids:
            errors.append(f"{prefix} ({rid}): 'platform_id' '{pid}' no existe en platforms.json.")

        if "pay" not in item:
            errors.append(f"{prefix} ({rid}): falta el campo requerido 'pay' (puede ser null).")
        else:
            pay = item.get("pay")
            if pay is not None and not is_non_empty_str(pay):
                errors.append(f"{prefix} ({rid}): 'pay' debe ser texto no vacío o null.")

        pay_note = item.get("pay_note")
        if pay_note is not None and not isinstance(pay_note, str):
            errors.append(f"{prefix} ({rid}): 'pay_note' debe ser texto o null.")

        if not is_https_url(item.get("url")):
            errors.append(f"{prefix} ({rid}): 'url' debe ser una URL https:// válida.")

        if not isinstance(item.get("mexico_eligible"), bool):
            errors.append(f"{prefix} ({rid}): 'mexico_eligible' debe ser booleano.")

        if not is_valid_date(item.get("first_seen")):
            errors.append(f"{prefix} ({rid}): 'first_seen' debe tener formato AAAA-MM-DD.")

        for opt_date in ("published", "closes"):
            val = item.get(opt_date)
            if val is not None and not is_valid_date(val):
                errors.append(f"{prefix} ({rid}): '{opt_date}' debe ser null o AAAA-MM-DD.")

        if item.get("status") not in ("open", "closed"):
            errors.append(f"{prefix} ({rid}): 'status' debe ser 'open' o 'closed'.")

    return errors


def load_template(path: Path) -> str:
    if not path.exists():
        raise ValueError(f"Plantilla requerida no encontrada: {path}")
    return path.read_text(encoding="utf-8")


def render_template(template: str, context: dict[str, str]) -> str:
    """Motor de plantillas mínimo sin dependencias.

    - {{{clave}}} inserta HTML ya renderizado sin escapar.
    - {{clave}} inserta texto escapado para HTML.
    """
    def replace_raw(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in context:
            raise KeyError(f"Variable de plantilla faltante (raw): {key}")
        return context[key]

    def replace_esc(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in context:
            raise KeyError(f"Variable de plantilla faltante: {key}")
        return html.escape(context[key], quote=True)

    rendered = RAW_TOKEN_RE.sub(replace_raw, template)
    rendered = ESC_TOKEN_RE.sub(replace_esc, rendered)
    return rendered


def format_date_es(iso_date: str) -> str:
    parsed = date.fromisoformat(iso_date)
    return f"{parsed.day} de {MESES_ES[parsed.month - 1]} de {parsed.year}"


def build_job_posting_jsonld(role: dict[str, Any]) -> str:
    """Genera el bloque JSON-LD JobPosting solo para roles con paga publicada."""
    pay = role.get("pay")
    if not pay:
        return ""

    payload: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": role["title"],
        "description": role["summary"],
        "datePosted": role.get("published") or role["first_seen"],
        "hiringOrganization": {
            "@type": "Organization",
            "name": role["platform"],
        },
        "jobLocationType": "TELECOMMUTE",
        "applicantLocationRequirements": {
            "@type": "Country",
            "name": "MX",
        },
        "url": role["url"],
    }

    if role.get("closes"):
        payload["validThrough"] = role["closes"]

    hourly_match = SINGLE_HOURLY_PAY_RE.match(pay.strip())
    if hourly_match:
        payload["baseSalary"] = {
            "@type": "MonetaryAmount",
            "currency": "USD",
            "value": {
                "@type": "QuantitativeValue",
                "value": float(hourly_match.group(1)),
                "unitText": "HOUR",
            },
        }

    # Escapar </ para evitar cierre prematuro de etiqueta script.
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def render_role_card(template: str, role: dict[str, Any]) -> str:
    pay = role.get("pay")
    pay_note = role.get("pay_note")
    has_pay = bool(pay)

    pay_display = pay if has_pay else "Paga no publicada"
    pay_class = "role-pay role-pay--known" if has_pay else "role-pay role-pay--unknown"

    pay_note_html = ""
    if pay_note:
        pay_note_html = f'<p class="role-pay-note">{html.escape(pay_note)}</p>'

    difficulty = role["difficulty"]
    difficulty_class = (
        "badge badge--high"
        if "difícil" in difficulty.lower() or "listón alto" in difficulty.lower()
        else "badge badge--direct"
    )

    if role.get("published"):
        date_label = f"Publicado el {format_date_es(role['published'])}"
        date_iso = role["published"]
    else:
        date_label = f"Verificado el {format_date_es(role['first_seen'])}"
        date_iso = role["first_seen"]

    closes_html = ""
    if role.get("closes"):
        closes_html = (
            f'<span class="role-date-sep" aria-hidden="true">|</span>'
            f'<span>Cierra el <time datetime="{html.escape(role["closes"], quote=True)}">'
            f'{html.escape(format_date_es(role["closes"]))}</time></span>'
        )

    return render_template(
        template,
        {
            "id": role["id"],
            "title": role["title"],
            "platform": role["platform"],
            "platform_id": role["platform_id"],
            "type": role["type"],
            "location": role["location"],
            "has_pay": "true" if has_pay else "false",
            "pay_display": pay_display,
            "pay_class": pay_class,
            "pay_note_html": pay_note_html,
            "difficulty": difficulty,
            "difficulty_class": difficulty_class,
            "summary": role["summary"],
            "date_iso": date_iso,
            "date_label": date_label,
            "closes_html": closes_html,
            "url": role["url"],
            "jsonld_html": build_job_posting_jsonld(role),
        },
    )


def render_platform_card(template: str, platform: dict[str, Any]) -> str:
    mx = platform["mexico_eligible"]
    if mx is True:
        eligibility_label = "Acepta México"
        eligibility_class = "badge badge--eligible"
    else:
        eligibility_label = "Elegibilidad sin confirmar"
        eligibility_class = "badge badge--unverified"

    notes_html = ""
    if platform.get("notes"):
        notes_html = f'<p class="platform-notes">{html.escape(platform["notes"])}</p>'

    target_url = platform["referral_url"] if platform["referral_url"] else platform["apply_url"]

    return render_template(
        template,
        {
            "id": platform["id"],
            "name": platform["name"],
            "pay_range": platform["pay_range"],
            "focus": platform["focus"],
            "eligibility_label": eligibility_label,
            "eligibility_class": eligibility_class,
            "notes_html": notes_html,
            "target_url": target_url,
        },
    )


def build_select_options(values: list[str], default_label: str) -> str:
    options = [f'<option value="">{html.escape(default_label)}</option>']
    for value in values:
        escaped = html.escape(value, quote=True)
        options.append(f'<option value="{escaped}">{html.escape(value)}</option>')
    return "\n".join(options)


def build_sitemap(domain: str, lastmod: str) -> str:
    canonical = f"https://{domain}/"
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{html.escape(canonical)}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        "    <changefreq>daily</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )


def build_robots(domain: str) -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: https://{domain}/sitemap.xml\n"
    )


def check_required_assets() -> list[str]:
    missing: list[str] = []
    required_paths = (
        TEMPLATES_DIR / "base.html",
        TEMPLATES_DIR / "index.html",
        PARTIALS_DIR / "header.html",
        PARTIALS_DIR / "footer.html",
        PARTIALS_DIR / "role_card.html",
        PARTIALS_DIR / "platform_card.html",
        STYLES_FILE,
        JS_FILE,
        FAVICON_FILE,
    )
    for path in required_paths:
        if not path.exists():
            missing.append(f"Archivo de fuente faltante: {path.relative_to(ROOT_DIR)}")
    return missing


def build_site(out_dir: Path, check_only: bool = False) -> None:
    site = load_json(DATA_DIR / "site.json")
    platforms = load_json(DATA_DIR / "platforms.json")
    roles = load_json(DATA_DIR / "roles.json")

    errors: list[str] = []
    errors.extend(validate_site(site))
    platform_errors, platform_ids = validate_platforms(platforms)
    errors.extend(platform_errors)
    errors.extend(validate_roles(roles, platform_ids))
    errors.extend(check_required_assets())

    if errors:
        raise ValueError("Se encontraron errores de validación:\n- " + "\n- ".join(errors))

    # Solo roles abiertos y elegibles desde México, ordenados por first_seen descendente.
    open_roles = [
        r for r in roles
        if r["status"] == "open" and r["mexico_eligible"] is True
    ]
    open_roles.sort(key=lambda r: (r["first_seen"], r["id"]), reverse=True)

    # Solo plataformas activas que no tengan mexico_eligible == False.
    active_platforms = [
        p for p in platforms
        if p["status"] == "active" and p["mexico_eligible"] is not False
    ]

    base_tpl = load_template(TEMPLATES_DIR / "base.html")
    index_tpl = load_template(TEMPLATES_DIR / "index.html")
    header_tpl = load_template(PARTIALS_DIR / "header.html")
    footer_tpl = load_template(PARTIALS_DIR / "footer.html")
    role_card_tpl = load_template(PARTIALS_DIR / "role_card.html")
    platform_card_tpl = load_template(PARTIALS_DIR / "platform_card.html")

    role_cards_html = "\n".join(render_role_card(role_card_tpl, r) for r in open_roles)
    if not role_cards_html:
        role_cards_html = (
            '<p class="empty-state">No hay roles abiertos registrados en este momento.</p>'
        )

    platform_cards_html = "\n".join(
        render_platform_card(platform_card_tpl, p) for p in active_platforms
    )

    role_platforms = sorted({r["platform"] for r in open_roles}, key=str.casefold)
    role_types = sorted({r["type"] for r in open_roles}, key=str.casefold)

    updated_note = site.get("updated_note") or ""
    updated_note_html = (
        f'<p class="updated-note">{html.escape(updated_note)}</p>'
        if updated_note
        else ""
    )

    contact_email = site.get("contact_email") or ""
    contact_html = (
        f'<p class="footer-contact">Contacto: '
        f'<a href="mailto:{html.escape(contact_email, quote=True)}">'
        f'{html.escape(contact_email)}</a></p>'
        if contact_email
        else ""
    )

    header_html = render_template(
        header_tpl,
        {
            "site_name": site["site_name"],
            "tagline": site["tagline"],
        },
    )

    footer_html = render_template(
        footer_tpl,
        {
            "site_name": site["site_name"],
            "updated_note_html": updated_note_html,
            "contact_html": contact_html,
        },
    )

    index_html = render_template(
        index_tpl,
        {
            "h1": site["h1"],
            "subtitle": site["subtitle"],
            "updated_note_html": updated_note_html,
            "roles_count": str(len(open_roles)),
            "platforms_count": str(len(active_platforms)),
            "platform_options_html": build_select_options(role_platforms, "Todas las plataformas"),
            "type_options_html": build_select_options(role_types, "Todos los tipos"),
            "role_cards_html": role_cards_html,
            "platform_cards_html": platform_cards_html,
        },
    )

    canonical_url = f"https://{site['domain']}/"
    page_title = f"{site['site_name']} — {site['tagline']}"

    full_html = render_template(
        base_tpl,
        {
            "language": site["language"],
            "page_title": page_title,
            "meta_description": site["subtitle"],
            "canonical_url": canonical_url,
            "site_name": site["site_name"],
            "header_html": header_html,
            "content_html": index_html,
            "footer_html": footer_html,
        },
    )

    if check_only:
        print(
            f"Validación correcta: {len(open_roles)} roles abiertos, "
            f"{len(active_platforms)} plataformas activas."
        )
        return

    lastmod = open_roles[0]["first_seen"] if open_roles else date.today().isoformat()
    sitemap_xml = build_sitemap(site["domain"], lastmod)
    robots_txt = build_robots(site["domain"])

    # Escribir primero en un directorio temporal para no dejar site/ a medias.
    out_dir = out_dir.resolve()
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_dir.parent, prefix=".build-tmp-") as tmp_name:
        tmp_dir = Path(tmp_name)
        (tmp_dir / "index.html").write_text(full_html, encoding="utf-8")
        (tmp_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
        (tmp_dir / "robots.txt").write_text(robots_txt, encoding="utf-8")
        shutil.copy2(STYLES_FILE, tmp_dir / "main.css")
        shutil.copy2(JS_FILE, tmp_dir / "main.js")
        shutil.copy2(FAVICON_FILE, tmp_dir / "favicon.svg")

        if out_dir.exists():
            shutil.rmtree(out_dir)
        shutil.move(str(tmp_dir), str(out_dir))

    print(
        f"Sitio generado en {out_dir} "
        f"({len(open_roles)} roles abiertos, {len(active_platforms)} plataformas activas)."
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera el sitio estático de Empleos IA LATAM desde data/ y src/."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Solo valida datos y plantillas sin escribir archivos.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT_DIR / "site",
        help="Directorio de salida (por defecto: site/).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        build_site(out_dir=args.out, check_only=args.check)
    except (ValueError, KeyError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
