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
import csv
import ctypes
from decimal import Decimal, ROUND_HALF_UP
import errno
import hashlib
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from fechas import hoy_mexico
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import sys
import tempfile
from textwrap import shorten
from typing import Any
from urllib.parse import quote, urlsplit
import unicodedata

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SCHEMAS_DIR = DATA_DIR / "schemas"
POSTS_DIR = DATA_DIR / "posts"
POSTS_EN_DIR = DATA_DIR / "posts_en"
COMPARATIVAS_DIR = DATA_DIR / "comparativas"
ALTERNATIVAS_DIR = DATA_DIR / "alternativas"
LANDING_PAGES_DIR = DATA_DIR / "landing_pages"
ACADEMIA_DIR = DATA_DIR / "academia"
SRC_DIR = ROOT_DIR / "src"
TEMPLATES_DIR = SRC_DIR / "templates"
PARTIALS_DIR = TEMPLATES_DIR / "partials"
ASSETS_DIR = SRC_DIR / "assets"
LOGOS_DIR = ASSETS_DIR / "logos"
STYLES_FILE = SRC_DIR / "styles" / "main.css"
JS_FILE = TEMPLATES_DIR / "main.js"
WORKER_FILE = SRC_DIR / "worker" / "_worker.js"
FAVICON_FILE = ASSETS_DIR / "favicon.svg"
HERO_FILE = ASSETS_DIR / "hero.webp"
OG_IMAGE_FILE = ASSETS_DIR / "og-image.jpg"
BLOG_IMAGES_DIR = ASSETS_DIR / "blog"
BLOG_IMAGE_EXTENSIONS = {".jpg", ".jpeg"}
NOTICIAS_DIR = DATA_DIR / "noticias"
NOTICIAS_REFERRALS_FILE = DATA_DIR / "noticias_referrals.json"
NOTICIAS_CATEGORIES = (
    ("trabajo-y-empleo", "Trabajo y empleo"),
    ("mejorar-en-el-trabajo", "Mejorar en el trabajo"),
    ("herramientas-ia", "Herramientas e IA"),
    ("carreras-del-futuro", "Carreras del futuro"),
    ("educacion", "Educación"),
    ("busqueda-de-empleo", "Búsqueda de empleo"),
)
NOTICIAS_CATEGORY_LABELS = dict(NOTICIAS_CATEGORIES)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LANDING_PATH_RE = re.compile(r"^/(?:[a-z0-9-]+/){1,2}$")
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
# Etiquetas de dificultad y meses en inglés (Fase 1 /en/, P2-4).
DIFFICULTY_LABELS_EN = {
    "sencilla": "Easy",
    "media": "Medium",
    "alta": "Advanced",
}
MESES_EN = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
LOCATION_EN = {"Remoto": "Remote"}

MONETIZATION_NOTE_EN = (
    "How we make money: if you're accepted through a referral link, "
    "the platform may pay us a commission. That never changes what they pay you."
)
UPDATED_NOTE_EN = (
    "Reviewed daily. Pay and eligibility are verified against the original posting."
)
FOOTER_DISCLAIMER_EN = (
    "Check the original posting to confirm pay, availability, and "
    "the countries you can apply from."
)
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
# Aviso por ficha cuando la vacante NO tiene referido (regla 14 dic 2026:
# IA con referido primero; sin referido va secundario y se dice tal cual,
# nunca se disfraza de enlace de socio).
NO_REFERRAL_NOTE = (
    "Esta vacante no tiene enlace de referido: el botón te lleva directo "
    "a la plataforma y TrabajaIA no gana comisión si te aceptan. "
    "La mostramos porque es elegible desde México, marcada como secundaria."
)
NO_REFERRAL_NOTE_EN = (
    "This role has no referral link: the button takes you straight to "
    "the platform and TrabajaIA earns no commission if you're accepted. "
    "We list it because it's eligible from Mexico, marked as secondary."
)

# Navegación principal por idioma: (clave, ruta, etiqueta). Las guías
# tienen versión en inglés desde la Fase 2 (/en/guides/).
# «Inicio» no va en el nav (3 dic 2026): la marca lleva al inicio.
# Novedades no está en el nav principal: vive en el menú hamburguesa.
NAV_ES = (
    ("empleos", "/empleos/", "Empleos"),
    ("plataformas", "/plataformas/", "Plataformas"),
    ("es_legitima", "/es-legitima/", "¿Es legítima?"),
    ("indice_ia", "/indice-ia/", "Índice de Pagas"),
    ("guias", "/guias/", "Guías"),
    ("calculadora", "/calculadora/", "Calculadora"),
    ("glosario", "/glosario/", "Glosario"),
)
NAV_EN = (
    ("empleos", "/en/jobs/", "Jobs"),
    ("plataformas", "/en/platforms/", "Platforms"),
    ("es_legitima", "/es-legitima/", "Is it legit?"),
    ("indice_ia", "/indice-ia/", "Pay Index"),
    ("guias", "/en/guides/", "Guides"),
    ("calculadora", "/en/calculator/", "Calculator"),
    ("glosario", "/en/glossary/", "Glossary"),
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


def render_platform_logo(
    platform_id: str,
    platform_name: str,
    size: int = 40,
    lang: str = "es",
    *,
    eager: bool = False,
) -> str:
    filename = find_platform_logo(platform_id)
    if filename:
        alt_text = f"{platform_name} logo" if lang == "en" else f"Logo de {platform_name}"
        alt = html.escape(alt_text, quote=True)
        src = html.escape(f"/logos/{filename}", quote=True)
        loading_attr = 'decoding="async"' if eager else 'loading="lazy" decoding="async"'
        return (
            f'<img class="platform-logo" src="{src}" alt="{alt}" '
            f'width="{size}" height="{size}" {loading_attr}>'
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

        # Proceso de aplicación por rol (T-PROC): pasos ordenados +
        # advertencias, solo con procesos documentados. El EN debe
        # espejar al ES en número de puntos, como test_prep.
        steps = item.get("apply_steps")
        if steps is not None and (
            not isinstance(steps, list) or not steps or not all(is_non_empty_str(s) for s in steps)
        ):
            errors.append(f"{prefix} ({pid}): 'apply_steps' debe ser una lista no vacía de textos.")
        steps_en = item.get("apply_steps_en")
        if steps is not None and (not isinstance(steps_en, list) or len(steps_en or []) != len(steps)):
            errors.append(f"{prefix} ({pid}): 'apply_steps_en' debe tener el mismo número de pasos que 'apply_steps'.")
        warns = item.get("apply_warnings")
        if warns is not None and (
            not isinstance(warns, list) or not warns or not all(is_non_empty_str(w) for w in warns)
        ):
            errors.append(f"{prefix} ({pid}): 'apply_warnings' debe ser una lista no vacía de textos.")
        warns_en = item.get("apply_warnings_en")
        if warns is not None and (not isinstance(warns_en, list) or len(warns_en or []) != len(warns)):
            errors.append(f"{prefix} ({pid}): 'apply_warnings_en' debe tener el mismo número de avisos que 'apply_warnings'.")
        if warns is not None and steps is None:
            errors.append(f"{prefix} ({pid}): 'apply_warnings' sin 'apply_steps' no tiene sentido.")

        # Términos de cobro (T-PAYTAB): medio, frecuencia y día de pago,
        # solo con datos documentados. El EN debe espejar al ES, como
        # apply_steps; el día de pago sin frecuencia no tiene sentido.
        for field, field_en in (
            ("pay_method", "pay_method_en"),
            ("pay_frequency", "pay_frequency_en"),
            ("pay_day", "pay_day_en"),
        ):
            val = item.get(field)
            if val is not None and not is_non_empty_str(val):
                errors.append(f"{prefix} ({pid}): '{field}' debe ser texto o null.")
            val_en = item.get(field_en)
            if val is not None and not is_non_empty_str(val_en):
                errors.append(f"{prefix} ({pid}): '{field_en}' debe espejar a '{field}'.")
            if val is None and val_en is not None:
                errors.append(f"{prefix} ({pid}): '{field_en}' sin '{field}' no tiene sentido.")
        if item.get("pay_day") is not None and item.get("pay_frequency") is None:
            errors.append(f"{prefix} ({pid}): 'pay_day' sin 'pay_frequency' no tiene sentido.")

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
        hours_range = item.get("hours_per_week_range")
        if hours_range is not None and (
            hours is not None or not isinstance(hours_range, list) or len(hours_range) != 2
            or any(type(bound) not in (int, float) or bound <= 0 for bound in hours_range)
            or hours_range[0] > hours_range[1]
        ):
            errors.append(f"{prefix} ({rid}): el rango de horas debe tener dos límites positivos y ordenados, sin horas fijas.")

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

        first_week_pay = item.get("first_week_sprint_pay_usd")
        if first_week_pay is not None and (
            type(first_week_pay) not in (int, float) or first_week_pay <= 0
            or not re.fullmatch(r"\$[\d,]+(?:\.\d+)?/hora", str(item.get("pay")))
        ):
            errors.append(f"{prefix} ({rid}): la tarifa inicial requiere una tarifa posterior única en USD/hora.")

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


MESES_ES_CORTOS = ("ene", "feb", "mar", "abr", "may", "jun",
                   "jul", "ago", "sep", "oct", "nov", "dic")


def format_date_short_es(iso_date: str) -> str:
    """'2026-12-19' -> '19 dic 2026' para etiquetas cortas (swipe)."""
    parsed = date.fromisoformat(iso_date)
    return f"{parsed.day} {MESES_ES_CORTOS[parsed.month - 1]} {parsed.year}"


def format_date_en(iso_date: str) -> str:
    """Fecha en inglés, p. ej. "December 2, 2026" (Fase 1 /en/)."""
    parsed = date.fromisoformat(iso_date)
    return f"{MESES_EN[parsed.month - 1]} {parsed.day}, {parsed.year}"


def pay_to_en(pay: str | None) -> str | None:
    """Pasa una paga por hora de español a inglés ("$30/hora" -> "$30/hr").

    Las pagas de roles.json usan solo "/hora"; los rangos de plataforma
    ya tienen su campo pay_range_en propio. Si aparece otra unidad, se
    deja como está: mejor mostrar el texto original que inventar.
    """
    if pay is None:
        return None
    return pay.replace("/hora", "/hr")


def role_pay_label(role: dict[str, Any], lang: str = "es") -> str:
    pay = role.get("pay")
    first_week_pay = role.get("first_week_sprint_pay_usd")
    if lang == "en":
        pay = pay_to_en(pay)
    if first_week_pay is None:
        return pay or ""
    first = "US" + format_currency(first_week_pay)
    pay = f"US{pay}"
    if lang == "en":
        return f"First-week sprint: {first}/hr, then {pay}"
    return f"Sprint de la primera semana: {first}/hora, luego {pay}"


def role_hours_label(role: dict[str, Any], lang: str = "es") -> str:
    hours_range = role.get("hours_per_week_range")
    hours = role.get("hours_per_week")
    if hours_range:
        label = "–".join(f"{bound:g}" for bound in hours_range)
    elif hours is not None:
        label = f"{hours:g}"
    else:
        return ""
    unit = "h/week" if lang == "en" else "h/semana"
    return f"{label} {unit}"


def role_schedule_label(role: dict[str, Any], lang: str = "es") -> str:
    hours = role_hours_label(role, lang)
    duration = role.get("project_duration_en" if lang == "en" else "project_duration")
    if hours and duration:
        connector = "for" if lang == "en" else "durante"
        return f"{hours} {connector} {duration}"
    return hours or duration or ""


def build_role_page_title(role: dict[str, Any], site_name: str,
                          lang: str = "es") -> str:
    """Título CTR de la ficha (rutina tráfico Cassiel 20 dic 2026).

    Antes: «{rol} — {plataforma} — TrabajaIA», sin la paga que decide el
    clic (CTR ~1% pos 19.6 en Search Console). Ahora la tarifa publicada
    va junto al rol y «desde México» solo si mexico_eligible consta;
    se elige el candidato más completo que quepa en ~70 caracteres y,
    si el rol es larguísimo, se conserva la paga aunque Google recorte
    la cola. Sin paga publicada no se inventa ninguna.
    """
    pay = role_pay_label(role, lang)
    # Loop 27 dic 2026: las variantes AnyoneAI por país (EC/CO/AR/PE)
    # compartían título exacto y se canibalizaban en Google; el país
    # declarado en location entra al título cuando no es México.
    country = ""
    location = str(role.get("location") or "")
    if "·" in location:
        country = location.split("·", 1)[1].strip()
    if role.get("mexico_eligible"):
        mx = "remote from Mexico" if lang == "en" else "remoto desde México"
    elif country:
        mx = f"remote in {country}" if lang == "en" else f"remoto en {country}"
    else:
        mx = ""
    base = f"{role['title']} — {role['platform']}"
    candidates = []
    if pay and mx:
        candidates.append(f"{role['title']} ({pay}) {mx} — "
                          f"{role['platform']} | {site_name}")
    if pay and not country:
        candidates.append(f"{role['title']} ({pay}) — "
                          f"{role['platform']} | {site_name}")
    if not pay and mx:
        candidates.append(f"{base} {mx} | {site_name}")
    if not pay:
        candidates.append(f"{base} | {site_name}")
    # Con paga publicada nunca se sacrifica por caber: es lo que decide
    # el clic aunque Google recorte la cola del título.
    for candidate in candidates:
        if len(candidate) <= 70:
            return candidate
    return candidates[0]


def build_role_meta_description(role: dict[str, Any], lang: str = "es") -> str:
    """Meta description del detalle de un rol (SEO 2 dic 2026).

    Antes era solo role["summary"] (62–140 caracteres; los de Mercor,
    62–74, quedaban cortos para Google). Ahora suma paga, dificultad y
    elegibilidad desde los datos, con tope de 160 caracteres: las frases
    se añaden mientras quepan. Si falta espacio, se abrevia el resumen
    para conservar la tarifa publicada.
    """
    pay = role_pay_label(role, lang)
    if lang == "en":
        summary = role.get("summary_en") or role["summary"]
        difficulty = DIFFICULTY_LABELS_EN.get(role.get("difficulty"), "")
        pay_word, diff_word = "Pays", "Difficulty"
        mx_sentence = "Remote from Mexico."
    else:
        summary = role["summary"]
        difficulty = DIFFICULTY_LABELS.get(role.get("difficulty"), "")
        pay_word, diff_word = "Paga", "Dificultad"
        mx_sentence = "Remoto desde México."
    if role.get("first_week_sprint_pay_usd") is not None:
        return f"{pay}. {role_schedule_label(role, lang)}. {mx_sentence}"
    limit = 160
    pay_sentence = f"{pay_word} {pay}." if pay else ""
    if pay_sentence and len(pay_sentence) <= limit:
        available = limit - len(pay_sentence) - 1
        if available < 2:
            return pay_sentence
        if len(summary) > available:
            summary = shorten(summary, width=available, placeholder="…")
    elif len(summary) > limit:
        summary = shorten(summary, width=limit, placeholder="…")
    sentences = [summary, pay_sentence] if pay_sentence else [summary]
    if difficulty:
        sentences.append(f"{diff_word}: {difficulty.lower()}.")
    if (role.get("mexico_eligible")
            and "México" not in summary and "Mexico" not in summary):
        sentences.append(mx_sentence)
    desc = sentences[0]
    for sentence in sentences[1:]:
        if len(desc) + 1 + len(sentence) <= limit:
            desc += " " + sentence
    return desc


def build_platform_meta_description(platform: dict[str, Any], roles_count: int,
                                    lang: str = "es") -> str:
    """Meta description del detalle de una plataforma (SEO 2 dic 2026).

    Antes era solo "{nombre}: {pay_range}. {focus}." (79 caracteres en
    Mercor). Ahora suma roles abiertos y elegibilidad, con tope de 160.
    """
    if lang == "en":
        pay_range = platform.get("pay_range_en") or platform.get("pay_range")
        focus = platform.get("focus_en") or platform.get("focus")
        eligibility = ("Accepts Mexico." if platform.get("mexico_eligible") is True
                       else "Eligibility unconfirmed.")
        roles_sentence = (
            f"{roles_count} open role{'s' if roles_count != 1 else ''} listed here."
            if roles_count else ""
        )
    else:
        pay_range = platform.get("pay_range")
        focus = platform.get("focus")
        eligibility = ("Acepta México." if platform.get("mexico_eligible") is True
                       else "Elegibilidad sin confirmar.")
        roles_sentence = (
            f"{roles_count} {'rol abierto' if roles_count == 1 else 'roles abiertos'} en TrabajaIA."
            if roles_count else ""
        )
    # Elegibilidad y conteo van antes que el enfoque: con un pay_range
    # largo (Terac) el tope de 160 no debe comerse «Acepta México».
    sentences = [f"{platform['name']}: {pay_range}."]
    if roles_sentence:
        sentences.append(roles_sentence)
    sentences.append(eligibility)
    sentences.append(f"{focus}.")
    desc = sentences[0]
    for sentence in sentences[1:]:
        if len(desc) + 1 + len(sentence) <= 160:
            desc += " " + sentence
    return desc


# --- Páginas programáticas «Trabajar en [Plataforma] desde México» ---
# (auditoría Gemini Top 5, 3 dic 2026). Una página por plataforma en ES
# (/trabajar-en-<id>-desde-mexico/) y EN (/en/work-at-<id>-from-mexico/),
# generadas solo desde platforms.json + roles.json (+ el contexto general
# de México de /mexico/). Solo México tiene elegibilidad documentada:
# el slug y la plantilla dependen del país (MX hoy) y el bloque de
# /mexico/ se generaliza cuando otro país tenga elegibilidad verificada.


def trabajar_slug(platform_id: str, lang: str = "es") -> str:
    """Slug de la página «Trabajar en [Plataforma] desde México» (ES/EN)."""
    if lang == "en":
        return f"work-at-{platform_id}-from-mexico"
    return f"trabajar-en-{platform_id}-desde-mexico"


def build_trabajar_meta_description(platform: dict[str, Any], roles_count: int,
                                    lang: str = "es") -> str:
    """Meta description de la página «Trabajar en [Plataforma] desde
    México», con tope de 160 caracteres (mismo patrón que
    build_platform_meta_description)."""
    if lang == "en":
        pay_range = platform.get("pay_range_en") or platform.get("pay_range")
        focus = platform.get("focus_en") or platform.get("focus")
        eligibility = ("Accepts Mexico." if platform.get("mexico_eligible") is True
                       else "Eligibility unconfirmed.")
        roles_sentence = (
            f"{roles_count} open role{'s' if roles_count != 1 else ''} listed here."
            if roles_count else ""
        )
        first = f"Work at {platform['name']} from Mexico: {pay_range}."
    else:
        pay_range = platform.get("pay_range")
        focus = platform.get("focus")
        eligibility = ("Acepta México." if platform.get("mexico_eligible") is True
                       else "Elegibilidad sin confirmar.")
        roles_sentence = (
            f"{roles_count} {'rol abierto' if roles_count == 1 else 'roles abiertos'} en TrabajaIA."
            if roles_count else ""
        )
        first = f"Trabajar en {platform['name']} desde México: {pay_range}."
    sentences = [first, f"{focus}."]
    if roles_sentence:
        sentences.append(roles_sentence)
    sentences.append(eligibility)
    desc = sentences[0]
    for sentence in sentences[1:]:
        if len(desc) + 1 + len(sentence) <= 160:
            desc += " " + sentence
    return desc


def trabajar_page_blocks(platform: dict[str, Any], roles: list[dict[str, Any]],
                         lang: str = "es") -> dict[str, str]:
    """Bloques propios de la página «Trabajar en [Plataforma] desde México».

    Elegibilidad (documentada o «no verificado» honesto), paga declarada
    por la plataforma (etiquetada como tal, nunca como estadística) y nota
    del semáforo (por rol; sin roles listados no se inventa uno de
    plataforma). Todo desde platforms.json / roles.json.
    """
    name = platform["name"]
    mx = platform.get("mexico_eligible")
    if lang == "en":
        title_elig = "Eligibility from Mexico"
        title_pay = "Pay stated by the platform"
        if mx is True:
            if roles:
                n = len(roles)
                elig_body = (
                    f"TrabajaIA verified that {name} accepts people in Mexico: "
                    f"it has {n} open role{'s' if n != 1 else ''} listed here "
                    "with eligibility verified from Mexico."
                )
            else:
                elig_body = (
                    f"TrabajaIA verified that {name} accepts people in Mexico. "
                    "There are no individual roles listed here today."
                )
        else:
            elig_body = (
                "Eligibility from Mexico not verified: TrabajaIA has not yet "
                f"confirmed that {name} accepts people in Mexico. Check the "
                "original posting before applying."
            )
        pay_range = platform.get("pay_range_en") or platform.get("pay_range")
        if pay_range:
            pay_body = (
                f"{pay_range}. This is the pay the platform states on its "
                "listing, not a statistic computed from the roles below."
            )
        else:
            pay_body = (
                f"No posted pay: {name} does not post a pay range on its "
                "TrabajaIA listing."
            )
        if roles:
            semaforo_note = (
                "Each listed role carries its own truthfulness traffic light: "
                "it measures how much information is documented on the page "
                "(pay, eligibility, process, and duration), not a guarantee "
                "of hiring or pay."
            )
        else:
            semaforo_note = (
                "With no roles listed there is no traffic light: the traffic "
                f"light is per role, not per platform, so none is invented for {name}. "
                "When roles are listed, each one will carry its own."
            )
    else:
        title_elig = "Elegibilidad desde México"
        title_pay = "Paga declarada por la plataforma"
        if mx is True:
            if roles:
                n = len(roles)
                elig_body = (
                    f"TrabajaIA verificó que {name} acepta personas en México: "
                    f"tiene {n} {'rol abierto' if n == 1 else 'roles abiertos'} "
                    "listados aquí con elegibilidad verificada desde México."
                )
            else:
                elig_body = (
                    f"TrabajaIA verificó que {name} acepta personas en México. "
                    "Hoy no hay roles individuales listados aquí."
                )
        else:
            elig_body = (
                "Elegibilidad desde México no verificada: TrabajaIA aún no ha "
                f"confirmado que {name} acepte personas en México. Revisa la "
                "publicación original antes de postularte."
            )
        pay_range = platform.get("pay_range")
        if pay_range:
            pay_body = (
                f"{pay_range}. Es la paga que la plataforma declara en su "
                "ficha, no una estadística calculada desde los roles de abajo."
            )
        else:
            pay_body = (
                f"Sin paga publicada: {name} no publica un rango de paga en su "
                "ficha de TrabajaIA."
            )
        if roles:
            semaforo_note = (
                "Cada rol listado lleva su semáforo de veracidad: mide cuánta "
                "información está documentada en la página (paga, elegibilidad, "
                "proceso y duración), no es una garantía de contratación ni de paga."
            )
        else:
            semaforo_note = (
                "Sin roles listados no hay semáforo: el semáforo es por rol, no "
                f"por plataforma, así que no se inventa uno para {name}. Cuando se "
                "listen roles, cada uno llevará el suyo."
            )
    link_label = ("What to expect working from Mexico" if lang == "en"
                  else "Qué esperar trabajando desde México")
    eligibility_html = (
        '<section class="section" aria-labelledby="titulo-elegibilidad">'
        '<div class="container">'
        f'<h2 class="section-title" id="titulo-elegibilidad">{html.escape(title_elig)}</h2>'
        f"<p>{html.escape(elig_body)} "
        f'<a href="/mexico/">{html.escape(link_label)}</a></p>'
        "</div></section>"
    )
    declared_pay_html = (
        '<section class="section" aria-labelledby="titulo-paga-declarada">'
        '<div class="container">'
        f'<h2 class="section-title" id="titulo-paga-declarada">{html.escape(title_pay)}</h2>'
        f"<p>{html.escape(pay_body)}</p>"
        "</div></section>"
    )
    semaforo_note_html = f'<p class="section-note">{html.escape(semaforo_note)}</p>'
    return {
        "eligibility_html": eligibility_html,
        "declared_pay_html": declared_pay_html,
        "semaforo_note_html": semaforo_note_html,
    }


# Frescura (P2-6): días sin re-verificar a partir de los cuales un rol se
# marca como desactualizado en su página de detalle.
STALE_DAYS = 30


def freshness_label(role: dict[str, Any], today: date | None = None, lang: str = "es") -> tuple[str, str]:
    """Etiqueta de frescura de un rol (P2-6). Devuelve (date_iso, date_label).

    Con fecha de publicación se muestra esa; si no, la última verificación
    en forma relativa ("Verificado hoy" / "hace 1 día" / "hace N días")
    con la fecha absoluta entre paréntesis. Sin 'last_verified' se usa
    'first_seen': la última fecha en la que se sabe que el rol se vio.
    """
    if lang == "en":
        if role.get("published"):
            return role["published"], f"Published on {format_date_en(role['published'])}"
        verified = role.get("last_verified") or role["first_seen"]
        ref = today or hoy_mexico()
        days = (ref - date.fromisoformat(verified)).days
        absolute = format_date_en(verified)
        if days <= 0:
            relative = "Verified today"
        elif days == 1:
            relative = "Verified 1 day ago"
        else:
            relative = f"Verified {days} days ago"
        return verified, f"{relative} ({absolute})"
    if role.get("published"):
        return role["published"], f"Publicado el {format_date_es(role['published'])}"
    verified = role.get("last_verified") or role["first_seen"]
    ref = today or hoy_mexico()
    days = (ref - date.fromisoformat(verified)).days
    absolute = format_date_es(verified)
    if days <= 0:
        relative = "Verificado hoy"
    elif days == 1:
        relative = "Verificado hace 1 día"
    else:
        relative = f"Verificado hace {days} días"
    return verified, f"{relative} ({absolute})"


def is_en_ready_role(role: dict[str, Any]) -> bool:
    """True si un rol tiene sus campos _en para publicarse en /en/.

    Regla del plan (P2-4): sin _en no se publica la ficha en inglés,
    pero la ficha en español no se bloquea.
    """
    return bool(role.get("summary_en") and role.get("type_en"))


def localize_guide_job_links(body_html: str, english_role_ids: set[str], domain: str) -> str:
    """Enlaza la ficha inglesa cuando existe y marca la alternativa en español."""
    pattern = re.compile(
        rf'<a href="(?:https://{re.escape(domain)})?/empleos/(?P<role>[a-z0-9-]+)/?'
        r'(?P<suffix>[?#][^"]*)?"(?P<attrs>[^<>]*)>'
    )

    def replace_link(match: re.Match[str]) -> str:
        role_id = match["role"]
        suffix = match["suffix"] or ""
        attrs = re.sub(r"""\s+hreflang=(?:"[^"]*"|'[^']*')""", "", match["attrs"], flags=re.I)
        if role_id in english_role_ids:
            return f'<a href="/en/jobs/{role_id}/{suffix}"{attrs}>'
        return f'<a href="/empleos/{role_id}/{suffix}" hreflang="es"{attrs}>'

    return pattern.sub(replace_link, body_html)


def is_en_ready_platform(platform: dict[str, Any]) -> bool:
    """True si una plataforma tiene sus campos _en para publicarse en /en/.

    Exige focus_en + pay_range_en, y notes_en si tiene notes, y
    test_prep_en con el mismo número de puntos si tiene test_prep.
    """
    if not (platform.get("focus_en") and platform.get("pay_range_en")):
        return False
    if platform.get("notes") and not platform.get("notes_en"):
        return False
    if platform.get("test_prep"):
        test_prep_en = platform.get("test_prep_en") or []
        if len(test_prep_en) != len(platform["test_prep"]):
            return False
    if platform.get("apply_steps"):
        apply_steps_en = platform.get("apply_steps_en") or []
        if len(apply_steps_en) != len(platform["apply_steps"]):
            return False
    if platform.get("apply_warnings"):
        apply_warnings_en = platform.get("apply_warnings_en") or []
        if len(apply_warnings_en) != len(platform["apply_warnings"]):
            return False
    return True


def is_stale(role: dict[str, Any], today: date | None = None) -> bool:
    """True si el rol lleva más de STALE_DAYS sin re-verificarse (P2-6)."""
    verified = role.get("last_verified") or role.get("first_seen")
    if not verified:
        return False
    ref = today or hoy_mexico()
    return (ref - date.fromisoformat(verified)).days > STALE_DAYS


def build_job_posting_jsonld(role: dict[str, Any], platform: dict[str, Any] | None = None, lang: str = "es", domain: str = "trabajaia.com") -> str:
    """Genera el bloque JSON-LD JobPosting solo para roles con paga publicada.

    Solo va en la ficha de detalle de la vacante: Google for Jobs pide
    el marcado en la página que describe UNA vacante, no en home ni en
    listados (loop 20 dic 2026: había 6 en home y 75 en /empleos/).
    La URL es la canónica interna de la ficha, para que el clic de
    Google llegue a TrabajaIA y de ahí al botón Aplicar con referido;
    nunca un agregador competidor ni el referido directo.
    """
    pay = role.get("pay")
    if role.get("status") == "closed" or not pay or not role.get("id"):
        return ""
    ficha_path = f"/en/jobs/{role['id']}/" if lang == "en" else f"/empleos/{role['id']}/"

    payload: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": role["title"],
        "description": (role.get("summary_en") or role["summary"]) if lang == "en" else role["summary"],
        "datePosted": role.get("published") or role["first_seen"],
        "hiringOrganization": {
            "@type": "Organization",
            "name": role["platform"],
        },
        "jobLocationType": "TELECOMMUTE",
        "applicantLocationRequirements": (
            {"@type": "Country", "name": _country_code}
            if (_country_code := {
                "Argentina": "AR", "Colombia": "CO", "Ecuador": "EC",
                "Perú": "PE", "Chile": "CL", "Brasil": "BR",
                "México": "MX",
            }.get(str(role.get("location", "")).removeprefix("Remoto · ").strip()))
            else [
                {"@type": "Country", "name": c}
                for c in ("MX", "CO", "AR", "CL", "PE")
            ]
        ),
        "url": f"https://{domain}{ficha_path}",
    }

    today = hoy_mexico()
    ref_str = str(role.get("last_verified") or role.get("published") or role.get("first_seen") or "")
    try:
        ref_date = date.fromisoformat(ref_str[:10])
    except ValueError:
        ref_date = today
    base_date = ref_date if (today - ref_date).days <= 30 and ref_date <= today else today
    max_valid = base_date + timedelta(days=30)
    if max_valid < today:
        max_valid = today + timedelta(days=30)
    closes_str = str(role.get("closes") or "")
    if closes_str:
        try:
            closes_date = date.fromisoformat(closes_str[:10])
            payload["validThrough"] = min(closes_date, max_valid).isoformat()
        except ValueError:
            payload["validThrough"] = max_valid.isoformat()
    else:
        payload["validThrough"] = max_valid.isoformat()

    # La postulación es en la plataforma, no en TrabajaIA.
    payload["directApply"] = False

    # employmentType solo donde está documentado, nunca inventado:
    # Terac declara en data/platforms.json que se trabaja como
    # contratista independiente. El resto de plataformas no lo documenta
    # en nuestros datos, así que el campo se omite (auditoría 14 dic).
    if role.get("platform_id") == "terac":
        payload["employmentType"] = "CONTRACTOR"

    # baseSalary con el rango publicado completo (min/max), no solo
    # pagas de un valor: Google for Jobs lo usa para mostrar la tarifa
    # y el rango es el declarado en la vacante, sin estimar nada.
    parsed = parse_pay_range(pay)
    if role.get("first_week_sprint_pay_usd") is not None:
        payload["description"] += (
            f" {role_pay_label(role, lang)}. {role_schedule_label(role, lang)}."
        )
        # baseSalary solo admite una tarifa o rango, sin fases temporales.
    elif parsed is not None:
        low, top = parsed
        value: dict[str, Any] = {"@type": "QuantitativeValue", "unitText": "HOUR"}
        if low is not None and top is not None and low != top:
            value["minValue"] = low
            value["maxValue"] = top
        elif top is not None and low is None:
            value["maxValue"] = top
        else:
            value["value"] = top if top is not None else low
        payload["baseSalary"] = {
            "@type": "MonetaryAmount",
            "currency": "USD",
            "value": value,
        }

    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def _share_target_url(path: str, domain: str, source: str) -> str:
    """URL compartida con UTM medible; la canónica de la página no cambia."""
    sep = "&" if "?" in path else "?"
    return (f"https://{domain}{path}{sep}utm_source={source}"
            "&utm_medium=share&utm_campaign=compartir")


def whatsapp_share_url(text: str, path: str, domain: str = "trabajaia.com") -> str:
    """Enlace wa.me para compartir una página (P1-13).

    El mensaje es el título + la URL de la página con UTM de origen
    (distribución medible, loop 19 dic). Se codifica entero: compartir
    enlaza a nuestra página, nunca a la página externa de aplicar.
    """
    message = f"{text} {_share_target_url(path, domain, 'whatsapp')}"
    return f"https://wa.me/?text={quote(message, safe='')}"


def telegram_share_url(text: str, path: str, domain: str = "trabajaia.com") -> str:
    """Enlace t.me/share para compartir la misma página con UTM propio.

    Es compartir por el lector, no un canal de TrabajaIA: no promete
    alertas por Telegram.
    """
    target = _share_target_url(path, domain, "telegram")
    return (f"https://t.me/share/url?url={quote(target, safe='')}"
            f"&text={quote(text, safe='')}")


def linkedin_share_url(text: str, path: str, domain: str = "trabajaia.com") -> str:
    """Enlace share-offsite de LinkedIn para la misma página (19 dic).

    LinkedIn solo acepta la URL (arma la vista previa con Open Graph);
    `text` se recibe por simetría con WhatsApp/Telegram y no se envía.
    La URL compartida lleva UTM propio y apunta a TrabajaIA, nunca a la
    página externa de aplicar. Va detrás de WhatsApp/Telegram: compartir
    empleo es privado, LinkedIn es el canal público complementario.
    """
    target = _share_target_url(path, domain, "linkedin")
    return ("https://www.linkedin.com/sharing/share-offsite/?url="
            + quote(target, safe=""))


def _ics_escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def weekly_reminder(slug: str, heading: str, domain: str = "trabajaia.com"):
    """Recordatorio semanal sin correo (loop 20 dic ronda 11:42, idea
    Gemini): .ics descargable + Google Calendar, lunes 09:00 hora de
    México (UTC-6 fijo desde 2022, va en UTC para que ningún cliente
    pelee con TZID). Enlaza a la landing con UTM, nunca al referido;
    no promete vacantes nuevas ni horas. Devuelve (ics, google_url).
    """
    today = hoy_mexico()
    monday = today + timedelta(days=(7 - today.weekday()) % 7 or 7)
    start = f"{monday:%Y%m%d}T150000Z"
    end = f"{monday:%Y%m%d}T151500Z"
    target = (f"https://{domain}/{slug}/?utm_source=recordatorio"
              f"&utm_medium=calendario&utm_campaign={slug}")
    title = f"Revisar vacantes: {heading}"
    detail = (f"Lista viva con referido verificado: {target} "
              "Revisa paga, requisitos y fecha antes de postularte; "
              "nunca pagues por postular.")
    ics = "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0",
        "PRODID:-//TrabajaIA//Recordatorio semanal//ES",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
        f"UID:recordatorio-{slug}@trabajaia.com",
        f"DTSTAMP:{today:%Y%m%d}T150000Z",
        f"DTSTART:{start}", f"DTEND:{end}",
        "RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=8",
        "TRANSP:TRANSPARENT",
        f"SUMMARY:{_ics_escape(title)}",
        f"DESCRIPTION:{_ics_escape(detail)}",
        f"URL:{target}", "END:VEVENT", "END:VCALENDAR", "",
    ])
    google = (
        "https://calendar.google.com/calendar/render?action=TEMPLATE"
        f"&text={quote(title, safe='')}&dates={start}/{end}"
        f"&recur={quote('RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=8', safe='')}"
        f"&details={quote(detail, safe='')}"
    )
    return ics, google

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
     "Consulta la ubicación y el horario en cada ficha. La elegibilidad depende "
     "del país indicado para cada vacante."),
    ("¿Cómo aplico?",
     "Cada rol enlaza a la página de su plataforma, donde te postulas y donde "
     "te pagan. Postularse es gratis."),
]


# Preguntas y respuestas visibles de la home en inglés. El texto debe
# coincidir con lo que ve el visitante (src/templates/en/index.html);
# la respuesta de paga es dinámica (faq_pay) y se construye igual en
# ambos lados.
FAQ_ITEMS_EN: list[tuple[str, str]] = [
    ("What are AI training jobs?",
     "They are projects to teach and test AI models. You can rate or "
     "rewrite answers, annotate text, images, or audio, write "
     "instructions, or contribute specialized reviews."),
    ("How much do they pay?",
     "{faq_pay} Pay depends on the project and the platform. "
     "The posted maximum doesn't guarantee income."),
    ("Can I get one with no experience?",
     "Yes. Several roles ask you to read carefully and write clearly. "
     "Almost every platform puts an assessment before paid work."),
    ("Are they remote?",
     "Check each listing for location and schedule. Eligibility depends on the "
     "country listed for each role."),
    ("How do I apply?",
     "Each role links to its platform's page, where you apply and where "
     "you get paid. Applying is free."),
]


def build_faq_jsonld(faq_pay: str, lang: str = "es") -> str:
    """Genera el bloque JSON-LD FAQPage de la home con las 5 preguntas visibles."""
    items = FAQ_ITEMS_EN if lang == "en" else FAQ_ITEMS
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
            for question, answer in items
        ],
    }
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


V5_PLATFORM_ACCENTS: dict[str, str] = {
    "mercor": "#16425B",
    "alignerr": "#B53D20",
    "micro1": "#2D6A4F",
    "anyoneai": "#7C4A03",
    "telus": "#4F3F7A",
    "outlier": "#A61B29",
}
_V5_FALLBACK_ACCENTS: tuple[str, ...] = (
    "#16425B",
    "#B53D20",
    "#2D6A4F",
    "#7C4A03",
    "#4F3F7A",
    "#A61B29",
)


def v5_platform_accent(platform_id: str) -> str:
    """Devuelve un color de acento editorial estable para cualquier plataforma."""
    if platform_id in V5_PLATFORM_ACCENTS:
        return V5_PLATFORM_ACCENTS[platform_id]
    idx = sum(ord(ch) for ch in platform_id) % len(_V5_FALLBACK_ACCENTS)
    return _V5_FALLBACK_ACCENTS[idx]


def v5_platform_mono(name: str) -> str:
    """Construye un monograma legible de 2 caracteres para la tarjeta V5."""
    words = [w for w in re.split(r"[^a-zA-Z0-9]+", name.strip()) if w]
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    alnum = re.sub(r"[^a-zA-Z0-9]", "", name).upper()
    return (alnum[:2] or "IA").ljust(2, "A")


def home_bottom_nav(lang: str = "es") -> str:
    en = lang == "en"
    return render_template(load_template(TEMPLATES_DIR / "partials" / "home-bottom-nav.html"), {
        "nav_label": "Mobile navigation" if en else "Navegación móvil",
        "jobs_url": "/en/jobs/" if en else "#vacantes",
        "jobs_label": "Jobs" if en else "Vacantes",
        "filters_open": (
            '<a class="bnav-btn" href="/en/jobs/#filters-toggle">' if en else
            '<button type="button" class="bnav-btn" id="bnav-filters" '
            'aria-haspopup="dialog" aria-controls="filter-overlay">'
        ),
        "filters_close": "</a>" if en else "</button>",
        "filters_label": "Filters" if en else "Filtros",
        "saved_label": "Saved" if en else "Mi cuenta",
        "saved_dialog": "en-mesa" if en else "mesa-overlay",
        "rates_url": "/en/best-paying/" if en else "/mejor-pagadas/",
        "rates_label": "Rates" if en else "Tarifas",
    })


def build_home_v5_payload(
    open_roles: list[dict[str, Any]],
    platforms_with_roles: list[dict[str, Any]],
    platform_by_id: dict[str, dict[str, Any]],
    legit_by_slug: dict[str, dict[str, Any]],
    rates: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, float]]:
    """Prepara las estructuras JSON de vacantes, plataformas y tasas para la home V5."""
    roles_payload: list[dict[str, Any]] = []
    roles_count_by_plat: dict[str, int] = defaultdict(int)
    for role in open_roles:
        pid = role["platform_id"]
        roles_count_by_plat[pid] += 1
        platform = platform_by_id.get(pid)
        pay_str = role.get("pay") or ""
        pr = parse_pay_range(pay_str)
        if pr is not None:
            p_lo, p_hi = pr
            pay_max = float(p_hi) if p_hi is not None else float(p_lo)
            pay_min = float(p_lo) if p_lo is not None else pay_max
            has_pay = True
        else:
            pay_min = None
            pay_max = None
            has_pay = False
        pay_has_hasta = bool(pay_str and re.search(r"\bhasta\b", pay_str, re.IGNORECASE))
        pay_method = (platform or {}).get("pay_method") or ""
        payouts = [
            part.strip()
            for part in re.split(r"[,/]|\bo\b", pay_method)
            if part.strip() and "no publicado" not in part.strip().casefold()
        ]
        roles_payload.append(
            {
                "id": role["id"],
                "title": role["title"],
                "platform": role["platform"],
                "platformId": pid,
                "platformUrl": f"/plataformas/{pid}",
                "detailUrl": f"/empleos/{role['id']}/",
                "applyUrl": role_apply_url(role, platform),
                "partner": has_referral(role, platform),
                "pay": role_pay_label(role) or "No publicada",
                "firstWeekSprintPayUsd": role.get("first_week_sprint_pay_usd"),
                "payMin": pay_min,
                "payMax": pay_max,
                "payHasHasta": pay_has_hasta,
                "hasPay": has_pay,
                "payNote": role.get("pay_note") or "",
                "publishedSchedule": role_schedule_label(role),
                "difficulty": role["difficulty"],
                "difficultyLabel": DIFFICULTY_LABELS.get(role["difficulty"], role["difficulty"]),
                "sinExperiencia": bool(role.get("sin_experiencia")),
                # Chip «En español»: solo si el título lo dice (Spanish/español),
                # nunca inferido del resumen para no prometer idioma no pedido.
                "esEspanol": bool(re.search(r"\b(spanish|español)\b", role["title"], re.IGNORECASE)),
                "type": role["type"],
                "summary": role["summary"],
                "location": role.get("location") or "Remoto · México",
                "mexicoEligible": bool(role.get("mexico_eligible")),
                "lastVerified": role.get("last_verified") or role["first_seen"],
                "firstSeen": role["first_seen"],
                "payouts": payouts,
                "payoutMethod": pay_method or "No publicado",
                "payoutFreq": (platform or {}).get("pay_frequency") or "No publicado",
            }
        )

    platforms_payload: dict[str, dict[str, Any]] = {}
    for p in platforms_with_roles:
        pid = p["id"]
        legit = legit_by_slug.get(pid) or {}
        ver = legit.get("veredicto") or {}
        score = legit.get("puntuacion") or {}
        semaforo_label = ver.get("etiqueta") or "Datos insuficientes"
        if semaforo_label == "Señales sólidas (Provisional)":
            semaforo_short = "Señales sólidas (Prov.)"
        else:
            semaforo_short = semaforo_label
        val_norm = score.get("valor_normalizado")
        val_cons = score.get("valor_conservador_sin_normalizar")
        score_text = (
            f"{val_norm} / 100 prov. (suelo conservador: {val_cons} / 100)"
            if val_norm is not None and val_cons is not None
            else (ver.get("resumen") or "Sin auditoría")
        )
        checklist: list[dict[str, str]] = []
        for s in (legit.get("senales_confianza") or [])[:4]:
            if s.get("descripcion"):
                checklist.append({"label": s["descripcion"], "status": "ok"})
        for s in (legit.get("senales_alerta") or [])[:2]:
            if s.get("descripcion"):
                checklist.append({"label": s["descripcion"], "status": "warn"})
        if not checklist:
            checklist.append({"label": ver.get("resumen") or "Ver ficha oficial", "status": "warn"})

        pay_method = p.get("pay_method") or "No publicado"
        rails = [
            part.strip()
            for part in re.split(r"[,/]|\bo\b", pay_method)
            if part.strip()
        ] or ["No publicado"]
        platforms_payload[pid] = {
            "id": pid,
            "name": p["name"],
            "mono": v5_platform_mono(p["name"]),
            "accent": v5_platform_accent(pid),
            "semaforo": semaforo_short,
            "semaforoNivel": ver.get("nivel") or "datos_insuficientes",
            "scoreText": score_text,
            "rails": rails,
            "payMethod": pay_method,
            "payFrequency": p.get("pay_frequency") or "No publicada",
            "payRange": p.get("pay_range") or "Varía según rol",
            "process": p.get("focus") or "Proceso directo en plataforma",
            "notes": p.get("notes") or "",
            "warnings": p.get("apply_warnings") or [],
            "url": f"/plataformas/{pid}",
            "roleCount": roles_count_by_plat.get(pid, 0),
            "checklist": checklist,
        }

    rates_map = rates.get("rates") if isinstance(rates.get("rates"), dict) else {}
    return roles_payload, platforms_payload, {k: float(v) for k, v in rates_map.items()}


def role_filter_data(role: dict[str, Any], lang: str = "es") -> dict[str, str]:
    """Campos compartidos por los filtros del catálogo y el recomendador.

    En inglés el tipo se mantiene en español: es la clave del filtro
    (los botones de /en/jobs/ llevan el tipo en español como valor y la
    etiqueta en inglés). La búsqueda y la descripción sí van en inglés.
    """
    if lang == "en":
        return {
            "id": role["id"],
            "platform": role["platform"],
            "difficulty": role["difficulty"],
            "type": role["type"],
            "hasPay": "true" if role.get("pay") else "false",
            "sinExperiencia": "true" if role.get("sin_experiencia") else "false",
            "payTop": str(top) if (top := parse_pay_top(role.get("pay"))) is not None else "",
            "firstSeen": role["first_seen"],
            "search": " ".join([role["title"], role["platform"], role.get("type_en") or role["type"],
                                role.get("summary_en") or role["summary"],
                                DIFFICULTY_LABELS_EN[role["difficulty"]]]),
            "description": f"{role['title']} {role.get('summary_en') or role['summary']}",
        }
    return {
        "id": role["id"],
        "platform": role["platform"],
        "difficulty": role["difficulty"],
        "type": role["type"],
        "hasPay": "true" if role.get("pay") else "false",
        "sinExperiencia": "true" if role.get("sin_experiencia") else "false",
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


def post_deck_key_points_html(post: dict[str, Any], lang: str = "es") -> tuple[str, str]:
    """Bajada (deck) y caja «En corto» desde frontmatter opcional.

    `deck:` una frase que añade información (no repite el título) y
    `key_points:` lista JSON de 3 puntos. Sin esos campos devuelve
    ("", "") y la guía se renderiza como antes.
    """
    deck = post.get("deck")
    deck_html = ""
    if isinstance(deck, str) and deck.strip():
        deck_html = f'<p class="post-deck">{html.escape(deck.strip())}</p>'
    points = post.get("key_points")
    key_points_html = ""
    if (
        isinstance(points, list)
        and len(points) == 3
        and all(isinstance(p, str) and p.strip() for p in points)
    ):
        label = "In short" if lang == "en" else "En corto"
        items = "".join(f"<li>{html.escape(p.strip())}</li>" for p in points)
        key_points_html = (
            f'<aside class="key-points" aria-label="{label}">'
            f"<strong>{label}</strong><ul>{items}</ul></aside>"
        )
    return deck_html, key_points_html


def discover_apply_top_html(item: dict[str, Any], platform_by_id: dict[str, Any] | None = None) -> str:
    """Tarjeta/botón de aplicar con referido arriba del contenido."""
    pid = item.get("platform") or item.get("referral_id")
    plat = (platform_by_id or {}).get(pid) if pid else None
    url = item.get("cta_url") or (plat.get("referral_url") if plat else None) or (plat.get("url") if plat else None)
    if not url:
        return ""
    name = (plat.get("name") if plat else None) or item.get("platform_name") or str(pid or "la plataforma")
    pay_line = item.get("pay_summary") or (plat.get("pay_range") if plat else "")
    elig_line = item.get("eligibility") or (plat.get("eligibility") if plat else "")
    meta_parts = [f"<strong>{html.escape(str(name))}</strong>"]
    if pay_line:
        meta_parts.append(html.escape(str(pay_line)))
    if elig_line:
        meta_parts.append(html.escape(str(elig_line)))
    return (
        '<div class="discover-cta-top" role="region" aria-label="Aplicar rápido">'
        f'<div class="discover-cta-top__meta">{" · ".join(meta_parts)}</div>'
        f'<a class="btn btn--primary" href="{html.escape(str(url), quote=True)}" target="_blank" '
        'rel="sponsored nofollow noopener noreferrer">'
        f'Aplicar en {html.escape(str(name))} →</a>'
        '<p class="discover-affiliate-note">'
        'Enlace de referido: si te registras desde aquí, TrabajaIA puede recibir una comisión sin costo extra para ti.'
        '</p></div>'
    )


def discover_pros_contras_html(item: dict[str, Any]) -> str:
    """Bloque de pros y contras breves de la plataforma/vacante."""
    pros = item.get("pros") if isinstance(item.get("pros"), list) else []
    contras = item.get("contras") if isinstance(item.get("contras"), list) else []
    pros_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in pros if str(x).strip())
    contras_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in contras if str(x).strip())
    if not pros_items and not contras_items:
        return ""
    parts = ['<section class="discover-pros-contras" aria-label="Lo bueno y lo mejorable">']
    if pros_items:
        parts.append(f'<div class="discover-pros"><h2>Lo bueno</h2><ul>{pros_items}</ul></div>')
    if contras_items:
        parts.append(f'<div class="discover-contras"><h2>Lo mejorable</h2><ul>{contras_items}</ul></div>')
    parts.append('</section>')
    return "".join(parts)


def discover_faq_html(item: dict[str, Any]) -> str:
    """Sección de preguntas frecuentes (HTML) desde frontmatter `faq`."""
    faq = item.get("faq")
    if not isinstance(faq, list) or not faq:
        return ""
    items = []
    for entry in faq:
        if isinstance(entry, dict) and entry.get("q") and entry.get("a"):
            items.append(
                '<details class="discover-faq__item">'
                f'<summary>{html.escape(str(entry["q"]))}</summary>'
                f'<p>{html.escape(str(entry["a"]))}</p>'
                '</details>'
            )
    if not items:
        return ""
    return (
        '<section class="discover-faq" aria-label="Preguntas frecuentes">'
        '<h2>Preguntas frecuentes</h2>'
        f'{"".join(items)}'
        '</section>'
    )


def discover_faq_jsonld(item: dict[str, Any]) -> str:
    """JSON-LD FAQPage cuando el post/noticia incluye `faq` estructurado."""
    faq = item.get("faq")
    if not isinstance(faq, list) or not faq:
        return ""
    entities = []
    for entry in faq:
        if isinstance(entry, dict) and entry.get("q") and entry.get("a"):
            entities.append({
                "@type": "Question",
                "name": str(entry["q"]),
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": str(entry["a"]),
                },
            })
    if not entities:
        return ""
    payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": entities,
    }
    return (
        '\n<script type="application/ld+json">'
        + json.dumps(payload, ensure_ascii=False)
        + '</script>'
    )


def discover_comparison_html(item: dict[str, Any], platform_by_id: dict[str, Any] | None = None) -> str:
    """Modelo 4 (Expansión) para TrabajaIA: comparativo A vs B («cuál paga mejor por tu tiempo»).

    Solo se renderiza si `template == "expansion_comparativo"` o si el item
    incluye `platform_a` y `platform_b`. Usa «probé» únicamente cuando
    `tested_real` es verdadero y existe `test_record`; en otro caso usa «comparé».
    """
    plat_a = item.get("platform_a")
    plat_b = item.get("platform_b")
    if item.get("template") != "expansion_comparativo" and not (isinstance(plat_a, dict) and isinstance(plat_b, dict)):
        return ""

    platform_by_id = platform_by_id or {}
    has_real_test = bool(item.get("tested_real")) and bool(str(item.get("test_record") or "").strip())
    verb = "Probé" if has_real_test else "Comparé"
    parts: list[str] = []

    mc = item.get("market_context")
    if isinstance(mc, dict) and mc.get("text"):
        src = str(mc.get("source") or "").strip()
        src_url = str(mc.get("url") or "").strip()
        src_html = ""
        if src:
            if src_url:
                src_html = f' <span class="discover-cmp__source">Fuente: <a href="{html.escape(src_url, quote=True)}" rel="noopener nofollow">{html.escape(src)}</a></span>'
            else:
                src_html = f' <span class="discover-cmp__source">Fuente: {html.escape(src)}</span>'
        parts.append(
            '<section class="discover-cmp__context" aria-label="Contexto de mercado">'
            '<h2>Contexto de mercado</h2>'
            f'<p>{html.escape(str(mc["text"]))}{src_html}</p>'
            '</section>'
        )

    rows = item.get("comparison_table")
    if isinstance(rows, list) and rows:
        label_a = html.escape(str((plat_a or {}).get("name") or "Plataforma A"))
        label_b = html.escape(str((plat_b or {}).get("name") or "Plataforma B"))
        body_rows = []
        for r in rows:
            if isinstance(r, dict):
                feat = html.escape(str(r.get("feature") or r.get("criterio") or ""))
                va = html.escape(str(r.get("a") or r.get("platform_a") or ""))
                vb = html.escape(str(r.get("b") or r.get("platform_b") or ""))
                if feat:
                    body_rows.append(f'<tr><th scope="row">{feat}</th><td>{va}</td><td>{vb}</td></tr>')
        if body_rows:
            parts.append(
                '<section class="discover-cmp__table" aria-label="Tabla comparativa">'
                f'<h2>{verb} lado a lado</h2>'
                f'<table><thead><tr><th>Criterio</th><th>{label_a}</th><th>{label_b}</th></tr></thead>'
                f'<tbody>{"".join(body_rows)}</tbody></table>'
                '</section>'
            )

    diff = item.get("big_difference")
    if isinstance(diff, str) and diff.strip():
        parts.append(
            '<section class="discover-cmp__diff" aria-label="La gran diferencia">'
            '<h2>La gran diferencia por tu tiempo</h2>'
            f'<p>{html.escape(diff.strip())}</p>'
            '</section>'
        )

    cards = []
    for role_label, p in (("Plataforma A", plat_a), ("Plataforma B", plat_b)):
        if not isinstance(p, dict):
            continue
        pid = p.get("id") or ""
        ref = platform_by_id.get(pid) or {}
        name = html.escape(str(p.get("name") or ref.get("name") or role_label))
        pay = html.escape(str(p.get("pay_summary") or ""))
        checked = html.escape(str(p.get("pay_verified") or item.get("pay_verified") or ""))
        url = str(p.get("cta_url") or p.get("referral_url") or p.get("url") or "").strip()
        meta = f"{pay} · verificado {checked}" if pay and checked else (pay or f"verificado {checked}" if checked else "")
        btn = (
            f'<a class="discover-cmp__cta" href="{html.escape(url, quote=True)}" rel="sponsored nofollow noopener">Ir a {name}</a>'
            if url else ""
        )
        cards.append(
            '<div class="discover-cmp__card">'
            f'<span class="discover-cmp__role">{html.escape(role_label)}</span>'
            f'<h3>{name}</h3>'
            + (f'<p class="discover-cmp__pay">{meta}</p>' if meta else "")
            + btn
            + '</div>'
        )
    if cards:
        parts.append(
            '<section class="discover-cmp__offers" aria-label="Pagas verificadas y referidos">'
            f'<div class="discover-cmp__grid">{"".join(cards)}</div>'
            '<p class="discover-cmp__disclosure">Enlaces de referido: si te registras desde aquí, TrabajaIA puede recibir una comisión sin costo extra para ti.</p>'
            '</section>'
        )

    profiles = item.get("verdict_profiles")
    if isinstance(profiles, list) and profiles:
        items_html = []
        for entry in profiles:
            if isinstance(entry, dict) and entry.get("profile") and (entry.get("pick") or entry.get("reason")):
                pick = html.escape(str(entry.get("pick") or ""))
                reason = html.escape(str(entry.get("reason") or ""))
                text = f"<strong>{pick}</strong> — {reason}" if pick and reason else (f"<strong>{pick}</strong>" if pick else reason)
                items_html.append(f'<li><strong>{html.escape(str(entry["profile"]))}:</strong> {text}</li>')
        if items_html:
            parts.append(
                '<section class="discover-cmp__verdict" aria-label="Veredicto por perfil">'
                '<h2>Veredicto por perfil (sin ganador único)</h2>'
                f'<ul>{"".join(items_html)}</ul>'
                '</section>'
            )

    return "".join(parts)


def load_country_extra(slug: str) -> str:
    """Contenido profundo opcional de una página de país (T-MX).

    Si existe `data/countries/<slug>.md` se renderiza a HTML y se envuelve
    en una sección con id `que-esperar`; si no existe, devuelve "" y la
    página de país se construye igual que antes (roles + plataformas).
    El contenido es solo Markdown de datos: nunca lleva cifras de paga
    (esas salen de roles.json/platforms.json).
    """
    extra_path = DATA_DIR / "countries" / f"{slug}.md"
    if not extra_path.exists():
        return ""
    body_html = render_post_markdown(extra_path.read_text(encoding="utf-8"))
    return (
        '<section class="section" id="que-esperar">\n'
        '<div class="container">\n'
        f"{body_html}\n"
        "</div>\n"
        "</section>"
    )


def validate_post_file(
    frontmatter: dict[str, Any],
    body: str,
    stem: str,
    platforms_by_id: dict[str, str],
    seen_slugs: set[str],
    register_slug: bool = True,
) -> tuple[list[str], int | None, int | None]:
    """Valida un archivo de post (publicado o borrador) con las mismas reglas.

    Devuelve (errores, ancho de imagen, alto de imagen). Cuando
    `register_slug` es True, un slug válido se registra en `seen_slugs`
    (pasa de publicados); los borradores solo consultan el conjunto, no
    lo modifican, para que un borrador nunca le robe el slug a un
    publicado que se procesa después.
    """
    file_errors: list[str] = []
    slug = frontmatter.get("slug")
    if not isinstance(slug, str) or not SLUG_ID_RE.fullmatch(slug):
        file_errors.append("slug inválido o ausente")
    elif slug != stem:
        file_errors.append(f"el slug '{slug}' no coincide con el nombre del archivo")
    elif slug in seen_slugs:
        file_errors.append(f"slug duplicado '{slug}'")
    elif register_slug:
        seen_slugs.add(slug)
    for field in ("title", "description", "author"):
        value = frontmatter.get(field)
        if not isinstance(value, str) or not value.strip():
            file_errors.append(f"campo '{field}' vacío o ausente")
    description = frontmatter.get("description")
    if isinstance(description, str) and len(description) > 160:
        file_errors.append(
            f"'description' tiene {len(description)} caracteres (tope 160 para la meta description)"
        )
    date_value = frontmatter.get("date")
    date_ok = False
    if not isinstance(date_value, str) or not DATE_RE.fullmatch(date_value):
        file_errors.append("fecha inválida (usa AAAA-MM-DD)")
    else:
        try:
            date.fromisoformat(date_value)
            date_ok = True
        except ValueError:
            file_errors.append(f"fecha no existe: {date_value}")
    updated_value = frontmatter.get("updated")
    if updated_value is not None:
        if not isinstance(updated_value, str) or not DATE_RE.fullmatch(updated_value):
            file_errors.append("fecha de actualización inválida (usa AAAA-MM-DD)")
        else:
            try:
                updated_date = date.fromisoformat(updated_value)
            except ValueError:
                file_errors.append(f"fecha de actualización no existe: {updated_value}")
            else:
                if date_ok and updated_date < date.fromisoformat(date_value):
                    file_errors.append(
                        "la fecha de actualización es anterior a la de publicación"
                    )
    deck = frontmatter.get("deck")
    if deck is not None and (not isinstance(deck, str) or not deck.strip() or len(deck) > 220):
        file_errors.append("'deck' debe ser una frase de hasta 220 caracteres")
    key_points = frontmatter.get("key_points")
    if key_points is not None and (
        not isinstance(key_points, list)
        or len(key_points) != 3
        or not all(isinstance(p, str) and p.strip() and len(p) <= 180 for p in key_points)
    ):
        file_errors.append("'key_points' debe ser una lista de 3 puntos de hasta 180 caracteres")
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
    return file_errors, image_width, image_height


def load_posts(
    posts_dir: Path, platforms_by_id: dict[str, str], lang: str = "es"
) -> tuple[list[dict[str, Any]], list[str], int]:
    """Carga y valida los posts de data/posts/*.md.

    Devuelve (posts ordenados por fecha descendente, errores, borradores).
    Un post con `draft: true` en el frontmatter es un borrador: se valida
    con las mismas reglas que un publicado (slug, fechas, plataforma,
    imagen, cuerpo, sin puntos por revisar) pero no se genera. Un error
    en un borrador también rompe el build: un borrador inválido solo
    falla al publicar si nadie lo detecta antes. Un post con puntos por
    revisar (<!-- REVISAR: -->) es un error: no se publica contenido con
    preguntas abiertas.
    """
    errors: list[str] = []
    posts: list[dict[str, Any]] = []
    drafts = 0
    if not posts_dir.is_dir():
        return posts, errors, drafts
    seen_slugs: set[str] = set()
    parsed: list[tuple[Path, str, dict[str, Any], str]] = []
    for path in sorted(posts_dir.glob("*.md")):
        label = f"posts/{path.name}"
        try:
            frontmatter, body = parse_post_file(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
            continue
        parsed.append((path, label, frontmatter, body))
    # Pasa 1: publicados (registran sus slugs).
    for path, label, frontmatter, body in parsed:
        if str(frontmatter.get("draft", "")).strip().lower() == "true":
            continue
        file_errors, image_width, image_height = validate_post_file(
            frontmatter, body, path.stem, platforms_by_id, seen_slugs
        )
        if file_errors:
            errors.extend(f"{label}: {msg}" for msg in file_errors)
            continue
        posts.append(
            {
                **frontmatter,
                "platform_name": (
                    platforms_by_id.get(frontmatter.get("platform"), "")
                    if frontmatter.get("platform")
                    else ""
                ),
                "body_html": render_post_markdown(body),
                "date_label": (
                    format_date_en(frontmatter.get("date"))
                    if lang == "en"
                    else format_date_es(frontmatter.get("date"))
                ),
                "image_url": f"/blog/{frontmatter.get('image')}" if frontmatter.get("image") else "",
                "image_width": image_width,
                "image_height": image_height,
            }
        )
    # Pasa 2: borradores (se validan igual, no se generan ni registran slugs).
    for path, label, frontmatter, body in parsed:
        if str(frontmatter.get("draft", "")).strip().lower() != "true":
            continue
        file_errors, _, _ = validate_post_file(
            frontmatter, body, path.stem, platforms_by_id, seen_slugs, register_slug=False
        )
        if file_errors:
            errors.extend(f"{label}: {msg}" for msg in file_errors)
            continue
        drafts += 1
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts, errors, drafts


def load_comparison_files(
    comp_dir: Path, platforms_by_id: dict[str, str], kind: str
) -> tuple[list[dict[str, Any]], list[str]]:
    """Carga y valida las páginas de comparativas, alternativas o landing pages (ítem 2 y 6).

    Archivos Markdown en data/comparativas/ (type: comparativa, con
    `platforms: [a, b]`), data/alternativas/ (type: alternativas, con
    `target_platform`) o data/landing_pages/ (type: landing, con `path`:
    la URL canónica, p. ej. /areas/medicos/). Mismo frontmatter mínimo
    que los posts (slug == nombre de archivo, title, description ≤160,
    author, fecha válida) más `faq`: 4 pares [pregunta, respuesta] para
    el esquema FAQ y la sección visible. Devuelve (páginas ordenadas por
    slug, errores). Un archivo inválido rompe el build, como un post inválido.
    """
    errors: list[str] = []
    items: list[dict[str, Any]] = []
    if not comp_dir.is_dir():
        return items, errors
    seen_slugs: set[str] = set()
    seen_paths: set[str] = set()
    for path in sorted(comp_dir.glob("*.md")):
        label = f"{comp_dir.name}/{path.name}"
        try:
            frontmatter, body = parse_post_file(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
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
        description = frontmatter.get("description")
        if isinstance(description, str) and len(description) > 160:
            file_errors.append(
                f"'description' tiene {len(description)} caracteres (tope 160 para la meta description)"
            )
        date_value = frontmatter.get("date")
        if not isinstance(date_value, str) or not DATE_RE.fullmatch(date_value):
            file_errors.append("fecha inválida (usa AAAA-MM-DD)")
        else:
            try:
                date.fromisoformat(date_value)
            except ValueError:
                file_errors.append(f"fecha no existe: {date_value}")
        if frontmatter.get("type") != kind:
            file_errors.append(f"'type' debe ser '{kind}'")
        if kind == "comparativa":
            platforms = frontmatter.get("platforms")
            if (
                not isinstance(platforms, list)
                or len(platforms) != 2
                or not all(isinstance(p, str) for p in platforms)
            ):
                file_errors.append("'platforms' debe ser una lista de 2 plataformas")
            elif any(p not in platforms_by_id for p in platforms):
                file_errors.append(f"plataforma desconocida en 'platforms': {platforms!r}")
        elif kind == "landing":
            path_value = frontmatter.get("path")
            if not isinstance(path_value, str) or not LANDING_PATH_RE.fullmatch(path_value):
                file_errors.append("'path' inválido (usa /slug/ o /areas/slug/)")
            elif path_value in seen_paths:
                file_errors.append(f"'path' duplicado '{path_value}'")
            else:
                seen_paths.add(path_value)
        else:
            target = frontmatter.get("target_platform")
            if not isinstance(target, str) or target not in platforms_by_id:
                file_errors.append(f"'target_platform' desconocido: {target!r}")
        faq = frontmatter.get("faq")
        if (
            not isinstance(faq, list)
            or len(faq) != 4
            or not all(
                isinstance(pair, list) and len(pair) == 2
                and all(isinstance(x, str) and x.strip() for x in pair)
                for pair in faq
            )
        ):
            file_errors.append("'faq' debe ser una lista de 4 pares [pregunta, respuesta]")
        if not body.strip():
            file_errors.append("cuerpo vacío")
        if "<!-- REVISAR:" in body:
            file_errors.append("tiene punto(s) por revisar (<!-- REVISAR: -->) — resuélvelos antes de publicar")
        if file_errors:
            errors.extend(f"{label}: {msg}" for msg in file_errors)
            continue
        items.append(
            {
                **frontmatter,
                "body_html": render_post_markdown(body),
                "date_label": format_date_es(frontmatter.get("date")),
            }
        )
    items.sort(key=lambda item: item["slug"])
    return items, errors


def build_comparison_jsonld(item: dict[str, Any], domain: str, canonical_path: str) -> str:
    """JSON-LD Article + FAQPage de una comparativa o página de alternativas."""
    payload = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": item["title"],
        "description": item["description"],
        "datePublished": item["date"],
        "author": {"@type": "Person", "name": item["author"]},
        "mainEntityOfPage": f"https://{domain}{canonical_path}",
    }
    faq_payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }
            for question, answer in item["faq"]
        ],
    }
    article = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    faq = json.dumps(faq_payload, ensure_ascii=False).replace("</", r"<\/")
    return (
        f'<script type="application/ld+json">{article}</script>\n'
        f'<script type="application/ld+json">{faq}</script>'
    )


def build_post_jsonld(post: dict[str, Any], domain: str, lang: str = "es") -> str:
    """JSON-LD BlogPosting de un post (mismo patrón que los roles)."""
    payload = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "inLanguage": "en" if lang == "en" else "es-MX",
        "datePublished": post["date"],
        "author": {"@type": "Person", "name": post["author"]},
        "publisher": {
            "@type": "Organization",
            "name": "TrabajaIA",
            "url": f"https://{domain}/",
            "logo": {
                "@type": "ImageObject",
                "url": f"https://{domain}/og-image.jpg",
            },
        },
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": f"https://{domain}/en/guides/{post['slug']}" if lang == "en" else f"https://{domain}/guias/{post['slug']}",
        },
    }
    if post.get("updated") and post["updated"] != post["date"]:
        payload["dateModified"] = post["updated"]
    if post.get("image_url"):
        payload["image"] = f"https://{domain}{post['image_url']}"
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def render_post_card(
    template: str,
    post: dict[str, Any],
    lang: str = "es",
    *,
    eager: bool = False,
) -> str:
    platform_html = ""
    if post.get("platform_name"):
        platform_url = (
            f"/en/platforms/{html.escape(post['platform'], quote=True)}"
            if lang == "en"
            else f"/plataformas/{html.escape(post['platform'], quote=True)}"
        )
        platform_html = (
            f' · <a href="{platform_url}">'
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
        dims_attr = ""
        if post.get("image_width") and post.get("image_height"):
            dims_attr = f'width="{post["image_width"]}" height="{post["image_height"]}" '
        load_attr = 'fetchpriority="high" decoding="async"' if eager else 'loading="lazy" decoding="async"'
        image_html = (
            f'<img class="post-card-image" src="{html.escape(post["image_url"], quote=True)}" '
            f'alt="{html.escape(post.get("image_alt", ""), quote=True)}" '
            f'{dims_attr}{load_attr}>'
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


def _frontmatter_int(value: Any) -> int | None:
    """Entero desde un valor de frontmatter (texto o entero); None si no es entero."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def load_modules(
    academia_dir: Path, post_slugs: set[str]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Carga y valida los módulos de la Academia (data/academia/*.md).

    Reutiliza el pipeline de posts (mismo frontmatter mínimo, mismo
    render Markdown, mismas reglas de descripción ≤160 y cuerpo sin
    puntos por revisar) y añade los campos propios del módulo:
    `dificultad` (sencilla/media/alta), `tiempo_min` (entero positivo,
    minutos estimados de lectura) y `orden` (entero, orden pedagógico
    en el índice; único). Los slugs de módulo no pueden chocar con los
    de las guías, aunque vivan en otra ruta, para no confundir.
    Devuelve (módulos ordenados por `orden`, errores).
    """
    errors: list[str] = []
    modules: list[dict[str, Any]] = []
    if not academia_dir.is_dir():
        return modules, errors
    seen_slugs: set[str] = set(post_slugs)
    seen_orders: set[int] = set()
    parsed: list[tuple[Path, str, dict[str, Any], str]] = []
    for path in sorted(academia_dir.glob("*.md")):
        label = f"academia/{path.name}"
        try:
            frontmatter, body = parse_post_file(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
            continue
        parsed.append((path, label, frontmatter, body))
    for path, label, frontmatter, body in parsed:
        file_errors, _, _ = validate_post_file(
            frontmatter, body, path.stem, {}, seen_slugs
        )
        dificultad = frontmatter.get("dificultad")
        if dificultad not in ("sencilla", "media", "alta"):
            file_errors.append(
                "'dificultad' debe ser sencilla, media o alta"
            )
        # El frontmatter llega como texto: normalizar a entero aquí.
        tiempo = _frontmatter_int(frontmatter.get("tiempo_min"))
        if tiempo is None or tiempo <= 0:
            file_errors.append("'tiempo_min' debe ser un entero positivo (minutos)")
        else:
            frontmatter["tiempo_min"] = tiempo
        orden = _frontmatter_int(frontmatter.get("orden"))
        if orden is None or orden <= 0:
            file_errors.append("'orden' debe ser un entero positivo")
        elif orden in seen_orders:
            file_errors.append(f"'orden' duplicado: {orden}")
        else:
            seen_orders.add(orden)
            frontmatter["orden"] = orden
        if file_errors:
            errors.extend(f"{label}: {msg}" for msg in file_errors)
            continue
        modules.append(
            {
                **frontmatter,
                "body_html": render_post_markdown(body),
                "date_label": format_date_es(frontmatter.get("date")),
            }
        )
    modules.sort(key=lambda m: (m["orden"], m["slug"]))
    return modules, errors


def build_module_jsonld(module: dict[str, Any], domain: str) -> str:
    """JSON-LD BlogPosting de un módulo de la Academia (igual que las guías)."""
    payload = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": module["title"],
        "description": module["description"],
        "datePublished": module["date"],
        "author": {"@type": "Person", "name": module["author"]},
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": f"https://{domain}/academia/{module['slug']}",
        },
    }
    if module.get("updated") and module["updated"] != module["date"]:
        payload["dateModified"] = module["updated"]
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


DIFICULTAD_LABEL = {
    "sencilla": "Sencilla",
    "media": "Media",
    "alta": "Alta",
}


def render_module_card(module: dict[str, Any]) -> str:
    """Tarjeta de un módulo en el índice de la Academia: título,
    descripción, dificultad y tiempo estimado de lectura."""
    dificultad = DIFICULTAD_LABEL.get(module["dificultad"], module["dificultad"])
    return (
        '<article class="post-card module-card">'
        f'<h3><a href="/academia/{html.escape(module["slug"], quote=True)}">'
        f"{html.escape(module['title'])}</a></h3>"
        f'<p class="post-meta"><span class="badge badge--{html.escape(module["dificultad"], quote=True)}">{html.escape(dificultad)}</span>'
        f' · {int(module["tiempo_min"])} min de lectura</p>'
        f"<p>{html.escape(module['description'])}</p>"
        "</article>"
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
    # Agregadores donde la cosecha diaria ya encontró roles de nuestras
    # plataformas (14 dic 2026: Mercor vía Jobgether, Careers.sh e
    # Himalayas). Hoy el referido de plataforma los tapa, pero si un rol
    # sin referido llegara con esa procedencia, el botón no debe regalar
    # el clic al agregador.
    "jobgether.com",
    "careers.sh",
    "himalayas.app",
})


def _is_aggregator_url(url: str | None) -> bool:
    """True si la URL pertenece a un agregador competidor (o subdominio)."""
    if not url:
        return False
    host = urlsplit(url).netloc.lower().split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return any(
        host == domain or host.endswith("." + domain)
        for domain in COMPETITOR_AGGREGATORS
    )


# Marcadores de un referido real en la URL. Un referral_url sin marcador
# (p. ej. la home oficial pegada por error) NO cuenta como referido: así
# el aviso de cada ficha y la marca «Socio» nunca afirman una comisión
# que no existe.
REFERRAL_MARKER_RE = re.compile(r"refer|via=|ref=|/learn/r/", re.IGNORECASE)


def _is_referral_url(url: str | None) -> bool:
    return bool(url and REFERRAL_MARKER_RE.search(url))


def has_referral(role: dict[str, Any], platform: dict[str, Any] | None = None) -> bool:
    """True si el botón «Aplicar» del rol lleva un referido real."""
    if _is_referral_url(role.get("referral_url")):
        return True
    return bool(platform and _is_referral_url(platform.get("referral_url")))


def direct_apply_html(role, platform=None, lang="es", referral_count=None, total_ai_count=None):
    """Transparencia doble enlace (loop 20 dic, patrón aitrainers.jobs):
    referido primero en el CTA; directo secundario y discreto solo si
    existe URL propia distinta y no es agregador competidor. Contador
    automático sobre vacantes IA (no Empleos LATAM) en este corte."""
    parts=[]
    direct=role.get("url") or ""
    if has_referral(role, platform) and direct and not _is_aggregator_url(direct) and direct != role_apply_url(role, platform):
        label="Direct link (no referral)" if lang=="en" else "Directo sin referido"
        parts.append(f'<a href="{html.escape(direct, quote=True)}" target="_blank" rel="noopener">{label}</a>')
    if referral_count is not None and total_ai_count:
        parts.append(f"{referral_count} of {total_ai_count} AI roles with a referral link in this snapshot" if lang=="en" else f"{referral_count} de {total_ai_count} vacantes IA con enlace de referido en este corte")
    return f'<p class="form-note">{" · ".join(parts)}</p>' if parts else ""


def top_decile_threshold(open_roles: list, platform_by_id: dict):
    """Umbral Top 10% honesto (loop 20 dic 2026, adaptación de
    aitrainers.jobs; Gemini Helio Alto: punto medio, no techo, para
    no inflar la promesa): percentil 90 (rango más cercano) del
    punto medio del rango publicado, solo roles abiertos con
    referido verificado y rango completo. Muestra explícita y
    mínimo 10: sin muestra suficiente, None y la página no afirma
    ningún umbral."""
    tops = sorted(
        (rng[0] + rng[1]) / 2 for r in open_roles
        if has_referral(r, platform_by_id.get(r["platform_id"]))
        for rng in [parse_pay_range(r.get("pay"))]
        if rng and rng[0] is not None and rng[1] is not None
    )
    if len(tops) < 10:
        return None, len(tops)
    import math
    return tops[math.ceil(0.9 * len(tops)) - 1], len(tops)


def pay_median_midpoint(open_roles: list, platform_by_id: dict):
    """Mediana del punto medio publicado (loop 21 dic ronda 03:42,
    adaptación «respuesta rápida» aitrainers.jobs): solo abiertos con
    referido verificado y rango completo; muestra <10 devuelve
    (None, n) y ninguna superficie afirma mediana sin muestra."""
    mids = sorted(
        (rng[0] + rng[1]) / 2 for r in open_roles
        if has_referral(r, platform_by_id.get(r["platform_id"]))
        for rng in [parse_pay_range(r.get("pay"))]
        if rng and rng[0] is not None and rng[1] is not None
    )
    if len(mids) < 10:
        return None, len(mids)
    n = len(mids)
    return (mids[n // 2] if n % 2 else (mids[n // 2 - 1] + mids[n // 2]) / 2), n


def pay_percentile_band(open_roles: list, platform_by_id: dict):
    """Rango habitual p25-p75 del punto medio publicado (loop 27 dic
    2026 07:53, aitrainers.jobs pay-data: mitad central visible):
    solo abiertos con referido y rango completo, muestra >=20 o no
    se afirma banda. Devuelve (p25, p75, n)."""
    mids = sorted(
        (rng[0] + rng[1]) / 2 for r in open_roles
        if has_referral(r, platform_by_id.get(r["platform_id"]))
        for rng in [parse_pay_range(r.get("pay"))]
        if rng and rng[0] is not None and rng[1] is not None
    )
    if len(mids) < 20:
        return None, None, len(mids)
    import math
    return (mids[math.ceil(0.25 * len(mids)) - 1],
            mids[math.ceil(0.75 * len(mids)) - 1], len(mids))

def write_og_top_image(dest, threshold, n_roles, date_label):
    """Tarjeta OG 1200x630 generada en build (loop 20 dic 23:27):
    compartir /mejor-pagadas/ o /descubre/ en WhatsApp/X/LinkedIn con
    el dato vivo (umbral top 10% por punto medio, conteo y fecha de
    revisión), nunca el techo outlier ni promesa de pago. Si PIL o la
    fuente faltan, devuelve False y la página usa la OG de marca."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        img = Image.new("RGB", (1200, 630), (14, 18, 22))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 1200, 14], fill=(184, 74, 38))
        d.text((72, 64), "TrabajaIA", font=ImageFont.truetype(bold, 54), fill=(246, 243, 236))
        d.text((72, 150), "Vacantes de entrenamiento de IA", font=ImageFont.truetype(bold, 54), fill=(246, 243, 236))
        d.text((72, 222), "remotas desde México y LATAM", font=ImageFont.truetype(bold, 54), fill=(246, 243, 236))
        if threshold is not None:
            d.text((72, 348), f"Top 10% mejor pagado: desde US${threshold:.0f}/h",
                   font=ImageFont.truetype(bold, 46), fill=(232, 163, 124))
        d.text((72, 440), f"{n_roles} vacantes abiertas con referido verificado",
               font=ImageFont.truetype(regular, 40), fill=(200, 205, 212))
        d.text((72, 512), f"Tablero revisado el {date_label} · trabajaia.com",
               font=ImageFont.truetype(regular, 36), fill=(160, 168, 178))
        img.save(dest, "PNG", optimize=True)
        return True
    except Exception:
        return False

def top_decile_roles(open_roles: list, platform_by_id: dict) -> list:
    """Roles del RSS /top10.xml (loop 20 dic 2026): solo abiertos con
    referido verificado cuyo punto medio publicado supera el umbral
    del percentil 90 (estricto: los empates exactos en el umbral
    quedan fuera, o el «top 10%» sería 20% por empates). Sin
    umbral (muestra <10) no se afirma top 10%
    y el feed va vacío. Orden: punto medio descendente."""
    threshold, _n = top_decile_threshold(open_roles, platform_by_id)
    if threshold is None:
        return []
    scored = []
    for r in open_roles:
        if not has_referral(r, platform_by_id.get(r["platform_id"])):
            continue
        rng = parse_pay_range(r.get("pay"))
        if not rng or rng[0] is None or rng[1] is None:
            continue
        mid = (rng[0] + rng[1]) / 2
        if mid > threshold:
            scored.append((mid, r))
    scored.sort(key=lambda t: (-t[0], t[1]["title"]))
    return [r for _mid, r in scored]


def hero_top_role_html(open_roles: list, platform_by_id: dict) -> str:
    """Mini-tarjeta real del hero (loop 20 dic 2026, idea AntiGravity
    ronda 12:57): sustituye la tarjeta decorativa con paga inventada
    por la vacante abierta mejor pagada (punto medio del rango
    publicado, solo referido verificado), enlazada a su ficha interna
    con UTM, nunca directo al referido. Sin candidata, cadena vacía
    y el hero queda solo con el botón Haz match."""
    verified = [r.get("last_verified") for r in open_roles
                if is_valid_date(r.get("last_verified"))]
    cutoff = None
    if verified:
        cutoff = (date.fromisoformat(max(verified)) - timedelta(days=14)).isoformat()
    best = None
    for r in open_roles:
        if cutoff and (r.get("last_verified") or "") < cutoff:
            continue
        if not has_referral(r, platform_by_id.get(r["platform_id"])):
            continue
        rng = parse_pay_range(r.get("pay"))
        if not rng or rng[0] is None or rng[1] is None:
            continue
        mid = (rng[0] + rng[1]) / 2
        if best is None or (mid, ) > (best[0], ) or (
                mid == best[0] and r["title"] < best[1]["title"]):
            best = (mid, r)
    if best is None:
        return ""
    r = best[1]
    platform = platform_by_id.get(r["platform_id"], {})
    title = r["title"].strip()
    if len(title) > 44:
        title = title[:43].rstrip() + "…"
    return (
        f'<a class="mini-card" href="/empleos/{html.escape(r["id"], quote=True)}/'
        f'?utm_source=home&amp;utm_medium=hero-top" '
        f'aria-label="Vacante con mayor tarifa publicada: {html.escape(r["title"], quote=True)}'
        f' en {html.escape(platform.get("name", ""), quote=True)}, '
        f'{html.escape(role_pay_label(r), quote=True)}">'
        f'<i>MAYOR TARIFA PUBLICADA →</i>'
        f'<b>{html.escape(title)} · {html.escape(platform.get("name", ""))}</b>'
        f'<span>{html.escape(role_pay_label(r))}</span></a>'
    )


def pulso_semanal_data(open_roles: list, platform_by_id: dict) -> dict:
    """Pulso semanal IA LATAM (loop 20 dic 2026, Astra 6.3): resumen
    citable del tablero — solo roles abiertos CON referido verificado.
    Mediana del punto medio del rango publicado, con muestra explícita;
    nunca se presenta como todo el mercado LATAM."""
    roles = [r for r in open_roles
             if has_referral(r, platform_by_id.get(r["platform_id"]))]
    mids = []
    for r in roles:
        rng = parse_pay_range(r.get("pay"))
        if rng and rng[0] is not None and rng[1] is not None:
            mids.append((rng[0] + rng[1]) / 2)
    dates = [r["first_seen"] for r in roles if is_valid_date(r.get("first_seen"))]
    latest = max(dates) if dates else None
    new_count = 0
    if latest:
        cutoff = (date.fromisoformat(latest) - timedelta(days=6)).isoformat()
        new_count = sum(1 for d in dates if d >= cutoff)
    countries = []
    for code, name, slug in COUNTRIES:
        n = sum(1 for r in roles if role_in_country(r, code, name, platform_by_id))
        if n:
            countries.append((name, f"/{slug}/", n))
    countries.sort(key=lambda t: -t[2])
    by_platform: dict[str, int] = {}
    for r in roles:
        by_platform[r["platform_id"]] = by_platform.get(r["platform_id"], 0) + 1
    platforms = sorted(
        ((platform_by_id.get(pid, {}).get("name", pid), f"/plataformas/{pid}", n)
         for pid, n in by_platform.items()),
        key=lambda t: -t[2],
    )
    return {
        "roles": roles,
        "total": len(roles),
        "median": statistics.median(mids) if mids else None,
        "median_n": len(mids),
        "new_count": new_count,
        "countries": countries,
        "platforms": platforms,
        "mexico_count": next((n for name, _h, n in countries
                              if name == "México"), 0),
        "top_platform": platforms[0] if platforms else None,
    }

def cambios_data(open_roles: list, platform_by_id: dict) -> dict:
    """Bitácora /cambios/ (loop 20 dic 2026): aperturas día a día desde
    first_seen y reverificaciones desde last_verified, solo roles
    abiertos CON referido verificado. Nunca cierres inventados: salir
    del tablero no prueba cierre en la empresa."""
    roles = [r for r in open_roles
             if has_referral(r, platform_by_id.get(r["platform_id"]))]
    by_day: dict[str, int] = {}
    for r in roles:
        d = r.get("first_seen")
        if is_valid_date(d):
            by_day[d] = by_day.get(d, 0) + 1
    days = sorted(by_day.items(), reverse=True)[:14]
    latest = days[0][0] if days else None
    new_7d = verified_7d = 0
    if latest:
        cutoff = (date.fromisoformat(latest) - timedelta(days=6)).isoformat()
        new_7d = sum(n for d, n in by_day.items() if d >= cutoff)
        verified_7d = sum(
            1 for r in roles
            if is_valid_date(r.get("last_verified"))
            and r["last_verified"] >= cutoff)
    return {"roles": roles, "total": len(roles), "days": days,
            "new_7d": new_7d, "verified_7d": verified_7d,
            "latest": latest}


def cambios_rows_html(days: list) -> str:
    if not days:
        return "<p>Sin aperturas registradas todavía.</p>"
    top = max(n for _, n in days)
    items = "".join(
        f'<li><a href="/novedades/?utm_source=cambios&utm_medium=dia">'
        f'<span>{html.escape(format_date_es(d))}</span>'
        f'<span class="cambios-bar" aria-hidden="true">'
        f'<i style="width:{round(n / top * 100)}%"></i></span>'
        f'<span class="cambios-n">+{n}</span></a></li>'
        for d, n in days)
    return f'<ul class="cambios-rows">{items}</ul>'

def cambios_recent_html(roles: list, limit: int = 10) -> str:
    """Recien vistas con referido en /cambios/ (loop 21 dic 2026):
    convierte la visita a la bitacora en clic a ficha interna con UTM;
    nunca enlace directo al referido ni paga inventada."""
    recientes = sorted(
        (r for r in roles if is_valid_date(r.get("first_seen"))),
        key=lambda r: (r["first_seen"], r["id"]), reverse=True)[:limit]
    if not recientes:
        return "<p>Sin vacantes recientes registradas todavia.</p>"
    items = ""
    for r in recientes:
        meta = " · ".join(x for x in [
            html.escape(r.get("platform") or ""),
            html.escape(role_pay_label(r)),
            "vista el " + format_date_short_es(r["first_seen"])] if x)
        items += (
            f'<li><a href="/empleos/{html.escape(r["id"])}/'
            f'?utm_source=cambios&utm_medium=recien-vista">'
            f'<span class="cambios-reciente-t">{html.escape(r.get("title") or r["id"])}</span>'
            f'<span class="cambios-reciente-m">{meta}</span></a></li>')
    return f'<ul class="cambios-recientes">{items}</ul>'

def contratando_data(open_roles: list, platform_by_id: dict) -> dict:
    """¿Qué plataformas están contratando realmente? (/contratando/,
    loop 21 dic 2026, idea Astra 6.3): actividad por plataforma solo
    con roles abiertos CON referido verificado y fechas reales del
    tablero (first_seen/last_verified). Nunca cierres inventados ni
    garantía de contratación: «actividad reciente» es lo que vimos."""
    roles = [r for r in open_roles
             if has_referral(r, platform_by_id.get(r["platform_id"]))]
    dates = [r["first_seen"] for r in roles if is_valid_date(r.get("first_seen"))]
    latest = max(dates) if dates else None
    cutoff = ((date.fromisoformat(latest) - timedelta(days=6)).isoformat()
              if latest else None)
    by_pid: dict[str, list] = {}
    for r in roles:
        by_pid.setdefault(r["platform_id"], []).append(r)
    rows = []
    for pid, proles in by_pid.items():
        firsts = [r["first_seen"] for r in proles
                  if is_valid_date(r.get("first_seen"))]
        verified = [r["last_verified"] for r in proles
                    if is_valid_date(r.get("last_verified"))]
        newest = max(
            (r for r in proles if is_valid_date(r.get("first_seen"))),
            key=lambda r: (r["first_seen"], r["id"]), default=None)
        rows.append({
            "id": pid,
            "name": platform_by_id.get(pid, {}).get("name", pid),
            "total": len(proles),
            "new_7d": (sum(1 for d in firsts if cutoff and d >= cutoff)),
            "latest_first": max(firsts) if firsts else None,
            "latest_verified": max(verified) if verified else None,
            "newest": newest,
        })
    rows.sort(key=lambda r: (-r["new_7d"], -r["total"], r["name"]))
    return {"roles": roles, "total": len(roles), "rows": rows,
            "active_platforms": sum(1 for r in rows if r["new_7d"]),
            "new_week": sum(r["new_7d"] for r in rows),
            "latest": latest}


def contratando_rows_html(rows: list) -> str:
    if not rows:
        return "<p>Sin plataformas con vacantes activas todavía.</p>"
    # Loop 25 dic 2026 (aitrainers.jobs hiring): separar actividad
    # reciente de plataformas sin aperturas nuevas pero con vacantes
    # abiertas, para que el lector no confunda silencio con cierre.
    groups = [("Con aperturas vistas en los últimos 7 días",
               [r for r in rows if r["new_7d"]]),
              ("Sin vacantes nuevas esta semana, pero siguen abiertas",
               [r for r in rows if not r["new_7d"]])]
    out = ""
    for titulo, grows in groups:
        if not grows:
            continue
        out += f'<h3 class="section-subtitle">{titulo}</h3>'
        out += _contratando_group_html(grows)
    return out


def _contratando_group_html(rows: list) -> str:
    items = ""
    for row in rows:
        estado = (f'+{row["new_7d"]} vistas por primera vez en 7 días'
                  if row["new_7d"] else
                  "Sin aperturas nuevas en 7 días en nuestro tablero")
        meta = " · ".join(x for x in [
            f'{row["total"]} activas con referido',
            estado,
            ("última apertura vista el "
             + format_date_short_es(row["latest_first"]))
            if row["latest_first"] else "",
            ("reverificada el "
             + format_date_short_es(row["latest_verified"]))
            if row["latest_verified"] else "",
        ] if x)
        newest_html = ""
        if row["newest"]:
            n = row["newest"]
            newest_html = (
                f'<a class="contratando-newest" href="/empleos/'
                f'{html.escape(n["id"])}/?utm_source=contratando'
                f'&utm_medium=recien-vista">Más reciente: '
                f'{html.escape(n.get("title") or n["id"])}</a>')
        items += (
            f'<li><a class="contratando-main" href="/plataformas/'
            f'{html.escape(row["id"], quote=True)}/'
            f'?utm_source=contratando&utm_medium=plataforma">'
            f'<span class="contratando-name">{html.escape(row["name"])}</span>'
            f'<span class="contratando-meta">{html.escape(meta)}</span></a>'
            f'{newest_html}</li>')
    return f'<ul class="contratando-rows">{items}</ul>'


def contratando_faq_jsonld(data: dict) -> str:
    """FAQPage de /contratando/ (loop 21 dic 2026, respuesta rápida
    tipo aitrainers.jobs): mismas cifras visibles en la página, solo
    actividad del tablero con referido verificado; nunca garantía
    de contratación ni cierres inventados."""
    top = data["rows"][0]["name"] if data["rows"] else "ninguna plataforma"
    payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question",
             "name": "¿Qué plataformas de IA están contratando desde México?",
             "acceptedAnswer": {"@type": "Answer", "text": (
                 f"En el tablero de TrabajaIA hay {data['total']} vacantes "
                 f"activas con referido verificado en {len(data['rows'])} "
                 f"plataformas, y {data['active_platforms']} con aperturas "
                 "vistas por primera vez en los últimos 7 días. Es "
                 "actividad observada, no garantía de contratación.")}},
            {"@type": "Question",
             "name": "¿Cuál plataforma muestra más actividad reciente?",
             "acceptedAnswer": {"@type": "Answer", "text": (
                 f"Por aperturas vistas en 7 días y vacantes activas con "
                 f"referido, la primera del tablero es {top}. Revisa su "
                 "ficha y la fecha de última reverificación antes de "
                 "aplicar; la paga publicada no garantiza horas.")}},
        ],
    }
    return ('<script type="application/ld+json">'
            + json.dumps(payload, ensure_ascii=False) + "</script>")


def movimientos_json(cambios: dict, domain: str, updated: str | None) -> str:
    """JSON público /data/movimientos.json (loop 20 dic 2026, idea Gemini
    Helio Alto): aperturas por día y roles vistos por primera vez más
    recientes, solo abiertos CON referido verificado y fechas reales
    first_seen/last_verified. Nunca cierres inventados ni cambios de
    tarifa sin snapshot previo almacenado. Enlaza a la ficha interna
    con UTM, nunca directo al referido. CC BY 4.0 con atribución."""
    recientes = sorted(
        (r for r in cambios["roles"] if is_valid_date(r.get("first_seen"))),
        key=lambda r: (r["first_seen"], r["id"]), reverse=True)[:50]
    payload = {
        "version_esquema": "1.0",
        "fuente": "TrabajaIA",
        "descripcion": (
            "Movimientos del tablero de vacantes de entrenamiento de IA "
            "elegibles desde México/LATAM, solo con enlace de referido "
            "verificado. Es el tablero revisado de TrabajaIA, no todo "
            "el mercado."),
        "actualizado": updated or "",
        "ttl_segundos": 3600,
        "total_activas_con_referido": cambios["total"],
        "vistas_por_primera_vez_7_dias": cambios["new_7d"],
        "reverificadas_7_dias": cambios["verified_7d"],
        "aperturas_por_dia": [
            {"fecha": d, "vistas_por_primera_vez": n}
            for d, n in cambios["days"]],
        "roles_recientes": [{
            "id": r["id"],
            "titulo": r["title"],
            "plataforma": r.get("platform") or "",
            "paga_publicada": role_pay_label(r),
            "primera_vez_vista": r.get("first_seen") or "",
            "ultima_verificacion": r.get("last_verified") or "",
            "referido_verificado": True,
            "url": (f"https://{domain}/empleos/{r['id']}/"
                    "?utm_source=movimientos&utm_medium=json"),
        } for r in recientes],
        "licencia": "CC BY 4.0",
        "atribucion_obligatoria": (
            "Datos: TrabajaIA (https://trabajaia.com/cambios/). "
            "Enlaza cada vacante a su url de este archivo."),
        "aviso": (
            "Primera vez vista es cuando el rol entró a este tablero, "
            "no necesariamente cuando la plataforma lo publicó. No "
            "contamos cierres: salir del tablero no prueba cierre en "
            "la empresa. Paga publicada no garantiza horas ni ingresos."),
        "documentacion": f"https://{domain}/cambios/",
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"

def datos_abiertos_rows(open_roles: list, platform_by_id: dict) -> list:
    """Tarifas por tipo para /datos-abiertos/ (loop 20 dic 2026): solo
    roles abiertos CON referido verificado y tipos con >=3 vacantes.
    Mediana del MÍNIMO publicado por hora (n explícita); «hasta» sin
    mínimo no entra, para no inflar con techos."""
    by_type: dict[str, dict] = {}
    for r in open_roles:
        if not has_referral(r, platform_by_id.get(r["platform_id"])):
            continue
        t = (r.get("type") or "").strip()
        if not t:
            continue
        slot = by_type.setdefault(t, {"type": t, "count": 0, "mins": []})
        slot["count"] += 1
        rng = parse_pay_range(r.get("pay"))
        if rng and rng[0] is not None:
            slot["mins"].append(rng[0])
    rows = []
    for slot in by_type.values():
        if slot["count"] < 3:
            continue
        rows.append({
            "type": slot["type"], "count": slot["count"],
            "median_min": (statistics.median(slot["mins"])
                           if len(slot["mins"]) >= 5 else None),
            "n": len(slot["mins"]),
        })
    rows.sort(key=lambda x: (-x["count"], x["type"]))
    return rows


def datos_abiertos_rows_html(rows: list) -> str:
    if not rows:
        return '<p class="section-meta">Sin tipos con muestra suficiente hoy.</p>'
    items = ""
    for row in rows:
        pay = (f"mediana mín. US${row['median_min']:g}/h · n={row['n']}"
               if row["median_min"] is not None
               else f"n={row['n']} bajo: sin mediana")
        items += (
            '<li><div class="datos-row">'
            f"<b>{html.escape(row['type'])}</b>"
            f"<span>{row['count']} vacantes<br>{html.escape(pay)}</span>"
            "</div></li>"
        )
    return f'<ul class="datos-rows">{items}</ul>'


# Métodos de cobro reconocidos en /por-pago/ (loop 20 dic 2026): se
# detectan por subcadena en pay_method registrado; nada se inventa y
# lo que no consta queda «No publicado» (Gemini Helio Alto: no afirmar
# disponibilidad en México, comisiones ni garantía de pago).
PAGO_METHODS = ("Stripe", "PayPal", "Airtm", "ACH", "Dots")


def por_pago_groups(platforms: list, open_roles: list,
                    platform_by_id: dict) -> tuple[list, list]:
    """Grupos por método de cobro + plataformas sin método publicado.

    Solo plataformas activas del registro; conteo = vacantes abiertas
    CON referido verificado (la plataforma con varios métodos se repite
    en cada grupo sin duplicar el total global)."""
    def row(plat):
        n = sum(1 for r in open_roles
                if r["platform_id"] == plat["id"]
                and has_referral(r, platform_by_id.get(r["platform_id"])))
        return {
            "id": plat["id"], "name": plat["name"],
            "method": (plat.get("pay_method") or "").strip(),
            "frequency": (plat.get("pay_frequency") or "").strip(),
            "day": (plat.get("pay_day") or "").strip(),
            "referral_count": n,
        }

    rows = [row(pl) for pl in platforms]
    groups = []
    for method in PAGO_METHODS:
        members = [r for r in rows if method.lower() in r["method"].lower()]
        if members:
            members.sort(key=lambda r: (-r["referral_count"], r["name"]))
            groups.append({"method": method, "rows": members})
    unpublished = [r for r in rows if not r["method"]]
    unpublished.sort(key=lambda r: (-r["referral_count"], r["name"]))
    return groups, unpublished


def _pago_row_html(row: dict, source: str = "por-pago") -> str:
    freq = row["frequency"] or "No publicada"
    day = f' · Día de pago: {html.escape(row["day"])}' if row["day"] else ""
    n = row["referral_count"]
    if n == 1:
        cta = "Ver 1 vacante con referido ›"
    elif n > 1:
        cta = f"Ver {n} vacantes con referido ›"
    else:
        cta = "Sin vacantes con referido hoy"
    # AntiGravity 20 dic: el estado vacío no es un CTA; neutro
    # atenuado, nunca cobre/rojo como el enlace accionable.
    cta_cls = "pago-cta" if n else "pago-cta pago-cta--vacio"
    return (
        f'<li><a class="pago-row" href="/plataformas/{html.escape(row["id"])}'
        f'/?utm_source={source}&amp;utm_medium=plataforma">'
        f'<b>{html.escape(row["name"])}</b>'
        f'<span>{html.escape(row["method"] or "Método no publicado")}'
        f' · Frecuencia: {html.escape(freq)}{day}</span>'
        f'<span class="{cta_cls}">{cta}</span></a></li>'
    )


def por_pago_html(groups: list, unpublished: list) -> tuple[str, str]:
    # Loop 27 dic 2026 05:53: aitrainers.jobs muestra conteos antes del
    # clic; el chip dice cuantas vacantes con referido hay por metodo
    # (suma de referral_count del grupo, sin inventar total global).
    def _chip(g):
        refs = sum(r["referral_count"] for r in g["rows"])
        vac = "vacante" if refs == 1 else "vacantes"
        label = f'{g["method"]} · {refs} {vac}' if refs else g["method"]
        if len(g["rows"]) >= 2 and refs:
            return (f'<li><a href="/por-pago/{g["method"].lower()}/">'
                    f'{label} ›</a></li>')
        return f'<li><a href="#pago-{g["method"].lower()}">{label}</a></li>'
    chips = "".join(_chip(g) for g in groups)
    if unpublished:
        chips += '<li><a href="#pago-no-publicado">No publicado</a></li>'
    chips_html = f'<ul class="pago-chips">{chips}</ul>' if chips else ""
    sections = ""
    for g in groups:
        n = len(g["rows"])
        label = "plataforma" if n == 1 else "plataformas"
        rows = "".join(_pago_row_html(r) for r in g["rows"])
        sections += (
            f'<div class="pago-grupo" id="pago-{g["method"].lower()}">'
            f'<h2 class="section-title">{g["method"]} · {n} {label}</h2>'
            f'<ul class="pago-rows">{rows}</ul></div>'
        )
    if unpublished:
        # Compresión 390px (AntiGravity 20 dic, medido en vivo): el
        # bloque sin método ocupaba 1,894px (37% de la página), pero
        # AnyoneAI/Terac/micro1 suman 51 vacantes con referido: esas
        # quedan visibles y solo se colapsan las sin referido hoy.
        con_ref = [r for r in unpublished if r["referral_count"]]
        sin_ref = [r for r in unpublished if not r["referral_count"]]
        if con_ref:
            rows = "".join(_pago_row_html(r) for r in con_ref)
            sections += (
                '<div class="pago-grupo" id="pago-no-publicado">'
                '<h2 class="section-title">Con referido hoy · '
                'método no publicado</h2>'
                '<p class="section-meta">No consta en el registro de '
                'TrabajaIA; no significa que no paguen. Pregunta el '
                'medio de cobro antes de postularte.</p>'
                f'<ul class="pago-rows">{rows}</ul></div>'
            )
        if sin_ref:
            rows = "".join(_pago_row_html(r) for r in sin_ref)
            n = len(sin_ref)
            label = "plataforma" if n == 1 else "plataformas"
            anchor = "" if con_ref else ' id="pago-no-publicado"'
            sections += (
                f'<details class="pago-grupo pago-sin-metodo"{anchor}>'
                f'<summary>Otras {n} sin método publicado ni '
                f'vacantes con referido hoy</summary>'
                '<p class="section-meta">No consta en el registro de '
                'TrabajaIA; no significa que no paguen.</p>'
                f'<ul class="pago-rows">{rows}</ul></details>'
            )
    return chips_html, sections

def por_pago_resumen_html(groups: list) -> str:
    """«En corto» de /por-pago/ (loop 26 dic 2026, adaptado de
    aitrainers.jobs /es/pagos/mexico: métodos más mencionados con
    conteo): ordena por plataformas que registran cada método y suma
    vacantes con referido por método, sin duplicar el total global
    (una plataforma multi-método aparece en cada método)."""
    if not groups:
        return ""
    ranked = sorted(
        groups,
        key=lambda g: (-len(g["rows"]),
                       -sum(r["referral_count"] for r in g["rows"]),
                       g["method"]))
    parts = []
    for g in ranked:
        n = len(g["rows"])
        refs = sum(r["referral_count"] for r in g["rows"])
        plat = "plataforma" if n == 1 else "plataformas"
        vac = "vacante" if refs == 1 else "vacantes"
        # Loop 27 dic 11:53: el resumen enlaza la landing del metodo
        # cuando existe (>=2 plataformas, misma regla que los chips),
        # no solo el ancla, para que el clic llegue a vacantes.
        href = (f'/por-pago/{g["method"].lower()}/' if n >= 2
                else f'#pago-{g["method"].lower()}')
        parts.append(
            f'<a href="{href}">{g["method"]}</a> '
            f'({n} {plat}, {refs} {vac} con referido)')
    return ('<p class="section-meta"><strong>En corto:</strong> los '
            'métodos más mencionados en nuestro registro son '
            + ", ".join(parts)
            + '. Confirma que el método funcione en tu país antes de '
              'postularte.</p>')

def por_pago_metodo_rows_html(group: dict) -> str:
    """Filas de la landing /por-pago/<metodo>/ (loop 20 dic 2026):
    mismas filas honestas que /por-pago/, UTM propio de la landing."""
    return "".join(_pago_row_html(r, source="por-pago-metodo")
                   for r in group["rows"])


def pay_chip_html(platform: dict, lang: str = "es") -> str:
    """Chips de pago en tarjeta de /plataformas/ (loop 20 dic 2026,
    Astra 6.3 Light + AntiGravity): solo métodos reconocidos en el
    pay_method registrado, enlazando al grupo de /por-pago/. Sin
    método registrado la fila se oculta (nunca «no publicado» en la
    tarjeta ni frecuencia inventada); frecuencia común a varios
    métodos se muestra una sola vez. Solo ES: /por-pago/ no tiene
    versión EN y no se manda a una página en otro idioma."""
    if lang != "es":
        return ""
    method = (platform.get("pay_method") or "").strip()
    methods = [m for m in PAGO_METHODS if m.lower() in method.lower()]
    freq = (platform.get("pay_frequency") or "").strip().lower()
    if not methods:
        # Solo frecuencia registrada (Gemini Helio Alto): texto plano
        # sin enlace, nunca inventar el método.
        if freq:
            return (f'<p class="pay-chips"><span class="pay-chip-freq">'
                    f'Pago {html.escape(freq)}</span></p>')
        return ""
    chips = ""
    for m in methods:
        label = m
        if len(methods) == 1 and freq:
            label = f"{m} · {freq}"
        chips += (
            f'<a class="pay-chip" href="/por-pago/?utm_source=plataformas'
            f'&amp;utm_medium=chip-pago#pago-{m.lower()}" '
            f'aria-label="Pago registrado: {html.escape(m)}'
            f'{", " + html.escape(freq) if freq else ""}. '
            f'Ver otras plataformas que pagan por {html.escape(m)}">'
            f'{html.escape(label)} ›</a>'
        )
    if len(methods) > 1 and freq:
        chips += f'<span class="pay-chip-freq">· {html.escape(freq)}</span>'
    return f'<p class="pay-chips">{chips}</p>'

def acepta_mexico_rows(platforms: list, open_roles: list,
                       platform_by_id: dict) -> tuple[list, list]:
    """Filas /acepta-mexico/ (loop 20 dic 2026): estado solo desde
    mexico_eligible registrado (True = acepta, resto = sin confirmar,
    nunca «no acepta» sin dato explícito); conteo solo vacantes con
    referido verificado y fecha = última verificación de vacante
    abierta de la plataforma, si existe."""
    acepta, sin_confirmar = [], []
    for plat in platforms:
        roles = [r for r in open_roles if r["platform_id"] == plat["id"]]
        n = sum(1 for r in roles
                if has_referral(r, platform_by_id.get(r["platform_id"])))
        fechas = [r.get("last_verified") or "" for r in roles]
        row = {"id": plat["id"], "name": plat["name"],
               "referral_count": n,
               "last_verified": max(fechas) if fechas else ""}
        (acepta if plat.get("mexico_eligible") is True
         else sin_confirmar).append(row)
    for rows in (acepta, sin_confirmar):
        rows.sort(key=lambda r: (-r["referral_count"], r["name"]))
    return acepta, sin_confirmar


def acepta_mexico_rows_html(rows: list, estado: str) -> str:
    out = ""
    for r in rows:
        n = r["referral_count"]
        if n == 1:
            cta = "Ver 1 vacante con referido ›"
        elif n > 1:
            cta = f"Ver {n} vacantes con referido ›"
        else:
            cta = "Sin vacantes con referido hoy"
        cta_cls = "mx-cta" if n else "mx-cta mx-cta--vacio"
        fecha = (f' · Última vacante verificada el '
                 f'{format_date_es(r["last_verified"])}'
                 if r["last_verified"] else "")
        out += (
            f'<li><a class="mx-row" href="/plataformas/'
            f'{html.escape(r["id"])}/?utm_source=acepta-mexico'
            f'&amp;utm_medium=plataforma">'
            f'<b>{html.escape(r["name"])}</b>'
            f'<span>{estado}{fecha}</span>'
            f'<span class="{cta_cls}">{cta}</span></a></li>'
        )
    return out


def con_vacantes_hoy_rows(platforms: list, open_roles: list,
                          platform_by_id: dict) -> list:
    """Filas /plataformas/con-vacantes-hoy/ (loop 20 dic 2026, idea
    AntiGravity 390 en vivo): solo plataformas con vacantes abiertas
    con referido verificado hoy; orden conteo y luego última
    verificación. Sin vacantes con referido = no aparece (sigue en
    el directorio completo); nunca se promete admisión ni tareas."""
    rows = []
    for plat in platforms:
        roles = [r for r in open_roles
                 if r["platform_id"] == plat["id"]
                 and has_referral(r, platform_by_id.get(plat["id"]))]
        if not roles:
            continue
        dates = [r["last_verified"] for r in roles
                 if is_valid_date(r.get("last_verified"))]
        rows.append({"id": plat["id"], "name": plat["name"],
                     "focus": plat.get("focus") or "",
                     "referral_count": len(roles),
                     "last_verified": max(dates) if dates else ""})
    rows.sort(key=lambda r: (-r["referral_count"],
                             tuple(-int(x) for x in
                                   (r["last_verified"] or "0000-00-00")
                                   .split("-")),
                             r["name"]))
    return rows


def con_vacantes_hoy_rows_html(rows: list) -> str:
    out = ""
    for r in rows:
        n = r["referral_count"]
        meta = f"{n} vacante{'s' if n != 1 else ''} con referido"
        if r["last_verified"]:
            meta += (f" · verificado el "
                     f"{format_date_short_es(r['last_verified'])}")
        focus = (f'<span>{html.escape(r["focus"])}</span>'
                 if r["focus"] else "")
        out += (
            f'<li><a class="hoy-row" href="/plataformas/'
            f'{html.escape(r["id"], quote=True)}/'
            f'?utm_source=con-vacantes-hoy&amp;utm_medium=plataforma">'
            f'<span class="hoy-main"><b>{html.escape(r["name"])}</b>'
            f'{focus}</span>'
            f'<span class="hoy-meta">{html.escape(meta)}</span>'
            '<span aria-hidden="true">›</span></a></li>'
        )
    return out


def con_vacantes_hoy_jsonld(rows: list, domain: str) -> str:
    """CollectionPage + ItemList del hub (Gemini Helio Alto 20 dic):
    nunca JobPosting aquí, las vacantes viven en su ficha."""
    items = [{"@type": "ListItem", "position": i + 1,
              "name": r["name"],
              "url": f"https://{domain}/plataformas/{r['id']}/"}
             for i, r in enumerate(rows)]
    return _safe_jsonld_block({
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Plataformas de IA con vacantes abiertas hoy",
        "url": f"https://{domain}/plataformas/con-vacantes-hoy/",
        "inLanguage": "es",
        "mainEntity": {"@type": "ItemList",
                       "name": "Vacantes abiertas con referido verificado",
                       "itemListOrder": "https://schema.org/ItemListOrderDescending",
                       "numberOfItems": len(items),
                       "itemListElement": items}})



def descubre_jsonld(cards: list, domain: str) -> str:
    """CollectionPage + ItemList de /descubre/ (loop 20 dic): solo fichas
    internas /empleos/<id>/, nunca el referido ni JobPosting aquí (cada
    vacante vive en su ficha); sin paga en schema para no prometerla."""
    items = [{"@type": "ListItem", "position": i + 1,
              "name": f"{c['title']} — {c['platform']}",
              "url": f"https://{domain}/empleos/{c['id']}/"}
             for i, c in enumerate(cards)]
    return _safe_jsonld_block({
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Haz match con vacantes de IA",
        "description": "Mazo de vacantes remotas de entrenamiento de IA "
                       "con enlace de referido verificado.",
        "url": f"https://{domain}/descubre/",
        "inLanguage": "es",
        "mainEntity": {"@type": "ItemList",
                       "numberOfItems": len(items),
                       "itemListElement": items}})

def empleos_listado_jsonld(roles: list, domain: str, lang: str = "es") -> str:
    """CollectionPage + ItemList del listado de vacantes (loop 20 dic
    2026): sustituye los 75 JobPosting que llevaban las tarjetas;
    Google for Jobs solo quiere JobPosting en la ficha de cada
    vacante. Solo fichas internas, sin paga en schema."""
    base = "/en/jobs/" if lang == "en" else "/empleos/"
    items = [{"@type": "ListItem", "position": i + 1,
              "name": f"{r['title']} — {r['platform']}",
              "url": f"https://{domain}{base}{r['id']}/"}
             for i, r in enumerate(roles)]
    return _safe_jsonld_block({
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "Open AI training jobs" if lang == "en" else "Empleos abiertos de entrenamiento de IA",
        "url": f"https://{domain}{base}",
        "inLanguage": lang,
        "mainEntity": {"@type": "ItemList",
                       "numberOfItems": len(items),
                       "itemListElement": items}})


def roles_collection_jsonld(roles: list, domain: str, name: str,
                            path: str, description: str) -> str:
    """CollectionPage + ItemList de un ranking/landing (loop 21 dic
    ronda 03:27): Google entiende el orden y cada ítem cae en la
    ficha interna con referido; nunca JobPosting ni paga en schema
    (la paga vive en la ficha con su fecha, no se promete aquí)."""
    items = [{"@type": "ListItem", "position": i + 1,
              "name": f"{r['title']} — {r['platform']}",
              "url": f"https://{domain}/empleos/{r['id']}/"}
             for i, r in enumerate(roles)]
    return _safe_jsonld_block({
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": name, "description": description,
        "url": f"https://{domain}{path}", "inLanguage": "es",
        "mainEntity": {"@type": "ItemList",
                       "itemListOrder": "https://schema.org/ItemListOrderDescending",
                       "numberOfItems": len(items),
                       "itemListElement": items}})


def top_pay_platform_label(roles: list) -> str:
    """Plataforma con mayor mediana en una lista (loop 28 dic 2026
    11:53, competencia aitrainers.jobs: ranking de plataformas por
    mediana). Solo plataformas con >=3 rangos completos en ESTA
    lista, punto medio, nunca «hasta»; empate en la cima = sin
    afirmacion. Devuelve texto listo para FAQ o ''."""
    from collections import defaultdict
    by_platform = defaultdict(list)
    for r in roles:
        pr = parse_pay_range(r.get("pay"))
        if pr and pr[0] is not None and pr[1] is not None and r.get("platform"):
            by_platform[r["platform"]].append((pr[0] + pr[1]) / 2)
    ranked = []
    for name, mids in by_platform.items():
        if len(mids) < 3:
            continue
        mids.sort()
        n = len(mids)
        med = mids[n // 2] if n % 2 else (mids[n // 2 - 1] + mids[n // 2]) / 2
        ranked.append((med, name, n))
    if not ranked:
        return ""
    ranked.sort(reverse=True)
    if len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
        return ""
    med, name, n = ranked[0]
    med_txt = f"{med:.0f}" if med == int(med) else f"{med:.1f}"
    return f"{name}, con mediana publicada de US${med_txt}/h en {n} roles de esta lista"


def most_roles_platform_label(roles: list, exclude_label: str = "") -> str:
    """Plataforma con mas vacantes en una lista (loop 28 dic 2026
    15:53, competencia aitrainers.jobs: ranking por volumen).
    Solo con >=3 roles en ESTA lista y sin empate en la cima.
    Loop 28 dic 17:53: si es la misma que lidera la paga,
    landing_faq la fusiona en una sola FAQ combinada en vez de
    omitir el volumen (exclude_label se conserva por compat)."""
    from collections import Counter
    counts = Counter(r["platform"] for r in roles if r.get("platform"))
    if not counts:
        return ""
    ranked = counts.most_common()
    name, n = ranked[0]
    if n < 3 or (len(ranked) > 1 and ranked[1][1] == n):
        return ""
    return f"{name}, con {n} de los {len(roles)} roles de esta lista"


def mexico_eligible_label(roles: list) -> str:
    """Conteo elegible desde Mexico (loop 28 dic 2026 19:53,
    competencia aitrainers.jobs: «Empleos en Mexico» en cada
    vacante). Solo mexico_eligible registrado True, nunca inferido
    de la ubicacion; sin roles o sin elegibles, vacio."""
    if not roles:
        return ""
    n = sum(1 for r in roles if r.get("mexico_eligible") is True)
    if not n:
        return ""
    return (f"Sí: {n} de los {len(roles)} roles de esta lista "
            "están registrados como elegibles desde México")


def _quiet_platform_names(roles: list) -> list:
    """Nombres de plataformas quietas verificadas (ver
    quiet_platforms_label); [] si no hay >=2."""
    revisiones = [r.get("last_verified") or r.get("first_seen")
                  for r in roles
                  if is_valid_date(r.get("last_verified") or r.get("first_seen"))]
    if not revisiones:
        return []
    limite = date.fromisoformat(max(revisiones))
    def _en7(r, campo):
        return (is_valid_date(r.get(campo))
                and 0 <= (limite - date.fromisoformat(r[campo])).days <= 7)
    abiertas = {r["platform"] for r in roles
                if r.get("platform") and _en7(r, "last_verified")}
    agregaron = {r["platform"] for r in roles
                 if r.get("platform") and _en7(r, "first_seen")}
    quietas = sorted(abiertas - agregaron)
    return quietas if len(quietas) >= 2 else []


def quiet_platform_links(roles: list, valid_ids) -> dict:
    """Loop 30 dic 2026 05:53, idea ronda 03:53: enlace a la ficha
    de cada plataforma quieta solo si su platform_id existe en
    platforms.json (valid_ids); sin ficha, texto plano."""
    links = {}
    for q in _quiet_platform_names(roles)[:4]:
        pid = next((r.get("platform_id") for r in roles
                    if r.get("platform") == q and r.get("platform_id")), None)
        if pid and pid in valid_ids:
            links[q] = pid
    return links


def platform_label_links(labels, roles: list, valid_ids) -> dict:
    """Loop 30 dic 2026 07:53, idea ronda 05:53: enlace a la ficha
    de la plataforma nombrada al inicio de cada etiqueta FAQ (la
    que mas paga / la de mas vacantes) solo si su platform_id
    existe en platforms.json; sin ficha, texto plano."""
    links = {}
    for label in labels:
        name = (label or "").strip().split(",")[0].strip()
        if not name or name in links:
            continue
        pid = next((r.get("platform_id") for r in roles
                    if r.get("platform") == name and r.get("platform_id")), None)
        if pid and pid in valid_ids:
            links[name] = pid
    return links


def quiet_platforms_label(roles: list) -> str:
    """Plataformas sin altas pero abiertas (loop 30 dic 2026 01:53,
    idea ronda 29 dic 23:53; competencia aitrainers.jobs /es/hiring:
    «Sin vacantes nuevas esta semana, pero siguen abiertas»). Solo
    plataformas de ESTA lista con last_verified en los 7 dias previos
    a la ultima revision registrada y sin first_seen en esa ventana,
    solo si son >=2; nunca inferido de una ausencia sin revision."""
    quietas = _quiet_platform_names(roles)
    if not quietas:
        return ""
    # Loop 30 dic 2026 03:53, idea ronda 01:53: cada plataforma
    # quieta nombrada lleva su conteo real de roles en ESTA lista.
    conteos = {q: sum(1 for r in roles if r.get("platform") == q)
               for q in quietas}
    nombres = ", ".join(
        f"{q} ({conteos[q]} rol{'es' if conteos[q] != 1 else ''} "
        "abierto" + ("s" if conteos[q] != 1 else "") + ")"
        for q in quietas[:4])
    if len(quietas) > 4:
        nombres += f" y {len(quietas) - 4} más"
    return (f"{len(quietas)} plataformas de esta lista ({nombres}) "
            "no agregaron vacantes en los 7 días previos a la última "
            "revisión, pero mantienen roles abiertos revisados en "
            "ese periodo")


def landing_share_text(share_title: str, roles: list) -> str:
    """Texto de compartir landings (loop 28 dic 2026 21:53,
    competencia aitrainers.jobs: su respuesta rapida lleva el
    conteo vivo «766 roles en 36 plataformas»; aqui ese numero
    viaja en el texto que el lector comparte por WhatsApp/
    Telegram/LinkedIn, solo con roles reales de ESTA landing.
    Sin roles, el titulo solo: nunca un conteo inventado."""
    if not roles:
        return share_title
    plats = len({r.get("platform_id") or r.get("platform")
                 for r in roles if r.get("platform_id") or r.get("platform")})
    n = len(roles)
    roles_txt = f"{n} {'rol abierto' if n == 1 else 'roles abiertos'}"
    plats_txt = (f" en {plats} {'plataforma' if plats == 1 else 'plataformas'}"
                 if plats else "")
    # Loop 28 dic 2026 23:53, idea ronda 21:53; competencia
    # aitrainers.jobs pone la mediana junto al conteo. Aqui la
    # mediana de ESTA landing viaja en el texto compartido solo
    # con >=3 rangos completos (punto medio, nunca «hasta»).
    mids = []
    for r in roles:
        pr = parse_pay_range(r.get("pay"))
        if pr and pr[0] is not None and pr[1] is not None:
            mids.append((pr[0] + pr[1]) / 2)
    med_txt = ""
    if len(mids) >= 3:
        mids.sort()
        k = len(mids)
        med = mids[k // 2] if k % 2 else (mids[k // 2 - 1] + mids[k // 2]) / 2
        med_s = f"{med:.0f}" if med == int(med) else f"{med:.1f}"
        med_txt = f", mediana publicada US${med_s}/h"
        # Loop 29 dic 2026 01:53: aitrainers.jobs destaca su banda
        # alta junto a la mediana; aqui el conteo de roles cuyo
        # punto medio publicado llega a US$50/h viaja tambien,
        # solo con la misma muestra n>=3 de rangos completos.
        altos = sum(1 for m in mids if m >= 50)
        if altos:
            med_txt += (f", {altos} en US$50+/h "
                        "(punto medio del rango publicado)")
        # Loop 29 dic 2026 07:53, idea ronda 05:53; competencia
        # aitrainers.jobs pay-data muestra «rango habitual» (IQR).
        # Aqui la mitad central de ESTA landing viaja al compartir
        # solo n>=8 rangos completos y con dispersion real.
        if len(mids) >= 8:
            def _pct(q):
                pos = q * (len(mids) - 1)
                lo = int(pos); hi = min(lo + 1, len(mids) - 1)
                return mids[lo] + (mids[hi] - mids[lo]) * (pos - lo)
            q1, q3 = _pct(0.25), _pct(0.75)
            if q3 > q1:
                f = lambda v: f"{v:.0f}" if v == int(v) else f"{v:.1f}"
                med_txt += (f", rango habitual US${f(q1)}–{f(q3)}/h "
                            "(mitad central publicada)")
    # Loop 29 dic 2026 03:53: aitrainers.jobs separa Mexico vs
    # cualquier pais en su respuesta rapida (103 en Mexico hoy);
    # aqui el conteo elegible desde Mexico viaja al compartir,
    # solo mexico_eligible True registrado, nunca inferido.
    mx = sum(1 for r in roles if r.get("mexico_eligible") is True)
    mx_txt = (", todos elegibles desde México" if mx == n and n
              else f", {mx} elegibles desde México" if mx else "")
    # Loop 29 dic 2026 05:53, idea ronda 01:53; competencia
    # aitrainers.jobs nombra la plataforma en su respuesta
    # rapida por plataforma. Aqui la que mas roles tiene en
    # ESTA landing viaja al compartir, solo n>=3 y sin empate,
    # para saber donde aplicar primero; nunca con empate.
    from collections import Counter
    conteo = Counter(r["platform"] for r in roles if r.get("platform"))
    top_txt = ""
    if conteo:
        orden = conteo.most_common(2)
        if orden[0][1] >= 3 and (len(orden) == 1 or orden[0][1] > orden[1][1]):
            top_txt = f", más en {orden[0][0]} ({orden[0][1]})"
    # Loop 29 dic 2026 09:53, idea ronda 07:53; competencia
    # aitrainers.jobs presume «154 nuevas esta semana». Aqui solo
    # viaja el conteo de ESTA landing cuya fecha de alta
    # (first_seen) coincide con la fecha de la ultima revision
    # registrada (max last_verified/first_seen), con la fecha en
    # el texto para no presumir frescura que no exista.
    revisiones = [r.get("last_verified") or r.get("first_seen")
                  for r in roles
                  if is_valid_date(r.get("last_verified") or r.get("first_seen"))]
    nuevas_txt = ""
    if revisiones:
        ultima = max(revisiones)
        nuevas = sum(1 for r in roles if r.get("first_seen") == ultima)
        if nuevas and nuevas < n:
            nuevas_txt = (f", {nuevas} "
                          f"{'agregada' if nuevas == 1 else 'agregadas'} "
                          f"en la última revisión ({ultima})")
        # Loop 29 dic 2026 11:53, idea ronda 09:53; competencia
        # aitrainers.jobs /es/weekly presume «56 vacantes nuevas»
        # en la semana. Aqui solo viaja el conteo de ESTA landing
        # con first_seen dentro de los 7 dias previos a la ultima
        # revision registrada, y solo si suma sobre las de la
        # ultima revision (sin repetir el mismo dato).
        limite = date.fromisoformat(ultima)
        en7 = sum(1 for r in roles
                  if is_valid_date(r.get("first_seen"))
                  and 0 <= (limite - date.fromisoformat(r["first_seen"])).days <= 7)
        if en7 > nuevas and en7 < n:
            nuevas_txt += (f", {en7} "
                           f"{'agregada' if en7 == 1 else 'agregadas'} "
                           f"en los 7 días previos a la última revisión ({ultima})")
        # Loop 29 dic 2026 13:53; competencia aitrainers.jobs
        # presume revision cada hora (102 en Mexico hoy). Aqui
        # solo viaja el conteo de ESTA landing con last_verified
        # dentro de los 7 dias previos a la ultima revision
        # registrada, y solo si no son todas (sin presumir).
        revisadas7 = sum(1 for r in roles
                         if is_valid_date(r.get("last_verified"))
                         and 0 <= (limite - date.fromisoformat(r["last_verified"])).days <= 7)
        if revisadas7 and revisadas7 < n:
            nuevas_txt += (f", {revisadas7} "
                           f"{'revisada' if revisadas7 == 1 else 'revisadas'} "
                           f"en los 7 días previos a la última revisión ({ultima})")
        # Loop 29 dic 2026 15:53, idea ronda 11:53; competencia
        # aitrainers.jobs /es/hiring nombra las plataformas que
        # mas vacantes nuevas publicaron en 7 dias. Aqui solo
        # viaja la de ESTA landing con first_seen en esa ventana,
        # n>=3 y sin empate; nunca inferida de la revision.
        agregadas = Counter(r["platform"] for r in roles
                            if r.get("platform")
                            and is_valid_date(r.get("first_seen"))
                            and 0 <= (limite - date.fromisoformat(r["first_seen"])).days <= 7)
        if agregadas:
            orden_a = agregadas.most_common(2)
            if orden_a[0][1] >= 3 and (len(orden_a) == 1 or orden_a[0][1] > orden_a[1][1]):
                nuevas_txt += (f", la que más agregó en 7 días: "
                               f"{orden_a[0][0]} ({orden_a[0][1]})")
        # Loop 29 dic 2026 17:53, idea ronda 15:53; competencia
        # aitrainers.jobs /es/hiring presume «18 de 72 plataformas
        # publicaron vacantes nuevas en 7 dias». Aqui solo viaja
        # cuantas plataformas de ESTA landing agregaron en esa
        # ventana con first_seen real, solo si son >=2 (amplitud,
        # no una sola plataforma ya nombrada arriba).
        if len(agregadas) >= 2:
            nuevas_txt += (f", {len(agregadas)} plataformas "
                           "agregaron en 7 días")
        # Loop 29 dic 2026 19:53, idea ronda 17:53; competencia
        # aitrainers.jobs /es/hiring en vivo: «135 en total, frente
        # a 326 en los 7 dias anteriores». Aqui el ritmo de ESTA
        # landing viaja solo con first_seen real en AMBAS ventanas
        # (0-7 y 8-14 dias previos a la ultima revision) y solo si
        # difieren, para que el gancho diga si acelera o frena.
        previas = sum(1 for r in roles
                      if is_valid_date(r.get("first_seen"))
                      and 8 <= (limite - date.fromisoformat(r["first_seen"])).days <= 14)
        if en7 and previas and en7 != previas:
            nuevas_txt += (f", ritmo: {en7} agregadas en 7 días "
                           f"frente a {previas} en los 7 previos")
        # Loop 29 dic 2026 21:53; competencia aitrainers.jobs
        # /es/hiring en vivo etiqueta «Contrata más rápido» a la
        # plataforma que acelera (Turing 25 frente a 9). Aqui solo
        # viaja la de ESTA landing con first_seen real en ambas
        # ventanas, >=3 en 7 dias, salto >=2 y sin empate en el
        # salto; nunca inferida de la revision.
        previas_por = Counter(r["platform"] for r in roles
                              if r.get("platform")
                              and is_valid_date(r.get("first_seen"))
                              and 8 <= (limite - date.fromisoformat(r["first_seen"])).days <= 14)
        saltos = sorted(((agregadas[p] - previas_por.get(p, 0), p)
                         for p in agregadas
                         if agregadas[p] >= 3 and p in previas_por),
                        reverse=True)
        if saltos and saltos[0][0] >= 2 and (len(saltos) == 1 or saltos[0][0] > saltos[1][0]):
            p = saltos[0][1]
            nuevas_txt += (f", la que más aceleró: {p} "
                           f"({agregadas[p]} en 7 días frente a "
                           f"{previas_por[p]} en los 7 previos)")
        # Loop 29 dic 2026 23:53, idea ronda 21:53; competencia
        # aitrainers.jobs /es/hiring en vivo: «Sin vacantes nuevas
        # esta semana, pero siguen abiertas». Aqui solo viaja el
        # conteo de plataformas de ESTA landing con roles abiertos,
        # sin first_seen en 7 dias y con last_verified en 7 dias
        # (siguen abiertas de verdad), solo si son >=2.
        abiertas = {r["platform"] for r in roles if r.get("platform")
                    and is_valid_date(r.get("last_verified"))
                    and 0 <= (limite - date.fromisoformat(r["last_verified"])).days <= 7}
        quietas = abiertas - set(agregadas)
        if len(quietas) >= 2:
            nuevas_txt += (f", {len(quietas)} plataformas sin altas "
                           "en 7 días pero con vacantes abiertas")
    return f"{share_title}: {roles_txt}{plats_txt} hoy{mx_txt}{top_txt}{nuevas_txt}{med_txt}"



def pay_methods_label(roles: list, platform_by_id: dict) -> str:
    """Loop 30 dic 2026 09:53, idea ronda 07:53: metodos de cobro
    registrados (PAGO_METHODS) de las plataformas de ESTA landing,
    en orden de roles; sin metodo registrado, vacio y la FAQ se
    omite. «Por confirmar» no es un metodo y nunca entra."""
    counts = {}
    plats_por_metodo = {}
    for r in roles:
        plat = platform_by_id.get(r.get("platform_id")) or {}
        method = (plat.get("pay_method") or "").lower()
        for m in PAGO_METHODS:
            if m.lower() in method:
                counts[m] = counts.get(m, 0) + 1
                plats_por_metodo.setdefault(m, set()).add(
                    r.get("platform_id"))
    if not counts:
        return ""
    ordered = sorted(counts, key=lambda m: (-counts[m], m))
    # Loop 30 dic 2026 17:53, idea ronda 15:53: el metodo top
    # suma cuantas plataformas de ESTA lista lo usan, solo con
    # conteo real de plataformas distintas >=2 y sin empate en
    # ese conteo; nunca roles disfrazados de plataformas.
    top = max(plats_por_metodo, key=lambda m: len(plats_por_metodo[m]))
    n_top = len(plats_por_metodo[top])
    if n_top >= 2 and sum(1 for v in plats_por_metodo.values()
                          if len(v) == n_top) == 1:
        ordered = [f"{m} ({n_top} de {len(set().union(*plats_por_metodo.values()))} plataformas con método registrado)"
                   if m == top else m for m in ordered]
    else:
        # Loop 30 dic 2026 19:53, idea ronda 17:53: si el metodo
        # que encabeza la lista lo usa una sola plataforma de
        # ESTA landing y tiene nombre registrado, se nombra
        # para decidir donde aplicar sin abrir cada ficha.
        primero = ordered[0]
        unicas = plats_por_metodo.get(primero) or set()
        if len(unicas) == 1:
            nombre = ((platform_by_id.get(next(iter(unicas))) or {})
                      .get("name") or "").strip()
            if nombre:
                ordered[0] = f"{primero} (en {nombre})"
    # Loop 31 dic 2026 01:53, idea ronda 30 dic 21:53: el segundo
    # metodo tambien nombra su plataforma unica solo si es distinta
    # a la ya nombrada y tiene nombre registrado; sin eso, plano.
    # Loop 31 dic 2026 07:53, idea ronda 01:53: igual el tercer
    # metodo y los siguientes, cada uno solo con plataforma unica
    # distinta a todas las ya nombradas en la etiqueta.
    for i in range(1, len(ordered)):
        metodo = ordered[i].split(" (")[0]
        unicas = plats_por_metodo.get(metodo) or set()
        if len(unicas) == 1 and " (" not in ordered[i]:
            nombre = ((platform_by_id.get(next(iter(unicas))) or {})
                      .get("name") or "").strip()
            if nombre and all(f"(en {nombre})" not in o
                              for o in ordered):
                ordered[i] = f"{metodo} (en {nombre})"
    return ", ".join(ordered)


def pay_method_platform_link(label: str, platform_by_id: dict) -> dict:
    """Loop 30 dic 2026 21:53, idea ronda 19:53: la plataforma
    nombrada en «(en X)» de la FAQ como pagan enlaza su ficha
    solo si ese nombre existe en platforms.json; sin ficha,
    texto plano y nunca un enlace inventado."""
    import re as _re
    # Loop 31 dic 2026 01:53: enlaza TODAS las plataformas
    # nombradas «(en X)» (primera y segunda), solo con ficha.
    links = {}
    for m in _re.finditer(r"\(en ([^)]+)\)", label or ""):
        name = m.group(1).strip()
        for pid, plat in (platform_by_id or {}).items():
            if ((plat or {}).get("name") or "").strip() == name:
                links[name] = pid
    return links


def landing_faq(heading: str, count: int, criterion: str,
                freshness: str, pay_label: str = "",
                new_label: str = "",
                platform_pay_label: str = "",
                platform_volume_label: str = "",
                eligibility_label: str = "",
                quiet_label: str = "",
                quiet_links: dict = None,
                platform_links: dict = None,
                pay_methods: str = "",
                pay_method_links: dict = None,
                pay_platform_links: dict = None) -> tuple:
    """FAQ visible + FAQPage de landings chip (loop 28 dic 2026,
    competencia aitrainers.jobs: FAQ fechada con conteo vivo).
    Mismo texto visible y en schema; conteo/criterio/frescura salen
    del build, nunca de una cifra escrita a mano."""
    if count:
        a1 = (f"Hoy hay {count} roles abiertos con referido verificado "
              f"en esta lista ({freshness}). El conteo cambia cuando "
              "una plataforma cierra o abre vacantes.")
    else:
        a1 = ("Hoy no hay roles abiertos con referido verificado en "
              "esta lista. Revisa todos los roles abiertos o deja tu "
              "correo en esta página y te avisamos cuando aparezca uno.")
    pairs = [
        (f"¿Cuántas vacantes hay en «{heading}»?", a1),
        ("¿Cómo se eligen estos roles?",
         f"Criterio: {criterion}. Solo entran roles abiertos con "
         "enlace de referido verificado; nunca pagues por postular."),
    ]
    # Loop 28 dic 2026 07:53: aitrainers.jobs responde en su FAQ
    # cuánto paga el sector (mediana y top 10% fechados); aquí la
    # misma pregunta solo con la mediana ya calculada de ESTA
    # landing (n>=3 rangos completos, punto medio, nunca «hasta»).
    # Loop 28 dic 2026 09:53: aitrainers.jobs muestra el delta
    # diario (+22 nuevas); aqui solo el conteo real de roles de
    # ESTA landing agregados en la fecha de la ultima revision,
    # nunca un delta inventado ni cierres sin snapshot.
    if new_label.strip():
        pairs.append((
            "¿Hay vacantes nuevas en esta lista?",
            f"Sí: {new_label.strip()}. Están en la lista de arriba; "
            "postúlate pronto, algunas plataformas cierran rápido."))
    pay = pay_label.strip().lstrip("·").strip()
    if pay:
        pairs.append((
            "¿Cuánto pagan estos roles?",
            f"En esta lista: {pay}. Es la paga publicada por las "
            "plataformas, no una garantía de horas ni de aceptación; "
            "revisa la ficha de cada rol antes de postular."))
    _pay_name = platform_pay_label.strip().split(",")[0]
    _vol_name = platform_volume_label.strip().split(",")[0]
    if platform_pay_label.strip() and platform_volume_label.strip() and _pay_name and _pay_name == _vol_name:
        # Misma plataforma lidera paga (mediana n>=3) y volumen
        # (n>=3, sin empate): una sola FAQ, sin repetir el nombre.
        pairs.append((
            "¿Qué plataforma tiene más vacantes y paga más en esta lista?",
            f"{_pay_name}: {platform_volume_label.strip().split(', ',1)[-1]} "
            f"y lidera la paga por mediana ({platform_pay_label.strip().split(', ',1)[-1]}). "
            "Más vacantes y mayor mediana no garantizan aceptación "
            "ni horas; compara la ficha de cada rol antes de postular."))
    else:
        if platform_pay_label.strip():
            pairs.append((
                "¿Qué plataforma paga más en esta lista?",
                f"Por mediana de la paga publicada: {platform_pay_label.strip()}. "
                "La paga real depende del proyecto y de tu perfil; compara "
                "la ficha de cada rol antes de postular."))
        if platform_volume_label.strip():
            pairs.append((
                "¿Qué plataforma tiene más vacantes en esta lista?",
                f"{platform_volume_label.strip()}. Más vacantes no "
                "significa mejor paga ni aceptación segura; compara "
                "la paga y los requisitos de cada rol."))
    if quiet_label.strip():
        pairs.append((
            "¿Sigue habiendo trabajo si no hay vacantes nuevas?",
            f"Sí: {quiet_label.strip()}. Que una plataforma no "
            "agregue roles una semana no significa que cerró los "
            "que ya tenía; revisa la ficha de cada rol antes de "
            "postular."))
    if pay_methods.strip():
        pairs.append((
            "¿Cómo pagan estas plataformas?",
            f"Métodos de cobro registrados en esta lista: "
            f"{pay_methods.strip()}. Compara plataformas por método "
            "de cobro en TrabajaIA antes de postular; cada plataforma "
            "confirma su método en su ficha. Si te pagan en USD, "
            "calcula cuánto te queda neto al cobrar desde LATAM "
            "antes de elegir método."))
    if eligibility_label.strip():
        pairs.append((
            "¿Puedo postular desde México?",
            f"{eligibility_label.strip()}. La elegibilidad final la "
            "confirma cada plataforma en su ficha; si un rol pide "
            "otro país, no lo marques como elegible desde México."))
    visible = ('<section aria-labelledby="titulo-faq-landing">'
               '<h2 class="section-title" id="titulo-faq-landing">'
               'Preguntas frecuentes</h2>'
               + "".join(
                   '<details class="honesty-details"><summary>'
                   + html.escape(q) + '</summary><p>' + html.escape(a)
                   + '</p></details>' for q, a in pairs)
               + '</section>')
    # Loop 30 dic 2026 05:53: en lo visible, cada plataforma
    # quieta con ficha enlaza a /plataformas/<id>/; el texto del
    # FAQPage queda identico, sin HTML.
    # Loop 30 dic 2026 07:53: igual la plataforma que mas paga /
    # mas vacantes enlaza su ficha en lo visible (nombre seguido
    # de coma o dos puntos); FAQPage sin HTML.
    for _name, _pid in (platform_links or {}).items():
        _a = (f'<a href="/plataformas/{html.escape(str(_pid), quote=True)}/">'
              + html.escape(_name) + "</a>")
        visible = visible.replace(html.escape(_name) + ",", _a + ",")
        visible = visible.replace(html.escape(_name) + ":", _a + ":")
    if pay_methods.strip():
        # Loop 30 dic 2026 15:53, idea ronda 09:53: cada metodo
        # enlaza su landing /por-pago/<metodo>/ solo si ese grupo
        # tiene >=2 plataformas y vacantes con referido (misma
        # regla que crea la landing); FAQPage sin HTML.
        for _name, _pid in (pay_platform_links or {}).items():
            visible = visible.replace(
                "(en " + html.escape(_name) + ")",
                '(en <a href="/plataformas/'
                + html.escape(str(_pid), quote=True) + '/">'
                + html.escape(_name) + "</a>)", 1)
        for _m, _slug in (pay_method_links or {}).items():
            _a = (f'<a href="/por-pago/{html.escape(str(_slug), quote=True)}/">'
                  + html.escape(_m) + "</a>")
            visible = visible.replace(html.escape(_m) + " (", _a + " (", 1)
            visible = visible.replace(html.escape(_m) + ",", _a + ",", 1)
            visible = visible.replace(html.escape(_m) + ".", _a + ".", 1)
        visible = visible.replace(
            "en TrabajaIA antes de postular",
            '<a href="/por-pago/">en TrabajaIA</a> antes de postular', 1)
        # Loop 30 dic 2026 23:53: la FAQ de pago enlaza la
        # calculadora de neto USD (monetizacion fintech); el
        # FAQPage conserva el mismo texto sin HTML.
        visible = visible.replace(
            "calcula cuánto te queda neto al cobrar desde LATAM",
            '<a href="/cobrar-usd-latam/?utm_source=landing-faq'
            '&amp;utm_medium=cobrar-usd">calcula cuánto te queda '
            'neto al cobrar desde LATAM</a>', 1)
    for _name, _pid in (quiet_links or {}).items():
        visible = visible.replace(
            html.escape(_name) + " (",
            f'<a href="/plataformas/{html.escape(str(_pid), quote=True)}/">'
            + html.escape(_name) + "</a> (", 1)
    jsonld = _safe_jsonld_block({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs]})
    return visible, jsonld

def embed_roles(open_roles: list, platform_by_id: dict, limit: int = 5) -> list:
    """Roles del widget /embed/ (loop 20 dic 2026): solo abiertos con
    referido verificado y rango por hora completo (un «hasta» suelto
    inflaría el orden), ordenados por punto medio publicado y máximo
    uno por plataforma para que el widget no sea de una sola marca.
    Cada fila enlaza a la ficha interna, nunca directo al referido."""
    scored = []
    for r in open_roles:
        if not has_referral(r, platform_by_id.get(r["platform_id"])):
            continue
        rng = parse_pay_range(r.get("pay"))
        if not rng or rng[0] is None or rng[1] is None:
            continue
        scored.append(((rng[0] + rng[1]) / 2, r))
    scored.sort(key=lambda t: (-t[0], t[1]["title"]))
    out, seen = [], set()
    for _mid, r in scored:
        if r["platform_id"] in seen:
            continue
        seen.add(r["platform_id"])
        out.append(r)
        if len(out) >= limit:
            break
    return out


def home_featured_roles(open_roles: list, platform_by_id: dict,
                        limit: int = 10) -> list:
    """Destacados de la home para ItemList (loop 28 dic 2026): mismo
    criterio honesto que la mini-tarjeta del hero — referido
    verificado, rango de paga completo y verificación dentro de los
    14 días del máximo — ordenados por punto medio publicado. Sin
    candidata, lista vacía y la home no declara ItemList."""
    verified = [r.get("last_verified") for r in open_roles
                if is_valid_date(r.get("last_verified"))]
    cutoff = None
    if verified:
        cutoff = (date.fromisoformat(max(verified))
                  - timedelta(days=14)).isoformat()
    scored = []
    for r in open_roles:
        if cutoff and (r.get("last_verified") or "") < cutoff:
            continue
        if not has_referral(r, platform_by_id.get(r["platform_id"])):
            continue
        rng = parse_pay_range(r.get("pay"))
        if not rng or rng[0] is None or rng[1] is None:
            continue
        scored.append(((rng[0] + rng[1]) / 2, r))
    scored.sort(key=lambda t: (-t[0], t[1]["title"]))
    return [r for _mid, r in scored[:limit]]


def home_roles_jsonld(roles: list, domain: str, lang: str = "es") -> str:
    """ItemList de destacados en la home ES/EN (loop 28 dic 2026,
    adaptado de aitrainers.jobs: su home declara el tablero; la
    nuestra declara solo los destacados visibles). Solo fichas
    internas, nunca JobPosting ni paga en schema: la paga vive en
    la ficha con su fecha de revisión."""
    if not roles:
        return ""
    base = "/en/jobs/" if lang == "en" else "/empleos/"
    items = [{"@type": "ListItem", "position": i + 1,
              "name": f"{r['title']} — {r['platform']}",
              "url": f"https://{domain}{base}{r['id']}/"}
             for i, r in enumerate(roles)]
    return _safe_jsonld_block({
        "@context": "https://schema.org", "@type": "ItemList",
        "name": ("Featured AI training jobs" if lang == "en"
                 else "Vacantes destacadas de entrenamiento de IA"),
        "url": f"https://{domain}/" + ("en/" if lang == "en" else ""),
        "inLanguage": lang,
        "itemListOrder": "https://schema.org/ItemListOrderDescending",
        "numberOfItems": len(items),
        "itemListElement": items})


def api_vacantes_json(open_roles: list, platform_by_id: dict,
                      domain: str, updated: str | None) -> str:
    """API JSON pública /api/vacantes.json (loop 20 dic 2026, patrón
    aitrainers.jobs API sin clave): solo vacantes abiertas CON referido
    verificado; cada registro enlaza a la ficha interna con UTM, nunca
    directo al referido, para que la reutilización traiga tráfico que
    convierte. CC BY 4.0 con atribución obligatoria en los metadatos.
    La paga va como texto publicado Y como rango numérico USD/hora
    cuando es comparable (null si no: «hasta», por tarea, no publicada).
    """
    vacantes = []
    for r in open_roles:
        if not has_referral(r, platform_by_id.get(r["platform_id"])):
            continue
        rng = parse_pay_range(r.get("pay"))
        vacantes.append({
            "id": r["id"],
            "titulo": r["title"],
            "plataforma": r.get("platform") or "",
            "tipo": r.get("type") or "",
            "paga_publicada": role_pay_label(r),
            "paga_min_usd_hora": rng[0] if rng else None,
            "paga_max_usd_hora": rng[1] if rng else None,
            **({"paga_sprint_primera_semana_usd_hora": r["first_week_sprint_pay_usd"]}
               if r.get("first_week_sprint_pay_usd") is not None else {}),
            **({"dedicacion_publicada": schedule}
               if (schedule := role_schedule_label(r)) else {}),
            "dificultad_estimada": r.get("difficulty") or "",
            "ubicacion": r.get("location") or "",
            "elegible_mexico_registrado": bool(r.get("mexico_eligible")),
            "primera_vez_vista": r.get("first_seen") or "",
            "ultima_verificacion": r.get("last_verified") or "",
            "referido_verificado": True,
            "url": (f"https://{domain}/empleos/{r['id']}/"
                    "?utm_source=api&utm_medium=json"
                    "&utm_campaign=vacantes"),
        })
    vacantes.sort(key=lambda v: (v["plataforma"], v["titulo"]))
    payload = {
        "version_esquema": "1.0",
        "fuente": "TrabajaIA",
        "descripcion": (
            "Vacantes remotas de entrenamiento de IA elegibles desde "
            "México/LATAM, solo con enlace de referido verificado. "
            "Es el tablero revisado de TrabajaIA, no todo el mercado."),
        "actualizado": updated or "",
        "ttl_segundos": 3600,
        "total": len(vacantes),
        "licencia": "CC BY 4.0",
        "atribucion_obligatoria": (
            "Datos: TrabajaIA (https://trabajaia.com/datos-abiertos/). "
            "Enlaza cada vacante a su url de este archivo."),
        "aviso": (
            "Paga publicada no garantiza horas, ingresos ni "
            "elegibilidad; la plataforma confirma al postular. "
            "Verifica la fecha de ultima_verificacion de cada vacante."),
        "documentacion": f"https://{domain}/datos-abiertos/",
        "vacantes": vacantes,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def embed_rows_html(roles: list) -> str:
    out = ""
    for r in roles:
        href = (f"/empleos/{r['id']}/?utm_source=embed"
                "&utm_medium=widget&utm_campaign=incrustar")
        fecha = r.get("last_verified") or ""
        meta = " · ".join(x for x in [
            r.get("platform") or "", role_pay_label(r),
            f"verificada el {format_date_es(fecha)}" if fecha else "",
        ] if x)
        out += (
            f'<li><a href="{html.escape(href, quote=True)}" '
            f'target="_blank" rel="noopener">'
            f'<b>{html.escape(r["title"])}</b>'
            f'<span>{html.escape(meta)}</span></a></li>'
        )
    return out


def build_embed_html(roles: list, reference_label: str, domain: str) -> str:
    """Página autónoma del widget: sin nav, noindex, tema por
    prefers-color-scheme o ?theme=light|dark forzado por quien incrusta
    (loop 20 dic 17:12) y enlaces que abren la ficha en pestaña
    nueva. Solo /embed/ puede incrustarse (excepción en el Worker);
    el resto del sitio sigue con X-Frame-Options: DENY."""
    rows = embed_rows_html(roles) or (
        '<li class="vacio">Hoy no hay vacantes con rango publicado '
        'para mostrar. Vuelve pronto.</li>')
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, follow">
<meta name="description" content="Widget de TrabajaIA con las vacantes de entrenamiento de IA mejor pagadas según el rango publicado, solo con referido verificado.">
<link rel="canonical" href="https://{html.escape(domain)}/embed/">
<meta property="og:title" content="Vacantes de entrenamiento de IA — TrabajaIA">
<meta property="og:description" content="Widget incrustable de vacantes con referido verificado.">
<meta name="twitter:card" content="summary">
<title>Vacantes de entrenamiento de IA — TrabajaIA</title>
<script>(function(){{var t=new URLSearchParams(location.search).get("theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t;}})();</script>
<style>
*{{box-sizing:border-box}}body{{margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#1c1a17;background:#fff}}
@media(prefers-color-scheme:dark){{body{{color:#f2efe9;background:#171512}}a{{color:inherit}}.meta{{opacity:.72}}li{{border-color:#33302a}}}}
html[data-theme="dark"] body{{color:#f2efe9;background:#171512}}html[data-theme="dark"] a{{color:inherit}}html[data-theme="dark"] li{{border-color:#33302a}}
html[data-theme="light"] body{{color:#1c1a17;background:#fff}}html[data-theme="light"] li{{border-color:#e6e1d8}}
.wrap{{padding:14px 16px}}h1{{font-size:16px;margin:0 0 2px}}.meta{{font-size:12.5px;opacity:.72;margin:0 0 8px}}
ul{{list-style:none;margin:0;padding:0}}li{{border-top:1px solid #e6e1d8}}
li a{{display:block;min-height:44px;padding:9px 2px;text-decoration:none;color:inherit}}
li b{{display:block;font-size:14.5px}}li span{{display:block;font-size:12.5px;opacity:.75;margin-top:1px}}
.vacio{{padding:12px 2px;font-size:14px;opacity:.8}}
.foot{{font-size:12.5px;margin:10px 0 0}}.foot a{{font-weight:700;text-decoration:none}}
</style>
</head>
<body><div class="wrap">
<h1>Vacantes de entrenamiento de IA</h1>
<p class="meta">Mejor pagadas según el rango publicado · Actualizado: {html.escape(reference_label)} · Paga publicada no garantiza horas ni elegibilidad.</p>
<ul>{rows}</ul>
<p class="foot"><a href="https://{html.escape(domain)}/empleos/?utm_source=embed&amp;utm_medium=widget&amp;utm_campaign=incrustar" target="_blank" rel="noopener">Ver todas en TrabajaIA ›</a></p>
</div></body>
</html>
"""


def verificar_dominio_catalog(platforms: list, open_roles: list,
                              platform_by_id: dict) -> list:
    """Catálogo para /verificar-dominio/ (loop 20 dic 2026): dominios
    registrados en TrabajaIA desde website+apply_url de platforms.json
    (nunca inventados) y conteo de vacantes abiertas CON referido por
    plataforma. La comparación corre en el navegador; no estar en el
    catálogo no se presenta como prueba de estafa."""
    catalog = []
    for plat in platforms:
        domains = []
        for key in ("website", "apply_url"):
            host = urlsplit(plat.get(key) or "").hostname
            if host and host not in domains:
                domains.append(host)
        if not domains:
            continue
        roles = sum(1 for r in open_roles
                    if r["platform_id"] == plat["id"]
                    and has_referral(r, platform_by_id.get(plat["id"])))
        catalog.append({
            "id": plat["id"], "name": plat["name"], "domains": domains,
            "href": f"/plataformas/{plat['id']}/", "roles": roles,
        })
    return catalog


def comparativa_live_html(platform_ids, open_roles, platform_by_id, platforms_by_id):
    """Franja viva en comparativas (loop 20 dic 2026): el cuerpo trae
    cifras del 5 dic; esto se recalcula en cada build solo con roles
    abiertos CON referido verificado. 0 no afirma que la plataforma no
    tenga roles: solo que hoy no hay ninguno con referido en TrabajaIA.
    Techo = máximo techo publicado entre esos roles, no promesa."""
    rows = ""
    for pid in platform_ids:
        roles = [r for r in open_roles if r["platform_id"] == pid
                 and has_referral(r, platform_by_id.get(pid))]
        name = platforms_by_id.get(pid, pid)
        if roles:
            tops = [parse_pay_top(r.get("pay")) for r in roles]
            tops = [x for x in tops if x]
            pay = f"tope publicado US${max(tops):g}/h" if tops else "paga no publicada"
            dates = [r["last_verified"] for r in roles if is_valid_date(r.get("last_verified"))]
            when = f" · verificado el {format_date_short_es(max(dates))}" if dates else ""
            detail = f"{len(roles)} vacante{'s' if len(roles) != 1 else ''} con referido{when}"
        else:
            pay = "sin referido hoy"
            detail = "Sin vacantes con enlace de referido hoy en TrabajaIA"
        rows += (
            f'<li><a class="cta-more-row" href="/plataformas/{html.escape(pid, quote=True)}'
            f'?utm_source=comparativa&utm_medium=franja-viva">'
            f'<span class="cta-more-main"><strong>{html.escape(name)}</strong>'
            f"<span>{html.escape(detail)}</span></span>"
            f'<span class="cta-more-pay">{html.escape(pay)}</span>'
            f'<span class="cta-more-chevron" aria-hidden="true">›</span></a></li>'
        )
    return (
        '<section class="cta-more" aria-label="Vacantes con referido hoy">'
        "<h2>Al corte de esta página</h2>"
        '<p class="cta-more-note">Conteo al generar esta página, no monitoreo '
        "en tiempo real; la comparativa de abajo conserva sus cifras del 5 de "
        "diciembre de 2026. El tope publicado suele ser de perfiles muy "
        "específicos, no la tarifa típica ni garantiza elegibilidad en tu país.</p>"
        f'<ul class="cta-more-list">{rows}</ul></section>'
    )



def platform_alternatives_html(platform, platforms, open_roles, platform_by_id):
    """Bloque «Alternativas a <plataforma>» en su ficha (loop 20 dic
    2026, patrón Wellfound/Himalayas según Gemini Helio Alto; layout
    Astra 6.3 Light; posición AntiGravity 390 en vivo): retiene a
    quien no entra o no encuentra tareas con 3 plataformas que HOY
    tienen vacantes abiertas con referido verificado, enlazando solo
    a la ficha interna (nunca directo al referido). Orden: afinidad
    de tipos de rol con la plataforma actual y luego conteo con
    referido (sin roles propios, solo conteo). Mercor/Outlier ya
    tienen guía manual /alternativas/<id>/: título diferenciado y
    enlace puente, sin repetir su contenido."""
    pid = platform["id"]
    own_types = {r.get("type") for r in open_roles
                 if r["platform_id"] == pid and r.get("type")}
    candidates = []
    for other in platforms:
        oid = other["id"]
        if oid == pid:
            continue
        roles = [r for r in open_roles if r["platform_id"] == oid
                 and has_referral(r, platform_by_id.get(oid))]
        if not roles:
            continue
        affinity = len(own_types & {r.get("type") for r in roles})
        dates = [r["last_verified"] for r in roles
                 if is_valid_date(r.get("last_verified"))]
        candidates.append((affinity, len(roles), max(dates) if dates else "",
                           other, roles))
    if not candidates:
        return ""
    candidates.sort(key=lambda c: (-c[0], -c[1], c[3]["id"]))
    rows = ""
    for _, count, last, other, _ in candidates[:3]:
        when = (f" · verificado el {format_date_short_es(last)}"
                if last else "")
        meta = (f"{count} vacante{'s' if count != 1 else ''} "
                f"con referido{when}")
        rows += (
            f'<li><a href="/plataformas/{html.escape(other["id"], quote=True)}'
            f'?utm_source=plataforma&utm_medium=alternativas'
            f'&utm_campaign={html.escape(pid, quote=True)}">'
            f'<span class="alt-main"><b>{html.escape(other["name"])}</b>'
            f'<span>{html.escape(other.get("focus") or "")}</span></span>'
            f'<span class="alt-meta">{html.escape(meta)}</span>'
            '<span aria-hidden="true">›</span></a></li>'
        )
    manual = pid in ("mercor", "outlier")
    title = ("Otras opciones abiertas hoy" if manual
             else f"Alternativas a {platform['name']}")
    bridge = (
        f'<p class="alt-note"><a href="/alternativas/{pid}/">'
        f'Ver guía de alternativas a {html.escape(platform["name"])} ›</a></p>'
        if manual else "")
    bridge += (
        '<p class="alt-note"><a href="/plataformas/con-vacantes-hoy/'
        '?utm_source=plataforma&amp;utm_medium=alternativas'
        f'&amp;utm_campaign={html.escape(pid, quote=True)}">'
        'Ver todas las plataformas con vacantes hoy ›</a></p>')
    return (
        '<section class="section alt-block" aria-label="'
        f'{html.escape(title, quote=True)}"><div class="container">'
        f'<h2 class="section-title">{html.escape(title)}</h2>'
        '<p class="section-meta">Con vacantes y referido verificado hoy. '
        'Cada empresa define admisión, tareas y pagos.</p>'
        f'<ul class="alt-rows">{rows}</ul>{bridge}'
        '</div></section>'
    )


CV_STOPWORDS = {
    "para", "con", "una", "uno", "los", "las", "del", "por", "que", "como",
    "desde", "remoto", "remota", "experto", "experta", "expert", "generalist",
    "generalista", "entrenamiento", "training", "evaluador", "evaluadora",
    "rol", "roles", "trabajo", "mexico", "latam", "hora", "usd",
}


def cv_roles_data(open_roles: list, platform_by_id: dict, glossary: list) -> list:
    """Datos del buscador por CV local (/busca-con-tu-cv/, loop 20 dic 2026).

    Solo vacantes abiertas con referido verificado (sesgo declarado en la
    página). Palabras clave declaradas: título + tipo + términos del
    glosario con relación declarada (related_roles). El texto del CV nunca
    sale del navegador; aquí solo viaja el catálogo público. Sin % de
    encaje: coincidencia léxica no es elegibilidad (Gemini Helio Alto)."""
    terms_by_role: dict[str, list[str]] = defaultdict(list)
    for term in glossary or []:
        for rid in term.get("related_roles") or []:
            terms_by_role[rid].append(term.get("term") or "")
            terms_by_role[rid].append(term.get("term_es") or "")
    out = []
    for role in open_roles:
        if not has_referral(role, platform_by_id.get(role["platform_id"])):
            continue
        text = " ".join([role.get("title") or "", role.get("type") or "",
                         *terms_by_role.get(role["id"], [])])
        norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
        keywords = sorted({
            t for t in re.findall(r"[a-z0-9][a-z0-9+#.-]{2,}", norm)
            if t not in CV_STOPWORDS
        })
        out.append({
            "title": role["title"],
            "platform": role.get("platform") or "",
            "pay": role_pay_label(role),
            "payTop": parse_pay_top(role.get("pay")) or 0,
            "type": role.get("type") or "",
            "verified": role.get("last_verified") or role.get("first_seen") or "",
            "href": f"/empleos/{role['id']}/?utm_source=busca-cv&utm_medium=cv-local",
            "keywords": keywords,
        })
    return out


def pulso_rows_html(rows: list) -> str:
    if not rows:
        return '<p class="section-meta">Sin datos esta semana.</p>'
    top = max(n for _label, _href, n in rows) or 1
    items = "".join(
        f'<li><a href="{html.escape(href, quote=True)}?utm_source=pulso&utm_medium=fila">'
        f"<span>{html.escape(label)}</span>"
        f'<span class="pulso-bar" aria-hidden="true"><i style="width:{round(n / top * 100)}%"></i></span>'
        f'<span class="pulso-n">{n}</span></a></li>'
        for label, href, n in rows
    )
    return f'<ul class="pulso-rows">{items}</ul>'


def pulso_csv(roles: list, domain: str) -> str:
    """CSV CC BY del pulso: cada fila enlaza a la ficha (con referido)."""
    import io
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["licencia", "titulo", "plataforma", "paga_publicada",
                     "dificultad", "ubicacion", "primera_vez_vista",
                     "ultima_verificacion", "ficha_url"])
    for r in sorted(roles, key=lambda r: (r["platform"], r["title"])):
        writer.writerow([
            "CC BY 4.0", r["title"], r["platform"], role_pay_label(r),
            r.get("difficulty") or "", r.get("location") or "",
            r.get("first_seen") or "", r.get("last_verified") or "",
            f"https://{domain}/empleos/{r['id']}/?utm_source=pulso&utm_medium=csv",
        ])
    return buf.getvalue()


def guide_roles_html(post, open_roles, platform_by_id, lang="es"):
    """Prioriza las fichas citadas en la guía y luego su plataforma."""
    mentioned_ids = set(re.findall(
        r'href="/(?:empleos|en/jobs)/([a-z0-9-]+)(?=[/?#"])',
        post.get("body_html", ""),
    ))
    mexico_guide = "mexico" in post["slug"].split("-")
    cands = [
        role for role in open_roles
        if has_referral(role, platform_by_id.get(role["platform_id"]))
        and (lang != "en" or is_en_ready_role(role))
        and (not mexico_guide or role.get("mexico_eligible") is True)
    ]
    if not cands:
        return ""
    platform_id = post.get("platform")
    cands.sort(key=lambda role: (
        role["id"] in mentioned_ids,
        role["platform_id"] == platform_id,
        parse_pay_top(role.get("pay")) or 0,
    ), reverse=True)
    utm = f"utm_source=trabajaia&utm_medium=internal_guide&utm_campaign=guia_{post['slug']}"
    items = ""
    for r in cands[:3]:
        href = (f"/en/jobs/{r['id']}/?{utm}" if lang == "en" else f"/empleos/{r['id']}/?{utm}")
        pay = role_pay_label(r, lang) or ("pay not published" if lang == "en" else "paga no publicada")
        items += (f'<li><a href="{html.escape(href, quote=True)}">{html.escape(r["title"])}</a>'
                  f" — {html.escape(r['platform'])} · {html.escape(str(pay))}</li>")
    if lang == "en":
        return ('<section class="guide-roles" aria-labelledby="guide-roles-title">'
                '<h2 id="guide-roles-title">Open jobs with referral links</h2>'
                f"<ul>{items}</ul>"
                '<p>Not sure what you would earn? <a href="/en/calculator/?' + utm + '">'
                "Calculate your net income</a> before applying.</p></section>")
    return ('<section class="guide-roles" aria-labelledby="guide-roles-title">'
            '<h2 id="guide-roles-title">Vacantes abiertas con referido</h2>'
            f"<ul>{items}</ul>"
            '<p>¿No sabes cuánto ganarías? <a href="/calculadora/?' + utm + '">'
            "Calcula tu ingreso neto</a> antes de postularte.</p></section>")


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
    if _is_referral_url(role.get("referral_url")):
        return role["referral_url"]
    if platform and _is_referral_url(platform.get("referral_url")):
        return platform["referral_url"]
    if role.get("url") and not _is_aggregator_url(role["url"]):
        return role["url"]
    if platform and platform.get("apply_url"):
        return platform["apply_url"]
    if platform and platform.get("referral_url") and not _is_aggregator_url(platform["referral_url"]):
        return platform["referral_url"]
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


def mxn_rate() -> float | None:
    """Tasa USD→MXN del día (data/rates.json), cacheada.

    Es la ÚNICA fuente de la tasa para los equivalentes en MXN: nunca se
    escribe una tasa a mano en el JSON ni en el código (ítem 1, 5 dic 2026).
    """
    global _MXN_RATE_CACHE, _MXN_RATE_LOADED
    if _MXN_RATE_LOADED:
        return _MXN_RATE_CACHE
    _MXN_RATE_LOADED = True
    try:
        data = load_json(DATA_DIR / "rates.json")
        _MXN_RATE_CACHE = float(data["rates"]["MXN"])
    except Exception:
        _MXN_RATE_CACHE = None
    return _MXN_RATE_CACHE


_MXN_RATE_CACHE: float | None = None
_MXN_RATE_LOADED = False


def role_pay_display(pay: str | None, lang: str = "es", *, role: dict[str, Any] | None = None) -> tuple[str, str, bool, float | None, float | None]:
    """Texto de paga por hora de una tarjeta o ficha (ítem 1, 5 dic 2026).

    Rango completo si la plataforma publica mínimo y máximo, tarifa única
    si es un solo valor, "Paga no publicada" si no hay dato. Nunca "Hasta"
    delante de un rango o de una tarifa única, y nunca un mensual: la
    tarifa por hora es el único dato de paga que se muestra como hecho.
    El equivalente en MXN se calcula con la tasa del día y solo para el
    tope; sin tasa no se muestra. Devuelve
    (pay_display, pay_class, has_pay, pay_low, pay_top).
    """
    low = parse_pay_low(pay)
    top = parse_pay_top(pay)
    has_pay = bool(pay)
    if role and role.get("first_week_sprint_pay_usd") is not None:
        return role_pay_label(role, lang), "role-pay role-pay--known", True, low, top
    if has_pay and top is None:
        # Paga publicada pero no por hora (p. ej. por tarea): se muestra
        # el texto tal cual, sin inventar un rango por hora.
        if lang == "en":
            return str(pay_to_en(pay)), "role-pay role-pay--known", True, None, None
        return str(pay), "role-pay role-pay--known", True, None, None
    mxn_suffix = ""
    if top is not None:
        rate = mxn_rate()
        if rate:
            mxn = format_currency(int(round(top * rate)))
            mxn_suffix = (
                f" (up to ≈ {mxn} MXN/hr)" if lang == "en"
                else f" (hasta ≈ {mxn} MXN/hora)"
            )
    if lang == "en":
        if not has_pay:
            return "Pay not published", "role-pay role-pay--unknown", False, None, None
        unit = "USD/hr"
        if low is not None and low != top:
            display = f"{format_currency(low)}–{format_currency(top)} {unit}"
        else:
            display = f"{format_currency(top)} {unit}"
        return display + mxn_suffix, "role-pay role-pay--known", True, low, top
    if not has_pay:
        return "Paga no publicada", "role-pay role-pay--unknown", False, None, None
    unit = "USD/hora"
    if low is not None and low != top:
        display = f"{format_currency(low)}–{format_currency(top)} {unit}"
    else:
        display = f"{format_currency(top)} {unit}"
    return display + mxn_suffix, "role-pay role-pay--known", True, low, top


def role_hours_note_html(role: dict[str, Any], lang: str = "es") -> str:
    """Nota honesta de horas de un rol (ítem 1, 5 dic 2026).

    Estándar para roles sin horas publicadas; para los roles con horas
    publicadas se cita el dato sin convertirlo en mensual ni en garantía.
    Sin paga publicada, la nota lo dice y pide preguntar la tarifa.
    """
    schedule = role_schedule_label(role, lang)
    if lang == "en":
        if not role.get("pay"):
            note = ("The platform does not publish the pay for this role. "
                    "Ask about the pay before accepting; hours are not guaranteed.")
        elif schedule:
            note = (f"The platform lists {schedule} for this role; "
                    "this is not a guarantee of hours or a fixed salary.")
        else:
            note = "No fixed salary: pay is per hour worked and hours are not guaranteed."
    elif not role.get("pay"):
        note = ("La plataforma no publica la tarifa para este rol. "
                "Pregunta la tarifa antes de aceptar; las horas no están garantizadas.")
    elif schedule:
        note = (f"La plataforma indica {schedule} para este rol; "
                "no es una garantía de horas ni de sueldo fijo.")
    else:
        note = "Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas."
    return f'<p class="role-hours-note">{html.escape(note)}</p>'


def role_verified_html(role: dict[str, Any], lang: str = "es") -> str:
    """Fecha de verificación propia del rol (ítem 1, 5 dic 2026).

    Cada tarjeta muestra su propia fecha (last_verified, o first_seen si
    no hay): nunca se usa "Verificado hoy" como fecha de un rol.
    """
    verified = role.get("last_verified") or role.get("first_seen")
    if not verified:
        return ""
    if lang == "en":
        return (
            f'<p class="role-verified"><time datetime="{html.escape(verified, quote=True)}">'
            f"Verified on {html.escape(format_date_en(verified))}</time></p>"
        )
    return (
        f'<p class="role-verified"><time datetime="{html.escape(verified, quote=True)}">'
        f"Verificado el {html.escape(format_date_es(verified))}</time></p>"
    )


def como_verificamos_link_html(lang: str = "es") -> str:
    """Enlace a /como-verificamos/ desde tarjetas y fichas (ítem 1)."""
    if lang == "en":
        return (
            '<p class="como-verificamos-link"><a href="/como-verificamos/">'
            "How do we verify this pay? →</a></p>"
        )
    return (
        '<p class="como-verificamos-link"><a href="/como-verificamos/">'
        "¿Cómo verificamos esta tarifa? →</a></p>"
    )


# --- Implementación #4: legitimidad (/es-legitima/) ---
# Auditoría verificable de las 22 plataformas (5 dic 2026). La puntuación
# se recalcula desde cero en cada build: nunca se confía en los valores
# precalculados del JSON. Todas las puntuaciones son provisionales
# (cobertura 0.55, 0.30 en Begun) hasta auditar entidad legal, reseñas
# externas e historial de pagos en LATAM.
PESOS_LEGITIMIDAD = {
    "transparencia_pagos": 30,
    "elegibilidad_latam": 25,
    "entidad_corporativa": 20,
    "reputacion_externa_auditada": 15,
    "historial_cumplimiento_pagos_latam": 10,
}
UMBRAL_COBERTURA_MINIMA = 0.50
UMBRALES_VEREDICTO = {"verificada": 90.0, "senales_solidas": 75.0, "senales_mixtas": 45.0}
LEGITIMACY_JSON = DATA_DIR / "legitimacy.json"


def _half_up_1_decimal(valor: float) -> float:
    return float(Decimal(str(valor)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def compute_legitimacy_score(entrada: dict[str, Any]) -> dict[str, Any]:
    """Recalcula la puntuación desde cero; nunca confía en el JSON."""
    desglose = entrada["desglose_componentes"]
    s_verif, w_verif = 0.0, 0
    for componente, peso in PESOS_LEGITIMIDAD.items():
        p = desglose[componente]["puntuacion_componente"]
        if p is not None:
            s_verif += (p / 100.0) * peso
            w_verif += peso
    altas = sum(1 for a in entrada.get("senales_alerta", []) if a.get("severidad") == "alta")
    cobertura = w_verif / 100.0
    normalizada = _half_up_1_decimal(s_verif / w_verif * 100) if w_verif else 0.0
    provisional = w_verif < 100
    if cobertura < UMBRAL_COBERTURA_MINIMA:
        nivel = "datos_insuficientes"
    elif altas >= 1:
        nivel = "precaucion"
    elif provisional:
        nivel = (
            "senales_solidas"
            if normalizada >= UMBRALES_VEREDICTO["senales_solidas"]
            else "senales_mixtas"
            if normalizada >= UMBRALES_VEREDICTO["senales_mixtas"]
            else "datos_insuficientes"
        )
    else:
        nivel = (
            "verificada"
            if normalizada >= UMBRALES_VEREDICTO["verificada"]
            else "senales_solidas"
            if normalizada >= UMBRALES_VEREDICTO["senales_solidas"]
            else "senales_mixtas"
            if normalizada >= UMBRALES_VEREDICTO["senales_mixtas"]
            else "precaucion"
        )
    return {
        "valor_normalizado": normalizada,
        "valor_conservador_sin_normalizar": round(s_verif, 2),
        "puntos_verificados": round(s_verif, 2),
        "puntos_maximos_verificables": float(w_verif),
        "cobertura_peso": round(cobertura, 2),
        "provisional": provisional,
        "nivel": nivel,
    }


def validate_dated_sources(node: Any, path: str = "root") -> None:
    """Falla el build si una fuente/url_fuente no nula no tiene fecha explícita."""
    if isinstance(node, dict):
        fuente = node.get("fuente") or node.get("url_fuente")
        fecha = node.get("fecha") or node.get("fecha_verificacion") or node.get("fecha_consulta")
        if fuente is not None and not fecha:
            raise ValueError(f"Fuente sin fecha en {path}: {fuente}")
        for k, v in node.items():
            validate_dated_sources(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            validate_dated_sources(v, f"{path}[{i}]")


def load_and_validate_legitimacy(
    legitimacy_path: Path, platforms: list[dict[str, Any]]
) -> dict[str, Any]:
    """Carga data/legitimacy.json y valida que sea coherente con platforms.json.

    `platforms` es la lista de data/platforms.json (clave `id`, con
    `website` canónico). El sitio oficial de cada entrada debe coincidir
    con el `website` del catálogo; una puntuación o un veredicto que no
    recalcule hace fallar el build.
    """
    data = json.loads(Path(legitimacy_path).read_text(encoding="utf-8"))
    validate_dated_sources(data)
    websites = {p["id"]: p.get("website") for p in platforms}
    slugs_esperados = set(websites)
    slugs_json = [p["slug"] for p in data["plataformas"]]
    if len(slugs_json) != len(set(slugs_json)):
        raise ValueError("Slugs duplicados en data/legitimacy.json")
    if set(slugs_json) != slugs_esperados:
        raise ValueError(
            "legitimacy.json no coincide 1:1 con platforms.json. "
            f"Faltan: {slugs_esperados - set(slugs_json)}; "
            f"sobran: {set(slugs_json) - slugs_esperados}"
        )
    if data["metadata"]["total_plataformas"] != len(data["plataformas"]):
        raise ValueError("metadata.total_plataformas no coincide con las entradas")
    for entrada in data["plataformas"]:
        sitio = entrada["enlaces"].get("sitio_oficial")
        if sitio is not None and sitio != websites.get(entrada["slug"]):
            raise ValueError(
                f"Sitio oficial incoherente en {entrada['slug']}: {sitio} "
                f"vs {websites.get(entrada['slug'])}"
            )
        rec = compute_legitimacy_score(entrada)
        guardado = entrada["puntuacion"]
        for clave in ("valor_normalizado", "puntos_verificados", "cobertura_peso"):
            if abs(rec[clave] - guardado[clave]) > 0.01:
                raise ValueError(
                    f"Puntuación manipulada o desactualizada en {entrada['slug']}: "
                    f"{clave} guardado={guardado[clave]} recalculado={rec[clave]}"
                )
        if rec["nivel"] != entrada["veredicto"]["nivel"]:
            raise ValueError(
                f"Veredicto incoherente en {entrada['slug']}: "
                f"{entrada['veredicto']['nivel']} vs recalculado {rec['nivel']}"
            )
        if rec["provisional"] != entrada["veredicto"]["provisional"]:
            raise ValueError(f"Provisionalidad incoherente en {entrada['slug']}")
    return data


def rank_legitimacy_platforms(plataformas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ranking #1–#22. La compuerta de cobertura va primero; empates por nombre ascendente."""
    def clave(p: dict[str, Any]) -> tuple[Any, ...]:
        punt = p["puntuacion"]
        return (
            0 if punt["cobertura_peso"] >= UMBRAL_COBERTURA_MINIMA else 1,
            -punt["valor_normalizado"],
            -punt["cobertura_peso"],
            p["nombre"].lower(),
        )
    return sorted(plataformas, key=clave)


def render_legitimacy_badge(plat_legit: dict[str, Any], variant: str = "ficha") -> str:
    ver, punt = plat_legit["veredicto"], plat_legit["puntuacion"]
    prov = ' <span class="badge-provisional">Provisional</span>' if ver["provisional"] else ""
    return (
        f'<aside class="legitimacy-badge legitimacy-{ver["nivel"]}" data-variant="{variant}">'
        f"<strong>{ver['etiqueta']}</strong>{prov} — {punt['valor_normalizado']:.1f} / 100 "
        f"(suelo conservador: {punt['valor_conservador_sin_normalizar']:.2f} / 100; "
        f"cobertura verificada: {int(punt['cobertura_peso'] * 100)}%) — "
        f"Revisado: {plat_legit['fecha_ultima_revision']}. "
        f"<a href=\"/es-legitima/#{plat_legit['slug']}\">Ver auditoría completa</a> · "
        f"<a href=\"/plataformas/{plat_legit['slug']}/es-legitima/\">Análisis individual</a></aside>"
    )


_LEGITIMACY_COMPONENTES = (
    ("Transparencia de pagos", 30, "transparencia_pagos"),
    ("Elegibilidad LATAM", 25, "elegibilidad_latam"),
    ("Entidad corporativa", 20, "entidad_corporativa"),
    ("Reputación externa", 15, "reputacion_externa_auditada"),
    ("Historial de pagos LATAM", 10, "historial_cumplimiento_pagos_latam"),
)


def _safe_jsonld_block(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return f'<script type="application/ld+json">{raw}</script>'


def build_platform_es_legitima_page(
    platform: dict[str, Any],
    plat_legit: dict[str, Any],
    p_roles: list[dict[str, Any]],
    domain: str,
) -> tuple[str, str, str]:
    """Genera /plataformas/<slug>/es-legitima/ desde platforms.json, legitimacy.json y roles.json."""
    pid = platform["id"]
    name = platform["name"]
    ver, punt = plat_legit["veredicto"], plat_legit["puntuacion"]
    mp, el = plat_legit["metodo_pago_latam"], plat_legit["elegibilidad_mexico"]
    proc = ", ".join(mp["procesadores"]) if mp["procesadores"] else "No publicado (pendiente de verificación)"
    freq = mp["frecuencia"] or "No publicado (pendiente de verificación)"
    pay_day = mp["dia_pago"] or "No publicado (pendiente de verificación)"
    website = platform.get("website") or plat_legit["enlaces"].get("sitio_oficial") or ""
    official_html = (
        f'<a href="{html.escape(website, quote=True)}" target="_blank" rel="noopener">{html.escape(website)}</a>'
        if website
        else "Pendiente de verificación"
    )
    comp_rows = "\n".join(
        f"<tr><td>{html.escape(label)}</td><td>{peso}%</td><td>"
        + (
            f"{c['puntuacion_componente']:.1f} / 100"
            if c["puntuacion_componente"] is not None
            else "Pendiente de verificación"
        )
        + "</td></tr>"
        for label, peso, key in _LEGITIMACY_COMPONENTES
        for c in [plat_legit["desglose_componentes"][key]]
    )
    conf_items = "\n".join(
        f"<li>{html.escape(s['descripcion'])} <small>(Fuente: {html.escape(s['fuente'])}, {s['fecha']})</small></li>"
        for s in plat_legit.get("senales_confianza", [])
    ) or "<li>Sin señales adicionales documentadas.</li>"
    alert_items = "\n".join(
        f"<li><strong>[{html.escape(a['severidad'])}]</strong> {html.escape(a['descripcion'])} "
        f"<small>(Fuente: {html.escape(a['fuente'])}, {a['fecha']})</small></li>"
        for a in plat_legit.get("senales_alerta", [])
    ) or "<li>Sin alertas registradas en este corte.</li>"

    if p_roles:
        role_lis = "\n".join(
            f'<li><a href="/empleos/{html.escape(r["id"], quote=True)}/"><strong>{html.escape(r["title"])}</strong></a>'
            f" — {html.escape(role_pay_label(r) or r.get('pay_note') or 'Paga no publicada')}</li>"
            for r in p_roles[:12]
        )
        roles_block = f"<h2>Vacantes abiertas verificadas hoy ({len(p_roles)})</h2><ul>{role_lis}</ul>"
    else:
        roles_block = (
            "<h2>Vacantes abiertas hoy</h2>"
            "<p>No hay vacantes individuales abiertas en este corte para México; "
            f'revisa su <a href="/plataformas/{html.escape(pid, quote=True)}">ficha de plataforma</a> o bolsa oficial.</p>'
        )

    canonical_url = f"https://{domain}/plataformas/{pid}/es-legitima/"
    faq_q1 = f"¿{name} es legítima y paga en México?"
    faq_a1 = (
        f"Veredicto actual: {ver['etiqueta']} ({punt['valor_normalizado']:.1f}/100 sobre cobertura verificada "
        f"del {int(punt['cobertura_peso'] * 100)}%). {ver['resumen']}"
    )
    faq_q2 = f"¿Cómo verificar el dominio oficial de {name}?"
    faq_a2 = (
        f"El dominio oficial registrado en TrabajaIA es {website or 'el indicado en la ficha oficial'}. "
        "Nunca pagues depósitos ni envíes criptomonedas o tarjetas de regalo para liberar tareas."
    )
    jsonld = "\n".join(
        [
            _safe_jsonld_block(
                {
                    "@context": "https://schema.org",
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"https://{domain}/"},
                        {"@type": "ListItem", "position": 2, "name": "¿Es legítima?", "item": f"https://{domain}/es-legitima/"},
                        {"@type": "ListItem", "position": 3, "name": name, "item": canonical_url},
                    ],
                }
            ),
            _safe_jsonld_block(
                {
                    "@context": "https://schema.org",
                    "@type": "FAQPage",
                    "mainEntity": [
                        {"@type": "Question", "name": faq_q1, "acceptedAnswer": {"@type": "Answer", "text": faq_a1}},
                        {"@type": "Question", "name": faq_q2, "acceptedAnswer": {"@type": "Answer", "text": faq_a2}},
                    ],
                }
            ),
        ]
    )

    body_html = f"""{jsonld}
<article class="post">
  <header class="post-header">
    <nav class="breadcrumb" aria-label="Ruta de navegación">
      <a href="/">Inicio</a>
      <span aria-hidden="true">/</span>
      <a href="/es-legitima/">¿Es legítima?</a>
      <span aria-hidden="true">/</span>
      <span aria-current="page">{html.escape(name)}</span>
    </nav>
    <h1 class="post-title">¿{html.escape(name)} es legítima y paga desde México? Auditoría verificable</h1>
    <p class="post-meta">Última revisión: <time datetime="{html.escape(plat_legit['fecha_ultima_revision'])}">{html.escape(plat_legit['fecha_ultima_revision'])}</time> · Veredicto: <strong>{html.escape(ver['etiqueta'])}</strong></p>
  </header>
  <div class="post-content">
    <p><strong>Resumen:</strong> {html.escape(ver['resumen'])} ({punt['valor_normalizado']:.1f} / 100; suelo conservador {punt['valor_conservador_sin_normalizar']:.2f} / 100 con {int(punt['cobertura_peso'] * 100)}% de cobertura verificada).</p>
    <p><strong>Dominio oficial verificado:</strong> {official_html} · <a href="/plataformas/{html.escape(pid, quote=True)}">Ver ficha completa de {html.escape(name)}</a> · <a href="/estafas/">Guía anti-estafas</a></p>
    <h2>Pagos y elegibilidad en México</h2>
    <ul>
      <li><strong>Elegibilidad México:</strong> {'Confirmada' if el['elegible'] else 'Sin confirmar'}</li>
      <li><strong>Procesadores:</strong> {html.escape(proc)}</li>
      <li><strong>Frecuencia y día de pago:</strong> {html.escape(freq)} · {html.escape(pay_day)}</li>
      <li><strong>Rango declarado:</strong> {html.escape(platform_range_label(platform, p_roles))}</li>
    </ul>
    <h2>Desglose de puntuación</h2>
    <div class="table-scroll">
    <table class="data-table">
      <thead><tr><th>Dimensión</th><th>Peso</th><th>Puntuación</th></tr></thead>
      <tbody>{comp_rows}</tbody>
    </table>
    </div>
    <h2>Señales de confianza documentadas</h2>
    <ul>{conf_items}</ul>
    <h2>Señales de alerta y cautela</h2>
    <ul>{alert_items}</ul>
    {roles_block}
    <p><a href="/es-legitima/#{html.escape(pid, quote=True)}">Ver comparación completa frente a otras plataformas</a></p>
  </div>
</article>"""
    page_title = f"¿{name} es legítima y paga en México? Auditoría — TrabajaIA"
    ver_label = ver["etiqueta"].replace(" (Provisional)", "")
    meta_desc = (
        f"¿{name} es legítima en México? {ver_label} ({punt['valor_normalizado']:.1f}/100), "
        f"pagos ({proc}) y dominio oficial."
    )
    if len(meta_desc) > 158:
        meta_desc = (
            f"Auditoría de {name} para México: {ver_label} ({punt['valor_normalizado']:.1f}/100) "
            "y dominio oficial verificado."
        )[:158].rstrip()
    return body_html, page_title, meta_desc


def build_estafas_page(
    platforms: list[dict[str, Any]],
    legit_by_slug: dict[str, dict[str, Any]],
    domain: str,
    roles: list[dict[str, Any]] | None = None,
) -> tuple[str, str, str]:
    """Genera /estafas/index.html dinámicamente con la tabla de dominios oficiales verificados."""
    rows = []
    for p in platforms:
        pid = p["id"]
        website = p.get("website") or p.get("apply_url") or ""
        leg = legit_by_slug.get(pid)
        verdict = leg["veredicto"]["etiqueta"] if leg else "Sin auditar"
        mx = "Sí" if p.get("mexico_eligible") is True else "Sin confirmar"
        rows.append(
            f"<tr><td data-label=\"Plataforma\"><a href=\"/plataformas/{html.escape(pid, quote=True)}/es-legitima/\">{html.escape(p['name'])}</a></td>"
            f"<td data-label=\"Dominio oficial\"><code>{html.escape(website)}</code></td>"
            f"<td data-label=\"México\">{mx}</td>"
            f"<td data-label=\"Veredicto\">{html.escape(verdict)}</td></tr>"
        )
    # Puente anti-estafa -> vacantes reales (loop 20 dic ronda 19:12):
    # quien llega asustado por una oferta falsa ve 3 alternativas abiertas
    # elegibles desde Mexico, con tarifa publicada y referido verificado,
    # enlazadas a la ficha interna (nunca al referido directo). Conteo y
    # seleccion salen del mismo corte diario; sin candidatas, no hay bloque.
    _plat_by_id = {p["id"]: p for p in platforms}
    _cand = [
        r for r in (roles or [])
        if r.get("status") == "open" and r.get("mexico_eligible") is True
        and r.get("pay") and has_referral(r, _plat_by_id.get(r.get("platform_id")))
    ]
    def _pay_lo(r: dict[str, Any]) -> float:
        m = NUMBER_RE.search(str(r.get("pay") or ""))
        return float(m.group().replace(",", "")) if m else 0.0
    _cand.sort(key=lambda r: (_pay_lo(r), str(r.get("last_verified") or "")), reverse=True)
    _picks, _seen = [], set()
    for r in _cand:
        if _pay_lo(r) > 60 or r.get("platform_id") in _seen:
            continue
        _seen.add(r.get("platform_id")); _picks.append(r)
        if len(_picks) == 3:
            break
    alternativas_html = ""
    if len(_picks) == 3:
        _items = "".join(
            f'<li><a href="/empleos/{html.escape(r["id"], quote=True)}/?utm_source=estafas&utm_medium=puente">'
            f'<b>{html.escape(r["title"])}</b>'
            f'<span>{html.escape(r["platform"])} · {html.escape(role_pay_label(r))} publicada</span></a></li>'
            for r in _picks
        )
        alternativas_html = (
            f'<h2>Alternativas reales hoy · {len(_cand)} abiertas desde México</h2>'
            '<p>Vacantes abiertas elegibles desde México con enlace de referido verificado en TrabajaIA. '
            f'Tres ejemplos con tarifa publicada (revisadas al {max(str(r.get("last_verified") or "") for r in _picks)}):</p>'
            f'<ul class="estafas-alt">{_items}</ul>'
            '<p class="section-meta">Tarifa publicada por la plataforma: no garantiza elegibilidad, horas ni pago. '
            'Postular nunca cuesta; si te piden dinero, es la señal de arriba. '
            '<a href="/descubre/?utm_source=estafas&utm_medium=puente">Ver más vacantes verificadas</a></p>'
        )
    jsonld = "\n".join(
        [
            _safe_jsonld_block(
                {
                    "@context": "https://schema.org",
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"https://{domain}/"},
                        {"@type": "ListItem", "position": 2, "name": "Guía anti-estafas", "item": f"https://{domain}/estafas/"},
                    ],
                }
            ),
            _safe_jsonld_block(
                {
                    "@context": "https://schema.org",
                    "@type": "FAQPage",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": "¿Una plataforma legítima de entrenamiento de IA cobra por registrarse o liberar pagos?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "No. Ninguna plataforma legítima pide depósitos, transferencias SPEI, criptomonedas ni tarjetas de regalo para postular, capacitarte o liberar ganancias.",
                            },
                        },
                        {
                            "@type": "Question",
                            "name": "¿Cómo evitar dominios falsos o clones al postular?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "Compara el dominio exacto contra el directorio verificado de las plataformas activas en TrabajaIA antes de subir tu identificación o datos fiscales.",
                            },
                        },
                    ],
                }
            ),
        ]
    )
    body_html = f"""{jsonld}
<article class="post">
  <header class="post-header">
    <nav class="breadcrumb" aria-label="Ruta de navegación">
      <a href="/">Inicio</a>
      <span aria-hidden="true">/</span>
      <span aria-current="page">Guía anti-estafas</span>
    </nav>
    <h1 class="post-title">Guía anti-estafas: cómo detectar ofertas falsas de entrenamiento de IA en México y LATAM</h1>
  </header>
  <div class="post-content">
    <p><strong>Regla de oro:</strong> nunca pagues un peso ni envíes criptomonedas, recargas o tarjetas de regalo para desbloquear tareas o cobrar.</p>
    <h2>5 señales inmediatas de fraude</h2>
    <ul>
      <li><strong>Tareas prepagadas:</strong> te piden depositar un monto pequeño que «luego devuelven con comisión». Es estafa directa.</li>
      <li><strong>Reclutamiento no solicitado por WhatsApp o Telegram:</strong> supuestos reclutadores prometiendo ingresos diarios garantizados sin evaluación ni contrato formal.</li>
      <li><strong>Dominios clonados (typosquatting):</strong> URLs que añaden guiones o palabras extra imitando marcas como Mercor, Outlier o Alignerr.</li>
      <li><strong>Promesas de salario fijo garantizado sin evaluación:</strong> el trabajo real paga por hora trabajada o tarea aprobada tras pasar un assessment técnico.</li>
      <li><strong>Solicitud anticipada de selfie + INE fuera de verificación formal:</strong> solo completa KYC en portales legítimos oficiales (Stripe, Persona, Onfido) dentro del dominio oficial.</li>
    </ul>
    <p>¿Te llegó un enlace o correo dudoso? <a href="/verificar-dominio/">Compáralo en tu navegador contra el directorio de dominios</a> o pega el mensaje completo en el <a href="/detector-estafas/">detector de señales</a>, sin enviarlo a ningún servidor.</p>
    {alternativas_html}
    <h2>Directorio de dominios oficiales verificados ({len(platforms)} plataformas)</h2>
    <div class="table-scroll">
    <table class="data-table estafas-table">
      <thead><tr><th>Plataforma (auditoría)</th><th>Dominio oficial</th><th>México</th><th>Veredicto</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
    </div>
    <h2>Qué hacer si ya compartiste datos o dinero</h2>
    <ul>
      <li>Bloquea de inmediato tu historial crediticio en Buró de Crédito y Círculo de Crédito si compartiste identificaciones oficiales.</li>
      <li>Cambia contraseñas en cuentas donde hayas reutilizado el mismo correo o clave y activa 2FA.</li>
      <li>Reporta el dominio falso y conserva capturas, comprobantes SPEI y conversaciones. Consulta también el <a href="/es-legitima/">ranking completo en ¿Es legítima?</a>.</li>
    </ul>
  </div>
</article>"""
    return (
        body_html,
        "Cómo detectar estafas de entrenamiento de IA en México y LATAM — TrabajaIA",
        f"Señales reales de estafa y directorio verificado de dominios oficiales de las {len(platforms)} plataformas de entrenamiento de IA.",
    )


def build_publicar_vacante_page(
    site: dict[str, Any],
    sources_path: Path,
    domain: str,
) -> tuple[str, str, str]:
    """Genera /publicar-vacante/index.html desde site.json y data/sources.json."""
    contact_email = str(site.get("contact_email") or "hola@trabajaia.com")
    sources: list[dict[str, Any]] = []
    if sources_path.is_file():
        try:
            loaded = json.loads(sources_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                sources = loaded
        except json.JSONDecodeError:
            sources = []
    active_sources = sum(1 for s in sources if isinstance(s, dict) and s.get("enabled"))
    jsonld = _safe_jsonld_block(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"https://{domain}/"},
                {"@type": "ListItem", "position": 2, "name": "Publicar vacante", "item": f"https://{domain}/publicar-vacante/"},
            ],
        }
    )
    body_html = f"""{jsonld}
<article class="post">
  <header class="post-header">
    <nav class="breadcrumb" aria-label="Ruta de navegación">
      <a href="/">Inicio</a>
      <span aria-hidden="true">/</span>
      <span aria-current="page">Publicar vacante</span>
    </nav>
    <h1 class="post-title">Publicar una vacante o conectar un tablero ATS público</h1>
  </header>
  <div class="post-content">
    <p>TrabajaIA indexa únicamente vacantes reales de entrenamiento y evaluación de IA con elegibilidad remota confirmada para México y Latinoamérica.</p>
    <h2>Requisitos obligatorios de publicación</h2>
    <ul>
      <li><strong>Elegibilidad explícita México / LATAM en remoto:</strong> no aceptamos vacantes restringidas a EE. UU., UE o ciudades presenciales.</li>
      <li><strong>Enlace público directo y sin muro de pago:</strong> debe apuntar a la vacante oficial en tu plataforma o ATS público (Greenhouse, Lever o Ashby), sin redirecciones opacas.</li>
      <li><strong>Transparencia de compensación:</strong> si hay tarifa por hora o por tarea, se publica tal como aparece en la oferta; si no se publica, se indica honestamente como no publicada.</li>
      <li><strong>Cero cobros al candidato:</strong> quedan rechazadas de inmediato ofertas con depósitos previos, cuotas de capacitación o esquemas de tareas prepagadas.</li>
    </ul>
    <h2>Integración automática vía ATS público</h2>
    <p>Actualmente monitoreamos <strong>{len(sources)}</strong> fuentes ATS configuradas ({active_sources} activas en recolección diaria). Si publicas en <strong>Greenhouse</strong>, <strong>Lever</strong> o <strong>Ashby</strong> y deseas incluir o verificar tu tablero:</p>
    <p>Escríbenos a <a href="mailto:{html.escape(contact_email, quote=True)}?subject=Solicitar%20inclusi%C3%B3n%20ATS%20TrabajaIA">{html.escape(contact_email)}</a> indicando:</p>
    <ul>
      <li>Nombre de la empresa / plataforma y dominio oficial.</li>
      <li>URL pública del tablero ATS (<code>boards-api.greenhouse.io</code>, <code>api.lever.co</code>, <code>api.ashbyhq.com</code> o página pública de empleos).</li>
      <li>Países elegibles en Latinoamérica, método de pago y autorización explícita de enlaces/referidos.</li>
    </ul>
    <p>Consulta también nuestra <a href="/como-verificamos/">metodología editorial</a> y el <a href="/es-legitima/">índice de legitimidad</a>.</p>
  </div>
</article>"""
    return (
        body_html,
        f"Publicar una vacante de entrenamiento de IA — {site['site_name']}",
        "Requisitos y soporte ATS (Greenhouse, Lever, Ashby) para publicar vacantes reales elegibles desde México y LATAM.",
    )


def build_es_legitima_content(
    legitimacy_data: dict[str, Any], open_roles_count: int
) -> tuple[str, str]:
    """Cuerpo de /es-legitima/ (sin <h1>: lo pone la plantilla) + JSON-LD."""
    ranking = rank_legitimacy_platforms(legitimacy_data["plataformas"])
    meta = legitimacy_data["metadata"]
    tasa = meta["tipo_cambio_referencia"]["tasa"]
    tarjetas, filas = [], []
    for i, p in enumerate(ranking, 1):
        mp, el = p["metodo_pago_latam"], p["elegibilidad_mexico"]
        proc = ", ".join(mp["procesadores"]) if mp["procesadores"] else "No publicado (pendiente de verificación)"
        disc = (
            f"<p class=\"aviso-discrepancia\">⚠️ Discrepancia documental: "
            f"{html.escape(mp['detalle_discrepancia'])}</p>"
            if mp["tiene_discrepancia_documental"]
            else ""
        )
        conf = "".join(
            f"<li>{html.escape(s['descripcion'])} "
            f"<small>Fuente: {html.escape(s['fuente'])}, {s['fecha']}.</small></li>"
            for s in p["senales_confianza"]
        )
        alert = "".join(
            f"<li><strong>[{html.escape(a['severidad'])}]</strong> "
            f"{html.escape(a['descripcion'])} "
            f"<small>Fuente: {html.escape(a['fuente'])}, {a['fecha']}.</small></li>"
            for a in p["senales_alerta"]
        )
        comp = "".join(
            f"<li>{nombre} ({peso}%): "
            + (
                f"{c['puntuacion_componente']:.1f} / 100"
                if c["puntuacion_componente"] is not None
                else "Pendiente de verificación"
            )
            + "</li>"
            for nombre, peso, clave in _LEGITIMACY_COMPONENTES
            for c in [p["desglose_componentes"][clave]]
        )
        sitio = p["enlaces"]["sitio_oficial"]
        sitio_html = (
            f'<a href="{html.escape(sitio, quote=True)}" target="_blank" rel="noopener">Sitio oficial</a>'
            if sitio
            else "Pendiente de verificación"
        )
        tarjetas.append(f"""<article id="{p['slug']}" class="plataforma-auditada">
    <h3>#{i} — {html.escape(p['nombre'])}</h3>
    <p><strong>{html.escape(p['veredicto']['etiqueta'])}</strong> — {p['puntuacion']['valor_normalizado']:.1f} / 100 (suelo conservador: {p['puntuacion']['valor_conservador_sin_normalizar']:.2f} / 100; cobertura verificada: {int(p['puntuacion']['cobertura_peso'] * 100)}%). Sitio oficial: {sitio_html}. <a href="{p['enlaces']['ficha_trabajaia']}">Ficha en TrabajaIA</a> · <a href="/plataformas/{p['slug']}/es-legitima/">Auditoría individual</a></p>
    <ul>{comp}</ul>
    <p><strong>Cobro en México:</strong> {html.escape(proc)} · Frecuencia: {html.escape(mp['frecuencia']) if mp['frecuencia'] else 'No publicado (pendiente de verificación)'} · Día de pago: {html.escape(mp['dia_pago']) if mp['dia_pago'] else 'No publicado (pendiente de verificación)'} · Elegibilidad México: {'Sí' if el['elegible'] else 'Sin confirmar'}. Fuente: {html.escape(mp['fuente'])}, {mp['fecha_verificacion']}.</p>{disc}
    <p><strong>Reseñas externas auditadas:</strong> Trustpilot, Glassdoor, Indeed y Reddit: Pendiente de verificación (sin puntuaciones ni conteos estimados).</p>
    <p><strong>Señales de confianza:</strong></p><ul>{conf}</ul><p><strong>Señales de alerta:</strong></p><ul>{alert}</ul></article>""")
        filas.append(
            f"<tr><td><a href=\"/es-legitima/#{p['slug']}\">{html.escape(p['nombre'])}</a></td>"
            f"<td>{html.escape(proc)}</td>"
            f"<td>{html.escape(mp['frecuencia']) if mp['frecuencia'] else 'No publicado'}</td>"
            f"<td>{html.escape(mp['dia_pago']) if mp['dia_pago'] else 'No publicado'}</td>"
            f"<td>{'Sí — ver detalle' if mp['tiene_discrepancia_documental'] else 'No'}</td>"
            f"<td>{'Sí' if el['elegible'] else 'Sin confirmar'}</td>"
            f"<td>{html.escape(p['veredicto']['etiqueta'])}</td></tr>"
        )
    conteo: dict[str, int] = {}
    etiqueta_nivel: dict[str, str] = {}
    for p in ranking:
        nivel = p["veredicto"]["nivel"]
        conteo[nivel] = conteo.get(nivel, 0) + 1
        etiqueta_nivel[nivel] = p["veredicto"]["etiqueta"]
    orden_resumen = ["senales_solidas", "senales_mixtas", "datos_insuficientes", "precaucion", "verificada"]
    resumen = " · ".join(
        f"{etiqueta_nivel[n]}: {conteo[n]}" for n in orden_resumen if n in conteo
    )
    guia = """<section id="guia-anti-estafas"><h2>Guía anti-estafas: entrenamiento de IA en LATAM</h2>
    <p>Lee también la guía extensa <a href="/guias/como-saber-si-una-plataforma-de-ia-es-confiable">Cómo saber si una plataforma de IA es confiable</a>.</p>
    <h3>Señales de alerta verificables</h3><ul>
    <li><strong>Cobro por postularse o capacitarse:</strong> ninguna plataforma legítima de este ranking cobra por inscribirse, por el examen de ingreso o por «activar» tu cuenta.</li>
    <li><strong>Depósitos, criptomonedas o tarjetas de regalo:</strong> esquemas de «tareas prepagadas» donde debes pagar para que te paguen son estafa.</li>
    <li><strong>Ofertas no solicitadas por WhatsApp, Telegram o SMS:</strong> reclutadores que contactan desde números personales y piden seguir la conversación fuera del dominio oficial.</li>
    <li><strong>Ingreso garantizado o fijo sin evaluación:</strong> ofertas que aseguran un monto diario o mensual sin pruebas, entrevista ni contrato.</li>
    <li><strong>Dominios clonados (typosquatting):</strong> sitios que imitan la marca de plataformas reales (por ejemplo, Outlier o Alignerr) con una letra cambiada. Comprueba el dominio en /es-legitima/ y en la ficha /plataformas/&lt;slug&gt;.</li>
    <li><strong>Petición de credenciales o acceso remoto:</strong> nadie legítimo pide contraseñas de PayPal, Stripe o tu banco, códigos SMS ni instalar software de acceso remoto.</li></ul>
    <h3>Qué hacer ANTES de pagar o compartir documentos</h3><ul>
    <li>Contrasta el dominio raíz: la URL donde inicias sesión debe coincidir exactamente con el sitio oficial enlazado en /es-legitima/ y en la ficha /plataformas/&lt;slug&gt;.</li>
    <li>Cero pagos por adelantado: nunca transfieras dinero ni pagues comisiones externas. Si una plataforma te pide pagar, detente y repórtala.</li>
    <li>Valida el flujo de verificación de identidad (KYC) antes de subir tu INE o pasaporte: las plataformas legítimas lo piden dentro de su plataforma oficial, nunca por chat.</li>
    <li>Revisa los términos de contratista independiente: qué entidad legal firma el acuerdo y qué procesador paga.</li>
    <li>Consulta la lista completa de verificación en <a href="/guias/como-saber-si-una-plataforma-de-ia-es-confiable">Cómo saber si una plataforma de IA es confiable</a>.</li></ul>
    <h3>Qué hacer SI YA pagaste o compartiste datos</h3><ul>
    <li><strong>Si pagaste con tarjeta o transferencia:</strong> llama de inmediato a la línea de atención a fraudes de tu banco para bloquear la tarjeta y levantar el reporte. Si hiciste una transferencia SPEI en México, descarga el Comprobante Electrónico de Pago (CEP) en el portal de Banxico.</li>
    <li><strong>Si compartiste fotos de tu INE, pasaporte o comprobante de domicilio:</strong> activa de inmediato el servicio de Bloqueo o Alertas Buró en Buró de Crédito y Círculo de Crédito, y guarda capturas de la conversación, las URLs y los comprobantes.</li>
    <li><strong>Si entregaste contraseñas o instalaste software:</strong> cambia de inmediato las contraseñas de tu correo principal y de tus procesadores de pago (PayPal, Stripe, Airtm), cierra sesiones y desinstala el software.</li>
    <li>Documenta todo y presenta una denuncia por fraude ante la policía cibernética de tu estado y, en México, ante la Guardia Nacional (088).</li></ul></section>"""
    items = ", ".join(
        f'{{"@type": "ListItem", "position": {i}, "name": "{p["nombre"]}", '
        f'"url": "https://trabajaia.com/es-legitima/#{p["slug"]}"}}'
        for i, p in enumerate(ranking, 1)
    )
    json_ld = (
        '<script type="application/ld+json">{"@context": "https://schema.org", "@graph": ['
        '{"@type": "WebPage", "@id": "https://trabajaia.com/es-legitima/", '
        '"name": "¿Es legítima? Auditoría de plataformas de entrenamiento de IA en México y LATAM (2026)", "inLanguage": "es"}, '
        '{"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Inicio", "item": "https://trabajaia.com/"}, {"@type": "ListItem", "position": 2, "name": "¿Es legítima?", "item": "https://trabajaia.com/es-legitima/"}]}, '
        f'{{"@type": "ItemList", "name": "Ranking de legitimidad de plataformas de IA", "itemListElement": [{items}]}}, '
        '{"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": "¿Una puntuación provisional significa que la plataforma es una estafa?", "acceptedAnswer": {"@type": "Answer", "text": "No. Provisional significa que faltan datos por auditar (entidad legal, reseñas externas e historial de pagos en LATAM) y que la puntuación puede cambiar cuando se verifiquen."}}, {"@type": "Question", "name": "¿Por qué no hay proyecciones de ingreso mensual?", "acceptedAnswer": {"@type": "Answer", "text": "Porque el ingreso depende de las horas y tareas disponibles, que varían. TrabajaIA publica tarifas por hora verificadas, no ingresos mensuales proyectados."}}]}'
        ']}</script>'
    )
    contenido = f"""<p><strong>Última auditoría: 5 de diciembre de 2026.</strong> {len(ranking)} plataformas indexadas · {open_roles_count} roles abiertos hoy (data/roles.json y data/platforms.json) · Tipo de cambio referencial: 1 USD = {tasa} MXN (ExchangeRate-API, 2026-12-05).</p>
    <p class="aviso-provisionalidad">Puntuaciones provisionales (cobertura verificada 55%; Begun 30%). <a href="/como-verificamos/">Cómo verificamos →</a></p>
    <p>Resumen por nivel: {resumen}.</p>
    <section id="ranking"><h2>Ranking de legitimidad</h2>{''.join(tarjetas)}</section>
    <section id="tabla-pagos"><h2>Tabla comparativa de pagos en México y LATAM</h2>
    <div class="table-scroll"><table><thead><tr><th>Plataforma</th><th>Procesador(es)</th><th>Frecuencia</th><th>Día de pago</th><th>Discrepancia / Estado</th><th>Elegibilidad México</th><th>Veredicto</th></tr></thead><tbody>{''.join(filas)}</tbody></table></div>
    <p>Nota: los rangos por hora verificados están en cada ficha /plataformas/&lt;slug&gt; (data/platforms.json); su conversión puntual usa 1 USD = {tasa} MXN (2026-12-05). No se publican proyecciones de ingreso mensual.</p></section>
    <section id="metodologia"><h2>Cómo interpretar las puntuaciones provisionales y los «Pendiente de verificación»</h2>
    <p>La puntuación normalizada excluye del denominador los componentes en null, pero esos componentes bloquean el sello «Verificada». Begun cae en «Datos insuficientes» por tener solo 30% de cobertura (&lt; 50%). TrabajaIA no multiplica tarifas horarias por horas para proyectar ingresos mensuales. Metodología completa: <a href="/como-verificamos/">Cómo verificamos (/como-verificamos/)</a>.</p></section>
    {guia}"""
    return contenido, json_ld


# Bloque ítem 5 (/indice-ia/): funciones adaptadas del entregable de Gemini
# (chat "Índice Pagas IA LATAM", 5 dic 2026). Adaptaciones al repo real:
# - roles.json usa "platform"/"platform_id" (slug) y "pay"; platforms.json
#   es una LISTA de dicts con "id" y "name" -> el grupo se etiqueta con
#   el nombre visible de la plataforma, no con el slug.
# - roles.json NO tiene campos "language"/"area": esas agrupaciones salen
#   vacías y la página lo dice ("Sin desglose verificable") en vez de
#   inventarlas. La mediana de español ($40, n=2) no se puede derivar
#   del modelo de datos actual.
# - La página usa el chrome del sitio (render_page + plantilla
#   indice-ia.html): build_indice_ia_content devuelve (contenido, jsonld)
#   en vez de una página standalone con su propio CSS/header/footer.
# - write_indice_ia_artifacts escribe solo JSON + 2 CSV + llms.txt (4
#   archivos); el HTML lo genera build_site con render_page.
# Se usa la versión CORREGIDA de parse_pay_usd (coma de miles vs decimal).

PAY_UNPUBLISHED_MARKERS = (
    "no publicada",
    "no publicado",
    "a convenir",
    "por definir",
    "confidencial",
    "sin especificar",
    "n/a",
    "tbd",
)

_NUM_TOKEN_RE = r"\d+(?:[.,]\d+)*"

_PAY_RANGE_RE = re.compile(
    rf"^\s*(?:usd\s*)?\$?\s*({_NUM_TOKEN_RE})\s*"
    r"(?:[-–—−]|a|to)\s*"
    rf"(?:usd\s*)?\$?\s*({_NUM_TOKEN_RE})\s*"
    r"(?:usd)?\s*(?:(?:/\s*|por\s+)?(?:hora|hr|h))?\s*$",
    re.IGNORECASE,
)

_PAY_SINGLE_RE = re.compile(
    rf"^\s*(?:usd\s*)?\$?\s*({_NUM_TOKEN_RE})\s*"
    r"(?:usd)?\s*(?:(?:/\s*|por\s+)?(?:hora|hr|h))?\s*$",
    re.IGNORECASE,
)

_THOUSANDS_COMMA_RE = re.compile(r"(?<!\d)(\d{1,3})((?:,\d{3})+)(?!\d)")


def _normalize_text(value: str) -> str:
    """Normaliza espacios y minúsculas sin alterar caracteres numéricos."""
    return " ".join(value.strip().lower().split())


def _normalize_usd_number(raw_num: str) -> float | None:
    """Normaliza un número USD distinguiendo separador de miles vs. coma decimal.

    Regla: una coma precedida de 1 a 3 dígitos y seguida de bloques exactos
    de 3 dígitos es separador de miles y se elimina ('1,200' -> '1200').
    Cualquier otra coma es separador decimal y se reemplaza por punto
    ('85,50' -> '85.50').
    """
    cleaned = raw_num.strip()
    cleaned = _THOUSANDS_COMMA_RE.sub(
        lambda m: m.group(1) + m.group(2).replace(",", ""),
        cleaned,
    )
    cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_pay_usd(pay_text: Any) -> dict[str, float | None] | None:
    """Parsea una cadena de paga en USD/hora y devuelve min, max y punto medio.

    Reglas estrictas: ignora '/hora', '/hr', 'por hora', 'USD' y '$';
    reconoce guion corto (-), en dash (–), em dash (—) y signo menos (−)
    como separadores de rango; distingue coma de miles ('1,200') de coma
    decimal ('85,50'); devuelve None si el texto es None, vacío, dice
    'No publicada'/'No publicado'/'A convenir', no contiene números o
    presenta un formato ambiguo (nunca adivina).
    """
    if pay_text is None or not isinstance(pay_text, str):
        return None

    normalized = _normalize_text(pay_text)
    if not normalized:
        return None

    for marker in PAY_UNPUBLISHED_MARKERS:
        if marker in normalized:
            return None

    range_match = _PAY_RANGE_RE.match(pay_text)
    if range_match:
        low_val = _normalize_usd_number(range_match.group(1))
        high_val = _normalize_usd_number(range_match.group(2))
        if low_val is None or high_val is None:
            return None
        if low_val <= 0 or high_val <= 0 or low_val > high_val:
            return None
        midpoint = round((low_val + high_val) / 2.0, 4)
        return {
            "min_usd": round(low_val, 2),
            "max_usd": round(high_val, 2),
            "midpoint_usd": midpoint,
        }

    single_match = _PAY_SINGLE_RE.match(pay_text)
    if single_match:
        val = _normalize_usd_number(single_match.group(1))
        if val is None or val <= 0:
            return None
        return {
            "min_usd": round(val, 2),
            "max_usd": round(val, 2),
            "midpoint_usd": round(val, 4),
        }

    return None


def compute_median(values: list[float]) -> float | None:
    """Calcula la mediana estadística estándar de una lista de valores numéricos."""
    clean = sorted(float(v) for v in values if v is not None)
    n = len(clean)
    if n == 0:
        return None
    mid = n // 2
    if n % 2 == 1:
        median_val = clean[mid]
    else:
        median_val = (clean[mid - 1] + clean[mid]) / 2.0
    return round(median_val, 2)


def usd_to_mxn(amount_usd: float | None, mxn_rate: float) -> float | None:
    """Convierte USD a MXN redondeando a 2 decimales; None si amount_usd es None."""
    if amount_usd is None:
        return None
    return round(float(amount_usd) * float(mxn_rate), 2)


def load_mxn_rate(rates_path: Path) -> tuple[float, str]:
    """Carga el tipo de cambio MXN por USD y su fecha desde data/rates.json.

    El archivo real es {"base": "USD", "date": "2026-12-05", "rates": {"MXN": ...}}.
    """
    raw = json.loads(rates_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        rate = (
            raw.get("USD_MXN")
            or raw.get("mxn_per_usd")
            or raw.get("MXN")
            or (raw.get("rates", {}) or {}).get("MXN")
        )
        updated_at = str(raw.get("updated_at") or raw.get("fecha") or raw.get("date") or "2026-12-05")
    else:
        raise ValueError("Formato inválido en data/rates.json")
    if rate is None or float(rate) <= 0:
        raise ValueError("Tipo de cambio MXN inválido en data/rates.json")
    return float(rate), updated_at


def _get_field(record: dict[str, Any], *keys: str, default: Any = None) -> Any:
    """Obtiene el primer campo no vacío entre claves equivalentes en español/inglés."""
    for key in keys:
        if key in record and record[key] not in (None, ""):
            return record[key]
    return default


def _aggregate_group_medians(
    parsed_roles: list[dict[str, Any]],
    group_key: str,
    mxn_rate: float,
    all_known_groups: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Agrupa roles por plataforma, idioma o área y calcula n, rango y mediana."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    if all_known_groups:
        for name in all_known_groups:
            grouped.setdefault(name, [])

    for item in parsed_roles:
        label = item.get(group_key)
        if not label:
            continue
        grouped.setdefault(str(label), []).append(item)

    results: list[dict[str, Any]] = []
    for group_name, items in grouped.items():
        paid_midpoints = [
            float(r["punto_medio_usd"])
            for r in items
            if r["punto_medio_usd"] is not None
        ]
        n_listed = len(items)
        n_paid = len(paid_midpoints)
        med_usd = compute_median(paid_midpoints)
        med_mxn = usd_to_mxn(med_usd, mxn_rate)
        range_min = round(min(paid_midpoints), 2) if n_paid > 0 else None
        range_max = round(max(paid_midpoints), 2) if n_paid > 0 else None

        if n_listed > 0 and n_paid == 0:
            estado = "No publicada"
        elif n_paid > 0:
            estado = "Verificada"
        else:
            estado = "Sin vacantes activas"

        results.append(
            {
                "grupo": group_name,
                "roles_listados": n_listed,
                "roles_con_paga_n": n_paid,
                "rango_min_usd": range_min,
                "rango_max_usd": range_max,
                "mediana_usd": med_usd,
                "mediana_mxn": med_mxn,
                "estado": estado,
            }
        )

    results.sort(
        key=lambda row: (
            row["mediana_usd"] is None,
            -(row["mediana_usd"] or 0.0),
            -row["roles_listados"],
            row["grupo"].lower(),
        )
    )
    return results


def build_pay_index_data(
    roles: list[dict[str, Any]],
    platforms: list[dict[str, Any]],
    mxn_rate: float,
    updated_at: str = "2026-12-05",
) -> dict[str, Any]:
    """Construye la estructura completa del Índice de Pagas IA LATAM desde roles y plataformas."""
    platform_name_by_id: dict[str, str] = {}
    platform_names: list[str] = []
    for p in platforms:
        if isinstance(p, str):
            platform_names.append(p)
        elif isinstance(p, dict):
            pname = _get_field(p, "name", "nombre", "plataforma")
            if pname:
                platform_names.append(str(pname))
            if p.get("id") and pname:
                platform_name_by_id[str(p["id"])] = str(pname)

    roles = [role for role in roles if role.get("status") != "closed"]
    parsed_roles: list[dict[str, Any]] = []
    for idx, role in enumerate(roles, start=1):
        platform_slug = str(_get_field(role, "platform_id", "platform", "plataforma", default="Desconocida"))
        platform = platform_name_by_id.get(platform_slug, platform_slug)
        title = str(_get_field(role, "title", "titulo", "role", "rol", default=f"Rol #{idx}"))
        pay_raw = _get_field(role, "pay", "paga", "tarifa", default=None)
        area = _get_field(role, "area", "especialidad", default=None)
        idioma = _get_field(role, "language", "idioma", default=None)

        parsed = parse_pay_usd(pay_raw)
        midpoint_usd = parsed["midpoint_usd"] if parsed else None
        midpoint_mxn = usd_to_mxn(midpoint_usd, mxn_rate)

        parsed_roles.append(
            {
                "indice": idx,
                "plataforma": platform,
                "titulo": title,
                "paga_texto": (role_pay_label(role) if role.get("first_week_sprint_pay_usd") is not None
                               else pay_raw if pay_raw is not None else "No publicada"),
                "min_usd": parsed["min_usd"] if parsed else None,
                "max_usd": parsed["max_usd"] if parsed else None,
                "punto_medio_usd": midpoint_usd,
                "punto_medio_mxn": midpoint_mxn,
                "idioma": idioma,
                "area": area,
                "id": _get_field(role, "id", default=None),
                "con_referido": bool(_get_field(role, "referral_url", default=None)),
                "ultima_verificacion": _get_field(
                    role, "last_verified", "first_seen", default=None),
                "incluido_en_mediana": midpoint_usd is not None,
            }
        )

    by_platform = _aggregate_group_medians(
        parsed_roles,
        group_key="plataforma",
        mxn_rate=mxn_rate,
        all_known_groups=platform_names,
    )
    by_language = _aggregate_group_medians(
        parsed_roles,
        group_key="idioma",
        mxn_rate=mxn_rate,
    )
    by_area = _aggregate_group_medians(
        parsed_roles,
        group_key="area",
        mxn_rate=mxn_rate,
    )

    paid_count = sum(1 for r in parsed_roles if r["incluido_en_mediana"])
    unpaid_count = len(parsed_roles) - paid_count

    return {
        "meta": {
            "proyecto": "TrabajaIA",
            "url": "https://trabajaia.com/indice-ia/",
            "titulo": "Índice de Pagas IA LATAM",
            "fecha_actualizacion": updated_at,
            "licencia": "CC BY 4.0",
            "url_licencia": "https://creativecommons.org/licenses/by/4.0/deed.es",
            "atribucion": "TrabajaIA (https://trabajaia.com/indice-ia/)",
            "moneda_base": "USD",
            "moneda_secundaria": "MXN",
            "tipo_cambio_mxn_por_usd": mxn_rate,
            "fuente_tipo_cambio": "data/rates.json",
            "fecha_tipo_cambio": updated_at,
            "total_plataformas_monitoreadas": len(platform_names) if platform_names else len(by_platform),
            "total_roles_activos": len(parsed_roles),
            "roles_con_paga_publicada": paid_count,
            "roles_sin_paga_publicada": unpaid_count,
            "metodologia": (
                "Mediana estadística de los puntos medios (USD/hora) de los roles con paga publicada. "
                "Para rangos [mín, máx], punto_medio = (mín + máx) / 2. Se excluyen roles con paga "
                "'No publicada' o sin cifra válida. Sin proyecciones mensuales ni promedios como medianas."
            ),
            "mediana_global_usd": None,
            "mediana_global_mxn": None,
            "nota_mediana_global": (
                "No publicada en esta instantánea: no se dispone de cada punto medio "
                "individual verificado fuera de Mercor."
            ),
        },
        "medianas_por_plataforma": by_platform,
        "medianas_por_idioma": by_language,
        "medianas_por_area": by_area,
        "roles": parsed_roles,
    }


def _fmt_usd(val: float | None, fallback: str = "—") -> str:
    return f"${val:,.2f}" if val is not None else fallback


def _fmt_mxn(val: float | None, fallback: str = "—") -> str:
    return f"${val:,.2f}" if val is not None else fallback


def build_indice_ia_content(index_data: dict[str, Any]) -> tuple[str, str]:
    """Contenido de /indice-ia/ (sin chrome: lo pone render_page + plantilla).

    Devuelve (contenido_html, jsonld_html). Las tablas usan el CSS del sitio
    (igual que las tablas del cuerpo de las comparativas). Si una sección
    depende de datos no verificados, muestra 'Sin desglose verificable'.
    """
    meta = index_data["meta"]
    mxn_rate = float(meta["tipo_cambio_mxn_por_usd"])
    updated_at = str(meta["fecha_actualizacion"])
    licencia = str(meta.get("licencia", "CC BY 4.0"))
    total_plataformas = int(meta["total_plataformas_monitoreadas"])
    total_roles = int(meta["total_roles_activos"])
    roles_con_paga = int(meta["roles_con_paga_publicada"])
    roles_sin_paga = int(meta["roles_sin_paga_publicada"])

    plat_rows = index_data.get("medianas_por_plataforma", [])
    active_platforms = [r for r in plat_rows if int(r.get("roles_listados", 0)) > 0]
    empty_platforms = sum(1 for r in plat_rows if int(r.get("roles_listados", 0)) == 0)
    kpi = next(
        (r for r in plat_rows if r.get("grupo") == "Mercor" and r.get("mediana_usd") is not None),
        next((r for r in plat_rows if r.get("mediana_usd") is not None), None),
    )

    parts: list[str] = []
    parts.append(
        "<p>Referencia abierta de tarifas por hora publicadas en plataformas de "
        "entrenamiento y evaluación de inteligencia artificial accesibles desde "
        "Latinoamérica. Calculado exclusivamente mediante la mediana estadística "
        "de los puntos medios publicados en <code>data/roles.json</code>.</p>"
    )
    parts.append(
        f"<p><strong>{total_plataformas} plataformas monitoreadas</strong> · "
        f"<strong>{total_roles} roles activos</strong> ({roles_con_paga} con paga, "
        f"{roles_sin_paga} no publicada) · Tipo de cambio: 1 USD = {mxn_rate:.4f} MXN "
        f"({html.escape(updated_at)}).</p>"
    )
    if kpi is not None:
        rango = ""
        if kpi.get("rango_min_usd") is not None and kpi.get("rango_max_usd") is not None:
            rango = f" · Rango {_fmt_usd(kpi['rango_min_usd'])}–{_fmt_usd(kpi['rango_max_usd'])}"
        parts.append(
            f"<p>Mediana {html.escape(str(kpi['grupo']))} (n={int(kpi['roles_con_paga_n'])}): "
            f"<strong>{_fmt_usd(kpi['mediana_usd'])} USD/h</strong> "
            f"({_fmt_mxn(kpi['mediana_mxn'])} MXN/h{rango}).</p>"
        )
    parts.append(
        "<p><strong>Nota de rigor estadístico:</strong> este índice no presenta "
        "promedios aritméticos como medianas ni realiza proyecciones de ingreso "
        "mensual (las plataformas operan por proyecto o disponibilidad de tareas "
        "sin jornada fija garantizada). Tampoco se publica una mediana global única "
        "mientras existan roles sin puntos medios individuales verificados.</p>"
    )

    # 1. Mediana por plataforma.
    plat_html: list[str] = []
    for row in active_platforms:
        r_min, r_max = row.get("rango_min_usd"), row.get("rango_max_usd")
        if r_min is not None and r_max is not None:
            rango_str = f"{_fmt_usd(r_min)} – {_fmt_usd(r_max)}"
        elif int(row.get("roles_con_paga_n", 0)) > 0:
            rango_str = "Sin desglose verificable"
        else:
            rango_str = "—"
        if row.get("estado") == "No publicada":
            med_usd_str = med_mxn_str = "No publicada"
        elif row.get("mediana_usd") is not None:
            med_usd_str = _fmt_usd(row["mediana_usd"])
            med_mxn_str = _fmt_mxn(row["mediana_mxn"])
        else:
            med_usd_str = med_mxn_str = "—"
        plat_html.append(
            "<tr>"
            f"<td><strong>{html.escape(str(row['grupo']))}</strong></td>"
            f"<td>{int(row['roles_listados'])}</td>"
            f"<td>{int(row['roles_con_paga_n'])}</td>"
            f"<td>{html.escape(rango_str)}</td>"
            f"<td><strong>{html.escape(med_usd_str)}</strong></td>"
            f"<td>{html.escape(med_mxn_str)}</td>"
            f"<td>{html.escape(str(row.get('estado', '')))}</td>"
            "</tr>"
        )
    if empty_platforms > 0:
        plat_html.append(
            "<tr>"
            f"<td>Otras {empty_platforms} plataformas del directorio</td>"
            "<td>0</td><td>0</td><td>—</td><td>—</td><td>—</td>"
            "<td>Sin vacantes activas</td>"
            "</tr>"
        )
    parts.append(
        "<section><h2>1. Mediana por plataforma</h2>"
        "<p>Las vacantes con paga <code>No publicada</code> se contabilizan en roles "
        "listados pero se excluyen de <code>n</code> y del cálculo de la mediana.</p>"
        '<div class="table-scroll">'
        "<table><thead><tr><th>Plataforma</th><th>Roles listados</th><th>Con paga (n)</th>"
        "<th>Rango puntos medios (USD/h)</th><th>Mediana USD/h</th><th>Mediana MXN/h</th>"
        "<th>Estado</th></tr></thead><tbody>"
        + "\n".join(plat_html)
        + "</tbody></table></div></section>"
    )

    # 2. Desglose de roles con paga publicada.
    paid_sorted = sorted(
        [r for r in index_data.get("roles", []) if r.get("incluido_en_mediana") and r.get("punto_medio_usd") is not None],
        key=lambda r: (float(r["punto_medio_usd"]), str(r.get("titulo", "")).lower()),
    )
    role_html: list[str] = []
    for idx, role in enumerate(paid_sorted, start=1):
        role_html.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td>{html.escape(str(role['plataforma']))}</td>"
            f"<td>{html.escape(str(role['titulo']))}</td>"
            f"<td><code>{html.escape(str(role['paga_texto']))}</code></td>"
            f"<td>{_fmt_usd(role['min_usd'])}</td>"
            f"<td>{_fmt_usd(role['max_usd'])}</td>"
            f"<td><strong>{_fmt_usd(role['punto_medio_usd'])}</strong></td>"
            f"<td>{_fmt_mxn(role['punto_medio_mxn'])}</td>"
            "</tr>"
        )
    parts.append(
        f"<section><h2>2. Desglose de roles verificados con paga publicada (n={len(paid_sorted)})</h2>"
        "<p>Ordenados ascendentemente por punto medio en USD/hora. Para conjuntos con "
        "tamaño par, la mediana corresponde al promedio de los dos valores centrales; "
        "para tamaño impar, al valor central.</p>"
        '<div class="table-scroll">'
        "<table><thead><tr><th>#</th><th>Plataforma</th><th>Rol</th><th>Texto publicado</th>"
        "<th>Mín. USD/h</th><th>Máx. USD/h</th><th>Punto medio USD/h</th>"
        "<th>Punto medio MXN/h</th></tr></thead><tbody>"
        + "\n".join(role_html)
        + "</tbody></table></div></section>"
    )

    # 3-4. Medianas por idioma y por área.
    def _dimension_section(numero: int, titulo: str, campo: str, rows: list[dict[str, Any]]) -> str:
        out: list[str] = []
        classified_paid = 0
        for row in rows:
            n_paid = int(row.get("roles_con_paga_n") or 0)
            classified_paid += n_paid
            r_min, r_max = row.get("rango_min_usd"), row.get("rango_max_usd")
            if r_min is not None and r_max is not None:
                rango_str = f"{_fmt_usd(r_min)} – {_fmt_usd(r_max)}"
            elif n_paid > 0:
                rango_str = "Sin desglose verificable"
            else:
                rango_str = "—"
            out.append(
                "<tr>"
                f"<td><strong>{html.escape(str(row['grupo']))}</strong></td>"
                f"<td>{n_paid if n_paid > 0 else '—'}</td>"
                f"<td>{html.escape(rango_str)}</td>"
                f"<td><strong>{_fmt_usd(row.get('mediana_usd'))}</strong></td>"
                f"<td>{_fmt_mxn(row.get('mediana_mxn'))}</td>"
                f"<td>{html.escape(str(row.get('estado', 'Verificada')))}</td>"
                "</tr>"
            )
        remaining = max(0, total_roles - classified_paid)
        if remaining > 0:
            label = (
                f"Todas las vacantes activas ({remaining} roles)"
                if classified_paid == 0
                else f"Resto de vacantes activas ({remaining} roles)"
            )
            out.append(
                "<tr>"
                f"<td>{html.escape(label)}</td>"
                "<td>—</td><td>—</td><td>—</td><td>—</td>"
                "<td>Sin desglose verificable</td>"
                "</tr>"
            )
        return (
            f"<section><h2>{numero}. Mediana por {titulo}</h2>"
            f"<p>Agrupación generada dinámicamente desde el campo <code>{campo}</code> de "
            "<code>data/roles.json</code> mostrando el tamaño de muestra <code>n</code> por grupo verificado.</p>"
            '<div class="table-scroll">'
            "<table><thead><tr><th>"
            f"{titulo.capitalize()}</th><th>Con paga (n)</th><th>Rango puntos medios (USD/h)</th>"
            "<th>Mediana USD/h</th><th>Mediana MXN/h</th><th>Estado / Nota</th>"
            "</tr></thead><tbody>" + "\n".join(out) + "</tbody></table></div></section>"
        )

    parts.append(_dimension_section(3, "idioma", "language", index_data.get("medianas_por_idioma", [])))
    parts.append(_dimension_section(4, "área", "area", index_data.get("medianas_por_area", [])))

    # 5. Descargas abiertas.
    parts.append(
        f"<section><h2>5. Descarga de datos abiertos ({html.escape(licencia)})</h2>"
        "<p>Los archivos del índice se distribuyen bajo licencia "
        '<a href="https://creativecommons.org/licenses/by/4.0/deed.es" rel="license noopener" target="_blank">'
        f"Creative Commons Atribución 4.0 Internacional ({html.escape(licencia)})</a>. "
        "Puedes reutilizarlos y analizarlos citando a "
        f"<strong>TrabajaIA (trabajaia.com/indice-ia/)</strong> y la fecha de corte "
        f"<code>{html.escape(updated_at)}</code>.</p>"
        "<ul>"
        '<li><a href="/indice-ia/indice-ia.json" download>indice-ia.json</a> — JSON completo: metadatos, roles con puntos medios y medianas agrupadas.</li>'
        '<li><a href="/indice-ia/indice-ia-roles.csv" download>indice-ia-roles.csv</a> — CSV tabular: una fila por rol con paga verificada, rango y punto medio USD/MXN.</li>'
        '<li><a href="/indice-ia/indice-ia-medianas.csv" download>indice-ia-medianas.csv</a> — CSV tabular: medianas agregadas por plataforma, idioma y área con tamaño n.</li>'
        '<li><a href="/llms.txt">llms.txt</a> — Índice estructurado en texto plano optimizado para modelos de lenguaje.</li>'
        "</ul></section>"
    )

    # 6. Metodología.
    parts.append(
        "<section><h2>6. Metodología y reglas de cálculo</h2>"
        f"<p>{html.escape(str(meta['metodologia']))}</p><ol>"
        "<li><strong>Normalización y parseo exacto del texto de paga:</strong> cada cadena de tarifa en "
        "<code>data/roles.json</code> (por ejemplo, <code>$85–110/hora</code> o <code>$200</code>) se analiza "
        "mediante expresiones regulares deterministas que extraen valores numéricos en USD e ignoran sufijos "
        "de unidad (<code>/hora</code>, <code>/hr</code>, <code>USD</code>). Se reconocen guion corto "
        "(<code>-</code>), en dash (<code>–</code>) y em dash (<code>—</code>) como separadores de rango, "
        "eliminando comas de miles y convirtiendo comas decimales.</li>"
        "<li><strong>Cálculo del punto medio:</strong> si la vacante publica un rango <code>[mín, máx]</code>, "
        "su punto medio es <code>(mín + máx) / 2</code> (ejemplo: <code>$85–110/hora</code> → "
        "<code>$97.50</code>). Si publica una tarifa fija única, el punto medio es ese valor exacto.</li>"
        "<li><strong>Exclusión estricta de tarifas no publicadas:</strong> si la vacante indica "
        "<code>No publicada</code>, <code>No publicado</code>, <code>A convenir</code> o carece de cifras "
        "válidas, el parseo devuelve <code>None</code> y el registro se excluye de <code>n</code> y de "
        "cualquier mediana sin realizar imputaciones.</li>"
        "<li><strong>Mediana estándar de puntos medios:</strong> para cada agrupación con tamaño de muestra "
        "<code>n ≥ 1</code>, se ordenan ascendentemente los puntos medios. Si <code>n</code> es impar, se toma "
        "el valor central; si <code>n</code> es par, se promedian los dos valores centrales. Nunca se reporta "
        "una media aritmética como mediana.</li>"
        f"<li><strong>Conversión secundaria a MXN:</strong> los importes en pesos mexicanos se calculan "
        f"multiplicando el valor en USD por <code>{mxn_rate:.4f}</code> (fuente: <code>data/rates.json</code>, "
        f"fecha <code>{html.escape(updated_at)}</code>) y redondeando a 2 decimales.</li>"
        "<li><strong>Sin proyecciones mensuales:</strong> las vacantes de entrenamiento de IA no garantizan 40 "
        "horas semanales ni continuidad contractual; por ello este índice reporta únicamente tarifas horarias "
        "verificadas.</li>"
        "</ol></section>"
    )

    dataset_json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": "Índice de Pagas IA LATAM — TrabajaIA",
            "description": (
                "Conjunto de datos abiertos con medianas de tarifas por hora (USD/h y conversión "
                "secundaria MXN/h) en vacantes remotas de entrenamiento de inteligencia artificial "
                "disponibles en Latinoamérica."
            ),
            "url": "https://trabajaia.com/indice-ia/",
            "version": updated_at,
            "dateModified": updated_at,
            "inLanguage": "es",
            "license": "https://creativecommons.org/licenses/by/4.0/deed.es",
            "spatialCoverage": {"@type": "Place", "name": "Latinoamérica"},
            "creator": {
                "@type": "Organization",
                "name": "TrabajaIA",
                "url": "https://trabajaia.com/",
            },
            "distribution": [
                {
                    "@type": "DataDownload",
                    "encodingFormat": "application/json",
                    "contentUrl": "https://trabajaia.com/indice-ia/indice-ia.json",
                },
                {
                    "@type": "DataDownload",
                    "encodingFormat": "text/csv",
                    "contentUrl": "https://trabajaia.com/indice-ia/indice-ia-roles.csv",
                },
                {
                    "@type": "DataDownload",
                    "encodingFormat": "text/csv",
                    "contentUrl": "https://trabajaia.com/indice-ia/indice-ia-medianas.csv",
                },
            ],
        },
        ensure_ascii=False,
        indent=2,
    ).replace("</", r"<\/")
    jsonld_html = f'<script type="application/ld+json">{dataset_json_ld}</script>'
    return "\n".join(parts), jsonld_html


def render_llms_txt(index_data: dict[str, Any]) -> str:
    """Genera el contenido estático de /llms.txt con las medianas verificadas."""
    meta = index_data["meta"]
    mxn_rate = meta["tipo_cambio_mxn_por_usd"]
    updated_at = meta["fecha_actualizacion"]

    platform_lines: list[str] = []
    for row in index_data["medianas_por_plataforma"]:
        if row["roles_listados"] == 0:
            continue
        if row["estado"] == "No publicada":
            platform_lines.append(
                f"- {row['grupo']} ({row['roles_listados']} rol listado, n=0 con paga): No publicada (excluido de medianas)."
            )
        elif row["mediana_usd"] is None:
            platform_lines.append(
                f"- {row['grupo']} ({row['roles_listados']} roles listados): Sin mediana verificada."
            )
        else:
            rango_txt = (
                f" | Rango puntos medios: ${row['rango_min_usd']:.2f} - ${row['rango_max_usd']:.2f} USD/h"
                if row["rango_min_usd"] is not None and row["rango_max_usd"] is not None
                else ""
            )
            platform_lines.append(
                f"- {row['grupo']} (n={row['roles_con_paga_n']}): Mediana ${row['mediana_usd']:.2f} USD/h "
                f"(${row['mediana_mxn']:,.2f} MXN/h){rango_txt}."
            )

    # Vacantes abiertas (loop 17 dic 2026): referido primero, luego
    # verificación más reciente; cada línea con paga y fecha para que
    # ningún asistente cite una cifra sin contexto. Solo roles con
    # ficha propia (id); la ficha enlazada es la fuente vigente.
    role_lines = []
    open_roles = [r for r in index_data.get("roles", []) if r.get("id")]
    open_roles.sort(key=lambda r: (bool(r.get("con_referido")),
                                   str(r.get("ultima_verificacion") or "")),
                    reverse=True)
    for r in open_roles:
        role_lines.append(
            f"- [{r['titulo']} — {r['plataforma']}]"
            f"(https://trabajaia.com/empleos/{r['id']}/): "
            f"{r['paga_texto']} (verificado "
            f"{r.get('ultima_verificacion') or 'sin fecha'})")
    vacantes = (["", "## Vacantes abiertas verificadas", "",
                 "Roles remotos de entrenamiento de IA elegibles desde "
                 "México y Latinoamérica. La paga y la elegibilidad "
                 "cambian: confirma siempre en la ficha antes de citar "
                 "una cifra. Algunos enlaces de postulación son de "
                 "referido.", "", *role_lines] if role_lines else [])
    return "\n".join(
        [
            "# TrabajaIA",
            "",
            "> Agregador en español de vacantes remotas de entrenamiento de IA para Latinoamérica (trabajaia.com). Datos abiertos bajo licencia CC BY 4.0.",
            "",
            f"## Índice de Pagas IA LATAM (Actualizado: {updated_at})",
            "",
            "- [Índice de Pagas IA LATAM](https://trabajaia.com/indice-ia/): Medianas por plataforma, idioma y área.",
            "- [JSON CC BY 4.0](https://trabajaia.com/indice-ia/indice-ia.json): Datos completos de roles y medianas.",
            "- [CSV Roles CC BY 4.0](https://trabajaia.com/indice-ia/indice-ia-roles.csv): Roles con paga publicada.",
            "- [CSV Medianas CC BY 4.0](https://trabajaia.com/indice-ia/indice-ia-medianas.csv): Medianas agrupadas.",
            "",
            f"## Medianas por Plataforma (Tipo de cambio: 1 USD = {mxn_rate:.4f} MXN, {updated_at})",
            "",
            *platform_lines,
            *vacantes,
            "",
            "## Páginas clave",
            "",
            "- [Vacantes de hoy](https://trabajaia.com/): roles abiertos verificados con paga y elegibilidad.",
            "- [Guías](https://trabajaia.com/guias/): cómo postular y cobrar en cada plataforma.",
            "- [Cómo verificamos](https://trabajaia.com/como-verificamos/): metodología de verificación.",
            "- [Sitemap](https://trabajaia.com/sitemap.xml)",
            "",
            "## Metodología",
            "",
            f"- {meta['metodologia']}",
            "- Licencia: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/deed.es).",
            "",
        ]
    )


def write_indice_ia_artifacts(
    out_dir: Path,
    index_data: dict[str, Any],
) -> list[Path]:
    """Escribe indice-ia.json, los dos CSV CC BY 4.0 y /llms.txt en el
    directorio que recibe (el temporal del build, no site/: la
    publicación atómica reemplazaría site/ y borraría lo escrito antes).

    El HTML de /indice-ia/ NO se escribe aquí: lo genera build_site con
    render_page (plantilla indice-ia.html), como /es-legitima/.
    """
    indice_dir = out_dir / "indice-ia"
    indice_dir.mkdir(parents=True, exist_ok=True)

    meta = index_data["meta"]
    mxn_rate = meta["tipo_cambio_mxn_por_usd"]
    updated_at = meta["fecha_actualizacion"]
    licencia = meta["licencia"]

    json_path = indice_dir / "indice-ia.json"
    json_path.write_text(
        json.dumps(index_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    roles_csv_path = indice_dir / "indice-ia-roles.csv"
    with roles_csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "licencia",
                "fecha_actualizacion",
                "plataforma",
                "rol",
                "paga_texto",
                "min_usd",
                "max_usd",
                "punto_medio_usd",
                "punto_medio_mxn",
                "tipo_cambio_mxn",
                "idioma",
                "area",
            ]
        )
        for role in index_data["roles"]:
            if not role["incluido_en_mediana"]:
                continue
            writer.writerow(
                [
                    licencia,
                    updated_at,
                    role["plataforma"],
                    role["titulo"],
                    role["paga_texto"],
                    f"{role['min_usd']:.2f}",
                    f"{role['max_usd']:.2f}",
                    f"{role['punto_medio_usd']:.2f}",
                    f"{role['punto_medio_mxn']:.2f}",
                    f"{mxn_rate:.4f}",
                    role["idioma"] or "",
                    role["area"] or "",
                ]
            )

    medians_csv_path = indice_dir / "indice-ia-medianas.csv"
    with medians_csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "licencia",
                "fecha_actualizacion",
                "dimension",
                "grupo",
                "roles_listados",
                "roles_con_paga_n",
                "rango_min_usd",
                "rango_max_usd",
                "mediana_usd",
                "mediana_mxn",
                "tipo_cambio_mxn",
                "estado",
            ]
        )
        for dim_name, key_name in (
            ("plataforma", "medianas_por_plataforma"),
            ("idioma", "medianas_por_idioma"),
            ("area", "medianas_por_area"),
        ):
            for row in index_data[key_name]:
                if dim_name == "plataforma" and row["roles_listados"] == 0:
                    continue
                writer.writerow(
                    [
                        licencia,
                        updated_at,
                        dim_name,
                        row["grupo"],
                        row["roles_listados"],
                        row["roles_con_paga_n"],
                        f"{row['rango_min_usd']:.2f}" if row["rango_min_usd"] is not None else "",
                        f"{row['rango_max_usd']:.2f}" if row["rango_max_usd"] is not None else "",
                        f"{row['mediana_usd']:.2f}" if row["mediana_usd"] is not None else "",
                        f"{row['mediana_mxn']:.2f}" if row["mediana_mxn"] is not None else "",
                        f"{mxn_rate:.4f}",
                        row["estado"],
                    ]
                )

    llms_path = out_dir / "llms.txt"
    llms_path.write_text(render_llms_txt(index_data), encoding="utf-8")

    return [json_path, roles_csv_path, medians_csv_path, llms_path]


def platform_range_label(platform: dict[str, Any], roles: list[dict[str, Any]] | None, lang: str = "es") -> str:
    """Rango de paga de una plataforma derivado de sus roles (ítem 1, 5 dic 2026).

    Con roles verificados, el rango es el de los roles listados (mínimo de
    los mínimos a máximo de los máximos); sin roles, se muestra el rango
    que publica la propia plataforma, nunca como dato de un rol.
    """
    open_roles = [r for r in roles if r.get("status") == "open"] if roles else []
    stats = pay_stats_from_roles(open_roles) if open_roles else None
    if stats is not None:
        unit = "USD/hr" if lang == "en" else "USD/hora"
        if stats["low"] == stats["top"]:
            return f"{format_currency(stats['low'])} {unit}"
        return f"{format_currency(stats['low'])}–{format_currency(stats['top'])} {unit}"
    if lang == "en":
        return platform.get("pay_range_en") or platform.get("pay_range") or ""
    return platform.get("pay_range") or ""


COUNTRIES = (
    ("MX", "México", "mexico"),
    ("CO", "Colombia", "colombia"),
    ("AR", "Argentina", "argentina"),
    ("CL", "Chile", "chile"),
    ("PE", "Perú", "peru"),
    ("EC", "Ecuador", "ecuador"),
)


def role_in_country(role: dict, code: str, country_name: str,
                    platform_by_id: dict) -> bool:
    """Elegibilidad por rol, no solo por plataforma (19 dic 2026).

    Un rol «Remoto · Colombia» es solo de Colombia aunque su plataforma
    también acepte México; un rol «Remoto» a secas cuenta para los países
    que su plataforma declara en eligible_countries. Así /mexico/ deja de
    mostrar los roles de otros países y /colombia/ etc. muestran los suyos
    (AnyoneAI, con referido verificado)."""
    loc = str(role.get("location", ""))
    if loc.startswith("Remoto · "):
        return loc == f"Remoto · {country_name}"
    plat = platform_by_id.get(role.get("platform_id"), {})
    return code in (plat.get("eligible_countries") or [])


def country_roles_html(role: dict, open_roles: list, platform_by_id: dict,
                       lang: str = "es") -> str:
    """Bloque de conversión bajo el CTA «Aplicar» (loop 20 dic 2026,
    Astra 6.3 + Gemini Helio Alto): hasta 3 vacantes vivas elegibles
    desde el mismo país que esta ficha y con referido verificado,
    ordenadas por paga. Filas compactas pulsables, sin caja grande;
    se oculta si no hay país confirmado o ninguna candidata. Nunca
    vacantes sin referido: el enlace va a la ficha, que aplica con
    referido."""
    country = next(
        ((code, name) for code, name, _slug in COUNTRIES
         if role_in_country(role, code, name, platform_by_id)),
        None,
    )
    if country is None:
        return ""
    code, name = country
    cands = [
        r for r in open_roles
        if r["id"] != role["id"]
        and role_in_country(r, code, name, platform_by_id)
        and has_referral(r, platform_by_id.get(r["platform_id"]))
    ]
    cands.sort(key=lambda r: (parse_pay_top(r.get("pay")) or 0.0,
                              r.get("first_seen", "")), reverse=True)
    cands = cands[:3]
    if not cands:
        return ""
    if lang == "en":
        heading = f"More roles for you in {name}"
        prefix = "/en/jobs/"
    else:
        heading = f"Más vacantes para ti en {name}"
        prefix = "/empleos/"
    rows = "".join(
        '<li><a class="cta-more-row" '
        f'href="{prefix}{html.escape(r["id"], quote=True)}/?utm_source=ficha&utm_medium=bloque-pais">'
        f'<span class="cta-more-main"><strong>{html.escape(r["title"])}</strong>'
        f'<span>{html.escape(r["platform"])}</span></span>'
        f'<span class="cta-more-pay">{html.escape(str(role_pay_label(r, lang) or ("pay not published" if lang == "en" else "paga no publicada")))}</span>'
        '<span class="cta-more-chevron" aria-hidden="true">›</span></a></li>'
        for r in cands
    )
    return (
        '<section class="cta-more" aria-labelledby="titulo-mas-pais">'
        f'<h2 id="titulo-mas-pais">{html.escape(heading)}</h2>'
        f'<ul class="cta-more-list">{rows}</ul></section>'
    )


def cross_platform_roles_html(role: dict, open_roles: list,
                              platform_by_id: dict,
                              lang: str = "es") -> str:
    """Bloque «Otras plataformas buscan este perfil» (loop 20 dic 2026,
    patrón aitrainers.jobs validado por Gemini Helio Alto + Astra 6.3
    Light): hasta 3 vacantes de OTRA plataforma con el mismo tipo
    declarado en nuestros datos, elegibles desde el mismo país y con
    referido verificado. Sin rellenar: si pasan 1-2 se muestran 1-2 y
    si pasan 0 el bloque se oculta. Nunca «también calificas» ni % de
    compatibilidad: compartir tipo no garantiza cumplir inglés, título
    o equipo. Se declara que solo se listan vacantes con referido
    (sesgo de afiliación abierto, Gemini). Excluye las ya mostradas en
    el bloque de país para no repetir filas en la misma ficha."""
    if not role.get("type"):
        return ""
    country = next(
        ((code, name) for code, name, _slug in COUNTRIES
         if role_in_country(role, code, name, platform_by_id)),
        None,
    )
    if country is None:
        return ""
    code, name = country
    same_country = [
        r for r in open_roles
        if r["id"] != role["id"]
        and role_in_country(r, code, name, platform_by_id)
        and has_referral(r, platform_by_id.get(r["platform_id"]))
    ]
    shown = sorted(
        same_country,
        key=lambda r: (parse_pay_top(r.get("pay")) or 0.0,
                       r.get("first_seen", "")), reverse=True)[:3]
    shown_ids = {r["id"] for r in shown}
    cands = [
        r for r in same_country
        if r["platform_id"] != role["platform_id"]
        and r.get("type") == role["type"]
        and r["id"] not in shown_ids
    ]
    cands.sort(key=lambda r: (parse_pay_top(r.get("pay")) or 0.0,
                              r.get("last_verified", "")), reverse=True)
    cands = cands[:3]
    if not cands:
        return ""
    if lang == "en":
        heading = "Other platforms are hiring this profile"
        note = ("Same declared role type in our data and eligible from "
                f"{name}; each platform sets its own filters, so check "
                "them before applying. Only roles with a verified "
                "referral link are listed here.")
        prefix = "/en/jobs/"
        no_pay = "pay not published"
        reviewed = "Reviewed"
    else:
        heading = "Otras plataformas buscan este perfil"
        note = ("Mismo tipo declarado en nuestros datos y elegibles "
                f"desde {name}; cada plataforma pone sus filtros, "
                "revísalos antes de postular. Aquí solo se listan "
                "vacantes con enlace de referido verificado.")
        prefix = "/empleos/"
        no_pay = "paga no publicada"
        reviewed = "Revisada el"
    rows = "".join(
        '<li><a class="cta-more-row" '
        f'href="{prefix}{html.escape(r["id"], quote=True)}/?utm_source=ficha&utm_medium=otras-plataformas">'
        f'<span class="cta-more-main"><strong>{html.escape(r["title"])}</strong>'
        f'<span>{html.escape(r["platform"])} · {html.escape(str(r.get("type") or ""))}'
        + (f' · {reviewed} {html.escape(str(r["last_verified"]))}'
           if r.get("last_verified") else "")
        + '</span></span>'
        f'<span class="cta-more-pay">{html.escape(str(role_pay_label(r, lang) or no_pay))}</span>'
        '<span class="cta-more-chevron" aria-hidden="true">›</span></a></li>'
        for r in cands
    )
    return (
        '<aside class="cta-more" aria-labelledby="titulo-otras-plataformas">'
        f'<h2 id="titulo-otras-plataformas">{html.escape(heading)}</h2>'
        f'<p class="cta-more-note">{html.escape(note)}</p>'
        f'<ul class="cta-more-list">{rows}</ul></aside>'
    )


def glossary_learn_html(role: dict, glossary: list, roles_by_id: dict,
                        platform_by_id: dict, lang: str = "es") -> str:
    """Bloque «Aprende antes de postular» en ficha (loop 20 dic 2026,
    Astra 6.3): términos del glosario con relación DECLARADA con esta
    vacante (related_roles en data/glossary.json), nunca «presentes en
    la descripción» sin evidencia. Solo vacantes con referido verificado;
    enlaza a la micro-página del término si tiene >=2 vacantes con
    referido, si no al ancla del glosario. Filas cta-more existentes
    (64px, variables de tema), sin caja nueva."""
    if not has_referral(role, platform_by_id.get(role["platform_id"])):
        return ""
    terms = [t for t in glossary if role["id"] in (t.get("related_roles") or [])][:4]
    if not terms:
        return ""
    rows = ""
    for t in terms:
        n = len(glossary_term_roles(t, roles_by_id, platform_by_id))
        if lang == "en":
            name = t.get("term_en") or t["term"]
            sub = t["term"] if name != t["term"] else "Glossary term"
            href = f"/en/glossary/#{t['id']}"
        else:
            name = t["term"]
            sub = t.get("term_es") or "Término del glosario"
            href = (f"/glosario/{t['id']}/" if n >= 2 else f"/glosario/#{t['id']}")
        href += ("?utm_source=ficha&utm_medium=aprende-antes"
                 f"&utm_campaign={t['id']}" if "?" not in href and "#" not in href else "")
        rows += (
            '<li><a class="cta-more-row" '
            f'href="{html.escape(href, quote=True)}">'
            f'<span class="cta-more-main"><strong>{html.escape(name)}</strong>'
            f'<span>{html.escape(sub)}</span></span>'
            '<span class="cta-more-chevron" aria-hidden="true">›</span></a></li>'
        )
    heading = "Learn before you apply" if lang == "en" else "Aprende antes de postular"
    note = ("General terms related by topic in our data; they do not imply the official posting mentions or requires them."
            if lang == "en" else
            "Términos generales relacionados por tema en nuestros datos; no implican que aparezcan ni se exijan en la descripción oficial.")
    return (
        '<section class="cta-more" aria-labelledby="titulo-aprende">'
        f'<h2 id="titulo-aprende">{heading}</h2>'
        f'<p class="cta-more-note">{note}</p>'
        f'<ul class="cta-more-list">{rows}</ul></section>'
    )


def platform_faq_items(platform: dict[str, Any], role_count: int, lang: str = "es") -> list[tuple[str, str]]:
    """Preguntas y respuestas de la sección de confianza de una plataforma.

    Son los mismos datos verificados del tablero que ya mostraba la
    sección "¿Es confiable?": veredicto, paga publicada y elegibilidad
    desde México. Cada respuesta es texto plano y es la misma que se ve
    en la página, para que el JSON-LD FAQPage coincida con lo visible.
    """
    name = platform["name"]
    mx = platform["mexico_eligible"]
    if lang == "en":
        if role_count > 0 and mx is True:
            roles_label = "1 open role" if role_count == 1 else f"{role_count} open roles"
            verdict = (
                f"From what we verified on our board: {name} has {roles_label} "
                "eligible from Mexico and publishes its pay range. That's not a "
                "guarantee: always check the original posting before sharing your details."
            )
            mx_answer = f"Yes. It has {roles_label} eligible from Mexico."
        elif role_count > 0:
            roles_label = "1 open role" if role_count == 1 else f"{role_count} open roles"
            verdict = (
                f"{name} has {roles_label} listed on our board, but its "
                "eligibility from Mexico isn't confirmed: check its official "
                "site before applying."
            )
            mx_answer = "Its eligibility from Mexico isn't confirmed: check its official site before applying."
        else:
            verdict = (
                f"We have no open roles listed from {name} today. Check the "
                "original posting on its official site and the anti-scam guide "
                "before sharing your details."
            )
            mx_answer = (
                f"Yes, but we have no open roles listed from {name} today."
                if mx is True
                else f"Not confirmed, and we have no open roles listed from {name} today."
            )
        pay_label = platform.get("pay_range_en") or platform.get("pay_range")
        if pay_label:
            pay_answer = f"On our board, {name} posts a pay range of {pay_label}."
        else:
            pay_answer = "It doesn't post a pay range on our board."
        return [
            (f"Is {name} trustworthy?", verdict),
            (f"How much does {name} pay?", pay_answer),
            ("Does it accept people in Mexico?", mx_answer),
        ]
    if role_count > 0 and mx is True:
        roles_label = "1 rol abierto" if role_count == 1 else f"{role_count} roles abiertos"
        verdict = (
            f"Según lo que verificamos en nuestro tablero: {name} tiene {roles_label} "
            "elegibles desde México y publica su rango de paga. Eso no es una "
            "garantía: verifica siempre la publicación original antes de dar tus datos."
        )
        mx_answer = f"Sí. Tiene {roles_label} elegibles desde México."
    elif role_count > 0:
        roles_label = "1 rol abierto" if role_count == 1 else f"{role_count} roles abiertos"
        verdict = (
            f"{name} tiene {roles_label} listados en nuestro tablero, pero su "
            "elegibilidad desde México no está confirmada: verifica en su sitio "
            "oficial antes de postularte."
        )
        mx_answer = "Su elegibilidad desde México no está confirmada: verifica en su sitio oficial antes de postularte."
    else:
        verdict = (
            f"No tenemos roles abiertos listados de {name} hoy. Verifica la "
            "publicación original en su sitio oficial y la guía anti-estafa "
            "antes de dar tus datos."
        )
        mx_answer = (
            f"Sí, pero hoy no tenemos roles abiertos listados de {name}."
            if mx is True
            else f"No está confirmado y hoy no tenemos roles abiertos listados de {name}."
        )
    pay_label = platform.get("pay_range")
    if pay_label:
        pay_answer = f"En nuestro tablero, {name} publica un rango de paga de {pay_label}."
    else:
        pay_answer = "No publica un rango de paga en nuestro tablero."
    return [
        (f"¿Es confiable {name}?", verdict),
        (f"¿Cuánto paga {name}?", pay_answer),
        ("¿Acepta personas en México?", mx_answer),
    ]


def build_platform_faq_jsonld(platform: dict[str, Any], role_count: int, lang: str = "es") -> str:
    """JSON-LD FAQPage de una ficha de plataforma.

    Usa exactamente las preguntas y respuestas visibles de la sección de
    confianza (platform_faq_items), para que el marcado coincida con lo
    que ve el visitante.
    """
    payload: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": answer,
                },
            }
            for question, answer in platform_faq_items(platform, role_count, lang)
        ],
    }
    serialized = json.dumps(payload, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def platform_trust_html(platform: dict[str, Any], role_count: int, lang: str = "es") -> str:
    """Sección de confianza de la página de plataforma (P1-7), en Q&A visible.

    Solo afirma lo verificado en nuestro tablero: roles listados, paga
    publicada y elegibilidad desde México. Nunca dice que una plataforma
    es "100 % segura": la verificación completa está en la guía
    anti-estafa, que es el enlace de salida de esta sección. Las
    preguntas y respuestas son las mismas que lleva el JSON-LD FAQPage
    de la ficha (platform_faq_items).
    """
    name = platform["name"]
    items = platform_faq_items(platform, role_count, lang)
    if lang == "en":
        heading = f"Frequently asked questions about {name}"
        guide_html = (
            "Before sharing your details, read the guide: "
            '<a href="/en/guides/como-saber-si-una-plataforma-de-ia-es-confiable">'
            "How to tell if an AI training platform is trustworthy "
            "(and how to spot scams)</a>. The golden rule: no "
            "legitimate platform asks you for money to work."
        )
    else:
        heading = f"Preguntas frecuentes sobre {name}"
        guide_html = (
            "Antes de dar tus datos, lee la guía: "
            '<a href="/guias/como-saber-si-una-plataforma-de-ia-es-confiable">'
            "Cómo saber si una plataforma de entrenamiento de IA es confiable "
            "(y cómo detectar estafas)</a>. La regla de oro: ninguna plataforma "
            "legítima te pide dinero para trabajar."
        )
    qa_html = "".join(
        f'<article class="faq-item"><h3>{html.escape(question)}</h3>'
        f"<p>{html.escape(answer)}</p></article>"
        for question, answer in items
    )
    return (
        '<div class="detail-notes">'
        f"<h2>{html.escape(heading)}</h2>"
        '<div class="faq-list">'
        f"{qa_html}"
        "</div>"
        f"<p>{guide_html}</p>"
        "</div>"
    )

def render_role_card(template: str, role: dict[str, Any], platform: dict[str, Any] | None = None, lang: str = "es", *, can_save: bool = False) -> str:
    pay_display, pay_class, has_pay, pay_low, pay_top = role_pay_display(role.get("pay"), lang, role=role)
    pay_note = role.get("pay_note_en") if lang == "en" else role.get("pay_note")
    if lang == "en" and not pay_note:
        pay_note = role.get("pay_note")

    pay_note_html = ""
    if not has_pay and pay_note:
        pay_note_html = f'<p class="role-pay-note">{html.escape(pay_note)}</p>'

    hours_note_html = role_hours_note_html(role, lang)
    verified_html = role_verified_html(role, lang)
    como_verificamos_html = como_verificamos_link_html(lang)

    difficulty = role["difficulty"]
    difficulty_label = DIFFICULTY_LABELS_EN[difficulty] if lang == "en" else DIFFICULTY_LABELS[difficulty]
    difficulty_class = DIFFICULTY_CLASSES[difficulty]

    no_exp_tag_html = ""
    if difficulty == "sencilla":
        no_exp_tag_html = (
            '<li class="tag tag--entry">No experience · great to start</li>'
            if lang == "en" else
            '<li class="tag tag--entry">Sin experiencia · ideal para empezar</li>'
        )

    if lang == "en":
        if role.get("published"):
            date_label = f"Published on {format_date_en(role['published'])}"
            date_iso = role["published"]
        else:
            date_iso, date_label = freshness_label(role, lang="en")
    elif role.get("published"):
        date_label = f"Publicado el {format_date_es(role['published'])}"
        date_iso = role["published"]
    else:
        date_iso, date_label = freshness_label(role)

    closes_html = ""
    if role.get("closes"):
        if lang == "en":
            closes_html = (
                f'<span class="role-date-sep" aria-hidden="true">|</span>'
                f'<span>Closes on <time datetime="{html.escape(role["closes"], quote=True)}">'
                f'{html.escape(format_date_en(role["closes"]))}</time></span>'
            )
        else:
            closes_html = (
                f'<span class="role-date-sep" aria-hidden="true">|</span>'
                f'<span>Cierra el <time datetime="{html.escape(role["closes"], quote=True)}">'
                f'{html.escape(format_date_es(role["closes"]))}</time></span>'
            )

    filter_data = role_filter_data(role, lang)

    role_type = role.get("type_en") or role["type"] if lang == "en" else role["type"]
    if lang == "en":
        type_url = f"/en/jobs/?tipo={quote(role['type'])}"
        platform_url = f"/en/platforms/{role['platform_id']}"
        share_text = (
            f"{role['title']} — {role['platform']}"
            + (f" · {pay_display}" if has_pay else "")
            + " — TrabajaIA"
        )
        share_path = f"/en/jobs/{role['id']}/"
    else:
        type_url = f"/categorias/{slugify(role['type'])}"
        platform_url = f"/plataformas/{role['platform_id']}"
        share_text = (
            f"{role['title']} — {role['platform']}"
            + (f" · {pay_display}" if has_pay else "")
            + " — TrabajaIA"
        )
        share_path = f"/empleos/{role['id']}/"

    return render_template(
        template,
        {
            "save_button_html": (
                f'<button type="button" class="track-btn" aria-pressed="false" '
                f'data-en-save="{html.escape(role["id"], quote=True)}">Save</button>'
                if can_save else ""
            ),
            "id": role["id"],
            "title": role["title"],
            "platform": role["platform"],
            "platform_id": role["platform_id"],
            "platform_url": platform_url,
            "logo_html": render_platform_logo(role["platform_id"], role["platform"], size=40, lang=lang),
            "type": role_type,
            "type_url": type_url,
            "location": LOCATION_EN.get(role["location"], role["location"]) if lang == "en" else role["location"],
            "has_pay": filter_data["hasPay"],
            "sin_experiencia": filter_data["sinExperiencia"],
            "pay_top": filter_data["payTop"],
            "first_seen": filter_data["firstSeen"],
            "description": filter_data["description"],
            "pay_display": pay_display,
            "pay_class": pay_class,
            "pay_note_html": pay_note_html,
            "hours_note_html": hours_note_html,
            "verified_html": verified_html,
            "como_verificamos_html": como_verificamos_html,
            "semaforo_badge_html": semaforo_badge_html(role, platform, lang),
            "difficulty": difficulty,
            "difficulty_label": difficulty_label,
            "difficulty_class": difficulty_class,
            "no_exp_tag_html": no_exp_tag_html,
            "summary": role.get("summary_en") or role["summary"] if lang == "en" else role["summary"],
            "search_blob": filter_data["search"],
            "date_iso": date_iso,
            "date_label": date_label,
            "closes_html": closes_html,
            "url": role_apply_url(role, platform),
            "share_url": whatsapp_share_url(share_text, share_path),
            "share_telegram_url": telegram_share_url(share_text, share_path),
            "share_linkedin_url": linkedin_share_url(share_text, share_path),
        },
    )


def apply_steps_html(platform: dict[str, Any] | None, lang: str = "es") -> str:
    """Sección "Pasos para postularte" (T-PROC) para la ficha de un rol.

    Pasos ordenados + advertencias de la plataforma, solo con procesos
    documentados (test_prep del catálogo, Academia, guías y el plan de
    competencia). Si la plataforma no tiene proceso documentado, la
    sección lo dice con honestidad en vez de inventar pasos.
    """
    if platform is None:
        return ""
    name = platform["name"]
    if lang == "en":
        title = "Steps to apply"
        warnings_label = "Watch out for:"
        note = (
            "These steps are the platform's, not TrabajaIA's, and they can "
            "change: confirm each step in the original posting before applying."
        )
        fallback = (
            f"{name} does not publish a step-by-step of its process in this "
            "listing: check the original posting for the steps and "
            "requirements before applying."
        )
        steps = platform.get("apply_steps_en") or []
        warnings = platform.get("apply_warnings_en") or []
    else:
        title = "Pasos para postularte"
        warnings_label = "Advertencias:"
        note = (
            "Estos pasos son los de la plataforma, no los de TrabajaIA, y "
            "pueden cambiar: confirma cada paso en la publicación original "
            "antes de postularte."
        )
        fallback = (
            f"{name} no publica un paso a paso de su proceso en esta "
            "ficha: revisa la publicación original para ver los pasos y "
            "requisitos antes de postularte."
        )
        steps = platform.get("apply_steps") or []
        warnings = platform.get("apply_warnings") or []
    if not steps:
        return (
            '<section class="detail-related" aria-labelledby="titulo-postularse">'
            f'<h2 id="titulo-postularse">{title}</h2>'
            f"<p>{html.escape(fallback)}</p>"
            "</section>"
        )
    items = "".join(f"<li>{html.escape(step)}</li>" for step in steps)
    body = f"<ol>{items}</ol>"
    if warnings:
        warn_items = "".join(f"<li>{html.escape(w)}</li>" for w in warnings)
        body += f"<p><strong>{warnings_label}</strong></p><ul>{warn_items}</ul>"
    body += f"<p>{html.escape(note)}</p>"
    return (
        '<section class="detail-related" aria-labelledby="titulo-postularse">'
        f'<h2 id="titulo-postularse">{title}</h2>'
        f"{body}"
        "</section>"
    )


def load_fintech_affiliates() -> dict[str, Any]:
    path = DATA_DIR / "fintech_affiliates.json"
    if not path.exists():
        return {"updated_at": "", "disclosure_es": "", "disclosure_en": "", "programs": []}
    return json.loads(path.read_text(encoding="utf-8"))


def fintech_affiliate_block_html(lang: str = "es", context: str = "plataforma") -> str:
    """Bloque dinámico de afiliados fintech verificados con divulgación visible.

    Solo activa enlaces de afiliado cuando affiliate_url está verificado y no vacío.
    Si el programa requiere registro manual pendiente, muestra el estado claramente
    sin inventar enlaces.
    """
    data = load_fintech_affiliates()
    programs = data.get("programs") or []
    if not programs:
        return ""
    if lang == "en":
        title = "Receive USD from LATAM"
        guide_cta = "Compare fees & net calculator (MX/CO/AR/CL/PE)"
        guide_url = "/cobrar-usd-latam/"
        disclosure = data.get("disclosure_en") or (
            "Affiliate disclosure: some links may earn a commission at no extra cost to you."
        )
        pending_label = "Affiliate link pending manual signup"
        cta_label = "Open account"
    else:
        title = "Cobra tus USD desde LATAM"
        guide_cta = "Comparativa y calculadora de neto (MX/CO/AR/CL/PE)"
        guide_url = "/cobrar-usd-latam/"
        disclosure = data.get("disclosure_es") or (
            "Divulgación de afiliados: algunos enlaces pueden generar comisión sin costo extra para ti."
        )
        pending_label = "Enlace de afiliado pendiente de registro manual"
        cta_label = "Ver sitio oficial"

    cards = []
    for p in programs:
        countries = ", ".join(p.get("countries") or [])
        aff_url = (p.get("affiliate_url") or "").strip()
        if aff_url:
            action_html = (
                f'<a class="btn btn--ghost" href="{html.escape(aff_url, quote=True)}" '
                f'target="_blank" rel="noopener sponsored">{html.escape(cta_label)}</a>'
            )
        else:
            official_url = (p.get("official_url") or "").strip()
            action_html = (
                f'<span class="section-meta" style="display:block;font-size:12px;">'
                f'{html.escape(pending_label)}</span>'
                + (
                    f'<a href="{html.escape(official_url, quote=True)}" target="_blank" '
                    f'rel="noopener" style="font-size:13px;">{html.escape(cta_label)} →</a>'
                    if official_url else ""
                )
            )
        cards.append(
            '<div class="card" style="padding:14px;">'
            f'<strong>{html.escape(p.get("name", ""))}</strong> '
            f'<span class="section-meta" style="font-size:12px;">({html.escape(countries)})</span>'
            f'<p style="margin:6px 0;font-size:13px;opacity:.85;">{html.escape(p.get("best_for", ""))}</p>'
            f"{action_html}"
            "</div>"
        )
    return (
        f'<aside class="fintech-affiliate-block" data-context="{html.escape(context, quote=True)}" '
        'style="margin-top:20px;padding:16px;border:1px solid var(--border,#ddd);border-radius:12px;">'
        f'<h3 style="margin:0 0 8px;">{html.escape(title)}</h3>'
        f'<p style="margin:0 0 12px;font-size:13px;opacity:.8;"><strong>{html.escape(disclosure)}</strong></p>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;">'
        + "".join(cards)
        + "</div>"
        f'<p style="margin:12px 0 0;font-size:14px;"><a href="{guide_url}?utm_source={html.escape(context, quote=True)}&amp;utm_medium=fintech">'
        f"{html.escape(guide_cta)} →</a></p>"
        "</aside>"
    )


def pay_terms_html(platform: dict[str, Any] | None, lang: str = "es") -> str:
    """Bloque "Cómo te pagan" (T-PAYTAB) para la ficha de una plataforma.

    Medio, frecuencia y día de pago desde el catálogo, solo con datos
    documentados: lo no publicado se dice así en vez de inventarlo.
    Enlaza a la tabla completa del directorio de plataformas. Sin cifras
    de paga: esto habla de cómo y cuándo se cobra, no de cuánto.
    """
    if platform is None:
        return ""
    if lang == "en":
        title = "How you get paid"
        method_label = "Method"
        frequency_label = "Frequency"
        day_label = "Pay day"
        unpublished = "Not published"
        table_link = "See the pay table for all platforms"
        table_url = "/en/platforms/#pay-table"
        method = platform.get("pay_method_en") or None
        frequency = platform.get("pay_frequency_en") or None
        day = platform.get("pay_day_en") or None
    else:
        title = "Cómo te pagan"
        method_label = "Medio"
        frequency_label = "Frecuencia"
        day_label = "Día de pago"
        unpublished = "No publicado"
        table_link = "Ver la tabla de cobro de todas las plataformas"
        table_url = "/plataformas/#tabla-cobro"
        method = platform.get("pay_method") or None
        frequency = platform.get("pay_frequency") or None
        day = platform.get("pay_day") or None
    items = "".join(
        '<div class="stat-item">'
        f'<dt class="stat-label">{html.escape(label)}</dt>'
        f'<dd class="stat-value">{html.escape(value or unpublished)}</dd>'
        "</div>"
        for label, value in (
            (method_label, method),
            (frequency_label, frequency),
            (day_label, day),
        )
    )
    # Loop 27 dic 2026: con método registrado, salida a /por-pago/
    # agrupado y a la guía de cobro desde México (aitrainers.jobs
    # muestra métodos por plataforma en su página de México).
    extra_links = ""
    if method and lang == "es":
        extra_links = (
            ' · <a href="/por-pago/?utm_source=plataforma'
            '&amp;utm_medium=cobro">Plataformas agrupadas por método</a>'
            ' · <a href="/cobrar-usd-latam/?utm_source=plataforma'
            '&amp;utm_medium=cobro">Calculadora de neto MX/CO/AR/CL/PE</a>'
            ' · <a href="/guias/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos'
            '?utm_source=plataforma&amp;utm_medium=cobro">'
            "Cómo cobras desde México</a>"
        )
    elif method:
        extra_links = (
            ' · <a href="/cobrar-usd-latam/?utm_source=platform'
            '&amp;utm_medium=pay">USD net calculator (LATAM)</a>'
            ' · <a href="/en/guides/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos'
            '?utm_source=platform&amp;utm_medium=pay">'
            "How you get paid from Mexico</a>"
        )
    fintech_block = fintech_affiliate_block_html(lang=lang, context="plataforma")
    return (
        '<section class="section detail-related" aria-labelledby="titulo-cobro">'
        '<div class="container">'
        '<div class="section-header">'
        f'<h2 class="section-title" id="titulo-cobro">{title}</h2>'
        "</div>"
        f'<dl class="hero-stats" aria-label="{html.escape(title, quote=True)}">'
        f"{items}"
        "</dl>"
        f'<p class="section-note"><a href="{table_url}">{table_link}</a>'
        f"{extra_links}</p>"
        f"{fintech_block}"
        "</div></section>"
    )


def pay_terms_table_html(platforms: list[dict[str, Any]], lang: str = "es") -> str:
    """Tabla de cobro por plataforma (T-PAYTAB) para el directorio.

    Medio, frecuencia y día de pago desde el catálogo; lo no documentado
    se marca "No publicado" en vez de inventarse. Sin cifras de paga.
    """
    if lang == "en":
        title = "How each platform pays"
        anchor = "pay-table"
        col_platform = "Platform"
        col_method = "Method"
        col_frequency = "Frequency"
        col_day = "Pay day"
        unpublished = "Not published"
        note = (
            "Method and frequency come from each platform's official FAQ "
            "and public reference listings. When a detail is not "
            "published, the table says so. Terms can change: confirm them "
            "on the platform before applying."
        )
    else:
        title = "Cómo cobra cada plataforma"
        anchor = "tabla-cobro"
        col_platform = "Plataforma"
        col_method = "Medio"
        col_frequency = "Frecuencia"
        col_day = "Día de pago"
        unpublished = "No publicado"
        note = (
            "Medio y frecuencia según las FAQ oficiales de cada plataforma "
            "y fichas públicas de referencia. Cuando un dato no está "
            "publicado, la tabla lo dice. Las condiciones pueden cambiar: "
            "confírmalas en la plataforma antes de postularte."
        )
    rows = ""
    for p in platforms:
        if lang == "en":
            detail_url = f"/en/platforms/{p['id']}"
            method = p.get("pay_method_en") or None
            frequency = p.get("pay_frequency_en") or None
            day = p.get("pay_day_en") or None
        else:
            detail_url = f"/plataformas/{p['id']}"
            method = p.get("pay_method") or None
            frequency = p.get("pay_frequency") or None
            day = p.get("pay_day") or None
        rows += (
            "<tr>"
            f'<td><a href="{html.escape(detail_url, quote=True)}">{html.escape(p["name"])}</a></td>'
            f"<td>{html.escape(method or unpublished)}</td>"
            f"<td>{html.escape(frequency or unpublished)}</td>"
            f"<td>{html.escape(day or unpublished)}</td>"
            "</tr>"
        )
    table = (
        '<div class="table-scroll">'
        '<table class="calc-table">'
        "<thead><tr>"
        f"<th>{html.escape(col_platform)}</th>"
        f"<th>{html.escape(col_method)}</th>"
        f"<th>{html.escape(col_frequency)}</th>"
        f"<th>{html.escape(col_day)}</th>"
        "</tr></thead>"
        f"<tbody>{rows}</tbody>"
        "</table>"
        "</div>"
        f'<p class="section-note">{html.escape(note)}</p>'
    )
    if lang == "es":
        # Compresión 390px (AntiGravity 20 dic): la tabla repetía
        # /por-pago/ al final del directorio; colapsada, con enlace
        # a la vista agrupada. EN no tiene /por-pago/: queda abierta.
        return (
            f'<section class="section" aria-labelledby="{anchor}">'
            '<div class="container">'
            f'<details class="pay-table-details" id="{anchor}">'
            f"<summary>{html.escape(title)} · ver tabla</summary>"
            '<p class="section-meta"><a href="/por-pago/'
            '?utm_source=plataformas&amp;utm_medium=tabla-cobro">'
            "Ver agrupado por método →</a></p>"
            f"{table}</details>"
            "</div></section>"
        )
    return (
        f'<section class="section" aria-labelledby="{anchor}">'
        '<div class="container">'
        '<div class="section-header">'
        f'<h2 class="section-title" id="{anchor}">{html.escape(title)}</h2>'
        "</div>"
        f"{table}"
        "</div></section>"
    )


# --- Semáforo de veracidad y estabilidad del rol (auditoría Gemini Top 2) ---
# El color mide CUÁNTA información documentada tiene el rol en esta página,
# no si el rol es confiable ni si la contratación está garantizada. Solo
# hechos de roles.json / platforms.json: paga publicada, elegibilidad desde
# México, proceso de postulación (apply_steps) y duración del proyecto.

SEMAFORO_CHECKS_ES = (
    ("pay", "Paga publicada"),
    ("mexico", "Elegibilidad desde México documentada"),
    ("steps", "Proceso de postulación documentado"),
    ("duration", "Duración del proyecto documentada"),
)
SEMAFORO_CHECKS_EN = (
    ("pay", "Posted pay"),
    ("mexico", "Eligibility from Mexico documented"),
    ("steps", "Application process documented"),
    ("duration", "Project duration documented"),
)
SEMAFORO_LEVEL_ES = {
    "verde": "Información completa",
    "ambar": "Información parcial",
    "rojo": "Información incompleta",
}
SEMAFORO_LEVEL_EN = {
    "verde": "Complete information",
    "ambar": "Partial information",
    "rojo": "Incomplete information",
}


def truth_semaphore(role: dict[str, Any], platform: dict[str, Any] | None) -> tuple[int, list[tuple[str, bool]]]:
    """Puntuación 0-4 de información documentada de un rol.

    Cuatro hechos, todos de roles.json / platforms.json. La duración solo
    cuenta si el rol trae project_duration (hoy solo AnyoneAI lo documenta).
    """
    checks = [
        ("pay", bool(role.get("pay"))),
        ("mexico", role.get("mexico_eligible") is True),
        ("steps", bool(platform and platform.get("apply_steps"))),
        ("duration", bool(role.get("project_duration"))),
    ]
    return sum(1 for _, ok in checks if ok), checks


def semaforo_level(score: int) -> str:
    """Color del semáforo: 4 verde, 3 ámbar, 2 o menos rojo."""
    if score >= 4:
        return "verde"
    if score == 3:
        return "ambar"
    return "rojo"


def semaforo_html(role: dict[str, Any], platform: dict[str, Any] | None, lang: str = "es") -> str:
    """Bloque del semáforo para la ficha de un rol (ES+EN).

    Lista los 4 datos con su estado y deja claro que es según lo
    documentado en la página, nunca una garantía.
    """
    score, checks = truth_semaphore(role, platform)
    level = semaforo_level(score)
    if lang == "en":
        title = "Role truthfulness and stability traffic light"
        level_label = SEMAFORO_LEVEL_EN[level]
        count_label = f"{score} of 4 facts documented"
        ok_label = "Documented"
        no_label = "Not documented"
        note = (
            "Based on what is documented on this page. This is not a guarantee "
            "of hiring, pay, or stability: the platform sets the terms and they "
            "can change."
        )
        checks_labels = dict(SEMAFORO_CHECKS_EN)
    else:
        title = "Semáforo de veracidad y estabilidad del rol"
        level_label = SEMAFORO_LEVEL_ES[level]
        count_label = f"{score} de 4 datos documentados"
        ok_label = "Documentado"
        no_label = "No documentado"
        note = (
            "Según lo documentado en esta página. No es una garantía de "
            "contratación, paga ni estabilidad: las condiciones las pone la "
            "plataforma y pueden cambiar."
        )
        checks_labels = dict(SEMAFORO_CHECKS_ES)
    items = "".join(
        '<li class="semaforo-check--ok">✓ '
        f"{html.escape(checks_labels[key])} · {ok_label}</li>"
        if ok
        else '<li class="semaforo-check--no">✗ '
        f"{html.escape(checks_labels[key])} · {no_label}</li>"
        for key, ok in checks
    )
    return (
        f'<section class="detail-related semaforo semaforo--{level}" aria-labelledby="titulo-semaforo">'
        f'<h2 id="titulo-semaforo">{html.escape(title)}</h2>'
        f'<p class="semaforo-level"><span class="semaforo-dot" aria-hidden="true"></span>'
        f"<strong>{html.escape(level_label)}</strong> · {html.escape(count_label)}</p>"
        f'<ul class="semaforo-checks">{items}</ul>'
        f'<p class="semaforo-note">{html.escape(note)}</p>'
        "</section>"
    )


def semaforo_badge_html(role: dict[str, Any], platform: dict[str, Any] | None, lang: str = "es") -> str:
    """Insignia compacta del semáforo para las tarjetas de rol en listados."""
    score, _ = truth_semaphore(role, platform)
    level = semaforo_level(score)
    label = SEMAFORO_LEVEL_EN[level] if lang == "en" else SEMAFORO_LEVEL_ES[level]
    return (
        f'<p class="semaforo-badge semaforo-badge--{level}">'
        f'<span class="semaforo-dot" aria-hidden="true"></span>{html.escape(label)}</p>'
    )


# --- Mapa de Compatibilidad de Perfil (auditoría Gemini Top 8) ---
# Puntuación transparente: +30 si el tipo del rol es el área elegida,
# +20 si el visitante no tiene experiencia y el rol trae sin_experiencia.
# La dificultad es un filtro duro (None = excluido). La ausencia del flag
# sin_experiencia NUNCA significa que el rol exija experiencia: solo
# significa que no está documentado, y así se dice en la razón.
COMPAT_DIFF_RANK = {"sencilla": 0, "media": 1, "alta": 2}
COMPAT_AREA_POINTS = 30
COMPAT_NOEXP_POINTS = 20
COMPAT_LABELS_ES = (
    (50, "Encaja con tu perfil", "compat-label--alta"),
    (20, "Te puede encajar", "compat-label--media"),
    (0, "Fuera de tu área", "compat-label--baja"),
)
COMPAT_LABELS_EN = (
    (50, "Strong match", "compat-label--alta"),
    (20, "Possible match", "compat-label--media"),
    (0, "Outside your area", "compat-label--baja"),
)


def compat_score(
    role: dict[str, Any],
    area: str | None,
    no_experience: bool,
    max_difficulty: str,
) -> int | None:
    """Puntos de compatibilidad de un rol con un perfil.

    area: tipo elegido (o None / "cualquiera" = sin preferencia).
    Devuelve None si la dificultad del rol supera la máxima elegida.
    """
    if COMPAT_DIFF_RANK[role["difficulty"]] > COMPAT_DIFF_RANK[max_difficulty]:
        return None
    score = 0
    if area and area != "cualquiera" and role.get("type") == area:
        score += COMPAT_AREA_POINTS
    if no_experience and role.get("sin_experiencia"):
        score += COMPAT_NOEXP_POINTS
    return score


def compat_label(score: int, lang: str = "es") -> tuple[str, str]:
    """Etiqueta y clase de compatibilidad por puntos."""
    labels = COMPAT_LABELS_EN if lang == "en" else COMPAT_LABELS_ES
    for minimum, label, css_class in labels:
        if score >= minimum:
            return label, css_class
    return labels[-1][1], labels[-1][2]


def compat_reasons(role: dict[str, Any], area: str | None, no_experience: bool, lang: str = "es") -> list[tuple[str, str]]:
    """Razones de compatibilidad de un rol, solo con hechos documentados.

    Devuelve (clave, texto). La clave «none» se usa cuando el rol puntúa 0
    con las etiquetas activas; el JS decide qué razones se muestran.
    """
    reasons: list[tuple[str, str]] = []
    type_label = role.get("type_en") or role["type"] if lang == "en" else role["type"]
    if area and area != "cualquiera" and role.get("type") == area:
        reasons.append(("area", f"De tu área: {type_label}" if lang == "es" else f"In your area: {type_label}"))
    if no_experience:
        if role.get("sin_experiencia"):
            reasons.append(("noexp", "Marcado como apto sin experiencia" if lang == "es" else "Marked as suitable with no experience"))
        else:
            reasons.append(("noexp-unknown", "No documentado si exige experiencia: revisa la ficha del rol" if lang == "es" else "Not documented whether it requires experience: check the role page"))
    return reasons


def compat_role_card_html(
    template: str, role: dict[str, Any], platform: dict[str, Any] | None, lang: str = "es"
) -> str:
    """Tarjeta de rol para el mapa de compatibilidad.

    Reutiliza la tarjeta estándar (misma paga, semáforo y botón de
    aplicar) dentro de un envoltorio con los data-* que lee el JS para
    ordenar y etiquetar. Las razones se renderizan todas y el JS muestra
    solo las que aplican a las respuestas; sin JS la lista queda oculta
    y la página sigue mostrando los roles ordenados por paga.
    """
    pay_top = parse_pay_top(role.get("pay"))
    # Se pre-renderizan TODAS las razones posibles: se pasa el propio
    # tipo como área elegida y no_experience=True para que existan las
    # líneas «area», «noexp» y «noexp-unknown»; el JS muestra solo las
    # que aplican a las respuestas reales (o ninguna, sin JS).
    reasons = compat_reasons(role, role.get("type"), True, lang)
    none_text = (
        "No coincide con tu área ni con tu experiencia"
        if lang == "es" else "Doesn't match your area or your experience"
    )
    reasons_html = "\n".join(
        f'<li data-reason="{key}">{html.escape(text)}</li>' for key, text in reasons
    )
    reasons_html += f'\n<li data-reason="none">{html.escape(none_text)}</li>'
    card = render_role_card(template, role, platform, lang)
    return (
        f'<div class="compat-item" data-type="{html.escape(role["type"], quote=True)}" '
        f'data-difficulty="{html.escape(role["difficulty"], quote=True)}" '
        f'data-sin-experiencia="{"true" if role.get("sin_experiencia") else "false"}" '
        f'data-pay-top="{pay_top if pay_top is not None else ""}" '
        f'data-title="{html.escape(role["title"], quote=True)}">'
        '<p class="compat-label" hidden></p>'
        f"{card}"
        f'<ul class="compat-reasons" hidden>\n{reasons_html}\n</ul>'
        "</div>"
    )


def compat_question_html(question: str, choices: list[tuple[str, str]], legend: str, default: str = "") -> str:
    """Grupo de respuestas del cuestionario (chips como los filtros).

    La opción con value == default arranca activa (normalmente
    «Cualquiera», salvo en dificultad máxima, que arranca en «alta»).
    El JS lee data-question y el value del botón.
    """
    buttons = []
    for value, label in choices:
        pressed = "true" if value == default else "false"
        active_class = " chip--active" if value == default else ""
        buttons.append(
            f'<button class="chip{active_class}" type="button" value="{html.escape(value, quote=True)}" '
            f'aria-pressed="{pressed}">{html.escape(label)}</button>'
        )
    return (
        f'<fieldset class="compat-question" data-question="{html.escape(question, quote=True)}">'
        f"<legend>{html.escape(legend)}</legend>"
        f'<div class="chips-list">{"".join(buttons)}</div>'
        "</fieldset>"
    )


# --- Simulador de pruebas/entrevistas (auditoría Gemini Top 9) ---
# Ejercicio A: rúbrica de la guía de Academia
# data/academia/como-leer-una-rubrica-de-evaluacion.md (fidelidad: no
# inventar nada; cobertura: todos los puntos clave; brevedad: menos de 100
# palabras; «los criterios no se compensan entre sí»). El texto a resumir y
# las dos respuestas de ejemplo son creados para entrenar, no son preguntas
# reales de ninguna plataforma. Ejercicio B: guía
# data/academia/que-es-un-golden-response-y-como-escribirlo.md (instrucción,
# 5 puntos de la anatomía, ejemplo mala vs. buena). Sección C: solo
# platforms.json (test_prep / apply_steps); el reparto proceso / evalúan /
# consejos son índices sobre esos ítems, nunca texto nuevo. Diseño completo
# en docs/SIMULADOR_PRUEBA.md.
SIMULADOR_TEXTO = {
    "es": (
        "Entrenar IA es escribir respuestas de referencia, evaluar las "
        "respuestas de un modelo y crear rúbricas que digan qué es una "
        "buena respuesta. El trabajo se hace por internet, desde casa, y "
        "se cobra por hora o por tarea. Para entrar hay que pasar una "
        "entrevista o una evaluación, y las plataformas revisan el trabajo "
        "con criterios escritos antes de pagarlo."
    ),
    "en": (
        "Training AI means writing reference answers, evaluating a "
        "model's answers, and creating rubrics that say what a good "
        "answer is. The work is done online, from home, and paid by the "
        "hour or by task. To get in you have to pass an interview or an "
        "assessment, and platforms review the work against written "
        "criteria before paying."
    ),
}
SIMULADOR_CRITERIOS = {
    "es": (
        ("fidelidad", "Fidelidad", "No inventar nada."),
        ("cobertura", "Cobertura", "Todos los puntos clave."),
        ("brevedad", "Brevedad", "Menos de 100 palabras."),
    ),
    "en": (
        ("fidelidad", "Fidelity", "Do not invent anything."),
        ("cobertura", "Coverage", "All the key points."),
        ("brevedad", "Brevity", "Under 100 words."),
    ),
}
# Respuestas de ejemplo creadas para entrenar. La buena cumple los 3
# criterios (53 palabras ES / 49 EN); la mala inventa un dato («200 dólares
# por hora desde el primer día, sin entrevista y sin revisión») y omite
# puntos clave, pero es breve (41 palabras): enseña que los criterios no se
# compensan.
SIMULADOR_RESPUESTAS = {
    "es": (
        {
            "id": "respuesta-buena",
            "titulo": "Respuesta 1",
            "texto": (
                "Entrenar IA es escribir respuestas de referencia, evaluar "
                "las respuestas de un modelo y crear rúbricas. El trabajo "
                "es por internet, desde casa, y se cobra por hora o por "
                "tarea. Para entrar hay que pasar una entrevista o una "
                "evaluación, y las plataformas revisan el trabajo con "
                "criterios escritos antes de pagarlo."
            ),
            "feedback": {
                "fidelidad": "Cumple: no inventa nada; todo lo que dice está en el texto.",
                "cobertura": "Cumple: cubre los tres puntos clave: qué es entrenar IA, cómo y dónde se trabaja, y cómo se entra y se revisa el trabajo.",
                "brevedad": "Cumple: 53 palabras, menos de 100.",
            },
        },
        {
            "id": "respuesta-mala",
            "titulo": "Respuesta 2",
            "texto": (
                "Entrenar IA es escribir respuestas y evaluar modelos. Se "
                "trabaja desde casa y se cobra por hora. Desde el primer "
                "día se ganan 200 dólares por hora, sin entrevista y sin "
                "que nadie revise nada: el dinero llega solo por registrarse."
            ),
            "feedback": {
                "fidelidad": "No cumple: inventa que se ganan 200 dólares por hora desde el primer día, sin entrevista y sin revisión. Nada de eso está en el texto. La guía dice que un resumen que inventa un dato falla en fidelidad, aunque cubra todo lo demás.",
                "cobertura": "No cumple: omite las rúbricas, el cobro por tarea y que el trabajo se revisa con criterios escritos antes de pagarlo.",
                "brevedad": "Cumple: 41 palabras, menos de 100. Pero la guía avisa: los criterios no se compensan; fallar en fidelidad y cobertura no se arregla siendo breve.",
            },
        },
    ),
    "en": (
        {
            "id": "respuesta-buena",
            "titulo": "Answer 1",
            "texto": (
                "Training AI means writing reference answers, evaluating "
                "a model's answers, and creating rubrics. The work is "
                "online, from home, and paid by the hour or by task. To "
                "get in you have to pass an interview or an assessment, "
                "and platforms review the work against written criteria "
                "before paying."
            ),
            "feedback": {
                "fidelidad": "Meets it: it invents nothing; everything it says is in the text.",
                "cobertura": "Meets it: it covers the three key points: what training AI is, how and where the work happens, and how you get in and how the work is reviewed.",
                "brevedad": "Meets it: 49 words, under 100.",
            },
        },
        {
            "id": "respuesta-mala",
            "titulo": "Answer 2",
            "texto": (
                "Training AI means writing answers and evaluating models. "
                "You work from home and get paid by the hour. From day "
                "one you earn 200 dollars an hour, with no interview and "
                "nobody reviewing anything: the money arrives just for "
                "signing up."
            ),
            "feedback": {
                "fidelidad": "Does not meet it: it invents earning 200 dollars an hour from day one, with no interview and no review. None of that is in the text. The guide says a summary that invents a fact fails on fidelity, even if it covers everything else.",
                "cobertura": "Does not meet it: it leaves out rubrics, pay per task, and that the work is reviewed against written criteria before paying.",
                "brevedad": "Meets it: 41 words, under 100. But the guide warns: criteria do not compensate each other; failing fidelity and coverage is not fixed by being brief.",
            },
        },
    ),
}
SIMULADOR_RUBRICA_ESPERADA = {
    "respuesta-buena": {"fidelidad": True, "cobertura": True, "brevedad": True},
    "respuesta-mala": {"fidelidad": False, "cobertura": False, "brevedad": True},
}
SIMULADOR_GOLDEN_INSTRUCCION = {
    "es": "Explica en dos frases cómo hacer un presupuesto mensual.",
    "en": "Explain in two sentences how to make a monthly budget.",
}
SIMULADOR_GOLDEN_PUNTOS = {
    "es": (
        "Responde lo pedido",
        "Datos correctos",
        "Completa",
        "Clara y directa",
        "Con el tono y formato pedidos",
    ),
    "en": (
        "Answers what was asked",
        "Correct facts",
        "Complete",
        "Clear and direct",
        "With the tone and format requested",
    ),
}
# Ejemplo mala vs. buena de la guía de golden responses (ES textual; EN
# traducción del mismo ejemplo).
SIMULADOR_GOLDEN_MALA = {
    "es": (
        "«Hacer un presupuesto es muy importante para tus finanzas y te "
        "ayuda a organizarte mejor en la vida. Mucha gente no lo hace y "
        "luego se pregunta en qué se le fue el dinero, por eso es bueno "
        "empezar cuanto antes con esta práctica tan útil.»"
    ),
    "en": (
        "“Making a budget is very important for your finances and helps "
        "you organize yourself better in life. Many people don't do it "
        "and then wonder where their money went, so it's good to start as "
        "soon as possible with this very useful practice.”"
    ),
}
SIMULADOR_GOLDEN_BUENA = {
    "es": (
        "«Primero anota todo lo que ganas en el mes y luego lista todos "
        "tus gastos, del más grande al más pequeño. Aparta un porcentaje "
        "fijo para ahorro antes de gastar en lo demás, y lo que queda es "
        "lo que puedes gastar sin pasarte.»"
    ),
    "en": (
        "“First write down everything you earn in the month, then list "
        "all your expenses, from largest to smallest. Set aside a fixed "
        "percentage for savings before spending on anything else, and "
        "what is left is what you can spend without going over.”"
    ),
}
# (platform_id, fuente, proceso_idx | None (= todos), evalua_idx,
# consejos_idx, guia_override). Fuente «test_prep» para las 5 con proceso
# documentado ahí; «apply_steps» para outlier, dataannotation y
# remoexperts. RemoExperts no la nombra el brief, pero su apply_steps
# documenta un examen de entrada y tiene guía: entra como octava tarjeta
# (docs/SIMULADOR_PRUEBA.md).
SIMULADOR_TARJETAS = (
    ("mercor", "test_prep", (0, 2, 3), (), (1,), None),
    ("alignerr", "test_prep", (0, 1, 2), (3,), (4,), None),
    ("micro1", "test_prep", (0,), (1,), (2, 3), None),
    ("terac", "test_prep", (0,), (1,), (2, 3), None),
    ("anyoneai", "test_prep", (0, 1), (3,), (2,), None),
    ("outlier", "apply_steps", None, (), (), "comparativa-roles-sencillos-outlier-dataannotation-telus"),
    ("dataannotation", "apply_steps", None, (), (), "guia-dataannotation-starter-assessment"),
    ("remoexperts", "apply_steps", None, (), (), "guia-remoexperts-examen-entrada"),
)
# Qué evalúan cuando el campo no lo dice: se nombra lo que sí describen
# los pasos y se aclara que no está documentado qué miden exactamente.
SIMULADOR_EVALUA_FALLBACK = {
    "es": {
        "mercor": (
            "No está documentado qué evalúan exactamente: la ficha describe "
            "los pasos (registro, postulación de un clic y, en algunos "
            "roles, entrevista en video, evaluación o verificación de "
            "identidad), no los criterios."
        ),
        "outlier": (
            "Screenings de habilidad y verificación de identidad; el "
            "onboarding toma de 30 a 90 minutos. No está documentado qué "
            "miden exactamente los screenings."
        ),
        "dataannotation": (
            "La Starter Assessment (alrededor de 1 hora; las "
            "especializadas, 1 a 2 horas). No está documentado qué mide "
            "exactamente."
        ),
        "remoexperts": (
            "Examen de entrada (15 a 20 minutos) y verificación de "
            "identidad con Persona. No está documentado qué mide "
            "exactamente el examen."
        ),
    },
    "en": {
        "mercor": (
            "It is not documented what exactly they assess: the listing "
            "describes the steps (sign-up, one-click application and, for "
            "some roles, a video interview, an assessment, or an identity "
            "check), not the criteria."
        ),
        "outlier": (
            "Skill screenings and identity verification; onboarding takes "
            "30 to 90 minutes. It is not documented what exactly the "
            "screenings measure."
        ),
        "dataannotation": (
            "The Starter Assessment (about 1 hour; specialized ones, 1 to "
            "2 hours). It is not documented what exactly it measures."
        ),
        "remoexperts": (
            "Entry exam (15 to 20 minutes) and identity verification with "
            "Persona. It is not documented what exactly the exam measures."
        ),
    },
}
SIMULADOR_CONSEJOS_FALLBACK = {
    "es": "Sin consejos documentados en la ficha: consulta la guía enlazada.",
    "en": "No documented tips in the listing: see the linked guide.",
}


def simulador_contar_palabras(texto: str) -> int:
    """Palabras de un texto (separadas por espacios en blanco)."""
    return len(texto.split())


def simulador_evaluar_rubrica(respuesta_id: str, elecciones: dict[str, bool]) -> dict[str, bool]:
    """Si la puntuación del visitante coincide con la esperada, por criterio.

    elecciones: {criterio: True si marcó «Cumple»}. Falta de elección
    cuenta como no coincidente. Espejo en JS (window.__trabajaiaSimulador).
    """
    esperado = SIMULADOR_RUBRICA_ESPERADA.get(respuesta_id, {})
    return {criterio: elecciones.get(criterio) == valor for criterio, valor in esperado.items()}


def simulador_rubrica_html(lang: str = "es") -> str:
    """Ejercicio A: texto a resumir + rúbrica + 2 respuestas puntuables.

    La retroalimentación se pre-renderiza oculta (hidden): sin JS el
    contenido sigue legible en la página y el JS solo la revela al puntuar.
    """
    cumple = "Cumple" if lang == "es" else "Meets it"
    no_cumple = "No cumple" if lang == "es" else "Does not meet it"
    palabras_label = "palabras" if lang == "es" else "words"
    piezas: list[str] = []
    piezas.append(
        f'<blockquote class="sim-texto"><p>{html.escape(SIMULADOR_TEXTO[lang])}</p></blockquote>'
    )
    piezas.append(
        "<ul class=\"sim-criterios\">"
        + "".join(
            f"<li><strong>{html.escape(nombre)}</strong> — {html.escape(descripcion)}</li>"
            for _, nombre, descripcion in SIMULADOR_CRITERIOS[lang]
        )
        + "</ul>"
    )
    for respuesta in SIMULADOR_RESPUESTAS[lang]:
        n_palabras = simulador_contar_palabras(respuesta["texto"])
        criterios_html = []
        for clave, nombre, descripcion in SIMULADOR_CRITERIOS[lang]:
            criterios_html.append(
                f'<div class="sim-criterio" data-respuesta="{html.escape(respuesta["id"], quote=True)}" '
                f'data-criterio="{html.escape(clave, quote=True)}">'
                f"<p><strong>{html.escape(nombre)}</strong> — {html.escape(descripcion)}</p>"
                '<div class="chips-list">'
                f'<button class="chip" type="button" data-valor="si" aria-pressed="false">{html.escape(cumple)}</button>'
                f'<button class="chip" type="button" data-valor="no" aria-pressed="false">{html.escape(no_cumple)}</button>'
                "</div>"
                '<p class="sim-resultado" aria-live="polite" hidden></p>'
                f'<p class="sim-feedback" hidden>{html.escape(respuesta["feedback"][clave])}</p>'
                "</div>"
            )
        piezas.append(
            f'<article class="sim-respuesta" id="sim-{html.escape(respuesta["id"], quote=True)}">'
            f"<h3>{html.escape(respuesta['titulo'])}</h3>"
            f"<p>{html.escape(respuesta['texto'])}</p>"
            f'<p class="sim-palabras">{n_palabras} {palabras_label}</p>'
            + "".join(criterios_html)
            + "</article>"
        )
    return "\n".join(piezas)


def simulador_golden_html(lang: str = "es") -> str:
    """Ejercicio B: instrucción + textarea + auto-revisión de 5 puntos."""
    puntos_html = "".join(
        f'<label class="sim-check-label"><input type="checkbox" class="sim-check"> {html.escape(punto)}</label>'
        for punto in SIMULADOR_GOLDEN_PUNTOS[lang]
    )
    mala_label = "Mala respuesta" if lang == "es" else "Bad answer"
    buena_label = "Buena respuesta" if lang == "es" else "Good answer"
    mala_porque = (
        "Falla en todo: no explica cómo se hace, repite lo obvio y gasta las dos frases sin decir nada."
        if lang == "es"
        else "It fails on everything: it does not explain how to do it, it repeats the obvious, and it spends both sentences saying nothing."
    )
    buena_porque = (
        "Responde lo pedido, en dos frases, con pasos concretos y sin inventar nada."
        if lang == "es"
        else "It answers what was asked, in two sentences, with concrete steps and without inventing anything."
    )
    estado_inicial = (
        "Marca los puntos que cumple tu respuesta."
        if lang == "es"
        else "Check the points your answer meets."
    )
    return (
        f'<p class="sim-instruccion">{html.escape(SIMULADOR_GOLDEN_INSTRUCCION[lang])}</p>'
        '<label class="sim-textarea-label" for="simulador-golden-texto">'
        + ("Tu respuesta" if lang == "es" else "Your answer")
        + "</label>"
        '<textarea id="simulador-golden-texto" rows="4"></textarea>'
        '<fieldset class="sim-checklist"><legend>'
        + ("Auto-revisión: marca lo que cumple tu respuesta" if lang == "es" else "Self-check: mark what your answer meets")
        + "</legend>"
        + puntos_html
        + "</fieldset>"
        f'<p class="sim-estado" id="simulador-golden-estado" aria-live="polite">{html.escape(estado_inicial)}</p>'
        '<div class="sim-ejemplos">'
        f"<h3>{html.escape(mala_label)}</h3>"
        f"<p>{html.escape(SIMULADOR_GOLDEN_MALA[lang])}</p>"
        f"<p>{html.escape(mala_porque)}</p>"
        f"<h3>{html.escape(buena_label)}</h3>"
        f"<p>{html.escape(SIMULADOR_GOLDEN_BUENA[lang])}</p>"
        f"<p>{html.escape(buena_porque)}</p>"
        "</div>"
    )


def simulador_tarjetas_html(
    platform_by_id: dict[str, dict[str, Any]], posts_by_slug: dict[str, dict[str, Any]], lang: str = "es"
) -> str:
    """Sección C: una tarjeta por plataforma con proceso documentado.

    Qué pasa = ítems de test_prep / apply_steps; qué evalúan y consejos =
    los ítems clasificados por SIMULADOR_TARJETAS; si no hay ítem que lo
    diga, la línea honesta de SIMULADOR_EVALUA_FALLBACK /
    SIMULADOR_CONSEJOS_FALLBACK. La guía enlazada existe en data/posts
    (y en data/posts_en para EN): los tests lo comprueban.
    """
    que_pasa = "Qué pasa" if lang == "es" else "What happens"
    que_evaluan = "Qué evalúan" if lang == "es" else "What they assess"
    consejos = "Consejos" if lang == "es" else "Tips"
    guia_label = "Guía" if lang == "es" else "Guide"
    tarjetas: list[str] = []
    for platform_id, fuente, proceso_idx, evalua_idx, consejos_idx, guia_override in SIMULADOR_TARJETAS:
        platform = platform_by_id[platform_id]
        items = platform.get(fuente if lang == "es" else f"{fuente}_en") or platform.get(fuente) or []
        if proceso_idx is None:
            proceso = list(items)
        else:
            proceso = [items[i] for i in proceso_idx]
        proceso_html = "".join(f"<li>{html.escape(paso)}</li>" for paso in proceso)
        if evalua_idx:
            evalua_html = "<ul>" + "".join(
                f"<li>{html.escape(items[i])}</li>" for i in evalua_idx
            ) + "</ul>"
        else:
            evalua_html = f"<p>{html.escape(SIMULADOR_EVALUA_FALLBACK[lang][platform_id])}</p>"
        if consejos_idx:
            consejos_html = "<ul>" + "".join(
                f"<li>{html.escape(items[i])}</li>" for i in consejos_idx
            ) + "</ul>"
        else:
            consejos_html = f"<p>{html.escape(SIMULADOR_CONSEJOS_FALLBACK[lang])}</p>"
        slug = guia_override or platform.get("test_prep_guide")
        guia = posts_by_slug.get(slug, {})
        guia_titulo = guia.get("title") or slug
        guia_href = (
            f"/en/guides/{slug}/" if lang == "en" else f"/guias/{slug}/"
        )
        tarjetas.append(
            f'<article class="sim-card" data-platform="{html.escape(platform_id, quote=True)}">'
            f"<h3>{html.escape(platform['name'])}</h3>"
            f"<h4>{html.escape(que_pasa)}</h4><ol>{proceso_html}</ol>"
            f"<h4>{html.escape(que_evaluan)}</h4>{evalua_html}"
            f"<h4>{html.escape(consejos)}</h4>{consejos_html}"
            f'<p><a href="{html.escape(guia_href, quote=True)}">{html.escape(guia_label)}: {html.escape(guia_titulo)} →</a></p>'
            "</article>"
        )
    return "\n".join(tarjetas)


# --- Índice de Saturación y Ritmo de Proyectos por plataforma ---
# Auditoría Gemini, idea 8 de «la siguiente ola» (TrabajaIA): por
# plataforma, cuántos roles abiertos hay publicados en TrabajaIA, cuántos
# son nuevos en los últimos 30 días (first_seen) y cuándo se vio el rol
# más reciente. El índice mide SOLO lo publicado en TrabajaIA: no es el
# volumen total de proyectos de la plataforma, ni una probabilidad de
# contratación, ni una tasa estable (la ventana de observación es corta:
# el rastreo empezó el 25 nov 2026). Plataformas sin roles publicados se
# muestran como «Sin roles publicados», sin estimar nada.
SATURACION_VENTANA_DIAS = 30


def saturacion_por_plataforma(
    platforms: list[dict[str, Any]], open_roles: list[dict[str, Any]], today: date | None = None
) -> list[dict[str, Any]]:
    """Filas del índice de saturación, una por plataforma.

    Cada fila: platform, roles_abiertos, nuevos_30d (first_seen dentro de
    los últimos SATURACION_VENTANA_DIAS días), ultimo_rol (first_seen más
    reciente o None) y dias_desde_ultimo (o None). Orden: roles abiertos
    desc, desempate por rol más reciente, luego nombre. Solo roles con
    status «open» (open_roles ya los filtra: abiertos + elegibles desde
    México + plataforma activa).
    """
    ref = today or hoy_mexico()
    corte = ref - timedelta(days=SATURACION_VENTANA_DIAS)
    por_plataforma: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for role in open_roles:
        por_plataforma[role["platform_id"]].append(role)
    filas: list[dict[str, Any]] = []
    for platform in platforms:
        roles = por_plataforma.get(platform["id"], [])
        if roles:
            ultimo = max(r["first_seen"] for r in roles)
            filas.append(
                {
                    "platform": platform,
                    "roles_abiertos": len(roles),
                    "nuevos_30d": sum(
                        1 for r in roles if r["first_seen"] >= corte.isoformat()
                    ),
                    "ultimo_rol": ultimo,
                    "dias_desde_ultimo": (ref - date.fromisoformat(ultimo)).days,
                }
            )
        else:
            filas.append(
                {
                    "platform": platform,
                    "roles_abiertos": 0,
                    "nuevos_30d": 0,
                    "ultimo_rol": None,
                    "dias_desde_ultimo": None,
                }
            )
    # Orden estable en tres pasadas: nombre, rol más reciente desc
    # (sin roles al final), roles abiertos desc.
    filas.sort(key=lambda f: f["platform"]["name"].casefold())
    filas.sort(key=lambda f: f["ultimo_rol"] or "", reverse=True)
    filas.sort(key=lambda f: f["roles_abiertos"], reverse=True)
    return filas


def saturacion_dias_label(dias: int | None, lang: str = "es") -> str:
    """«Hace N días» / «Hoy» para los días desde el último rol nuevo."""
    if dias is None:
        return "—"
    if dias <= 0:
        return "Hoy" if lang == "es" else "Today"
    if dias == 1:
        return "Hace 1 día" if lang == "es" else "1 day ago"
    return f"Hace {dias} días" if lang == "es" else f"{dias} days ago"


def saturacion_filas_html(filas: list[dict[str, Any]], lang: str = "es") -> str:
    """Filas <tr> de la tabla del índice, una por plataforma.

    La plataforma enlaza a su ficha; el número de roles abiertos enlaza
    a /empleos/ (o /en/jobs/) filtrado por esa plataforma. Sin roles, la
    fecha del rol más reciente dice «Sin roles publicados» en vez de
    estimar: no se inventa ritmo donde no hay datos.
    """
    rows = []
    for fila in filas:
        platform = fila["platform"]
        pid = platform["id"]
        if lang == "en":
            ficha_url = f"/en/platforms/{pid}"
            roles_url = f"/en/jobs/?platform={pid}"
            ultimo = (
                format_date_en(fila["ultimo_rol"])
                if fila["ultimo_rol"]
                else "No roles published"
            )
        else:
            ficha_url = f"/plataformas/{pid}"
            roles_url = f"/empleos/?platform={pid}"
            ultimo = (
                format_date_es(fila["ultimo_rol"])
                if fila["ultimo_rol"]
                else "Sin roles publicados"
            )
        n_roles = fila["roles_abiertos"]
        if n_roles > 0:
            roles_cell = (
                f'<a href="{html.escape(roles_url, quote=True)}">{n_roles}</a>'
            )
        else:
            roles_cell = "0"
        rows.append(
            f'<tr data-platform="{html.escape(pid, quote=True)}">'
            f'<td><a href="{html.escape(ficha_url, quote=True)}">{html.escape(platform["name"])}</a></td>'
            f"<td>{roles_cell}</td>"
            f"<td>{fila['nuevos_30d']}</td>"
            f"<td>{html.escape(ultimo)}</td>"
            f"<td>{html.escape(saturacion_dias_label(fila['dias_desde_ultimo'], lang))}</td>"
            "</tr>"
        )
    return "\n".join(rows)


# --- Calculadora de ingreso neto real (auditoría Gemini Top 2) ---
# Comisiones documentadas en la guía de pagos
# (data/posts/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos.md):
# PayPal: recibir un pago comercial internacional cuesta 4,45% + US$0,30
# (3,95% + 0,50%), más IVA del 16% sobre la comisión; convertir a pesos
# cuesta 3,5% más IVA. Costo total ~9%. Wise: conversión USD→MXN 0,4%–1%;
# recibir por ACH es gratis. Stripe: sin comisión de cobro documentada en
# la guía (el pago llega en pesos al banco). Impuestos: solo una nota
# general (RESICO 1%–2,5%), nunca una deducción calculada.
PAYPAL_RECEIVE_RATE = 0.0445
PAYPAL_RECEIVE_FIXED_USD = 0.30
PAYPAL_FX_RATE = 0.035
IVA_MX = 0.16
WISE_FX_MIN = 0.004
WISE_FX_MAX = 0.01
PAYMENTS_PER_MONTH = {"Semanal": 4.33, "Quincenal": 2, "Mensual": 1}


def pay_method_options(pay_method: str | None) -> list[str]:
    """Medios de cobro con comisión conocida, del medio documentado.

    Devuelve claves ("stripe" / "paypal" / "wise") en el orden del texto.
    Un medio sin comisión documentada (Airtm, ACH, Dots, Venmo) no genera
    opción: se dice "no publicado", no se inventa.
    """
    if not pay_method:
        return []
    m = pay_method.strip().lower()
    options = []
    if "stripe" in m:
        options.append("stripe")
    if m.startswith("paypal") or " o paypal" in m:
        options.append("paypal")
    if "wise" in m:
        options.append("wise")
    return options


def compute_net(gross_usd: float, method: str, payments_per_month: float | None = None) -> dict[str, Any] | None:
    """Bruto vs neto de un mes, con las comisiones documentadas.

    method: "paypal" | "stripe" | "wise". payments_per_month: pagos al mes
    según la frecuencia documentada (4.33 semanal, 2 quincenal, 1 mensual);
    None si no está publicada: la parte fija (US$0,30 por pago) no se resta
    y se avisa. Devuelve el desglose, o None si el método no tiene comisión
    documentada. La guía lo valida: US$100 por PayPal en un pago dan
    US$94,49 tras la recepción y ~US$90,65 tras la conversión.
    """
    if method == "stripe":
        return {
            "gross": gross_usd, "receive_fee": 0.0, "fixed_fee": 0.0,
            "fixed_included": True, "fx_fee": 0.0,
            "net": gross_usd, "net_min": None, "net_max": None,
        }
    if method == "paypal":
        receive_fee = gross_usd * PAYPAL_RECEIVE_RATE * (1 + IVA_MX)
        fixed_included = payments_per_month is not None
        fixed_fee = (
            PAYPAL_RECEIVE_FIXED_USD * (1 + IVA_MX) * payments_per_month
            if fixed_included else 0.0
        )
        after_receive = gross_usd - receive_fee - fixed_fee
        fx_fee = after_receive * PAYPAL_FX_RATE * (1 + IVA_MX)
        return {
            "gross": gross_usd, "receive_fee": receive_fee, "fixed_fee": fixed_fee,
            "fixed_included": fixed_included, "fx_fee": fx_fee,
            "net": after_receive - fx_fee, "net_min": None, "net_max": None,
        }
    if method == "wise":
        return {
            "gross": gross_usd, "receive_fee": 0.0, "fixed_fee": 0.0,
            "fixed_included": True, "fx_fee": None,
            "net": None,
            "net_min": gross_usd * (1 - WISE_FX_MAX),
            "net_max": gross_usd * (1 - WISE_FX_MIN),
        }
    return None


def role_net_html(role: dict[str, Any], platform: dict[str, Any] | None, lang: str = "es") -> str:
    """Bloque "Bruto vs neto" para la ficha de un rol (ES+EN).

    Base explícita: por cada $100 USD brutos (ítem 1, 5 dic 2026). Nunca
    un mensual inventado: el neto depende de las horas que la plataforma
    realmente pague, así que la tabla muestra lo que descuenta cada medio
    de cobro sobre $100 brutos, con las comisiones documentadas en la
    guía de pagos. Sin medio documentado, no hay cifra de neto: se dice
    "no publicado". El onboarding sin paga (Outlier) se avisa aparte.
    Impuestos: solo una nota general con enlace a /mexico/ (RESICO),
    nunca una deducción calculada.
    """
    pay_top = parse_pay_top(role.get("pay"))
    if pay_top is None:
        return ""
    # Ejemplo con base explícita ($100 brutos): la misma base que valida
    # la guía de pagos (US$100 por PayPal en un pago dan ~US$90,65 netos).
    staged = role.get("first_week_sprint_pay_usd") is not None
    pay_context = role_pay_label(role, lang) if staged else (
        f"top pay {format_currency(pay_top)}/hr" if lang == "en"
        else f"tope {format_currency(pay_top)}/hora"
    )
    gross = 100
    pay_method = platform.get("pay_method") if platform else None
    pay_method_en = platform.get("pay_method_en") if platform else None
    payments_per_month = (
        PAYMENTS_PER_MONTH.get(platform.get("pay_frequency"))
        if platform else None
    )
    options = pay_method_options(pay_method)
    if lang == "en":
        title = "Gross vs net for this role"
        method_col = "Payment method"
        gross_col = "Gross"
        fees_col = "Fees"
        net_col = "Net"
        intro = (
            f"For every <strong>{format_currency(gross)} USD gross</strong> "
            f"({pay_context}). The net depends on "
            "the hours the platform actually pays you and on the payment method."
        )
        method_label = {
            "stripe": "Stripe",
            "paypal": "PayPal",
            "wise": "Wise",
        }
        no_fee = "No collection fee documented"
        receive_label = "Receiving"
        fixed_label = "Fixed fee"
        fx_label = "Conversion"
        fixed_not_included = (
            "Fixed fee US$0.30 per payment not subtracted: "
            "payment frequency not published"
        )
        stripe_note = "No collection fee documented in the pay guide; the payment arrives in pesos to your bank."
        wise_note = "Conversion only (0.4%–1%); receiving by ACH is free."
        no_method = (
            "Payment method not published: this listing does not say how the "
            "platform pays you, so the net cannot be estimated."
        )
        onboarding_label = "Unpaid onboarding"
        fiscal_note = (
            "Taxes: this is before taxes. In Mexico this income is declared; "
            "RESICO applies 1% to 2.5% on what you actually collect. General "
            "information, not tax advice — ask an accountant. "
        )
        fiscal_link_text = "More on the Mexico page"
        guide_link_text = "How you get paid from Mexico (guide)"
        calc_link_text = "Gross vs net calculator"
        guide_url = "/en/guides/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos"
        mexico_url = "/mexico/"
        calc_url = "/en/calculator/"
        method_display = pay_method_en or pay_method or ""
    else:
        title = "Bruto vs neto en este rol"
        method_col = "Medio de cobro"
        gross_col = "Bruto"
        fees_col = "Comisiones"
        net_col = "Neto"
        intro = (
            f"Por cada <strong>{format_currency(gross)} USD brutos</strong> "
            f"({pay_context}). El neto depende de las "
            "horas que la plataforma realmente te pague y del medio de cobro."
        )
        method_label = {
            "stripe": "Stripe",
            "paypal": "PayPal",
            "wise": "Wise",
        }
        no_fee = "Sin comisión de cobro documentada"
        receive_label = "Recepción"
        fixed_label = "Comisión fija"
        fx_label = "Conversión"
        fixed_not_included = (
            "Comisión fija US$0,30 por pago no restada: "
            "frecuencia de pago no publicada"
        )
        stripe_note = "Sin comisión de cobro documentada en la guía; el pago llega en pesos a tu banco."
        wise_note = "Solo conversión (0,4%–1%); recibir por ACH es gratis."
        no_method = (
            "Medio de cobro no publicado: la ficha no dice por dónde te paga "
            "la plataforma, así que no se puede estimar el neto."
        )
        onboarding_label = "Onboarding sin paga"
        fiscal_note = (
            "Impuestos: esto es antes de impuestos. En México el ingreso se "
            "declara; el RESICO aplica de 1% a 2,5% sobre lo cobrado. "
            "Información general, no asesoría fiscal — consulta a un contador. "
        )
        fiscal_link_text = "Más en la página de México"
        guide_link_text = "Cómo te pagan desde México (guía)"
        calc_link_text = "Calculadora de bruto vs neto"
        guide_url = "/guias/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos"
        mexico_url = "/mexico/"
        calc_url = "/calculadora/"
        method_display = pay_method or ""
    rows = ""
    first_fee_pct = None
    for option in options:
        result = compute_net(float(gross), option, payments_per_month)
        if result is None:
            continue
        if first_fee_pct is None:
            net100 = ((result["net_min"] + result["net_max"]) / 2
                      if option == "wise" else result["net"])
            first_fee_pct = max(0.0, min(50.0, 100.0 - net100))
        if option == "stripe":
            fees = f"{no_fee}. {stripe_note}"
            net_display = f"<strong>{format_currency(result['net'])} USD</strong>"
        elif option == "wise":
            fees = wise_note
            net_display = (
                f"<strong>{format_currency(result['net_min'])}–{format_currency(result['net_max'])} USD</strong>"
            )
        else:
            parts = [
                f"{receive_label} {format_currency(result['receive_fee'])}",
            ]
            if result["fixed_included"]:
                parts.append(f"{fixed_label} {format_currency(result['fixed_fee'])}")
            else:
                parts.append(fixed_not_included)
            parts.append(f"{fx_label} {format_currency(result['fx_fee'])}")
            fees = " + ".join(parts)
            net_display = f"<strong>{format_currency(result['net'])} USD</strong>"
        rows += (
            "<tr>"
            f"<td>{html.escape(method_label[option])}</td>"
            f"<td>{format_currency(result['gross'])} USD</td>"
            f"<td>{html.escape(fees)}</td>"
            f"<td>{net_display}</td>"
            "</tr>"
        )
    if not rows:
        body = f"<p>{html.escape(no_method)}</p>"
        if method_display:
            body += (
                '<p class="semaforo-note">'
                f"{html.escape(method_display)}"
                "</p>"
            )
    else:
        body = (
            '<div class="table-scroll"><table class="calc-table">'
            "<thead><tr>"
            f"<th>{html.escape(method_col)}</th>"
            f"<th>{html.escape(gross_col)}</th>"
            f"<th>{html.escape(fees_col)}</th>"
            f"<th>{html.escape(net_col)}</th>"
            "</tr></thead>"
            f"<tbody>{rows}</tbody>"
            "</table></div>"
        )
    onboarding_html = ""
    onboarding = None
    if platform:
        onboarding = platform.get("unpaid_onboarding_en") if lang == "en" else platform.get("unpaid_onboarding")
        if lang == "en" and not onboarding:
            onboarding = platform.get("unpaid_onboarding")
    if onboarding:
        onboarding_html = (
            f'<p><strong>{html.escape(onboarding_label)}:</strong> '
            f"{html.escape(onboarding)}</p>"
        )

    # Mini-calculadora neto MXN en la ficha (19 dic 23:42, Gemini Helio
    # Alto + Astra 6.3): horas/semana (default conservador 10, nunca 40)
    # y comisión total editables; servidor pinta el ejemplo y main.js
    # recalcula. Solo con medio documentado (rows) y tasa MXN: sin medio
    # no se inventa neto. Antes de impuestos, horas no garantizadas.
    mini_html = ""
    rate = mxn_rate()
    if rows and rate and first_fee_pct is not None:
        fee_default = round(first_fee_pct, 1)
        net_mxn_default = int(round(
            pay_top * 10 * 4.33 * (1 - fee_default / 100) * rate))
        if lang == "en":
            mini_title = "Estimate in MXN (before taxes)"
            hours_label = "Hours per week"
            fee_label = "Total collection fee % (editable)"
            mini_note = (
                f"Arithmetic on the published top pay "
                f"({format_currency(pay_top)} USD/hr), 1 USD \u2248 {rate:g} MXN. "
                "Hours can vary by project; not a salary.")
            result_text = f"\u2248 {format_currency(net_mxn_default)} MXN/month estimated"
        else:
            mini_title = "Estimar en MXN (antes de impuestos)"
            hours_label = "Horas por semana"
            fee_label = "Comisión total de cobro % (editable)"
            mini_note = (
                f"Aritmética sobre el tope publicado "
                f"({format_currency(pay_top)} USD/hora), 1 USD \u2248 {rate:g} MXN. "
                "Las horas pueden variar por proyecto; no es un sueldo.")
            result_text = f"\u2248 {format_currency(net_mxn_default)} MXN/mes estimado"
        mini_html = (
            '<div class="mini-neto" data-mini-neto '
            f'data-pay-top="{pay_top:g}" data-mxn-rate="{rate:g}">'
            f"<h3>{html.escape(mini_title)}</h3>"
            '<div class="mini-neto-fields">'
            '<div class="calc-field">'
            f'<label for="mini-neto-horas">{html.escape(hours_label)}</label>'
            '<input type="number" id="mini-neto-horas" data-mini-hours '
            'min="1" max="60" step="1" inputmode="numeric" value="10">'
            "</div>"
            '<div class="calc-field">'
            f'<label for="mini-neto-comision">{html.escape(fee_label)}</label>'
            '<input type="number" id="mini-neto-comision" data-mini-fee '
            f'min="0" max="50" step="0.1" inputmode="decimal" value="{fee_default:g}">'
            "</div></div>"
            '<p class="mini-neto-result" data-mini-result aria-live="polite">'
            f"<strong>{html.escape(result_text)}</strong></p>"
            f'<p class="calc-note">{html.escape(mini_note)}</p>'
            "</div>"
        )
    return (
        '<section class="detail-related" aria-labelledby="titulo-neto">'
        f'<h2 id="titulo-neto">{html.escape(title)}</h2>'
        f"<p>{intro}</p>"
        f"{body}"
        f"{onboarding_html}"
        f"{mini_html}"
        f'<p class="semaforo-note">{html.escape(fiscal_note)}'
        f'<a href="{mexico_url}">{html.escape(fiscal_link_text)}</a>.</p>'
        f'<p><a href="{guide_url}">{html.escape(guide_link_text)}</a> · '
        f'<a href="{calc_url}">{html.escape(calc_link_text)}</a></p>'
        "</section>"
    )


def net_breakdown_html(gross_usd: float, method: str, payments_per_month: float | None, lang: str = "es") -> str:
    """Filas del desglose bruto vs neto para la calculadora (ES+EN).

    El servidor pinta el estado por defecto (paga $30, 20 h/semana,
    PayPal, semanal); main.js lo recalcula en vivo con las mismas
    constantes (ver PAYPAL_RECEIVE_RATE y compañía, y la guía de pagos).
    """
    if lang == "en":
        gross_label = "Gross per month"
        receive_label = "Less receiving fee (4.45% + VAT)"
        fixed_label = "Less fixed fee (US$0.30 per payment + VAT)"
        fx_label = "Less conversion (3.5% + VAT)"
        total_label = "Net per month"
        no_fee = "No collection fee documented"
        wise_label = "Less conversion (0.4%–1%)"
        fixed_note = "Fixed fee not subtracted: payment frequency not published"
    else:
        gross_label = "Bruto mensual"
        receive_label = "Menos recepción (4,45% + IVA)"
        fixed_label = "Menos comisión fija (US$0,30 por pago + IVA)"
        fx_label = "Menos conversión (3,5% + IVA)"
        total_label = "Neto mensual"
        no_fee = "Sin comisión de cobro documentada"
        wise_label = "Menos conversión (0,4%–1%)"
        fixed_note = "Comisión fija no restada: frecuencia de pago no publicada"
    result = compute_net(gross_usd, method, payments_per_month)
    if result is None:
        return ""
    rows = [
        f"<div><dt>{html.escape(gross_label)}</dt>"
        f"<dd>{format_currency(gross_usd)} USD</dd></div>"
    ]
    if method == "stripe":
        rows.append(
            f"<div><dt>{html.escape(no_fee)}</dt>"
            f"<dd>{format_currency(0)} USD</dd></div>"
        )
        total = f"<strong>{format_currency(result['net'])} USD</strong>"
    elif method == "wise":
        rows.append(
            f"<div><dt>{html.escape(wise_label)}</dt>"
            f"<dd>−{format_currency(gross_usd - result['net_max'])}–"
            f"{format_currency(gross_usd - result['net_min'])} USD</dd></div>"
        )
        total = (
            f"<strong>{format_currency(result['net_min'])}–"
            f"{format_currency(result['net_max'])} USD</strong>"
        )
    else:
        rows.append(
            f"<div><dt>{html.escape(receive_label)}</dt>"
            f"<dd>−{format_currency(result['receive_fee'])} USD</dd></div>"
        )
        if result["fixed_included"]:
            rows.append(
                f"<div><dt>{html.escape(fixed_label)}</dt>"
                f"<dd>−{format_currency(result['fixed_fee'])} USD</dd></div>"
            )
        else:
            rows.append(
                f"<div><dt>{html.escape(fixed_note)}</dt><dd>—</dd></div>"
            )
        rows.append(
            f"<div><dt>{html.escape(fx_label)}</dt>"
            f"<dd>−{format_currency(result['fx_fee'])} USD</dd></div>"
        )
        total = f"<strong>{format_currency(result['net'])} USD</strong>"
    rows.append(
        f'<div class="net-total"><dt>{html.escape(total_label)}</dt><dd>{total}</dd></div>'
    )
    return "\n".join(rows)


# Calculadora de Poder Adquisitivo Local (conjunta TrabajaIA × Gangaka,
# auditoría Gemini «la siguiente ola», Conjuntas, 3 dic 2026): horas de
# trabajo en TrabajaIA → compras en Gangaka. REUTILIZA compute_net /
# parse_pay_top / compute_monthly_potential / pay_method_options de la
# Calculadora de Ingreso Neto Real; no duplica sus tarifas ni inventa
# ninguna. Los precios de Gangaka son una FOTO FECHADA
# (data/gangaka_snapshot.json, generada con scripts/snapshot_gangaka.py):
# nunca se presentan como precio actual; cada producto enlaza a su ficha
# en gangaka.com para el precio vivo.
GANGAKA_FICHA_URL = "https://gangaka.com/producto/"
GANGAKA_SNAPSHOT_FILE = "gangaka_snapshot.json"


def poder_adquisitivo_meses(precio_mxn: Any, neto_mxn: Any) -> int | None:
    """Meses completos de ingreso neto que cuesta un producto.

    ceil(precio / neto): un producto que cuesta lo mismo o menos que un
    mes de ingreso neto = 1 mes. None si no hay neto (medio de cobro sin
    publicar: sin neto no hay cálculo de poder adquisitivo) o si alguno
    de los dos valores no es un número positivo.
    """
    try:
        precio = float(precio_mxn)  # type: ignore[arg-type]
        neto = float(neto_mxn)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    if precio <= 0 or neto <= 0 or not math.isfinite(precio) or not math.isfinite(neto):
        return None
    return math.ceil(precio / neto)


def poder_adquisitivo_alcanza(precio_mxn: Any, neto_mxn: Any) -> bool | None:
    """True si el precio cabe en un mes de ingreso neto; None sin neto."""
    if neto_mxn is None or precio_mxn is None:
        return None
    try:
        return float(precio_mxn) <= float(neto_mxn)
    except (TypeError, ValueError):
        return None


def poder_adquisitivo_neto_mxn(
    net_result: dict[str, Any] | None, rate_mxn: Any
) -> tuple[float, float] | None:
    """(neto_min_mxn, neto_max_mxn) de un resultado de compute_net.

    Wise da un rango (se usa el mínimo como cifra conservadora para
    decidir qué alcanza); PayPal y Stripe dan cifra única (min == max).
    None sin resultado o sin tasa MXN documentada en rates.json.
    """
    if net_result is None:
        return None
    try:
        rate = float(rate_mxn)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    if rate <= 0 or not math.isfinite(rate):
        return None
    if net_result.get("net") is not None:
        net = float(net_result["net"])
        return (net * rate, net * rate)
    if net_result.get("net_min") is not None and net_result.get("net_max") is not None:
        return (float(net_result["net_min"]) * rate, float(net_result["net_max"]) * rate)
    return None


def poder_adquisitivo_rol_default(
    roles: list[dict[str, Any]], platform_by_id: dict[str, dict[str, Any]]
) -> dict[str, Any] | None:
    """Rol por defecto del panel: el rol de MENOR paga entre los roles
    con paga por hora cuyo medio de cobro documentado permite estimar
    el neto (pay_method_options no vacío). Sin neto no hay respuesta a
    «¿qué me compra mi trabajo?», así que esos roles no pueden ser el
    valor inicial.

    Es el punto de entrada realista del público de la página: quien
    empieza en entrenamiento de IA entra por los roles de menor paga.
    Además es el único criterio que deja ver el gradiente en la primera
    impresión con los datos reales: con la mediana anterior ($80/hora,
    neto MX$135,592) los 173 productos cabían en un mes y la tabla era
    plana; con el rol más bajo el resumen ya muestra productos en 2
    meses. No se baja la carga a 5 h/semana para fabricar el gradiente:
    las 20 h/semana se mantienen.

    Desempate determinista: menor tope, luego menor piso y luego menor
    id.

    Hoy (8 candidatos, topes 10, 35, 40, 40, 80, 110, 120, 120): gana
    Android AI Evaluator - Spanish (Mexico) (Outlier, $8–$10/hora,
    PayPal) con tope $10/hora.
    """
    candidates = []
    for role in roles:
        if parse_pay_range(role.get("pay")) is None:
            continue
        platform = platform_by_id.get(role.get("platform_id"))
        if not platform:
            continue
        if not pay_method_options(platform.get("pay_method")):
            continue
        candidates.append(role)
    if not candidates:
        return None
    return sorted(
        candidates,
        key=lambda r: (
            parse_pay_top(r.get("pay")) or 0.0,
            parse_pay_low(r.get("pay")) or 0.0,
            r["id"],
        ),
    )[0]


def poder_adquisitivo_categoria_label(slug: str) -> str:
    """Etiqueta legible de una categoría de Gangaka (slug -> «Pc hardware»).

    Los slugs son los de Gangaka; aquí solo se humaniza la presentación,
    no se traduce ni se inventa una taxonomía propia.
    """
    return slug.replace("-", " ").capitalize()


def poder_adquisitivo_resumen(
    products: list[dict[str, Any]], neto_mxn_min: float | None
) -> dict[str, Any]:
    """Resumen del panel: cuántos productos alcanzan en un mes de ingreso
    neto, el más barato y el más caro con sus meses. Sin neto no hay
    conteo de «alcanzan» (None), pero el total y los extremos siguen
    siendo datos del snapshot.
    """
    total = len(products)
    alcanzan = None
    if neto_mxn_min is not None:
        alcanzan = sum(
            1 for p in products if poder_adquisitivo_alcanza(p["price_mxn"], neto_mxn_min)
        )
    mas_barato = min(products, key=lambda p: p["price_mxn"]) if products else None
    mas_caro = max(products, key=lambda p: p["price_mxn"]) if products else None
    return {
        "total": total,
        "alcanzan": alcanzan,
        "mas_barato": mas_barato,
        "mas_caro": mas_caro,
        "meses_mas_caro": (
            poder_adquisitivo_meses(mas_caro["price_mxn"], neto_mxn_min)
            if mas_caro and neto_mxn_min is not None
            else None
        ),
    }


def poder_adquisitivo_roles_json(
    roles: list[dict[str, Any]],
    platform_by_id: dict[str, dict[str, Any]],
    lang: str = "es",
) -> str:
    """Datos por rol para el <script type=\"application/json\"> del panel.

    Solo lo que main.js necesita para recalcular en vivo: tope de paga,
    medios con comisión conocida (primero = el que se usa), pagos al mes
    según la frecuencia documentada y la etiqueta del medio. Sin JSON de
    productos: la tabla ya lleva data-price-mxn por fila y el JS lee de
    ahí.
    """
    entries = []
    for role in sorted(roles, key=lambda r: r["id"]):
        top = parse_pay_top(role.get("pay"))
        if top is None:
            continue
        platform = platform_by_id.get(role.get("platform_id"))
        methods = pay_method_options(platform.get("pay_method")) if platform else []
        payments = (
            PAYMENTS_PER_MONTH.get(platform.get("pay_frequency"))
            if platform
            else None
        )
        if platform:
            if lang == "en":
                method_label = (
                    platform.get("pay_method_en") or platform.get("pay_method") or ""
                )
            else:
                method_label = platform.get("pay_method") or ""
        else:
            method_label = ""
        entries.append(
            {
                "id": role["id"],
                "pay_top": top,
                "methods": methods,
                "payments_per_month": payments,
                "method_label": method_label,
            }
        )
    return json.dumps(entries, ensure_ascii=False, separators=(",", ":"))


def poder_adquisitivo_filas_html(
    products: list[dict[str, Any]], neto_mxn_min: float | None, lang: str = "es"
) -> str:
    """Filas de la tabla de productos (ES+EN), ordenadas por precio.

    Cada fila lleva el precio del snapshot y enlaza a la ficha en
    gangaka.com para el precio vivo. La columna de meses se calcula con
    el neto del rol por defecto; main.js la recalcula en vivo al cambiar
    de rol u horas. Sin neto, la columna muestra «—»: nunca se inventa
    un poder adquisitivo.
    """
    if lang == "en":
        mes_singular = "month"
        mes_plural = "months"
        alcanza_badge = "Fits in 1 month"
        sin_neto = "—"
    else:
        mes_singular = "mes"
        mes_plural = "meses"
        alcanza_badge = "Te alcanza en 1 mes"
        sin_neto = "—"
    rows = []
    for product in sorted(products, key=lambda p: (p["price_mxn"], p["name"].casefold())):
        meses = poder_adquisitivo_meses(product["price_mxn"], neto_mxn_min)
        alcanza = poder_adquisitivo_alcanza(product["price_mxn"], neto_mxn_min)
        if meses is None:
            meses_cell = sin_neto
            meses_attr = ""
        elif meses == 1:
            meses_cell = (
                f"1 {mes_singular} "
                f'<span class="pap-badge">{html.escape(alcanza_badge)}</span>'
            )
            meses_attr = ' data-meses="1"'
        else:
            meses_cell = f"{meses} {mes_plural}"
            meses_attr = f' data-meses="{meses}"'
        ficha_url = f"{GANGAKA_FICHA_URL}{product['id']}/"
        rows.append(
            "<tr"
            f' data-product-id="{html.escape(product["id"], quote=True)}"'
            f' data-price-mxn="{product["price_mxn"]}"'
            f' data-category="{html.escape(product["category"], quote=True)}"'
            f' data-alcanza="{"1" if alcanza else "0"}"'
            ">"
            f'<td><a href="{html.escape(ficha_url, quote=True)}" target="_blank" rel="noopener">'
            f"{html.escape(product['name'])}</a></td>"
            f"<td>{html.escape(poder_adquisitivo_categoria_label(product['category']))}</td>"
            f"<td>{format_currency(product['price_mxn'])} MXN</td>"
            f'<td class="pap-meses"{meses_attr}>{meses_cell}</td>'
            "</tr>"
        )
    return "\n".join(rows)


def poder_adquisitivo_context(
    roles: list[dict[str, Any]],
    platform_by_id: dict[str, dict[str, Any]],
    products: list[dict[str, Any]],
    rates: dict[str, Any],
    snapshot_date: str,
    lang: str = "es",
) -> dict[str, str]:
    """Contexto de la plantilla de poder adquisitivo (ES+EN).

    El estado inicial es el del rol por defecto a 20 h/semana (misma
    convención de horas que la calculadora); main.js recalcula en vivo
    al cambiar de rol u horas con las mismas constantes. El neto en
    pesos usa la tasa MXN de rates.json, con su fecha y fuente a la
    vista. Sin medio documentado no hay neto ni resumen: la plantilla
    muestra el aviso y la tabla sin meses.
    """
    default_role = poder_adquisitivo_rol_default(roles, platform_by_id)
    default_hours = 20
    rate_mxn = rates.get("rates", {}).get("MXN")
    if lang == "en":
        fecha_snapshot = format_date_en(snapshot_date)
        fecha_tasa = format_date_en(rates["date"])
    else:
        fecha_snapshot = format_date_es(snapshot_date)
        fecha_tasa = format_date_es(rates["date"])

    if default_role is None:
        gross = None
        net_result = None
        method = None
        payments = None
    else:
        gross = compute_monthly_potential(
            parse_pay_top(default_role.get("pay")), default_hours
        )
        platform = platform_by_id.get(default_role.get("platform_id"))
        methods = pay_method_options(platform.get("pay_method")) if platform else []
        method = methods[0] if methods else None
        payments = (
            PAYMENTS_PER_MONTH.get(platform.get("pay_frequency"))
            if platform
            else None
        )
        net_result = (
            compute_net(float(gross), method, payments)
            if gross is not None and method
            else None
        )
    net_mxn = poder_adquisitivo_neto_mxn(net_result, rate_mxn)
    neto_min = net_mxn[0] if net_mxn else None
    resumen = poder_adquisitivo_resumen(products, neto_min)

    if lang == "en":
        bruto_text = f"{format_currency(gross)} USD" if gross is not None else "—"
        if net_result is None:
            neto_text = "—"
            neto_mxn_text = "—"
        elif net_result.get("net") is not None:
            neto_text = f"{format_currency(net_result['net'])} USD"
            neto_mxn_text = (
                f"MX{format_currency(round(net_mxn[0]))}"
                if net_mxn
                else "—"
            )
        else:
            neto_text = (
                f"{format_currency(net_result['net_min'])}–"
                f"{format_currency(net_result['net_max'])} USD"
            )
            neto_mxn_text = (
                f"MX{format_currency(round(net_mxn[0]))}–"
                f"MX{format_currency(round(net_mxn[1]))}"
                if net_mxn
                else "—"
            )
        method_text = (
            (platform_by_id.get(default_role.get("platform_id")) or {}).get("pay_method_en")
            or (platform_by_id.get(default_role.get("platform_id")) or {}).get("pay_method")
            or "—"
        ) if default_role else "—"
        mas_caro = resumen["mas_caro"]
        meses_max = resumen["meses_mas_caro"]
        meses_max_text = (
            f"{meses_max} month" + ("s" if meses_max != 1 else "")
            if meses_max is not None
            else "—"
        )
        resumen_html = (
            "With that net income, "
            f"<strong id=\"pap-alcanzan\">{resumen['alcanzan']}</strong> of "
            f"<span id=\"pap-total\">{resumen['total']}</span> products fit in one month. "
            f"The most expensive on the list, {html.escape(mas_caro['name']) if mas_caro else '—'} "
            f"({format_currency(mas_caro['price_mxn'])} MXN), would take "
            f"<strong id=\"pap-meses-max\">{meses_max_text}</strong> of net income."
            if resumen["alcanzan"] is not None and mas_caro
            else ""
        )
    else:
        bruto_text = f"{format_currency(gross)} USD" if gross is not None else "—"
        if net_result is None:
            neto_text = "—"
            neto_mxn_text = "—"
        elif net_result.get("net") is not None:
            neto_text = f"{format_currency(net_result['net'])} USD"
            neto_mxn_text = (
                f"MX{format_currency(round(net_mxn[0]))}"
                if net_mxn
                else "—"
            )
        else:
            neto_text = (
                f"{format_currency(net_result['net_min'])}–"
                f"{format_currency(net_result['net_max'])} USD"
            )
            neto_mxn_text = (
                f"MX{format_currency(round(net_mxn[0]))}–"
                f"MX{format_currency(round(net_mxn[1]))}"
                if net_mxn
                else "—"
            )
        method_text = (
            (platform_by_id.get(default_role.get("platform_id")) or {}).get("pay_method")
            or "—"
        ) if default_role else "—"
        mas_caro = resumen["mas_caro"]
        meses_max = resumen["meses_mas_caro"]
        meses_max_text = (
            f"{meses_max} mes" + ("es" if meses_max != 1 else "")
            if meses_max is not None
            else "—"
        )
        resumen_html = (
            "Con ese ingreso neto te alcanzan "
            f"<strong id=\"pap-alcanzan\">{resumen['alcanzan']}</strong> de "
            f"<span id=\"pap-total\">{resumen['total']}</span> productos en un mes. "
            f"El más caro de la lista, {html.escape(mas_caro['name']) if mas_caro else '—'} "
            f"({format_currency(mas_caro['price_mxn'])} MXN), te llevaría "
            f"<strong id=\"pap-meses-max\">{meses_max_text}</strong> de ingreso neto."
            if resumen["alcanzan"] is not None and mas_caro
            else ""
        )

    paid_roles = [
        r for r in roles if parse_pay_range(r.get("pay")) is not None
    ]
    paid_roles.sort(key=lambda r: parse_pay_top(r.get("pay")) or 0.0, reverse=True)
    options = []
    for role in paid_roles:
        pay = role_pay_label(role, lang)
        label = f"{role['title']} — {role['platform']} ({pay})"
        selected = (
            ' selected' if default_role and role["id"] == default_role["id"] else ""
        )
        options.append(
            f'<option value="{html.escape(role["id"], quote=True)}"{selected}>'
            f"{html.escape(label)}</option>"
        )
    categories = sorted({p["category"] for p in products})
    cat_options = [
        f'<option value="{html.escape(c, quote=True)}">'
        f"{html.escape(poder_adquisitivo_categoria_label(c))}</option>"
        for c in categories
    ]
    return {
        "rol_options_html": "\n".join(options),
        "roles_json": poder_adquisitivo_roles_json(roles, platform_by_id, lang),
        "default_role_id": default_role["id"] if default_role else "",
        "default_hours": str(default_hours),
        "bruto_text": bruto_text,
        "metodo_text": method_text,
        "neto_text": neto_text,
        "neto_mxn_text": neto_mxn_text,
        "resumen_html": resumen_html,
        "filas_html": poder_adquisitivo_filas_html(products, neto_min, lang),
        "categorias_options_html": "\n".join(cat_options),
        "snapshot_date": fecha_snapshot,
        "rate_date": fecha_tasa,
        "rate_source": html.escape(rates.get("source", "")),
        "rate_mxn": str(rate_mxn) if rate_mxn is not None else "",
        "total_productos": str(resumen["total"]),
        "sin_neto_hidden": "" if net_result is None else " hidden",
        "resumen_hidden": " hidden" if net_result is None else "",
    }


def similar_candidates(role: dict[str, Any], open_roles: list,
                       platform_by_id: dict) -> list:
    """Candidatas similares ordenadas (otra plataforma, mismo tipo y
    geografía registrada, referido verificado, deduplicadas contra los
    bloques visibles país/otras-plataformas). La primera es el plan B
    de segunda postulación; las siguientes alimentan el bloque de
    requisitos similares, sin repetir ninguna entre ambos."""
    if not role.get("type") or not open_roles:
        return []
    def geo_ok(r):
        if role.get("mexico_eligible") and r.get("mexico_eligible"):
            return True
        return (not role.get("mexico_eligible")
                and not r.get("mexico_eligible")
                and r.get("location") == role.get("location"))
    pool = [r for r in open_roles
            if r["id"] != role["id"]
            and r.get("type") == role["type"]
            and r["platform_id"] != role["platform_id"]
            and geo_ok(r)
            and has_referral(r, platform_by_id.get(r["platform_id"]))]
    if not pool:
        return []
    country = next(((c, n) for c, n, _s in COUNTRIES
                    if role_in_country(role, c, n, platform_by_id)), None)
    shown_ids = set()
    if country:
        code, name = country
        same_country = [r for r in open_roles
                        if r["id"] != role["id"]
                        and role_in_country(r, code, name, platform_by_id)
                        and has_referral(r, platform_by_id.get(r["platform_id"]))]
        same_country.sort(key=lambda r: (parse_pay_top(r.get("pay")) or 0.0,
                                         r.get("first_seen", "")), reverse=True)
        shown_ids = {r["id"] for r in same_country[:3]}
        cross = [r for r in same_country
                 if r["platform_id"] != role["platform_id"]
                 and r.get("type") == role["type"]
                 and r["id"] not in shown_ids]
        cross.sort(key=lambda r: (parse_pay_top(r.get("pay")) or 0.0,
                                  r.get("last_verified", "")), reverse=True)
        shown_ids |= {r["id"] for r in cross[:3]}
    cands = [r for r in pool if r["id"] not in shown_ids]
    diff_order = {"sencilla": 0, "media": 1, "alta": 2}
    base = diff_order.get(role.get("difficulty"), 1)
    cands.sort(key=lambda r: (-abs(diff_order.get(r.get("difficulty"), 1) - base),
                              parse_pay_top(r.get("pay")) or 0.0,
                              r.get("last_verified", "")), reverse=True)
    return cands


def req_similar_html(role: dict[str, Any], open_roles: list,
                     platform_by_id: dict, lang: str = "es") -> str:
    """«Vacantes con requisitos similares» al completar la checklist
    (loop 20 dic 2026 ronda 09:12, Gemini Helio Alto + Astra 6.3 Light
    + AntiGravity 390 en vivo): hasta 2 de OTRA plataforma, mismo tipo
    declarado y misma geografía registrada (ambas elegibles desde
    México o mismo país único), solo con referido verificado.
    Deduplicadas contra los bloques ya visibles de la ficha (país
    top-3 y otras-plataformas top-3) para no apilar un cuarto listado
    repetido. Oculto hasta completar la checklist (JS); sin JS no se
    muestra y los bloques visibles siguen ahí. Nunca «calificas»: la
    similitud no confirma requisitos, la plataforma decide."""
    # Las 3 primeras candidatas son el plan B de segunda postulación
    # (rotación si ya se postuló a alguna); este bloque usa las
    # siguientes para no repetir ninguna vacante en la misma ficha.
    cands = similar_candidates(role, open_roles, platform_by_id)[3:5]
    if not cands:
        return ""
    en = lang == "en"
    heading = ("Job with similar requirements" if len(cands) == 1
               else "Jobs with similar requirements") if en else (
               "Vacante con requisitos similares" if len(cands) == 1
               else "Vacantes con requisitos similares")
    note = ("Verified referral link. Similarity does not confirm that "
            "you meet the requirements; the platform decides eligibility "
            "when you apply.") if en else (
            "Enlace con referido verificado. La similitud no confirma "
            "que cumplas los requisitos; la plataforma decide la "
            "elegibilidad al postular.")
    prefix = "/en/jobs/" if en else "/empleos/"
    no_pay = "pay not published" if en else "paga no publicada"
    rows = "".join(
        '<li><a class="req-similar-row" '
        f'href="{prefix}{html.escape(r["id"], quote=True)}/?utm_source=ficha&utm_medium=requisitos-similares">'
        f'<span class="req-similar-main"><strong>{html.escape(r["title"])}</strong>'
        f'<span>{html.escape(r["platform"])} · {html.escape(str(r.get("type") or ""))}</span></span>'
        f'<span class="req-similar-pay">{html.escape(str(role_pay_label(r, lang) or no_pay))}</span>'
        '<span aria-hidden="true">›</span></a></li>'
        for r in cands)
    return (f'<div class="req-similar" data-req-similar hidden>'
            f'<h4>{heading}</h4><ul>{rows}</ul>'
            f'<p class="req-similar-note">{note}</p></div>')


def segunda_postulacion_html(role: dict[str, Any], open_roles: list,
                             platform_by_id: dict, lang: str = "es") -> str:
    """«Pase de segunda postulación» (loop 20 dic 2026 ronda 09:27,
    Gemini Helio Alto + Astra 6.3 Light): al marcar «Me postulé» se
    ofrece UNA vacante similar de otra plataforma como plan B, justo
    bajo las acciones del hero, sin mover el CTA. Se renderizan hasta
    3 candidatas ocultas y el JS muestra la primera a la que aún no se
    haya postulado (rotación Gemini); al desmarcar se oculta. Enlace a
    la ficha interna (ahí vive el referido), nunca promete elegibilidad
    ni tareas. Sin JS no se muestra: la marca vive en el navegador."""
    cands = similar_candidates(role, open_roles or [], platform_by_id or {})[:3]
    if not cands:
        return ""
    en = lang == "en"
    heading = ("Line up a backup option on another platform" if en
               else "Deja lista una opción en otra plataforma")
    note = ("Similar role with a verified referral; that platform "
            "confirms eligibility and task availability." if en else
            "Rol parecido con referido verificado; esa plataforma "
            "confirma elegibilidad y disponibilidad de tareas.")
    prefix = "/en/jobs/" if en else "/empleos/"
    no_pay = "pay not published" if en else "paga no publicada"
    rows = "".join(
        '<li data-planb-row="' + html.escape(r["id"], quote=True) + '" hidden>'
        '<a class="req-similar-row" '
        f'href="{prefix}{html.escape(r["id"], quote=True)}/?utm_source=ficha&utm_medium=segunda-postulacion">'
        f'<span class="req-similar-main"><strong>{html.escape(r["title"])}</strong>'
        f'<span>{html.escape(r["platform"])} · {html.escape(str(r.get("location") or ""))}</span></span>'
        f'<span class="req-similar-pay">{html.escape(str(role_pay_label(r, lang) or no_pay))}</span>'
        '<span aria-hidden="true">›</span></a></li>'
        for r in cands)
    return (f'<div class="planb" aria-live="polite" data-planb="{html.escape(str(role.get("id", "")), quote=True)}" hidden>'
            f'<h2 class="planb-title">{heading}</h2><ul>{rows}</ul>'
            f'<p class="req-similar-note">{note}</p></div>')


def antes_de_postular_html(role: dict[str, Any], lang: str = "es",
                           open_roles: list | None = None,
                           platform_by_id: dict | None = None) -> str:
    """Checklist «Antes de postular» (loop 20 dic 2026, idea Astra 6.3).

    Solo condiciones explícitas registradas en la ficha: ubicación,
    dificultad, paga publicada (o su ausencia), horas solo si constan
    (3/77) y fecha de última verificación. Nunca infiere flexibilidad,
    requisitos ni elegibilidad más allá del campo registrado; lo que
    no consta se dice como «no publicado», no se rellena.
    """
    en = lang == "en"
    location = LOCATION_EN.get(role["location"], role["location"]) if en else role["location"]
    difficulty = (DIFFICULTY_LABELS_EN if en else DIFFICULTY_LABELS)[role["difficulty"]]
    pay_display, _cls, has_pay, _low, _top = role_pay_display(role.get("pay"), lang, role=role)
    items: list[str] = []
    if en:
        items.append(f"Listed location: <strong>{html.escape(location)}</strong> — confirm your country is accepted in the original posting.")
        items.append(f"Estimated difficulty (TrabajaIA): <strong>{html.escape(difficulty)}</strong>.")
        if has_pay:
            items.append(f"Published pay: <strong>{html.escape(pay_display)}</strong> — the platform confirms the final rate.")
        else:
            items.append("Pay <strong>not published</strong> in the listing — check it before investing time in tests.")
        schedule = role_schedule_label(role, lang)
        if schedule:
            items.append(f"Published schedule: <strong>{html.escape(schedule)}</strong>.")
        else:
            items.append("Weekly hours <strong>not published</strong> — we don't assume a flexible schedule.")
        if role.get("last_verified"):
            items.append(
                "Last verified on TrabajaIA: "
                f"<strong>{html.escape(format_date_en(role['last_verified']))}</strong>."
            )
        title, note = "Before you apply, check this", "Only what's recorded for this listing — anything not listed here isn't published, and we don't fill it in."
    else:
        items.append(f"Ubicación registrada: <strong>{html.escape(location)}</strong> — confirma que tu país está aceptado en la publicación original.")
        items.append(f"Dificultad estimada en TrabajaIA: <strong>{html.escape(difficulty)}</strong>.")
        if has_pay:
            items.append(f"Paga publicada: <strong>{html.escape(pay_display)}</strong> — la plataforma confirma la tarifa final.")
        else:
            items.append("Paga <strong>no publicada</strong> en la vacante — revísala antes de invertir tiempo en pruebas.")
        schedule = role_schedule_label(role, lang)
        if schedule:
            items.append(f"Dedicación publicada: <strong>{html.escape(schedule)}</strong>.")
        else:
            items.append("Horas semanales <strong>no publicadas</strong> — no asumimos horario flexible.")
        if role.get("last_verified"):
            items.append(
                "Última verificación en TrabajaIA: "
                f"<strong>{html.escape(format_date_es(role['last_verified']))}</strong>."
            )
        title, note = "Antes de postular, revisa esto", "Solo lo registrado en esta vacante: lo que no aparece aquí no está publicado y no lo rellenamos."
    # Checklist local marcable (loop 20 dic 08:57, idea Astra): se guarda
    # solo en el navegador, nunca bloquea el CTA ni promete aceptación.
    lis = "".join(
        f'<li><label class="antes-postular-item">'
        f'<input type="checkbox" data-req-check="{i}">'
        f"<span>{item}</span></label></li>"
        for i, item in enumerate(items)
    )
    progress = (
        "Tick each point as you check it — saved only in this browser."
        if en else
        "Marca cada punto al revisarlo: es una guía personal, no un filtro oficial. Se guarda solo en este navegador."
    )
    return (
        f'<div class="antes-postular" data-req-role="{html.escape(str(role.get("id", "")), quote=True)}" data-req-lang="{lang}">'
        f"<h3>{title}</h3>"
        f'<ul class="antes-postular-list">{lis}</ul>'
        f'<p class="antes-postular-note">{note}</p>'
        f'<p class="antes-postular-progress" data-req-progress role="status">{progress}</p>'
        + req_similar_html(role, open_roles or [], platform_by_id or {}, lang)
        + "</div>"
    )


def eligibility_html(role: dict[str, Any], lang: str = "es",
                     open_roles: list | None = None,
                     platform_by_id: dict | None = None) -> str:
    """Semáforo de elegibilidad por país en ficha (loop 20 dic 2026).

    Una línea discreta bajo el subtítulo, solo desde lo registrado:
    mexico_eligible (65/77) o país único en location (12/77:
    Ecuador/Colombia/Argentina/Perú). Nunca promete aceptación; la
    plataforma confirma al postular. Sin rojo alarmista: verde/ámbar
    de tema y texto completo (no solo color).

    Alternativa MX en el hero (loop 20 dic 2026 ronda 08:42, patrón
    Humans Wanted «parecidos, el más cercano primero» + aitrainers.jobs
    elegibilidad por país): en fichas solo-otro-país, una línea
    compacta bajo el semáforo con la vacante elegible desde México
    más cercana — mismo tipo declarado y referido verificado, misma
    materia en el título primero y luego mayor paga publicada — para
    no perder al visitante mexicano en un callejón sin salida. Sin
    prometer aceptación ni «también calificas»; sin alternativa del
    mismo tipo, solo queda el enlace a /acepta-mexico/.
    """
    en = lang == "en"
    if role.get("mexico_eligible"):
        cls = "eligibility-line--ok"
        text = (
            "Mexico-eligible as recorded — the platform confirms when you apply."
            if en else
            "Elegible desde México según lo registrado — la plataforma confirma al postular."
        )
        return f'<p class="eligibility-line {cls}"><span class="eligibility-dot" aria-hidden="true"></span>{text}</p>'
    location = role.get("location", "")
    country = location.split("·")[-1].strip() if "·" in location else ""
    country_en = {"Ecuador": "Ecuador", "Colombia": "Colombia", "Argentina": "Argentina", "Perú": "Peru"}
    cls = "eligibility-line--warn"
    if en:
        where = f"Only {country_en.get(country, country)} as recorded" if country else "Not listed as Mexico-eligible"
        text = f"{where} — if you're in Mexico, this one isn't for you."
        link = ' <a href="/en/jobs/">See Mexico-eligible roles</a>'
    else:
        where = f"Solo {country} según lo registrado" if country else "No aparece como elegible desde México"
        text = f"{where} — si estás en México, esta no es para ti."
        link = ' <a href="/acepta-mexico/">Ver qué acepta México</a>'
    line = f'<p class="eligibility-line {cls}"><span class="eligibility-dot" aria-hidden="true"></span>{html.escape(text)}{link}</p>'
    alt = mx_alternative_html(role, open_roles or [], platform_by_id or {}, lang)
    return line + alt


def mx_alternative_html(role: dict[str, Any], open_roles: list,
                        platform_by_id: dict, lang: str = "es") -> str:
    """Mejor alternativa elegible desde México para una ficha
    solo-otro-país: mismo tipo declarado, referido verificado,
    misma materia (primera palabra del slug) primero y mayor paga
    publicada después. Una fila táctil compacta, sin caja."""
    if role.get("mexico_eligible") or not role.get("type"):
        return ""
    subject = str(role.get("id", "")).split("-")[0]
    cands = [
        r for r in open_roles
        if r["id"] != role["id"]
        and r.get("mexico_eligible")
        and r.get("type") == role["type"]
        and has_referral(r, platform_by_id.get(r["platform_id"]))
    ]
    if not cands:
        return ""
    cands.sort(key=lambda r: (
        bool(subject) and str(r.get("id", "")).split("-")[0] == subject,
        parse_pay_top(r.get("pay")) or 0.0,
        r.get("last_verified", ""),
    ), reverse=True)
    best = cands[0]
    en = lang == "en"
    prefix = "/en/jobs/" if en else "/empleos/"
    label = ("✓ Alternative open to applicants in Mexico, same role type (subject to screening)"
             if en else
             "✓ Alternativa que admite México, mismo tipo de rol (admisión sujeta a evaluación)")
    pay = str(role_pay_label(best, lang) or ("pay not published" if en else "paga no publicada"))
    return (
        '<p class="mx-alternative">'
        f'<a href="{prefix}{html.escape(best["id"], quote=True)}/'
        '?utm_source=ficha&utm_medium=alternativa-mx">'
        f'<span class="mx-alternative-label">{label}</span>'
        f'<span class="mx-alternative-main"><strong>{html.escape(best["title"])}</strong> · '
        f'{html.escape(str(best.get("platform") or ""))} · '
        f'{html.escape(pay)}</span>'
        '<span class="mx-alternative-chevron" aria-hidden="true">›</span></a></p>'
    )


def published_hourly_floor(role: dict[str, Any]) -> float | None:
    pay = role.get("pay")
    if not isinstance(pay, str) or not re.search(r"\b(?:hora|hr|h)\s*$", pay, re.IGNORECASE):
        return None
    rate = parse_pay_usd(pay)
    return rate["min_usd"] if rate else None


def role_recommendation(
    role: dict[str, Any], open_roles: list[dict[str, Any]], lang: str
) -> tuple[str, str]:
    """Compare published USD/hour floors, excluding the role being reviewed."""
    en = lang == "en"
    floor = published_hourly_floor(role)
    peers = [
        peer_floor
        for other in open_roles
        if other["id"] != role["id"] and other.get("status") == "open"
        and other.get("type") == role.get("type")
        and (peer_floor := published_hourly_floor(other)) is not None
    ]
    if floor is None or len(peers) < PAY_STATS_MIN_SAMPLE:
        label = "Compare on fit." if en else "Compara según tu perfil."
        basis = (
            "There isn’t enough comparable hourly pay data for this category."
            if en else
            "Faltan tarifas por hora comparables para valorar esta vacante en su categoría."
        )
    else:
        median = statistics.median(peers)
        if floor > median:
            label = "Worth prioritizing for pay." if en else "Priorízala por la paga."
        elif floor < median:
            label = "Compare higher-paying options first." if en else "Compara primero opciones con mejor paga."
        else:
            label = "On par for pay." if en else "Paga en línea con otras opciones."
        basis = (
            f"Published minimum of US${floor:g}/h vs. US${median:g}/h, the median minimum "
            f"across {len(peers)} other open roles in this category."
            if en else
            f"Mínimo publicado de US${floor:g}/h frente a US${median:g}/h, la mediana de los mínimos "
            f"de otras {len(peers)} vacantes abiertas de esta categoría."
        )
    if not (role.get("last_verified") or role.get("first_seen")) or is_stale(role):
        label = "Confirm it’s still open first." if en else "Confirma primero que sigue abierta."
    return label, basis


def render_role_detail(
    template: str,
    role: dict[str, Any],
    platform: dict[str, Any] | None,
    related_roles: list[dict[str, Any]],
    related_posts: list[dict[str, Any]],
    domain: str,
    test_prep_html: str = "",
    apply_steps_html_text: str = "",
    lang: str = "es",
    country_roles_html_text: str = "",
    learn_html_text: str = "",
    cross_platform_html_text: str = "",
    referral_count: int | None = None,
    total_ai_count: int | None = None,
    eligibility_open_roles: list | None = None,
    platform_by_id: dict | None = None,
    comunidad_html: str = "",
    comparison_roles: list[dict[str, Any]] | None = None,
) -> str:
    """Página de detalle de un rol (/empleos/<slug>/, P1-1).

    Datos del rol + cómo aplicar + roles y guías relacionados. La
    preparación para la prueba vive en su propio bloque (P1-10); aquí
    no se inventa contenido de preparación.
    """
    en = lang == "en"
    pay_display, pay_class, has_pay, _, _ = role_pay_display(role.get("pay"), lang, role=role)

    pay_note_html = ""
    pay_note = role.get("pay_note_en") if en else role.get("pay_note")
    pay_note_lang = ""
    if en and not pay_note:
        pay_note = role.get("pay_note")
        pay_note_lang = ' lang="es"'
    if not has_pay and pay_note:
        pay_note_html = f'<p class="role-pay-note"{pay_note_lang}>{html.escape(pay_note)}</p>'

    difficulty = role["difficulty"]
    date_iso, date_label = "", "Verification date unavailable" if en else "Fecha de verificación no disponible"
    if role.get("last_verified") or role.get("first_seen"):
        date_iso, date_label = freshness_label({**role, "published": None}, lang=lang)
    verification_date_html = html.escape(date_label)
    if date_iso:
        verification_date_html = f'<time datetime="{html.escape(date_iso, quote=True)}">{verification_date_html}</time>'
    published_html = ""
    if published := role.get("published"):
        publication_date = format_date_en(published) if en else format_date_es(published)
        prefix = "Published on" if en else "Publicado el"
        published_html = f'<p>{prefix} <time datetime="{html.escape(published, quote=True)}">{html.escape(publication_date)}</time></p>'
    closes_html = ""
    if role.get("closes"):
        if lang == "en":
            closes_html = (
                f'<span class="role-date-sep" aria-hidden="true">|</span>'
                f'<span>Closes on <time datetime="{html.escape(role["closes"], quote=True)}">'
                f'{html.escape(format_date_en(role["closes"]))}</time></span>'
            )
        else:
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
        if lang == "en":
            stale_html = (
                '<p class="role-stale">Not re-verified in over 30 days: '
                "confirm it's still open in the original posting before applying.</p>"
            )
        else:
            stale_html = (
                '<p class="role-stale">Lleva más de 30 días sin re-verificar: '
                "confirma que sigue abierto en la publicación original antes de aplicar.</p>"
            )

    schedule = role_schedule_label(role, lang)
    hours_missing = "Hours not published" if en else "Horas no publicadas"
    hours_label = schedule or hours_missing
    if schedule and not role_hours_label(role, lang):
        hours_label = f"{schedule} · {hours_missing}"

    related_roles_html = ""
    if related_roles:
        if lang == "en":
            items = "".join(
                f'<li><a href="/en/jobs/{html.escape(r["id"], quote=True)}/">{html.escape(r["title"])}</a>'
                f" — {html.escape(r['platform'])} · {html.escape(str(role_pay_label(r, lang) or 'pay not published'))}</li>"
                for r in related_roles
            )
            related_roles_html = (
                '<section class="detail-related" aria-labelledby="titulo-relacionados">'
                '<h2 id="titulo-relacionados">Related roles</h2>'
                f"<ul>{items}</ul>"
                "</section>"
            )
        else:
            items = "".join(
                f'<li><a href="/empleos/{html.escape(r["id"], quote=True)}/">{html.escape(r["title"])}</a>'
                f" — {html.escape(r['platform'])} · {html.escape(str(role_pay_label(r) or 'paga no publicada'))}</li>"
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
        if lang == "en":
            items = "".join(
                f'<li><a href="/en/guides/{html.escape(p["slug"], quote=True)}">{html.escape(p["title"])}</a>'
                f" — {html.escape(p['date_label'])}</li>"
                for p in related_posts
            )
            related_posts_html = (
                '<section class="detail-related" aria-labelledby="titulo-guias">'
                '<h2 id="titulo-guias">Related guides</h2>'
                f"<ul>{items}</ul>"
                "</section>"
            )
        else:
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
    if lang == "en":
        breadcrumb_items = [
            ("Home", "/en/"),
            ("Jobs", "/en/jobs/"),
            (role["title"], f"/en/jobs/{role['id']}/"),
        ]
        share_path = f"/en/jobs/{role['id']}/"
        type_url = f"/en/jobs/?tipo={quote(role['type'])}"
        platform_url = f"/en/platforms/{role['platform_id']}"
    else:
        breadcrumb_items = [
            ("Inicio", "/"),
            ("Empleos", "/empleos/"),
            (role["title"], f"/empleos/{role['id']}/"),
        ]
        share_path = f"/empleos/{role['id']}/"
        type_url = f"/categorias/{slugify(role['type'])}"
        platform_url = f"/plataformas/{role['platform_id']}"
    jsonld_html = (
        build_job_posting_jsonld(role, platform, lang, domain)
        + "\n"
        + build_breadcrumb_jsonld(breadcrumb_items, domain)
    )

    verdict_label, verdict_basis = role_recommendation(role, comparison_roles or [], lang)
    if role.get("sin_experiencia") is True:
        experience_note = "Listed as open to applicants without experience." if en else "Registrada como apta para personas sin experiencia."
    else:
        experience_note = "Check the posting for specific experience and qualifications." if en else "Consulta la publicación para conocer la experiencia y las cualificaciones requeridas."
    copy_url = f"https://{domain}{share_path}?utm_source=copy_link&utm_medium=share&utm_campaign=ficha"

    return render_template(
        template,
        {
            "lang": lang,
            "home_url": "/en/" if en else "/",
            "jobs_url": "/en/jobs/" if en else "/empleos/",
            "home_label": "Home" if en else "Inicio",
            "jobs_label": "Jobs" if en else "Empleos",
            "breadcrumb_label": "Breadcrumb" if en else "Ruta de navegación",
            "apply_label": f"Apply at {platform_name}" if en else f"Aplicar en {platform_name}",
            "sticky_label": "Apply" if en else "Aplicar",
            "sticky_pay": role_pay_label(role, lang) or ("Pay not published" if en else "Paga no publicada"),
            "share_label": "Share this job" if en else "Compartir esta vacante",
            "whatsapp_label": "Share on WhatsApp" if en else "Compartir por WhatsApp",
            "telegram_label": "Share on Telegram" if en else "Compartir por Telegram",
            "linkedin_label": "Share on LinkedIn" if en else "Compartir en LinkedIn",
            "copy_label": "Copy link" if en else "Copiar enlace",
            "copy_url": copy_url,
            "verdict_title": "Is it worth applying?" if en else "¿Vale la pena postular?",
            "verdict_label": verdict_label,
            "verdict_basis": verdict_basis,
            "facts_label": "Job at a glance" if en else "La vacante de un vistazo",
            "pay_label": "Published pay" if en else "Paga publicada",
            "location_label": "Work location" if en else "Modalidad y ubicación",
            "schedule_label": "Time commitment" if en else "Dedicación",
            "category_label": "Type of work" if en else "Tipo de trabajo",
            "fit_label": "Who it’s for" if en else "Para quién es",
            "experience_note": experience_note,
            "checklist_label": "Application checklist" if en else "Lista para revisar antes de postular",
            "how_to_apply_label": "How to apply" if en else "Cómo aplicar",
            "apply_note": f"Apply for free on {platform_name}’s site." if en else f"Postúlate gratis en el sitio de {platform_name}.",
            "track_off": "I applied to this role" if en else "Me postulé a este rol",
            "track_on": "✓ Applied" if en else "✓ Ya me postulé",
            "verification_label": "Verification and payment details" if en else "Verificación y detalles de pago",
            "published_html": published_html,
            "report_subject": quote(("Job report: " if en else "Reporte de vacante: ") + role["id"]),
            "report_label": "Report a closed or inactive listing" if en else "Reportar vacante cerrada o sin tareas",
            "report_note": "You can also report a country block." if en else "También puedes reportar un bloqueo por país.",
            "alternatives_label": "Compare your options" if en else "Compara tus opciones",
            "resources_label": "More jobs and guides" if en else "Más vacantes y guías",
            "newsletter_label": "Job alerts by email" if en else "Alertas de vacantes por correo",
            "newsletter_id": "newsletter-email-job" if en else "newsletter-email-ficha",
            "newsletter_origin": "trabajaia-job-en" if en else "trabajaia-ficha-es",
            "newsletter_prompt": "Get new jobs by email" if en else "Recibe nuevas vacantes por correo",
            "newsletter_placeholder": "you@email.com" if en else "tu@correo.com",
            "newsletter_button": "Alert me free" if en else "Avísame gratis",
            "newsletter_note": (
                "Weekly digest of verified roles with referral links. Unsubscribe anytime."
                if en else "Resumen semanal con roles verificados y enlace de referido. Date de baja cuando quieras."
            ),
            "newsletter_extra_html": "" if en else '<a href="/novedades/">Novedades de esta semana</a>.',
            "id": role["id"],
            "title": role["title"],
            "platform": platform_name,
            "platform_id": role["platform_id"],
            "platform_url": platform_url,
            "logo_html": render_platform_logo(role["platform_id"], platform_name, size=56, lang=lang, eager=True),
            "type": role.get("type_en") or role["type"] if lang == "en" else role["type"],
            "type_url": type_url,
            "location": LOCATION_EN.get(role["location"], role["location"]) if lang == "en" else role["location"],
            "hours_label": hours_label,
            "pay_display": pay_display,
            "pay_class": pay_class,
            "pay_note_html": pay_note_html,
            "hours_note_html": role_hours_note_html(role, lang),
            "como_verificamos_html": como_verificamos_link_html(lang),
            "semaforo_html": semaforo_html(role, platform, lang),
            "neto_html": role_net_html(role, platform, lang),
            "fintech_affiliate_html": fintech_affiliate_block_html(lang, "vacante"),
            "difficulty_label": DIFFICULTY_LABELS_EN[difficulty] if lang == "en" else DIFFICULTY_LABELS[difficulty],
            "difficulty_class": DIFFICULTY_CLASSES[difficulty],
            "summary": role.get("summary_en") or role["summary"] if lang == "en" else role["summary"],
            "verification_date_html": verification_date_html,
            "closes_html": closes_html,
            "stale_html": stale_html,
            "apply_url": role_apply_url(role, platform),
            "direct_apply_html": direct_apply_html(role, platform, lang, referral_count, total_ai_count),
            "antes_postular_html": antes_de_postular_html(role, lang, eligibility_open_roles, platform_by_id),
            "eligibility_html": eligibility_html(role, lang, eligibility_open_roles, platform_by_id),
            "segunda_postulacion_html": segunda_postulacion_html(role, eligibility_open_roles or [], platform_by_id or {}, lang),
            "preparation_html": (
                '<details class="job-disclosure"><summary>'
                + ("Assessment preparation" if en else "Preparación para la prueba")
                + f"</summary>{test_prep_html}</details>"
                if test_prep_html else ""
            ),
            "apply_steps_html": apply_steps_html_text,
            "share_url": whatsapp_share_url(
                f"{role['title']} — {platform_name}"
                + (f" · {pay_display}" if has_pay else "")
                + " — TrabajaIA",
                share_path,
                domain,
            ),
            "share_telegram_url": telegram_share_url(
                f"{role['title']} — {platform_name}"
                + (f" · {pay_display}" if has_pay else "")
                + " — TrabajaIA",
                share_path,
                domain,
            ),
            "share_linkedin_url": linkedin_share_url(
                f"{role['title']} — {platform_name}"
                + (f" · {pay_display}" if has_pay else "")
                + " — TrabajaIA",
                share_path,
                domain,
            ),
            "monetization_note": (
                (MONETIZATION_NOTE_EN if lang == "en" else MONETIZATION_NOTE)
                if has_referral(role, platform)
                else (NO_REFERRAL_NOTE_EN if lang == "en" else NO_REFERRAL_NOTE)
            ),
            "country_roles_html": country_roles_html_text,
            "learn_html": learn_html_text,
            "cross_platform_html": cross_platform_html_text,
            "related_roles_html": related_roles_html,
            "related_posts_html": related_posts_html,
            "jsonld_html": jsonld_html,
            "comunidad_html": comunidad_html,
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


# Umbral de muestra pequeña (T-PAYSTATS): con menos de 3 tarifas
# publicadas la típica es solo una referencia y se dice así en la página.
PAY_STATS_MIN_SAMPLE = 3


def pay_stats_from_roles(roles: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Estadísticas de paga desde los roles listados de un área o plataforma.

    Solo usa tarifas publicadas por hora (el `pay` de cada rol, declarado
    en su propia vacante): nunca se calcula nada desde el `pay_range`
    general de la plataforma, que puede traer estimados ("Mediana ~$10",
    "mínimo por hora estimada") — y los estimados no se publican como paga
    (AUDITORIA.md, 1 dic 2026 ~14:55). Devuelve None si ningún rol tiene
    paga por hora parseable.
    Típica = mediana de los puntos medios de cada rol (un rol "$30–60/hora"
    aporta $45); rango = mínimo de los mínimos a máximo de los máximos;
    n = nº de roles con tarifa por hora.
    """
    points: list[float] = []
    lows: list[float] = []
    tops: list[float] = []
    for role in roles:
        parsed = parse_pay_range(role.get("pay"))
        if parsed is None:
            continue
        low, top = parsed
        low = top if low is None else low
        points.append((low + top) / 2.0)
        lows.append(low)
        tops.append(top)
    if not points:
        return None
    return {
        "n": len(points),
        "typical": statistics.median(points),
        "low": min(lows),
        "top": max(tops),
    }


def platform_quick_html(platform, roles, lang="es"):
    """Respuesta rapida fechada en ficha de plataforma (24 dic 2026).

    Solo cifras del catalogo propio: roles abiertos listados, cuantos
    declaran elegibilidad desde Mexico, mediana de tarifas publicadas
    y ultima fecha de revision entre esos roles. Sin roles, no inventa.
    """
    name = html.escape(platform["name"])
    if not roles:
        if lang == "en":
            return f'<p class="pulso-quick"><strong>Quick answer:</strong> no open roles at {name} are listed on TrabajaIA right now; check its official board or a similar platform below.</p>'
        return f'<p class="pulso-quick"><strong>En corto:</strong> hoy no hay roles abiertos de {name} listados en TrabajaIA; revisa su bolsa oficial o una plataforma parecida abajo.</p>'
    mx = sum(1 for r in roles if r.get("mexico_eligible") is True)
    # Loop 27 dic 2026 15:53: aitrainers.jobs pone el % abierto a un
    # pais en su respuesta rapida; aqui % elegible desde Mexico solo
    # sobre roles listados, sin afirmar elegibilidad no declarada.
    mx_pct = round(100 * mx / len(roles)) if roles else 0
    spanish = sum(1 for r in roles if re.search(r"\b(spanish|español)\b", r.get("title",""), re.IGNORECASE))
    stats = pay_stats_from_roles(roles)
    last = max((r.get("last_verified") or "" for r in roles), default="")
    if lang == "en":
        median = f", median posted pay US${stats['typical']:g}/hr across {stats['n']} rates" if stats else ""
        when = f" Last role review: {html.escape(last)}." if last else ""
        return f'<p class="pulso-quick"><strong>Quick answer:</strong> {len(roles)} open roles at {name} listed here, {mx} open to Mexico ({mx_pct}%), {spanish} ask for Spanish in the title{median}.{when}</p>'
    median = f", paga mediana publicada de US${stats['typical']:g}/hora en {stats['n']} tarifas" if stats else ""
    when = f" Última revisión de un rol: {html.escape(last)}." if last else ""
    return f'<p class="pulso-quick"><strong>En corto:</strong> {len(roles)} roles abiertos de {name} listados aquí, {mx} elegibles desde México ({mx_pct}%) y {spanish} piden español en el título{median}. <a href="/en-espanol/?utm_source=plataforma&amp;utm_medium=en-corto">Ver los que piden español →</a>{when}</p>'

def pay_stats_html(
    stats: dict[str, Any] | None, lang: str = "es", *, heading: bool = True
) -> str:
    """Bloque de estadísticas de paga para una página de área o de plataforma.

    Con stats: típica (mediana), rango publicado y nº de tarifas, con su
    etiqueta de origen ("Paga declarada en los roles listados") y el aviso
    de muestra pequeña cuando n < PAY_STATS_MIN_SAMPLE. Sin stats (ningún
    rol con tarifa por hora): mensaje honesto, sin ninguna cifra.
    Con heading=True el bloque es una sección con título (fichas de
    plataforma); con heading=False es solo la lista de estadísticas
    (páginas de área, dentro del encabezado).
    """
    unit = "USD/hr" if lang == "en" else "USD/hora"
    if lang == "en":
        title = "Pay statistics"
        provenance = "Pay posted in the listed roles"
        typical_label = "Typical pay (median)"
        range_label = "Posted range"
        rates_label = "Posted rates"
        empty = (
            "No rates have been posted on TrabajaIA yet, so there is no "
            "typical pay to show: once roles are listed, their typical pay, "
            "range, and number of rates will appear here."
        )
    else:
        title = "Estadísticas de paga"
        provenance = "Paga declarada en los roles listados"
        typical_label = "Paga típica (mediana)"
        range_label = "Rango publicado"
        rates_label = "Tarifas publicadas"
        empty = (
            "Todavía no hay tarifas publicadas en TrabajaIA para calcular "
            "la paga típica: cuando se listen roles, aquí aparecerán la "
            "típica, el rango y el número de tarifas."
        )
    if stats is None:
        body = f'<p class="section-note">{html.escape(empty)}</p>'
        if not heading:
            return body
        return (
            '<section class="section" aria-labelledby="titulo-paga">'
            '<div class="container">'
            '<div class="section-header">'
            f'<h2 class="section-title" id="titulo-paga">{html.escape(title)}</h2>'
            f'<p class="section-meta">{html.escape(provenance)}</p>'
            "</div>"
            f"{body}"
            "</div></section>"
        )
    n = stats["n"]
    typical = f"{format_currency(stats['typical'])} {unit}"
    if stats["low"] == stats["top"]:
        range_text = f"{format_currency(stats['low'])} {unit}"
    else:
        range_text = (
            f"{format_currency(stats['low'])}–{format_currency(stats['top'])} {unit}"
        )
    small = ""
    if n < PAY_STATS_MIN_SAMPLE:
        if lang == "en":
            plural = "rate" if n == 1 else "rates"
            small = (
                f"Small sample: only {n} posted {plural}; the typical may "
                "change as more roles are listed."
            )
        else:
            plural = "tarifa publicada" if n == 1 else "tarifas publicadas"
            small = (
                f"Muestra pequeña: solo {n} {plural}; la típica puede "
                "cambiar cuando se listen más roles."
            )
    stats_dl = (
        f'<dl class="hero-stats" aria-label="{html.escape(title, quote=True)}">'
        '<div class="stat-item">'
        f'<dt class="stat-label">{html.escape(typical_label)}</dt>'
        f'<dd class="stat-value stat-value--pay">{html.escape(typical)}</dd>'
        "</div>"
        '<div class="stat-item">'
        f'<dt class="stat-label">{html.escape(range_label)}</dt>'
        f'<dd class="stat-value">{html.escape(range_text)}</dd>'
        "</div>"
        '<div class="stat-item">'
        f'<dt class="stat-label">{html.escape(rates_label)}</dt>'
        f'<dd class="stat-value">{n}</dd>'
        "</div>"
        "</dl>"
    )
    if not heading:
        # Sin encabezado (páginas de área): la procedencia va en la nota.
        note = f"{provenance}. {small}" if small else provenance
        return stats_dl + f'\n<p class="section-note">{html.escape(note)}</p>'
    # Con encabezado (fichas de plataforma): la procedencia ya está en el
    # subtítulo; la nota solo aparece con el aviso de muestra pequeña.
    note_html = (
        f'\n<p class="section-note">{html.escape(small)}</p>' if small else ""
    )
    return (
        '<section class="section" aria-labelledby="titulo-paga">'
        '<div class="container">'
        '<div class="section-header">'
        f'<h2 class="section-title" id="titulo-paga">{html.escape(title)}</h2>'
        f'<p class="section-meta">{html.escape(provenance)}</p>'
        "</div>"
        f"{stats_dl}"
        f"{note_html}"
        "</div></section>"
    )


def build_calculator_role_rows(
    roles: list[dict[str, Any]], platform_by_id: dict[str, dict[str, Any]], lang: str = "es"
) -> tuple[str, str]:
    """Filas de la tabla de roles de la calculadora.

    Devuelve (filas_con_paga, filas_sin_paga): los roles con paga por hora,
    ordenados por tope descendente, con el mensual estimado a 10/20/40
    h/semana calculado en el build; los roles sin paga van aparte, sin
    ninguna cifra (nunca se inventa una paga). La paga por tarea nunca se
    convierte a por hora: un rol con paga por tarea no tiene rango por hora
    y cae en la lista sin paga.
    """
    roles = [role for role in roles if role.get("status") != "closed"]
    paid_rows: list[str] = []
    unpaid_rows: list[str] = []
    paid = [r for r in roles if parse_pay_range(r.get("pay")) is not None]
    paid.sort(key=lambda r: parse_pay_top(r.get("pay")) or 0.0, reverse=True)
    for role in paid:
        low, top = parse_pay_range(role["pay"])  # type: ignore[arg-type]
        assert top is not None
        monthly_unit = "USD/mo" if lang == "en" else "USD/mes"
        monthly_cells = "".join(
            f"<td>{format_currency(monthly)} {monthly_unit}</td>"
            if (monthly := compute_monthly_potential(top, hours)) is not None
            else "<td>—</td>"
            for hours in (10, 20, 40)
        )
        if role.get("first_week_sprint_pay_usd") is not None:
            monthly_cells = "<td>—</td>" * 3
        role_url = f"/en/jobs/{role['id']}/" if lang == "en" else f"/empleos/{role['id']}/"
        pay_cell = role_pay_label(role, lang)
        difficulty_cell = DIFFICULTY_LABELS_EN[role["difficulty"]] if lang == "en" else DIFFICULTY_LABELS[role["difficulty"]]
        apply_label = "Apply" if lang == "en" else "Aplicar"
        paid_rows.append(
            "<tr>"
            f"<td><a href=\"{html.escape(role_url, quote=True)}\">"
            f"{html.escape(role['title'])}</a></td>"
            f"<td>{html.escape(role['platform'])}</td>"
            f"<td>{html.escape(difficulty_cell)}</td>"
            f"<td>{html.escape(pay_cell)}</td>"
            f"{monthly_cells}"
            f"<td><a href=\"{html.escape(role_apply_url(role, platform_by_id.get(role['platform_id'])), quote=True)}\" "
            f"target=\"_blank\" rel=\"noopener\">{apply_label}</a></td>"
            "</tr>"
        )
    unpaid = [r for r in roles if parse_pay_range(r.get("pay")) is None]
    for role in unpaid:
        note_text = (role.get("pay_note_en") or role.get("pay_note")) if lang == "en" else role.get("pay_note")
        note = f" — {html.escape(note_text)}" if note_text else ""
        role_url = f"/en/jobs/{role['id']}/" if lang == "en" else f"/empleos/{role['id']}/"
        unpaid_label = "Pay not published" if lang == "en" else "Paga no publicada"
        unpaid_rows.append(
            "<li>"
            f"<a href=\"{html.escape(role_url, quote=True)}\">"
            f"{html.escape(role['title'])}</a> ({html.escape(role['platform'])}) — "
            f"{unpaid_label}{note}"
            "</li>"
        )
    return "\n".join(paid_rows), "\n".join(unpaid_rows)


def build_calculator_platform_rows(
    platforms: list[dict[str, Any]], lang: str = "es"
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
    monthly_unit = "USD/mo" if lang == "en" else "USD/mes"
    view_label = "View platform" if lang == "en" else "Ver plataforma"
    for platform in ranged:
        low, top = parse_pay_range(platform["pay_range"])  # type: ignore[arg-type]
        assert top is not None
        monthly = compute_monthly_potential(top, 20)
        low_display = format_currency(low) if low is not None else "—"
        detail_url = f"/en/platforms/{platform['id']}" if lang == "en" else f"/plataformas/{platform['id']}"
        pay_range = platform.get("pay_range_en") or platform["pay_range"] if lang == "en" else platform["pay_range"]
        ranged_rows.append(
            "<tr>"
            f"<td><a href=\"{html.escape(detail_url, quote=True)}\">"
            f"{html.escape(platform['name'])}</a></td>"
            f"<td>{html.escape(pay_range)}</td>"
            f"<td>{low_display}</td>"
            f"<td>{format_currency(top)}</td>"
            f"<td>{format_currency(monthly)} {monthly_unit}</td>"
            f"<td><a href=\"{html.escape(detail_url, quote=True)}\">{view_label}</a></td>"
            "</tr>"
        )
    for platform in platforms:
        if parse_pay_range(platform.get("pay_range")) is None:
            detail_url = f"/en/platforms/{platform['id']}" if lang == "en" else f"/plataformas/{platform['id']}"
            pay_range = platform.get("pay_range_en") or platform["pay_range"] if lang == "en" else platform["pay_range"]
            other_rows.append(
                "<li>"
                f"<a href=\"{html.escape(detail_url, quote=True)}\">"
                f"{html.escape(platform['name'])}</a> — "
                f"{html.escape(pay_range)}"
                "</li>"
            )
    return "\n".join(ranged_rows), "\n".join(other_rows)


def render_platform_card(
    template: str,
    platform: dict[str, Any],
    role_count: int,
    lang: str = "es",
    roles: list[dict[str, Any]] | None = None,
) -> str:
    mx = platform["mexico_eligible"]
    if lang == "en":
        if mx is True:
            eligibility_label = "Accepts Mexico"
            eligibility_class = "badge badge--sencilla"
        else:
            eligibility_label = "Eligibility not confirmed"
            eligibility_class = "badge badge--media"
    elif mx is True:
        eligibility_label = "Acepta México"
        eligibility_class = "badge badge--sencilla"
    else:
        eligibility_label = "Elegibilidad sin confirmar"
        eligibility_class = "badge badge--media"

    notes_html = ""
    notes = platform.get("notes_en") or platform.get("notes") if lang == "en" else platform.get("notes")
    if notes:
        notes_html = f'<p class="platform-notes">{html.escape(notes)}</p>'

    if lang == "en":
        roles_badge = (
            f"{role_count} open role"
            if role_count == 1
            else f"{role_count} open roles"
        )
    else:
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
            "logo_html": render_platform_logo(platform["id"], platform["name"], size=40, lang=lang),
            "pay_range": platform_range_label(platform, roles, lang),
            "focus": platform.get("focus_en") or platform["focus"] if lang == "en" else platform["focus"],
            "eligibility_label": eligibility_label,
            "eligibility_class": eligibility_class,
            "roles_badge": roles_badge,
            "notes_html": notes_html,
            "pay_chip_html": pay_chip_html(platform, lang),
            "detail_url": f"/en/platforms/{platform['id']}" if lang == "en" else f"/plataformas/{platform['id']}",
            "target_url": target_url,
        },
    )


def glossary_term_roles(
    term: dict[str, Any],
    roles_by_id: dict[str, dict[str, Any]],
    platform_by_id: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Vacantes del término (loop 20 dic 2026): solo abiertas (roles_by_id
    ya es el mapa de abiertas) CON referido verificado y relación
    declarada en el glosario. Nunca «mencionan el concepto»: ningún
    título/resumen actual lo menciona literalmente, así que la página
    dice «donde este concepto es parte del trabajo», que es lo que la
    relación curada afirma. Sin referido no entra (anotación/QA rater
    quedan fuera hasta tener referido)."""
    out = []
    for rid in term.get("related_roles", []):
        role = roles_by_id.get(rid)
        if role is None:
            continue
        platform = (platform_by_id or {}).get(role["platform_id"])
        if has_referral(role, platform):
            out.append(role)
    return out


def render_glossary_term(
    term: dict[str, Any],
    roles_by_id: dict[str, dict[str, Any]],
    posts_by_slug: dict[str, dict[str, Any]],
    lang: str = "es",
    platform_by_id: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Tarjeta de un término del glosario con enlaces a roles y guías reales.

    En inglés el nombre es term_en y el término en español aparece como
    etiqueta solo cuando difiere; las guías relacionadas enlazan a sus
    versiones /en/guides/ (Fase 2).
    """
    if lang == "en":
        name = term.get("term_en") or term["term"]
        term_es_html = ""
        if name != term["term"]:
            term_es_html = (
                f'<span class="glossary-term-es">{html.escape(term["term"])}</span>'
            )
        related_html = ""
        links: list[str] = []
        for rid in term.get("related_roles", []):
            role = roles_by_id.get(rid)
            if role is None:
                continue
            links.append(
                f'<li><a href="/en/jobs/#rol-{html.escape(rid, quote=True)}">'
                f"Role: {html.escape(role['title'])}</a></li>"
            )
        for slug in term.get("related_posts", []):
            post = posts_by_slug.get(slug)
            if post is None:
                continue
            links.append(
                f'<li><a href="/en/guides/{html.escape(slug, quote=True)}">'
                f"Guide: {html.escape(post['title'])}</a></li>"
            )
        if links:
            related_html = (
                '<ul class="glossary-related" aria-label="Where this term appears">'
                + "\n".join(links)
                + "</ul>"
            )
        definition = term.get("definition_en") or term["definition"]
        example = term.get("example_en") or term["example"]
        search_blob = " ".join(
            [name, term["term"], definition, example]
        )
        return (
            f'<article class="card glossary-term" id="{html.escape(term["id"], quote=True)}" '
            f'data-search="{html.escape(search_blob, quote=True)}">\n'
            f'  <h2 class="glossary-term-name">{html.escape(name)}{term_es_html}</h2>\n'
            f'  <p>{html.escape(definition)}</p>\n'
            f'  <p class="glossary-example"><strong>Example:</strong> {html.escape(example)}</p>\n'
            f"  {related_html}\n"
            "</article>"
        )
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

    term_roles = glossary_term_roles(term, roles_by_id, platform_by_id)
    count_html = ""
    if term_roles:
        n = len(term_roles)
        label = (
            "1 vacante activa con referido donde este concepto es parte del trabajo"
            if n == 1 else
            f"{n} vacantes activas con referido donde este concepto es parte del trabajo"
        )
        # Gemini Helio Alto 20 dic: micro-página solo con >=2 vacantes
        # (con 1 sería thin para sitemap); con 1 se enlaza la ficha.
        if n >= 2:
            count_link = (
                f'<a href="/glosario/{html.escape(term["id"], quote=True)}/">Ver vacantes ›</a>'
            )
        else:
            count_link = (
                f'<a href="/empleos/{html.escape(term_roles[0]["id"], quote=True)}/'
                f'?utm_source=glosario&utm_medium=termino&utm_campaign={html.escape(term["id"], quote=True)}">Ver vacante ›</a>'
            )
        count_html = (
            f'<p class="glossary-count"><span>{label}</span> {count_link}</p>\n'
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
        f"  {count_html}"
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


def build_category_chips_en(
    categories_en: list[tuple[str, str, int]],
) -> str:
    """Chips de categoría para /en/: etiqueta en inglés, enlace al listado
    /en/jobs/ filtrado por el tipo en español (la clave del filtro)."""
    chips: list[str] = []
    for label_en, type_es, count in categories_en:
        chips.append(
            f'<a class="chip" href="/en/jobs/?tipo={html.escape(quote(type_es), quote=True)}">'
            f'{html.escape(label_en)} <span class="chip-count">{count}</span></a>'
        )
    return "\n".join(chips)


def hreflang_html(es_path: str, en_path: str, domain: str) -> str:
    """Enlaces hreflang es/en + x-default (el español) para una página
    con contraparte en el otro idioma (Fase 1 /en/)."""
    return (
        f'<link rel="alternate" hreflang="es" href="https://{domain}{es_path}">\n'
        f'  <link rel="alternate" hreflang="en" href="https://{domain}{en_path}">\n'
        f'  <link rel="alternate" hreflang="x-default" href="https://{domain}{es_path}">'
    )


def build_sitemap(
    domain: str,
    paths: list[str],
    lastmod: str,
    per_path_lastmod: dict[str, str] | None = None,
) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    path_dates = per_path_lastmod or {}
    for path in paths:
        if path == "/":
            priority = "1.0"
        elif path in ("/empleos/", "/plataformas/", "/en/", "/en/jobs/", "/en/platforms/", "/indice-ia/"):
            priority = "0.9"
        elif path == "/es-legitima/":
            # Índice de auditoría de las 22 plataformas: por debajo de
            # home y de los directorios principales, por encima de las
            # fichas y guías individuales.
            priority = "0.8"
        else:
            priority = "0.7"
        loc = f"https://{domain}{path}"
        item_lastmod = path_dates.get(path) or lastmod
        lines.extend(
            [
                "  <url>",
                f"    <loc>{html.escape(loc)}</loc>",
                f"    <lastmod>{item_lastmod}</lastmod>",
                "    <changefreq>daily</changefreq>",
                f"    <priority>{priority}</priority>",
                "  </url>",
            ]
        )
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build_manifest(site: dict) -> str:
    """Manifest PWA instalable (loop 17 dic 2026): sin backend, icono SVG
    existente; permite guardar TrabajaIA en pantalla de inicio y volver
    a las vacantes sin buscar el enlace cada día."""
    manifest = {
        "name": f"{site['site_name']} — {site['tagline']}",
        "short_name": site["site_name"],
        "description": site["subtitle"],
        "lang": site.get("language", "es-MX"),
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#f6f3ec",
        "theme_color": "#0e1216",
        "icons": [{"src": "/favicon.svg", "sizes": "any",
                   "type": "image/svg+xml", "purpose": "any"}],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def build_website_jsonld(site: dict) -> str:
    """WebSite + SearchAction (loop 17 dic 2026): la home ya busca con
    ?q= enlazable; declararlo ayuda a buscadores y a compartir búsquedas
    concretas (p. ej. /?q=español) sin inventar rutas nuevas."""
    data = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site["site_name"],
        "url": f"https://{site['domain']}/",
        "inLanguage": site.get("language", "es-MX"),
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"https://{site['domain']}/?q={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False) + "</script>")


def build_organization_jsonld(site: dict) -> str:
    """JSON-LD Organization para identidad editorial y confianza de marca."""
    domain = site["domain"]
    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site["site_name"],
        "url": f"https://{domain}/",
        "logo": f"https://{domain}/og-image.jpg",
        "description": site["subtitle"],
    }
    contact_email = site.get("contact_email")
    if contact_email:
        data["email"] = contact_email
    serialized = json.dumps(data, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def build_platforms_itemlist_jsonld(
    platforms: list[dict[str, Any]], domain: str, lang: str = "es"
) -> str:
    """JSON-LD ItemList del directorio de plataformas (/plataformas/ y /en/platforms/)."""
    base_path = "/en/platforms" if lang == "en" else "/plataformas"
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "AI training platform directory" if lang == "en" else "Directorio de plataformas de entrenamiento de IA",
        "numberOfItems": len(platforms),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": p["name"],
                "url": f"https://{domain}{base_path}/{p['id']}",
            }
            for idx, p in enumerate(platforms, start=1)
        ],
    }
    serialized = json.dumps(data, ensure_ascii=False).replace("</", r"<\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def build_robots(domain: str) -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: https://{domain}/sitemap.xml\n"
    )


def build_headers() -> str:
    """Cabeceras de seguridad para Cloudflare Pages (_headers).

    Solo cabeceras seguras para un sitio estático sin embeds: sin CSP
    (el sitio usa scripts/estilos inline y una CSP mal puesta rompería
    la página en producción de noche). Anti-clickjacking y permisos
    mínimos sí son gratis y protegen la confianza de la marca.
    """
    return (
        "/*\n"
        "  X-Frame-Options: DENY\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        # Solo el widget /embed/ puede incrustarse en sitios ajenos;
        # el Worker aplica la misma excepción (Direct Upload no
        # procesa _headers, esto es la copia legible de la regla).
        "/embed/*\n"
        "  ! X-Frame-Options\n"
        "  Content-Security-Policy: frame-ancestors *\n"
        # API JSON pública: CORS abierto solo aquí para que creadores
        # y agentes la consuman desde el navegador (loop 20 dic 2026).
        "/api/*\n"
        "  Access-Control-Allow-Origin: *\n"
        "  Cache-Control: public, max-age=3600\n"
        "  X-Robots-Tag: noindex\n"
    )


def rfc2822_date(iso_date: str) -> str:
    """Fecha ISO (AAAA-MM-DD) a RFC 2822 (GMT) para el RSS."""
    from email.utils import format_datetime

    dt = datetime.combine(date.fromisoformat(iso_date), datetime.min.time(), tzinfo=timezone.utc)
    return format_datetime(dt)


def rss_country_label(role: dict) -> str:
    """País en RSS (loop 28 dic 13:53, aitrainers.jobs separa México
    vs cualquier país): el suscriptor LATAM ve elegibilidad sin abrir
    la ficha. Solo campo verificado o location declarado, nunca
    inferido. Usado en landings, plataforma, categoría y general."""
    if role.get("mexico_eligible") is True:
        return "Elegible desde México. "
    loc = role.get("location") or ""
    if "·" in loc:
        country = loc.split("·", 1)[1].strip()
        if country:
            return (f"País declarado: {country}. "
                    "Confirma que tu país está aceptado en la publicación original. ")
    return ""


def build_feed(
    domain: str,
    items: list[dict[str, str]],
    title: str = "TrabajaIA — Novedades",
    link_path: str = "/novedades/",
    description: str = "Roles nuevos de entrenamiento de IA y últimas guías de TrabajaIA.",
) -> str:
    """Feed RSS 2.0 de novedades (P1-12): roles nuevos + últimas guías.

    items: (title, path, description, pub_date ISO). Se ordenan por
    fecha descendente en el llamador. Los valores por defecto son el
    feed general; los feeds por área (T-RSS) pasan su propio título,
    enlace y descripción.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0">',
        "  <channel>",
        f"    <title>{html.escape(title)}</title>",
        f"    <link>https://{domain}{link_path}</link>",
        f"    <description>{html.escape(description)}</description>",
        f"    <language>es-MX</language>",
    ]
    for item in items:
        lines.extend(
            [
                "    <item>",
                f"      <title>{html.escape(item['title'])}</title>",
                f"      <link>{html.escape('https://' + domain + item['path'])}</link>",
                f"      <guid>{html.escape('https://' + domain + item['path'])}</guid>",
                f"      <description>{html.escape(item['description'])}</description>",
                f"      <pubDate>{rfc2822_date(item['pub_date'])}</pubDate>",
                "    </item>",
            ]
        )
    lines.extend(["  </channel>", "</rss>"])
    return "\n".join(lines) + "\n"


def build_vacantes_json(domain: str, roles: list[dict[str, Any]],
                        platform_by_id: dict[str, Any]) -> str:
    """Feed JSON público /vacantes.json (loop 20 dic, patrón API sin
    clave de aitrainers.jobs): solo roles abiertos CON referido
    verificado, para que creadores/bots citen y traigan tráfico.
    Cada ítem enlaza a la ficha con UTM, nunca directo a la
    plataforma; sin datos personales ni URLs de referido crudas."""
    items = [
        {
            "id": r["id"],
            "title": r["title"],
            "platform": r["platform"],
            "pay": role_pay_label(r) or None,
            **{field: r[field] for field in (
                "first_week_sprint_pay_usd", "hours_per_week_range", "project_duration"
            ) if r.get(field) is not None},
            "difficulty": r.get("difficulty"),
            "type": r.get("type"),
            "hours_per_week": r.get("hours_per_week"),
            "sin_experiencia": bool(r.get("sin_experiencia")),
            "location": r.get("location"),
            "mexico_eligible": r.get("mexico_eligible"),
            "first_seen": r.get("first_seen"),
            "last_verified": r.get("last_verified"),
            "url": (f"https://{domain}/empleos/{r['id']}/"
                    "?utm_source=json&utm_medium=vacantes"),
        }
        for r in sorted(roles, key=lambda r: (r.get("first_seen") or "",
                                              r["title"]), reverse=True)
        if has_referral(r, platform_by_id.get(r["platform_id"]))
    ]
    payload = {
        "source": "TrabajaIA",
        "description": ("Vacantes abiertas de entrenamiento de IA con "
                        "referido verificado, elegibles desde México/LATAM."),
        "count": len(items),
        "roles": items,
    }
    return json.dumps(payload, ensure_ascii=False, indent=1) + "\n"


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
        TEMPLATES_DIR / "en" / "guias.html",
        TEMPLATES_DIR / "en" / "guia.html",
        TEMPLATES_DIR / "en" / "post_card.html",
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


def load_noticias_referrals(path: Path = NOTICIAS_REFERRALS_FILE) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    referrals = data.get("referrals")
    return referrals if isinstance(referrals, dict) else {}


def _parse_noticia_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    text = raw.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).strip()
    meta: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if ":" not in line or line.startswith((" ", "\t")):
            i += 1
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val == "":
            items: list[Any] = []
            j = i + 1
            while j < len(fm_lines):
                sub = fm_lines[j]
                if not sub.strip():
                    j += 1
                    continue
                if not sub.startswith((" ", "\t", "-")):
                    break
                s = sub.strip()
                if s.startswith("- "):
                    item_text = s[2:].strip()
                    if ":" in item_text and not (item_text.startswith('"') or item_text.startswith("'")):
                        k2, v2 = item_text.split(":", 1)
                        obj: dict[str, str] = {k2.strip(): v2.strip().strip('"\'')}
                        k_idx = j + 1
                        while k_idx < len(fm_lines):
                            sub2 = fm_lines[k_idx]
                            s2 = sub2.strip()
                            if not s2:
                                k_idx += 1
                                continue
                            if sub2.startswith("    ") and not s2.startswith("- ") and ":" in s2:
                                k3, v3 = s2.split(":", 1)
                                obj[k3.strip()] = v3.strip().strip('"\'')
                                k_idx += 1
                                continue
                            break
                        items.append(obj)
                        j = k_idx
                        continue
                    items.append(item_text.strip('"\''))
                j += 1
            meta[key] = items
            i = j
            continue
        meta[key] = val.strip('"\'')
        i += 1
    return meta, body


def load_noticias(noticias_dir: Path = NOTICIAS_DIR) -> list[dict[str, Any]]:
    """Carga únicamente noticias aprobadas y publicadas.

    Excluye siempre drafts/ y cualquier archivo sin status == "published",
    approved_by no vacío y approved_at en formato YYYY-MM-DD.
    """
    if not noticias_dir.exists():
        return []
    items: list[dict[str, Any]] = []
    for path in sorted(noticias_dir.glob("*.md")):
        if not path.is_file():
            continue
        meta, body = _parse_noticia_frontmatter(path.read_text(encoding="utf-8"))
        status = str(meta.get("status", "")).strip().lower()
        approved_by = str(meta.get("approved_by", "")).strip()
        approved_at = str(meta.get("approved_at", "")).strip()
        if status != "published" or not approved_by or not is_valid_date(approved_at):
            continue
        slug = str(meta.get("slug") or path.stem).strip()
        if not SLUG_ID_RE.match(slug):
            continue
        title = str(meta.get("title", "")).strip()
        date_str = str(meta.get("date", "")).strip()
        if not title or not is_valid_date(date_str):
            continue
        updated_str = str(meta.get("updated", "")).strip()
        if not is_valid_date(updated_str) or updated_str < date_str:
            updated_str = date_str
        category = str(meta.get("category", "trabajo-y-empleo")).strip()
        if category not in NOTICIAS_CATEGORY_LABELS:
            category = "trabajo-y-empleo"
        en_corto = meta.get("en_corto") if isinstance(meta.get("en_corto"), list) else []
        sources = meta.get("sources") if isinstance(meta.get("sources"), list) else []
        words = len(re.findall(r"\S+", body))
        reading_minutes = max(1, round(words / 200))
        items.append({
            "slug": slug,
            "title": title,
            "description": str(meta.get("description", "")).strip(),
            "category": category,
            "category_label": NOTICIAS_CATEGORY_LABELS[category],
            "date": date_str,
            "updated": updated_str,
            "drafted_by": str(meta.get("drafted_by", "Gemini")).strip() or "Gemini",
            "approved_by": approved_by,
            "approved_at": approved_at,
            "cover_image": str(meta.get("cover_image", "")).strip(),
            "cover_alt": str(meta.get("cover_alt", "")).strip(),
            "cover_caption": str(meta.get("cover_caption", "")).strip(),
            "cover_credit": str(meta.get("cover_credit", "")).strip(),
            "referral_id": str(meta.get("referral_id", "")).strip(),
            "en_corto": [str(x).strip() for x in en_corto if str(x).strip()],
            "sources": [s for s in sources if isinstance(s, dict) and str(s.get("title", "")).strip()],
            "body_md": body,
            "reading_minutes": reading_minutes,
        })
    items.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
    return items


def render_noticia_referral(referral_id: str, referrals_cfg: dict[str, dict[str, Any]]) -> str:
    if not referral_id:
        return ""
    entry = referrals_cfg.get(referral_id)
    if not isinstance(entry, dict) or entry.get("enabled") is not True:
        return ""
    url = str(entry.get("url", "")).strip()
    if not url.startswith("https://"):
        return ""
    label = html.escape(str(entry.get("label", "Recurso recomendado")).strip())
    desc = html.escape(str(entry.get("description", "")).strip())
    cta = html.escape(str(entry.get("cta", "Visitar sitio")).strip())
    desc_html = f"<p>{desc}</p>" if desc else ""
    return (
        '<aside class="noticia-referral" aria-label="Recomendación con enlace de referido">'
        f'<p class="noticia-referral-title">{label}</p>'
        f"{desc_html}"
        f'<p><a class="btn btn--primary" href="{html.escape(url, quote=True)}" target="_blank" rel="sponsored nofollow noopener">{cta}</a></p>'
        '<p class="noticia-referral-disclosure">Divulgación: este enlace es de referido/afiliado. Si te registras o compras a través de él, TrabajaIA puede recibir una comisión sin costo extra para ti.</p>'
        "</aside>"
    )


def render_noticias_cards(noticias: list[dict[str, Any]]) -> str:
    if not noticias:
        return (
            '<div class="noticias-empty">'
            "<p><strong>Aún no hay noticias publicadas.</strong></p>"
            "<p>Nuestro equipo redacta borradores diarios con fuentes primarias y Manolo verifica cada dato antes de publicarlo. Nada sale al aire sin revisión humana.</p>"
            "</div>"
        )
    cards = []
    for item in noticias:
        cards.append(
            '<article class="noticia-card">'
            f'<span class="noticia-kicker">{html.escape(item["category_label"])}</span>'
            f'<h3><a href="/noticias/{html.escape(item["slug"], quote=True)}/">{html.escape(item["title"])}</a></h3>'
            f'<p class="noticia-card-desc">{html.escape(item["description"])}</p>'
            f'<p class="noticia-card-meta"><time datetime="{html.escape(item["date"], quote=True)}">{format_date_short_es(item["date"])}</time> · {item["reading_minutes"]} min de lectura</p>'
            "</article>"
        )
    return '<div class="noticias-grid">' + "\n".join(cards) + "</div>"


def render_noticias_home(noticias: list[dict[str, Any]]) -> str:
    latest = noticias[:3]
    subtitle = (
        "Guías y novedades verificadas sobre trabajo, IA, educación y búsqueda de empleo."
        if latest
        else "Preparamos notas útiles sobre trabajo, IA, carreras del futuro y educación. Todo se verifica antes de publicarse."
    )
    return (
        '<section class="noticias-home" id="noticias" aria-labelledby="titulo-noticias-home">'
        '<div class="noticias-home-header">'
        '<h2 id="titulo-noticias-home">Noticias y blog</h2>'
        '<a class="noticias-home-link" href="/noticias/">Ver sección →</a>'
        "</div>"
        f'<p class="noticias-home-subtitle">{subtitle}</p>'
        f"{render_noticias_cards(latest)}"
        "</section>"
    )


def build_site(out_dir: Path, check_only: bool = False) -> None:
    site = load_json(DATA_DIR / "site.json")
    platforms = load_json(DATA_DIR / "platforms.json")
    roles = load_json(DATA_DIR / "roles.json")
    rates = load_json(DATA_DIR / "rates.json")
    # Auditoría de legitimidad (ítem 4, 5 dic 2026): se valida en cada
    # build; si el JSON no coincide 1:1 con platforms.json o una
    # puntuación no recalcula, el build falla en vez de publicar.
    legitimacy_data = load_and_validate_legitimacy(LEGITIMACY_JSON, platforms)
    legit_by_slug = {p["slug"]: p for p in legitimacy_data["plataformas"]}
    # Índice de pagas (ítem 5, 5 dic 2026): medianas desde roles.json con
    # el tipo de cambio de data/rates.json. Los artefactos (JSON + 2 CSV +
    # llms.txt) se escriben al final del build, junto con las páginas.
    mxn_rate, rate_updated_at = load_mxn_rate(DATA_DIR / "rates.json")
    index_data = build_pay_index_data(
        roles=roles,
        platforms=platforms,
        mxn_rate=mxn_rate,
        updated_at=rate_updated_at,
    )
    # Foto fechada de precios de Gangaka (poder adquisitivo): se valida
    # como el resto de datos; si falta o está vacía, el build falla en
    # vez de publicar una página sin productos.
    snapshot = load_json(DATA_DIR / GANGAKA_SNAPSHOT_FILE)
    snapshot_products = snapshot.get("products") if isinstance(snapshot, dict) else None
    if (
        not isinstance(snapshot, dict)
        or not is_valid_date(snapshot.get("snapshot_date"))
        or not isinstance(snapshot_products, list)
        or not snapshot_products
    ):
        raise ValueError(
            "Snapshot de Gangaka inválido o vacío: data/gangaka_snapshot.json "
            "(regenerar con scripts/snapshot_gangaka.py)"
        )
    for product in snapshot_products:
        if (
            not isinstance(product, dict)
            or not product.get("id")
            or not product.get("name")
            or not product.get("category")
            or not isinstance(product.get("price_mxn"), (int, float))
            or product["price_mxn"] <= 0
        ):
            raise ValueError(f"Producto inválido en el snapshot de Gangaka: {product!r}")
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
    posts_en, posts_en_errors, drafts_en = load_posts(
        POSTS_EN_DIR, platforms_by_id, lang="en"
    )
    errors.extend(posts_en_errors)
    drafts += drafts_en
    modules, module_errors = load_modules(
        ACADEMIA_DIR, {p["slug"] for p in posts}
    )
    errors.extend(module_errors)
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
    # Vacantes vivas: elegibles desde México + AI Training por país LATAM
    # (location «Remoto · <país>», mexico_eligible=False, etiquetadas).
    open_roles = [
        r for r in roles
        if r["status"] == "open" and r["platform_id"] in active_ids
        and (r["mexico_eligible"] or str(r.get("location", "")).startswith("Remoto · "))
    ]
    closed_roles = [role for role in roles if role["status"] == "closed"]
    mx_roles_count = sum(1 for r in open_roles if r["mexico_eligible"] is True)
    # El home y las fichas comparten la misma instantánea del catálogo.
    latam_file = DATA_DIR / "empleos_latam.json"
    latam_data = load_json(latam_file) if latam_file.exists() else {"jobs": []}
    today_mx = hoy_mexico()
    today_iso = today_mx.isoformat()
    live_latam_jobs = [
        job for job in latam_data.get("jobs", [])
        if is_valid_date(job.get("expires")) and job["expires"] >= today_iso
        and is_https_url(job.get("apply_url")) and is_https_url(job.get("source_url"))
    ]
    latam_roles_count = len(live_latam_jobs)
    # Regla 14 dic 2026: IA con referido funcionando primero; las vacantes
    # sin referido (hoy TELUS x2 y Outlier x1) van secundarias, al final,
    # marcadas como tales en su ficha. Dentro de cada grupo, lo más nuevo.
    _platform_by_id_sort = {p["id"]: p for p in active_platforms}
    open_roles.sort(
        key=lambda r: (
            has_referral(r, _platform_by_id_sort.get(r["platform_id"])),
            r["first_seen"],
            r["id"],
        ),
        reverse=True,
    )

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
            '<div class="stat-item"><dt class="stat-label">paga máxima sin tarifa inicial</dt>'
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
    trabajar_tpl = load_template(TEMPLATES_DIR / "trabajar.html")
    categoria_tpl = load_template(TEMPLATES_DIR / "categoria.html")
    areas_tpl = load_template(TEMPLATES_DIR / "areas.html")
    novedades_tpl = load_template(TEMPLATES_DIR / "novedades.html")
    descubre_tpl = load_template(TEMPLATES_DIR / "descubre.html")
    empleos_latam_tpl = load_template(TEMPLATES_DIR / "empleos-latam.html")
    mejor_pagadas_tpl = load_template(TEMPLATES_DIR / "mejor-pagadas.html")
    sin_experiencia_tpl = load_template(TEMPLATES_DIR / "sin-experiencia.html")
    pulso_tpl = load_template(TEMPLATES_DIR / "pulso.html")
    cambios_tpl = load_template(TEMPLATES_DIR / "cambios.html")
    contratando_tpl = load_template(TEMPLATES_DIR / "contratando.html")
    busca_cv_tpl = load_template(TEMPLATES_DIR / "busca-cv.html")
    datos_abiertos_tpl = load_template(TEMPLATES_DIR / "datos-abiertos.html")
    privacidad_tpl = load_template(TEMPLATES_DIR / "privacidad.html")
    verificar_dominio_tpl = load_template(TEMPLATES_DIR / "verificar-dominio.html")
    detector_estafas_tpl = load_template(TEMPLATES_DIR / "detector-estafas.html")
    scam_detector_en_tpl = load_template(TEMPLATES_DIR / "en" / "scam-detector.html")
    practica_ia_tpl = load_template(TEMPLATES_DIR / "practica-entrenamiento-ia.html")
    errores_anotacion_tpl = load_template(TEMPLATES_DIR / "errores-anotacion-ia.html")
    ejemplos_tareas_tpl = load_template(TEMPLATES_DIR / "ejemplos-tareas-entrenamiento-ia.html")
    instrucciones_ingles_tpl = load_template(
        TEMPLATES_DIR / "instrucciones-entrenamiento-ia-ingles.html")
    justificar_ingles_tpl = load_template(
        TEMPLATES_DIR / "justificar-respuestas-ia-ingles.html")
    revisar_justificacion_tpl = load_template(
        TEMPLATES_DIR / "revisar-justificacion-ia.html")
    requisitos_equipo_tpl = load_template(
        TEMPLATES_DIR / "requisitos-equipo-entrenamiento-ia.html")
    traducir_experiencia_tpl = load_template(
        TEMPLATES_DIR / "traducir-experiencia-a-ia.html")
    que_significa_tpl = load_template(
        TEMPLATES_DIR / "que-significa-esta-vacante.html")
    trabajos_para_tpl = load_template(
        TEMPLATES_DIR / "trabajos-ia-para.html")
    diccionario_puestos_tpl = load_template(
        TEMPLATES_DIR / "diccionario-puestos-ia.html")
    alternativas_tpl = load_template(
        TEMPLATES_DIR / "alternativas.html")
    cv_ia_tpl = load_template(TEMPLATES_DIR / "cv-ia.html")
    por_pago_tpl = load_template(TEMPLATES_DIR / "por-pago.html")
    por_pago_metodo_tpl = load_template(TEMPLATES_DIR / "por-pago-metodo.html")
    acepta_mexico_tpl = load_template(TEMPLATES_DIR / "acepta-mexico.html")
    con_vacantes_hoy_tpl = load_template(
        TEMPLATES_DIR / "con-vacantes-hoy.html")
    incrustar_tpl = load_template(TEMPLATES_DIR / "incrustar.html")
    seleccion_tpl = load_template(TEMPLATES_DIR / "seleccion.html")
    diagnostico_tpl = load_template(TEMPLATES_DIR / "diagnostico.html")
    landing_chip_tpl = load_template(TEMPLATES_DIR / "landing-chip.html")
    pais_tpl = load_template(TEMPLATES_DIR / "pais.html")
    paises_tpl = load_template(TEMPLATES_DIR / "paises.html")
    guias_tpl = load_template(TEMPLATES_DIR / "guias.html")
    guia_tpl = load_template(TEMPLATES_DIR / "guia.html")
    en_guias_tpl = load_template(TEMPLATES_DIR / "en" / "guias.html")
    en_guia_tpl = load_template(TEMPLATES_DIR / "en" / "guia.html")
    en_post_card_tpl = load_template(TEMPLATES_DIR / "en" / "post_card.html")
    academia_tpl = load_template(TEMPLATES_DIR / "academia.html")
    modulo_tpl = load_template(TEMPLATES_DIR / "modulo.html")
    compat_tpl = load_template(TEMPLATES_DIR / "compatibilidad.html")
    en_compat_tpl = load_template(TEMPLATES_DIR / "en" / "compatibilidad.html")
    simulador_tpl = load_template(TEMPLATES_DIR / "simulador.html")
    en_simulador_tpl = load_template(TEMPLATES_DIR / "en" / "simulator.html")
    saturacion_tpl = load_template(TEMPLATES_DIR / "saturacion.html")
    en_saturacion_tpl = load_template(TEMPLATES_DIR / "en" / "saturation.html")
    poder_adquisitivo_tpl = load_template(TEMPLATES_DIR / "poder_adquisitivo.html")
    en_poder_adquisitivo_tpl = load_template(TEMPLATES_DIR / "en" / "purchasing_power.html")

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
    contact_html_en = (
        f'<p class="footer-contact">Contact: '
        f'<a href="mailto:{html.escape(contact_email, quote=True)}">'
        f'{html.escape(contact_email)}</a></p>'
        if contact_email
        else ""
    )

    # Pie simple (Cassiel 19 dic 21:07): máx. 8 enlaces visibles
    # (7 de navegación + contacto); el resto vive en sitemap/menú.
    footer_nav_es = "\n".join(
        f'        <a href="{href}">{label}</a>'
        for href, label in [
            ("https://t.me/trabajaia", "✈️ Únete en Telegram"),
            ("https://whatsapp.com/channel/0029VbGzXCUF1YlUyPHX9D13?utm_source=footer&utm_medium=whatsapp-channel", "💬 Canal de WhatsApp"),
            ("/descubre/", "Haz match"), ("/empleos/", "Vacantes IA"),
            ("/plataformas/", "Plataformas"), ("/guias/", "Guías"),
            ("/empleos-latam/", "Empleos LATAM"), ("/novedades/", "Novedades"),
            ("/como-verificamos/", "Cómo verificamos"),
            ("/metodologia/", "Metodología"),
            ("/privacidad/", "Privacidad"),
        ]
    )
    footer_nav_en = "\n".join(
        f'        <a href="{href}">{label}</a>'
        for href, label in [
            ("https://t.me/trabajaia", "✈️ Join on Telegram"),
            ("/en/jobs/", "AI jobs"), ("/en/platforms/", "Platforms"),
            ("/en/guides/", "Guides"), ("/empleos-latam/", "LATAM jobs"),
            ("/novedades/", "Newsletter"), ("/como-verificamos/", "How we verify"),
            ("/metodologia/", "Methodology"),
            ("/privacidad/", "Privacy (ES)"),
        ]
    )
    footer_disclaimer_es = (
        "Consulta la publicación original para confirmar la paga, "
        "la disponibilidad y los países desde los que puedes postularte."
    )
    footer_html = render_template(
        footer_tpl,
        {
            "site_name": site["site_name"],
            "updated_note_html": updated_note_html,
            "monetization_note": MONETIZATION_NOTE,
            "contact_html": contact_html,
            "footer_nav_html": footer_nav_es,
            "footer_nav_label": "Enlaces del pie",
            "footer_disclaimer": footer_disclaimer_es,
        },
    )
    footer_html_en = render_template(
        footer_tpl,
        {
            "site_name": site["site_name"],
            "updated_note_html": f'<p class="updated-note">{html.escape(UPDATED_NOTE_EN)}</p>',
            "monetization_note": MONETIZATION_NOTE_EN,
            "contact_html": contact_html_en,
            "footer_nav_html": footer_nav_en,
            "footer_nav_label": "Footer links",
            "footer_disclaimer": FOOTER_DISCLAIMER_EN,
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
    comunidad_tpl = load_template(TEMPLATES_DIR / "comunidad.html")
    comunidad_assets = {
        "css_version": asset_version(SRC_DIR / "styles" / "comunidad.css"),
        "js_version": asset_version(TEMPLATES_DIR / "comunidad.js"),
    }
    comunidad_html = render_template(comunidad_tpl, {**comunidad_assets, "job_id": ""})
    noticias_tpl = load_template(TEMPLATES_DIR / "noticias.html")
    noticia_tpl = load_template(TEMPLATES_DIR / "noticia.html")
    noticias_referrals = load_noticias_referrals()
    published_noticias = load_noticias()
    noticias_home_html = render_noticias_home(published_noticias)

    def render_page(
        page_title: str,
        meta_description: str,
        canonical_path: str,
        content_html: str,
        active_nav: str,
        og_image: str = "/og-image.jpg",
        og_image_width: str = "1200",
        og_image_height: str = "630",
        og_type: str = "website",
        og_image_alt: str | None = None,
        lang: str = "es",
        hreflang: str = "",
        lang_switch_url: str | None = None,
        extra_head_html: str = "",
        noindex: bool = False,
    ) -> str:
        nav_items = NAV_EN if lang == "en" else NAV_ES
        if lang_switch_url is None:
            # Sin contraparte: el cambio de idioma lleva a la home del otro idioma.
            lang_switch_url = "/" if lang == "en" else "/en/"
        header_html = render_template(
            header_tpl,
            {
                "site_name": site["site_name"],
                "brand_href": "/en/" if lang == "en" else "/",
                "brand_aria_label": "TrabajaIA — Home" if lang == "en" else "TrabajaIA — Inicio",
                "nav_aria_label": "Main navigation" if lang == "en" else "Navegación principal",
                "menu_aria_label": "More sections" if lang == "en" else "Más secciones",
                "menu_kicker": "MORE FROM TRABAJAIA" if lang == "en" else "MÁS DE TRABAJAIA",
                "menu_toggle_aria_open": "Open menu" if lang == "en" else "Abrir menú",
                "theme_toggle_aria": "Switch theme" if lang == "en" else "Cambiar tema",
                "theme_toggle_label": "Theme" if lang == "en" else "Tema",
                # Cápsula de idioma (3 dic 2026): píldora pequeña con el
                # idioma destino; en escritorio va junto al toggle de
                # tema, en móvil dentro del menú. Sustituye al enlace
                # directo «English»/«Español» del nav.
                "lang_switch_url": lang_switch_url,
                "lang_capsule_label": "EN · USD" if lang == "en" else "ES · MXN",
                "lang_current": "EN" if lang == "en" else "ES",
                "lang_other": "ES" if lang == "en" else "EN",
                "lang_label": "Language" if lang == "en" else "Idioma",
                "lang_capsule_aria": "Language and currency: English, USD. Switch to Spanish" if lang == "en" else "Idioma y moneda: español, MXN. Cambiar a English",
                # Novedades no tiene versión /en/: en inglés enlaza a
                # /novedades/ (mismo precedente que Academia → /academia/).
                "nav_novedades_href": "/novedades/",
                "nav_novedades_label": "Email alerts" if lang == "en" else "Alertas por correo",
                "nav_cuenta_href": "/en/#mesa" if lang == "en" else "/mi-cuenta/",
                "nav_cuenta_label": "👤 My account" if lang == "en" else "👤 Mi cuenta",
                # Comunidad solo en español por ahora (mismo precedente que
                # Novedades/Academia): en inglés enlaza a /empleos/#comunidad.
                "nav_comunidad_href": "/#comunidad",
                "nav_comunidad_label": "🏆 Community" if lang == "en" else "🏆 Comunidad",
                # Academia: solo en español por ahora (fase aparte);
                # en inglés enlaza a /academia/ con etiqueta «Academy».
                "nav_academia_href": "/academia/",
                "nav_academia_label": "Academy" if lang == "en" else "Academia",
                **{f"nav_{key}_href": path for key, path, _ in nav_items},
                **{f"nav_{key}_label": label for key, _, label in nav_items},
                **{f"{key}_current": (
                    ' aria-current="page"' if canonical_path == nav_path else
                    ' aria-current="location"' if active_nav == key else ""
                ) for key, nav_path, _ in nav_items},

                "nav_empleos_class": "nav-link is-active" if active_nav == "empleos" else "nav-link",
                "nav_plataformas_class": "nav-link is-active" if active_nav == "plataformas" else "nav-link",
                "nav_es_legitima_class": "nav-link is-active" if active_nav == "es_legitima" else "nav-link",
                "nav_indice_ia_class": "nav-link is-active" if active_nav == "indice_ia" else "nav-link",
                "nav_guias_class": "nav-link is-active" if active_nav == "guias" else "nav-link",
                "nav_noticias_href": "/noticias/",
                "nav_noticias_label": "News & blog" if lang == "en" else "Noticias y blog",
                "nav_noticias_class": "nav-link is-active" if active_nav == "noticias" else "nav-link",
                "noticias_current": ' aria-current="page"' if canonical_path == "/noticias/" else (' aria-current="location"' if active_nav == "noticias" else ""),

                "nav_calculadora_class": "nav-link is-active" if active_nav == "calculadora" else "nav-link",
                "nav_glosario_class": "nav-link is-active" if active_nav == "glosario" else "nav-link",
                # Mapa de Compatibilidad (Top 8): vive en el menú, como
                # la Calculadora; no entra al nav principal de 5.
                "nav_compatibilidad_href": "/en/compatibility/" if lang == "en" else "/compatibilidad/",
                "nav_compatibilidad_label": "Compatibility" if lang == "en" else "Compatibilidad",
                "nav_compatibilidad_class": "nav-link is-active" if active_nav == "compatibilidad" else "nav-link",
                "compatibilidad_current": ' aria-current="page"' if canonical_path in ("/compatibilidad/", "/en/compatibility/") else "",
                # Simulador de pruebas/entrevistas (Top 9): mismo sitio
                # en el menú que la Compatibilidad.
                "nav_simulador_href": "/en/simulator/" if lang == "en" else "/simulador/",
                "nav_simulador_label": "Simulator" if lang == "en" else "Simulador",
                "nav_simulador_class": "nav-link is-active" if active_nav == "simulador" else "nav-link",
                "simulador_current": ' aria-current="page"' if canonical_path in ("/simulador/", "/en/simulator/") else "",
                # Índice de Saturación (auditoría Gemini, idea 8 de «la
                # siguiente ola»): mismo sitio en el menú que el Simulador.
                "nav_saturacion_href": "/en/saturation/" if lang == "en" else "/saturacion/",
                "nav_saturacion_label": "Saturation" if lang == "en" else "Saturación",
                "nav_saturacion_class": "nav-link is-active" if active_nav == "saturacion" else "nav-link",
                "saturacion_current": ' aria-current="page"' if canonical_path in ("/saturacion/", "/en/saturation/") else "",
                # Calculadora de Poder Adquisitivo Local (conjunta
                # TrabajaIA × Gangaka, «la siguiente ola»): mismo sitio
                # en el menú que la Saturación.
                "nav_poder_adquisitivo_href": "/en/purchasing-power/" if lang == "en" else "/poder-adquisitivo/",
                "nav_poder_adquisitivo_label": "Purchasing power" if lang == "en" else "Poder adquisitivo",
                "nav_poder_adquisitivo_class": "nav-link is-active" if active_nav == "poder_adquisitivo" else "nav-link",
                "poder_adquisitivo_current": ' aria-current="page"' if canonical_path in ("/poder-adquisitivo/", "/en/purchasing-power/") else "",
            },
        )
        is_noindex = noindex or bool(re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', extra_head_html, re.I))
        clean_extra_head = re.sub(r'\s*<meta\s+name="robots"\s+content="[^"]*">\s*', "\n  ", extra_head_html, flags=re.I).strip()
        robots_meta = "noindex, follow" if is_noindex else "max-image-preview:large"
        return render_template(
            base_tpl,
            {
                "language": "en" if lang == "en" else site["language"],
                "og_locale": "en_US" if lang == "en" else "es_MX",
                "skip_link_text": "Skip to main content" if lang == "en" else "Saltar al contenido principal",
                "hreflang_html": hreflang,
                "favicon_html": ('<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
                                 if FAVICON_FILE.is_file() else ""),
                "page_title": page_title,
                "meta_description": meta_description,
                "robots_meta": robots_meta,
                "canonical_url": f"https://{site['domain']}{canonical_path}",
                "domain": site["domain"],
                "og_image_url": (
                    og_image if og_image.startswith("https://")
                    else f"https://{site['domain']}/{og_image.lstrip('/')}"
                ),
                "og_image_width": og_image_width,
                "og_image_height": og_image_height,
                "og_type": og_type,
                "og_image_alt": og_image_alt or page_title,
                "css_version": css_version,
                "js_version": js_version,
                "rates_json": rates_json,
                "site_name": site["site_name"],
                "trust_banner_html": "",  # UX Apple 19 dic: sin banner protagonista
                "header_html": header_html,
                "content_html": content_html,
                "footer_html": footer_html_en if lang == "en" else footer_html,
                "extra_head_html": clean_extra_head,
            },
        )

    # 1. Página de inicio (index.html) — TrabajaIA V5 ("La Mesa de Criterio").
    platforms_with_roles = [p for p in sorted_platforms if roles_by_platform.get(p["id"])]
    v5_roles_payload, v5_platforms_payload, v5_rates_map = build_home_v5_payload(
        open_roles=open_roles,
        platforms_with_roles=platforms_with_roles,
        platform_by_id=platform_by_id,
        legit_by_slug=legit_by_slug,
        rates=rates,
    )
    v5_roles_json = json.dumps(v5_roles_payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    v5_platforms_json = json.dumps(v5_platforms_payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    v5_rates_json = json.dumps(
        {"date": rates.get("date", ""), "mxn": v5_rates_map["MXN"], "rates": v5_rates_map},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", r"\u003c")
    noscript_roles_html = "\n".join(
        f'          <li><a href="/empleos/{html.escape(r["id"], quote=True)}/"><strong>{html.escape(r["title"])}</strong></a>'
        f' — {html.escape(r["platform"])} · {html.escape(role_pay_label(r) or "Paga no publicada")}</li>'
        for r in open_roles
    )
    # Sin JobPosting en home: Google for Jobs solo lo quiere en la
    # ficha de cada vacante (loop 20 dic 2026).
    faq_jsonld_html = build_faq_jsonld(faq_pay)
    paid_roles_count = sum(1 for r in v5_roles_payload if r["hasPay"])
    home_page_title = f"{site['h1']} — {site['site_name']}"
    pages: dict[str, str] = {
        "data/comunidad-vacantes.json": json.dumps(
            [{"id": role["id"], "titulo": role["title"]} for role in open_roles]
            + [{"id": "empresa-" + p["id"], "titulo": p["name"]} for p in platforms],
            ensure_ascii=False,
        ) + "\n",
    }
    home_bottom_nav_css = load_template(ROOT_DIR / "src" / "styles" / "home-bottom-nav.css")
    pages["index.html"] = render_template(
        index_tpl,
        {
            "home_bottom_nav_html": home_bottom_nav(),
            "home_bottom_nav_css": home_bottom_nav_css,
            "comunidad_html": comunidad_html,
            "noticias_home_html": noticias_home_html,
            "language": site["language"],
            "og_locale": "es_MX",
            "site_name": site["site_name"],
            "domain": site["domain"],
            "page_title": home_page_title,
            "meta_description": site["subtitle"],
            "canonical_url": f"https://{site['domain']}/",
            "hreflang_html": hreflang_html("/", "/en/", site["domain"]),
            "favicon_html": (
                '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
                if FAVICON_FILE.is_file()
                else ""
            ),
            "og_image": "/og-image.jpg",
            "og_image_width": "1200",
            "og_image_height": "630",
            "og_image_alt": home_page_title,
            "roles_count": str(len(open_roles)),
            "mx_roles_count": str(mx_roles_count),
            "latam_roles_count": str(latam_roles_count),
            "paid_roles_count": str(paid_roles_count),
            "referral_roles_count": str(sum(1 for r in open_roles if has_referral(r, platform_by_id.get(r["platform_id"])))),
            "hero_top_role_html": hero_top_role_html(open_roles, platform_by_id),
            "platforms_with_roles_count": str(len(platforms_with_roles)),
            "platforms_count": str(len(active_platforms)),
            # Loop 27 dic ronda 23:53: aitrainers presume revision
            # horaria; aqui la fecha maxima va con su denominador
            # honesto (cuantas se revisaron ese dia, no todas).
            "reviewed_label": (
                (lambda _max: format_date_es(_max) + " · "
                 + str(sum(1 for r in open_roles
                           if (r.get("last_verified") or r["first_seen"]) == _max))
                 + f" de {len(open_roles)} revisadas ese día")(
                    max(r.get("last_verified") or r["first_seen"]
                        for r in open_roles))
                if open_roles else "sin datos"
            ),
            "faq_pay": faq_pay,
            "faq_answer_pay": FAQ_ITEMS[1][1].format(faq_pay=faq_pay),
            "monetization_note": MONETIZATION_NOTE,
            "updated_note": site.get("updated_note") or "",
            "footer_disclaimer": footer_disclaimer_es,
            "contact_email": contact_email,
            "contact_html": contact_html,
            "noscript_roles_html": noscript_roles_html,
            "v5_roles_json": v5_roles_json,
            "v5_platforms_json": v5_platforms_json,
            "v5_rates_json": v5_rates_json,
            "faq_jsonld_html": faq_jsonld_html,
            "website_jsonld_html": build_website_jsonld(site),
            "home_roles_jsonld_html": home_roles_jsonld(
                home_featured_roles(open_roles, platform_by_id),
                site["domain"]),
            "organization_jsonld_html": build_organization_jsonld(site),
        },
    )

    # 2. Página de empleos (/empleos/index.html) agrupados por plataforma.
    grouped_sections: list[str] = []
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
            f'        <p class="platform-group-meta">{html.escape(platform_range_label(platform, p_roles))} · {p_count_label}</p>\n'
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

    # Encabezado honesto (ítem 1, 5 dic 2026): la tarifa máxima publicada
    # entre los roles, sin mensual inventado: no hay sueldo fijo y las
    # horas no están garantizadas.
    top_pay = max(
        (parse_pay_top(r.get("pay")) or 0.0 for r in open_roles),
        default=0.0,
    )
    pay_header_html = (
        '<p class="ledger-total" id="ledger-total" aria-live="polite">'
        f"Hasta {format_currency(top_pay)} USD/hora · "
        "Tarifas por hora; los incentivos de primera semana se detallan en cada ficha. "
        "las horas no están garantizadas. "
        '<a href="/como-verificamos/">¿Cómo verificamos esta tarifa? →</a>'
        "</p>"
    )

    empleos_content = render_template(
        empleos_tpl,
        {
            "comunidad_html": comunidad_html,
            "roles_count": str(len(open_roles)),
            "mx_roles_count": str(mx_roles_count),
            "platforms_count": str(len(active_platforms)),
            "category_chips_html": build_category_chips(categories),
            "platform_buttons_html": build_filter_buttons([("", "Todas")] + [(p, p) for p in role_platforms]),
            "difficulty_buttons_html": build_filter_buttons([("", "Todas")] + list(DIFFICULTY_LABELS.items())),
            "pay_buttons_html": build_filter_buttons([
                ("", "Todas"), ("true", "Con paga publicada"), ("false", "Sin paga publicada"),
            ]),
            "minpay_buttons_html": build_filter_buttons([
                ("", "Todas"),
                ("10", "Desde $10/hora"), ("15", "Desde $15/hora"),
                ("20", "Desde $20/hora"), ("30", "Desde $30/hora"),
            ]),
            "noexp_buttons_html": build_filter_buttons([
                ("", "Todas"), ("true", "Solo sin experiencia"),
            ]),
            "type_buttons_html": build_filter_buttons([("", "Todos")] + [(t, t) for t in role_types]),
            "grouped_roles_html": "\n".join(grouped_sections),
            "pay_header_html": pay_header_html,
        },
    )
    pages["empleos/index.html"] = render_page(
        page_title=f"Empleos abiertos — {site['site_name']}",
        meta_description=(
            f"{len(open_roles)} roles abiertos de entrenamiento de IA en "
            f"{len(platforms_with_roles)} plataformas. {mx_roles_count} de {len(open_roles)} "
            "figuran como elegibles desde México."
        ),
        canonical_path="/empleos/",
        content_html=empleos_content,
        active_nav="empleos",
        hreflang=hreflang_html("/empleos/", "/en/jobs/", site["domain"]),
        lang_switch_url="/en/jobs/",
        extra_head_html=empleos_listado_jsonld(open_roles, site["domain"]),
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
            test_prep_html, apply_steps_html(platform),
            country_roles_html_text=country_roles_html(
                role, open_roles, platform_by_id),
            learn_html_text=glossary_learn_html(
                role, glossary, {r["id"]: r for r in open_roles}, platform_by_id),
            cross_platform_html_text=cross_platform_roles_html(
                role, open_roles, platform_by_id),
            referral_count=sum(1 for r in open_roles if has_referral(r, platform_by_id.get(r["platform_id"]))),
            total_ai_count=len(open_roles),
            eligibility_open_roles=open_roles,
            comparison_roles=open_roles,
            platform_by_id=platform_by_id,
            comunidad_html=render_template(comunidad_tpl, {**comunidad_assets, "job_id": role["id"]}),
        )
        rel_path = f"empleos/{role['id']}/index.html"
        pages[rel_path] = render_page(
            page_title=build_role_page_title(role, site['site_name']),
            meta_description=build_role_meta_description(role),
            canonical_path=f"/empleos/{role['id']}/",
            content_html=role_content,
            active_nav="empleos",
            # Sin _en no hay ficha en inglés (is_en_ready_role): no emitir
            # hreflang ni cápsula hacia /en/jobs/<id>/ porque sería un 404.
            # lang_switch_url=None lleva la cápsula a /en/ (existe).
            hreflang=(
                hreflang_html(f"/empleos/{role['id']}/", f"/en/jobs/{role['id']}/", site["domain"])
                if is_en_ready_role(role)
                else ""
            ),
            lang_switch_url=f"/en/jobs/{role['id']}/" if is_en_ready_role(role) else None,
        )
        sitemap_paths.append(f"/empleos/{role['id']}/")

    # 3. Directorio de plataformas (/plataformas/index.html).
    all_platform_cards_html = "\n".join(
        render_platform_card(platform_card_tpl, p, len(roles_by_platform.get(p["id"], [])), roles=roles_by_platform.get(p["id"], []))
        for p in sorted_platforms
    )
    plataformas_content = render_template(
        plataformas_tpl,
        {
            "platforms_count": str(len(sorted_platforms)),
            "roles_count": str(len(open_roles)),
            "spanish_roles_count": str(sum(
                1 for r in open_roles
                if re.search(r"\b(spanish|español)\b", r["title"], re.IGNORECASE))),
            "platform_cards_html": all_platform_cards_html,
            "pay_terms_table_html": pay_terms_table_html(sorted_platforms, "es"),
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
        hreflang=hreflang_html("/plataformas/", "/en/platforms/", site["domain"]),
        lang_switch_url="/en/platforms/",
        extra_head_html=(
            build_platforms_itemlist_jsonld(sorted_platforms, site["domain"], "es")
            + "\n"
            + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Plataformas", "/plataformas/")],
                site["domain"],
            )
        ),
    )

    # 4. Páginas individuales de plataforma (/plataformas/<id>.html).
    # RSS por plataforma (loop 19 dic, distribución): alerta sin cuenta
    # ni correo para quien sigue una sola plataforma, adaptación de las
    # alertas por categoría de la competencia. Se regenera en cada
    # build desde roles abiertos; no va al sitemap, como /feed.xml.
    platform_feeds: dict[str, str] = {}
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
                "id": pid,
                "comunidad_html": render_template(comunidad_tpl, {**comunidad_assets, "job_id": "empresa-" + pid}),
                "name": platform["name"],
                "logo_html": render_platform_logo(pid, platform["name"], size=56, eager=True),
                "pay_range": platform_range_label(platform, p_roles),
                "focus": platform["focus"],
                "eligibility_label": eligibility_label,
                "eligibility_class": eligibility_class,
                "target_url": target_url,
                "website_url": platform["website"],
                "monetization_note_html": (
                    f'<p class="platform-disclosure">{html.escape(MONETIZATION_NOTE)}</p>'
                    if platform.get("referral_url") else ""
                ),
                "hub_filter_html": (
                    '<div class="hub-role-filter" style="margin:0 0 16px">'
                    '<label for="hub-filter-input" class="sr-only">Filtrar vacantes</label>'
                    '<input id="hub-filter-input" type="search" placeholder="Filtrar roles por título, país o habilidad…" '
                    'style="width:100%;max-width:420px;padding:10px 12px;border:1px solid var(--border,#444);border-radius:8px;background:transparent;color:inherit">'
                    '<script>(function(){var i=document.getElementById("hub-filter-input");if(!i)return;'
                    'var items=document.querySelectorAll("#titulo-roles-plataforma ~ ul li, #titulo-roles-plataforma ~ div .role-card, .roles-grid .role-card, .roles-list > li");'
                    'i.addEventListener("input",function(){var q=i.value.toLowerCase().trim();'
                    'items.forEach(function(el){el.style.display=!q||el.textContent.toLowerCase().indexOf(q)!==-1?"":"none";});});})();</script>'
                    '</div>'
                    if len(p_roles) >= 2 else ""
                ),
                "notes_html": notes_html,
                "roles_count": str(len(p_roles)),
                "roles_html": p_roles_html,
                "quick_html": platform_quick_html(platform, p_roles, "es"),
                "pay_stats_html": pay_stats_html(
                    pay_stats_from_roles(p_roles), "es", heading=True
                ),
                "pay_terms_html": pay_terms_html(platform, "es"),
                "evergreen_table_html": (
                    (
                        '<section class="section" aria-labelledby="titulo-tabla-evergreen">'
                        '<div class="container">'
                        f'<h2 class="section-title" id="titulo-tabla-evergreen">Resumen verificado de {html.escape(platform["name"])}</h2>'
                        '<div class="table-wrap"><table class="data-table"><thead><tr>'
                        '<th>Campo</th><th>Dato verificado</th></tr></thead><tbody>'
                        f'<tr><td>Paga publicada</td><td>{html.escape(platform_range_label(platform, p_roles) or "No publicado / pendiente de verificación")}</td></tr>'
                        f'<tr><td>Elegibilidad México / LATAM</td><td>{html.escape(eligibility_label)}</td></tr>'
                        f'<tr><td>Métodos de pago</td><td>{html.escape(", ".join(platform["payment_methods"]) if isinstance(platform.get("payment_methods"), list) and platform.get("payment_methods") else str(platform.get("payment_methods") or platform.get("payout_method") or "No publicado / pendiente de verificación"))}</td></tr>'
                        f'<tr><td>Frecuencia de pago</td><td>{html.escape(str(platform.get("payment_frequency") or platform.get("payout_frequency") or "No publicado / pendiente de verificación"))}</td></tr>'
                        '</tbody></table></div>'
                        '<p class="section-meta">Datos tomados de fuentes públicas oficiales. Si un campo falta, no lo inventamos. Ver <a href="/metodologia/">metodología</a>.</p>'
                        '</div></section>'
                    )
                    if pid in {"mercor", "dataannotation", "alignerr", "handshake"}
                    else ""
                ),
                "trust_html": platform_trust_html(platform, len(p_roles)),
                "legitimacy_badge_html": render_legitimacy_badge(legit_by_slug[pid], "ficha"),
                "alternatives_top_html": (
                    "" if p_roles else platform_alternatives_html(
                        platform, sorted_platforms, open_roles,
                        platform_by_id)),
                "alternatives_html": (
                    platform_alternatives_html(
                        platform, sorted_platforms, open_roles,
                        platform_by_id) if p_roles else ""),
            },
        )
        # JSON-LD FAQPage con las mismas preguntas visibles de la ficha.
        p_content += "\n" + build_platform_faq_jsonld(platform, len(p_roles))
        # JSON-LD BreadcrumbList (misma ruta que el breadcrumb visible).
        p_content += "\n" + build_breadcrumb_jsonld(
            [
                ("Inicio", "/"),
                ("Plataformas", "/plataformas/"),
                (platform["name"], f"/plataformas/{pid}"),
            ],
            site["domain"],
        )
        platform_feeds[pid] = build_feed(
            site["domain"],
            sorted(
                [
                    {
                        "title": f"{r['title']} — {platform['name']}",
                        "path": f"/empleos/{r['id']}/?utm_source=rss&utm_medium=alerta-plataforma&utm_campaign={pid}",
                        "description": f"{r['summary']} {rss_country_label(r)}".strip(),
                        "pub_date": r["first_seen"],
                    }
                    for r in p_roles
                ],
                key=lambda i: (i["pub_date"], i["path"]),
                reverse=True,
            ),
            title=f"TrabajaIA — Roles en {platform['name']}",
            link_path=f"/plataformas/{pid}",
            description=(
                f"Roles abiertos de {platform['name']} en TrabajaIA, "
                "elegibles desde México y Latinoamérica."
            ),
        )
        rel_path = f"plataformas/{pid}.html"
        canonical_path = f"/plataformas/{pid}"
        sitemap_paths.append(canonical_path)
        pages[rel_path] = render_page(
            page_title=f"{platform['name']} — {site['site_name']}",
            meta_description=build_platform_meta_description(platform, len(p_roles)),
            canonical_path=canonical_path,
            content_html=p_content,
            active_nav="plataformas",
            hreflang=hreflang_html(canonical_path, f"/en/platforms/{pid}", site["domain"]),
            lang_switch_url=f"/en/platforms/{pid}",
            extra_head_html=(
                '<link rel="alternate" type="application/rss+xml" '
                f'title="TrabajaIA — Roles en {html.escape(platform["name"])}" '
                f'href="https://{site["domain"]}/plataformas/{pid}/feed.xml">'
            ),
        )

    # 4b. Páginas programáticas «Trabajar en <Plataforma> desde México»
    # (/trabajar-en-<id>-desde-mexico/). Una por plataforma activa, solo
    # desde platforms.json + roles.json: qué es (focus + notes),
    # elegibilidad, paga (estadísticas desde los roles listados + paga
    # declarada por la plataforma), pasos para postularse, cómo te pagan
    # y semáforo por rol (badge en cada tarjeta de rol). Sin roles
    # listados: estado vacío honesto y sin semáforo inventado; sin
    # elegibilidad verificada: nota honesta. La contraparte EN está en 9h.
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

        blocks = trabajar_page_blocks(platform, p_roles, "es")
        es_slug = trabajar_slug(pid, "es")
        en_slug = trabajar_slug(pid, "en")
        t_content = render_template(
            trabajar_tpl,
            {
                "id": pid,
                "name": platform["name"],
                "logo_html": render_platform_logo(pid, platform["name"], size=56, eager=True),
                "pay_range": platform_range_label(platform, p_roles),
                "focus": platform["focus"],
                "eligibility_label": eligibility_label,
                "eligibility_class": eligibility_class,
                "target_url": target_url,
                "website_url": platform["website"],
                "platform_url": f"/plataformas/{pid}",
                "notes_html": notes_html,
                "eligibility_html": blocks["eligibility_html"],
                "pay_stats_html": pay_stats_html(
                    pay_stats_from_roles(p_roles), "es", heading=True
                ),
                "declared_pay_html": blocks["declared_pay_html"],
                "apply_steps_html": apply_steps_html(platform, "es"),
                "pay_terms_html": pay_terms_html(platform, "es"),
                "roles_count": str(len(p_roles)),
                "roles_html": p_roles_html,
                "semaforo_note_html": blocks["semaforo_note_html"],
                "trust_html": platform_trust_html(platform, len(p_roles), "es"),
                "legitimacy_badge_html": render_legitimacy_badge(legit_by_slug[pid], "seo_mx"),
            },
        )
        # JSON-LD FAQPage con las mismas preguntas visibles de la ficha.
        t_content += "\n" + build_platform_faq_jsonld(platform, len(p_roles), "es")
        # JSON-LD BreadcrumbList (misma ruta que el breadcrumb visible).
        t_content += "\n" + build_breadcrumb_jsonld(
            [
                ("Inicio", "/"),
                ("Trabajar desde México", "/mexico/"),
                (platform["name"], f"/{es_slug}/"),
            ],
            site["domain"],
        )
        canonical_path = f"/{es_slug}/"
        sitemap_paths.append(canonical_path)
        pages[f"{es_slug}/index.html"] = render_page(
            page_title=f"Trabajar en {platform['name']} desde México — {site['site_name']}",
            meta_description=build_trabajar_meta_description(platform, len(p_roles), "es"),
            canonical_path=canonical_path,
            content_html=t_content,
            active_nav="",
            hreflang=hreflang_html(canonical_path, f"/en/{en_slug}/", site["domain"]),
            lang_switch_url=f"/en/{en_slug}/",
        )

    # 5. Páginas de categorías (/categorias/<slug>.html). Son las páginas
    # por profesión/área (P1-6): cada una con sus roles, su paga típica
    # calculada desde los datos y sus guías relacionadas.
    # RSS por área (T-RSS, 3 dic 2026): un feed por área con TODOS sus
    # roles abiertos (no solo los nuevos: el suscriptor sigue el área),
    # ordenados por first_seen descendente. Se escriben junto al feed
    # general en el bloque de publicación; no van al sitemap, como
    # tampoco va /feed.xml, y no cuentan como páginas HTML.
    area_feeds: dict[str, str] = {}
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
        cat_stats = pay_stats_from_roles(c_roles)
        if cat_stats is not None:
            if cat_stats["low"] == cat_stats["top"]:
                pay_range_label = f"Paga publicada de {format_currency(cat_stats['top'])} USD/hora"
            else:
                pay_range_label = (
                    f"Paga publicada de {format_currency(cat_stats['low'])} a "
                    f"{format_currency(cat_stats['top'])} USD/hora"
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
                "category_slug": cslug,
                "count_label": count_label,
                "pay_range_label": pay_range_label,
                "pay_stats_html": pay_stats_html(cat_stats, "es", heading=False),
                "category_chips_html": build_category_chips(categories, active_slug=cslug),
                "role_cards_html": c_roles_html,
                "related_guides_html": related_guides_html,
            },
        )
        rel_path = f"categorias/{cslug}.html"
        canonical_path = f"/categorias/{cslug}"
        sitemap_paths.append(canonical_path)
        area_feeds[cslug] = build_feed(
            site["domain"],
            sorted(
                [
                    {
                        "title": f"{r['title']} — {r['platform']}",
                        "path": f"/empleos/{r['id']}/",
                        "description": f"{r['summary']} {rss_country_label(r)}".strip(),
                        "pub_date": r["first_seen"],
                    }
                    for r in c_roles
                ],
                key=lambda i: (i["pub_date"], i["path"]),
                reverse=True,
            ),
            title=f"TrabajaIA — {ctype}",
            link_path=canonical_path,
            description=(
                f"Roles abiertos de {ctype} en TrabajaIA, elegibles desde México."
            ),
        )
        cat_url = f"https://{site['domain']}{canonical_path}/"
        cat_items = [
            {
                "@type": "ListItem",
                "position": idx,
                "url": f"https://{site['domain']}/empleos/{r['id']}/",
                "name": r["title"],
            }
            for idx, r in enumerate(c_roles, start=1)
        ]
        cat_jsonld = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": f"{ctype} — {site['site_name']}",
                "description": f"{count_label} en {ctype} para entrenamiento de IA, elegibles desde México.",
                "url": cat_url,
                "inLanguage": "es",
                "mainEntity": {
                    "@type": "ItemList",
                    "numberOfItems": len(cat_items),
                    "itemListElement": cat_items,
                },
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"https://{site['domain']}/"},
                    {"@type": "ListItem", "position": 2, "name": "Empleos", "item": f"https://{site['domain']}/empleos/"},
                    {"@type": "ListItem", "position": 3, "name": ctype, "item": cat_url},
                ],
            },
        ]
        cat_jsonld_html = "".join(
            f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
            for obj in cat_jsonld
        )
        pages[rel_path] = render_page(
            page_title=f"{ctype} — {site['site_name']}",
            meta_description=(
                f"{count_label} en {ctype} para entrenamiento de IA, elegibles desde México."
            ),
            canonical_path=canonical_path,
            content_html=c_content,
            active_nav="empleos",
            extra_head_html=(
                '<link rel="alternate" type="application/rss+xml" '
                f'title="TrabajaIA — {html.escape(ctype)}" '
                f'href="https://{site["domain"]}/categorias/{cslug}/feed.xml">'
                + cat_jsonld_html
            ),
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
    # La etiqueta «Última actualización del tablero» es la verificación
    # más reciente, no el rol más nuevo: el pipeline re-verifica a diario
    # aunque no entren roles (15 dic 2026: first_seen 14, verificado 15).
    last_updated = (
        max(r.get("last_verified") or r["first_seen"] for r in open_roles)
        if open_roles else None
    )
    _og_threshold, _og_n = top_decile_threshold(open_roles, platform_by_id)
    og_top_name = f"og-top-{(last_updated or 'sin-fecha').replace('-', '')}.png"
    og_top_path = "/" + og_top_name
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
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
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

    # Mi cuenta (/mi-cuenta/): seguimiento real de vacantes guardadas/aplicadas e hitos locales o con Google.
    cuenta_jobs_map = {
        r["id"]: {
            "title": r.get("title", r["id"]),
            "platform": (platform_by_id.get(r["platform_id"]) or {}).get("name", r["platform_id"]),
            "pay": r.get("pay") or "",
        }
        for r in open_roles
    }
    mi_cuenta_tpl = load_template(TEMPLATES_DIR / "mi-cuenta.html")
    mi_cuenta_content = render_template(
        mi_cuenta_tpl,
        {
            "css_version": asset_version(SRC_DIR / "styles" / "mi-cuenta.css"),
            "core_js_version": asset_version(TEMPLATES_DIR / "cuenta-core.js"),
            "js_version": asset_version(TEMPLATES_DIR / "mi-cuenta.js"),
            "jobs_json": json.dumps(cuenta_jobs_map, ensure_ascii=False).replace("</", "<\\/"),
        },
    )
    pages["mi-cuenta/index.html"] = render_page(
        page_title=f"Mi cuenta — {site['site_name']}",
        meta_description=(
            "Revisa tus vacantes guardadas, postulaciones, puntos, nivel e hitos reales en TrabajaIA."
        ),
        canonical_path="/mi-cuenta/",
        content_html=mi_cuenta_content,
        active_nav="",
        extra_head_html='<script src="https://accounts.google.com/gsi/client" async defer></script>',
    )

    # Haz match (/descubre/): mazo swipe insignia, solo vacantes con
    # referido verificado; favoritas en Mi cuenta (localStorage).
    mxn_rate = (rates.get("rates") or {}).get("MXN") or 0
    match_cards = []
    for r in sorted(
        (r for r in open_roles if has_referral(r, platform_by_id.get(r["platform_id"]))),
        key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
        reverse=True,
    ):
        pay_top = parse_pay_top(r.get("pay"))
        legit = legit_by_slug.get(r["platform_id"]) or {}
        match_cards.append({
            "id": r["id"], "title": r["title"], "platform": r["platform"],
            "pay": role_pay_label(r) or "Paga no publicada",
            "payMax": pay_top,
            "payMxn": f"${pay_top * mxn_rate:,.0f}" if pay_top and mxn_rate else "",
            "difficulty": DIFFICULTY_LABELS.get(r["difficulty"], r["difficulty"]),
            "type": r["type"], "location": r.get("location") or "Remoto",
            # Submazos /descubre/ (20 dic): solo campos declarados.
            "spanish": "español" in (r["type"] or "").lower(),
            "noExp": bool(r.get("sin_experiencia")),
            "summary": r["summary"],
            "legitimacy": (legit.get("veredicto") or {}).get("etiqueta", ""),
            # Etiqueta honesta swipe (Gemini+Astra 20 dic): el mazo solo
            # trae referido verificado; se dice enlace verificado con su
            # fecha real, sin prometer «sin comisión» ni empresa verificada.
            "referralLabel": "",
            "applyUrl": role_apply_url(r, platform_by_id.get(r["platform_id"])),
            "detailUrl": f"/empleos/{r['id']}/",
        })
    descubre_content = render_template(descubre_tpl, {
        "cards_json": json.dumps(match_cards, ensure_ascii=False).replace("<", r"\u003c"),
        "noscript_html": "".join(
            f'<li><a href="/empleos/{html.escape(c["id"])}/">{html.escape(c["title"])}</a>'
            f' — {html.escape(c["platform"])} · {html.escape(c["pay"])}</li>'
            for c in match_cards[:20]
        ),
    })
    pages["descubre/index.html"] = render_page(
        page_title=f"Haz match con vacantes de IA — {site['site_name']}",
        meta_description=(
            f"Desliza {len(match_cards)} vacantes remotas de entrenamiento de IA "
            "con paga clara, semáforo de legitimidad y referido verificado. "
            "Guarda tus matches y aplica en un clic."
        ),
        canonical_path="/descubre/",
        og_image=og_top_path,
        og_image_alt="TrabajaIA: vacantes de entrenamiento de IA remotas desde México y LATAM, con referido verificado",
        content_html=descubre_content,
        active_nav="empleos",
        extra_head_html=descubre_jsonld(match_cards, site["domain"]),
    )
    sitemap_paths.append("/descubre/")
    # Empleos LATAM (/empleos-latam/): sección secundaria SIN referido,
    # recolectada a diario de Jobicy/Remote OK con atribución; lo vencido
    # no se publica ni entra al sitemap aunque el colector no haya corrido.
    latam_jobs = []
    for job in live_latam_jobs:
        # Datos ya guardados pueden traer entidades («&hellip;»): se
        # decodifican al cargar para no mostrarlas literales (19 dic).
        _exc = job.get("excerpt", "")
        for _ in range(3):
            if html.unescape(_exc) == _exc:
                break
            _exc = html.unescape(_exc)
        job = {**job, "excerpt": re.sub(r"&[a-zA-Z#0-9]*$", "…", _exc)}
        latam_jobs.append(job)

    def _latam_geo_keys(geo: str) -> str:
        g = geo.lower()
        keys = []
        if "mexico" in g or "méxico" in g:
            keys.append("mexico")
        region_latam = "latam" in g or "latin america" in g
        if region_latam or any(c in g for c in
                               ("argentina", "colombia", "chile", "peru", "brazil")):
            keys.append("latam")
        if "anywhere" in g or "worldwide" in g:
            keys.append("anywhere")
        # Región LATAM o cualquier país también es elegible desde México;
        # un país LATAM específico (p. ej. solo Brazil) NO lo es.
        if (region_latam or "anywhere" in keys) and "mexico" not in keys:
            keys.append("mexico")
        return " ".join(keys) or "latam"

    def _latam_card(job: dict) -> str:
        chips = [job["geo"]]
        if job.get("type"):
            chips.append(job["type"])
        if job.get("level"):
            chips.append(job["level"])
        if job.get("salary"):
            chips.append(job["salary"])
        if job["source"] == "Jobicy":
            chips.append(f"Vence {job['expires']}")
        chips_html = "".join(f"<span>{html.escape(c)}</span>" for c in chips)
        return (
            f'<article class="latam-card" data-geo="{_latam_geo_keys(job["geo"])}">'
            f'<div class="co">{html.escape(job["company"])}</div>'
            f'<h2><a href="/empleos-latam/{html.escape(job["slug"])}/">{html.escape(job["title"])}</a></h2>'
            f"<p>{html.escape(job.get('excerpt', ''))}</p>"
            f'<div class="latam-chips">{chips_html}</div>'
            f'<a class="latam-apply" href="{html.escape(job["apply_url"], quote=True)}" rel="noopener">Aplicar en {html.escape(job["source"])} →</a>'
            f'<div class="latam-src">Fuente: <a href="{html.escape(job["source_url"], quote=True)}">{html.escape(job["source"])}</a> · sin referido</div>'
            "</article>"
        )

    _LATAM_HUBS = [
        ("mexico", "mexico", "Empleos remotos desde México",
         "que declaran elegibilidad desde México"),
        ("latam", "latam", "Empleos remotos para LATAM",
         "que declaran elegibilidad desde Latinoamérica"),
        ("cualquier-pais", "anywhere", "Empleos remotos desde cualquier país",
         "abiertos a cualquier país, incluido México"),
    ]

    # Hubs país+área (loop 19 dic 22:57, adaptación Himalayas/NomadAZ:
    # cruzar elegibilidad con área ahorra leer cada vacante). Solo
    # México+área con >=3 vivas: indexable sin páginas flacas, se
    # regenera en cada build y expira sola con las vacantes.
    _LATAM_AREAS = [
        ("software", "Software", ("software", "programming", "devops", "qa", "cybersecurity")),
        ("datos", "Datos", ("data",)),
        ("ventas-marketing", "Ventas y marketing", ("marketing", "sales", "business development")),
        ("soporte", "Soporte al cliente", ("support",)),
        ("producto-operaciones", "Producto y operaciones", ("product", "project", "operations")),
        ("diseno-contenido", "Diseño y contenido", ("creative", "design", "content", "editorial")),
    ]

    def _latam_area(job: dict) -> str | None:
        ind = (job.get("industry") or "").lower()
        for slug, _label, keys in _LATAM_AREAS:
            if any(k in ind for k in keys):
                return slug
        return None

    def _latam_area_jobs(slug: str) -> list:
        return [j for j in latam_jobs
                if "mexico" in _latam_geo_keys(j["geo"]).split()
                and _latam_area(j) == slug]

    def _latam_hubs_html(current: str | None) -> str:
        links = []
        for slug, key, h1, _intro in _LATAM_HUBS:
            n = sum(1 for j in latam_jobs
                    if key in _latam_geo_keys(j["geo"]).split())
            if n < 5:
                continue
            cur = ' aria-current="page"' if slug == current else ""
            label = {"mexico": "Desde México", "latam": "Para LATAM",
                     "cualquier-pais": "Cualquier país"}[slug]
            links.append(
                f'<a href="/empleos-latam/{slug}/"{cur}>{html.escape(label)} ({n})</a>')
        area_links = []
        for slug, label, _keys in _LATAM_AREAS:
            n = len(_latam_area_jobs(slug))
            if n < 3:
                continue
            cur = ' aria-current="page"' if f"mexico/{slug}" == current else ""
            area_links.append(
                f'<a href="/empleos-latam/mexico/{slug}/"{cur}>'
                f'México · {html.escape(label)} ({n})</a>')
        if not links and not area_links:
            return ""
        # Hubs colapsados (loop 19 dic 23:12): los 10 chips empujaban la
        # primera vacante fuera del primer pantallazo a 390px. Los enlaces
        # siguen en el DOM (SEO) tras un desplegable de un toque.
        _open = " open" if current else ""
        out = (f'<details class="latam-hubs-more"{_open}><summary>'
               'Explorar por país y área</summary>'
               '<nav class="latam-hubs" aria-label="Empleos por elegibilidad">'
               + "".join(links) + "</nav>")
        if area_links:
            out += ('<nav class="latam-hubs" aria-label="Empleos desde México por área">'
                    + "".join(area_links) + "</nav>")
        return out + "</details>"

    pages["empleos-latam/index.html"] = render_page(
        page_title=f"Empleos remotos para Latinoamérica — {site['site_name']}",
        meta_description=(
            f"{len(latam_jobs)} empleos remotos que declaran elegibilidad desde "
            "México o LATAM, actualizados a diario desde Jobicy y Remote OK. "
            "Sin referido: aplicas directo en la fuente."
        ),
        canonical_path="/empleos-latam/",
        content_html=render_template(empleos_latam_tpl, {
            "count_label": str(len(latam_jobs)),
            "ia_roles_count": str(len(open_roles)),
            "latam_roles_count": str(len(latam_jobs)),
            "h1_label": "Empleos remotos para Latinoamérica",
            "intro_label": "que declaran elegibilidad desde México o LATAM",
            "hubs_html": _latam_hubs_html(None),
            "updated_label": latam_data.get("updated") or today_mx.isoformat(),
            "cards_html": "".join(_latam_card(j) for j in latam_jobs),
        }),
        active_nav="empleos",
    )
    sitemap_paths.append("/empleos-latam/")
    # Hubs pSEO por elegibilidad (19 dic): solo con >=5 vivas, al sitemap;
    # banner a IA con referido ya va en la plantilla. Sin referido aquí.
    for hub_slug, hub_key, hub_h1, hub_intro in _LATAM_HUBS:
        hub_jobs = [j for j in latam_jobs
                    if hub_key in _latam_geo_keys(j["geo"]).split()]
        if len(hub_jobs) < 5:
            continue
        pages[f"empleos-latam/{hub_slug}/index.html"] = render_page(
            page_title=f"{hub_h1} — {site['site_name']}",
            meta_description=(
                f"{len(hub_jobs)} empleos remotos {hub_intro}, actualizados "
                "a diario desde Jobicy y Remote OK. Sin referido: aplicas "
                "directo en la fuente."
            )[:160],
            canonical_path=f"/empleos-latam/{hub_slug}/",
            content_html=render_template(empleos_latam_tpl, {
                "count_label": str(len(hub_jobs)),
                "ia_roles_count": str(len(open_roles)),
                "latam_roles_count": str(len(latam_jobs)),
                "h1_label": hub_h1,
                "intro_label": hub_intro,
                "hubs_html": _latam_hubs_html(hub_slug),
                "updated_label": latam_data.get("updated") or today_mx.isoformat(),
                "cards_html": "".join(_latam_card(j) for j in hub_jobs),
            }),
            active_nav="empleos",
        )
        sitemap_paths.append(f"/empleos-latam/{hub_slug}/")
    for area_slug, area_label, _keys in _LATAM_AREAS:
        area_jobs = _latam_area_jobs(area_slug)
        if len(area_jobs) < 3:
            continue
        h1 = f"Empleos remotos de {area_label.lower()} desde México"
        pages[f"empleos-latam/mexico/{area_slug}/index.html"] = render_page(
            page_title=f"{h1} — {site['site_name']}",
            meta_description=(
                f"{len(area_jobs)} empleos remotos de {area_label.lower()} "
                "elegibles desde México, actualizados a diario. Sin "
                "referido: aplicas directo en la fuente."
            )[:160],
            canonical_path=f"/empleos-latam/mexico/{area_slug}/",
            content_html=render_template(empleos_latam_tpl, {
                "count_label": str(len(area_jobs)),
                "ia_roles_count": str(len(open_roles)),
                "latam_roles_count": str(len(latam_jobs)),
                "h1_label": h1,
                "intro_label": f"de {area_label.lower()} elegibles desde México",
                "hubs_html": _latam_hubs_html(f"mexico/{area_slug}"),
                "updated_label": latam_data.get("updated") or today_mx.isoformat(),
                "cards_html": "".join(_latam_card(j) for j in area_jobs),
            }),
            active_nav="empleos",
        )
        sitemap_paths.append(f"/empleos-latam/mexico/{area_slug}/")
    latam_employment_types = {
        "full-time": "FULL_TIME",
        "part-time": "PART_TIME",
        "contract": "CONTRACTOR",
    }
    geographic_regions = {
        "latam": "Latin America",
        "latin america": "Latin America",
        "europe": "Europe",
        "emea": "Europe, Middle East and Africa",
    }
    for job in latam_jobs:
        canonical = f"/empleos-latam/{job['slug']}/"
        jobposting = {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": job["title"],
            "description": job.get("excerpt") or job["title"],
            "datePosted": job.get("published"),
            "hiringOrganization": {"@type": "Organization", "name": job["company"]},
            "jobLocationType": "TELECOMMUTE",
            "directApply": False,
        }
        type_labels = [label.strip().casefold() for label in job.get("type", "").split(",")]
        employment_types = list(dict.fromkeys(
            latam_employment_types[label] for label in type_labels if label in latam_employment_types
        ))
        if employment_types:
            jobposting["employmentType"] = (
                employment_types[0] if len(employment_types) == 1 else employment_types
            )

        locations = [place.strip() for place in job["geo"].split(",") if place.strip()]
        if locations and not {"anywhere", "worldwide"}.intersection(place.casefold() for place in locations):
            eligibility = []
            for place in locations:
                region = geographic_regions.get(place.casefold())
                eligibility.append({"@type": "AdministrativeArea" if region else "Country", "name": region or place})
            jobposting["applicantLocationRequirements"] = (
                eligibility[0] if len(eligibility) == 1 else eligibility
            )

        published = job.get("published")
        has_published_date = is_valid_date(published)
        dates_html = (
            f'Publicada <time datetime="{published}">{published}</time>. '
            if has_published_date else ""
        )
        # El catálogo de Remote OK se depura por antigüedad. Solo Jobicy
        # proporciona un vencimiento que podemos atribuir a la fuente.
        if job["source"] == "Jobicy":
            expires = job["expires"]
            jobposting["validThrough"] = expires
            dates_html += f'Vence según Jobicy el <time datetime="{expires}">{expires}</time>. '

        ficha = (
            '<section class="latam-wrap"><div class="latam-head">'
            '<p class="eyebrow">EMPLEOS LATAM · SIN REFERIDO</p>'
            f"<h1>{html.escape(job['title'])}</h1>"
            f"<p><strong>{html.escape(job['company'])}</strong> · Remoto · "
            f"Elegible desde: {html.escape(job['geo'])}"
            + (f" · {html.escape(job['type'])}" if job.get("type") else "")
            + (f" · {html.escape(job['salary'])}" if job.get("salary") else "")
            + f"</p><p>{html.escape(job.get('excerpt', ''))}</p>"
            f"<p>{dates_html}"
            "Esta vacante no tiene enlace de referido: aplicas directo en la "
            f"fuente, <a href=\"{html.escape(job['source_url'], quote=True)}\">{html.escape(job['source'])}</a>.</p>"
            f'<p><a class="latam-apply" href="{html.escape(job["apply_url"], quote=True)}" rel="noopener">Aplicar en {html.escape(job["source"])} →</a></p>'
            '<p><a href="/empleos-latam/">← Todos los empleos LATAM</a> · '
            '<a href="/empleos/">Vacantes de IA con referido verificado</a></p>'
            "</div></section>"
            + (_safe_jsonld_block(jobposting) if has_published_date else "")
        )
        pages[f"empleos-latam/{job['slug']}/index.html"] = render_page(
            page_title=f"{job['title']} — {job['company']} (remoto {job['geo']})",
            meta_description=(
                f"Remoto elegible desde {job['geo'][:40]} · "
                f"aplica en {job['source']} (sin referido)."
            )[:160],
            canonical_path=canonical,
            content_html=ficha,
            active_nav="empleos",
            noindex=True,
        )
    feed_items = sorted(
        [
            {
                "title": f"{r['title']} — {r['platform']}",
                "path": f"/empleos/{r['id']}/",
                "description": f"{r['summary']} {rss_country_label(r)}".strip(),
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

    # Noticias y blog (/noticias/): solo publica artículos con status=published,
    # approved_by no vacío y approved_at en formato YYYY-MM-DD.
    categories_html = "\n".join(
        f'      <li class="noticias-cat-pill">{html.escape(label)}</li>'
        for _, label in NOTICIAS_CATEGORIES
    )
    noticias_count_label = (
        f"{len(published_noticias)} {'publicación verificada' if len(published_noticias) == 1 else 'publicaciones verificadas'}"
        if published_noticias
        else "0 publicaciones todavía — flujo editorial listo"
    )
    noticias_index_content = render_template(
        noticias_tpl,
        {
            "categories_html": categories_html,
            "noticias_count_label": noticias_count_label,
            "noticias_list_html": render_noticias_cards(published_noticias),
        },
    )
    pages["noticias/index.html"] = render_page(
        page_title=f"Noticias y blog — {site['site_name']}",
        meta_description="Novedades verificadas sobre trabajo, inteligencia artificial, carreras del futuro, educación y búsqueda de empleo en Latinoamérica.",
        canonical_path="/noticias/",
        content_html=noticias_index_content,
        active_nav="noticias",
        noindex=True,
    )

    noticias_feed_items = [
        {
            "title": n["title"],
            "path": f"/noticias/{n['slug']}/",
            "description": n["description"],
            "pub_date": n["date"],
        }
        for n in published_noticias
    ]
    noticias_feed_xml = build_feed(site["domain"], noticias_feed_items)

    noticias_by_category = defaultdict(list)
    for noticia in published_noticias:
        noticias_by_category[noticia["category"]].append(noticia)

    for n in published_noticias:
        canonical = f"/noticias/{n['slug']}/"
        en_corto_html = ""
        if n["en_corto"]:
            bullets = "".join(f"<li>{html.escape(b)}</li>" for b in n["en_corto"])
            en_corto_html = (
                '<aside class="en-corto" aria-label="Resumen en corto">'
                '<p class="en-corto-title">En corto</p>'
                f"<ul>{bullets}</ul>"
                "</aside>"
            )
        cover_html = ""
        og_image = ""
        if n["cover_image"]:
            src = n["cover_image"]
            og_image = src if src.startswith("https://") else f"https://{site['domain']}{src if src.startswith('/') else '/' + src}"
            alt = html.escape(n["cover_alt"] or n["title"], quote=True)
            cap_parts = [html.escape(p) for p in (n["cover_caption"], n["cover_credit"]) if p]
            figcaption = f"<figcaption>{' · '.join(cap_parts)}</figcaption>" if cap_parts else ""
            cover_html = (
                '<figure class="noticia-cover">'
                f'<img src="{html.escape(src, quote=True)}" alt="{alt}" width="1600" height="900" loading="eager" decoding="async">'
                f"{figcaption}</figure>"
            )
        sources_html = ""
        if n["sources"]:
            src_items = []
            for s in n["sources"]:
                stitle = html.escape(str(s.get("title", "")).strip())
                surl = str(s.get("url", "")).strip()
                sdate = str(s.get("date", "")).strip()
                date_suffix = f' <span class="noticia-source-date">({html.escape(sdate)})</span>' if sdate else ""
                if surl.startswith("https://"):
                    src_items.append(f'<li><a href="{html.escape(surl, quote=True)}" target="_blank" rel="noopener">{stitle}</a>{date_suffix}</li>')
                else:
                    src_items.append(f"<li>{stitle}{date_suffix}</li>")
            sources_html = (
                '<section class="noticia-sources" aria-labelledby="titulo-fuentes">'
                '<h2 id="titulo-fuentes">Fuentes verificadas</h2>'
                f"<ul>{''.join(src_items)}</ul></section>"
            )
        updated_html = (
            f' · Actualizado el <time datetime="{n["updated"]}">{format_date_es(n["updated"])}</time>'
            if n["updated"] != n["date"]
            else ""
        )
        jsonld_obj: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": n["title"],
            "description": n["description"],
            "datePublished": n["date"],
            "dateModified": n["updated"],
            "author": {
                "@type": "Organization",
                "name": site["site_name"],
                "url": f"https://{site['domain']}/",
            },
            "inLanguage": site["language"],
            "editor": {"@type": "Person", "name": n["approved_by"]},
            "mainEntityOfPage": f"https://{site['domain']}{canonical}",
            "articleSection": n["category_label"],
        }
        if og_image:
            jsonld_obj["image"] = {
                "@type": "ImageObject",
                "url": og_image,
                "width": 1600,
                "height": 900,
            }
        breadcrumb_jsonld = build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Noticias y blog", "/noticias/"), (n["title"], canonical)],
            site["domain"],
        )
        jsonld_html = _safe_jsonld_block(jsonld_obj) + "\n" + breadcrumb_jsonld
        toc_html = ""
        try:
            from markdown import Markdown
            from markdown.extensions.toc import TocExtension

            renderer = Markdown(extensions=["extra", TocExtension(toc_depth="2-2", marker="")])
            body_html = renderer.convert(n["body_md"])
            if len(renderer.toc_tokens) >= 4:
                toc_items = []
                for section in renderer.toc_tokens:
                    anchor = html.escape(section["id"], quote=True)
                    label = html.escape(html.unescape(section["name"]))
                    toc_items.append(f'<li><a href="#{anchor}">{label}</a></li>')
                toc_html = (
                    '<nav class="noticia-toc" aria-label="En esta nota">'
                    '<p><strong>En esta nota</strong></p>'
                    f'<ol>{"".join(toc_items)}</ol></nav>'
                )
        except ImportError:
            body_html = "".join(f"<p>{html.escape(p)}</p>" for p in n["body_md"].split("\n\n") if p.strip())
        related = [
            item for item in noticias_by_category[n["category"]]
            if item["slug"] != n["slug"]
        ][:3]
        related_html = ""
        if related:
            related_items = "".join(
                f'<li><a href="/noticias/{html.escape(item["slug"], quote=True)}/">'
                f'{html.escape(item["title"])}</a></li>'
                for item in related
            )
            related_html = (
                '<section class="noticia-related" aria-labelledby="titulo-noticias-relacionadas">'
                '<h2 id="titulo-noticias-relacionadas">Más sobre este tema</h2>'
                f"<ul>{related_items}</ul></section>"
            )
        article_html = render_template(
            noticia_tpl,
            {
                "jsonld_html": jsonld_html,
                "category_label": n["category_label"],
                "title": n["title"],
                "drafted_by": n["drafted_by"],
                "approved_by": n["approved_by"],
                "date_iso": n["date"],
                "date_label": format_date_es(n["date"]),
                "updated_html": updated_html,
                "reading_time_label": f"{n['reading_minutes']} min de lectura",
                "en_corto_html": en_corto_html,
                "apply_top_html": discover_apply_top_html(n, platform_by_id),
                "pros_contras_html": discover_pros_contras_html(n),
                "faq_html": discover_faq_html(n),
                "cover_html": cover_html,
                "toc_html": toc_html,
                "body_html": body_html,
                "referral_html": render_noticia_referral(n["referral_id"], noticias_referrals),
                "sources_html": sources_html,
                "related_html": related_html,
            },
        )
        pages[f"noticias/{n['slug']}/index.html"] = render_page(
            page_title=f"{n['title']} — {site['site_name']}",
            meta_description=shorten(n["description"] or n["title"], width=160, placeholder="…"),
            canonical_path=canonical,
            content_html=article_html,
            active_nav="noticias",
            og_type="article",
            og_image=og_image or "/og-image.jpg",
            og_image_width="1600" if n["cover_image"] else "1200",
            og_image_height="900" if n["cover_image"] else "630",
            og_image_alt=(n["cover_alt"] or n["title"]) if n["cover_image"] else None,
            extra_head_html=(
                f'<meta property="article:published_time" content="{n["date"]}">\n  '
                f'<meta property="article:modified_time" content="{n["updated"]}">'
            ),
            noindex=True,
        )

    # 5c-bis. Mejor pagadas (/mejor-pagadas/): ranking automático y
    # compartible (adaptación del «top mejor pagado» que la competencia
    # empuja por Telegram, loop 19 dic distribución/conversión). Solo
    # roles abiertos CON referido real y paga publicada; orden por el
    # techo del rango, desempate por verificación más reciente. Se
    # regenera en cada build: nadie lo mantiene a mano y una cifra
    # vieja se ve vieja en su tarjeta (fecha de verificación).
    ranked_roles = sorted(
        (
            r for r in open_roles
            if parse_pay_top(r.get("pay")) is not None
            and has_referral(r, platform_by_id.get(r["platform_id"]))
        ),
        key=lambda r: (
            -parse_pay_top(r["pay"]),
            -(date.fromisoformat(r.get("last_verified") or r["first_seen"]).toordinal()),
            r["title"],
        ),
    )
    top_roles = ranked_roles[:10]
    # Loop 21 dic ronda 01:27: la captación de correo sale de la
    # cabecera y va tras la vacante #3 (primera tarjeta en el fold a
    # 390px; el correo se pide tras ver valor, no antes).
    if top_roles:
        cards = [
            render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
            for r in top_roles
        ]
        top_roles_first_html = (
            '<div class="ledger ledger--standalone">\n'
            + "\n".join(cards[:3]) + "\n</div>"
        )
        top_roles_rest_html = (
            '<div class="ledger ledger--standalone">\n'
            + "\n".join(cards[3:]) + "\n</div>"
            if len(cards) > 3 else ""
        )
    else:
        top_roles_first_html = (
            '<div class="empty-state">'
            "<p>Aún no hay roles con paga publicada y enlace de referido. "
            'Revisa <a href="/empleos/">todos los roles abiertos</a>.</p>'
            "</div>"
        )
        top_roles_rest_html = ""
    # Loop 21 dic ronda 02:27 (Astra 6.3): chips por tarifa mínima
    # publicada con conteo vivo; enlazan a landings /desde-<n>-usd/
    # (mismo criterio honesto que /desde-100-usd/: mínimo del rango,
    # un «hasta» no cuenta, solo referido verificado). Van tras el
    # ranking para no empujar la primera vacante fuera del fold 390px.
    def _pay_min_pub(r):
        pr = parse_pay_range(r.get("pay"))
        return pr[0] if pr else None
    _chips = []
    for _umbral in (15, 30, 50, 100):
        _n = sum(1 for r in open_roles
                 if (_pay_min_pub(r) or 0) >= _umbral
                 and has_referral(r, platform_by_id.get(r["platform_id"])))
        if _n:
            _chips.append(
                f'<a href="/desde-{_umbral}-usd/">Desde US${_umbral}/h · {_n}</a>')
    pay_threshold_chips = (
        '<p class="landing-actions"><span>Por tarifa mínima publicada:</span> '
        + " ".join(_chips) + "</p>" if _chips else "")
    decile_threshold, decile_n = top_decile_threshold(
        open_roles, platform_by_id)
    _med_val, _med_n_val = pay_median_midpoint(open_roles, platform_by_id)
    _p25, _p75, _band_n = pay_percentile_band(open_roles, platform_by_id)
    decile_line = (
        f'<p class="section-meta"><strong>En corto:</strong> '
        f'<strong>mediana US${_med_val:.0f}/h</strong>, '
        f'<strong>Top 10% desde US${decile_threshold:.0f}/h</strong>'
        + (f', rango habitual US${_p25:.0f}–{_p75:.0f}/h '
           f'(mitad central)' if _p25 is not None else '')
        + f' · n={decile_n} roles con paga y referido (percentil 90 del punto medio '
          f'publicado), corte {format_date_es(last_updated) if last_updated else "sin fecha"}'
        + ' · <a href="/top10.xml">RSS top 10%</a></p>'
        if decile_threshold is not None and _med_val is not None else ""
    )
    # RSS por umbral /top10.xml: distribución sin servidor (lectores,
    # bots y Telegram vía RSS) solo con referido verificado; cada
    # ítem enlaza a la ficha con UTM, nunca directo a la plataforma.
    top10_items = [
        {
            "title": f"{r['title']} — {r['platform']} · {r.get('pay', '')}",
            "path": f"/empleos/{r['id']}/?utm_source=rss&utm_medium=top10",
            "description": (
                f"{r.get('summary', '')} Paga publicada: {r.get('pay', '')}. "
                f"Verificado: {r.get('last_verified') or r['first_seen']}. "
                "La ficha enlaza con referido verificado."
            ),
            "pub_date": r.get("last_verified") or r["first_seen"],
        }
        for r in top_decile_roles(open_roles, platform_by_id)
    ]
    top10_feed_xml = build_feed(
        site["domain"], top10_items,
        title="TrabajaIA — Top 10% mejor pagado (RSS)",
        link_path="/mejor-pagadas/",
        description=(
            "Roles de entrenamiento de IA con referido verificado sobre "
            f"el umbral del top 10%: percentil 90 del punto medio "
            f"publicado de {decile_n} roles con paga y referido; "
            "empates exactos en el umbral quedan fuera."
        ),
    )
    share_title = (
        f"Top 10% mejor pagado en IA desde México: desde "
        f"US${decile_threshold:.0f}/h"
        if decile_threshold is not None
        else "Los roles de IA mejor pagados desde México"
    )
    mejor_pagadas_content = render_template(
        mejor_pagadas_tpl,
        {
            "top_count": str(len(top_roles)),
            "top_decile_line": decile_line,
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "top_roles_first_html": top_roles_first_html,
            "top_roles_rest_html": top_roles_rest_html,
            "pay_threshold_chips": pay_threshold_chips,
            "share_url": whatsapp_share_url(
                share_title,
                "/mejor-pagadas/", site["domain"],
            ),
            "share_telegram_url": telegram_share_url(
                share_title,
                "/mejor-pagadas/", site["domain"],
            ),
            "share_linkedin_url": linkedin_share_url(
                share_title,
                "/mejor-pagadas/", site["domain"],
            ),
        },
    )
    pages["mejor-pagadas/index.html"] = render_page(
        page_title=f"Roles de IA mejor pagados desde México — {site['site_name']}",
        meta_description=(
            # Loop 21 dic ronda 03:42: respuesta rápida con cifras
            # vivas en el snippet (mediana punto medio + top 10% +
            # muestra), solo referido verificado; sin muestra, texto
            # genérico honesto.
            f"Roles remotos de IA desde México: mediana US${_med:.0f}/h, "
            f"top 10% desde US${decile_threshold:.0f}/h ({_med_n} con paga "
            "y referido verificado). Ranking con fecha y enlace de referido."
            if (_med := pay_median_midpoint(open_roles, platform_by_id)[0])
            is not None and decile_threshold is not None
            and (_med_n := pay_median_midpoint(open_roles, platform_by_id)[1])
            else "Top de roles remotos de entrenamiento de IA mejor "
            "pagados, elegibles desde México, con paga publicada, "
            "fecha de verificación y enlace de referido."
        ),
        canonical_path="/mejor-pagadas/",
        og_image=og_top_path,
        og_image_alt="TrabajaIA: roles de IA mejor pagados desde México, top 10% por paga publicada",
        content_html=mejor_pagadas_content,
        hreflang=hreflang_html("/mejor-pagadas/", "/en/best-paying/", site["domain"]),
        lang_switch_url="/en/best-paying/",
        active_nav="empleos",
        # Loop 21 dic ronda 03:12: autodiscovery del RSS top 10% en el
        # head (lectores/bots lo detectan sin buscar el enlace en la
        # página); distribución automática solo referido verificado.
        extra_head_html=(
            '<link rel="alternate" type="application/rss+xml" '
            'title="TrabajaIA — Top 10% mejor pagado (RSS)" '
            f'href="https://{site["domain"]}/top10.xml">'
            + roles_collection_jsonld(
                top_roles, site["domain"],
                "Roles de IA mejor pagados desde México",
                "/mejor-pagadas/",
                "Ranking de roles remotos de entrenamiento de IA con "
                "paga publicada y enlace de referido verificado.")
        ),
    )
    sitemap_paths.append("/mejor-pagadas/")

    # 5c-bis2. Pulso semanal (/pulso/ + CSV CC BY): resumen citable del
    # tablero para que creadores/bots enlacen y traigan tráfico; cada
    # fila y cada fila del CSV enlaza a listados/fichas con referido.
    pulso = pulso_semanal_data(open_roles, platform_by_id)
    pulso_content = render_template(
        pulso_tpl,
        {
            "total_count": str(pulso["total"]),
            "median_label": (
                f"US${pulso['median']:.0f}/h" if pulso["median"] else "sin datos"
            ),
            "median_n": str(pulso["median_n"]),
            "new_count": str(pulso["new_count"]),
            "platform_count": str(len(pulso["platforms"])),
            "mexico_count": str(pulso["mexico_count"]),
            "top_platform_label": (
                f"{pulso['top_platform'][0]} ({pulso['top_platform'][2]} roles)"
                if pulso["top_platform"] else "sin datos"),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "country_rows_html": pulso_rows_html(pulso["countries"]),
            "platform_rows_html": pulso_rows_html(pulso["platforms"]),
            "share_url": whatsapp_share_url(
                "Pulso semanal de empleos en IA en LATAM", "/pulso/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Pulso semanal de empleos en IA en LATAM", "/pulso/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Pulso semanal de empleos en IA en LATAM", "/pulso/", site["domain"]),
        },
    )
    pages["pulso/index.html"] = render_page(
        page_title=f"Pulso semanal de empleos en IA en LATAM — {site['site_name']}",
        meta_description=(
            "Vacantes de entrenamiento de IA en Latinoamérica: paga "
            "mediana publicada, desglose por país y plataforma, CSV CC BY."
        ),
        canonical_path="/pulso/",
        content_html=pulso_content,
        active_nav="empleos",
    )
    pages["pulso/vacantes.csv"] = pulso_csv(pulso["roles"], site["domain"])
    sitemap_paths.append("/pulso/")
    # 5c-bis2b. Bitácora /cambios/ (loop 20 dic 2026): aperturas día a
    # día (patrón aitrainers.jobs) solo con fechas reales del tablero.
    cambios = cambios_data(open_roles, platform_by_id)
    cambios_content = render_template(
        cambios_tpl,
        {
            "total_count": str(cambios["total"]),
            "new_7d": str(cambios["new_7d"]),
            "verified_7d": str(cambios["verified_7d"]),
            "latest_label": (
                format_date_short_es(cambios["latest"])
                if cambios["latest"] else "sin datos"),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "day_rows_html": cambios_rows_html(cambios["days"]),
            "recent_rows_html": cambios_recent_html(cambios["roles"]),
            "share_url": whatsapp_share_url(
                "Cambios del tablero de empleos en IA en LATAM", "/cambios/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Cambios del tablero de empleos en IA en LATAM", "/cambios/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Cambios del tablero de empleos en IA en LATAM", "/cambios/", site["domain"]),
        },
    )
    pages["cambios/index.html"] = render_page(
        page_title=f"Cambios del tablero de empleos en IA, día a día — {site['site_name']}",
        meta_description=(
            "Aperturas y reverificaciones diarias de vacantes de "
            "entrenamiento de IA en Latinoamérica, con fechas reales."
        ),
        canonical_path="/cambios/",
        content_html=cambios_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/cambios/")
    pages["data/movimientos.json"] = movimientos_json(
        cambios, site["domain"], last_updated)

    # 5c-bis2c. ¿Contratando realmente? (/contratando/, loop 21 dic
    # 2026, idea Astra 6.3): actividad por plataforma desde fechas
    # reales, solo referido verificado; convierte intención «¿X está
    # contratando?» en clic a plataforma/ficha interna con UTM.
    contratando = contratando_data(open_roles, platform_by_id)
    contratando_content = render_template(
        contratando_tpl,
        {
            "total_count": str(contratando["total"]),
            "platform_count": str(len(contratando["rows"])),
            "active_count": str(contratando["active_platforms"]),
            "new_week_count": str(contratando["new_week"]),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "rows_html": contratando_rows_html(contratando["rows"]),
            "share_url": whatsapp_share_url(
                "¿Qué plataformas de IA están contratando desde México?",
                "/contratando/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "¿Qué plataformas de IA están contratando desde México?",
                "/contratando/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "¿Qué plataformas de IA están contratando desde México?",
                "/contratando/", site["domain"]),
        },
    )
    pages["contratando/index.html"] = render_page(
        page_title=f"¿Qué plataformas de IA están contratando desde México? — {site['site_name']}",
        meta_description=(
            f"{contratando['active_platforms']} plataformas con aperturas "
            f"vistas en 7 días y {contratando['total']} vacantes activas "
            "con referido verificado, elegibles desde México/LATAM."
        )[:160],
        canonical_path="/contratando/",
        content_html=contratando_content,
        # Página propia, no sección Empleos: sin activo en el nav
        # (AntiGravity 390, 21 dic: «Empleos» activo fuera de sección).
        active_nav="",
        extra_head_html=contratando_faq_jsonld(contratando),
    )
    sitemap_paths.append("/contratando/")


    # 5c-bis3. Buscador por CV 100% local (/busca-con-tu-cv/): hueco de
    # competencia (aitrainers/Humans Wanted exigen cuenta/entrevista;
    # Gemini Helio Alto 20 dic). El CV se analiza solo en el navegador,
    # sin fetch ni storage; solo vacantes con referido verificado.
    cv_roles = cv_roles_data(open_roles, platform_by_id, glossary)
    busca_cv_content = render_template(
        busca_cv_tpl,
        {
            "total_count": str(len(cv_roles)),
            "roles_json": json.dumps(cv_roles, ensure_ascii=False).replace("<", "\\u003c"),
            "share_url": whatsapp_share_url(
                "Encuentra vacantes IA con tu CV, sin subirlo", "/busca-con-tu-cv/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Encuentra vacantes IA con tu CV, sin subirlo", "/busca-con-tu-cv/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Encuentra vacantes IA con tu CV, sin subirlo", "/busca-con-tu-cv/", site["domain"]),
        },
    )
    pages["busca-con-tu-cv/index.html"] = render_page(
        page_title=f"Encuentra vacantes IA con tu CV, sin subirlo — {site['site_name']}",
        meta_description=(
            "Pega tu CV y encuentra vacantes remotas de entrenamiento de IA "
            "relacionadas. El análisis ocurre solo en tu navegador: tu CV "
            "no se envía ni se guarda."
        ),
        canonical_path="/busca-con-tu-cv/",
        content_html=busca_cv_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/busca-con-tu-cv/")


    # 5c-bis4. Datos abiertos (/datos-abiertos/): reúne CSV/RSS/llms ya
    # existentes + tarifas por tipo, para que creadores y agentes citen
    # el tablero y traigan tráfico a fichas con referido.
    datos_rows = datos_abiertos_rows(open_roles, platform_by_id)
    datos_content = render_template(
        datos_abiertos_tpl,
        {
            "total_count": str(pulso["total"]),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "type_rows_html": datos_abiertos_rows_html(datos_rows),
            "share_url": whatsapp_share_url(
                "Datos abiertos de empleos en IA en LATAM", "/datos-abiertos/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Datos abiertos de empleos en IA en LATAM", "/datos-abiertos/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Datos abiertos de empleos en IA en LATAM", "/datos-abiertos/", site["domain"]),
        },
    )
    pages["datos-abiertos/index.html"] = render_page(
        page_title=f"Datos abiertos de empleos en IA — {site['site_name']}",
        meta_description=(
            "CSV CC BY, RSS y tarifas por tipo de rol de vacantes remotas "
            "de entrenamiento de IA en LATAM, solo con referido verificado."
        ),
        canonical_path="/datos-abiertos/",
        content_html=datos_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/datos-abiertos/")
    # API JSON pública sin clave (loop 20 dic 2026): mismo dataset con
    # referido; CORS abierto solo en /api/* (Worker + _headers).
    pages["api/vacantes.json"] = api_vacantes_json(
        open_roles, platform_by_id, site["domain"], last_updated)

    # 5c-bis5. Privacidad (/privacidad/): página legal visible en el pie
    # (hallazgo AntiGravity 20 dic: ni home ni /novedades/ enlazaban
    # privacidad pese a pedir correo vía Buttondown). Sin absolutos.
    privacidad_content = render_template(
        privacidad_tpl,
        {"reference_label": format_date_es(last_updated) if last_updated else "sin datos"},
    )
    pages["privacidad/index.html"] = render_page(
        page_title=f"Privacidad — {site['site_name']}",
        meta_description=(
            "Qué guarda TrabajaIA en tu navegador, cómo funciona el "
            "boletín con Buttondown y los enlaces de referido, en "
            "palabras claras."
        ),
        canonical_path="/privacidad/",
        content_html=privacidad_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/privacidad/")

    # 5c-bis6. Verificador local de dominios (/verificar-dominio/):
    # intención anti-estafa en español; comparación 100% en navegador
    # contra el catálogo registrado, sin declarar estafa a ciegas.
    vd_catalog = verificar_dominio_catalog(active_platforms, open_roles, platform_by_id)
    vd_content = render_template(
        verificar_dominio_tpl,
        {
            "total_count": str(len(vd_catalog)),
            "catalog_json": json.dumps(
                vd_catalog, ensure_ascii=False, separators=(",", ":")
            ).replace("<", r"\u003c"),
            "share_url": whatsapp_share_url(
                "Verifica si un dominio de empleo en IA es el oficial",
                "/verificar-dominio/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Verifica si un dominio de empleo en IA es el oficial",
                "/verificar-dominio/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Verifica si un dominio de empleo en IA es el oficial",
                "/verificar-dominio/", site["domain"]),
        },
    )
    pages["verificar-dominio/index.html"] = render_page(
        page_title=f"Verificar dominio oficial de empleo en IA — {site['site_name']}",
        meta_description=(
            "Pega un enlace o correo y compáralo en tu navegador contra "
            "los dominios registrados de plataformas de entrenamiento "
            "de IA. Sin enviar nada a un servidor."
        ),
        canonical_path="/verificar-dominio/",
        content_html=vd_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/verificar-dominio/")

    # 5c-bis6b. Detector local de mensajes (/detector-estafas/): reglas
    # en el navegador sobre el texto pegado; complementa verificar
    # dominio sin declarar estafa ni legitimidad.
    de_content = render_template(
        detector_estafas_tpl,
        {
            "share_url": whatsapp_share_url(
                "Revisa si un mensaje de trabajo es sospechoso",
                "/detector-estafas/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Revisa si un mensaje de trabajo es sospechoso",
                "/detector-estafas/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Revisa si un mensaje de trabajo es sospechoso",
                "/detector-estafas/", site["domain"]),
        },
    )
    pages["detector-estafas/index.html"] = render_page(
        page_title=f"Detector de estafas de empleo en IA — {site['site_name']}",
        meta_description=(
            "Pega el mensaje sospechoso de WhatsApp, Telegram o correo y "
            "revisa sus señales en tu navegador. Sin enviar nada a un "
            "servidor y sin acusar en falso."
        ),
        canonical_path="/detector-estafas/",
        content_html=de_content,
        active_nav="",
        hreflang=hreflang_html("/detector-estafas/", "/en/scam-detector/", site["domain"]),
        lang_switch_url="/en/scam-detector/",
    )
    sitemap_paths.append("/detector-estafas/")

    # 5c-bis6c. English scam detector (/en/scam-detector/): same local
    # rules translated (plus check/gift-card patterns), reciprocal
    # hreflang so the EN button no longer drops the page (loop 19:42).
    de_en_content = render_template(
        scam_detector_en_tpl,
        {
            "share_url": whatsapp_share_url(
                "Check if a job message looks suspicious",
                "/en/scam-detector/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Check if a job message looks suspicious",
                "/en/scam-detector/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Check if a job message looks suspicious",
                "/en/scam-detector/", site["domain"]),
        },
    )
    pages["en/scam-detector/index.html"] = render_page(
        page_title=f"Job scam signal checker: check a suspicious message — {site['site_name']}",
        meta_description=(
            "Paste a suspicious WhatsApp, Telegram or email job offer and "
            "check its warning signals in your browser. Nothing is sent "
            "to a server."
        ),
        canonical_path="/en/scam-detector/",
        content_html=de_en_content,
        active_nav="",
        lang="en",
        hreflang=hreflang_html("/detector-estafas/", "/en/scam-detector/", site["domain"]),
        lang_switch_url="/detector-estafas/",
    )
    sitemap_paths.append("/en/scam-detector/")

    # 5c-bis6d. Práctica local de entrenamiento IA
    # (/practica-entrenamiento-ia/): 5 ejercicios originales con
    # corrección en el navegador; intención «practicar antes de
    # postular» que convierte a vacantes con referido (loop 19:57).
    pe_content = render_template(
        practica_ia_tpl,
        {
            "share_url": whatsapp_share_url(
                "Practica 5 tareas de entrenamiento de IA",
                "/practica-entrenamiento-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Practica 5 tareas de entrenamiento de IA",
                "/practica-entrenamiento-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Practica 5 tareas de entrenamiento de IA",
                "/practica-entrenamiento-ia/", site["domain"]),
        },
    )
    pages["practica-entrenamiento-ia/index.html"] = render_page(
        page_title=f"Practica entrenamiento de IA: 5 ejercicios gratis — {site['site_name']}",
        meta_description=(
            "5 ejercicios originales de entrenamiento de IA con "
            "corrección inmediata en tu navegador: rúbricas, "
            "alucinaciones e instrucciones, antes de postular."
        ),
        canonical_path="/practica-entrenamiento-ia/",
        content_html=pe_content,
        active_nav="",
    )
    sitemap_paths.append("/practica-entrenamiento-ia/")

    # 5c-bis6e. Biblioteca de errores de anotación IA
    # (/errores-anotacion-ia/): 5 errores frecuentes originales con
    # ejemplo mal/bien, enlazada a la práctica y a vacantes con
    # referido; intención «errores al anotar/evaluar IA» (loop 20:12).
    ea_content = render_template(
        errores_anotacion_tpl,
        {
            "share_url": whatsapp_share_url(
                "5 errores frecuentes al anotar respuestas de IA",
                "/errores-anotacion-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "5 errores frecuentes al anotar respuestas de IA",
                "/errores-anotacion-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "5 errores frecuentes al anotar respuestas de IA",
                "/errores-anotacion-ia/", site["domain"]),
        },
    )
    pages["errores-anotacion-ia/index.html"] = render_page(
        page_title=f"5 errores al anotar respuestas de IA — {site['site_name']}",
        meta_description=(
            "Los 5 errores frecuentes al anotar y evaluar respuestas "
            "de IA, con ejemplo mal y bien: rúbrica, alucinaciones, "
            "instrucciones y datos faltantes."
        ),
        canonical_path="/errores-anotacion-ia/",
        content_html=ea_content,
        active_nav="",
    )
    sitemap_paths.append("/errores-anotacion-ia/")

    # 5c-bis6f. Banco de tareas de muestra (/ejemplos-tareas-
    # entrenamiento-ia/): 5 muestras originales consigna/entrega/calidad,
    # enlazado a práctica y vacantes con referido; intención «ejemplos
    # de tareas de AI trainer» (loop 20:27, Gemini+Astra).
    et_content = render_template(
        ejemplos_tareas_tpl,
        {
            "share_url": whatsapp_share_url(
                "Ejemplos de tareas de AI trainer en español",
                "/ejemplos-tareas-entrenamiento-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Ejemplos de tareas de AI trainer en español",
                "/ejemplos-tareas-entrenamiento-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Ejemplos de tareas de AI trainer en español",
                "/ejemplos-tareas-entrenamiento-ia/", site["domain"]),
        },
    )
    pages["ejemplos-tareas-entrenamiento-ia/index.html"] = render_page(
        page_title=f"Ejemplos de tareas de AI trainer — {site['site_name']}",
        meta_description=(
            "5 ejemplos originales de tareas de entrenamiento de IA: "
            "clasificación, rúbrica, comparación, tono en español y "
            "verificación, con entrega y criterio de calidad."
        ),
        canonical_path="/ejemplos-tareas-entrenamiento-ia/",
        content_html=et_content,
        active_nav="",
    )
    sitemap_paths.append("/ejemplos-tareas-entrenamiento-ia/")

    # 5c-bis6g. Consignas en inglés (/instrucciones-entrenamiento-ia-
    # ingles/): 8 frases laborales originales con traducción contextual
    # y entrega esperada; intención «qué significa rate the response»
    # (loop 20:42, idea Astra 6.3 Light 20:27).
    ii_content = render_template(
        instrucciones_ingles_tpl,
        {
            "share_url": whatsapp_share_url(
                "Consignas en inglés al entrenar IA, explicadas",
                "/instrucciones-entrenamiento-ia-ingles/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Consignas en inglés al entrenar IA, explicadas",
                "/instrucciones-entrenamiento-ia-ingles/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Consignas en inglés al entrenar IA, explicadas",
                "/instrucciones-entrenamiento-ia-ingles/", site["domain"]),
        },
    )
    pages["instrucciones-entrenamiento-ia-ingles/index.html"] = render_page(
        page_title=(
            "Consignas en inglés al entrenar IA — "
            f"{site['site_name']}"),
        meta_description=(
            "Qué significa rate the response, follow the rubric, flag "
            "hallucinations y golden response: 8 consignas en inglés "
            "del entrenamiento de IA, explicadas en español."),
        canonical_path="/instrucciones-entrenamiento-ia-ingles/",
        content_html=ii_content,
        active_nav="",
    )
    sitemap_paths.append("/instrucciones-entrenamiento-ia-ingles/")

    # 5c-bis6h. Justificar evaluaciones en inglés (/justificar-
    # respuestas-ia-ingles/): 21 frases originales por criterio con
    # traducción y copiar local; intención «cómo justificar mi
    # evaluación en inglés» (loop 20:57, idea Astra 6.3 Light 20:42).
    jr_content = render_template(
        justificar_ingles_tpl,
        {
            "share_url": whatsapp_share_url(
                "Frases en inglés para justificar evaluaciones de IA",
                "/justificar-respuestas-ia-ingles/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Frases en inglés para justificar evaluaciones de IA",
                "/justificar-respuestas-ia-ingles/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Frases en inglés para justificar evaluaciones de IA",
                "/justificar-respuestas-ia-ingles/", site["domain"]),
        },
    )
    pages["justificar-respuestas-ia-ingles/index.html"] = render_page(
        page_title=(
            "Justificar evaluaciones de IA en inglés — "
            f"{site['site_name']}"),
        meta_description=(
            "21 frases en inglés para justificar tu evaluación de una "
            "respuesta de IA por criterio, con traducción al español "
            "y botón para copiar."),
        canonical_path="/justificar-respuestas-ia-ingles/",
        content_html=jr_content,
        active_nav="",
    )
    sitemap_paths.append("/justificar-respuestas-ia-ingles/")

    # 5c-bis6i. Revisar justificación (/revisar-justificacion-ia/):
    # editor local por reglas (claridad/evidencia/especificidad), sin
    # enviar ni almacenar el texto ni simular calificación oficial;
    # intención «revisar mi justificación de evaluación IA» (loop
    # 21:12, idea Astra 6.3 Light 20:57).
    rj_content = render_template(
        revisar_justificacion_tpl,
        {
            "share_url": whatsapp_share_url(
                "Revisa tu justificación de evaluación de IA",
                "/revisar-justificacion-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Revisa tu justificación de evaluación de IA",
                "/revisar-justificacion-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Revisa tu justificación de evaluación de IA",
                "/revisar-justificacion-ia/", site["domain"]),
        },
    )
    pages["revisar-justificacion-ia/index.html"] = render_page(
        page_title=(
            "Revisar tu justificación de evaluación de IA — "
            f"{site['site_name']}"),
        meta_description=(
            "Pega tu justificación de evaluación y revisa claridad, "
            "evidencia y especificidad con reglas locales en tu "
            "navegador, sin guardar tu texto."),
        canonical_path="/revisar-justificacion-ia/",
        content_html=rj_content,
        active_nav="",
    )
    sitemap_paths.append("/revisar-justificacion-ia/")

    # 5c-bis6j. Requisitos de equipo (/requisitos-equipo-entrenamiento-ia/):
    # selector local computadora/celular/micrófono/cámara/conexión; el
    # catálogo no publica requisitos por vacante, solo se clasifica por
    # tipo de rol (voz/video) y lo demás se declara desconocido (loop
    # 21:27, idea Astra 6.3 Light 21:12).
    def _es_voz(r):
        t = (r.get("title", "") + " " + r.get("type", "")).lower()
        return any(k in t for k in ("voice", "audio", "voz", "speech"))
    def _es_video(r):
        t = (r.get("title", "") + " " + r.get("type", "")).lower()
        return "video" in t
    re_content = render_template(
        requisitos_equipo_tpl,
        {
            "total_count": str(len(open_roles)),
            "voice_count": str(sum(1 for r in open_roles if _es_voz(r))),
            "video_count": str(sum(1 for r in open_roles if _es_video(r))),
            "share_url": whatsapp_share_url(
                "¿Tu equipo alcanza para trabajar entrenando IA?",
                "/requisitos-equipo-entrenamiento-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "¿Tu equipo alcanza para trabajar entrenando IA?",
                "/requisitos-equipo-entrenamiento-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "¿Tu equipo alcanza para trabajar entrenando IA?",
                "/requisitos-equipo-entrenamiento-ia/", site["domain"]),
        },
    )
    pages["requisitos-equipo-entrenamiento-ia/index.html"] = render_page(
        page_title=(
            "Requisitos de equipo para entrenar IA — "
            f"{site['site_name']}"),
        meta_description=(
            "Marca tu equipo (computadora o celular, micrófono, cámara "
            "y conexión) y mira qué vacantes de entrenamiento de IA "
            "puedes intentar hoy."),
        canonical_path="/requisitos-equipo-entrenamiento-ia/",
        content_html=re_content,
        active_nav="",
    )
    sitemap_paths.append("/requisitos-equipo-entrenamiento-ia/")

    # 5c-bis6k. Traducir experiencia (/traducir-experiencia-a-ia/):
    # selector local experiencia real -> competencias en inglés para el
    # perfil; nunca inventa experiencia (loop 21:57, idea Astra 21:42).
    te_content = render_template(
        traducir_experiencia_tpl,
        {
            "total_count": str(len(open_roles)),
            "share_url": whatsapp_share_url(
                "Tu experiencia ya cuenta para entrenar IA",
                "/traducir-experiencia-a-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Tu experiencia ya cuenta para entrenar IA",
                "/traducir-experiencia-a-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Tu experiencia ya cuenta para entrenar IA",
                "/traducir-experiencia-a-ia/", site["domain"]),
        },
    )
    pages["traducir-experiencia-a-ia/index.html"] = render_page(
        page_title=(
            "Traduce tu experiencia a entrenamiento de IA — "
            f"{site['site_name']}"),
        meta_description=(
            "Marca tu experiencia real (atención al cliente, docencia, "
            "redacción y más) y obtén tus competencias transferibles en "
            "inglés para postularte a entrenar IA."),
        canonical_path="/traducir-experiencia-a-ia/",
        content_html=te_content,
        active_nav="",
    )
    sitemap_paths.append("/traducir-experiencia-a-ia/")

    # 5c-bis6l. Qué significa esta vacante (/que-significa-esta-vacante/):
    # interpretador local de descripciones en inglés por palabras clave;
    # nunca garantiza elegibilidad ni legitimidad (loop 22:12, Astra).
    qv_content = render_template(
        que_significa_tpl,
        {
            "total_count": str(len(open_roles)),
            "share_url": whatsapp_share_url(
                "¿Qué significa esta vacante de entrenamiento de IA?",
                "/que-significa-esta-vacante/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "¿Qué significa esta vacante de entrenamiento de IA?",
                "/que-significa-esta-vacante/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "¿Qué significa esta vacante de entrenamiento de IA?",
                "/que-significa-esta-vacante/", site["domain"]),
        },
    )
    pages["que-significa-esta-vacante/index.html"] = render_page(
        page_title=(
            "¿Qué significa esta vacante de IA? Te la explicamos — "
            f"{site['site_name']}"),
        meta_description=(
            "Pega la descripción en inglés de una vacante de "
            "entrenamiento de IA y te explicamos en español qué pide: "
            "idioma, país, paga, contrato y banderas rojas."),
        canonical_path="/que-significa-esta-vacante/",
        content_html=qv_content,
        active_nav="",
    )
    sitemap_paths.append("/que-significa-esta-vacante/")

    # 5c-bis6m. Trabajos de IA por perfil (/trabajos-ia-para/<perfil>/):
    # intención «trabajos de IA para docentes/finanzas/atención al
    # cliente»; competencias EN copiables + vacantes compatibles solo
    # con referido verificado, compatibilidad por tipo declarado o
    # título (finanzas), nunca promete selección (loop 22:42, Gemini
    # 21:57 + Astra 6.3 Light 22:42: CTA ancho completo, vacío honesto).
    _tp_profiles = [
        {
            "slug": "docentes", "name": "Docentes",
            "heading": "Trabajos de IA para docentes: tu criterio ya es la vacante",
            "intro": ("Evaluar respuestas de IA es, en el fondo, calificar "
                      "con rúbrica y justificar la nota: justo lo que un "
                      "docente hace a diario. Abajo tienes tus competencias "
                      "en inglés listas para copiar y las vacantes abiertas "
                      "compatibles con ese perfil, solo con enlace de "
                      "referido verificado."),
            "types": {"Evaluación en español", "Rúbricas / evaluación",
                      "Evaluación generalista"},
            "title_re": None,
            "skills": [
                ("Calificar contra una rúbrica y justificar cada nota",
                 "Experienced in rubric-based assessment with written justification for each score"),
                ("Detectar errores de razonamiento y explicarlos claro",
                 "Skilled at spotting reasoning errors and explaining corrections clearly"),
                ("Dar retroalimentación útil y accionable",
                 "Provides specific, actionable feedback that improves the next attempt"),
                ("Seguir lineamientos detallados sin perder criterio",
                 "Follows detailed guidelines while applying sound professional judgment"),
            ],
        },
        {
            "slug": "finanzas", "name": "Finanzas y contabilidad",
            "heading": "Trabajos de IA para finanzas: revisa lo que la IA calcula",
            "intro": ("Las plataformas buscan contadores y financieros que "
                      "detecten errores en trabajo generado por IA: cifras "
                      "que no cuadran, supuestos flojos, reportes mal "
                      "armados. Abajo, tus competencias en inglés y las "
                      "vacantes de finanzas abiertas con referido verificado."),
            "types": {"Finanzas / contabilidad"},
            "title_re": r"financ|account|tax|quant",
            "skills": [
                ("Revisar estados y reportes financieros buscando errores",
                 "Reviews financial statements and reports to detect errors and inconsistencies"),
                ("Validar cifras contra su fuente y documentar diferencias",
                 "Validates figures against source documents and documents every discrepancy"),
                ("Explicar supuestos y riesgos con criterio profesional",
                 "Explains assumptions, estimates and risks with professional judgment"),
                ("Trabajar con hojas de cálculo y datos estructurados",
                 "Comfortable working with spreadsheets and structured financial data"),
            ],
        },
        {
            "slug": "atencion-al-cliente", "name": "Atención al cliente",
            "heading": "Trabajos de IA para atención al cliente: tu paciencia vale",
            "intro": ("Quien atiende clientes sabe leer intención, tono y "
                      "frustración entre líneas: eso mismo se evalúa en las "
                      "respuestas de un asistente de IA. Abajo, tus "
                      "competencias en inglés y las vacantes abiertas "
                      "compatibles, solo con referido verificado."),
            "types": {"Evaluación generalista", "Evaluación en español",
                      "Entrenamiento de IA"},
            "title_re": None,
            "skills": [
                ("Entender qué pide el cliente aunque lo diga mal",
                 "Identifies the real user intent behind unclear or frustrated messages"),
                ("Responder claro, amable y sin rodeos",
                 "Writes clear, friendly, to-the-point responses in Spanish and English"),
                ("Seguir guiones y políticas sin sonar robot",
                 "Follows scripts and policies while keeping a natural, human tone"),
                ("Documentar casos y escalar con contexto completo",
                 "Documents cases thoroughly and escalates with full context"),
            ],
        },
    ]
    _tp_hub_links = []
    for _tp in _tp_profiles:
        _tp_roles = [
            r for r in open_roles
            if has_referral(r, platform_by_id.get(r["platform_id"]))
            and (r["type"] in _tp["types"]
                 or (_tp["title_re"] and re.search(
                     _tp["title_re"], r["title"], re.IGNORECASE)))
        ]
        _tp_roles.sort(
            key=lambda r: parse_pay_top(r.get("pay")) or 0, reverse=True)
        _tp_shown = _tp_roles[:12]
        _tp_path = f"/trabajos-ia-para/{_tp['slug']}/"
        _tp_hub_links.append((_tp["name"], _tp_path, len(_tp_roles)))
        _tp_skills_html = "".join(
            f'<li>{html.escape(es)}'
            f'<span class="tp-en" lang="en">{html.escape(en)}</span>'
            f'<button type="button" class="tp-copy" '
            f'data-copy="{html.escape(en, quote=True)}">Copiar frase</button></li>'
            for es, en in _tp["skills"])
        if _tp_shown:
            _tp_jobs_html = "".join(
                f'<li><a class="tp-job" href="/empleos/{html.escape(r["id"])}/'
                f'?utm_source=trabajos-ia-para&amp;utm_medium={_tp["slug"]}">'
                f'<b>{html.escape(r["title"])}</b>'
                f'<span>{html.escape(r["platform"])} · {html.escape(r["type"])}'
                + (f' · Paga publicada: {html.escape(role_pay_label(r))}'
                   if r.get("pay") else " · Paga no publicada")
                + ' · Referido verificado ›</span></a></li>'
                for r in _tp_shown)
            _tp_jobs_note = (
                f"Hoy hay {len(_tp_roles)} vacantes abiertas compatibles "
                f"con este perfil y con referido verificado"
                + (f"; mostramos las {len(_tp_shown)} de mayor paga "
                   "publicada." if len(_tp_roles) > len(_tp_shown) else ".")
                + " La compatibilidad es por tipo de rol declarado, no "
                  "una promesa de que pidan tu profesión.")
            _tp_cta = f"Ver {len(_tp_roles)} vacantes compatibles ↓"
        else:
            _tp_jobs_html = (
                '<li><a class="tp-job" href="/descubre/">'
                '<b>Explorar otros empleos de IA</b>'
                '<span>Ver el mazo de vacantes abiertas con referido ›'
                '</span></a></li>')
            _tp_jobs_note = (
                "Hoy no encontramos vacantes abiertas relacionadas con "
                "este perfil. Vuelve pronto: el catálogo se actualiza y "
                "esta página se regenera sola.")
            _tp_cta = "Ver vacantes abiertas ↓"
        _tp_others = " · ".join(
            f'<a href="/trabajos-ia-para/{o["slug"]}/">{html.escape(o["name"])}</a>'
            for o in _tp_profiles if o["slug"] != _tp["slug"])
        _tp_content = render_template(trabajos_para_tpl, {
            "profile_name": _tp["name"],
            "heading": _tp["heading"],
            "intro": _tp["intro"],
            "cta_label": _tp_cta,
            "skills_html": _tp_skills_html,
            "jobs_note": _tp_jobs_note,
            "jobs_html": _tp_jobs_html,
            "other_profiles_html": _tp_others,
            "share_url": whatsapp_share_url(_tp["heading"], _tp_path,
                                            site["domain"]),
            "share_telegram_url": telegram_share_url(
                _tp["heading"], _tp_path, site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                _tp["heading"], _tp_path, site["domain"]),
        })
        pages[f"trabajos-ia-para/{_tp['slug']}/index.html"] = render_page(
            page_title=f"{_tp['heading']} — {site['site_name']}",
            meta_description=(
                f"Vacantes de entrenamiento de IA compatibles con "
                f"{_tp['name'].lower()}, solo con referido verificado, "
                f"y tus competencias en inglés listas para copiar."),
            canonical_path=_tp_path,
            content_html=_tp_content,
            active_nav="",
            extra_head_html=(
                "" if _tp_roles else
                '<meta name="robots" content="noindex, follow">'),
        )
        if _tp_roles:
            sitemap_paths.append(_tp_path)
    _tp_hub_html = "".join(
        f'<li><a class="tp-job" href="{path}">'
        f'<b>Trabajos de IA para {html.escape(name.lower())}</b>'
        f'<span>{n} vacantes compatibles abiertas con referido '
        f'verificado ›</span></a></li>'
        for name, path, n in _tp_hub_links)
    _tp_hub_content = render_template(trabajos_para_tpl, {
        "profile_name": "Todos los perfiles",
        "heading": "Trabajos de IA según tu perfil, sin empezar de cero",
        "intro": ("No necesitas ser programador para entrenar IA: las "
                  "plataformas buscan criterio de docentes, financieros y "
                  "gente de atención al cliente. Elige tu perfil y copia "
                  "tus competencias en inglés."),
        "cta_label": "Ver perfiles ↓",
        "skills_html": ("<li>Elige tu perfil abajo: cada página trae "
                        "tus competencias en inglés listas para copiar "
                        "y las vacantes compatibles de hoy.</li>"),
        "jobs_note": "Cada perfil lista solo vacantes abiertas con "
                     "referido verificado.",
        "jobs_html": _tp_hub_html,
        "other_profiles_html": " · ".join(
            f'<a href="{path}">{html.escape(name)}</a>'
            for name, path, _n in _tp_hub_links),
        "share_url": whatsapp_share_url(
            "Trabajos de IA según tu perfil",
            "/trabajos-ia-para/", site["domain"]),
        "share_telegram_url": telegram_share_url(
            "Trabajos de IA según tu perfil",
            "/trabajos-ia-para/", site["domain"]),
        "share_linkedin_url": linkedin_share_url(
            "Trabajos de IA según tu perfil",
            "/trabajos-ia-para/", site["domain"]),
    })
    pages["trabajos-ia-para/index.html"] = render_page(
        page_title=(f"Trabajos de IA por perfil: docentes, finanzas y "
                    f"atención al cliente — {site['site_name']}"),
        meta_description=(
            "Trabajos remotos de entrenamiento de IA según tu experiencia: "
            "docencia, finanzas o atención al cliente, con referido "
            "verificado."),
        canonical_path="/trabajos-ia-para/",
        content_html=_tp_hub_content,
        active_nav="",
    )
    sitemap_paths.append("/trabajos-ia-para/")

    # 5c-bis6m2. Diccionario de puestos equivalentes
    # (/diccionario-puestos-ia/): puesto tradicional -> título en
    # inglés usado en ofertas de entrenamiento de IA; cada entrada
    # solo aparece si hoy hay vacantes abiertas con referido
    # verificado cuyo título coincide con el patrón declarado
    # (loop 23:12, idea Astra 6.3 Light 22:42). Nunca promete
    # equivalencia de requisitos, selección, elegibilidad ni pago.
    _dp_entries = [
        ("Profesor/a de matemáticas", "Mathematics AI Training Expert",
         "matematicas docente maestro tutor algebra calculo",
         r"mathematics"),
        ("Químico/a", "Chemistry Expert / AI Trainer",
         "quimica laboratorio quimico",
         r"chemistr"),
        ("Biólogo/a", "Biology Expert / AI Trainer",
         "biologia biologo ciencias naturales",
         r"biolog"),
        ("Físico/a", "Physics Expert / AI Trainer",
         "fisica fisico",
         r"physics"),
        ("Contador/a", "Accountant / Accounting Expert",
         "contabilidad contador contable finanzas impuestos",
         r"account|tax accountant"),
        ("Auditor/a", "Auditor",
         "auditoria auditor control interno",
         r"\bauditor\b"),
        ("Analista financiero / FP&A", "FP&A Analyst / Finance Expert",
         "finanzas financiero analista fp&a tesoreria",
         r"fp&a|finance expert|financial"),
        ("Programador/a", "Software Engineering AI Trainer",
         "programador desarrollador software codigo ingeniero de software",
         r"software engineering|technical project builder"),
        ("Diseñador/a gráfico/a", "Senior Designer / Art Director",
         "disenador diseno grafico director de arte",
         r"designers"),
        ("Abogado/a", "Legal Professional",
         "abogado legal derecho juridico",
         r"legal professionals"),
        ("Médico/a", "Healthcare & Medical Expert",
         "medico medicina salud dermatologo clinico",
         r"healthcare|dermatologist"),
        ("Economista", "Economist",
         "economista economia",
         r"economists"),
        ("Gerente de producto", "Product Manager",
         "product manager gerente de producto producto",
         r"product managers"),
        ("Traductor/a y lingüista (español)",
         "Spanish Linguistic / Language Expert",
         "traductor linguista idioma espanol interprete corrector",
         r"spanish linguistic|spanish language|bilingual expert|spanish bilingual"),
        ("Locutor/a y talento de voz", "Voice Talent / Audio Recording Expert",
         "locutor voz audio grabacion doblaje",
         r"voice talent|audio recording"),
        ("Analista de datos", "Data Analysis Expert",
         "datos analista data excel reportes",
         r"data analysis"),
        ("Investigador/a de mercado", "Market Research Expert",
         "investigacion de mercado encuestas insights",
         r"market research"),
        ("Ingeniero/a (eléctrico, civil, mecánico)",
         "Engineering Expert",
         "ingeniero ingenieria electrica civil mecanica",
         r"engineering expert"),
        ("Animador/a", "Animation Expert",
         "animador animacion motion",
         r"animation expert"),
        ("Evaluador/a de calidad en español",
         "Quality Assurance Rater (Spanish)",
         "calidad qa evaluador atencion al cliente soporte",
         r"quality assurance rater|android ai evaluator"),
        ("Generalista / evaluador de respuestas",
         "Generalist / AI Evaluator",
         "generalista evaluador anotador sin experiencia rubricas",
         r"generalist|rubrics expert|ai trainer specialist|global ai expert"),
    ]
    _dp_cards = []
    for _dp_name, _dp_en, _dp_kw, _dp_re in _dp_entries:
        _dp_roles = [
            r for r in open_roles
            if has_referral(r, platform_by_id.get(r["platform_id"]))
            and re.search(_dp_re, r["title"], re.IGNORECASE)
        ]
        if not _dp_roles:
            continue
        _dp_roles.sort(
            key=lambda r: parse_pay_top(r.get("pay")) or 0, reverse=True)
        _dp_jobs = "".join(
            f'<a class="dp-job" href="/empleos/{html.escape(r["id"])}/'
            f'?utm_source=diccionario-puestos&amp;utm_medium=tarjeta">'
            f'<b lang="en">{html.escape(r["title"])}</b>'
            f'<span>{html.escape(r["platform"])} · '
            + (f'Paga publicada: {html.escape(role_pay_label(r))}'
               if r.get("pay") else "Paga no publicada")
            + ' · Referido verificado ›</span></a>'
            for r in _dp_roles[:3])
        _dp_cards.append((len(_dp_roles),
            f'<article class="dp-card dp-entry" '
            f'data-search="{html.escape(_dp_name + " " + _dp_en + " " + _dp_kw, quote=True)}">'
            f'<h2>{html.escape(_dp_name)}</h2>'
            f'<p class="dp-en" lang="en">→ {html.escape(_dp_en)}</p>'
            f'<p class="dp-count">Hoy: {len(_dp_roles)} '
            + ("vacante abierta" if len(_dp_roles) == 1
               else "vacantes abiertas")
            + ' con ese título y referido verificado'
            + (f' (mostramos {min(3, len(_dp_roles))} de mayor paga '
               'publicada)' if len(_dp_roles) > 3 else '')
            + '.</p>'
            f'<div class="dp-jobs">{_dp_jobs}</div></article>'))
    _dp_cards.sort(key=lambda c: c[0], reverse=True)
    _dp_content = render_template(diccionario_puestos_tpl, {
        "entries_note": (
            f"{len(_dp_cards)} puestos con vacantes abiertas hoy. "
            "El conteo se regenera con el catálogo; la paga es la "
            "publicada por cada plataforma, no una garantía."),
        "entries_html": "".join(c for _n, c in _dp_cards),
        "share_url": whatsapp_share_url(
            "¿Cómo se llama tu puesto en las ofertas de IA?",
            "/diccionario-puestos-ia/", site["domain"]),
        "share_telegram_url": telegram_share_url(
            "¿Cómo se llama tu puesto en las ofertas de IA?",
            "/diccionario-puestos-ia/", site["domain"]),
        "share_linkedin_url": linkedin_share_url(
            "¿Cómo se llama tu puesto en las ofertas de IA?",
            "/diccionario-puestos-ia/", site["domain"]),
    })
    pages["diccionario-puestos-ia/index.html"] = render_page(
        page_title=("Diccionario de puestos IA: tu rol en inglés | "
                    f"{site['site_name']}"),
        meta_description=(
            "Busca tu profesión y descubre cómo se llama en ofertas de "
            "entrenamiento IA en inglés. Vacantes remotas verificadas "
            "para LATAM en TrabajaIA."),
        canonical_path="/diccionario-puestos-ia/",
        content_html=_dp_content,
        active_nav="",
        extra_head_html=(
            "" if _dp_cards else
            '<meta name="robots" content="noindex, follow">'),
    )
    if _dp_cards:
        sitemap_paths.append("/diccionario-puestos-ia/")

    # 5c-bis6n. Alternativas a <plataforma> (/alternativas/<slug>/):
    # intención «alternativas a Mercor/Outlier…» en español; solo datos
    # del catálogo (vacantes abiertas con referido, tipos compartidos,
    # tarifa publicada), indexable solo con >=3 alternativas distintas
    # (loop 22:57, Gemini Helio Alto + Astra 6.3 Light: explicar cada
    # recomendación, nunca prometer pagos ni equivalencia).
    _al_by_platform: dict[str, list] = {}
    for _r in open_roles:
        _al_by_platform.setdefault(_r["platform_id"], []).append(_r)
    _al_cutoff = max(
        (r.get("last_verified") or "" for r in open_roles), default="")
    # Mercor y Outlier ya tienen página editorial en
    # data/alternativas/ (/alternativas/mercor/, /outlier/): no
    # canibalizarlas; programáticas solo para el resto.
    _al_editorial = {"mercor", "outlier"}
    _al_targets = [
        pid for pid, rs in _al_by_platform.items() if rs]
    _al_hub_links = []
    for _pid in sorted(_al_targets,
                       key=lambda x: -len(_al_by_platform[x])):
        _plat = platform_by_id.get(_pid, {"id": _pid, "name": _pid})
        _own = _al_by_platform[_pid]
        _own_types = {r["type"] for r in _own}
        _alts = []
        for _oid, _ors in _al_by_platform.items():
            if _oid == _pid:
                continue
            _ref = [r for r in _ors if has_referral(
                r, platform_by_id.get(_oid))]
            if not _ref:
                continue
            _shared = sorted(_own_types & {r["type"] for r in _ref})
            _alts.append((_oid, _ref, _shared))
        _alts.sort(key=lambda a: (-len(a[2]), -len(a[1])))
        _alts = _alts[:4]
        _path = f"/alternativas/{_pid}/"
        _total_ref = sum(len(a[1]) for a in _alts)
        _al_hub_links.append((_plat["name"], _path, _total_ref))
        if _pid in _al_editorial:
            continue
        _cards = []
        for _oid, _ref, _shared in _alts:
            _oplat = platform_by_id.get(_oid, {"name": _oid})
            _ref_sorted = sorted(
                _ref, key=lambda r: parse_pay_top(r.get("pay")) or 0,
                reverse=True)
            _lows = [parse_pay_low(r.get("pay")) for r in _ref]
            _tops = [parse_pay_top(r.get("pay")) for r in _ref]
            _lows = [x for x in _lows if x]
            _tops = [x for x in _tops if x]
            _pay_label = (
                f"Tarifas publicadas en sus vacantes abiertas: "
                f"US${min(_lows):g}–{max(_tops):g}/hora (publicada, "
                f"no garantizada). " if _lows and _tops else
                "Tarifa no publicada en la mayoría de sus vacantes. ")
            _why = (
                f"Comparte con {_plat['name']}: "
                f"{', '.join(_shared)}. " if _shared else
                f"Otro tipo de rol que {_plat['name']}, útil si "
                f"quieres ampliar tu búsqueda. ")
            _jobs = "".join(
                f'<li><a class="al-job" href="/empleos/'
                f'{html.escape(r["id"])}/?utm_source=alternativas'
                f'&amp;utm_medium={_pid}">'
                f'<b>{html.escape(r["title"])}</b>'
                f'<span>{html.escape(r["type"])}'
                + (f' · Paga publicada: {html.escape(role_pay_label(r))}'
                   if r.get("pay") else " · Paga no publicada")
                + ' · Referido verificado ›</span></a></li>'
                for r in _ref_sorted[:3])
            _cards.append(
                f'<div class="al-card"><h2>'
                f'<a href="/plataformas/{_oid}/">'
                f'{html.escape(_oplat["name"])}</a>: '
                f'{len(_ref)} vacantes abiertas con referido</h2>'
                f'<p class="al-note">{html.escape(_why)}'
                f'{html.escape(_pay_label)}</p>'
                f'<ul class="al-jobs">{_jobs}</ul></div>')
        _own_ref = sum(1 for r in _own if has_referral(r, _plat))
        _intro = (
            f"Hoy {_plat['name']} tiene {len(_own)} vacantes abiertas "
            f"en nuestro catálogo"
            + (f", {_own_ref} con enlace de referido verificado"
               if _own_ref else
               ", ninguna con enlace de referido verificado")
            + f". Si no te aceptaron, no hay tareas de tu perfil o "
              f"quieres comparar, estas plataformas tienen vacantes "
              f"abiertas parecidas con referido verificado: "
              f"{_total_ref} en total, ordenadas por tipo de rol "
              f"compartido.")
        _others = " · ".join(
            f'<a href="/alternativas/{o}/">Alternativas a '
            f'{html.escape(platform_by_id.get(o, {}).get("name", o))}</a>'
            for o in _al_targets if o != _pid)
        _content = render_template(alternativas_tpl, {
            "platform_name": _plat["name"],
            "platform_slug": _pid,
            "heading": f"Alternativas a {_plat['name']}: vacantes de "
                       f"IA parecidas abiertas hoy",
            "intro": _intro,
            "cta_label": f"Ver {_total_ref} vacantes en alternativas ↓",
            "alternatives_html": "".join(_cards),
            "cutoff_label": _al_cutoff,
            "other_links_html": _others,
            "share_url": whatsapp_share_url(
                f"Alternativas a {_plat['name']}", _path,
                site["domain"]),
            "share_telegram_url": telegram_share_url(
                f"Alternativas a {_plat['name']}", _path,
                site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                f"Alternativas a {_plat['name']}", _path,
                site["domain"]),
        })
        pages[f"alternativas/{_pid}/index.html"] = render_page(
            page_title=(f"Alternativas a {_plat['name']}: vacantes "
                        f"de IA en LATAM — {site['site_name']}"),
            meta_description=(
                f"Vacantes activas de entrenamiento de IA desde "
                f"México y LATAM en plataformas alternativas a "
                f"{_plat['name']}, con referido verificado."),
            canonical_path=_path,
            content_html=_content,
            active_nav="",
            extra_head_html=(
                "" if len(_alts) >= 3 else
                '<meta name="robots" content="noindex, follow">'),
        )
        if len(_alts) >= 3:
            sitemap_paths.append(_path)

    # 5c-bis7. Viñetas de CV honestas (/cv-ia/): intención de búsqueda
    # «qué poner en mi CV para entrenar IA» en español; ejemplos ES/EN
    # sin experiencia inventada (Astra 6.3 Light 20 dic), copiar local.
    cvia_content = render_template(
        cv_ia_tpl,
        {
            "total_count": str(pulso["total"]),
            "share_url": whatsapp_share_url(
                "Tu CV para entrenar IA: ejemplos honestos ES/EN",
                "/cv-ia/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Tu CV para entrenar IA: ejemplos honestos ES/EN",
                "/cv-ia/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Tu CV para entrenar IA: ejemplos honestos ES/EN",
                "/cv-ia/", site["domain"]),
        },
    )
    pages["cv-ia/index.html"] = render_page(
        page_title=f"Tu CV para entrenar IA: ejemplos ES/EN — {site['site_name']}",
        meta_description=(
            "Viñetas copiables ES/EN para tu CV o LinkedIn si buscas "
            "trabajo remoto entrenando IA, sin inventar experiencia."
        ),
        canonical_path="/cv-ia/",
        content_html=cvia_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/cv-ia/")

    # 5c-bis8. Métodos de cobro (/por-pago/): intención «cómo pagan en
    # X / PayPal o Stripe» en español; solo pay_method registrado,
    # resto «No publicado», conteo solo con referido (loop 20 dic).
    pago_groups, pago_unpublished = por_pago_groups(
        active_platforms, open_roles, platform_by_id)
    pago_chips, pago_sections = por_pago_html(pago_groups, pago_unpublished)
    pago_con_metodo = len(active_platforms) - len(pago_unpublished)
    pago_content = render_template(
        por_pago_tpl,
        {
            "total_count": str(len(active_platforms)),
            "con_metodo_count": str(pago_con_metodo),
            # AntiGravity 20 dic: los grupos suman más que las
            # plataformas únicas (multi-método); decirlo con números.
            "apariciones_count": str(sum(len(g["rows"]) for g in pago_groups)),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "resumen_html": por_pago_resumen_html(pago_groups),
            "chips_html": pago_chips,
            "groups_html": pago_sections,
            "share_url": whatsapp_share_url(
                "¿Cómo te pagan las plataformas de entrenamiento de IA?",
                "/por-pago/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "¿Cómo te pagan las plataformas de entrenamiento de IA?",
                "/por-pago/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "¿Cómo te pagan las plataformas de entrenamiento de IA?",
                "/por-pago/", site["domain"]),
        },
    )
    pages["por-pago/index.html"] = render_page(
        page_title=f"¿Cómo te pagan? Métodos de cobro por plataforma — {site['site_name']}",
        meta_description=(
            "Stripe, PayPal, Airtm o ACH: método, frecuencia y día de "
            "pago por plataforma de entrenamiento de IA. Lo no "
            "publicado se dice como tal."
        ),
        canonical_path="/por-pago/",
        content_html=pago_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/por-pago/")
    # Prioridad 1 monetización: guía comparativa y calculadora de neto para cobrar USD en LATAM.
    fintech_data = load_fintech_affiliates()
    rates_data = json.loads((DATA_DIR / "rates.json").read_text(encoding="utf-8"))
    fintech_programs = fintech_data.get("programs") or []
    fintech_options_html = "".join(
        f'<option value="{html.escape(p["id"], quote=True)}">{html.escape(p["name"])}</option>'
        for p in fintech_programs
    )
    fintech_cards_html = []
    for p in fintech_programs:
        aff_url = (p.get("affiliate_url") or "").strip()
        if aff_url:
            cta_html = (
                f'<a class="btn btn--primary" href="{html.escape(aff_url, quote=True)}" '
                'target="_blank" rel="noopener sponsored">Ir con enlace de afiliado</a>'
            )
        else:
            cta_html = (
                '<span class="section-meta" style="display:block;font-size:12px;margin-bottom:6px;">'
                'Estado: enlace de afiliado pendiente de registro manual</span>'
                f'<a class="btn btn--ghost" href="{html.escape(p.get("official_url", ""), quote=True)}" '
                'target="_blank" rel="noopener">Ver sitio oficial</a>'
            )
        fintech_cards_html.append(
            '<article class="card" style="padding:18px;">'
            f'<h3 style="margin:0 0 6px;">{html.escape(p["name"])}</h3>'
            f'<p class="section-meta" style="margin:0 0 8px;">Países: {html.escape(", ".join(p.get("countries") or []))} · Red: {html.escape(p.get("network", ""))}</p>'
            f'<p style="margin:0 0 8px;font-size:14px;">{html.escape(p.get("best_for", ""))}</p>'
            f'<p class="section-meta" style="margin:0 0 12px;font-size:13px;">Comisión ref.: {p.get("fee_percent", 0)}% + {p.get("fixed_fee_usd", 0)} USD · Spread FX ref.: {p.get("fx_spread_percent", 0)}%</p>'
            f'{cta_html}'
            '</article>'
        )
    cobrar_tpl = load_template(TEMPLATES_DIR / "cobrar-usd-latam.html")
    cobrar_content = render_template(
        cobrar_tpl,
        {
            "updated_at": fintech_data.get("updated_at", "2026-12-30"),
            "rates_date": rates_data.get("date", ""),
            "rates_source": rates_data.get("source", "data/rates.json"),
            "disclosure": fintech_data.get("disclosure_es", ""),
            "provider_options_html": fintech_options_html,
            "cards_html": "".join(fintech_cards_html),
            "rates_json": json.dumps(rates_data.get("rates") or {}),
            "providers_json": json.dumps(fintech_programs, ensure_ascii=False),
        },
    )
    pages["cobrar-usd-latam/index.html"] = render_page(
        page_title=f"Cómo cobrar en USD desde MX, CO, AR, CL y PE (calculadora de neto) — {site['site_name']}",
        meta_description=(
            "Comparativa de Wise, Payoneer, Airtm y DolarApp para cobrar en USD desde "
            "México, Colombia, Argentina, Chile y Perú, con calculadora estimada de neto."
        ),
        canonical_path="/cobrar-usd-latam/",
        content_html=cobrar_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/cobrar-usd-latam/")
    # Landings por método solo con >=2 plataformas (no indexar flacas:
    # Airtm/ACH/Dots con 1 quedan en el grupo de /por-pago/).
    for pago_group in pago_groups:
        # Umbral Astra 6.3 Light: >=2 plataformas y >=1 vacante con
        # referido verificado, o la landing no convierte ni compara.
        if len(pago_group["rows"]) < 2 or not any(
                r["referral_count"] for r in pago_group["rows"]):
            continue
        pago_method = pago_group["method"]
        pago_slug = pago_method.lower()
        pago_path = f"/por-pago/{pago_slug}/"
        pago_ref_total = sum(r["referral_count"] for r in pago_group["rows"])
        pago_metodo_content = render_template(
            por_pago_metodo_tpl,
            {
                "method": pago_method,
                "platform_count": str(len(pago_group["rows"])),
                "referral_total": str(pago_ref_total),
                "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
                "rows_html": por_pago_metodo_rows_html(pago_group),
                "share_url": whatsapp_share_url(
                    f"Plataformas de entrenamiento de IA que pagan por {pago_method}",
                    pago_path, site["domain"]),
                "share_telegram_url": telegram_share_url(
                    f"Plataformas de entrenamiento de IA que pagan por {pago_method}",
                    pago_path, site["domain"]),
                "share_linkedin_url": linkedin_share_url(
                    f"Plataformas de entrenamiento de IA que pagan por {pago_method}",
                    pago_path, site["domain"]),
            },
        )
        pages[f"por-pago/{pago_slug}/index.html"] = render_page(
            page_title=f"Plataformas que pagan por {pago_method} — {site['site_name']}",
            meta_description=(
                f"Qué plataformas de entrenamiento de IA registran pago "
                f"por {pago_method}, con frecuencia y vacantes con "
                f"referido verificado. Confirma disponibilidad en tu país."
            ),
            canonical_path=pago_path,
            content_html=pago_metodo_content,
            active_nav="empleos",
            # Gemini Helio Alto: indexar solo con >=5 plataformas
            # (PayPal hoy); con 2-4 la landing existe para convertir
            # pero noindex,follow y fuera del sitemap (anti thin/doorway).
            extra_head_html=(
                "" if len(pago_group["rows"]) >= 5 else
                '<meta name="robots" content="noindex, follow">'),
        )
        if len(pago_group["rows"]) >= 5:
            sitemap_paths.append(pago_path)



    # 5c-bis9. Acepta México (/acepta-mexico/): intención «¿X acepta
    # México?» en español; estado solo registrado, sin confirmar
    # honesto, conteo solo con referido (loop 20 dic 2026).
    mx_acepta, mx_sin = acepta_mexico_rows(
        active_platforms, open_roles, platform_by_id)
    mx_content = render_template(
        acepta_mexico_tpl,
        {
            "total_count": str(len(active_platforms)),
            "acepta_count": str(len(mx_acepta)),
            "sin_confirmar_count": str(len(mx_sin)),
            "acepta_rows_html": acepta_mexico_rows_html(
                mx_acepta, "✓ Acepta México"),
            "sin_confirmar_rows_html": acepta_mexico_rows_html(
                mx_sin, "Disponibilidad sin confirmar"),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "share_url": whatsapp_share_url(
                "¿Qué plataformas de entrenamiento de IA aceptan México?",
                "/acepta-mexico/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "¿Qué plataformas de entrenamiento de IA aceptan México?",
                "/acepta-mexico/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "¿Qué plataformas de entrenamiento de IA aceptan México?",
                "/acepta-mexico/", site["domain"]),
        },
    )
    pages["acepta-mexico/index.html"] = render_page(
        page_title=f"¿Qué plataformas aceptan México? — {site['site_name']}",
        meta_description=(
            "Qué plataformas de entrenamiento de IA registran acceso "
            "desde México y cuáles están sin confirmar, con fecha y "
            "vacantes con referido verificado."
        ),
        canonical_path="/acepta-mexico/",
        content_html=mx_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/acepta-mexico/")

    # 5c-bis9b. Con vacantes hoy (/plataformas/con-vacantes-hoy/):
    # hub de conversión solo con referido verificado, destino de la
    # fila final del bloque de alternativas (loop 20 dic 2026).
    hoy_rows = con_vacantes_hoy_rows(
        active_platforms, open_roles, platform_by_id)
    hoy_content = render_template(
        con_vacantes_hoy_tpl,
        {
            "platforms_count": str(len(hoy_rows)),
            "roles_count": str(sum(r["referral_count"] for r in hoy_rows)),
            "rows_html": con_vacantes_hoy_rows_html(hoy_rows),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "share_url": whatsapp_share_url(
                "Plataformas de entrenamiento de IA con vacantes hoy",
                "/plataformas/con-vacantes-hoy/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Plataformas de entrenamiento de IA con vacantes hoy",
                "/plataformas/con-vacantes-hoy/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Plataformas de entrenamiento de IA con vacantes hoy",
                "/plataformas/con-vacantes-hoy/", site["domain"]),
        },
    )
    pages["plataformas/con-vacantes-hoy/index.html"] = render_page(
        page_title="Plataformas de IA con vacantes abiertas hoy | TrabajaIA",
        meta_description=(
            "Plataformas de entrenamiento de IA con vacantes abiertas "
            "y referido verificado hoy, ordenadas por conteo y última "
            "verificación. Sin prometer admisión ni tareas."
        ),
        canonical_path="/plataformas/con-vacantes-hoy/",
        content_html=hoy_content,
        active_nav="plataformas",
        extra_head_html=con_vacantes_hoy_jsonld(hoy_rows, site["domain"])
        + ("" if len(hoy_rows) >= 3 else
           '\n<meta name="robots" content="noindex, follow">'),
    )
    if len(hoy_rows) >= 3:
        sitemap_paths.append("/plataformas/con-vacantes-hoy/")

    # 5c-bis10. Widget incrustable (/embed/ noindex + /incrustar/):
    # distribución para blogs/Notion/Discord; filas solo con referido
    # verificado enlazando a la ficha interna (loop 20 dic 2026).
    embed_list = embed_roles(open_roles, platform_by_id)
    embed_ref = format_date_es(last_updated) if last_updated else "sin datos"
    pages["embed/index.html"] = build_embed_html(
        embed_list, embed_ref, site["domain"])
    embed_code = (
        f'<iframe src="https://{site["domain"]}/embed/" '
        'title="Vacantes de entrenamiento de IA — TrabajaIA" '
        'width="100%" height="430" loading="lazy" '
        'style="border:1px solid #e6e1d8;border-radius:14px;'
        'max-width:520px"></iframe>')
    incrustar_content = render_template(
        incrustar_tpl,
        {
            "reference_label": embed_ref,
            "embed_count": str(len(embed_list)),
            "embed_code": embed_code,
            "share_url": whatsapp_share_url(
                "Incrusta las vacantes de IA de TrabajaIA en tu sitio",
                "/incrustar/", site["domain"]),
            "share_telegram_url": telegram_share_url(
                "Incrusta las vacantes de IA de TrabajaIA en tu sitio",
                "/incrustar/", site["domain"]),
            "share_linkedin_url": linkedin_share_url(
                "Incrusta las vacantes de IA de TrabajaIA en tu sitio",
                "/incrustar/", site["domain"]),
        },
    )
    pages["incrustar/index.html"] = render_page(
        page_title=f"Incrusta las vacantes en tu sitio — {site['site_name']}",
        meta_description=(
            "Widget gratis y autoactualizable con las vacantes de "
            "entrenamiento de IA mejor pagadas según el rango "
            "publicado, solo con referido verificado."
        ),
        canonical_path="/incrustar/",
        content_html=incrustar_content,
        active_nav="empleos",
    )
    sitemap_paths.append("/incrustar/")

    # 5c-bis11. Selección compartida (/seleccion/?ids=...): enlace que
    # Mi cuenta genera con hasta 5 vacantes guardadas con referido
    # verificado; noindex y fuera del sitemap (contenido por enlace,
    # no indexable). La plantilla lee /vacantes.json en el navegador:
    # un id fuera del feed se avisa como cerrada (loop 20 dic 2026).
    pages["seleccion/index.html"] = render_page(
        page_title=f"Vacantes que te compartieron — {site['site_name']}",
        meta_description=(
            "Selección de vacantes de entrenamiento de IA compartida "
            "desde Mi cuenta, solo con referido verificado y revisada "
            "contra el tablero de hoy."
        ),
        canonical_path="/seleccion/",
        content_html=render_template(seleccion_tpl, {}),
        active_nav="empleos",
        # no-referrer: los ids de la selección no viajan a terceros
        # al salir de la página (revisión Gemini Helio Alto 20 dic).
        extra_head_html=('<meta name="robots" content="noindex, follow">'
                         '<meta name="referrer" content="no-referrer">'),
    )

    # 5c-bis12. Diagnóstico exprés (/diagnostico/): 3 preguntas sin
    # cuenta (inglés/experiencia/horas) que filtran en el navegador
    # /vacantes.json (solo referido verificado) con campos
    # registrados; la URL guarda solo las respuestas (allowlist) y
    # re-filtra contra el tablero vivo. Indexable sin parámetros:
    # intención propia de autoevaluación, no duplica /descubre/ ni
    # las landings chip (loop 20 dic 2026 ronda 12:27).
    pages["diagnostico/index.html"] = render_page(
        page_title=f"Diagnóstico exprés: vacantes de IA según tu perfil — {site['site_name']}",
        meta_description=(
            "Responde 3 preguntas (inglés, experiencia y horas) y "
            "explora de 1 a 3 vacantes remotas de entrenamiento de "
            "IA activas con referido verificado, sin cuenta."
        ),
        canonical_path="/diagnostico/",
        content_html=render_template(diagnostico_tpl, {}),
        active_nav="empleos",
    )
    sitemap_paths.append("/diagnostico/")

    # 5c-ter. Landing sin experiencia (/mexico/entrenamiento-ia-sin-experiencia/):
    # intención de búsqueda principiante, solo roles IA abiertos marcados
    # sin_experiencia, elegibles en México y CON referido real (nunca TELUS/
    # Outlier sin referido). Se regenera en cada build; entra al sitemap
    # solo con >=3 roles para no indexar una página flaca.
    sin_exp_roles = sorted(
        (
            r for r in open_roles
            if r.get("sin_experiencia")
            and role_in_country(r, "MX", "México", platform_by_id)
            and has_referral(r, platform_by_id.get(r["platform_id"]))
        ),
        key=lambda r: (
            -(parse_pay_top(r.get("pay")) or 0),
            -(date.fromisoformat(r.get("last_verified") or r["first_seen"]).toordinal()),
            r["title"],
        ),
    )
    if sin_exp_roles:
        sin_exp_html = (
            '<div class="ledger ledger--standalone">\n'
            + "\n".join(
                render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
                for r in sin_exp_roles
            )
            + "\n</div>"
        )
    else:
        sin_exp_html = (
            '<div class="empty-state">'
            "<p>Hoy no hay roles sin experiencia con referido verificado "
            'desde México. Revisa <a href="/empleos/">todos los roles abiertos</a> '
            "o deja tu correo arriba y te avisamos cuando aparezca uno.</p>"
            "</div>"
        )
    # «Nuevas esta semana» honesto (loop 25 dic, aitrainers.jobs): cuenta
    # roles vistos por primera vez en NUESTRO tablero en los 7 días previos
    # a la revisión más reciente de estos roles; no afirma fecha de
    # publicación de la plataforma.
    sin_exp_anchor = (
        date.fromisoformat(last_updated) if last_updated else None
    )
    sin_exp_new_week = (
        sum(1 for r in sin_exp_roles
            if date.fromisoformat(r["first_seen"]) >= sin_exp_anchor - timedelta(days=6))
        if sin_exp_anchor else 0
    )
    # Combinación sin experiencia + español (loop 26 dic, aitrainers.jobs):
    # conteo solo sobre estos roles con referido; «piden español» = título.
    sin_exp_spanish = [
        r for r in sin_exp_roles
        if re.search(r"\b(spanish|español)\b", r.get("title", ""), re.IGNORECASE)
    ]
    sin_exp_spanish_platforms = len({r["platform_id"] for r in sin_exp_spanish})
    spanish_combo_html = (
        '<p class="section-meta"><strong>En corto:</strong> '
        f"{len(sin_exp_spanish)} de estos roles piden español en el título"
        + (f", en {sin_exp_spanish_platforms} plataforma"
           + ("s" if sin_exp_spanish_platforms != 1 else "")
           if sin_exp_spanish else "")
        + '. <a href="/en-espanol/?utm_source=sin-experiencia&amp;utm_medium=en-corto">'
        "Ver todos los que piden español →</a></p>"
        if sin_exp_roles else ""
    )
    sin_exp_content = render_template(
        sin_experiencia_tpl,
        {
            "spanish_combo_html": spanish_combo_html,
                        # Frescura honesta (loop 20 dic, aitrainers.jobs): fecha de la
            # revisión más reciente de ESTOS roles (los datos solo guardan
            # fecha, nunca se inventa una hora) + proporción con paga
            # publicada visible antes de bajar.
            "freshness_label": (
                "Revisados por última vez el "
                + format_date_es(max(
                    r.get("last_verified") or r["first_seen"]
                    for r in sin_exp_roles))
                + f" · {sum(1 for r in sin_exp_roles if parse_pay_top(r.get('pay')))}"
                f" de {len(sin_exp_roles)} con paga publicada"
                + (f" · {sin_exp_new_week} vistos por primera vez en nuestro "
                   "tablero en los últimos 7 días" if sin_exp_new_week else "")
                if sin_exp_roles else "Sin roles que revisar hoy"
            ),
            "count_label": (
                f"{len(sin_exp_roles)} rol abierto" if len(sin_exp_roles) == 1
                else f"{len(sin_exp_roles)} roles abiertos"
            ),
            "reference_label": format_date_es(last_updated) if last_updated else "sin datos",
            "roles_html": sin_exp_html,
            "share_url": whatsapp_share_url(
                "Entrenamiento de IA sin experiencia desde México",
                "/mexico/entrenamiento-ia-sin-experiencia/", site["domain"],
            ),
            "share_telegram_url": telegram_share_url(
                "Entrenamiento de IA sin experiencia desde México",
                "/mexico/entrenamiento-ia-sin-experiencia/", site["domain"],
            ),
            "share_linkedin_url": linkedin_share_url(
                "Entrenamiento de IA sin experiencia desde México",
                "/mexico/entrenamiento-ia-sin-experiencia/", site["domain"],
            ),
        },
    )
    pages["mexico/entrenamiento-ia-sin-experiencia/index.html"] = render_page(
        page_title=f"Entrenamiento de IA sin experiencia desde México — {site['site_name']}",
        meta_description=(
            "Roles remotos de entrenamiento de IA sin experiencia previa, "
            "elegibles desde México, con paga publicada, fecha de revisión "
            "y enlace de referido."
        ),
        canonical_path="/mexico/entrenamiento-ia-sin-experiencia/",
        content_html=sin_exp_content,
        active_nav="empleos",
    )
    if len(sin_exp_roles) >= 3:
        sitemap_paths.append("/mexico/entrenamiento-ia-sin-experiencia/")

    # 5c-quater. Landings indexables por chip (/en-espanol/ y
    # /desde-100-usd/): el chip JS del feed no captura búsqueda; estas
    # páginas sí, con el MISMO criterio honesto del chip y solo roles
    # abiertos con referido verificado. En español = el título dice
    # Spanish/español (nunca inferido). Desde US$100 = el MÍNIMO
    # publicado es >=100 (un «hasta $150» no entra: no garantiza 100).
    # Al sitemap solo con >=3 roles, como sin-experiencia.
    def _pay_min_real(r):
        pr = parse_pay_range(r.get("pay"))
        return pr[0] if pr else None
    def _landing_median_label(roles):
        # Respuesta rápida tipo competencia (aitrainers.jobs): mediana de
        # la paga publicada, solo con >=3 rangos completos; punto medio
        # de cada rango, nunca el tope «hasta» como si fuera típico.
        mids = []
        for r in roles:
            pr = parse_pay_range(r.get("pay"))
            if pr and pr[0] is not None and pr[1] is not None:
                mids.append((pr[0] + pr[1]) / 2)
        if len(mids) < 3:
            return ""
        mids.sort()
        n = len(mids)
        med = mids[n // 2] if n % 2 else (mids[n // 2 - 1] + mids[n // 2]) / 2
        med_txt = f"{med:.0f}" if med == int(med) else f"{med:.1f}"
        label = f" · mediana publicada US${med_txt}/h (n={n})"
        # Loop 26 dic ronda 05:53: aitrainers.jobs suma «top 10% pay»
        # a su respuesta rapida; aqui solo con n>=10, umbral p90 por
        # rango cercano sobre puntos medios, nunca el tope «hasta».
        if n >= 10:
            import math
            p90 = mids[max(0, math.ceil(0.9 * n) - 1)]
            p90_txt = f"{p90:.0f}" if p90 == int(p90) else f"{p90:.1f}"
            label += f" · top 10% desde US${p90_txt}/h"
        return label

    def _landing_top_platform_label(roles):
        # Loop 26 dic ronda 07:53: aitrainers.jobs concentra por
        # plataforma (Invisible 551, 24 en espanol); aqui solo con
        # >=3 roles, maximo unico >=2, conteo vivo de la landing.
        if len(roles) < 3:
            return ""
        from collections import Counter
        counts = Counter(r["platform"] for r in roles)
        top_name, top_n = max(counts.items(), key=lambda kv: kv[1])
        if top_n < 2 or list(counts.values()).count(top_n) > 1:
            return ""
        return f" · la que más tiene es {top_name} ({top_n})"

    def _landing_latam_label(roles):
        # Loop 27 dic ronda 17:53: aitrainers.jobs resume por pais;
        # aqui el pais sale solo de location declarado («Remoto ·
        # Ecuador») en roles no elegibles desde Mexico, nunca inferido.
        from collections import Counter
        counts = Counter()
        for r in roles:
            if r.get("mexico_eligible") is True:
                continue
            loc = r.get("location") or ""
            if "·" in loc:
                country = loc.split("·", 1)[1].strip()
                if country:
                    counts[country] += 1
        if not counts:
            return ""
        parts = [f"{name} ({n})" for name, n in
                 sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
        joined = (parts[0] if len(parts) == 1 else
                  ", ".join(parts[:-1]) + " y " + parts[-1])
        total = sum(counts.values())
        return f" · {total} también en {joined}"

    def _rss_country_label(role):
        return rss_country_label(role)

    def _landing_fresh7_label(roles):
        # Loop 27 dic ronda 21:53: aitraining.jobs muestra «checked»
        # por vacante; la fecha maxima sola infla la frescura si solo
        # un rol es reciente. Conteo honesto revisados en 7 dias
        # contra hoy (Mexico), desde last_verified/first_seen reales.
        if not roles:
            return ""
        try:
            _h = hoy_mexico()
            today = _h if isinstance(_h, date) else date.fromisoformat(_h)
        except ValueError:
            return ""
        n = 0
        for r in roles:
            v = r.get("last_verified") or r.get("first_seen")
            try:
                if 0 <= (today - date.fromisoformat(v)).days <= 7:
                    n += 1
            except (TypeError, ValueError):
                pass
        return f" · {n} de {len(roles)} revisados en los últimos 7 días"

    chip_landings = [
        {
            "slug": "en-espanol",
            "breadcrumb": "En español",
            "heading": "Vacantes de entrenamiento de IA en español",
            "criterion": "el título del rol pide Spanish/español",
            "email_label": "Recibe vacantes en español nuevas por correo, gratis y sin spam",
            "list_title": "Roles en español abiertos hoy",
            "honesty_short": "Solo roles cuyo título pide Spanish; pueden pedir inglés. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo título indica Spanish/español; no inferimos el idioma del resumen. La plataforma puede pedir además inglés u otra prueba: revisa la ficha antes de postularte.",
            "share_title": "Vacantes de entrenamiento de IA en español, remotas y con paga publicada",
            "meta": "Roles remotos de entrenamiento de IA en español, elegibles desde México y LATAM, con paga publicada, fecha de revisión y enlace de referido.",
            "roles": [r for r in open_roles
                      if re.search(r"\b(spanish|español)\b", r["title"], re.IGNORECASE)
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            # Loop 26 dic ronda 13:53: aitrainers.jobs tiene landing
            # voz/audio en espanol (29/12 plataformas); aqui solo
            # titulo voz/audio + espanol con referido, sitemap >=3.
            "slug": "voz-y-audio",
            "breadcrumb": "Voz y audio en español",
            "heading": "Vacantes de voz y audio en español para entrenar IA",
            "criterion": "el título pide voz/audio (voice/audio/speech) y Spanish/español",
            "email_label": "Recibe vacantes de voz y audio en español nuevas por correo, gratis y sin spam",
            "list_title": "Roles de voz y audio en español abiertos hoy",
            "honesty_short": "Solo roles de voz/audio cuyo título pide español; revisa si piden equipo o cuarto silencioso. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo título indica voz/audio y Spanish/español; no inferimos del resumen. Suelen pedir micrófono o celular, cuarto silencioso y a veces ceder tu voz para entrenar modelos: lee eso en la ficha antes de postularte, sobre todo si tu voz se puede clonar.",
            "share_title": "Vacantes de voz y audio en español para entrenar IA, remotas y con paga publicada",
            "meta": "Roles remotos de voz y audio en español para entrenar IA, elegibles desde México y LATAM, con paga publicada, fecha de revisión y enlace de referido.",
            "roles": [r for r in open_roles
                      if re.search(r"\b(voice|audio|speech|voz)\b", r["title"], re.IGNORECASE)
                      and re.search(r"\b(spanish|español)\b", r["title"], re.IGNORECASE)
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            # Loop 26 dic ronda 15:53: aitrainers.jobs combina
            # criterio+idioma (espanol sin experiencia 20/6); aqui
            # el tipo registrado con mas inventario con referido
            # es Evaluacion generalista (41), sin especialidad.
            "slug": "generalista",
            "breadcrumb": "Generalista",
            "heading": "Vacantes generalistas para entrenar IA, sin especialidad técnica",
            "criterion": "el tipo registrado del rol es evaluación generalista",
            "email_label": "Recibe vacantes generalistas nuevas por correo, gratis y sin spam",
            "list_title": "Roles generalistas abiertos hoy",
            "honesty_short": "Tipo registrado por TrabajaIA; pueden pedir prueba e inglés. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo tipo registrado es evaluación generalista: calificar, comparar y corregir respuestas sin una especialidad técnica declarada. No significa «sin requisitos»: la plataforma puede pedir prueba, inglés o experiencia. Revisa paga, dificultad y elegibilidad en la ficha antes de postularte.",
            "share_title": "Vacantes generalistas para entrenar IA, remotas desde México y LATAM",
            "meta": "Roles remotos generalistas de entrenamiento de IA sin especialidad técnica declarada, elegibles desde México y LATAM, con paga publicada y enlace de referido.",
            "roles": [r for r in open_roles
                      if r.get("type") == "Evaluación generalista"
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            # Loop 26 dic ronda 17:53: tipo registrado Especialista
            # STEM (32) con referido; paga alta, sin duplicar guias.
            "slug": "stem",
            "breadcrumb": "STEM",
            "heading": "Vacantes STEM para entrenar IA: ciencia, ingeniería y matemáticas",
            "criterion": "el tipo registrado del rol es especialista STEM",
            "email_label": "Recibe vacantes STEM nuevas por correo, gratis y sin spam",
            "list_title": "Roles STEM abiertos hoy",
            "honesty_short": "Tipo registrado por TrabajaIA; suelen pedir título o experiencia STEM e inglés. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo tipo registrado es especialista STEM: revisar y corregir respuestas de ciencia, ingeniería o matemáticas. Suelen pedir formación o experiencia en el área y prueba de ingreso. Revisa paga, dificultad y elegibilidad en la ficha antes de postularte; nunca pagues por postular.",
            "share_title": "Vacantes STEM para entrenar IA, remotas desde México y LATAM",
            "meta": "Roles remotos STEM para entrenar IA en ciencia, ingeniería y matemáticas desde México y LATAM, con paga publicada y enlace de referido.",
            "roles": [r for r in open_roles
                      if r.get("type") == "Especialista STEM"
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            # Loop 26 dic ronda 19:53: aitrainers.jobs tiene landing
            # coding/MX con respuesta rapida; aqui tipo registrado
            # Evaluacion de codigo (18) solo con referido.
            "slug": "codigo",
            "breadcrumb": "Código",
            "heading": "Vacantes de código para entrenar IA, remotas desde México y LATAM",
            "criterion": "el tipo registrado del rol es evaluación de código",
            "email_label": "Recibe vacantes de código nuevas por correo, gratis y sin spam",
            "list_title": "Roles de código abiertos hoy",
            "honesty_short": "Tipo registrado por TrabajaIA; suelen pedir experiencia programando e inglés. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo tipo registrado es evaluación de código: revisar, corregir o calificar código generado por IA. Suelen pedir experiencia real programando, prueba técnica e inglés; no es entrada sin experiencia. Revisa paga, dificultad y elegibilidad en la ficha antes de postularte; nunca pagues por postular.",
            "share_title": "Vacantes de código para entrenar IA, remotas desde México y LATAM",
            "meta": "Roles remotos de evaluación de código para entrenar IA, elegibles desde México y LATAM, con paga publicada y enlace de referido.",
            "roles": [r for r in open_roles
                      if r.get("type") == "Evaluación de código"
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            # Loop 26 dic ronda 21:53: aitrainers.jobs respuesta rapida
            # por nicho; aqui tipo registrado Entrenamiento de IA solo
            # con referido.
            "slug": "entrenamiento-ia",
            "breadcrumb": "Entrenamiento de IA",
            "heading": "Vacantes de entrenamiento de IA remotas desde México y LATAM",
            "criterion": "el tipo registrado del rol es entrenamiento de IA",
            "email_label": "Recibe vacantes de entrenamiento de IA nuevas por correo, gratis y sin spam",
            "list_title": "Roles de entrenamiento de IA abiertos hoy",
            "honesty_short": "Tipo registrado por TrabajaIA; cada rol pide su especialidad. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo tipo registrado es entrenamiento de IA: crear, corregir o calificar respuestas y datos para mejorar modelos. Cada rol pide su especialidad e inglés según la plataforma; revisa paga, dificultad y elegibilidad en la ficha antes de postularte y nunca pagues por postular.",
            "share_title": "Vacantes de entrenamiento de IA remotas desde México y LATAM",
            "meta": "Roles remotos de entrenamiento de IA elegibles desde México y LATAM, con paga publicada y enlace de referido.",
            "roles": [r for r in open_roles
                      if r.get("type") == "Entrenamiento de IA"
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            "slug": "desde-100-usd",
            "breadcrumb": "Desde US$100/h",
            "heading": "Vacantes de IA desde US$100 por hora",
            "criterion": "paga mínima publicada de US$100/h o más",
            "email_label": "Recibe vacantes desde US$100/h nuevas por correo, gratis y sin spam",
            "list_title": "Roles desde US$100/h abiertos hoy",
            "honesty_short": "Solo roles con mínimo publicado ≥US$100/h; no garantiza horas. Enlaces de referido.",
            "honesty": "Solo entran roles cuyo mínimo publicado es US$100/h o más; un rango «hasta» no cuenta. La paga publicada no garantiza horas ni aceptación: revisa requisitos y dificultad en la ficha.",
            "share_title": "Vacantes de entrenamiento de IA desde US$100/h, remotas desde México y LATAM",
            "meta": "Roles remotos de entrenamiento de IA con paga mínima publicada desde US$100/h, elegibles desde México y LATAM, con fecha de revisión y enlace de referido.",
            "roles": [r for r in open_roles
                      if (_pay_min_real(r) or 0) >= 100
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
        {
            # Loop 20 dic 2026 ronda 11:12: el chip «Dif. Sencilla» del
            # feed tampoco capturaba búsqueda; misma regla honesta.
            "slug": "entrada-sencilla",
            "breadcrumb": "Entrada sencilla",
            "heading": "Vacantes de entrada sencilla para entrenar IA",
            "criterion": "dificultad estimada sencilla según lo registrado",
            "email_label": "Recibe vacantes de entrada sencilla nuevas por correo, gratis y sin spam",
            "list_title": "Roles de entrada sencilla abiertos hoy",
            "honesty_short": "Selección por dificultad estimada; no promete aceptación. Enlaces de referido.",
            "honesty": "La dificultad es una estimación de TrabajaIA según lo registrado, no una etiqueta oficial de la plataforma: cada una puede pedir prueba, entrevista o experiencia. Revisa requisitos y paga en la ficha antes de postularte; «sencilla» no promete aceptación, horas ni ingresos.",
            "share_title": "Vacantes de entrenamiento de IA de entrada sencilla, remotas desde México y LATAM",
            "meta": "Roles remotos de IA de entrada sencilla desde México y LATAM, con paga publicada, fecha de revisión y enlace de referido verificado.",
            "roles": [r for r in open_roles
                      if r.get("difficulty") == "sencilla"
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        },
    ]
    # Loop 21 dic ronda 02:27: mismos umbrales que los chips de
    # /mejor-pagadas/ como landings indexables (búsquedas «desde
    # US$30/h» no las captura el ranking top 10). Mismo criterio
    # honesto y RSS/recordatorio automáticos del bucle de landings.
    for _umbral in (15, 30, 50):
        chip_landings.append({
            "slug": f"desde-{_umbral}-usd",
            "breadcrumb": f"Desde US${_umbral}/h",
            "heading": f"Vacantes de IA desde US${_umbral} por hora",
            "criterion": f"paga mínima publicada de US${_umbral}/h o más",
            "email_label": f"Recibe vacantes desde US${_umbral}/h nuevas por correo, gratis y sin spam",
            "list_title": f"Roles desde US${_umbral}/h abiertos hoy",
            "honesty_short": f"Solo roles con mínimo publicado ≥US${_umbral}/h; no garantiza horas. Enlaces de referido.",
            "honesty": f"Solo entran roles cuyo mínimo publicado es US${_umbral}/h o más; un rango «hasta» no cuenta. La paga publicada no garantiza horas ni aceptación: revisa requisitos y dificultad en la ficha.",
            "share_title": f"Vacantes de entrenamiento de IA desde US${_umbral}/h, remotas desde México y LATAM",
            "meta": f"Roles remotos de entrenamiento de IA con paga mínima publicada desde US${_umbral}/h, elegibles desde México y LATAM, con fecha de revisión y enlace de referido.",
            "roles": [r for r in open_roles
                      if (_pay_min_real(r) or 0) >= _umbral
                      and has_referral(r, platform_by_id.get(r["platform_id"]))],
        })
    landing_feeds = {}
    landing_reminders = {}
    for landing in chip_landings:
        lroles = sorted(
            landing["roles"],
            key=lambda r: (
                -(parse_pay_top(r.get("pay")) or 0),
                -(date.fromisoformat(r.get("last_verified") or r["first_seen"]).toordinal()),
                r["title"],
            ),
        )
        if lroles:
            lroles_html = (
                '<div class="ledger ledger--standalone">\n'
                + "\n".join(
                    render_role_card(role_card_tpl, r, platform_by_id.get(r["platform_id"]))
                    for r in lroles
                )
                + "\n</div>"
            )
        else:
            lroles_html = (
                '<div class="empty-state">'
                "<p>Hoy no hay roles con este criterio y referido verificado. "
                'Revisa <a href="/empleos/">todos los roles abiertos</a> '
                "o deja tu correo arriba y te avisamos cuando aparezca uno.</p>"
                "</div>"
            )
        lpath = f"/{landing['slug']}/"
        # RSS por landing (loop 20 dic, Astra 6.3): suscripción sin
        # servidor al criterio exacto (en español / desde US$100);
        # mismo criterio honesto y solo referido verificado, cada
        # ítem enlaza a la ficha con UTM, nunca directo a la plataforma.
        landing_feeds[landing['slug']] = build_feed(
            site["domain"],
            [{
                "title": f"{r['title']} — {r['platform']} · {r.get('pay', '')}",
                "path": f"/empleos/{r['id']}/?utm_source=rss&utm_medium={landing['slug']}",
                "description": (
                    f"{r.get('summary', '')} {_rss_country_label(r)}"
                    f"Paga publicada: {r.get('pay', '')}. "
                    f"Criterio: {landing['criterion']}. "
                    f"Verificado: {r.get('last_verified') or r['first_seen']}. "
                    "La ficha enlaza con referido verificado."
                ),
                "pub_date": r.get("last_verified") or r["first_seen"],
            } for r in lroles],
            title=f"TrabajaIA — {landing['heading']} (RSS)",
            link_path=lpath,
            description=(
                f"Solo vacantes con referido verificado. {landing['meta']} "
                f"Criterio: {landing['criterion']}.{_landing_latam_label(lroles)}"
            ),
        )
        reminder_ics, reminder_google = weekly_reminder(
            landing["slug"], landing["heading"], site["domain"])
        landing_reminders[landing["slug"]] = reminder_ics
        _fresh_txt = (
            "revisados el " + format_date_short_es(max(
                r.get("last_verified") or r["first_seen"] for r in lroles))
            if lroles else "sin roles que revisar hoy")
        _latest_rev = max(
            (r.get("last_verified") or r["first_seen"] for r in lroles),
            default="")
        _new_n = sum(1 for r in lroles
                     if r.get("first_seen") == _latest_rev)
        _new_label = (
            f"{_new_n} {'vacante se agregó' if _new_n == 1 else 'vacantes se agregaron'} "
            f"el {format_date_short_es(_latest_rev)}"
            if _new_n and _latest_rev else "")
        _faq_html, _faq_jsonld = landing_faq(
            landing["heading"], len(lroles), landing["criterion"],
            _fresh_txt, _landing_median_label(lroles), _new_label,
            top_pay_platform_label(lroles),
            most_roles_platform_label(
                lroles, top_pay_platform_label(lroles)),
            mexico_eligible_label(lroles),
            quiet_platforms_label(lroles),
            quiet_platform_links(lroles, set(platform_by_id)),
            platform_label_links(
                [top_pay_platform_label(lroles),
                 most_roles_platform_label(
                     lroles, top_pay_platform_label(lroles))],
                lroles, set(platform_by_id)),
            pay_methods_label(lroles, platform_by_id),
            {g["method"]: g["method"].lower() for g in pago_groups
             if len(g["rows"]) >= 2
             and any(r["referral_count"] for r in g["rows"])},
            pay_platform_links=pay_method_platform_link(
                pay_methods_label(lroles, platform_by_id),
                platform_by_id))
        lcontent = render_template(
            landing_chip_tpl,
            {
                "slug": landing["slug"],
                "breadcrumb_label": landing["breadcrumb"],
                "heading": landing["heading"],
                "criterion_label": landing["criterion"],
                "email_label": landing["email_label"],
                "list_title": landing["list_title"],
                "honesty_label": landing["honesty"],
                "honesty_short": landing["honesty_short"],
                # Loop 27 dic ronda 13:53: TrainerGigs resume por pais
                # (Mexico 27, mediana fechada); aqui conteo vivo de
                # elegibles desde Mexico con el campo verificado.
                "mexico_label": (
                    ""
                    if not lroles else
                    " · todos elegibles desde México"
                    if all(r.get("mexico_eligible") is True for r in lroles) else
                    " · ninguno elegible desde México"
                    if not any(r.get("mexico_eligible") is True for r in lroles) else
                    f" · {sum(1 for r in lroles if r.get('mexico_eligible') is True)}"
                    " elegibles desde México"
                ),
                "latam_label": _landing_latam_label(lroles),
                "fresh7_label": _landing_fresh7_label(lroles),
                "median_label": _landing_median_label(lroles),
                "top_platform_label": _landing_top_platform_label(lroles),
                "count_label": (
                    f"{len(lroles)} rol abierto" if len(lroles) == 1
                    else f"{len(lroles)} roles abiertos"
                ),
                # Loop 26 dic ronda 03:53: respuesta rápida tipo
                # aitrainers.jobs (vacantes en N plataformas), conteo
                # vivo de plataformas distintas en la landing.
                "platforms_label": (
                    f" en {len({r['platform_id'] for r in lroles})} plataforma"
                    if len({r["platform_id"] for r in lroles}) == 1
                    else f" en {len({r['platform_id'] for r in lroles})} plataformas"
                    if lroles else ""
                ),
                "freshness_label": (
                    "revisados el "
                    + format_date_short_es(max(
                        r.get("last_verified") or r["first_seen"] for r in lroles))
                    if lroles else "sin roles que revisar hoy"
                ),
                "roles_html": lroles_html,
                "faq_html": _faq_html,
                "share_url": whatsapp_share_url(landing_share_text(landing["share_title"], lroles), lpath, site["domain"]),
                "share_telegram_url": telegram_share_url(landing_share_text(landing["share_title"], lroles), lpath, site["domain"]),
                "share_linkedin_url": linkedin_share_url(landing_share_text(landing["share_title"], lroles), lpath, site["domain"]),
                "rss_path": f"/{landing['slug']}.xml",
                "rss_aria": f"Seguir vacantes {landing['breadcrumb'].lower()} por RSS",
                "reminder_ics_path": f"/recordatorio-{landing['slug']}.ics",
                "reminder_google_url": reminder_google,
            },
        )
        pages[f"{landing['slug']}/index.html"] = render_page(
            page_title=f"{landing['heading']} — {site['site_name']}",
            meta_description=landing["meta"],
            canonical_path=lpath,
            content_html=lcontent,
            active_nav="empleos",
            # Loop 21 dic ronda 03:12: autodiscovery del RSS propio de
            # la landing (criterio exacto) en el head.
            extra_head_html=(
                '<link rel="alternate" type="application/rss+xml" '
                f'title="TrabajaIA — {html.escape(landing["heading"], quote=True)} (RSS)" '
                f'href="https://{site["domain"]}/{landing["slug"]}.xml">'
                + roles_collection_jsonld(
                    lroles, site["domain"], landing["heading"], lpath,
                    landing["meta"])
                + _faq_jsonld
            ),
        )
        if len(lroles) >= 3:
            sitemap_paths.append(lpath)

    # 5d. Páginas por país LATAM (P1-5). El modelo de datos se amplió con
    # `eligible_countries` en platforms.json, pero solo México tiene
    # elegibilidad verificada: los demás países muestran un estado vacío
    # honesto y NO entran al sitemap hasta tener roles verificados.
    for code, country_name, cslug in COUNTRIES:
        c_platforms = [
            p for p in active_platforms
            if code in (p.get("eligible_countries") or [])
        ]
        c_roles = [
            r for r in open_roles
            if role_in_country(r, code, country_name, platform_by_id)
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
        if not c_platforms and c_roles:
            seen = {r["platform_id"] for r in c_roles}
            c_platforms = [p for p in active_platforms if p["id"] in seen]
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
        # Bloque «Trabajar en [Plataforma] desde México»: solo México tiene
        # páginas programáticas por plataforma (4b). Para otros países el
        # bloque queda vacío hasta que tengan elegibilidad documentada.
        if code == "MX":
            t_items = "".join(
                f'<li><a href="/{html.escape(trabajar_slug(p["id"], "es"), quote=True)}/">'
                f'Trabajar en {html.escape(p["name"])}</a>'
                f" — {'Acepta México' if p['mexico_eligible'] is True else 'Elegibilidad sin confirmar'}</li>"
                for p in sorted(sorted_platforms, key=lambda p: p["name"].casefold())
            )
            trabajar_html = (
                '<p>¿Empiezas desde cero? '
                '<a href="/mexico/entrenamiento-ia-sin-experiencia/">Roles de entrenamiento de IA sin experiencia desde México</a>.</p>'
                '<section class="detail-related" aria-labelledby="titulo-trabajar-pais">'
                '<h2 id="titulo-trabajar-pais">Trabajar en cada plataforma desde México</h2>'
                "<p>Una página por plataforma con su elegibilidad, su paga, "
                "sus pasos para postularse y sus roles listados.</p>"
                f"<ul>{t_items}</ul>"
                "</section>"
            )
        else:
            trabajar_html = ""
        extra_html = load_country_extra(cslug)
        pais_content = render_template(
            pais_tpl,
            {
                "country_name": country_name,
                "count_label": count_label,
                "extra_html": extra_html,
                "trabajar_html": trabajar_html,
                "roles_html": c_roles_html,
                "platforms_html": platforms_html,
            },
        )
        if extra_html:
            if code == "MX":
                meta_description = (
                    f"Roles de entrenamiento de IA con elegibilidad verificada en {country_name}: "
                    "cómo te pagan, impuestos (SAT/RESICO) y qué español piden."
                )
            else:
                # SAT/RESICO es México: para otros países, descripción genérica.
                meta_description = (
                    f"Roles de entrenamiento de IA con elegibilidad verificada en {country_name}: "
                    "qué esperar, medios de pago y requisitos."
                )
        elif c_roles:
            meta_description = (
                f"Roles de entrenamiento de IA con elegibilidad verificada en {country_name}."
            )
        else:
            meta_description = (
                f"Trabajos de entrenamiento de IA en {country_name}: "
                "aún sin roles con elegibilidad verificada."
            )
        pages[f"{cslug}/index.html"] = render_page(
            page_title=f"Trabajos de entrenamiento de IA en {country_name} — {site['site_name']}",
            meta_description=meta_description,
            canonical_path=f"/{cslug}/",
            content_html=pais_content,
            active_nav="",
        )
        if c_roles:
            sitemap_paths.append(f"/{cslug}/")
    countries_items = []
    for code, name, slug in COUNTRIES:
        c_count = len([
            r for r in open_roles
            if role_in_country(r, code, name, platform_by_id)
        ])
        status = (
            f"{c_count} rol verificado" if c_count == 1 else
            f"{c_count} roles verificados" if c_count > 1 else
            "Próximamente — aún sin roles verificados"
        )
        extra_link = (
            f' — <a href="/{slug}/#que-esperar">Qué esperar trabajando desde {html.escape(name)}</a>'
            if (DATA_DIR / "countries" / f"{slug}.md").exists() else ""
        )
        countries_items.append(
            f'<li><a href="/{slug}/">{html.escape(name)}</a> — {status}{extra_link}</li>'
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
    posts_html = "\n".join(
        render_post_card(post_card_tpl, p, eager=(idx == 0))
        for idx, p in enumerate(posts)
    )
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
        hreflang=hreflang_html("/guias/", "/en/guides/", site["domain"]),
        lang_switch_url="/en/guides/",
    )
    sitemap_paths.append("/guias/")
    for post in posts:
        others = [p for p in posts if p["slug"] != post["slug"]][:3]
        more_posts_html = ""
        if others:
            more_posts_html = (
                '<section class="more-posts"><div class="container"><h2>Más guías</h2><div class="cards-grid">'
                + "\n".join(render_post_card(post_card_tpl, p) for p in others)
                + "</div></div></section>"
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
                f'width="{post["image_width"]}" height="{post["image_height"]}" fetchpriority="high" decoding="async">'
                f"{credit_html}</figure>"
            )
        updated_html = ""
        if post.get("updated") and post["updated"] != post["date"]:
            updated_html = (
                f' · Actualizado el <time datetime="{post["updated"]}">'
                f"{format_date_es(post['updated'])}</time>"
            )
        post_content = render_template(
            guia_tpl,
            {
                "jsonld_html": (
                    build_post_jsonld(post, site["domain"])
                    + discover_faq_jsonld(post)
                    + "\n"
                    + build_breadcrumb_jsonld(
                        [
                            ("Inicio", "/"),
                            ("Guías", "/guias/"),
                            (post["title"], f"/guias/{post['slug']}"),
                        ],
                        site["domain"],
                    )
                ),
                "title": post["title"],
                "author": post["author"],
                "date_iso": post["date"],
                "date_label": post["date_label"],
                "updated_html": updated_html,
                "platform_html": platform_html,
                "deck_html": post_deck_key_points_html(post)[0],
                "key_points_html": post_deck_key_points_html(post)[1],
                "apply_top_html": discover_apply_top_html(post, platform_by_id),
                "body_html": post["body_html"],
                "pros_contras_html": discover_pros_contras_html(post),
                "faq_html": discover_faq_html(post),
                "image_html": image_html,
                "share_url": whatsapp_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/guias/{post['slug']}",
                    site["domain"],
                ),
                "share_telegram_url": telegram_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/guias/{post['slug']}",
                    site["domain"],
                ),
                "share_linkedin_url": linkedin_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/guias/{post['slug']}",
                    site["domain"],
                ),
                "guide_roles_html": guide_roles_html(post, open_roles, platform_by_id),
                "more_posts_html": more_posts_html,
            },
        )
        rel_path = f"guias/{post['slug']}.html"
        canonical_path = f"/guias/{post['slug']}"
        sitemap_paths.append(canonical_path)
        article_meta_tags = [
            f'<meta property="article:published_time" content="{html.escape(post["date"], quote=True)}">',
        ]
        if post.get("updated") and post["updated"] != post["date"]:
            article_meta_tags.append(
                f'<meta property="article:modified_time" content="{html.escape(post["updated"], quote=True)}">'
            )
        pages[rel_path] = render_page(
            page_title=f"{post['title']} — {site['site_name']}",
            meta_description=post["description"],
            canonical_path=canonical_path,
            content_html=post_content,
            active_nav="guias",
            og_image=post["image_url"] or "/og-image.jpg",
            og_image_width=str(post["image_width"] or 1200),
            og_image_height=str(post["image_height"] or 630),
            og_type="article",
            og_image_alt=post.get("image_alt") or post["title"],
            hreflang=hreflang_html(canonical_path, f"/en/guides/{post['slug']}", site["domain"]),
            lang_switch_url=f"/en/guides/{post['slug']}",
            extra_head_html="\n  ".join(article_meta_tags),
        )

    # 6c. Guías en inglés (/en/guides/ + /en/guides/<slug>.html).
    # Espejo de la sección 6 con data/posts_en/ (Fase 2): mismas
    # plantillas EN, fechas en inglés y enlaces internos /en/.
    en_posts_html = "\n".join(
        render_post_card(en_post_card_tpl, p, "en", eager=(idx == 0))
        for idx, p in enumerate(posts_en)
    )
    en_guias_content = render_template(
        en_guias_tpl,
        {
            "posts_count": str(len(posts_en)),
            "posts_html": en_posts_html,
        },
    )
    pages["en/guides/index.html"] = render_page(
        page_title=f"Guides for working training AI — {site['site_name']}",
        meta_description=(
            "Practical guides for applying to AI training jobs from Latin "
            "America: what they pay, how to apply, and how hard each process is."
        ),
        canonical_path="/en/guides/",
        content_html=en_guias_content,
        active_nav="guias",
        lang="en",
        hreflang=hreflang_html("/guias/", "/en/guides/", site["domain"]),
        lang_switch_url="/guias/",
    )
    sitemap_paths.append("/en/guides/")
    english_role_ids = {role["id"] for role in open_roles + closed_roles if is_en_ready_role(role)}
    for post in posts_en:
        others = [p for p in posts_en if p["slug"] != post["slug"]][:3]
        en_more_posts_html = ""
        if others:
            en_more_posts_html = (
                '<section class="more-posts"><div class="container"><h2>More guides</h2><div class="cards-grid">'
                + "\n".join(render_post_card(en_post_card_tpl, p, "en") for p in others)
                + "</div></div></section>"
            )
        en_platform_html = ""
        if post.get("platform_name"):
            en_platform_html = (
                f' · <a href="/en/platforms/{html.escape(post["platform"], quote=True)}">'
                f"{html.escape(post['platform_name'])}</a>"
            )
        en_image_html = ""
        if post.get("image_url"):
            en_credit_html = ""
            if post.get("image_credit"):
                en_credit_html = (
                    f'<figcaption>Photo: {html.escape(post["image_credit"])}</figcaption>'
                )
            en_image_html = (
                '<figure class="post-hero">'
                f'<img src="{html.escape(post["image_url"], quote=True)}" '
                f'alt="{html.escape(post.get("image_alt", ""), quote=True)}" '
                f'width="{post["image_width"]}" height="{post["image_height"]}" fetchpriority="high" decoding="async">'
                f"{en_credit_html}</figure>"
            )
        en_updated_html = ""
        if post.get("updated") and post["updated"] != post["date"]:
            en_updated_html = (
                f' · Updated on <time datetime="{post["updated"]}">'
                f"{format_date_en(post['updated'])}</time>"
            )
        en_post_content = render_template(
            en_guia_tpl,
            {
                "jsonld_html": (
                    build_post_jsonld(post, site["domain"], "en")
                    + "\n"
                    + build_breadcrumb_jsonld(
                        [
                            ("Home", "/en/"),
                            ("Guides", "/en/guides/"),
                            (post["title"], f"/en/guides/{post['slug']}"),
                        ],
                        site["domain"],
                    )
                ),
                "title": post["title"],
                "author": post["author"],
                "date_iso": post["date"],
                "date_label": post["date_label"],
                "updated_html": en_updated_html,
                "platform_html": en_platform_html,
                "deck_html": post_deck_key_points_html(post, "en")[0],
                "key_points_html": post_deck_key_points_html(post, "en")[1],
                "body_html": localize_guide_job_links(post["body_html"], english_role_ids, site["domain"]),
                "image_html": en_image_html,
                "share_url": whatsapp_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/en/guides/{post['slug']}",
                    site["domain"],
                ),
                "share_telegram_url": telegram_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/en/guides/{post['slug']}",
                    site["domain"],
                ),
                "share_linkedin_url": linkedin_share_url(
                    f"{post['title']} — TrabajaIA",
                    f"/en/guides/{post['slug']}",
                    site["domain"],
                ),
                "guide_roles_html": guide_roles_html(post, open_roles, platform_by_id, "en"),
                "more_posts_html": en_more_posts_html,
            },
        )
        en_rel_path = f"en/guides/{post['slug']}.html"
        en_canonical_path = f"/en/guides/{post['slug']}"
        sitemap_paths.append(en_canonical_path)
        en_article_meta_tags = [
            f'<meta property="article:published_time" content="{html.escape(post["date"], quote=True)}">',
        ]
        if post.get("updated") and post["updated"] != post["date"]:
            en_article_meta_tags.append(
                f'<meta property="article:modified_time" content="{html.escape(post["updated"], quote=True)}">'
            )
        pages[en_rel_path] = render_page(
            page_title=f"{post['title']} — {site['site_name']}",
            meta_description=post["description"],
            canonical_path=en_canonical_path,
            content_html=en_post_content,
            active_nav="guias",
            lang="en",
            og_image=post["image_url"] or "/og-image.jpg",
            og_image_width=str(post["image_width"] or 1200),
            og_image_height=str(post["image_height"] or 630),
            og_type="article",
            og_image_alt=post.get("image_alt") or post["title"],
            hreflang=hreflang_html(f"/guias/{post['slug']}", en_canonical_path, site["domain"]),
            lang_switch_url=f"/guias/{post['slug']}",
            extra_head_html="\n  ".join(en_article_meta_tags),
        )

    # 6d. Comparativas 1 vs 1 y páginas de alternativas (ítem 2, 5 dic 2026).
    # Solo español por ahora. Las cifras de paga, medianas y roles de cada
    # página se verificaron contra roles.json/platforms.json el 5 dic 2026
    # (la mediana es la mediana de los puntos medios de cada rol, igual
    # que pay_stats_from_roles). Los archivos viven en data/comparativas/
    # y data/alternativas/ y se validan como los posts.
    comparativas, comparativas_errors = load_comparison_files(
        COMPARATIVAS_DIR, platforms_by_id, "comparativa"
    )
    alternativas, alternativas_errors = load_comparison_files(
        ALTERNATIVAS_DIR, platforms_by_id, "alternativas"
    )
    # La validación general ya pasó (línea ~4985): un archivo inválido
    # aquí rompe el build igual que un post inválido.
    if comparativas_errors or alternativas_errors:
        raise ValueError(
            "Se encontraron errores en comparativas/alternativas:\n- "
            + "\n- ".join(comparativas_errors + alternativas_errors)
        )
    comparativa_tpl = load_template(TEMPLATES_DIR / "comparativa.html")
    for item in comparativas:
        canonical_path = f"/comparativas/{item['slug']}/"
        faq_html = "\n".join(
            f"<dt>{html.escape(q)}</dt><dd>{html.escape(a)}</dd>"
            for q, a in item["faq"]
        )
        related_html = (
            "Ver fichas: "
            + " y ".join(
                f'<a href="/plataformas/{html.escape(pid, quote=True)}">'
                f"{html.escape(platforms_by_id[pid])}</a>"
                for pid in item["platforms"]
            )
            + ' · <a href="/empleos/">Ver todos los roles</a>'
        )
        comp_content = render_template(
            comparativa_tpl,
            {
                "jsonld_html": (
                    build_comparison_jsonld(item, site["domain"], canonical_path)
                    + "\n"
                    + build_breadcrumb_jsonld(
                        [
                            ("Inicio", "/"),
                            ("Comparativas", "/comparativas/"),
                            (item["title"], canonical_path),
                        ],
                        site["domain"],
                    )
                ),
                "section_url": "/comparativas/",
                "section_label": "Comparativas",
                "title": item["title"],
                "author": item["author"],
                "date_iso": item["date"],
                "date_label": item["date_label"],
                "body_html": item["body_html"],
                "live_html": comparativa_live_html(item["platforms"], open_roles, platform_by_id, platforms_by_id),
                "faq_html": faq_html,
                "related_html": related_html,
            },
        )
        pages[f"comparativas/{item['slug']}/index.html"] = render_page(
            page_title=f"{item['title']} — {site['site_name']}",
            meta_description=item["description"],
            canonical_path=canonical_path,
            content_html=comp_content,
            active_nav="guias",
        )
        sitemap_paths.append(canonical_path)
    for item in alternativas:
        canonical_path = f"/alternativas/{item['slug']}/"
        faq_html = "\n".join(
            f"<dt>{html.escape(q)}</dt><dd>{html.escape(a)}</dd>"
            for q, a in item["faq"]
        )
        target_id = item["target_platform"]
        related_html = (
            f'Ver la plataforma original: <a href="/plataformas/{html.escape(target_id, quote=True)}">'
            f"{html.escape(platforms_by_id[target_id])}</a>"
            ' · <a href="/empleos/">Ver todos los roles</a>'
        )
        alt_content = render_template(
            comparativa_tpl,
            {
                "jsonld_html": (
                    build_comparison_jsonld(item, site["domain"], canonical_path)
                    + "\n"
                    + build_breadcrumb_jsonld(
                        [
                            ("Inicio", "/"),
                            ("Alternativas", "/alternativas/"),
                            (item["title"], canonical_path),
                        ],
                        site["domain"],
                    )
                ),
                "section_url": "/alternativas/",
                "section_label": "Alternativas",
                "title": item["title"],
                "author": item["author"],
                "date_iso": item["date"],
                "date_label": item["date_label"],
                "body_html": item["body_html"],
                "live_html": "",
                "faq_html": faq_html,
                "related_html": related_html,
            },
        )
        pages[f"alternativas/{item['slug']}/index.html"] = render_page(
            page_title=f"{item['title']} — {site['site_name']}",
            meta_description=item["description"],
            canonical_path=canonical_path,
            content_html=alt_content,
            active_nav="guias",
        )
        sitemap_paths.append(canonical_path)

    # Índices de comparativas y alternativas (para que los breadcrumbs
    # y los enlaces internos no apunten a un 404).
    for section_slug, section_title, section_items, section_intro in [
        (
            "comparativas",
            "Comparativas de plataformas",
            comparativas,
            "Comparamos dos plataformas de entrenamiento de IA: paga por "
            "hora, mediana, roles abiertos, elegibilidad desde México y "
            "proceso de aplicación.",
        ),
        (
            "alternativas",
            "Alternativas a cada plataforma",
            alternativas,
            "Si una plataforma te rechazó, no tiene roles hoy o paga poco, "
            "estas páginas listan alternativas con las cifras verificadas "
            "del directorio.",
        ),
    ]:
        section_list_html = "\n".join(
            "<li>"
            f'<a href="/{section_slug}/{html.escape(item["slug"], quote=True)}/">'
            f"{html.escape(item['title'])}</a> — {html.escape(item['description'])}"
            "</li>"
            for item in section_items
        )
        if section_slug == "alternativas":
            # Programáticas /alternativas/<plataforma>/ (loop 22:57)
            # enlazadas desde el hub junto a las editoriales.
            _editorial_slugs = {item["slug"] for item in section_items}
            section_list_html += "\n".join(
                "<li>"
                f'<a href="{path}">Alternativas a {html.escape(name)}</a>'
                f" — {n} vacantes abiertas con referido verificado en "
                f"plataformas parecidas.</li>"
                for name, path, n in _al_hub_links
                if path.strip("/").split("/")[-1]
                not in _editorial_slugs
            )
        section_content = (
            '<section class="page-header"><div class="container">'
            f'<h1 class="page-title">{html.escape(section_title)}</h1>'
            f'<p class="page-subtitle">{html.escape(section_intro)}</p>'
            "</div></section>"
            '<section class="section"><div class="container">'
            f"<ul>{section_list_html}</ul>"
            "</div></section>"
        )
        pages[f"{section_slug}/index.html"] = render_page(
            page_title=f"{section_title} — {site['site_name']}",
            meta_description=section_intro,
            canonical_path=f"/{section_slug}/",
            content_html=section_content,
            active_nav="guias",
        )
        sitemap_paths.append(f"/{section_slug}/")

    # 6e. Landing pages puente (ítem 6, 5 dic 2026). Solo español por
    # ahora. Reutilizan la plantilla de comparativas (mismo frontmatter
    # mínimo + faq de 4 pares) y añaden `path` (la URL canónica, p. ej.
    # /areas/medicos/). Los archivos viven en data/landing_pages/.
    # Breadcrumb: Inicio → padre → título; el padre es /areas/ ("Áreas")
    # para /areas/medicos/ y /empleos/ ("Empleos") para el resto.
    landing_pages, landing_errors = load_comparison_files(
        LANDING_PAGES_DIR, platforms_by_id, "landing"
    )
    if landing_errors:
        raise ValueError(
            "Se encontraron errores en landing_pages:\n- "
            + "\n- ".join(landing_errors)
        )
    for item in landing_pages:
        canonical_path = item["path"]
        faq_html = "\n".join(
            f"<dt>{html.escape(q)}</dt><dd>{html.escape(a)}</dd>"
            for q, a in item["faq"]
        )
        if canonical_path.startswith("/areas/"):
            section_url, section_label = "/areas/", "Áreas"
            breadcrumb_items = [
                ("Inicio", "/"),
                ("Áreas", "/areas/"),
                (item["title"], canonical_path),
            ]
        else:
            section_url, section_label = "/empleos/", "Empleos"
            breadcrumb_items = [
                ("Inicio", "/"),
                ("Empleos", "/empleos/"),
                (item["title"], canonical_path),
            ]
        if item["slug"] == "nuevos":
            related_html = (
                '<a href="/empleos/">Ver todos los roles</a>'
                ' · <a href="/academia/">Prepararte en la Academia</a>'
            )
        else:
            related_html = '<a href="/empleos/">Ver todos los roles</a>'
        landing_content = render_template(
            comparativa_tpl,
            {
                "jsonld_html": (
                    build_comparison_jsonld(item, site["domain"], canonical_path)
                    + "\n"
                    + build_breadcrumb_jsonld(breadcrumb_items, site["domain"])
                ),
                "section_url": section_url,
                "section_label": section_label,
                "title": item["title"],
                "author": item["author"],
                "date_iso": item["date"],
                "date_label": item["date_label"],
                "body_html": item["body_html"],
                "live_html": "",
                "faq_html": faq_html,
                "related_html": related_html,
            },
        )
        pages[f"{canonical_path.strip('/')}/index.html"] = render_page(
            page_title=f"{item['title']} — {site['site_name']}",
            meta_description=item["description"],
            canonical_path=canonical_path,
            content_html=landing_content,
            active_nav="guias",
        )
        sitemap_paths.append(canonical_path)

    # 6b. Academia (/academia/ + /academia/<slug>/). Solo español por
    # ahora (fase aparte, no la Fase 2 de guías): sin versión /en/.
    modules_html = "\n".join(render_module_card(m) for m in modules)
    academia_content = render_template(
        academia_tpl,
        {
            "modules_count": str(len(modules)),
            "modules_html": modules_html,
        },
    )
    pages["academia/index.html"] = render_page(
        page_title=f"Academia: prepárate para los assessments — {site['site_name']}",
        meta_description=(
            "Academia gratuita de TrabajaIA: aprende a leer rúbricas, pasar "
            "assessments, escribir golden responses y evaluar código."
        ),
        canonical_path="/academia/",
        content_html=academia_content,
        active_nav="",
    )
    sitemap_paths.append("/academia/")
    for module in modules:
        others = [m for m in modules if m["slug"] != module["slug"]]
        more_modules_html = ""
        if others:
            more_modules_html = (
                '<section class="more-posts"><h2>Más módulos de la Academia</h2>'
                '<div class="cards-grid">'
                + "\n".join(render_module_card(m) for m in others)
                + "</div></section>"
            )
        updated_html = ""
        if module.get("updated") and module["updated"] != module["date"]:
            updated_html = (
                f' · Actualizado el <time datetime="{module["updated"]}">'
                f"{format_date_es(module['updated'])}</time>"
            )
        dificultad = DIFICULTAD_LABEL.get(module["dificultad"], module["dificultad"])
        module_content = render_template(
            modulo_tpl,
            {
                "jsonld_html": (
                    build_module_jsonld(module, site["domain"])
                    + "\n"
                    + build_breadcrumb_jsonld(
                        [
                            ("Inicio", "/"),
                            ("Academia", "/academia/"),
                            (module["title"], f"/academia/{module['slug']}"),
                        ],
                        site["domain"],
                    )
                ),
                "title": module["title"],
                "author": module["author"],
                "date_iso": module["date"],
                "date_label": module["date_label"],
                "updated_html": updated_html,
                "difficulty": dificultad,
                "difficulty_class": module["dificultad"],
                "time_min": str(int(module["tiempo_min"])),
                "body_html": module["body_html"],
                "share_url": whatsapp_share_url(
                    f"{module['title']} — TrabajaIA",
                    f"/academia/{module['slug']}",
                    site["domain"],
                ),
                "share_telegram_url": telegram_share_url(
                    f"{module['title']} — TrabajaIA",
                    f"/academia/{module['slug']}",
                    site["domain"],
                ),
                "share_linkedin_url": linkedin_share_url(
                    f"{module['title']} — TrabajaIA",
                    f"/academia/{module['slug']}",
                    site["domain"],
                ),
                "more_modules_html": more_modules_html,
            },
        )
        rel_path = f"academia/{module['slug']}.html"
        canonical_path = f"/academia/{module['slug']}"
        sitemap_paths.append(canonical_path)
        pages[rel_path] = render_page(
            page_title=f"{module['title']} — Academia {site['site_name']}",
            meta_description=module["description"],
            canonical_path=canonical_path,
            content_html=module_content,
            active_nav="",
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
            "net_default_html": net_breakdown_html(calc_default_monthly or 0, "paypal", 4.33),
        },
    )
    pages["calculadora/index.html"] = render_page(
        page_title=f"Calculadora de sueldo: ¿cuánto ganarías entrenando IA? — {site['site_name']}",
        meta_description=(
            "Calcula cuánto ganarías entrenando IA: elige tu paga por hora y tus "
            "horas por semana y ve el estimado mensual en USD y en tu moneda."
        ),
        canonical_path="/calculadora/",
        content_html=calc_content,
        active_nav="calculadora",
        hreflang=hreflang_html("/calculadora/", "/en/calculator/", site["domain"]),
        lang_switch_url="/en/calculator/",
    )
    sitemap_paths.append("/calculadora/")

    # 7a. Cómo verificamos cada vacante (/como-verificamos/index.html).
    # Página estática (ítem 1, 5 dic 2026): explica el método de
    # verificación, qué significa cada campo de paga y por qué no se
    # publica un sueldo mensual. Sin versión /en/ por ahora (mismo
    # precedente que /novedades/ y /academia/).
    como_verificamos_tpl = load_template(TEMPLATES_DIR / "como-verificamos.html")
    como_verificamos_content = render_template(
        como_verificamos_tpl,
        {
            "jsonld_html": build_breadcrumb_jsonld(
                [
                    ("Inicio", "/"),
                    ("Cómo verificamos", "/como-verificamos/"),
                ],
                site["domain"],
            ),
        },
    )
    pages["como-verificamos/index.html"] = render_page(
        page_title=f"Cómo verificamos cada vacante — {site['site_name']}",
        meta_description=(
            "Cómo verificamos la paga, la elegibilidad desde México y el "
            "proceso de cada vacante, y por qué no publicamos un sueldo "
            "mensual."
        ),
        canonical_path="/como-verificamos/",
        content_html=como_verificamos_content,
        active_nav="inicio",
    )
    sitemap_paths.append("/como-verificamos/")

    # 7a-bis. Metodología E-E-A-T (/metodologia/index.html).
    metodologia_tpl = load_template(TEMPLATES_DIR / "metodologia.html")
    metodologia_schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "AboutPage",
            "name": f"Metodología editorial — {site['site_name']}",
            "url": f"https://{site['domain']}/metodologia/",
            "mainEntity": {
                "@type": "Organization",
                "name": site["site_name"],
                "url": f"https://{site['domain']}/",
                "publishingPrinciples": f"https://{site['domain']}/metodologia/",
            },
        },
        ensure_ascii=False,
    ).replace("</", r"<\/")
    metodologia_content = render_template(
        metodologia_tpl,
        {
            "jsonld_html": (
                build_breadcrumb_jsonld(
                    [("Inicio", "/"), ("Metodología", "/metodologia/")],
                    site["domain"],
                )
                + f'\n<script type="application/ld+json">{metodologia_schema}</script>'
            ),
        },
    )
    pages["metodologia/index.html"] = render_page(
        page_title=f"Metodología editorial — {site['site_name']}",
        meta_description=(
            "Estándares E-E-A-T de verificación de vacantes, auditoría JobPosting "
            "y política editorial de TrabajaIA."
        ),
        canonical_path="/metodologia/",
        content_html=metodologia_content,
        active_nav="inicio",
    )
    sitemap_paths.append("/metodologia/")

    # 7a2. Auditoría de legitimidad (/es-legitima/index.html).
    # Página de ranking (ítem 4, 5 dic 2026): 22 plataformas con su
    # puntuación provisional, tabla comparativa de pagos y guía
    # anti-estafas. Sin versión /en/ por ahora (mismo precedente que
    # /como-verificamos/, /novedades/ y /academia/).
    es_legitima_tpl = load_template(TEMPLATES_DIR / "es-legitima.html")
    es_legitima_content, es_legitima_jsonld = build_es_legitima_content(
        legitimacy_data, len(open_roles)
    )
    es_legitima_html = render_template(
        es_legitima_tpl,
        {
            "jsonld_html": es_legitima_jsonld,
            "contenido_html": es_legitima_content,
        },
    )
    pages["es-legitima/index.html"] = render_page(
        page_title=(
            "¿Es legítima? Auditoría de plataformas de entrenamiento de IA "
            f"en México y LATAM (2026) — {site['site_name']}"
        ),
        meta_description=(
            "Auditoría verificable de las 22 plataformas de IA: pagos en "
            "México y LATAM, elegibilidad y señales de alerta. "
            "Puntuaciones provisionales."
        ),
        canonical_path="/es-legitima/",
        content_html=es_legitima_html,
        active_nav="es_legitima",
    )
    sitemap_paths.append("/es-legitima/")

    # 7a2b. Páginas Pareto SEO individuales (/plataformas/<slug>/es-legitima/),
    # guía anti-estafas (/estafas/) y publicar vacante (/publicar-vacante/).
    legit_lastmod: dict[str, str] = {}
    for platform in sorted_platforms:
        pid = platform["id"]
        plat_legit = legit_by_slug.get(pid)
        if not plat_legit:
            continue
        p_roles = sorted(
            roles_by_platform.get(pid, []),
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        p_legit_html, p_legit_title, p_legit_desc = build_platform_es_legitima_page(
            platform=platform,
            plat_legit=plat_legit,
            p_roles=p_roles,
            domain=site["domain"],
        )
        p_legit_canon = f"/plataformas/{pid}/es-legitima/"
        pages[f"plataformas/{pid}/es-legitima/index.html"] = render_page(
            page_title=p_legit_title,
            meta_description=p_legit_desc,
            canonical_path=p_legit_canon,
            content_html=p_legit_html,
            active_nav="es_legitima",
        )
        sitemap_paths.append(p_legit_canon)
        rev_date = str(plat_legit.get("fecha_ultima_revision") or "")
        if is_valid_date(rev_date):
            legit_lastmod[p_legit_canon] = rev_date

    estafas_html, estafas_title, estafas_desc = build_estafas_page(
        platforms=sorted_platforms,
        legit_by_slug=legit_by_slug,
        domain=site["domain"],
        roles=open_roles,
    )
    pages["estafas/index.html"] = render_page(
        page_title=estafas_title,
        meta_description=estafas_desc,
        canonical_path="/estafas/",
        content_html=estafas_html,
        active_nav="es_legitima",
    )
    sitemap_paths.append("/estafas/")

    pub_html, pub_title, pub_desc = build_publicar_vacante_page(
        site=site,
        sources_path=DATA_DIR / "sources.json",
        domain=site["domain"],
    )
    pages["publicar-vacante/index.html"] = render_page(
        page_title=pub_title,
        meta_description=pub_desc,
        canonical_path="/publicar-vacante/",
        content_html=pub_html,
        active_nav="",
    )
    sitemap_paths.append("/publicar-vacante/")

    # 7a3. Índice de pagas (/indice-ia/index.html). Misma pauta que
    # /es-legitima/: plantilla + render_page, sin versión /en/ por ahora.
    indice_ia_tpl = load_template(TEMPLATES_DIR / "indice-ia.html")
    indice_ia_content, indice_ia_jsonld = build_indice_ia_content(index_data)
    indice_ia_html = render_template(
        indice_ia_tpl,
        {
            "jsonld_html": indice_ia_jsonld,
            "contenido_html": indice_ia_content,
            "fecha_actualizacion": rate_updated_at,
        },
    )
    pages["indice-ia/index.html"] = render_page(
        page_title=(
            "Índice de Pagas IA LATAM: medianas verificadas por plataforma "
            f"({rate_updated_at}) — {site['site_name']}"
        ),
        meta_description=(
            "Medianas verificadas de tarifas por hora (USD y MXN) en "
            "entrenamiento de IA para LATAM. Mercor $92.50 USD/h. Datos "
            "abiertos CC BY 4.0."
        ),
        canonical_path="/indice-ia/",
        content_html=indice_ia_html,
        active_nav="indice_ia",
    )
    sitemap_paths.append("/indice-ia/")

    # 7b. Mapa de Compatibilidad de Perfil (/compatibilidad/index.html).
    # Auditoría Gemini Top 8: cuestionario de 3 preguntas que ordena los
    # roles abiertos por compatibilidad con el perfil, con el «por qué»
    # de cada rol. Sin JS la página muestra todos los roles ordenados por
    # tope de paga; el JS reordena y etiqueta (main.js: initCompat).
    compat_areas = sorted(
        {(r["type"], r.get("type_en") or r["type"]) for r in open_roles},
        key=lambda pair: (
            -sum(1 for r in open_roles if r["type"] == pair[0]),
            pair[0],
        ),
    )
    compat_items_html = "\n".join(
        compat_role_card_html(
            role_card_tpl, r, platform_by_id.get(r["platform_id"])
        )
        for r in sorted(
            open_roles,
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
    )
    compat_content = render_template(
        compat_tpl,
        {
            "roles_count": str(len(open_roles)),
            "experiencia_question_html": compat_question_html(
                "experiencia",
                [("", "Cualquiera"), ("sin", "Sin experiencia previa"), ("con", "Con experiencia")],
                "¿Tienes experiencia previa entrenando IA?",
            ),
            "area_question_html": compat_question_html(
                "area",
                [("", "Cualquiera")] + [(t, t) for t, _ in compat_areas],
                "¿En qué área te sientes más fuerte?",
            ),
            "dificultad_question_html": compat_question_html(
                "dificultad",
                [("sencilla", "Sencilla"), ("media", "Media"), ("alta", "Alta")],
                "¿Hasta qué dificultad quieres ver?",
                default="alta",
            ),
            "compat_items_html": compat_items_html,
        },
    )
    pages["compatibilidad/index.html"] = render_page(
        page_title=f"Mapa de compatibilidad: ¿qué roles de IA te encajan? — {site['site_name']}",
        meta_description=(
            "Responde 3 preguntas sobre tu perfil y mira qué roles de "
            "entrenamiento de IA te encajan mejor, con el porqué de cada "
            "uno. Solo datos documentados."
        ),
        canonical_path="/compatibilidad/",
        content_html=compat_content,
        active_nav="compatibilidad",
        hreflang=hreflang_html("/compatibilidad/", "/en/compatibility/", site["domain"]),
        lang_switch_url="/en/compatibility/",
    )
    sitemap_paths.append("/compatibilidad/")

    # 7c. Simulador de pruebas/entrevistas (/simulador/index.html).
    # Auditoría Gemini Top 9: ejercicio A (puntuar con una rúbrica),
    # ejercicio B (escribir un golden response) y sección C (tarjetas de
    # entrevista desde platforms.json). Sin JS todo el contenido estático
    # está visible; el JS solo revela la retroalimentación (A) y cuenta los
    # puntos marcados (B). Sin calificación automática fingida.
    simulador_posts_by_slug = {p["slug"]: p for p in posts}
    simulador_platforms_by_id = {p["id"]: p for p in platforms}
    simulador_content = render_template(
        simulador_tpl,
        {
            "rubrica_ejercicio_html": simulador_rubrica_html("es"),
            "golden_ejercicio_html": simulador_golden_html("es"),
            "entrevista_tarjetas_html": simulador_tarjetas_html(
                simulador_platforms_by_id, simulador_posts_by_slug, "es"
            ),
        },
    )
    pages["simulador/index.html"] = render_page(
        page_title=f"Simulador de pruebas y entrevistas de IA — {site['site_name']}",
        meta_description=(
            "Practica antes de postularte: puntúa respuestas con una "
            "rúbrica, escribe tu golden response y simula la entrevista "
            "de cada plataforma."
        ),
        canonical_path="/simulador/",
        content_html=simulador_content,
        active_nav="simulador",
        hreflang=hreflang_html("/simulador/", "/en/simulator/", site["domain"]),
        lang_switch_url="/en/simulator/",
    )
    sitemap_paths.append("/simulador/")

    # 7d. Índice de Saturación y Ritmo de Proyectos por plataforma
    # (/saturacion/index.html). Auditoría Gemini, idea 8 de «la siguiente
    # ola»: por plataforma, roles abiertos publicados en TrabajaIA, nuevos
    # en los últimos 30 días (first_seen) y fecha del rol más reciente.
    # Mide SOLO lo publicado aquí, no el volumen total de proyectos de la
    # plataforma; la ventana de observación es corta (desde el first_seen
    # más antiguo real) y el ritmo de 30 días no es una tasa estable.
    # Sin JS: tabla estática renderizada en el build.
    saturacion_filas = saturacion_por_plataforma(sorted_platforms, open_roles)
    ventana_inicio_iso = (
        min(r["first_seen"] for r in open_roles)
        if open_roles
        else hoy_mexico().isoformat()
    )
    saturacion_hoy = hoy_mexico()
    ventana_dias = (saturacion_hoy - date.fromisoformat(ventana_inicio_iso)).days + 1
    saturacion_content = render_template(
        saturacion_tpl,
        {
            "total_roles": str(len(open_roles)),
            "plataformas_con_roles": str(
                sum(1 for f in saturacion_filas if f["roles_abiertos"] > 0)
            ),
            "plataformas_total": str(len(saturacion_filas)),
            "ventana_inicio": format_date_es(ventana_inicio_iso),
            "ventana_fin": format_date_es(saturacion_hoy.isoformat()),
            "ventana_dias": str(ventana_dias),
            "filas_html": saturacion_filas_html(saturacion_filas, "es"),
        },
    )
    pages["saturacion/index.html"] = render_page(
        page_title=f"Índice de saturación y ritmo de proyectos por plataforma — {site['site_name']}",
        meta_description=(
            "Por plataforma: roles abiertos publicados en TrabajaIA, "
            "cuántos son nuevos en los últimos 30 días y cuándo se publicó "
            "el más reciente."
        ),
        canonical_path="/saturacion/",
        content_html=saturacion_content,
        active_nav="saturacion",
        hreflang=hreflang_html("/saturacion/", "/en/saturation/", site["domain"]),
        lang_switch_url="/en/saturation/",
    )
    sitemap_paths.append("/saturacion/")

    # 7e. Calculadora de Poder Adquisitivo Local (/poder-adquisitivo/).
    # Conjunta TrabajaIA × Gangaka, auditoría Gemini «la siguiente ola»:
    # eliges un rol y unas horas por semana, ves tu ingreso neto mensual
    # (misma lógica y tarifas que la calculadora de ingreso neto) y qué
    # productos verificados de Gangaka te alcanzan con ese ingreso. Los
    # precios son la foto fechada del snapshot; la tabla enlaza a la
    # ficha en gangaka.com para el precio vivo. Sin JS, la página muestra
    # el estado inicial (rol por defecto, 20 h/semana) con la tabla
    # completa; el JS recalcula y filtra en vivo (main.js:
    # initPoderAdquisitivo).
    pap_context = poder_adquisitivo_context(
        open_roles, platform_by_id, snapshot_products, rates,
        snapshot["snapshot_date"], "es",
    )
    pap_content = render_template(poder_adquisitivo_tpl, pap_context)
    pages["poder-adquisitivo/index.html"] = render_page(
        page_title=f"Calculadora de poder adquisitivo: ¿qué te compra tu trabajo? — {site['site_name']}",
        meta_description=(
            "Elige un rol de entrenamiento de IA y tus horas por semana, "
            "ve tu ingreso neto mensual y qué productos verificados de "
            "Gangaka te alcanzan con ese ingreso."
        ),
        canonical_path="/poder-adquisitivo/",
        content_html=pap_content,
        active_nav="poder_adquisitivo",
        hreflang=hreflang_html("/poder-adquisitivo/", "/en/purchasing-power/", site["domain"]),
        lang_switch_url="/en/purchasing-power/",
    )
    sitemap_paths.append("/poder-adquisitivo/")

    # 8. Glosario de términos (/glosario/index.html): una sola página larga,
    # ordenada alfabéticamente, con buscador en vivo (main.js: initGlossary).
    glossary_sorted = sorted(glossary, key=lambda t: t["term"].casefold())
    roles_by_id = {r["id"]: r for r in open_roles}
    posts_by_slug = {p["slug"]: p for p in posts}
    terms_html = "\n".join(
        render_glossary_term(t, roles_by_id, posts_by_slug, platform_by_id=platform_by_id)
        for t in glossary_sorted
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
            "Qué significan RLHF, rúbrica, SME y la letra chica en inglés de las "
            "vacantes de IA: up to, per task, talent pool, W-8BEN, en español llano."
        ),
        canonical_path="/glosario/",
        content_html=glosario_content,
        active_nav="glosario",
        hreflang=hreflang_html("/glosario/", "/en/glossary/", site["domain"]),
        lang_switch_url="/en/glossary/",
    )
    sitemap_paths.append("/glosario/")

    # 8b. Micro-páginas por término (/glosario/<id>/, loop 20 dic 2026):
    # solo términos con >=2 vacantes abiertas con referido y relación
    # declarada; definición + ejemplo + vacantes con paga y fecha de
    # verificación, enlace a la ficha (nunca referido directo desde
    # aquí) y compartir con UTM. Sin vacantes con referido no hay
    # página: nada de páginas vacías para SEO.
    for term in glossary_sorted:
        term_roles = glossary_term_roles(term, roles_by_id, platform_by_id)
        if len(term_roles) < 2:
            continue
        n = len(term_roles)
        roles_items = []
        for role in term_roles:
            pay = role_pay_label(role) or "Paga no publicada"
            verified = role.get("last_verified") or ""
            verified_html = (
                f' · verificado el {html.escape(format_date_es(verified))}'
                if verified else ""
            )
            roles_items.append(
                '<li class="glossary-role">'
                f'<a href="/empleos/{html.escape(role["id"], quote=True)}/?utm_source=glosario&utm_medium=termino&utm_campaign={html.escape(term["id"], quote=True)}">'
                f"<strong>{html.escape(role['title'])}</strong></a>"
                f'<span class="glossary-role-meta">{html.escape(role["platform"])} · '
                f"{html.escape(pay)}{verified_html}</span></li>"
            )
        share_text = (
            f"Qué es {term['term']} en entrenamiento de IA y "
            f"{'1 vacante activa' if n == 1 else f'{n} vacantes activas'} "
            "con referido donde es parte del trabajo:"
        )
        term_path = f"/glosario/{term['id']}/"
        term_es_line = (
            f'<p class="glossary-term-es">{html.escape(term["term_es"])}</p>'
            if term.get("term_es") else ""
        )
        term_content = (
            '<section class="page-header"><div class="container">'
            f'<p class="glossary-count"><a href="/glosario/">← Glosario</a></p>'
            f'<h1 class="page-title">Qué es {html.escape(term["term"])}</h1>'
            f"{term_es_line}"
            f'<p class="page-subtitle">{html.escape(term["definition"])}</p>'
            "</div></section>"
            '<section class="section"><div class="container">'
            f'<p class="glossary-example"><strong>Ejemplo:</strong> {html.escape(term["example"])}</p>'
            f'<h2 class="section-title">{"1 vacante activa" if n == 1 else f"{n} vacantes activas"} '
            "con referido donde este concepto es parte del trabajo</h2>"
            '<p class="section-meta">Relación declarada en nuestro glosario, '
            "no una promesa de contratación. La paga y la fecha son las de "
            "la última verificación de cada ficha.</p>"
            f'<ul class="glossary-roles">{"".join(roles_items)}</ul>'
            '<p class="glossary-count"><span>¿Te sirve para alguien?</span> '
            f'<a href="{html.escape(whatsapp_share_url(share_text, term_path), quote=True)}" rel="noopener">WhatsApp</a> · '
            f'<a href="{html.escape(telegram_share_url(share_text, term_path), quote=True)}" rel="noopener">Telegram</a> · '
            f'<a href="{html.escape(linkedin_share_url(share_text, term_path), quote=True)}" rel="noopener">LinkedIn</a></p>'
            "</div></section>"
            + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Glosario", "/glosario/"),
                 (term["term"], term_path)], site["domain"])
        )
        meta = (
            f"Qué significa {term['term']} en entrenamiento de IA, con ejemplo "
            f"y {'1 vacante activa' if n == 1 else f'{n} vacantes activas'} "
            "con referido donde es parte del trabajo."
        )[:160]
        pages[f"glosario/{term['id']}/index.html"] = render_page(
            page_title=f"Qué es {term['term']} en entrenamiento de IA — {site['site_name']}",
            meta_description=meta,
            canonical_path=term_path,
            content_html=term_content,
            active_nav="glosario",
            lang_switch_url="/en/glossary/",
        )
        sitemap_paths.append(term_path)

    # 9. Versión en inglés (Fase 1, P2-4): /en/ — home, jobs, plataformas,
    # calculadora y glosario. Solo roles/plataformas con campos _en
    # (sin _en no se publica la ficha en inglés, pero la de español no
    # se bloquea); las guías no se traducen todavía (Fase 2).
    en_roles = [r for r in open_roles if is_en_ready_role(r)]
    en_platforms = [p for p in sorted_platforms if is_en_ready_platform(p)]
    en_gaps = (
        [r["id"] for r in open_roles if not is_en_ready_role(r)]
        + [p["id"] for p in active_platforms if not is_en_ready_platform(p)]
    )
    en_roles_by_platform: dict[str, list[dict[str, Any]]] = defaultdict(list)
    en_roles_by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for role in en_roles:
        en_roles_by_platform[role["platform_id"]].append(role)
        en_roles_by_type[role["type"]].append(role)
    en_categories: list[tuple[str, str, int]] = sorted(
        [(items[0].get("type_en") or ctype, ctype, len(items))
         for ctype, items in en_roles_by_type.items()],
        key=lambda item: (-item[2], item[0].casefold()),
    )
    en_saved_roles_json = json.dumps(
        {
            role["id"]: {
                "title": role["title"],
                "platform": role["platform"],
                "pay": role_pay_label(role, "en"),
                "location": LOCATION_EN.get(role["location"], role["location"]),
                "schedule": role_schedule_label(role, "en"),
            }
            for role in en_roles
        }, ensure_ascii=False, separators=(",", ":"),
    ).replace("<", r"\u003c")
    en_faq_pay = "Check the posted pay on each vacancy."
    en_top_stat = ""
    if valid_pay_tops:
        en_faq_pay = (f"Posted rates range from {format_currency(min(lower_bounds))} USD "
                      f"to {format_currency(max(valid_pay_tops))} USD per hour.")
        en_top_stat = (
            '<div class="stat-item"><dt class="stat-label">highest pay excluding introductory rates</dt>'
            f'<dd class="stat-value stat-value--pay">{format_currency(max(valid_pay_tops))} USD/hr</dd></div>'
        )

    en_index_tpl = load_template(TEMPLATES_DIR / "en" / "index.html")
    en_empleos_tpl = load_template(TEMPLATES_DIR / "en" / "empleos.html")
    en_plataformas_tpl = load_template(TEMPLATES_DIR / "en" / "plataformas.html")
    en_plataforma_tpl = load_template(TEMPLATES_DIR / "en" / "plataforma.html")
    en_trabajar_tpl = load_template(TEMPLATES_DIR / "en" / "trabajar.html")
    en_calculadora_tpl = load_template(TEMPLATES_DIR / "en" / "calculadora.html")
    en_glosario_tpl = load_template(TEMPLATES_DIR / "en" / "glosario.html")
    en_role_card_tpl = load_template(TEMPLATES_DIR / "en" / "role_card.html")
    en_platform_card_tpl = load_template(TEMPLATES_DIR / "en" / "platform_card.html")

    # 9a. Home en inglés (/en/).
    # La leyenda EN promete "eligible from Mexico": los destacados se
    # filtran a mexico_eligible (checklist #3, 22 dic); los roles solo
    # EC/CO/AR/PE viven en /en/jobs/ y en su página de país, no aquí.
    en_featured_roles = sorted(
        [r for r in en_roles if r.get("mexico_eligible") is True],
        key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
        reverse=True,
    )[:6]
    en_featured_roles_html = "\n".join(
        render_role_card(en_role_card_tpl, r, platform_by_id.get(r["platform_id"]), "en", can_save=True)
        for r in en_featured_roles
    )
    en_home_platforms = en_platforms[:6]
    en_home_platforms_html = "\n".join(
        render_platform_card(en_platform_card_tpl, p, len(en_roles_by_platform.get(p["id"], [])), "en", roles=en_roles_by_platform.get(p["id"], []))
        for p in en_home_platforms
    )
    en_index_content = render_template(
        en_index_tpl,
        {
            "roles_count": str(len(en_roles)),
            "platforms_count": str(len(en_platforms)),
            "top_stat_html": en_top_stat,
            "faq_pay": en_faq_pay,
            "hero_title": "AI training jobs for Latin America",
            "hero_subtitle": "Remote AI training and evaluation roles. Check eligible countries and pay in each listing.",
            "home_bottom_nav_html": home_bottom_nav("en"),
            "home_bottom_nav_css": home_bottom_nav_css,
            "saved_roles_json": en_saved_roles_json,
            "featured_roles_html": en_featured_roles_html,
            "category_chips_html": build_category_chips_en(en_categories),
            "home_platforms_html": en_home_platforms_html,
            "monetization_note": MONETIZATION_NOTE_EN,
        },
    )
    en_index_content += "\n" + build_faq_jsonld(en_faq_pay, "en")
    en_index_content += "\n" + home_roles_jsonld(
        en_featured_roles, site["domain"], "en")
    pages["en/index.html"] = render_page(
        page_title=f"AI training jobs for Latin America — {site['site_name']}",
        meta_description="Remote AI training and evaluation roles. Check eligible countries and pay in each listing.",
        canonical_path="/en/",
        content_html=en_index_content,
        active_nav="inicio",
        lang="en",
        hreflang=hreflang_html("/", "/en/", site["domain"]),
        lang_switch_url="/",
        extra_head_html=build_organization_jsonld(site),
    )
    sitemap_paths.append("/en/")

    en_ranked_roles = [role for role in ranked_roles if is_en_ready_role(role)][:10]
    en_ranked_cards = "\n".join(
        render_role_card(en_role_card_tpl, role, platform_by_id.get(role["platform_id"]), "en")
        for role in en_ranked_roles
    )
    en_rates_path = "/en/best-paying/"
    es_rates_path = "/mejor-pagadas/"
    rates_content = (
        '<section class="page-header"><div class="container">'
        '<h1 class="page-title">Best-paying AI training jobs</h1>'
        '<p class="page-subtitle">Open roles with a referral link, ranked by published hourly pay. '
        'First-week sprint rates are shown on the role and excluded from the ranking.</p>'
        '<p><a href="/en/jobs/">Browse all open roles</a></p></div></section>'
        f'<section class="section"><div class="container"><div class="ledger ledger--standalone">'
        f'{en_ranked_cards}</div></div></section>'
    )
    pages["en/best-paying/index.html"] = render_page(
        page_title=f"Best-paying AI training jobs | {site['site_name']}",
        meta_description="Compare published hourly rates for open AI training jobs with a referral link.",
        canonical_path=en_rates_path,
        content_html=rates_content,
        active_nav="empleos",
        lang="en",
        hreflang=hreflang_html(es_rates_path, en_rates_path, site["domain"]),
        lang_switch_url=es_rates_path,
    )
    sitemap_paths.append(en_rates_path)

    # 9b. Listado de empleos en inglés (/en/jobs/).
    en_grouped_sections: list[str] = []
    en_platforms_with_roles = [p for p in en_platforms if en_roles_by_platform.get(p["id"])]
    en_listed_roles = [
        role for platform in en_platforms_with_roles for role in en_roles_by_platform[platform["id"]]
    ]
    en_mx_roles_count = sum(1 for r in en_listed_roles if r["mexico_eligible"] is True)
    for platform in en_platforms_with_roles:
        p_roles = sorted(
            en_roles_by_platform[platform["id"]],
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        cards_html = "\n".join(render_role_card(en_role_card_tpl, r, platform, "en") for r in p_roles)
        p_logo = render_platform_logo(platform["id"], platform["name"], size=36, lang="en")
        p_count = len(p_roles)
        p_count_label = f"{p_count} role" if p_count == 1 else f"{p_count} roles"
        en_grouped_sections.append(
            f'<section class="platform-group" data-platform-group="{html.escape(platform["name"], quote=True)}">\n'
            f'  <div class="platform-group-header">\n'
            f'    <div class="platform-group-title">\n'
            f'      {p_logo}\n'
            f'      <div>\n'
            f'        <h3><a href="/en/platforms/{html.escape(platform["id"], quote=True)}">{html.escape(platform["name"])}</a></h3>\n'
            f'        <p class="platform-group-meta">{html.escape(platform_range_label(platform, p_roles, "en"))} · {p_count_label}</p>\n'
            f"      </div>\n"
            f"    </div>\n"
            f'    <a class="link-subtle" href="/en/platforms/{html.escape(platform["id"], quote=True)}">View platform</a>\n'
            f"  </div>\n"
            f'  <div class="ledger">\n'
            f"    {cards_html}\n"
            f"  </div>\n"
            f"</section>"
        )
    en_role_platforms = sorted({r["platform"] for r in en_listed_roles}, key=str.casefold)
    en_role_types = sorted(
        {(r.get("type_en") or r["type"], r["type"]) for r in en_listed_roles},
        key=lambda item: item[0].casefold(),
    )
    en_top_pay = max(
        (parse_pay_top(r.get("pay")) or 0.0 for r in en_listed_roles),
        default=0.0,
    )
    en_pay_header_html = (
        '<p class="ledger-total" id="ledger-total" aria-live="polite">'
        f"Up to {format_currency(en_top_pay)} USD/hr · "
        "Hourly rates; first-week rates are shown in each listing. "
        "hours are not guaranteed. "
        '<a href="/como-verificamos/">How do we verify this pay? →</a>'
        "</p>"
    )
    en_empleos_content = render_template(
        en_empleos_tpl,
        {
            "roles_count": str(len(en_listed_roles)),
            "mx_roles_count": str(en_mx_roles_count),
            "platforms_count": str(len(en_platforms)),
            "category_chips_html": build_category_chips_en(en_categories),
            "platform_buttons_html": build_filter_buttons([("", "All")] + [(p, p) for p in en_role_platforms]),
            "difficulty_buttons_html": build_filter_buttons([("", "All")] + [(k, DIFFICULTY_LABELS_EN[k]) for k in VALID_DIFFICULTIES]),
            "pay_buttons_html": build_filter_buttons([
                ("", "All"), ("true", "With posted pay"), ("false", "Without posted pay"),
            ]),
            "minpay_buttons_html": build_filter_buttons([
                ("", "All"),
                ("10", "From $10/hr"), ("15", "From $15/hr"),
                ("20", "From $20/hr"), ("30", "From $30/hr"),
            ]),
            "noexp_buttons_html": build_filter_buttons([
                ("", "All"), ("true", "No experience only"),
            ]),
            "type_buttons_html": build_filter_buttons([("", "All")] + [(es, en) for en, es in en_role_types]),
            "grouped_roles_html": "\n".join(en_grouped_sections),
            "pay_header_html": en_pay_header_html,
        },
    )
    pages["en/jobs/index.html"] = render_page(
        page_title=f"Open jobs — {site['site_name']}",
        meta_description=(
            f"{len(en_listed_roles)} open AI training roles in {len(en_platforms_with_roles)} "
            f"platforms. {en_mx_roles_count} of {len(en_listed_roles)} are listed as eligible from Mexico."
        ),
        canonical_path="/en/jobs/",
        content_html=en_empleos_content,
        active_nav="empleos",
        lang="en",
        hreflang=hreflang_html("/empleos/", "/en/jobs/", site["domain"]),
        lang_switch_url="/empleos/",
        extra_head_html=empleos_listado_jsonld(en_listed_roles, site["domain"], "en"),
    )
    sitemap_paths.append("/en/jobs/")

    # 9c. Páginas individuales de rol en inglés (/en/jobs/<slug>/).
    for role in en_roles:
        platform = platform_by_id.get(role["platform_id"])
        same_platform = [
            r for r in en_roles_by_platform.get(role["platform_id"], [])
            if r["id"] != role["id"]
        ]
        same_type = [
            r for r in en_roles_by_type.get(role["type"], [])
            if r["id"] != role["id"] and r["platform_id"] != role["platform_id"]
        ]
        related_roles = sorted(
            same_platform + same_type,
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )[:3]
        related_posts = [
            p for p in posts_en if p.get("platform") == role["platform_id"]
        ][:3]
        test_prep_html = ""
        if platform and platform.get("test_prep_en"):
            guide_slug = platform.get("test_prep_guide")
            guide_post = next((p for p in posts_en if p["slug"] == guide_slug), None)
            if guide_post is None:
                raise ValueError(
                    f"la guía de preparación '{guide_slug}' de {platform['id']} "
                    "no existe en data/posts_en/"
                )
            items = "".join(
                f"<li>{html.escape(bullet)}</li>" for bullet in platform["test_prep_en"]
            )
            test_prep_html = (
                '<section class="detail-related" aria-labelledby="titulo-prueba">'
                '<h2 id="titulo-prueba">What to expect in the assessment</h2>'
                f"<ul>{items}</ul>"
                f'<p>Full guide: <a href="/en/guides/{html.escape(guide_slug, quote=True)}">'
                f"{html.escape(guide_post['title'])}</a></p>"
                "</section>"
            )
        role_content = render_role_detail(
            empleo_tpl, role, platform, related_roles, related_posts, site["domain"],
            test_prep_html, apply_steps_html(platform, "en"), "en",
            country_roles_html_text=country_roles_html(
                role, en_roles, platform_by_id, "en"),
            learn_html_text=glossary_learn_html(
                role, glossary, {r["id"]: r for r in open_roles}, platform_by_id, "en"),
            cross_platform_html_text=cross_platform_roles_html(
                role, en_roles, platform_by_id, "en"),
            referral_count=sum(1 for r in open_roles if has_referral(r, platform_by_id.get(r["platform_id"]))),
            total_ai_count=len(open_roles),
            eligibility_open_roles=en_roles,
            comparison_roles=open_roles,
            platform_by_id=platform_by_id,
        )
        pages[f"en/jobs/{role['id']}/index.html"] = render_page(
            page_title=build_role_page_title(role, site['site_name'], "en"),
            meta_description=build_role_meta_description(role, "en"),
            canonical_path=f"/en/jobs/{role['id']}/",
            content_html=role_content,
            active_nav="empleos",
            lang="en",
            hreflang=hreflang_html(f"/empleos/{role['id']}/", f"/en/jobs/{role['id']}/", site["domain"]),
            lang_switch_url=f"/empleos/{role['id']}/",
        )
        sitemap_paths.append(f"/en/jobs/{role['id']}/")

    # 9d. Directorio de plataformas en inglés (/en/platforms/).
    en_all_platform_cards_html = "\n".join(
        render_platform_card(en_platform_card_tpl, p, len(en_roles_by_platform.get(p["id"], [])), "en", roles=en_roles_by_platform.get(p["id"], []))
        for p in en_platforms
    )
    en_plataformas_content = render_template(
        en_plataformas_tpl,
        {
            "platforms_count": str(len(en_platforms)),
            "roles_count": str(len(en_roles)),
            "platform_cards_html": en_all_platform_cards_html,
            "pay_terms_table_html": pay_terms_table_html(en_platforms, "en"),
        },
    )
    pages["en/platforms/index.html"] = render_page(
        page_title=f"Platform directory — {site['site_name']}",
        meta_description=(
            f"Directory of {len(en_platforms)} AI training platforms: pay range, "
            "focus, eligibility from Mexico, and open roles."
        ),
        canonical_path="/en/platforms/",
        content_html=en_plataformas_content,
        active_nav="plataformas",
        lang="en",
        hreflang=hreflang_html("/plataformas/", "/en/platforms/", site["domain"]),
        lang_switch_url="/plataformas/",
        extra_head_html=(
            build_platforms_itemlist_jsonld(en_platforms, site["domain"], "en")
            + "\n"
            + build_breadcrumb_jsonld(
                [("Home", "/en/"), ("Platforms", "/en/platforms/")],
                site["domain"],
            )
        ),
    )
    sitemap_paths.append("/en/platforms/")

    # 9e. Páginas individuales de plataforma en inglés (/en/platforms/<id>).
    for platform in en_platforms:
        pid = platform["id"]
        p_roles = sorted(
            en_roles_by_platform.get(pid, []),
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        mx = platform["mexico_eligible"]
        eligibility_label = "Accepts Mexico" if mx is True else "Eligibility not confirmed"
        eligibility_class = "badge badge--sencilla" if mx is True else "badge badge--media"
        target_url = platform_target_url(platform)

        notes_html = ""
        if platform.get("notes_en"):
            notes_html = (
                '<div class="detail-notes">'
                "<h2>What to know before applying</h2>"
                f"<p>{html.escape(platform['notes_en'])}</p>"
                "</div>"
            )

        if p_roles:
            p_roles_html = (
                '<div class="ledger ledger--standalone">\n'
                + "\n".join(render_role_card(en_role_card_tpl, r, platform, "en") for r in p_roles)
                + "\n</div>"
            )
        else:
            p_roles_html = (
                '<div class="empty-state">'
                "<p>We have no individual roles listed for this platform today, "
                "but you can sign up and check its projects directly on its official board.</p>"
                f'<a class="btn btn--primary" href="{html.escape(target_url, quote=True)}" '
                'target="_blank" rel="noopener">Go to the platform</a>'
                "</div>"
            )

        p_content = render_template(
            en_plataforma_tpl,
            {
                "id": pid,
                "name": platform["name"],
                "logo_html": render_platform_logo(pid, platform["name"], size=56, lang="en", eager=True),
                "pay_range": platform_range_label(platform, p_roles, "en"),
                "focus": platform.get("focus_en") or platform["focus"],
                "eligibility_label": eligibility_label,
                "eligibility_class": eligibility_class,
                "target_url": target_url,
                "website_url": platform["website"],
                "notes_html": notes_html,
                "roles_count": str(len(p_roles)),
                "roles_html": p_roles_html,
                "quick_html": platform_quick_html(platform, p_roles, "en"),
                "pay_stats_html": pay_stats_html(
                    pay_stats_from_roles(p_roles), "en", heading=True
                ),
                "pay_terms_html": pay_terms_html(platform, "en"),
                "trust_html": platform_trust_html(platform, len(p_roles), "en"),
            },
        )
        # JSON-LD FAQPage con las mismas preguntas visibles de la ficha.
        p_content += "\n" + build_platform_faq_jsonld(platform, len(p_roles), "en")
        # JSON-LD BreadcrumbList (misma ruta que el breadcrumb visible).
        p_content += "\n" + build_breadcrumb_jsonld(
            [
                ("Home", "/en/"),
                ("Platforms", "/en/platforms/"),
                (platform["name"], f"/en/platforms/{pid}"),
            ],
            site["domain"],
        )
        pages[f"en/platforms/{pid}.html"] = render_page(
            page_title=f"{platform['name']} — {site['site_name']}",
            meta_description=build_platform_meta_description(platform, len(p_roles), "en"),
            canonical_path=f"/en/platforms/{pid}",
            content_html=p_content,
            active_nav="plataformas",
            lang="en",
            hreflang=hreflang_html(f"/plataformas/{pid}", f"/en/platforms/{pid}", site["domain"]),
            lang_switch_url=f"/plataformas/{pid}",
        )
        sitemap_paths.append(f"/en/platforms/{pid}")

    # 9h. Páginas programáticas EN «Work at [Platform] from Mexico»
    # (/en/work-at-<id>-from-mexico/). Espejo de la sección 4b: mismas
    # plantillas EN, fechas y enlaces internos /en/. Sin página de país
    # /en/mexico/: el breadcrumb visible y el JSON-LD van por
    # Home > Platforms. Solo plataformas con campos _en (hoy las 22).
    for platform in en_platforms:
        pid = platform["id"]
        p_roles = sorted(
            en_roles_by_platform.get(pid, []),
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
        mx = platform["mexico_eligible"]
        eligibility_label = "Accepts Mexico" if mx is True else "Eligibility not confirmed"
        eligibility_class = "badge badge--sencilla" if mx is True else "badge badge--media"
        target_url = platform_target_url(platform)

        notes_html = ""
        if platform.get("notes_en"):
            notes_html = (
                '<div class="detail-notes">'
                "<h2>What to know before applying</h2>"
                f"<p>{html.escape(platform['notes_en'])}</p>"
                "</div>"
            )

        if p_roles:
            p_roles_html = (
                '<div class="ledger ledger--standalone">\n'
                + "\n".join(render_role_card(en_role_card_tpl, r, platform, "en") for r in p_roles)
                + "\n</div>"
            )
        else:
            p_roles_html = (
                '<div class="empty-state">'
                "<p>We have no individual roles listed for this platform today, "
                "but you can sign up and check its projects directly on its official board.</p>"
                f'<a class="btn btn--primary" href="{html.escape(target_url, quote=True)}" '
                'target="_blank" rel="noopener">Go to the platform</a>'
                "</div>"
            )

        blocks = trabajar_page_blocks(platform, p_roles, "en")
        es_slug = trabajar_slug(pid, "es")
        en_slug = trabajar_slug(pid, "en")
        t_content = render_template(
            en_trabajar_tpl,
            {
                "id": pid,
                "name": platform["name"],
                "logo_html": render_platform_logo(pid, platform["name"], size=56, lang="en", eager=True),
                "pay_range": platform_range_label(platform, p_roles, "en"),
                "focus": platform.get("focus_en") or platform["focus"],
                "eligibility_label": eligibility_label,
                "eligibility_class": eligibility_class,
                "target_url": target_url,
                "website_url": platform["website"],
                "platform_url": f"/en/platforms/{pid}",
                "notes_html": notes_html,
                "eligibility_html": blocks["eligibility_html"],
                "pay_stats_html": pay_stats_html(
                    pay_stats_from_roles(p_roles), "en", heading=True
                ),
                "declared_pay_html": blocks["declared_pay_html"],
                "apply_steps_html": apply_steps_html(platform, "en"),
                "pay_terms_html": pay_terms_html(platform, "en"),
                "roles_count": str(len(p_roles)),
                "roles_html": p_roles_html,
                "semaforo_note_html": blocks["semaforo_note_html"],
                "trust_html": platform_trust_html(platform, len(p_roles), "en"),
            },
        )
        # JSON-LD FAQPage con las mismas preguntas visibles de la ficha.
        t_content += "\n" + build_platform_faq_jsonld(platform, len(p_roles), "en")
        # JSON-LD BreadcrumbList (misma ruta que el breadcrumb visible).
        t_content += "\n" + build_breadcrumb_jsonld(
            [
                ("Home", "/en/"),
                ("Platforms", "/en/platforms/"),
                (platform["name"], f"/en/{en_slug}/"),
            ],
            site["domain"],
        )
        en_canonical_path = f"/en/{en_slug}/"
        sitemap_paths.append(en_canonical_path)
        pages[f"en/{en_slug}/index.html"] = render_page(
            page_title=f"Work at {platform['name']} from Mexico — {site['site_name']}",
            meta_description=build_trabajar_meta_description(platform, len(p_roles), "en"),
            canonical_path=en_canonical_path,
            content_html=t_content,
            active_nav="",
            lang="en",
            hreflang=hreflang_html(f"/{es_slug}/", en_canonical_path, site["domain"]),
            lang_switch_url=f"/{es_slug}/",
        )

    # 9f. Calculadora en inglés (/en/calculator/).
    en_role_rows_html, en_unpaid_roles_html = build_calculator_role_rows(
        en_roles, platform_by_id, "en"
    )
    en_platform_rows_html, en_other_platforms_html = build_calculator_platform_rows(
        en_platforms, "en"
    )
    en_calc_content = render_template(
        en_calculadora_tpl,
        {
            "roles_count": str(len([r for r in en_roles if parse_pay_range(r.get("pay")) is not None])),
            "platforms_count": str(len([p for p in en_platforms if parse_pay_range(p.get("pay_range")) is not None])),
            "currency_options_html": currency_options_html,
            "default_monthly": format_currency(calc_default_monthly or 0),
            "rate_date": format_date_en(rates["date"]),
            "rate_source": html.escape(rates["source"]),
            "role_rows_html": en_role_rows_html,
            "unpaid_roles_html": en_unpaid_roles_html,
            "platform_rows_html": en_platform_rows_html,
            "other_platforms_html": en_other_platforms_html,
            "net_default_html": net_breakdown_html(calc_default_monthly or 0, "paypal", 4.33, "en"),
        },
    )
    pages["en/calculator/index.html"] = render_page(
        page_title=f"Pay calculator: how much would you earn training AI? — {site['site_name']}",
        meta_description=(
            "Calculate how much you'd earn training AI: pick your hourly pay and "
            "hours per week and see the monthly estimate in USD and your currency."
        ),
        canonical_path="/en/calculator/",
        content_html=en_calc_content,
        active_nav="calculadora",
        lang="en",
        hreflang=hreflang_html("/calculadora/", "/en/calculator/", site["domain"]),
        lang_switch_url="/calculadora/",
    )
    sitemap_paths.append("/en/calculator/")

    # 9f2. Mapa de Compatibilidad en inglés (/en/compatibility/).
    en_compat_items_html = "\n".join(
        compat_role_card_html(
            role_card_tpl, r, platform_by_id.get(r["platform_id"]), "en"
        )
        for r in sorted(
            en_roles,
            key=lambda r: (parse_pay_top(r.get("pay")) or 0.0, r["first_seen"]),
            reverse=True,
        )
    )
    en_compat_content = render_template(
        en_compat_tpl,
        {
            "roles_count": str(len(en_roles)),
            "experiencia_question_html": compat_question_html(
                "experiencia",
                [("", "Any"), ("sin", "No previous experience"), ("con", "With experience")],
                "Do you have previous experience training AI?",
            ),
            "area_question_html": compat_question_html(
                "area",
                [("", "Any")] + [(t, t_en) for t, t_en in compat_areas],
                "Which area are you strongest in?",
            ),
            "dificultad_question_html": compat_question_html(
                "dificultad",
                [("sencilla", "Easy"), ("media", "Medium"), ("alta", "Advanced")],
                "What is the hardest difficulty you want to see?",
                default="alta",
            ),
            "compat_items_html": en_compat_items_html,
        },
    )
    pages["en/compatibility/index.html"] = render_page(
        page_title=f"Profile compatibility map: which AI roles fit you? — {site['site_name']}",
        meta_description=(
            "Answer 3 questions about your profile and see which AI "
            "training roles fit you best, with the reason for each one. "
            "Documented data only."
        ),
        canonical_path="/en/compatibility/",
        content_html=en_compat_content,
        active_nav="compatibilidad",
        lang="en",
        hreflang=hreflang_html("/compatibilidad/", "/en/compatibility/", site["domain"]),
        lang_switch_url="/compatibilidad/",
    )
    sitemap_paths.append("/en/compatibility/")

    # 9f3. Simulador de pruebas/entrevistas en inglés (/en/simulator/).
    simulador_posts_en_by_slug = {p["slug"]: p for p in posts_en}
    en_simulador_content = render_template(
        en_simulador_tpl,
        {
            "rubrica_ejercicio_html": simulador_rubrica_html("en"),
            "golden_ejercicio_html": simulador_golden_html("en"),
            "entrevista_tarjetas_html": simulador_tarjetas_html(
                simulador_platforms_by_id, simulador_posts_en_by_slug, "en"
            ),
        },
    )
    pages["en/simulator/index.html"] = render_page(
        page_title=f"AI test and interview simulator — {site['site_name']}",
        meta_description=(
            "Practice before you apply: score answers with a rubric, "
            "write your golden response, and rehearse each platform's "
            "interview."
        ),
        canonical_path="/en/simulator/",
        content_html=en_simulador_content,
        active_nav="simulador",
        lang="en",
        hreflang=hreflang_html("/simulador/", "/en/simulator/", site["domain"]),
        lang_switch_url="/simulador/",
    )
    sitemap_paths.append("/en/simulator/")

    # 9f4. Índice de Saturación y Ritmo en inglés (/en/saturation/).
    # Mismo índice que /saturacion/ (mismo dataset: open_roles), traducido.
    en_saturacion_content = render_template(
        en_saturacion_tpl,
        {
            "total_roles": str(len(open_roles)),
            "plataformas_con_roles": str(
                sum(1 for f in saturacion_filas if f["roles_abiertos"] > 0)
            ),
            "plataformas_total": str(len(saturacion_filas)),
            "ventana_inicio": format_date_en(ventana_inicio_iso),
            "ventana_fin": format_date_en(saturacion_hoy.isoformat()),
            "ventana_dias": str(ventana_dias),
            "filas_html": saturacion_filas_html(saturacion_filas, "en"),
        },
    )
    pages["en/saturation/index.html"] = render_page(
        page_title=f"Platform saturation and project pace index — {site['site_name']}",
        meta_description=(
            "Per platform: open roles published on TrabajaIA, how many are "
            "new in the last 30 days, and when the most recent one was "
            "published."
        ),
        canonical_path="/en/saturation/",
        content_html=en_saturacion_content,
        active_nav="saturacion",
        lang="en",
        hreflang=hreflang_html("/saturacion/", "/en/saturation/", site["domain"]),
        lang_switch_url="/saturacion/",
    )
    sitemap_paths.append("/en/saturation/")

    # 9f5. Calculadora de Poder Adquisitivo Local en inglés
    # (/en/purchasing-power/). Misma foto fechada de precios de Gangaka
    # (en MXN) y misma lógica de neto; solo roles con campos _en.
    en_pap_context = poder_adquisitivo_context(
        en_roles, platform_by_id, snapshot_products, rates,
        snapshot["snapshot_date"], "en",
    )
    en_pap_content = render_template(en_poder_adquisitivo_tpl, en_pap_context)
    pages["en/purchasing-power/index.html"] = render_page(
        page_title=f"Purchasing power calculator: what does your work buy you? — {site['site_name']}",
        meta_description=(
            "Pick an AI training role and your hours per week, see your "
            "monthly net income, and which verified Gangaka products that "
            "income covers."
        ),
        canonical_path="/en/purchasing-power/",
        content_html=en_pap_content,
        active_nav="poder_adquisitivo",
        lang="en",
        hreflang=hreflang_html("/poder-adquisitivo/", "/en/purchasing-power/", site["domain"]),
        lang_switch_url="/poder-adquisitivo/",
    )
    sitemap_paths.append("/en/purchasing-power/")

    # 9g. Glosario en inglés (/en/glossary/): solo términos con _en;
    # con guías relacionadas en /en/guides/ (Fase 2).
    en_glossary = [
        t for t in glossary
        if t.get("term_en") and t.get("definition_en") and t.get("example_en")
    ]
    en_glossary_sorted = sorted(en_glossary, key=lambda t: (t.get("term_en") or t["term"]).casefold())
    en_roles_by_id = {r["id"]: r for r in en_roles}
    posts_en_by_slug = {p["slug"]: p for p in posts_en}
    en_terms_html = "\n".join(
        render_glossary_term(t, en_roles_by_id, posts_en_by_slug, "en") for t in en_glossary_sorted
    )
    en_index_items: list[str] = []
    en_seen_letters: set[str] = set()
    for term in en_glossary_sorted:
        letter = (term.get("term_en") or term["term"])[0].upper()
        if letter in en_seen_letters:
            continue
        en_seen_letters.add(letter)
        en_index_items.append(
            f'<li><a href="#{html.escape(term["id"], quote=True)}">{html.escape(letter)}</a></li>'
        )
    en_glosario_content = render_template(
        en_glosario_tpl,
        {
            "terms_count": str(len(en_glossary_sorted)),
            "index_html": "\n".join(en_index_items),
            "terms_html": en_terms_html,
            "contact_email": contact_email,
        },
    )
    pages["en/glossary/index.html"] = render_page(
        page_title=f"Glossary of AI training terms — {site['site_name']}",
        meta_description=(
            "What RLHF, rubric, red teaming, SME, annotation, and the other "
            "AI training vacancy terms mean, explained in plain English."
        ),
        canonical_path="/en/glossary/",
        content_html=en_glosario_content,
        active_nav="glosario",
        lang="en",
        hreflang=hreflang_html("/glosario/", "/en/glossary/", site["domain"]),
        lang_switch_url="/glosario/",
    )
    sitemap_paths.append("/en/glossary/")


    for path, content in pages.items():
        if RAW_TOKEN_RE.search(content) or ESC_TOKEN_RE.search(content):
            raise ValueError(f"Variable de plantilla sin resolver en {path}")

    if check_only:
        drafts_text = (
            f" ({drafts} borrador{'es' if drafts != 1 else ''})" if drafts else ""
        )
        en_pages = sum(1 for p in pages if p.startswith("en/"))
        gaps_text = (
            f" Aviso: sin _en (no aparecen en /en/): {', '.join(en_gaps)}."
            if en_gaps else ""
        )
        print(
            f"Validación correcta: {len(open_roles)} roles abiertos, "
            f"{len(active_platforms)} plataformas activas, tasas del {rates['date']} "
            f"({len(rates['rates'])} monedas), {len(posts)} guías{drafts_text}, "
            f"{len(pages)} páginas listas para generar "
            f"({len(pages) - en_pages} en español + {en_pages} en inglés).{gaps_text}"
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
        extra_head_html='<meta name="robots" content="noindex, follow">',
    )

    # Las fichas históricas permanecen accesibles sin marcado JobPosting
    # ni enlaces de postulación. Los listados se construyen con open_roles.
    for role in closed_roles:
        es_path = f"/empleos/{role['id']}/"
        en_path = f"/en/jobs/{role['id']}/"
        has_en = is_en_ready_role(role)
        for lang, path in ([("es", es_path), ("en", en_path)] if has_en else [("es", es_path)]):
            en = lang == "en"
            status = "Closed listing" if en else "Vacante cerrada"
            reason = (role.get("closed_reason_en") or role["closed_reason"]) if en else role["closed_reason"]
            summary = (role.get("summary_en") or role["summary"]) if en else role["summary"]
            date_iso = role["closed_on"] or role["last_verified"]
            date_label = format_date_en(date_iso) if en else format_date_es(date_iso)
            verified = "Closure verified on" if en else "Cierre verificado el"
            source_label = "View original listing" if en else "Ver el anuncio original"
            content = (
                '<section class="page-header" data-job-status="closed"><div class="container">'
                f'<h1 class="page-title">{html.escape(role["title"])}</h1>'
                f'<p class="page-subtitle"><strong>{html.escape(reason)}</strong></p>'
                f'<p>{verified} <time datetime="{date_iso}">{html.escape(date_label)}</time>.</p>'
                f'<p>{html.escape(summary)}</p>'
                f'<p><a href="{html.escape(role["url"], quote=True)}" rel="noopener">'
                f'{source_label}</a></p></div></section>'
            )
            pages[f"{path.strip('/')}/index.html"] = render_page(
                page_title=f"{status} · {role['title']} | {site['site_name']}",
                meta_description=f"{status}. {reason} {verified} {date_label}.",
                canonical_path=path,
                content_html=content,
                active_nav="empleos",
                lang=lang,
                hreflang=hreflang_html(es_path, en_path, site["domain"]) if has_en else "",
                lang_switch_url=(es_path if en else en_path) if has_en else None,
            )
            # Sin sitemap: la ficha cerrada responde 301 a su plataforma
            # (ver _redirects); listarla desperdicia rastreo y Search
            # Console la reporta como «página con redirección».

    # lastmod global: la última verificación o modificación del catálogo.
    _role_dates = [
        d for r in open_roles + closed_roles
        for d in (r.get("last_verified"), r.get("first_seen"), r.get("closed_on"))
        if is_valid_date(d)
    ]
    lastmod = max(_role_dates) if _role_dates else hoy_mexico().isoformat()
    per_path_lastmod: dict[str, str] = dict(legit_lastmod)
    for role in open_roles + closed_roles:
        role_date = max(role.get("closed_on") or "", role.get("last_verified") or role["first_seen"])
        if is_valid_date(role_date):
            per_path_lastmod[f"/empleos/{role['id']}/"] = role_date
            per_path_lastmod[f"/en/jobs/{role['id']}/"] = role_date
    for post in posts:
        pdate = str(post.get("updated") or post.get("date") or "")
        if is_valid_date(pdate):
            per_path_lastmod[f"/guias/{post['slug']}"] = pdate
    for post_en in posts_en:
        pdate = str(post_en.get("updated") or post_en.get("date") or "")
        if is_valid_date(pdate):
            per_path_lastmod[f"/en/guides/{post_en['slug']}"] = pdate
    for noticia in published_noticias:
        per_path_lastmod[f"/noticias/{noticia['slug']}/"] = noticia["updated"]
    if published_noticias:
        per_path_lastmod["/noticias/"] = max(n["updated"] for n in published_noticias)
    # Semana 1 poda e higiene SEO: mantener en sitemap solo las ~200–280 URLs
    # fuertes (sin borrar ningún archivo ni página del build).
    _SEMANA1_CORE_PATHS = {
        "/", "/mexico/", "/colombia/", "/argentina/", "/ecuador/", "/peru/",
        "/paises/", "/empleos-latam/", "/mejor-pagadas/", "/contratando/",
        "/como-verificamos/", "/metodologia/", "/es-legitima/", "/indice-ia/", "/calculadora/",
        "/privacidad/", "/por-pago/", "/areas/", "/cobrar-usd-latam/", "/descubre/",
    }

    _closed_paths = {
        f"/empleos/{r['id']}/" for r in closed_roles
    } | {f"/en/jobs/{r['id']}/" for r in closed_roles}

    def _is_semana1_indexable(path: str) -> bool:
        if path in _closed_paths:
            return False
        if path in _SEMANA1_CORE_PATHS:
            return True
        if path.startswith("/empleos/"):
            return True
        if path == "/plataformas/":
            return True
        if path.startswith("/plataformas/") and path.count("/") == 2:
            return True
        if path.startswith(("/guias/", "/comparativas/", "/categorias/", "/alternativas/")):
            return True
        return False

    pruned_paths = {p for p in sitemap_paths if not _is_semana1_indexable(p)}
    sitemap_paths = [p for p in sitemap_paths if _is_semana1_indexable(p)]
    for _p in pruned_paths:
        _rel = _p.lstrip("/")
        if _rel.endswith("/"):
            _candidates = [f"{_rel}index.html"]
        elif _rel == "":
            _candidates = ["index.html"]
        else:
            _candidates = [f"{_rel}/index.html", f"{_rel}.html", _rel]
        for _cand in _candidates:
            if _cand in pages and isinstance(pages[_cand], str):
                pages[_cand] = re.sub(
                    r'<meta\s+name="robots"\s+content="[^"]*">',
                    '<meta name="robots" content="noindex, follow">',
                    pages[_cand],
                    count=1,
                    flags=re.I,
                )
    sitemap_xml = build_sitemap(site["domain"], sitemap_paths, lastmod, per_path_lastmod=per_path_lastmod)
    # Sitemap temporal de purga: todas las URLs HTML noindex fuera del sitemap
    # principal (excluyendo 404.html y /embed/) para forzar recrawl en GSC.
    _sitemap_set = set(sitemap_paths)
    purge_paths: list[str] = []
    for _rel, _content in pages.items():
        if not isinstance(_content, str) or not _rel.endswith(".html"):
            continue
        if _rel == "404.html" or _rel.startswith("embed/"):
            continue
        if not re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', _content, re.I):
            continue
        _url_path = "/" if _rel == "index.html" else "/" + _rel.removesuffix("index.html")
        if _url_path not in _sitemap_set:
            purge_paths.append(_url_path)
    sitemap_purga_xml = build_sitemap(
        site["domain"], sorted(set(purge_paths)), lastmod, per_path_lastmod=per_path_lastmod
    )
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
        (tmp_dir / "sitemap-purga.xml").write_text(sitemap_purga_xml, encoding="utf-8")
        (tmp_dir / "robots.txt").write_text(robots_txt, encoding="utf-8")
        (tmp_dir / "manifest.webmanifest").write_text(
            build_manifest(site), encoding="utf-8")
        (tmp_dir / "_headers").write_text(build_headers(), encoding="utf-8")
        # 301 forzado (301!) para vacantes cerradas: sin «!» Pages sirve
        # el HTML estático de la ficha cerrada y el 301 nunca aplica
        redirect_lines = [
            "# Semana 1 higiene SEO: vacantes cerradas -> hub de plataforma (301)"
        ]
        for cr in closed_roles:
            pid = str(cr.get("platform_id") or "").strip()
            rid = str(cr.get("id") or "").strip()
            if pid and rid:
                redirect_lines.append(f"/empleos/{rid}/ /plataformas/{pid}/ 301!")
                redirect_lines.append(f"/empleos/{rid} /plataformas/{pid}/ 301!")
                redirect_lines.append(f"/en/jobs/{rid}/ /en/platforms/{pid}/ 301!")
        (tmp_dir / "_redirects").write_text("\n".join(redirect_lines) + "\n", encoding="utf-8")
        # _worker.js: Direct Upload no procesa _headers; el Worker sí
        # aplica las cabeceras en vivo (ver src/worker/_worker.js).
        if WORKER_FILE.is_file():
            _worker_src = WORKER_FILE.read_text(encoding="utf-8")
            _closed_map = {}
            for _cr in closed_roles:
                _pid = str(_cr.get("platform_id") or "").strip()
                _rid = str(_cr.get("id") or "").strip()
                if _pid and _rid:
                    _closed_map[f"/empleos/{_rid}/"] = f"/plataformas/{_pid}/"
                    _closed_map[f"/empleos/{_rid}"] = f"/plataformas/{_pid}/"
                    _closed_map[f"/en/jobs/{_rid}/"] = f"/en/platforms/{_pid}/"
            _worker_src = _worker_src.replace(
                "/*__CLOSED_REDIRECTS__*/ {}",
                json.dumps(_closed_map, ensure_ascii=False, sort_keys=True),
            )
            (tmp_dir / "_worker.js").write_text(_worker_src, encoding="utf-8")
        (tmp_dir / "feed.xml").write_text(feed_xml, encoding="utf-8")
        noticias_feed_path = tmp_dir / "noticias" / "feed.xml"
        noticias_feed_path.parent.mkdir(parents=True, exist_ok=True)
        noticias_feed_path.write_text(noticias_feed_xml, encoding="utf-8")
        (tmp_dir / "top10.xml").write_text(top10_feed_xml, encoding="utf-8")
        (tmp_dir / "vacantes.json").write_text(
            build_vacantes_json(site["domain"], open_roles, platform_by_id),
            encoding="utf-8")
        for feed_slug, feed_content in landing_feeds.items():
            (tmp_dir / f"{feed_slug}.xml").write_text(feed_content, encoding="utf-8")
        for reminder_slug, reminder_ics in landing_reminders.items():
            (tmp_dir / f"recordatorio-{reminder_slug}.ics").write_text(
                reminder_ics, encoding="utf-8", newline="")
        # Artefactos del índice de pagas (JSON + 2 CSV + llms.txt). Se
        # escriben en el directorio temporal, no en out_dir: la publicación
        # atómica reemplazaría site/ y borraría lo escrito antes. El HTML
        # de /indice-ia/ ya quedó en pages["indice-ia/index.html"].
        write_indice_ia_artifacts(tmp_dir, index_data)
        for feed_slug, feed_content in area_feeds.items():
            feed_path = tmp_dir / "categorias" / feed_slug / "feed.xml"
            feed_path.parent.mkdir(parents=True, exist_ok=True)
            feed_path.write_text(feed_content, encoding="utf-8")
        for feed_slug, feed_content in platform_feeds.items():
            feed_path = tmp_dir / "plataformas" / feed_slug / "feed.xml"
            feed_path.parent.mkdir(parents=True, exist_ok=True)
            feed_path.write_text(feed_content, encoding="utf-8")

        shutil.copy2(STYLES_FILE, tmp_dir / "main.css")
        shutil.copy2(JS_FILE, tmp_dir / "main.js")
        shutil.copy2(SRC_DIR / "styles" / "comunidad.css", tmp_dir / "comunidad.css")
        shutil.copy2(TEMPLATES_DIR / "comunidad.js", tmp_dir / "comunidad.js")
        shutil.copy2(SRC_DIR / "styles" / "mi-cuenta.css", tmp_dir / "mi-cuenta.css")
        shutil.copy2(TEMPLATES_DIR / "cuenta-core.js", tmp_dir / "cuenta-core.js")
        shutil.copy2(TEMPLATES_DIR / "mi-cuenta.js", tmp_dir / "mi-cuenta.js")
        if FAVICON_FILE.is_file():
            shutil.copy2(FAVICON_FILE, tmp_dir / "favicon.svg")

        if HERO_FILE.is_file():
            shutil.copy2(HERO_FILE, tmp_dir / "hero.webp")

        if OG_IMAGE_FILE.is_file():
            shutil.copy2(OG_IMAGE_FILE, tmp_dir / "og-image.jpg")
        # OG dinámica fechada: si no se puede generar, se sirve la de
        # marca con ese nombre para no dejar un og:image roto.
        if not write_og_top_image(
            tmp_dir / og_top_name, _og_threshold,
            sum(1 for r in open_roles if has_referral(r, platform_by_id.get(r["platform_id"]))),
            format_date_es(last_updated) if last_updated else "sin datos",
        ) and OG_IMAGE_FILE.is_file():
            shutil.copy2(OG_IMAGE_FILE, tmp_dir / og_top_name)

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

        noticias_assets_dir = ASSETS_DIR / "noticias"
        if noticias_assets_dir.is_dir():
            dest_noticias_assets = tmp_dir / "assets" / "noticias"
            dest_noticias_assets.mkdir(parents=True, exist_ok=True)
            for image_file in noticias_assets_dir.iterdir():
                if image_file.is_file() and image_file.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    shutil.copy2(image_file, dest_noticias_assets / image_file.name)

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
