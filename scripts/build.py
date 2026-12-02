#!/usr/bin/env python3
# scripts/build.py
"""Generador estático v3 para Empleos IA LATAM.

Lee los archivos JSON de data/, valida el esquema definido en docs/DATA_SCHEMA.md,
renderiza las plantillas HTML multipágina de src/templates/ y escribe el sitio
final de forma atómica en site/.
Usa únicamente la biblioteca estándar de Python 3.11+.
"""

from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
import html
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Any
from urllib.parse import quote, urlsplit
import unicodedata

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SCHEMAS_DIR = DATA_DIR / "schemas"
POSTS_DIR = DATA_DIR / "posts"
SRC_DIR = ROOT_DIR / "src"
TEMPLATES_DIR = SRC_DIR / "templates"
PARTIALS_DIR = TEMPLATES_DIR / "partials"
ASSETS_DIR = SRC_DIR / "assets"
LOGOS_DIR = ASSETS_DIR / "logos"
STYLES_FILE = SRC_DIR / "styles" / "main.css"
JS_FILE = TEMPLATES_DIR / "main.js"
FAVICON_FILE = ASSETS_DIR / "favicon.svg"
HERO_FILE = ASSETS_DIR / "hero.webp"
OG_IMAGE_FILE = ASSETS_DIR / "og-image.jpg"
BLOG_IMAGES_DIR = ASSETS_DIR / "blog"
BLOG_IMAGE_EXTENSIONS = {".jpg", ".jpeg"}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CURRENCY_CODE_RE = re.compile(r"^[A-Z]{3}$")
# Detecta únicamente una tarifa fija por hora (p. ej. "$35/hora", "$40.50/hora").
SINGLE_HOURLY_PAY_RE = re.compile(r"^\$\s*(\d+(?:\.\d{1,2})?)\s*/\s*hora$", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")

RAW_TOKEN_RE = re.compile(r"\{\{\{\s*([a-zA-Z0-9_]+)\s*\}\}\}")
ESC_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")

VALID_DIFFICULTIES = ("sencilla", "media", "alta")
REQUIRED_CURRENCIES = ("MXN", "BRL", "COP", "ARS", "CLP", "PEN", "EUR", "INR")
DIFFICULTY_LABELS = {
    "sencilla": "Sencilla",
    "media": "Media",
    "alta": "Alta",
}
DIFFICULTY_CLASSES = {
    "sencilla": "badge badge--sencilla",
    "media": "badge badge--media",
    "alta": "badge badge--alta",
}
LOGO_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".svg")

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

MONETIZATION_NOTE = (
    "Cómo ganamos dinero: si te aceptan por un enlace de referido, "
    "la plataforma puede pagarnos una comisión. Eso nunca cambia lo que te pagan a ti."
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
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    try:
        parts = urlsplit(value)
        return parts.scheme == "https" and bool(parts.hostname)
    except ValueError:
        return False


def slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug or "otros"


def parse_pay_top(pay: str | None) -> float | None:
    """Extrae el tope numérico de una paga por hora (p. ej. '$85–110/hora' -> 110.0)."""
    if not isinstance(pay, str) or not re.search(r"/\s*hora\b", pay, re.IGNORECASE):
        return None
    matches = NUMBER_RE.findall(pay)
    if not matches:
        return None
    numbers = [float(m.replace(",", "")) for m in matches]
    return max(numbers)



def parse_pay_low(pay: str | None) -> float | None:
    """Extrae el mínimo numérico de una paga por hora (p. ej. '$85–110/hora' -> 85.0)."""
    if not isinstance(pay, str) or not re.search(r"/\s*hora\b", pay, re.IGNORECASE):
        return None
    matches = NUMBER_RE.findall(pay)
    if not matches:
        return None
    numbers = [float(m.replace(",", "")) for m in matches]
    return min(numbers)


def parse_pay_range(pay: str | None) -> tuple[float | None, float | None] | None:
    """Extrae (mínimo, máximo) de una paga por hora.

    "$85–110/hora" -> (85.0, 110.0); "$35/hora" -> (35.0, 35.0);
    "Hasta $40 USD/hora" -> (None, 40.0) (solo se conoce el tope).
    Devuelve None si la paga no es por hora: por tarea ("$54/tarea"),
    por proyecto, "Varía" o "No publicada". En textos con varias partes
    separadas por ";" solo cuentan los números de los segmentos por hora
    (p. ej. en Terac "$40 USD/hora (anotación); $1,400 por problema
    aceptado" solo cuenta el 40).
    """
    if not isinstance(pay, str):
        return None
    hourly_numbers: list[float] = []
    has_hasta = False
    for segment in pay.split(";"):
        if not re.search(r"/\s*hora\b", segment, re.IGNORECASE):
            continue
        numbers = [float(m.replace(",", "")) for m in NUMBER_RE.findall(segment)]
        if not numbers:
            continue
        if re.search(r"\bhasta\b", segment, re.IGNORECASE):
            has_hasta = True
        hourly_numbers.extend(numbers)
    if not hourly_numbers:
        return None
    if len(hourly_numbers) == 1:
        top = hourly_numbers[0]
        return (None, top) if has_hasta else (top, top)
    return (min(hourly_numbers), max(hourly_numbers))


# Tope de la escala de la barra de paga (v4 "La Nómina"): el máximo del
# catálogo actual es $120/hora, así que la escala $0–$120 no se satura.
PAY_SCALE_MAX = 120.0


def pay_bar_html(pay_low: float | None, pay_top: float | None) -> str:
    """Barra de paga en escala fija $0–$120/hora (v5 "El Radar").

    La barra siempre llena desde $0 hasta el valor: un rol de $120/hora
    llena toda la pista (en v4 quedaba solo un marcador en el extremo
    derecho y se veía rota). El marcador señala la posición del valor.
    Un rango se dibuja igual, hasta su tope. Sin paga no hay barra:
    nunca se inventa un historial.
    """
    if pay_low is None or pay_top is None:
        return ""
    pct = max(0.0, min(100.0, pay_top / PAY_SCALE_MAX * 100.0))
    if pay_low == pay_top:
        label = f"Tarifa de ${pay_top:g} USD por hora"
    else:
        label = f"Rango de paga de ${pay_low:g} a ${pay_top:g} USD por hora"
    return (
        '<div class="pay-bar" role="img" '
        f'aria-label="{html.escape(label, quote=True)}">'
        '<div class="pay-bar-track">'
        f'<span class="pay-bar-fill" style="width: {pct:.2f}%"></span>'
        f'<span class="pay-bar-marker" style="left: {pct:.2f}%"></span>'
        "</div>"
        '<div class="pay-bar-scale" aria-hidden="true">'
        "<span>$0</span><span>$60</span><span>$120</span></div>"
        "</div>"
    )



def format_currency(amount: float) -> str:
    if float(amount).is_integer():
        return f"${int(round(amount)):,}"
    return f"${amount:,.2f}"


def compute_monthly_potential(pay_top: float | None, hours_per_week: Any) -> int | None:
    if pay_top is None or hours_per_week is None:
        return None
    return int(round(pay_top * float(hours_per_week) * 4.33))


def get_initials(name: str) -> str:
    words = [w for w in re.split(r"[\s()/-]+", name.strip()) if w]
    if not words:
        return "IA"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()


def find_platform_logo(platform_id: str) -> str | None:
    """Devuelve el nombre de archivo del logo si existe en src/assets/logos/."""
    if not LOGOS_DIR.exists():
        return None
    for ext in LOGO_EXTENSIONS:
        candidate = LOGOS_DIR / f"{platform_id}{ext}"
        if candidate.is_file():
            return candidate.name
    return None


def render_platform_logo(platform_id: str, platform_name: str, size: int = 40) -> str:
    filename = find_platform_logo(platform_id)
    if filename:
        alt = html.escape(f"Logo de {platform_name}", quote=True)
        src = html.escape(f"/logos/{filename}", quote=True)
        return (
            f'<img class="platform-logo" src="{src}" alt="{alt}" '
            f'width="{size}" height="{size}" loading="lazy">'
        )
    initials = html.escape(get_initials(platform_name))
    return (
        f'<span class="platform-logo platform-logo--fallback" '
        f'style="width:{size}px;height:{size}px;" aria-hidden="true">{initials}</span>'
    )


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


def validate_rates(rates: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(rates, dict):
        return ["data/rates.json debe ser un objeto JSON."]
    if rates.get("base") != "USD":
        errors.append("data/rates.json: 'base' debe ser \"USD\".")
    if not is_valid_date(rates.get("date")):
        errors.append("data/rates.json: 'date' debe ser una fecha válida (AAAA-MM-DD).")
    if not is_non_empty_str(rates.get("source")):
        errors.append("data/rates.json: falta el campo requerido 'source' o está vacío.")
    rates_map = rates.get("rates")
    if not isinstance(rates_map, dict) or not rates_map:
        errors.append("data/rates.json: 'rates' debe ser un objeto no vacío.")
        return errors
    for code in REQUIRED_CURRENCIES:
        if code not in rates_map:
            errors.append(f"data/rates.json: falta la moneda obligatoria '{code}' en 'rates'.")
    for code, value in rates_map.items():
        if not CURRENCY_CODE_RE.match(code):
            errors.append(f"data/rates.json: código de moneda inválido '{code}'.")
        elif not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            errors.append(f"data/rates.json: la tasa de '{code}' debe ser un número positivo.")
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

        pay_range = item.get("pay_range")
        if (is_non_empty_str(pay_range)
                and re.search(r"/\s*hora\b", pay_range, re.IGNORECASE)
                and parse_pay_range(pay_range) is None):
            errors.append(
                f"{prefix} ({pid}): 'pay_range' por hora no es parseable: '{pay_range}'."
            )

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

        prep = item.get("test_prep")
        if prep is not None and (
            not isinstance(prep, list) or not prep or not all(is_non_empty_str(b) for b in prep)
        ):
            errors.append(f"{prefix} ({pid}): 'test_prep' debe ser una lista no vacía de textos.")
        guide = item.get("test_prep_guide")
        if guide is not None and not is_non_empty_str(guide):
            errors.append(f"{prefix} ({pid}): 'test_prep_guide' debe ser un slug de guía.")
        if (prep is None) != (guide is None):
            errors.append(f"{prefix} ({pid}): 'test_prep' y 'test_prep_guide' van juntos.")

        countries = item.get("eligible_countries")
        if countries is not None and (
            not isinstance(countries, list)
            or not all(isinstance(c, str) and len(c) == 2 and c.isupper() for c in countries)
        ):
            errors.append(f"{prefix} ({pid}): 'eligible_countries' debe ser una lista de códigos ISO de 2 letras en mayúsculas.")
        if mx is True and (not isinstance(countries, list) or "MX" not in countries):
            errors.append(f"{prefix} ({pid}): con mexico_eligible true, 'eligible_countries' debe incluir 'MX'.")
        if mx is False and isinstance(countries, list) and "MX" in countries:
            errors.append(f"{prefix} ({pid}): con mexico_eligible false, 'eligible_countries' no debe incluir 'MX'.")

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

        for field in ("title", "platform", "platform_id", "location", "type", "summary", "source"):
            if not is_non_empty_str(item.get(field)):
                errors.append(f"{prefix} ({rid}): falta el campo requerido '{field}'.")

        difficulty = item.get("difficulty")
        if difficulty not in VALID_DIFFICULTIES:
            errors.append(
                f"{prefix} ({rid}): 'difficulty' debe ser una de {', '.join(VALID_DIFFICULTIES)}."
            )

        hours = item.get("hours_per_week")
        if hours is not None:
            if isinstance(hours, bool) or not isinstance(hours, (int, float)) or hours <= 0:
                errors.append(
                    f"{prefix} ({rid}): 'hours_per_week' debe ser un número positivo o null."
                )

        pid = item.get("platform_id")
        if is_non_empty_str(pid) and pid not in platform_ids:
            errors.append(f"{prefix} ({rid}): 'platform_id' '{pid}' no existe en platforms.json.")

        if "pay" not in item:
            errors.append(f"{prefix} ({rid}): falta el campo requerido 'pay' (puede ser null).")
        else:
            pay = item.get("pay")
            if pay is not None and not is_non_empty_str(pay):
                errors.append(f"{prefix} ({rid}): 'pay' debe ser texto no vacío o null.")
            if (is_non_empty_str(pay)
                    and re.search(r"/\s*hora\b", pay, re.IGNORECASE)
                    and parse_pay_range(pay) is None):
                errors.append(f"{prefix} ({rid}): 'pay' por hora no es parseable: '{pay}'.")

        pay_note = item.get("pay_note")
        if pay_note is not None and not isinstance(pay_note, str):
            errors.append(f"{prefix} ({rid}): 'pay_note' debe ser texto o null.")

        if not is_https_url(item.get("url")):
            errors.append(f"{prefix} ({rid}): 'url' debe ser una URL https:// válida.")

        ref = item.get("referral_url")
        if ref is not None and not is_https_url(ref):
            errors.append(f"{prefix} ({rid}): 'referral_url' debe ser null o una URL https:// válida.")

        if not isinstance(item.get("mexico_eligible"), bool):
            errors.append(f"{prefix} ({rid}): 'mexico_eligible' debe ser booleano.")

        if not is_valid_date(item.get("first_seen")):
            errors.append(f"{prefix} ({rid}): 'first_seen' debe tener formato AAAA-MM-DD.")

        if not is_valid_date(item.get("last_verified")):
            errors.append(f"{prefix} ({rid}): 'last_verified' debe tener formato AAAA-MM-DD.")

        for opt_date in ("published", "closes", "closed_on"):
            val = item.get(opt_date)
            if val is not None and not is_valid_date(val):
                errors.append(f"{prefix} ({rid}): '{opt_date}' debe ser null o AAAA-MM-DD.")

        if item.get("status") not in ("open", "closed"):
            errors.append(f"{prefix} ({rid}): 'status' debe ser 'open' o 'closed'.")

        # Regla de frescura (P2-6): un rol cerrado exige la evidencia del
        # cierre; un rol abierto no debe llevar campos de cierre.
        if item.get("status") == "closed":
            if not is_non_empty_str(item.get("closed_reason")):
                errors.append(
                    f"{prefix} ({rid}): un rol cerrado requiere 'closed_reason' "
                    "con la evidencia del cierre."
                )
        elif item.get("status") == "open":
            if item.get("closed_on") is not None or item.get("closed_reason") is not None:
                errors.append(
                    f"{prefix} ({rid}): un rol abierto no debe llevar "
                    "'closed_on' ni 'closed_reason'."
                )

    return errors


def validate_glossary(
    glossary: Any, roles: list[dict[str, Any]], post_slugs: set[str]
) -> list[str]:
    """Valida data/glossary.json contra los roles abiertos y las guías publicadas.

    Cada término debe tener al menos un rol abierto o una guía publicada
    relacionada (un glosario sin uso real en el sitio no orienta a nadie).
    Los enlaces relacionados se validan: un rol cerrado o una guía en
    borrador no existen como destino.
    """
    errors: list[str] = []
    if not isinstance(glossary, list):
        return ["data/glossary.json debe ser un arreglo JSON."]
    if not glossary:
        return ["data/glossary.json no puede estar vacío."]

    open_role_ids = {
        r["id"] for r in roles
        if isinstance(r, dict) and r.get("status") == "open" and r.get("mexico_eligible") is True
    }
    seen_ids: set[str] = set()
    for idx, item in enumerate(glossary):
        prefix = f"glossary.json[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: debe ser un objeto JSON.")
            continue
        gid = item.get("id")
        if not is_non_empty_str(gid) or not SLUG_ID_RE.match(gid):
            errors.append(f"{prefix}: 'id' debe ser un slug válido en minúsculas.")
        elif gid in seen_ids:
            errors.append(f"{prefix}: 'id' duplicado '{gid}'.")
        else:
            seen_ids.add(gid)
        if not is_non_empty_str(item.get("term")):
            errors.append(f"{prefix} ({gid}): falta el campo requerido 'term'.")
        term_es = item.get("term_es")
        if term_es is not None and not is_non_empty_str(term_es):
            errors.append(f"{prefix} ({gid}): 'term_es' debe ser texto no vacío o null.")
        if not is_non_empty_str(item.get("definition")):
            errors.append(f"{prefix} ({gid}): falta el campo requerido 'definition'.")
        if not is_non_empty_str(item.get("example")):
            errors.append(f"{prefix} ({gid}): falta el campo requerido 'example'.")
        related_roles = item.get("related_roles")
        if not isinstance(related_roles, list) or not all(
            isinstance(r, str) for r in related_roles
        ):
            errors.append(f"{prefix} ({gid}): 'related_roles' debe ser una lista de textos.")
            related_roles = []
        for rid in related_roles:
            if rid not in open_role_ids:
                errors.append(
                    f"{prefix} ({gid}): 'related_roles' apunta a un rol "
                    f"inexistente o no abierto: '{rid}'."
                )
        related_posts = item.get("related_posts")
        if not isinstance(related_posts, list) or not all(
            isinstance(p, str) for p in related_posts
        ):
            errors.append(f"{prefix} ({gid}): 'related_posts' debe ser una lista de textos.")
            related_posts = []
        for slug in related_posts:
            if slug not in post_slugs:
                errors.append(
                    f"{prefix} ({gid}): 'related_posts' apunta a una guía "
                    f"inexistente o en borrador: '{slug}'."
                )
        if not related_roles and not related_posts:
            errors.append(
                f"{prefix} ({gid}): el término no tiene ningún rol abierto ni "
                "guía publicada relacionada."
            )
    return errors


def validate_jsonschema(data: Any, schema_path: Path, label: str) -> list[str]:
    """Valida `data` contra un esquema JSON Schema; devuelve los errores.

    Segunda capa de validación además de validate_roles/validate_platforms:
    el esquema es el contrato formal de los datos (ver DATA_SCHEMA.md).
    Si el paquete `jsonschema` no está instalado, se omite con una
    advertencia y el build sigue siendo solo-stdlib.
    """
    try:
        import jsonschema
    except ImportError:
        print(
            f"Advertencia: 'jsonschema' no instalado; se omite la validación "
            f"de esquema de {label} (pip install jsonschema).",
            file=sys.stderr,
        )
        return []
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{label}: no se pudo leer el esquema {schema_path}: {exc}"]
    validator = jsonschema.Draft202012Validator(schema)
    errors = []
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        path = ".".join(str(p) for p in err.absolute_path)
        errors.append(f"{label}: {path or '(raíz)'}: {err.message}")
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


# Frescura (P2-6): días sin re-verificar a partir de los cuales un rol se
# marca como desactualizado en su página de detalle.
STALE_DAYS = 30


def freshness_label(role: dict[str, Any], today: date | None = None) -> tuple[str, str]:
    """Etiqueta de frescura de un rol (P2-6). Devuelve (date_iso, date_label).

    Con fecha de publicación se muestra esa; si no, la última verificación
    en forma relativa ("Verificado hoy" / "hace 1 día" / "hace N días")
    con la fecha absoluta entre paréntesis. Sin 'last_verified' se usa
    'first_seen': la última fecha en la que se sabe que el rol se vio.
    """
    if role.get("published"):
        return role["published"], f"Publicado el {format_date_es(role['published'])}"
    verified = role.get("last_verified") or role["first_seen"]
    ref = today or date.today()
    days = (ref - date.fromisoformat(verified)).days
    absolute = format_date_es(verified)
    if days <= 0:
        relative = "Verificado hoy"
    elif days == 1:
        relative = "Verificado hace 1 día"
    else:
        relative = f"Verificado hace {days} días"
    return verified, f"{relative} ({absolute})"


def is_stale(role: dict[str, Any], today: date | None = None) -> bool:
    """True si el rol lleva más de STALE_DAYS sin re-verificarse (P2-6)."""
    verified = role.get("last_verified") or role.get("first_seen")
    if not verified:
        return False
    ref = today or date.today()
    return (ref - date.fromisoformat(verified)).days > STALE_DAYS


def build_job_posting_jsonld(role: dict[str, Any], platform: dict[str, Any] | None = None) -> str:
    """Genera el bloque JSON-LD JobPosting solo para roles con paga publicada.

    La URL es la misma del botón "Aplicar" (role_apply_url): nunca un
    agregador competidor.
    """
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
        "url": role_apply_url(role, platform),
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

    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def whatsapp_share_url(text: str, path: str, domain: str = "trabajaia.com") -> str:
    """Enlace wa.me para compartir una página (P1-13).

    El mensaje es el título + la URL canónica de la página. Se codifica
    entero: compartir enlaza a nuestra página de detalle, nunca a la
    página externa de aplicar.
    """
    message = f"{text} https://{domain}{path}"
    return f"https://wa.me/?text={quote(message, safe='')}"


def build_breadcrumb_jsonld(items: list[tuple[str, str]], domain: str) -> str:
    """JSON-LD BreadcrumbList. items: (nombre, ruta relativa)."""
    payload: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": name,
                "item": f"https://{domain}{path}",
            }
            for i, (name, path) in enumerate(items)
        ],
    }
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


# Preguntas y respuestas visibles de la home (src/templates/index.html).
# El texto debe coincidir con lo que ve el visitante; la respuesta de paga
# es dinámica (faq_pay) y se construye igual en ambos lados.
FAQ_ITEMS: list[tuple[str, str]] = [
    ("¿Qué son los trabajos de entrenamiento de IA?",
     "Son proyectos para enseñar y probar modelos de IA. Puedes calificar o "
     "reescribir respuestas, anotar texto, imágenes o audio, redactar "
     "instrucciones o aportar una revisión especializada."),
    ("¿Cuánto pagan?",
     "{faq_pay} La tarifa depende del proyecto y de la plataforma. "
     "El máximo publicado no garantiza ingresos."),
    ("¿Puedo conseguir uno sin experiencia?",
     "Sí. Varios roles piden leer con atención y escribir con claridad. "
     "Casi todas las plataformas ponen una evaluación antes del trabajo pagado."),
    ("¿Son remotos?",
     "Casi todos son remotos y en tu propio horario. Todos los roles de este "
     "sitio son elegibles desde México."),
    ("¿Cómo aplico?",
     "Cada rol enlaza a la página de su plataforma, donde te postulas y donde "
     "te pagan. Postularse es gratis."),
]


def build_faq_jsonld(faq_pay: str) -> str:
    """Genera el bloque JSON-LD FAQPage de la home con las 5 preguntas visibles."""
    payload: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": answer.format(faq_pay=faq_pay),
                },
            }
            for question, answer in FAQ_ITEMS
        ],
    }
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def role_filter_data(role: dict[str, Any]) -> dict[str, str]:
    """Campos compartidos por los filtros del catálogo y el recomendador."""
    return {
        "id": role["id"],
        "platform": role["platform"],
        "difficulty": role["difficulty"],
        "type": role["type"],
        "hasPay": "true" if role.get("pay") else "false",
        "payTop": str(top) if (top := parse_pay_top(role.get("pay"))) is not None else "",
        "firstSeen": role["first_seen"],
        "search": " ".join([role["title"], role["platform"], role["type"],
                            role["summary"], DIFFICULTY_LABELS[role["difficulty"]]]),
        "description": f"{role['title']} {role['summary']}",
    }


def jpeg_dimensions(path: Path) -> tuple[int, int] | None:
    """Lee (ancho, alto) de un JPEG sin dependencias (marcador SOF0/SOF1/SOF2).

    Se usa para las dimensiones reales de la imagen de cada post, que van
    en los metadatos og:image:width/height de su página.
    """
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2
            height = int.from_bytes(data[i + 5:i + 7], "big")
            width = int.from_bytes(data[i + 7:i + 9], "big")
            return width, height
        if marker == 0xDA:  # SOS: empieza el escaneo, no hay más SOF
            return None
        length = int.from_bytes(data[i + 2:i + 4], "big")
        i += 2 + length
    return None


def parse_post_file(path: Path) -> tuple[dict[str, Any], str]:
    """Devuelve (frontmatter, cuerpo Markdown) de un post de data/posts/.

    El frontmatter es YAML mínimo: una clave por línea (`clave: valor`),
    con valores entre comillas, `null` o listas JSON (`tags: ["a", "b"]`).
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("el archivo no empieza con frontmatter '---'")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter sin cierre '---'")
    raw = text[4:end]
    body = text[end + 4:].lstrip("\n")
    frontmatter: dict[str, Any] = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"línea de frontmatter sin ':': {line!r}")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if key in frontmatter:
            raise ValueError(f"clave de frontmatter duplicada: {key}")
        if value in ("null", "~"):
            frontmatter[key] = None
        elif value.startswith("[") and value.endswith("]"):
            try:
                frontmatter[key] = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError(f"lista inválida en {key}: {value!r}") from exc
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'"):
            frontmatter[key] = value[1:-1]
        else:
            frontmatter[key] = value
    return frontmatter, body


def render_post_markdown(md_text: str) -> str:
    """Convierte el cuerpo Markdown de un post a HTML (tablas incluidas).

    El paquete `markdown` es una dependencia justificada del blog
    (escribir un renderizador propio sería reinventar la rueda y
    rompería las tablas de comparativa de paga). Ver docs/ARCHITECTURE.md.
    """
    try:
        import markdown
    except ImportError as exc:
        raise ValueError(
            "falta el paquete 'markdown' (pip install markdown) para generar el blog"
        ) from exc
    return markdown.markdown(md_text, extensions=["tables"])


def load_posts(
    posts_dir: Path, platforms_by_id: dict[str, str]
) -> tuple[list[dict[str, Any]], list[str], int]:
    """Carga y valida los posts de data/posts/*.md.

    Devuelve (posts ordenados por fecha descendente, errores, borradores).
    Un post con `draft: true` en el frontmatter es un borrador: se excluye
    del build sin validarlo (sirve para escribir la siguiente tanda sin
    bloquear los despliegues). Un post con puntos por revisar
    (<!-- REVISAR: -->) es un error: no se publica contenido con
    preguntas abiertas.
    """
    errors: list[str] = []
    posts: list[dict[str, Any]] = []
    drafts = 0
    if not posts_dir.is_dir():
        return posts, errors, drafts
    seen_slugs: set[str] = set()
    for path in sorted(posts_dir.glob("*.md")):
        label = f"posts/{path.name}"
        try:
            frontmatter, body = parse_post_file(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
            continue
        if str(frontmatter.get("draft", "")).strip().lower() == "true":
            drafts += 1
            continue
        file_errors: list[str] = []
        slug = frontmatter.get("slug")
        if not isinstance(slug, str) or not SLUG_ID_RE.fullmatch(slug):
            file_errors.append("slug inválido o ausente")
        elif slug != path.stem:
            file_errors.append(f"el slug '{slug}' no coincide con el nombre del archivo")
        elif slug in seen_slugs:
            file_errors.append(f"slug duplicado '{slug}'")
        else:
            seen_slugs.add(slug)
        for field in ("title", "description", "author"):
            value = frontmatter.get(field)
            if not isinstance(value, str) or not value.strip():
                file_errors.append(f"campo '{field}' vacío o ausente")
        date_value = frontmatter.get("date")
        if not isinstance(date_value, str) or not DATE_RE.fullmatch(date_value):
            file_errors.append("fecha inválida (usa AAAA-MM-DD)")
        else:
            try:
                date.fromisoformat(date_value)
            except ValueError:
                file_errors.append(f"fecha no existe: {date_value}")
        platform = frontmatter.get("platform")
        if platform is not None and platform not in platforms_by_id:
            file_errors.append(f"plataforma desconocida: {platform!r}")
        tags = frontmatter.get("tags")
        if tags is not None and (
            not isinstance(tags, list) or not all(isinstance(t, str) for t in tags)
        ):
            file_errors.append("'tags' debe ser una lista de textos")
        image = frontmatter.get("image")
        image_alt = frontmatter.get("image_alt")
        image_credit = frontmatter.get("image_credit")
        image_width = image_height = None
        if image is not None:
            if not isinstance(image, str) or not image.strip() or "/" in image or "\\" in image:
                file_errors.append("'image' debe ser solo el nombre del archivo (sin rutas)")
            elif not (BLOG_IMAGES_DIR / image).is_file():
                file_errors.append(f"imagen no encontrada en src/assets/blog/: {image!r}")
            else:
                dims = jpeg_dimensions(BLOG_IMAGES_DIR / image)
                if dims is None:
                    file_errors.append(f"no se pudo leer las dimensiones del JPEG: {image!r}")
                else:
                    image_width, image_height = dims
            if not isinstance(image_alt, str) or not image_alt.strip():
                file_errors.append("'image_alt' es obligatorio cuando el post tiene imagen")
        if image_credit is not None and not isinstance(image_credit, str):
            file_errors.append("'image_credit' debe ser texto")
        if not body.strip():
            file_errors.append("cuerpo vacío")
        if "<!-- REVISAR:" in body:
            count = body.count("<!-- REVISAR:")
            file_errors.append(
                f"tiene {count} punto(s) por revisar (<!-- REVISAR: -->) — resuélvelos antes de publicar"
            )
        if file_errors:
            errors.extend(f"{label}: {msg}" for msg in file_errors)
            continue
        posts.append(
            {
                **frontmatter,
                "platform_name": platforms_by_id.get(platform, "") if platform else "",
                "body_html": render_post_markdown(body),
                "date_label": format_date_es(date_value),
                "image_url": f"/blog/{image}" if image else "",
                "image_width": image_width,
                "image_height": image_height,
            }
        )
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts, errors, drafts


def build_post_jsonld(post: dict[str, Any], domain: str) -> str:
    """JSON-LD BlogPosting de un post (mismo patrón que los roles)."""
    payload = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "datePublished": post["date"],
        "author": {"@type": "Person", "name": post["author"]},
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": f"https://{domain}/guias/{post['slug']}",
        },
    }
    if post.get("image_url"):
        payload["image"] = f"https://{domain}{post['image_url']}"
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def render_post_card(template: str, post: dict[str, Any]) -> str:
    platform_html = ""
    if post.get("platform_name"):
        platform_html = (
            f' · <a href="/plataformas/{html.escape(post["platform"], quote=True)}">'
            f"{html.escape(post['platform_name'])}</a>"
        )
    tags_html = ""
    if post.get("tags"):
        items = "".join(
            f'<li class="tag">{html.escape(tag)}</li>' for tag in post["tags"]
        )
        tags_html = f'<ul class="tags-list">{items}</ul>'
    image_html = ""
    if post.get("image_url"):
        image_html = (
            f'<img class="post-card-image" src="{html.escape(post["image_url"], quote=True)}" '
            f'alt="{html.escape(post.get("image_alt", ""), quote=True)}" '
            'loading="lazy" decoding="async">'
        )
    return render_template(
        template,
        {
            "slug": post["slug"],
            "title": post["title"],
            "description": post["description"],
            "date_label": post["date_label"],
            "date_iso": post["date"],
            "platform_html": platform_html,
            "tags_html": tags_html,
            "image_html": image_html,
        },
    )


# Agregadores competidores de empleo de IA: ningún botón "Aplicar" ni
# URL de JobPosting puede apuntar a ellos (regla durable 2 dic 2026:
# nunca regalar tráfico). Si la URL de origen de un rol es de un
# agregador, el botón usa la página de aplicación propia de la
# plataforma (con referido donde exista).
COMPETITOR_AGGREGATORS = frozenset({
    "aitrainer.work",
    "aitrainerhq.com",
    "aitrainer.jobs",
    "aitraining.jobs",
    "remotive.com",
    "talent.com",
    "humanswanted.io",
    "robottraining.jobs",
})


def _is_aggregator_url(url: str | None) -> bool:
    """True si la URL pertenece a un agregador competidor."""
    if not url:
        return False
    host = urlsplit(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host in COMPETITOR_AGGREGATORS


def role_apply_url(role: dict[str, Any], platform: dict[str, Any] | None = None) -> str:
    """URL del botón "Aplicar" de una tarjeta de rol.

    Orden de preferencia: referral propio del rol → referral de la
    plataforma → URL original del rol (la vacante específica) →
    apply de la plataforma (página general). La URL original va antes
    que el apply genérico: sin referido, el lector llega a la vacante
    exacta en vez de a un tablero general (y el referido es $0 en
    ambos casos).

    Regla durable (2 dic 2026): si la URL original es de un agregador
    competidor, se ignora y se usa la página de aplicación propia de la
    plataforma. `role["url"]` se conserva como procedencia en data/
    (el sync diario deduplica por esa URL), pero nunca se expone.
    """
    if role.get("referral_url"):
        return role["referral_url"]
    if platform and platform.get("referral_url"):
        return platform["referral_url"]
    if role.get("url") and not _is_aggregator_url(role["url"]):
        return role["url"]
    if platform and platform.get("apply_url"):
        return platform["apply_url"]
    return role["url"]


def platform_target_url(platform: dict[str, Any]) -> str:
    """URL del botón "Postularme" de una plataforma.

    Referido propio si existe; si no, la página de aplicación propia.
    Si el apply registrado fuera de un agregador competidor, se usa el
    sitio oficial (también propio) en su lugar.
    """
    if platform.get("referral_url"):
        return platform["referral_url"]
    apply_url = platform.get("apply_url") or ""
    if apply_url and not _is_aggregator_url(apply_url):
        return apply_url
    website = platform.get("website") or ""
    if website and not _is_aggregator_url(website):
        return website
    return apply_url


def role_monthly_html(pay_top: float | None, hours_per_week: Any) -> str:
    """Línea de proyección mensual de un rol.

    La proyección siempre se calcula a unas horas concretas: las del rol
    si las publica, 25 h/semana si no. Sin horas publicadas se marca
    como estimado (P0-5): sin la marca, "· 25 h/semana" se lee como dato
    del rol. El slider de horas del recibo (main.js) recalcula el valor
    y oculta la marca al elegir horas.
    """
    hours_known = hours_per_week is not None
    hours = hours_per_week if hours_known else 25
    monthly = compute_monthly_potential(pay_top, hours)
    if monthly is None:
        return ""
    hours_str = str(int(hours)) if float(hours).is_integer() else str(hours)
    estimate_html = (
        "" if hours_known else '<span class="monthly-estimate">estimado a </span>'
    )
    # La unidad "· N h/semana" va en un span nowrap: sin él, en las filas
    # del libro mayor quedaba "· 25" al final de una línea y "h/semana"
    # al inicio de la siguiente. El "·" va dentro del span para que no
    # quede colgando al final de la línea del mensual.
    return (
        f'<p class="role-monthly">'
        f"Hasta <strong class=\"monthly-value\">{format_currency(monthly)} USD/mes</strong>"
        f" aprox. <span class=\"monthly-unit\">· {estimate_html}<span class=\"monthly-hours\">{html.escape(hours_str)}</span> h/semana</span>"
        f"</p>"
    )


COUNTRIES = (
    ("MX", "México", "mexico"),
    ("CO", "Colombia", "colombia"),
    ("AR", "Argentina", "argentina"),
    ("CL", "Chile", "chile"),
    ("PE", "Perú", "peru"),
)


def platform_trust_html(platform: dict[str, Any], role_count: int) -> str:
    """Sección "¿Es confiable?" de la página de plataforma (P1-7).

    Solo afirma lo verificado en nuestro tablero: roles listados, paga
    publicada y elegibilidad desde México. Nunca dice que una plataforma
    es "100 % segura": la verificación completa está en la guía
    anti-estafa, que es el enlace de salida de esta sección.
    """
    name = platform["name"]
    mx = platform["mexico_eligible"]
    if role_count > 0 and mx is True:
        roles_label = "1 rol abierto" if role_count == 1 else f"{role_count} roles abiertos"
        verdict = (
            f"Según lo que verificamos en nuestro tablero: {name} tiene {roles_label} "
            "elegibles desde México y publica su rango de paga. Eso no es una "
            "garantía: verifica siempre la publicación original antes de dar tus datos."
        )
    elif role_count > 0:
        roles_label = "1 rol abierto" if role_count == 1 else f"{role_count} roles abiertos"
        verdict = (
            f"{name} tiene {roles_label} listados en nuestro tablero, pero su "
            "elegibilidad desde México no está confirmada: verifica en su sitio "
            "oficial antes de postularte."
        )
    else:
        verdict = (
            f"No tenemos roles abiertos listados de {name} hoy. Verifica la "
            "publicación original en su sitio oficial y la guía anti-estafa "
            "antes de dar tus datos."
        )
    pay_label = platform.get("pay_range") or "No publica un rango de paga en nuestro tablero"
    mx_label = "Sí" if mx is True else "Sin confirmar"
    return (
        '<div class="detail-notes">'
        f"<h2>¿Es confiable {html.escape(name)}?</h2>"
        f"<p>{html.escape(verdict)}</p>"
        "<ul>"
        f"<li>Roles abiertos listados: {role_count}</li>"
        f"<li>Paga publicada: {html.escape(pay_label)}</li>"
        f"<li>Acepta México: {mx_label}</li>"
        "</ul>"
        "<p>Antes de dar tus datos, lee la guía: "
        '<a href="/guias/como-saber-si-una-plataforma-de-ia-es-confiable">'
        "Cómo saber si una plataforma de entrenamiento de IA es confiable "
        "(y cómo detectar estafas)</a>. La regla de oro: ninguna plataforma "
        "legítima te pide dinero para trabajar.</p>"
        "</div>"
    )


def render_role_card(template: str, role: dict[str, Any], platform: dict[str, Any] | None = None) -> str:
    pay = role.get("pay")
    pay_note = role.get("pay_note")
    pay_top = parse_pay_top(pay)
    pay_low = parse_pay_low(pay)
    has_pay = bool(pay)

    if has_pay and pay_top is not None:
        pay_display = f"Hasta {format_currency(pay_top)} USD/hora"
        pay_class = "role-pay role-pay--known"
    elif has_pay:
        pay_display = str(pay)
        pay_class = "role-pay role-pay--known"
    else:
        pay_display = "Paga no publicada"
        pay_class = "role-pay role-pay--unknown"

    pay_note_html = ""
    if not has_pay and pay_note:
        pay_note_html = f'<p class="role-pay-note">{html.escape(pay_note)}</p>'

    monthly_html = role_monthly_html(pay_top, role.get("hours_per_week"))
    monthly = compute_monthly_potential(
        pay_top,
        role.get("hours_per_week") if role.get("hours_per_week") is not None else 25,
    )

    difficulty = role["difficulty"]
    difficulty_label = DIFFICULTY_LABELS[difficulty]
    difficulty_class = DIFFICULTY_CLASSES[difficulty]

    no_exp_tag_html = ""
    if difficulty == "sencilla":
        no_exp_tag_html = '<li class="tag tag--entry">Sin experiencia · ideal para empezar</li>'

    if role.get("published"):
        date_label = f"Publicado el {format_date_es(role['published'])}"
        date_iso = role["published"]
    else:
        date_iso, date_label = freshness_label(role)

    closes_html = ""
    if role.get("closes"):
        closes_html = (
            f'<span class="role-date-sep" aria-hidden="true">|</span>'
            f'<span>Cierra el <time datetime="{html.escape(role["closes"], quote=True)}">'
            f'{html.escape(format_date_es(role["closes"]))}</time></span>'
        )

    filter_data = role_filter_data(role)

    return render_template(
        template,
        {
            "id": role["id"],
            "title": role["title"],
            "platform": role["platform"],
            "platform_id": role["platform_id"],
            "platform_url": f"/plataformas/{role['platform_id']}",
            "logo_html": render_platform_logo(role["platform_id"], role["platform"], size=40),
            "type": role["type"],
            "type_url": f"/categorias/{slugify(role['type'])}",
            "location": role["location"],
            "has_pay": filter_data["hasPay"],
            "pay_top": filter_data["payTop"],
            "first_seen": filter_data["firstSeen"],
            "monthly_usd": str(monthly) if monthly is not None else "",
            "description": filter_data["description"],
            "pay_display": pay_display,
            "pay_class": pay_class,
            "pay_bar_html": pay_bar_html(pay_low, pay_top),
            "pay_note_html": pay_note_html,
            "monthly_html": monthly_html,
            "difficulty": difficulty,
            "difficulty_label": difficulty_label,
            "difficulty_class": difficulty_class,
            "no_exp_tag_html": no_exp_tag_html,
            "summary": role["summary"],
            "search_blob": filter_data["search"],
            "date_iso": date_iso,
            "date_label": date_label,
            "closes_html": closes_html,
            "url": role_apply_url(role, platform),
            "share_url": whatsapp_share_url(
                f"{role['title']} — {role['platform']}"
                + (f" · {pay_display}" if has_pay else "")
                + " — TrabajaIA",
                f"/empleos/{role['id']}/",
            ),
            "jsonld_html": build_job_posting_jsonld(role, platform),
        },
    )


def render_role_detail(
    template: str,
    role: dict[str, Any],
    platform: dict[str, Any] | None,
    related_roles: list[dict[str, Any]],
    related_posts: list[dict[str, Any]],
    domain: str,
    test_prep_html: str = "",
) -> str:
    """Página de detalle de un rol (/empleos/<slug>/, P1-1).

    Datos del rol + cómo aplicar + roles y guías relacionados. La
    preparación para la prueba vive en su propio bloque (P1-10); aquí
    no se inventa contenido de preparación.
    """
    pay = role.get("pay")
    pay_top = parse_pay_top(pay)
    pay_low = parse_pay_low(pay)
    has_pay = bool(pay)
    if has_pay and pay_top is not None:
        pay_display = f"Hasta {format_currency(pay_top)} USD/hora"
        pay_class = "role-pay role-pay--known"
    elif has_pay:
        pay_display = str(pay)
        pay_class = "role-pay role-pay--known"
    else:
        pay_display = "Paga no publicada"
        pay_class = "role-pay role-pay--unknown"

    pay_note_html = ""
    if not has_pay and role.get("pay_note"):
        pay_note_html = f'<p class="role-pay-note">{html.escape(role["pay_note"])}</p>'

    difficulty = role["difficulty"]
    if role.get("published"):
        date_label = f"Publicado el {format_date_es(role['published'])}"
        date_iso = role["published"]
    else:
        date_iso, date_label = freshness_label(role)
    closes_html = ""
    if role.get("closes"):
        closes_html = (
            f'<span class="role-date-sep" aria-hidden="true">|</span>'
            f'<span>Cierra el <time datetime="{html.escape(role["closes"], quote=True)}">'
            f'{html.escape(format_date_es(role["closes"]))}</time></span>'
        )

    # Aviso honesto de frescura (P2-6): un rol sin re-verificar en más de
    # 30 días sigue listado (nunca se cierra sin verificación), pero se
    # advierte que conviene confirmar que sigue abierto.
    stale_html = ""
    if is_stale(role):
        stale_html = (
            '<p class="role-stale">Lleva más de 30 días sin re-verificar: '
            "confirma que sigue abierto en la publicación original antes de aplicar.</p>"
        )

    hours = role.get("hours_per_week")
    if hours is None:
        hours_label = "Horas no publicadas"
    else:
        hours_str = str(int(hours)) if float(hours).is_integer() else str(hours)
        hours_label = f"{hours_str} h/semana"

    related_roles_html = ""
    if related_roles:
        items = "".join(
            f'<li><a href="/empleos/{html.escape(r["id"], quote=True)}/">{html.escape(r["title"])}</a>'
            f" — {html.escape(r['platform'])} · {html.escape(str(r.get('pay') or 'paga no publicada'))}</li>"
            for r in related_roles
        )
        related_roles_html = (
            '<section class="detail-related" aria-labelledby="titulo-relacionados">'
            '<h2 id="titulo-relacionados">Roles relacionados</h2>'
            f"<ul>{items}</ul>"
            "</section>"
        )

    related_posts_html = ""
    if related_posts:
        items = "".join(
            f'<li><a href="/guias/{html.escape(p["slug"], quote=True)}">{html.escape(p["title"])}</a>'
            f" — {html.escape(p['date_label'])}</li>"
            for p in related_posts
        )
        related_posts_html = (
            '<section class="detail-related" aria-labelledby="titulo-guias">'
            '<h2 id="titulo-guias">Guías relacionadas</h2>'
            f"<ul>{items}</ul>"
            "</section>"
        )

    platform_name = role["platform"]
    jsonld_html = (
        build_job_posting_jsonld(role, platform)
        + "\n"
        + build_breadcrumb_jsonld(
            [
                ("Inicio", "/"),
                ("Empleos", "/empleos/"),
                (role["title"], f"/empleos/{role['id']}/"),
            ],
            domain,
        )
    )

    return render_template(
        template,
        {
            "id": role["id"],
            "title": role["title"],
            "platform": platform_name,
            "platform_id": role["platform_id"],
            "platform_url": f"/plataformas/{role['platform_id']}",
            "logo_html": render_platform_logo(role["platform_id"], platform_name, size=56),
            "type": role["type"],
            "type_url": f"/categorias/{slugify(role['type'])}",
            "location": role["location"],
            "hours_label": hours_label,
            "pay_display": pay_display,
            "pay_class": pay_class,
            "pay_bar_html": pay_bar_html(pay_low, pay_top),
            "pay_note_html": pay_note_html,
            "monthly_html": role_monthly_html(pay_top, hours),
            "difficulty_label": DIFFICULTY_LABELS[difficulty],
            "difficulty_class": DIFFICULTY_CLASSES[difficulty],
            "summary": role["summary"],
            "date_iso": date_iso,
            "date_label": date_label,
            "closes_html": closes_html,
            "stale_html": stale_html,
            "apply_url": role_apply_url(role, platform),
            "test_prep_html": test_prep_html,
            "share_url": whatsapp_share_url(
                f"{role['title']} — {platform_name}"
                + (f" · {pay_display}" if has_pay else "")
                + " — TrabajaIA",
                f"/empleos/{role['id']}/",
                domain,
            ),
            "monetization_note": MONETIZATION_NOTE,
            "related_roles_html": related_roles_html,
            "related_posts_html": related_posts_html,
            "jsonld_html": jsonld_html,
        },
    )


def format_pay_range_display(pay_range: tuple[float | None, float | None]) -> str:
    """Texto de una paga por hora: rango completo o "Hasta $X" si solo hay tope."""
    low, top = pay_range
    if low is None:
        return f"Hasta {format_currency(top)} USD/hora"
    if low == top:
        return f"{format_currency(low)} USD/hora"
    return f"{format_currency(low)}–{format_currency(top)} USD/hora"


def build_calculator_role_rows(
    roles: list[dict[str, Any]], platform_by_id: dict[str, dict[str, Any]]
) -> tuple[str, str]:
    """Filas de la tabla de roles de la calculadora.

    Devuelve (filas_con_paga, filas_sin_paga): los roles con paga por hora,
    ordenados por tope descendente, con el mensual estimado a 10/20/40
    h/semana calculado en el build; los roles sin paga van aparte, sin
    ninguna cifra (nunca se inventa una paga). La paga por tarea nunca se
    convierte a por hora: un rol con paga por tarea no tiene rango por hora
    y cae en la lista sin paga.
    """
    paid_rows: list[str] = []
    unpaid_rows: list[str] = []
    paid = [r for r in roles if parse_pay_range(r.get("pay")) is not None]
    paid.sort(key=lambda r: parse_pay_top(r.get("pay")) or 0.0, reverse=True)
    for role in paid:
        low, top = parse_pay_range(role["pay"])  # type: ignore[arg-type]
        assert top is not None
        monthly_cells = "".join(
            f"<td>{format_currency(monthly)} USD/mes</td>"
            if (monthly := compute_monthly_potential(top, hours)) is not None
            else "<td>—</td>"
            for hours in (10, 20, 40)
        )
        paid_rows.append(
            "<tr>"
            f"<td><a href=\"/empleos/{html.escape(role['id'], quote=True)}/\">"
            f"{html.escape(role['title'])}</a></td>"
            f"<td>{html.escape(role['platform'])}</td>"
            f"<td>{html.escape(DIFFICULTY_LABELS[role['difficulty']])}</td>"
            f"<td>{html.escape(role['pay'])}</td>"
            f"{monthly_cells}"
            f"<td><a href=\"{html.escape(role_apply_url(role, platform_by_id.get(role['platform_id'])), quote=True)}\" "
            f"target=\"_blank\" rel=\"noopener\">Aplicar</a></td>"
            "</tr>"
        )
    unpaid = [r for r in roles if parse_pay_range(r.get("pay")) is None]
    for role in unpaid:
        note = f" — {html.escape(role['pay_note'])}" if role.get("pay_note") else ""
        unpaid_rows.append(
            "<li>"
            f"<a href=\"/empleos/{html.escape(role['id'], quote=True)}/\">"
            f"{html.escape(role['title'])}</a> ({html.escape(role['platform'])}) — "
            f"Paga no publicada{note}"
            "</li>"
        )
    return "\n".join(paid_rows), "\n".join(unpaid_rows)


def build_calculator_platform_rows(
    platforms: list[dict[str, Any]],
) -> tuple[str, str]:
    """Filas de la tabla de plataformas de la calculadora.

    Devuelve (filas_con_rango, filas_sin_rango): las plataformas con rango
    por hora parseable, ordenadas por tope descendente, con mensual estimado
    a 20 h/semana; las demás (paga por tarea, por proyecto o sin publicar)
    van aparte con su texto original, sin convertir nada a por hora.
    """
    ranged_rows: list[str] = []
    other_rows: list[str] = []
    ranged = [p for p in platforms if parse_pay_range(p.get("pay_range")) is not None]
    ranged.sort(key=lambda p: parse_pay_range(p["pay_range"])[1] or 0.0, reverse=True)  # type: ignore[index]
    for platform in ranged:
        low, top = parse_pay_range(platform["pay_range"])  # type: ignore[arg-type]
        assert top is not None
        monthly = compute_monthly_potential(top, 20)
        low_display = format_currency(low) if low is not None else "—"
        ranged_rows.append(
            "<tr>"
            f"<td><a href=\"/plataformas/{html.escape(platform['id'], quote=True)}\">"
            f"{html.escape(platform['name'])}</a></td>"
            f"<td>{html.escape(platform['pay_range'])}</td>"
            f"<td>{low_display}</td>"
            f"<td>{format_currency(top)}</td>"
            f"<td>{format_currency(monthly)} USD/mes</td>"
            f"<td><a href=\"/plataformas/{html.escape(platform['id'], quote=True)}\">Ver plataforma</a></td>"
            "</tr>"
        )
    for platform in platforms:
        if parse_pay_range(platform.get("pay_range")) is None:
            other_rows.append(
                "<li>"
                f"<a href=\"/plataformas/{html.escape(platform['id'], quote=True)}\">"
                f"{html.escape(platform['name'])}</a> — "
                f"{html.escape(platform['pay_range'])}"
                "</li>"
            )
    return "\n".join(ranged_rows), "\n".join(other_rows)


def render_platform_card(
    template: str,
    platform: dict[str, Any],
    role_count: int,
) -> str:
    mx = platform["mexico_eligible"]
    if mx is True:
        eligibility_label = "Acepta México"
        eligibility_class = "badge badge--sencilla"
    else:
        eligibility_label = "Elegibilidad sin confirmar"
        eligibility_class = "badge badge--media"

    notes_html = ""
    if platform.get("notes"):
        notes_html = f'<p class="platform-notes">{html.escape(platform["notes"])}</p>'

    roles_badge = (
        f"{role_count} rol abierto"
        if role_count == 1
        else f"{role_count} roles abiertos"
    )
    target_url = platform_target_url(platform)

    return render_template(
        template,
        {
            "id": platform["id"],
            "name": platform["name"],
            "logo_html": render_platform_logo(platform["id"], platform["name"], size=40),
            "pay_range": platform["pay_range"],
            "focus": platform["focus"],
            "eligibility_label": eligibility_label,
            "eligibility_class": eligibility_class,
            "roles_badge": roles_badge,
            "notes_html": notes_html,
            "detail_url": f"/plataformas/{platform['id']}",
            "target_url": target_url,
        },
    )


def render_glossary_term(
    term: dict[str, Any],
    roles_by_id: dict[str, dict[str, Any]],
    posts_by_slug: dict[str, dict[str, Any]],
) -> str:
    """Tarjeta de un término del glosario con enlaces a roles y guías reales."""
    term_es_html = ""
    if term.get("term_es"):
        term_es_html = (
            f'<span class="glossary-term-es">{html.escape(term["term_es"])}</span>'
        )

    related_html = ""
    links: list[str] = []
    for rid in term.get("related_roles", []):
        role = roles_by_id.get(rid)
        if role is None:
            continue
        links.append(
            f'<li><a href="/empleos/#rol-{html.escape(rid, quote=True)}">'
            f"Rol: {html.escape(role['title'])}</a></li>"
        )
    for slug in term.get("related_posts", []):
        post = posts_by_slug.get(slug)
        if post is None:
            continue
        links.append(
            f'<li><a href="/guias/{html.escape(slug, quote=True)}">'
            f"Guía: {html.escape(post['title'])}</a></li>"
        )
    if links:
        related_html = (
            '<ul class="glossary-related" aria-label="Dónde aparece este término">'
            + "\n".join(links)
            + "</ul>"
        )

    search_blob = " ".join(
        [term["term"], term.get("term_es") or "", term["definition"], term["example"]]
    )
    return (
        f'<article class="card glossary-term" id="{html.escape(term["id"], quote=True)}" '
        f'data-search="{html.escape(search_blob, quote=True)}">\n'
        f'  <h2 class="glossary-term-name">{html.escape(term["term"])}{term_es_html}</h2>\n'
        f'  <p>{html.escape(term["definition"])}</p>\n'
        f'  <p class="glossary-example"><strong>Ejemplo:</strong> {html.escape(term["example"])}</p>\n'
        f"  {related_html}\n"
        "</article>"
    )


def build_filter_buttons(choices: list[tuple[str, str]]) -> str:
    buttons = []
    for value, label in choices:
        pressed = "false" if value else "true"
        # El estado activo se expresa igual en todos los grupos: clase
        # chip--active + aria-pressed="true" (como el botón "25 h" del
        # control de horas). Antes los filtros solo llevaban el atributo y
        # su activo se veía distinto al de los demás grupos.
        active_class = " chip--active" if not value else ""
        buttons.append(
            f'<button class="chip{active_class}" type="button" value="{html.escape(value, quote=True)}" '
            f'aria-pressed="{pressed}">{html.escape(label)}</button>'
        )
    return "\n".join(buttons)


def build_category_chips(
    categories: list[tuple[str, str, int]],
    active_slug: str | None = None,
) -> str:
    chips: list[str] = []
    for name, slug, count in categories:
        active_class = " chip--active" if slug == active_slug else ""
        aria_current = ' aria-current="page"' if slug == active_slug else ""
        chips.append(
            f'<a class="chip{active_class}" href="/categorias/{html.escape(slug, quote=True)}"{aria_current}>'
            f'{html.escape(name)} <span class="chip-count">{count}</span></a>'
        )
    return "\n".join(chips)


def build_sitemap(domain: str, paths: list[str], lastmod: str) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path in paths:
        priority = "1.0" if path == "/" else ("0.9" if path in ("/empleos/", "/plataformas/") else "0.7")
        loc = f"https://{domain}{path}"
        lines.extend(
            [
                "  <url>",
                f"    <loc>{html.escape(loc)}</loc>",
                f"    <lastmod>{lastmod}</lastmod>",
                "    <changefreq>daily</changefreq>",
                f"    <priority>{priority}</priority>",
                "  </url>",
            ]
        )
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build_robots(domain: str) -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: https://{domain}/sitemap.xml\n"
    )


def rfc2822_date(iso_date: str) -> str:
    """Fecha ISO (AAAA-MM-DD) a RFC 2822 (GMT) para el RSS."""
    from email.utils import format_datetime

    dt = datetime.combine(date.fromisoformat(iso_date), datetime.min.time(), tzinfo=timezone.utc)
    return format_datetime(dt)


def build_feed(domain: str, items: list[dict[str, str]]) -> str:
    """Feed RSS 2.0 de novedades (P1-12): roles nuevos + últimas guías.

    items: (title, path, description, pub_date ISO). Se ordenan por
    fecha descendente en el llamador.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0">',
        "  <channel>",
        "    <title>TrabajaIA — Novedades</title>",
        f"    <link>https://{domain}/novedades/</link>",
        "    <description>Roles nuevos de entrenamiento de IA y últimas guías de TrabajaIA.</description>",
        f"    <language>es-MX</language>",
    ]
    for item in items:
        lines.extend(
            [
                "    <item>",
                f"      <title>{html.escape(item['title'])}</title>",
                f"      <link>https://{domain}{item['path']}</link>",
                f"      <guid>https://{domain}{item['path']}</guid>",
                f"      <description>{html.escape(item['description'])}</description>",
                f"      <pubDate>{rfc2822_date(item['pub_date'])}</pubDate>",
                "    </item>",
            ]
        )
    lines.extend(["  </channel>", "</rss>"])
    return "\n".join(lines) + "\n"


def check_required_assets() -> list[str]:
    missing: list[str] = []
    required_paths = (
        TEMPLATES_DIR / "base.html",
        TEMPLATES_DIR / "index.html",
        TEMPLATES_DIR / "empleos.html",
        TEMPLATES_DIR / "empleo.html",
        TEMPLATES_DIR / "plataformas.html",
        TEMPLATES_DIR / "plataforma.html",
        TEMPLATES_DIR / "categoria.html",
        TEMPLATES_DIR / "areas.html",
        TEMPLATES_DIR / "novedades.html",
        TEMPLATES_DIR / "pais.html",
        TEMPLATES_DIR / "paises.html",
        TEMPLATES_DIR / "guias.html",
        TEMPLATES_DIR / "guia.html",
        TEMPLATES_DIR / "glosario.html",
        PARTIALS_DIR / "header.html",
        PARTIALS_DIR / "footer.html",
        PARTIALS_DIR / "role_card.html",
        PARTIALS_DIR / "platform_card.html",
        PARTIALS_DIR / "post_card.html",
        TEMPLATES_DIR / "404.html",
        STYLES_FILE,
        JS_FILE,
        OG_IMAGE_FILE,
    )
    for path in required_paths:
        if not path.exists():
            missing.append(f"Archivo de fuente faltante: {path.relative_to(ROOT_DIR)}")
    return missing


def build_site(out_dir: Path, check_only: bool = False) -> None:
    site = load_json(DATA_DIR / "site.json")
    platforms = load_json(DATA_DIR / "platforms.json")
    roles = load_json(DATA_DIR / "roles.json")
    rates = load_json(DATA_DIR / "rates.json")
    glossary = load_json(DATA_DIR / "glossary.json")

    errors: list[str] = []
    errors.extend(validate_site(site))
    errors.extend(validate_rates(rates))
    platform_errors, platform_ids = validate_platforms(platforms)
    errors.extend(platform_errors)
    errors.extend(validate_roles(roles, platform_ids))
    errors.extend(validate_jsonschema(roles, SCHEMAS_DIR / "roles.schema.json", "roles.json"))
    errors.extend(validate_jsonschema(platforms, SCHEMAS_DIR / "platforms.schema.json", "platforms.json"))
    platforms_by_id = {
        p["id"]: p["name"] for p in platforms if isinstance(p, dict) and "id" in p and "name" in p
    }
    posts, post_errors, drafts = load_posts(POSTS_DIR, platforms_by_id)
    errors.extend(post_errors)
    errors.extend(validate_glossary(
        glossary, roles, {p["slug"] for p in posts}
    ))
    errors.extend(validate_jsonschema(glossary, SCHEMAS_DIR / "glossary.schema.json", "glossary.json"))
    errors.extend(check_required_assets())

    if errors:
        raise ValueError("Se encontraron errores de validación:\n- " + "\n- ".join(errors))

    active_platforms = [
        p for p in platforms if p["status"] == "active" and p["mexico_eligible"] is not False
    ]
    active_ids = {p["id"] for p in active_platforms}
    open_roles = [
        r for r in roles
        if r["status"] == "open" and r["mexico_eligible"] and r["platform_id"] in active_ids
    ]
    open_roles.sort(key=lambda r: (r["first_seen"], r["id"]), reverse=True)

    # Agrupaciones auxiliares.
    roles_by_platform: dict[str, list[dict[str, Any]]] = defaultdict(list)
    roles_by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for role in open_roles:
        roles_by_platform[role["platform_id"]].append(role)
        roles_by_type[role["type"]].append(role)

    # Ordenar plataformas: primero las que tienen roles abiertos, luego alfabéticamente.
    sorted_platforms = sorted(
        active_platforms,
        key=lambda p: (-len(roles_by_platform.get(p["id"], [])), p["name"].casefold()),
    )

    # Plataforma completa por id, para resolver el link de "Aplicar" de cada rol.
    platform_by_id = {p["id"]: p for p in active_platforms}

    # Categorías ordenadas por cantidad de roles descendente y nombre.
    categories: list[tuple[str, str, int]] = sorted(
        [(ctype, slugify(ctype), len(items)) for ctype, items in roles_by_type.items()],
        key=lambda item: (-item[2], item[0].casefold()),
    )

    # Estadísticas globales calculadas desde los datos.
    pay_tops = [parse_pay_top(r.get("pay")) for r in open_roles]
    valid_pay_tops = [p for p in pay_tops if p is not None]
    lower_bounds = [float(NUMBER_RE.search(r["pay"]).group().replace(",", ""))
                    for r in open_roles if parse_pay_top(r.get("pay")) is not None]
    faq_pay = "Consulta la paga publicada en cada vacante."
    top_stat = ""
    if valid_pay_tops:
        faq_pay = (f"Las tarifas publicadas van de {format_currency(min(lower_bounds))} USD "
                   f"a {format_currency(max(valid_pay_tops))} USD por hora.")
        top_stat = (
            '<div class="stat-item"><dt class="stat-label">paga máxima publicada</dt>'
            f'<dd class="stat-value stat-value--pay">{format_currency(max(valid_pay_tops))} USD/hora</dd></div>'
        )
    # Escapar "<" impide que los datos cierren el elemento script.
    catalog_json = json.dumps(
        [role_filter_data(role) for role in open_roles], ensure_ascii=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    rates_json = json.dumps(rates, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")

    # Cargar plantillas.
    base_tpl = load_template(TEMPLATES_DIR / "base.html")
    index_tpl = load_template(TEMPLATES_DIR / "index.html")
    empleos_tpl = load_template(TEMPLATES_DIR / "empleos.html")
    empleo_tpl = load_template(TEMPLATES_DIR / "empleo.html")
    plataformas_tpl = load_template(TEMPLATES_DIR / "plataformas.html")
    plataforma_tpl = load_template(TEMPLATES_DIR / "plataforma.html")
    categoria_tpl = load_template(TEMPLATES_DIR / "categoria.html")
    areas_tpl = load_template(TEMPLATES_DIR / "areas.html")
    novedades_tpl = load_template(TEMPLATES_DIR / "novedades.html")
    pais_tpl = load_template(TEMPLATES_DIR / "pais.html")
    paises_tpl = load_template(TEMPLATES_DIR / "paises.html")
    guias_tpl = load_template(TEMPLATES_DIR / "guias.html")
    guia_tpl = load_template(TEMPLATES_DIR / "guia.html")

    not_found_tpl = load_template(TEMPLATES_DIR / "404.html")
    glosario_tpl = load_template(TEMPLATES_DIR / "glosario.html")

    header_tpl = load_template(PARTIALS_DIR / "header.html")
    footer_tpl = load_template(PARTIALS_DIR / "footer.html")
    role_card_tpl = load_template(PARTIALS_DIR / "role_card.html")
    platform_card_tpl = load_template(PARTIALS_DIR / "platform_card.html")
    post_card_tpl = load_template(PARTIALS_DIR / "post_card.html")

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

    footer_html = render_template(
        footer_tpl,
        {
            "site_name": site["site_name"],
            "updated_note_html": updated_note_html,
            "monetization_note": MONETIZATION_NOTE,
            "contact_html": contact_html,
        },
    )

    def asset_version(path: Path) -> str:
        """Versión corta (8 hex) del contenido de un asset, para cache-busting.

        Cada despliegue con un CSS/JS distinto genera una URL distinta
        (/main.css?v=<hash>), así el navegador no sirve la versión cacheada
        de un despliegue anterior (eso rompió la vista de la v3 en dic 2026:
        el dominio cachea assets 4 h).
        """
        return hashlib.sha256(path.read_bytes()).hexdigest()[:8]

    css_version = asset_version(STYLES_FILE)
    js_version = asset_version(JS_FILE)

    def render_page(
        page_title: str,
        meta_description: str,
        canonical_path: str,
        content_html: str,
        active_nav: str,
        og_image: str = "/og-image.jpg",
        og_image_width: str = "1200",
        og_image_height: str = "630",
    ) -> str:
        header_html = render_template(
            header_tpl,
            {
                "site_name": site["site_name"],
                **{f"{key}_current": (
                    ' aria-current="page"' if canonical_path == nav_path else
                    ' aria-current="location"' if active_nav == key else ""
                ) for key, nav_path in (("inicio", "/"), ("empleos", "/empleos/"),
                                        ("plataformas", "/plataformas/"),
                                        ("guias", "/guias/"),
                                        ("calculadora", "/calculadora/"),
                                        ("glosario", "/glosario/"))},

                "nav_inicio_class": "nav-link is-active" if active_nav == "inicio" else "nav-link",
                "nav_empleos_class": "nav-link is-active" if active_nav == "empleos" else "nav-link",
                "nav_plataformas_class": "nav-link is-active" if active_nav == "plataformas" else "nav-link",
                "nav_guias_class": "nav-link is-active" if active_nav == "guias" else "nav-link",

                "nav_calculadora_class": "nav-link is-active" if active_nav == "calculadora" else "nav-link",
                "nav_glosario_class": "nav-link is-active" if active_nav == "glosario" else "nav-link",

            },
        )
        return render_template(
            base_tpl,
            {
                "language": site["language"],
                "favicon_html": ('<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
                                 if FAVICON_FILE.is_file() else ""),
                "page_title": page_title,
                "meta_description": meta_description,
                "canonical_url": f"https://{site['domain']}{canonical_path}",
                "domain": site["domain"],
                "og_image": og_image,
                "og_image_width": og_image_width,
                "og_image_height": og_image_height,
                "css_version": css_version,
                "js_version": js_version,
                "rates_json": rates_json,
                "site_name": site["site_name"],
                "header_html": header_html,
                "content_html": content_html,
                "footer_html": footer_html,
            },
        )

    # 1. Página de inicio (index.html).
    featured_roles = sorted(
        open_roles,
        key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
        reverse=True,
    )[:6]
    featured_roles_html = "\n".join(
        render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
        for r in featured_roles
    )

    home_platforms = sorted_platforms[:6]
    home_platforms_html = "\n".join(
        render_platform_card(platform_card_tpl, p, len(roles_by_platform.get(p["id"], [])))
        for p in home_platforms
    )

    # v4 "La Nómina": sin imagen de stock en el héroe (lista de veto).
    # El héroe es el dato: título + cifras del catálogo.
    index_content = render_template(
        index_tpl,
        {
            "roles_count": str(len(open_roles)),
            "platforms_count": str(len(active_platforms)),
            "top_stat_html": top_stat,
            "faq_pay": faq_pay,
            "hero_title": site["h1"],
            "hero_subtitle": site["subtitle"],
            "catalog_json": catalog_json,
            "featured_roles_html": featured_roles_html,
            "category_chips_html": build_category_chips(categories),
            "home_platforms_html": home_platforms_html,
            "monetization_note": MONETIZATION_NOTE,
        },
    )
    # JSON-LD FAQPage con las mismas 5 preguntas visibles de la home.
    index_content += "\n" + build_faq_jsonld(faq_pay)
    pages: dict[str, str] = {}
    pages["index.html"] = render_page(
        page_title=f"{site['h1']} — {site['site_name']}",
        meta_description=site["subtitle"],
        canonical_path="/",
        content_html=index_content,
        active_nav="inicio",
    )

    # 2. Página de empleos (/empleos/index.html) agrupados por plataforma.
    grouped_sections: list[str] = []
    platforms_with_roles = [p for p in sorted_platforms if roles_by_platform.get(p["id"])]
    for platform in platforms_with_roles:
        p_roles = sorted(
            roles_by_platform[platform["id"]],
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        cards_html = "\n".join(render_role_card(role_card_tpl, r, platform) for r in p_roles)
        p_logo = render_platform_logo(platform["id"], platform["name"], size=36)
        p_count = len(p_roles)
        p_count_label = f"{p_count} rol" if p_count == 1 else f"{p_count} roles"
        grouped_sections.append(
            f'<section class="platform-group" data-platform-group="{html.escape(platform["name"], quote=True)}">\n'
            f'  <div class="platform-group-header">\n'
            f'    <div class="platform-group-title">\n'
            f'      {p_logo}\n'
            f'      <div>\n'
            f'        <h3><a href="/plataformas/{html.escape(platform["id"], quote=True)}">{html.escape(platform["name"])}</a></h3>\n'
            f'        <p class="platform-group-meta">{html.escape(platform["pay_range"])} · {p_count_label}</p>\n'
            f"      </div>\n"
            f"    </div>\n"
            f'    <a class="link-subtle" href="/plataformas/{html.escape(platform["id"], quote=True)}">Ver plataforma</a>\n'
            f"  </div>\n"
            f'  <div class="ledger">\n'
            f"    {cards_html}\n"
            f"  </div>\n"
            f"</section>"
        )

    role_platforms = sorted({r["platform"] for r in open_roles}, key=str.casefold)
    role_types = sorted({r["type"] for r in open_roles}, key=str.casefold)

    # TOTAL ESTIMADO inicial (v4 "La Nómina"): suma del mensual de todos los
    # roles abiertos a sus horas publicadas (25 h/semana si no las publican).
    # main.js lo recalcula cuando cambian las horas o los filtros.
    ledger_total_usd = sum(
        compute_monthly_potential(
            parse_pay_top(r.get("pay")),
            r.get("hours_per_week") if r.get("hours_per_week") is not None else 25,
        )
        or 0
        for r in open_roles
    )
    ledger_total_html = (
        '<p class="ledger-total" id="ledger-total" aria-live="polite">'
        "TOTAL ESTIMADO · "
        f'<strong class="ledger-total-value">{format_currency(ledger_total_usd)} USD/mes</strong>'
        '<span class="ledger-total-local"></span>'
        ' <span class="ledger-total-note">· a <span class="ledger-total-unit"><span class="ledger-total-hours">25</span>'
        " h/semana</span> · roles visibles</span>"
        "</p>"
    )

    empleos_content = render_template(
        empleos_tpl,
        {
            "roles_count": str(len(open_roles)),
            "platforms_count": str(len(active_platforms)),
            "category_chips_html": build_category_chips(categories),
            "platform_buttons_html": build_filter_buttons([("", "Todas")] + [(p, p) for p in role_platforms]),
            "difficulty_buttons_html": build_filter_buttons([("", "Todas")] + list(DIFFICULTY_LABELS.items())),
            "pay_buttons_html": build_filter_buttons([
                ("", "Todas"), ("true", "Con paga publicada"), ("false", "Sin paga publicada"),
            ]),
            "type_buttons_html": build_filter_buttons([("", "Todos")] + [(t, t) for t in role_types]),
            "grouped_roles_html": "\n".join(grouped_sections),
            "ledger_total_html": ledger_total_html,
        },
    )
    pages["empleos/index.html"] = render_page(
        page_title=f"Empleos abiertos — {site['site_name']}",
        meta_description=(
            f"{len(open_roles)} roles abiertos de entrenamiento de IA en "
            f"{len(platforms_with_roles)} plataformas con vacantes elegibles desde México."
        ),
        canonical_path="/empleos/",
        content_html=empleos_content,
        active_nav="empleos",
    )

    # 2b. Páginas individuales de rol (/empleos/<slug>/, P1-1). Solo roles
    # abiertos: al cerrarse un rol, su página desaparece del build.
    sitemap_paths = ["/", "/empleos/", "/plataformas/"]
    for role in open_roles:
        platform = platform_by_id.get(role["platform_id"])
        same_platform = [
            r for r in roles_by_platform.get(role["platform_id"], [])
            if r["id"] != role["id"]
        ]
        same_type = [
            r for r in roles_by_type.get(role["type"], [])
            if r["id"] != role["id"] and r["platform_id"] != role["platform_id"]
        ]
        related_roles = sorted(
            same_platform + same_type,
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )[:3]
        related_posts = [
            p for p in posts if p.get("platform") == role["platform_id"]
        ][:3]
        # Bloque "Qué esperar en la prueba" (P1-10): contenido de la guía
        # de la plataforma, solo para las 5 con referido que tienen guía.
        # Si el slug de la guía no existe, el build falla en vez de
        # publicar un enlace roto.
        test_prep_html = ""
        if platform and platform.get("test_prep"):
            guide_slug = platform.get("test_prep_guide")
            guide_post = next((p for p in posts if p["slug"] == guide_slug), None)
            if guide_post is None:
                raise ValueError(
                    f"la guía de preparación '{guide_slug}' de {platform['id']} "
                    "no existe en data/posts/"
                )
            items = "".join(
                f"<li>{html.escape(bullet)}</li>" for bullet in platform["test_prep"]
            )
            test_prep_html = (
                '<section class="detail-related" aria-labelledby="titulo-prueba">'
                '<h2 id="titulo-prueba">Qué esperar en la prueba</h2>'
                f"<ul>{items}</ul>"
                f'<p>Guía completa: <a href="/guias/{html.escape(guide_slug, quote=True)}">'
                f"{html.escape(guide_post['title'])}</a></p>"
                "</section>"
            )
        role_content = render_role_detail(
            empleo_tpl, role, platform, related_roles, related_posts, site["domain"],
            test_prep_html,
        )
        rel_path = f"empleos/{role['id']}/index.html"
        pages[rel_path] = render_page(
            page_title=f"{role['title']} — {role['platform']} — {site['site_name']}",
            meta_description=role["summary"],
            canonical_path=f"/empleos/{role['id']}/",
            content_html=role_content,
            active_nav="empleos",
        )
        sitemap_paths.append(f"/empleos/{role['id']}/")

    # 3. Directorio de plataformas (/plataformas/index.html).
    all_platform_cards_html = "\n".join(
        render_platform_card(platform_card_tpl, p, len(roles_by_platform.get(p["id"], [])))
        for p in sorted_platforms
    )
    plataformas_content = render_template(
        plataformas_tpl,
        {
            "platforms_count": str(len(sorted_platforms)),
            "roles_count": str(len(open_roles)),
            "platform_cards_html": all_platform_cards_html,
        },
    )
    pages["plataformas/index.html"] = render_page(
        page_title=f"Directorio de plataformas — {site['site_name']}",
        meta_description=(
            f"Directorio de {len(sorted_platforms)} plataformas de entrenamiento de IA: "
            "rango de paga, enfoque, elegibilidad desde México y roles abiertos."
        ),
        canonical_path="/plataformas/",
        content_html=plataformas_content,
        active_nav="plataformas",
    )

    # 4. Páginas individuales de plataforma (/plataformas/<id>.html).
    for platform in sorted_platforms:
        pid = platform["id"]
        p_roles = sorted(
            roles_by_platform.get(pid, []),
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        mx = platform["mexico_eligible"]
        eligibility_label = "Acepta México" if mx is True else "Elegibilidad sin confirmar"
        eligibility_class = "badge badge--sencilla" if mx is True else "badge badge--media"
        target_url = platform_target_url(platform)

        notes_html = ""
        if platform.get("notes"):
            notes_html = (
                '<div class="detail-notes">'
                "<h2>Qué conviene saber antes de aplicar</h2>"
                f"<p>{html.escape(platform['notes'])}</p>"
                "</div>"
            )

        if p_roles:
            p_roles_html = (
                '<div class="ledger ledger--standalone">\n'
                + "\n".join(render_role_card(role_card_tpl, r, platform) for r in p_roles)
                + "\n</div>"
            )
        else:
            p_roles_html = (
                '<div class="empty-state">'
                "<p>No tenemos roles individuales listados para esta plataforma hoy, "
                "pero puedes registrarte y revisar sus proyectos directamente en su bolsa oficial.</p>"
                f'<a class="btn btn--primary" href="{html.escape(target_url, quote=True)}" '
                'target="_blank" rel="noopener">Ir a la plataforma</a>'
                "</div>"
            )

        p_content = render_template(
            plataforma_tpl,
            {
                "name": platform["name"],
                "logo_html": render_platform_logo(pid, platform["name"], size=56),
                "pay_range": platform["pay_range"],
                "focus": platform["focus"],
                "eligibility_label": eligibility_label,
                "eligibility_class": eligibility_class,
                "target_url": target_url,
                "website_url": platform["website"],
                "notes_html": notes_html,
                "roles_count": str(len(p_roles)),
                "roles_html": p_roles_html,
                "trust_html": platform_trust_html(platform, len(p_roles)),
            },
        )
        rel_path = f"plataformas/{pid}.html"
        canonical_path = f"/plataformas/{pid}"
        sitemap_paths.append(canonical_path)
        pages[rel_path] = render_page(
            page_title=f"{platform['name']} — {site['site_name']}",
            meta_description=(
                f"{platform['name']}: {platform['pay_range']}. {platform['focus']}."
            ),
            canonical_path=canonical_path,
            content_html=p_content,
            active_nav="plataformas",
        )

    # 5. Páginas de categorías (/categorias/<slug>.html). Son las páginas
    # por profesión/área (P1-6): cada una con sus roles, su paga típica
    # calculada desde los datos y sus guías relacionadas.
    area_summaries: list[tuple[str, str, str, str]] = []
    for ctype, cslug, count in categories:
        c_roles = sorted(
            roles_by_type[ctype],
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        c_roles_html = "\n".join(
            render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
            for r in c_roles
        )
        count_label = f"{count} rol abierto" if count == 1 else f"{count} roles abiertos"
        tops = [t for t in (parse_pay_top(r.get("pay")) for r in c_roles) if t is not None]
        if tops:
            pay_range_label = (
                f"Paga publicada de {format_currency(min(tops))} a {format_currency(max(tops))} USD/hora"
            )
        else:
            pay_range_label = "Paga no publicada en estos roles"
        area_summaries.append((ctype, cslug, count_label, pay_range_label))
        cat_platform_ids = {r["platform_id"] for r in c_roles}
        related_posts = [p for p in posts if p.get("platform") in cat_platform_ids][:3]
        if related_posts:
            related_guides_html = (
                '<section class="detail-related" aria-labelledby="titulo-guias-area">'
                '<h2 id="titulo-guias-area">Guías para esta área</h2>'
                '<div class="cards-grid">\n'
                + "\n".join(render_post_card(post_card_tpl, p) for p in related_posts)
                + "\n</div></section>"
            )
        else:
            related_guides_html = ""

        c_content = render_template(
            categoria_tpl,
            {
                "category_name": ctype,
                "count_label": count_label,
                "pay_range_label": pay_range_label,
                "category_chips_html": build_category_chips(categories, active_slug=cslug),
                "role_cards_html": c_roles_html,
                "related_guides_html": related_guides_html,
            },
        )
        rel_path = f"categorias/{cslug}.html"
        canonical_path = f"/categorias/{cslug}"
        sitemap_paths.append(canonical_path)
        pages[rel_path] = render_page(
            page_title=f"{ctype} — {site['site_name']}",
            meta_description=(
                f"{count_label} en {ctype} para entrenamiento de IA, elegibles desde México."
            ),
            canonical_path=canonical_path,
            content_html=c_content,
            active_nav="empleos",
        )

    # 5b. Índice de áreas (/areas/). Las páginas de área son las de
    # /categorias/ (ya indexadas); el índice las reúne sin duplicar
    # contenido bajo otra URL.
    areas_html = (
        "<ul>\n"
        + "\n".join(
            f'<li><a href="/categorias/{html.escape(slug, quote=True)}">{html.escape(name)}</a>'
            f" — {html.escape(count_label)} · {html.escape(pay_range_label)}</li>"
            for name, slug, count_label, pay_range_label in area_summaries
        )
        + "\n</ul>"
    )
    areas_content = render_template(areas_tpl, {"areas_html": areas_html})
    pages["areas/index.html"] = render_page(
        page_title=f"Áreas de trabajo — {site['site_name']}",
        meta_description=(
            "Roles de entrenamiento de IA por profesión o área: evaluación en español, "
            "finanzas, datos, rúbricas e investigación, elegibles desde México."
        ),
        canonical_path="/areas/",
        content_html=areas_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/areas/")

    # 5c. Novedades v1 (/novedades/) + RSS (P1-12, y la parte RSS de P1-3).
    # Referencia: la primera vista más reciente del tablero (open_roles
    # va ordenado por first_seen descendente). Con un tablero joven, la
    # ventana de 7 días cubre casi todo: es honesto mientras la etiqueta
    # diga desde cuándo se cuenta.
    newest_seen = open_roles[0]["first_seen"] if open_roles else None
    if newest_seen:
        cutoff = (date.fromisoformat(newest_seen) - timedelta(days=7)).isoformat()
        new_roles = [r for r in open_roles if r["first_seen"] >= cutoff]
    else:
        new_roles = []
    if new_roles:
        new_roles_html = (
            '<div class="ledger ledger--standalone">\n'
            + "\n".join(
                render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
                for r in new_roles
            )
            + "\n</div>"
        )
        new_count_label = (
            f"{len(new_roles)} rol nuevo" if len(new_roles) == 1
            else f"{len(new_roles)} roles nuevos"
        )
    else:
        new_roles_html = (
            '<div class="empty-state">'
            "<p>No hay roles nuevos en los últimos 7 días. "
            'Revisa <a href="/empleos/">todos los roles abiertos</a>.</p>'
            "</div>"
        )
        new_count_label = "Sin roles nuevos esta semana"
    latest_posts = posts[:5]
    novedades_content = render_template(
        novedades_tpl,
        {
            "reference_label": format_date_es(newest_seen) if newest_seen else "sin datos",
            "new_count_label": new_count_label,
            "new_roles_html": new_roles_html,
            "latest_posts_html": "\n".join(
                render_post_card(post_card_tpl, p) for p in latest_posts
            ),
        },
    )
    pages["novedades/index.html"] = render_page(
        page_title=f"Novedades — {site['site_name']}",
        meta_description=(
            "Roles nuevos de entrenamiento de IA de los últimos 7 días y las últimas guías de TrabajaIA."
        ),
        canonical_path="/novedades/",
        content_html=novedades_content,
        active_nav="",
    )
    sitemap_paths.append("/novedades/")
    feed_items = sorted(
        [
            {
                "title": f"{r['title']} — {r['platform']}",
                "path": f"/empleos/{r['id']}/",
                "description": r["summary"],
                "pub_date": r["first_seen"],
            }
            for r in new_roles
        ]
        + [
            {
                "title": p["title"],
                "path": f"/guias/{p['slug']}",
                "description": p["description"],
                "pub_date": p["date"],
            }
            for p in latest_posts
        ],
        key=lambda i: i["pub_date"],
        reverse=True,
    )
    feed_xml = build_feed(site["domain"], feed_items)

    # 5d. Páginas por país LATAM (P1-5). El modelo de datos se amplió con
    # `eligible_countries` en platforms.json, pero solo México tiene
    # elegibilidad verificada: los demás países muestran un estado vacío
    # honesto y NO entran al sitemap hasta tener roles verificados.
    for code, country_name, cslug in COUNTRIES:
        c_platforms = [
            p for p in active_platforms
            if code in (p.get("eligible_countries") or [])
        ]
        c_pids = {p["id"] for p in c_platforms}
        c_roles = [
            r for r in open_roles if r["platform_id"] in c_pids
        ]
        if c_roles:
            c_roles_html = (
                '<div class="ledger ledger--standalone">\n'
                + "\n".join(
                    render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
                    for r in c_roles
                )
                + "\n</div>"
            )
            count_label = (
                f"{len(c_roles)} rol abierto verificado" if len(c_roles) == 1
                else f"{len(c_roles)} roles abiertos verificados"
            )
        else:
            c_roles_html = (
                '<div class="empty-state">'
                f"<p>Aún no tenemos roles con elegibilidad verificada para {country_name}. "
                "La elegibilidad se verifica plataforma por plataforma; "
                'mientras tanto, puedes revisar <a href="/empleos/">todos los roles abiertos</a> '
                "(elegibles desde México).</p>"
                "</div>"
            )
            count_label = "Aún sin roles verificados"
        if c_platforms:
            p_items = "".join(
                f'<li><a href="/plataformas/{html.escape(p["id"], quote=True)}">{html.escape(p["name"])}</a>'
                f" — {html.escape(p['pay_range'])}</li>"
                for p in sorted(c_platforms, key=lambda p: p["name"].casefold())
            )
            platforms_html = (
                '<section class="detail-related" aria-labelledby="titulo-plataformas-pais">'
                f'<h2 id="titulo-plataformas-pais">Plataformas verificadas en {html.escape(country_name)}</h2>'
                f"<ul>{p_items}</ul>"
                "</section>"
            )
        else:
            platforms_html = ""
        pais_content = render_template(
            pais_tpl,
            {
                "country_name": country_name,
                "count_label": count_label,
                "roles_html": c_roles_html,
                "platforms_html": platforms_html,
            },
        )
        pages[f"{cslug}/index.html"] = render_page(
            page_title=f"Trabajos de entrenamiento de IA en {country_name} — {site['site_name']}",
            meta_description=(
                f"Roles de entrenamiento de IA con elegibilidad verificada en {country_name}."
                if c_roles else
                f"Trabajos de entrenamiento de IA en {country_name}: aún sin roles con elegibilidad verificada."
            ),
            canonical_path=f"/{cslug}/",
            content_html=pais_content,
            active_nav="",
        )
        if c_roles:
            sitemap_paths.append(f"/{cslug}/")
    countries_items = []
    for code, name, slug in COUNTRIES:
        c_pids = {
            p["id"] for p in active_platforms
            if code in (p.get("eligible_countries") or [])
        }
        c_count = len([r for r in open_roles if r["platform_id"] in c_pids])
        status = (
            f"{c_count} rol verificado" if c_count == 1 else
            f"{c_count} roles verificados" if c_count > 1 else
            "Próximamente — aún sin roles verificados"
        )
        countries_items.append(
            f'<li><a href="/{slug}/">{html.escape(name)}</a> — {status}</li>'
        )
    countries_html = "<ul>\n" + "\n".join(countries_items) + "\n</ul>"
    paises_content = render_template(paises_tpl, {"countries_html": countries_html})
    pages["paises/index.html"] = render_page(
        page_title=f"Trabajos de entrenamiento de IA por país — {site['site_name']}",
        meta_description=(
            "Roles de entrenamiento de IA por país de Latinoamérica, solo con elegibilidad verificada."
        ),
        canonical_path="/paises/",
        content_html=paises_content,
        active_nav="",
    )
    sitemap_paths.append("/paises/")

    # 6. Blog: índice de guías (/guias/index.html) y posts individuales.
    posts_html = "\n".join(render_post_card(post_card_tpl, p) for p in posts)
    guias_content = render_template(
        guias_tpl,
        {
            "posts_count": str(len(posts)),
            "posts_html": posts_html,
        },
    )
    pages["guias/index.html"] = render_page(
        page_title=f"Guías para trabajar entrenando IA — {site['site_name']}",
        meta_description=(
            "Guías prácticas para postular a trabajos de entrenamiento de IA "
            "desde Latinoamérica: cuánto pagan, cómo aplicar y qué tan difícil es."
        ),
        canonical_path="/guias/",
        content_html=guias_content,
        active_nav="guias",
    )
    sitemap_paths.append("/guias/")
    for post in posts:
        others = [p for p in posts if p["slug"] != post["slug"]][:3]
        more_posts_html = ""
        if others:
            more_posts_html = (
                '<section class="more-posts"><h2>Más guías</h2><div class="cards-grid">'
                + "\n".join(render_post_card(post_card_tpl, p) for p in others)
                + "</div></section>"
            )
        platform_html = ""
        if post.get("platform_name"):
            platform_html = (
                f' · <a href="/plataformas/{html.escape(post["platform"], quote=True)}">'
                f"{html.escape(post['platform_name'])}</a>"
            )
        image_html = ""
        if post.get("image_url"):
            credit_html = ""
            if post.get("image_credit"):
                credit_html = (
                    f'<figcaption>Foto: {html.escape(post["image_credit"])}</figcaption>'
                )
            image_html = (
                '<figure class="post-hero">'
                f'<img src="{html.escape(post["image_url"], quote=True)}" '
                f'alt="{html.escape(post.get("image_alt", ""), quote=True)}" '
                f'width="{post["image_width"]}" height="{post["image_height"]}" decoding="async">'
                f"{credit_html}</figure>"
            )
        post_content = render_template(
            guia_tpl,
            {
                "jsonld_html": build_post_jsonld(post, site["domain"]),
                "title": post["title"],
                "author": post["author"],
                "date_iso": post["date"],
                "date_label": post["date_label"],
                "platform_html": platform_html,
                "body_html": post["body_html"],
                "image_html": image_html,
                "share_url": whatsapp_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/guias/{post['slug']}",
                    site["domain"],
                ),
                "more_posts_html": more_posts_html,
            },
        )
        rel_path = f"guias/{post['slug']}.html"
        canonical_path = f"/guias/{post['slug']}"
        sitemap_paths.append(canonical_path)
        pages[rel_path] = render_page(
            page_title=f"{post['title']} — {site['site_name']}",
            meta_description=post["description"],
            canonical_path=canonical_path,
            content_html=post_content,
            active_nav="guias",
            og_image=post["image_url"] or "/og-image.jpg",
            og_image_width=str(post["image_width"] or 1200),
            og_image_height=str(post["image_height"] or 630),
        )


    # 7. Calculadora de sueldo (/calculadora/index.html).
    calc_tpl = load_template(TEMPLATES_DIR / "calculadora.html")
    role_rows_html, unpaid_roles_html = build_calculator_role_rows(
        open_roles, platform_by_id
    )
    platform_rows_html, other_platforms_html = build_calculator_platform_rows(
        sorted_platforms
    )
    currency_codes = sorted(rates["rates"].keys())
    currency_options_html = "\n".join(
        f'<option value="{code}"{" selected" if code == "USD" else ""}>{code}</option>'
        for code in ["USD"] + [c for c in currency_codes if c != "USD"]
    )
    calc_default_monthly = compute_monthly_potential(30, 20)
    calc_content = render_template(
        calc_tpl,
        {
            "roles_count": str(len([r for r in open_roles if parse_pay_range(r.get("pay")) is not None])),
            "platforms_count": str(len([p for p in sorted_platforms if parse_pay_range(p.get("pay_range")) is not None])),
            "currency_options_html": currency_options_html,
            "default_monthly": format_currency(calc_default_monthly or 0),
            "rate_date": format_date_es(rates["date"]),
            "rate_source": html.escape(rates["source"]),
            "role_rows_html": role_rows_html,
            "unpaid_roles_html": unpaid_roles_html,
            "platform_rows_html": platform_rows_html,
            "other_platforms_html": other_platforms_html,
        },
    )
    pages["calculadora/index.html"] = render_page(
        page_title=f"Calculadora de sueldo: ¿cuánto ganarías entrenando IA? — {site['site_name']}",
        meta_description=(
            "Calcula cuánto ganarías entrenando IA: elige tu paga por hora y tus "
            "horas por semana y ve el estimado mensual en USD y en tu moneda, con "
            "roles y plataformas reales."
        ),
        canonical_path="/calculadora/",
        content_html=calc_content,
        active_nav="calculadora",
    )
    sitemap_paths.append("/calculadora/")

    # 8. Glosario de términos (/glosario/index.html): una sola página larga,
    # ordenada alfabéticamente, con buscador en vivo (main.js: initGlossary).
    glossary_sorted = sorted(glossary, key=lambda t: t["term"].casefold())
    roles_by_id = {r["id"]: r for r in open_roles}
    posts_by_slug = {p["slug"]: p for p in posts}
    terms_html = "\n".join(
        render_glossary_term(t, roles_by_id, posts_by_slug) for t in glossary_sorted
    )
    index_items: list[str] = []
    seen_letters: set[str] = set()
    for term in glossary_sorted:
        letter = term["term"][0].upper()
        if letter in seen_letters:
            continue
        seen_letters.add(letter)
        index_items.append(
            f'<li><a href="#{html.escape(term["id"], quote=True)}">{html.escape(letter)}</a></li>'
        )
    glosario_content = render_template(
        glosario_tpl,
        {
            "terms_count": str(len(glossary_sorted)),
            "index_html": "\n".join(index_items),
            "terms_html": terms_html,
            "contact_email": contact_email,
        },
    )
    pages["glosario/index.html"] = render_page(
        page_title=f"Glosario de términos de entrenamiento de IA — {site['site_name']}",
        meta_description=(
            "Qué significan RLHF, rúbrica, red teaming, SME, anotación y los demás "
            "términos de las vacantes de entrenamiento de IA, explicados en español llano."
        ),
        canonical_path="/glosario/",
        content_html=glosario_content,
        active_nav="glosario",
    )
    sitemap_paths.append("/glosario/")


    for path, content in pages.items():
        if RAW_TOKEN_RE.search(content) or ESC_TOKEN_RE.search(content):
            raise ValueError(f"Variable de plantilla sin resolver en {path}")

    if check_only:
        drafts_text = (
            f" ({drafts} borrador{'es' if drafts != 1 else ''})" if drafts else ""
        )
        print(
            f"Validación correcta: {len(open_roles)} roles abiertos, "
            f"{len(active_platforms)} plataformas activas, tasas del {rates['date']} "
            f"({len(rates['rates'])} monedas), {len(posts)} guías{drafts_text}, "
            f"{len(pages)} páginas listas para generar."
        )
        return

    # Página 404 (Cloudflare Pages la sirve con estado 404 para URLs
    # inexistentes). No va al sitemap: una página de error no es
    # contenido indexable.
    pages["404.html"] = render_page(
        page_title=f"Página no encontrada — {site['site_name']}",
        meta_description=(
            "La página que buscaste no existe en TrabajaIA. Encuentra "
            "roles abiertos de entrenamiento de IA y guías para postular "
            "desde Latinoamérica."
        ),
        canonical_path="/404.html",
        content_html=render_template(not_found_tpl, {}),
        active_nav="",
    )

    lastmod = open_roles[0]["first_seen"] if open_roles else date.today().isoformat()
    sitemap_xml = build_sitemap(site["domain"], sitemap_paths, lastmod)
    robots_txt = build_robots(site["domain"])

    # Escritura atómica en directorio temporal antes de reemplazar site/.
    out_dir = out_dir.resolve()
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_dir.parent, prefix=".build-tmp-") as tmp_name:
        tmp_dir = Path(tmp_name)

        for rel_path, content in pages.items():
            dest = tmp_dir / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")

        (tmp_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
        (tmp_dir / "robots.txt").write_text(robots_txt, encoding="utf-8")
        (tmp_dir / "feed.xml").write_text(feed_xml, encoding="utf-8")

        shutil.copy2(STYLES_FILE, tmp_dir / "main.css")
        shutil.copy2(JS_FILE, tmp_dir / "main.js")
        if FAVICON_FILE.is_file():
            shutil.copy2(FAVICON_FILE, tmp_dir / "favicon.svg")

        if HERO_FILE.is_file():
            shutil.copy2(HERO_FILE, tmp_dir / "hero.webp")

        if OG_IMAGE_FILE.is_file():
            shutil.copy2(OG_IMAGE_FILE, tmp_dir / "og-image.jpg")

        if LOGOS_DIR.is_dir():
            dest_logos = tmp_dir / "logos"
            dest_logos.mkdir(parents=True, exist_ok=True)
            for logo_file in LOGOS_DIR.iterdir():
                if logo_file.is_file() and logo_file.suffix.lower() in LOGO_EXTENSIONS:
                    shutil.copy2(logo_file, dest_logos / logo_file.name)

        if BLOG_IMAGES_DIR.is_dir():
            dest_blog = tmp_dir / "blog"
            dest_blog.mkdir(parents=True, exist_ok=True)
            for image_file in BLOG_IMAGES_DIR.iterdir():
                if image_file.is_file() and image_file.suffix.lower() in BLOG_IMAGE_EXTENSIONS:
                    shutil.copy2(image_file, dest_blog / image_file.name)

        publish_directory(tmp_dir, out_dir)

    print(
        f"Sitio generado en {out_dir} "
        f"({len(pages)} páginas, {len(open_roles)} roles abiertos, "
        f"{len(active_platforms)} plataformas activas)."
    )


def publish_directory(staged: Path, destination: Path) -> None:
    """Publica la primera versión o intercambia dos directorios en el mismo volumen."""
    try:
        os.replace(staged, destination)
        return
    except OSError as exc:
        if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY, errno.EACCES) or not destination.is_dir():
            raise

    # Linux y macOS ofrecen intercambio atómico de directorios no vacíos.
    # El directorio temporal queda con la versión anterior y sale de uso al terminar.
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(staged), os.fsencode(destination)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        rc = libc.renameat2(-100, src, -100, dst, 2)  # AT_FDCWD, RENAME_EXCHANGE
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        rc = libc.renamex_np(src, dst, 2)  # RENAME_SWAP
    else:
        # En otros sistemas conservamos la versión anterior hasta instalar la nueva.
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".backup-") as backup:
            previous = Path(backup) / "previous"
            destination.rename(previous)
            try:
                staged.rename(destination)
            except OSError:
                previous.rename(destination)
                raise
        return
    if rc != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera el sitio estático v3 de Empleos IA LATAM desde data/ y src/."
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
