"""Normalización, deduplicación, validación por esquema y cuarentena de roles ATS."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from jsonschema import Draft202012Validator

from sync_vacancies import (  # type: ignore[import-not-found]
    PAY_FLOOR_EASY_HOURLY,
    PAY_FLOOR_HOURLY,
    derive_difficulty,
    norm_name,
    parse_pay,
    slugify,
)

from . import ROOT_DIR
from .collectors import RawATSJob
from .registry import effective_mode

DEFAULT_ROLES_SCHEMA_PATH = ROOT_DIR / "data" / "schemas" / "roles.schema.json"

INDEX_ONLY_PATHS = ("", "/", "/jobs", "/jobs/", "/careers", "/careers/")


def canonical_url(url: str) -> str:
    """Normaliza una URL quitando parámetros UTM/tracking y slash final."""
    parsed = urlparse((url or "").strip())
    kept = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in ("gh_src", "lever-source")
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            path,
            "",
            urlencode(kept),
            "",
        )
    )


def dedup_keys(role_like: dict[str, Any] | RawATSJob) -> tuple[str, str, tuple[str, str, str]]:
    """Devuelve las tres llaves de deduplicación: id, URL canónica y (plataforma, título, ubicación)."""
    if isinstance(role_like, RawATSJob):
        rid = build_role_id(role_like.title, role_like.platform_id)
        url_key = canonical_url(role_like.url)
        triple = (role_like.platform_id, norm_name(role_like.title), norm_name(role_like.location))
        return rid, url_key, triple
    rid = str(role_like.get("id") or "")
    url_key = canonical_url(str(role_like.get("url") or ""))
    triple = (
        str(role_like.get("platform_id") or ""),
        norm_name(str(role_like.get("title") or "")),
        norm_name(str(role_like.get("location") or "")),
    )
    return rid, url_key, triple


def build_role_id(title: str, platform_id: str) -> str:
    """Construye un ID estable acorde a `^[a-z0-9]+(-[a-z0-9]+)*$`."""
    base = slugify(title) or "role"
    plat = slugify(platform_id)
    if base.endswith(f"-{plat}") or base == plat:
        return base
    return f"{base}-{plat}"


def _derive_role_type(title: str, desc: str) -> str:
    text = f"{title} {desc}".lower()
    if any(k in text for k in ("spanish", "español", "linguist", "lingüíst")):
        return "Evaluación en español"
    if any(k in text for k in ("code", "coding", "python", "software")):
        return "Evaluación de código"
    if any(k in text for k in ("math", "stem", "physics", "chemistry", "biology")):
        return "Especialista STEM"
    if any(k in text for k in ("rubric", "rúbrica")):
        return "Evaluación con rúbricas"
    return "Evaluación generalista"


def _is_valid_role_url(url: str) -> bool:
    parsed = urlparse((url or "").strip())
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        return False
    if parsed.path in INDEX_ONLY_PATHS:
        return False
    return True


DESC_EXCLUDE_PHRASES = (
    "us only",
    "u s only",
    "us based",
    "for us based",
    "united states only",
    "must reside in the united states",
    "must be located in the us",
    "open only to us",
)


def _has_phrase(haystack_norm: str, phrase_norm: str) -> bool:
    return f" {phrase_norm} " in f" {haystack_norm} "


LATAM_COUNTRY_LABELS = {
    "argentina": "Argentina",
    "colombia": "Colombia",
    "ecuador": "Ecuador",
    "peru": "Perú",
    "chile": "Chile",
    "brazil": "Brasil",
}


def latam_ai_training_country(job: RawATSJob, region_filter: dict[str, Any]) -> str | None:
    """País LATAM de un rol «AI Training/Trainer» por país, o None.

    Desbloqueo 19 dic 2026: AnyoneAI publica AI Training Expert por país
    (Ecuador/Colombia/Argentina/Perú) con referido verificado. Se publican
    etiquetados por país y nunca como elegibles desde México; el resto de
    roles de esos países sigue en cuarentena.
    """
    title_low = norm_name(job.title)
    if "ai training" not in title_low and "ai trainer" not in title_low:
        return None
    loc_low = norm_name(job.location)
    for country in region_filter.get("latam_ai_training_countries", []):
        key = norm_name(country)
        if key and _has_phrase(loc_low, key):
            return LATAM_COUNTRY_LABELS.get(key, str(country).title())
    return None


_BASED_ALLOWED_PLACES = ("mexico", "latin america", "latam")

_BASED_ELSEWHERE_PATTERNS = (
    re.compile(r"based in ([a-z ]+?) (?:to participate|and across|and the wider|to join)"),
    re.compile(r"\bin ([a-z ]+?) and across ([a-z ]+?) to participate"),
)


def _desc_based_elsewhere(desc_low: str) -> bool:
    """True si la ficha limita candidatos a un lugar fuera de México/LATAM.

    Caso 30 dic 2026: Alignerr publicó variantes «based in Singapore/Berlin/
    London/Sydney/São Paulo» con location «Remote»; sin esto entraban como
    elegibles desde México. Solo frases de candidato, no la sede de la empresa.
    """
    for pattern in _BASED_ELSEWHERE_PATTERNS:
        for match in pattern.finditer(desc_low):
            places = [g.strip() for g in match.groups() if g]
            if places and not any(
                place.startswith(allowed)
                for place in places
                for allowed in _BASED_ALLOWED_PLACES
            ):
                return True
    return False


def _check_region(job: RawATSJob, region_filter: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    loc_low = norm_name(job.location)
    title_low = norm_name(job.title)
    desc_low = norm_name(job.description_text[:2500])
    combined = f"{loc_low} {title_low}"
    require_remote = bool(region_filter.get("require_remote", True))
    if require_remote and not job.is_remote:
        reasons.append("not_remote")
    excludes = [norm_name(p) for p in region_filter.get("exclude_patterns", []) if norm_name(p)]
    country = latam_ai_training_country(job, region_filter)
    if country:
        excludes = [p for p in excludes if p != norm_name(country)]
    includes = [norm_name(p) for p in region_filter.get("include_patterns", []) if norm_name(p)]
    if (
        any(_has_phrase(combined, pat) for pat in excludes)
        or any(_has_phrase(desc_low, phrase) for phrase in DESC_EXCLUDE_PHRASES)
        or _desc_based_elsewhere(desc_low)
    ):
        reasons.append("region_excluded")
    if includes and not any(_has_phrase(combined, pat) for pat in includes):
        reasons.append("region_not_mexico_latam")
    return reasons


def _check_role_fit(job: RawATSJob, role_filter: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    title_low = norm_name(job.title)
    dept_low = norm_name(job.department)
    body_low = norm_name(f"{job.title} {job.department}")
    excludes = [norm_name(k) for k in role_filter.get("exclude_keywords", []) if norm_name(k)]
    includes = [norm_name(k) for k in role_filter.get("include_keywords", []) if norm_name(k)]
    if any(_has_phrase(title_low, k) or _has_phrase(dept_low, k) for k in excludes):
        reasons.append("corporate_or_excluded_role")
    if includes and not any(k in body_low for k in includes):
        reasons.append("not_ai_training_role")
    return reasons


def _quarantine_entry(
    job: RawATSJob,
    reasons: list[str],
    candidate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "source_id": job.source_id,
        "platform_id": job.platform_id,
        "ats": job.ats,
        "external_id": job.external_id,
        "title": job.title,
        "location": job.location,
        "is_remote": job.is_remote,
        "url": job.url,
        "reasons": sorted(set(reasons)),
        "candidate_id": candidate["id"] if candidate else build_role_id(job.title, job.platform_id),
    }


def evaluate_and_normalize(
    raw_jobs: list[RawATSJob],
    source: dict[str, Any],
    platform: dict[str, Any],
    existing_roles: list[dict[str, Any]],
    today: str,
    role_schema: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Evalúa vacantes crudas de un ATS y las clasifica en publicables, cuarentena o duplicados.

    Devuelve `(publishable_roles, quarantined_items, duplicates, verified_existing_ids)`.
    """
    if role_schema is None:
        role_schema = json.loads(DEFAULT_ROLES_SCHEMA_PATH.read_text(encoding="utf-8"))
    item_schema = {
        "$schema": role_schema.get("$schema", "https://json-schema.org/draft/2020-12/schema"),
        **role_schema["items"],
    }
    item_validator = Draft202012Validator(item_schema)

    seen_ids: set[str] = set()
    seen_urls: set[str] = set()
    seen_triples: set[tuple[str, str, str]] = set()
    existing_by_id: dict[str, dict[str, Any]] = {}
    existing_by_url: dict[str, dict[str, Any]] = {}
    for role in existing_roles:
        rid, rurl, rtriple = dedup_keys(role)
        seen_ids.add(rid)
        seen_urls.add(rurl)
        seen_triples.add(rtriple)
        existing_by_id[rid] = role
        existing_by_url[rurl] = role

    mode = effective_mode(source)
    publishable: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    verified_existing_ids: list[str] = []

    region_filter = source.get("region_filter") or {}
    role_filter = source.get("role_filter") or {}

    for job in raw_jobs:
        reasons: list[str] = []
        if not (job.title or "").strip() or len(job.title.strip()) < 4:
            reasons.append("insufficient_data")
        if platform.get("mexico_eligible") is not True:
            reasons.append("platform_mexico_unverified")
        if not _is_valid_role_url(job.url):
            reasons.append("invalid_url")
        reasons.extend(_check_region(job, region_filter))
        reasons.extend(_check_role_fit(job, role_filter))

        difficulty = derive_difficulty({"title": job.title, "note": job.description_text[:400], "pay": job.compensation_text or ""})
        comp_raw = (job.compensation_text or "").strip()
        pay_str, pay_note, min_hr = parse_pay(comp_raw)
        if pay_str is None and comp_raw and pay_note in (None, "No publicada."):
            pay_note = comp_raw
        floor = PAY_FLOOR_EASY_HOURLY if difficulty == "sencilla" else PAY_FLOOR_HOURLY
        if min_hr is not None and min_hr < floor:
            reasons.append("pay_below_floor")

        rid, curl, triple = dedup_keys(job)
        country = latam_ai_training_country(job, region_filter)
        if country:
            # Id por país: evita colisión con el rol global del mismo título.
            rid = build_role_id(f"{job.title} {country}", job.platform_id)
        dup_reasons: list[str] = []
        if rid in seen_ids:
            dup_reasons.append("duplicate_id")
        if curl in seen_urls:
            dup_reasons.append("duplicate_url")
        if triple in seen_triples:
            dup_reasons.append("duplicate_title_company_location")

        if dup_reasons:
            matched = existing_by_id.get(rid) or existing_by_url.get(curl)
            if (
                mode == "publish"
                and matched is not None
                and matched.get("status") == "open"
                and not reasons
            ):
                verified_existing_ids.append(matched["id"])
            duplicates.append(
                {
                    "source_id": job.source_id,
                    "title": job.title,
                    "url": job.url,
                    "candidate_id": rid,
                    "reasons": dup_reasons,
                }
            )
            continue

        if country:
            summary_text = (
                f"{job.title} en {platform['name']}: rol remoto de entrenamiento "
                f"de IA para {country}; la ficha lo limita a ese país, no a México."
            )
        else:
            summary_text = (
                f"{job.title} en {platform['name']}: remoto para México y LATAM."
                if len(job.title) > 55
                else f"{job.title} en {platform['name']}: rol remoto de entrenamiento de IA, elegible desde México."
            )
        candidate: dict[str, Any] = {
            "closed_on": None,
            "closed_reason": None,
            "closes": None,
            "difficulty": difficulty,
            "first_seen": today,
            "hours_per_week": None,
            "id": rid,
            "last_verified": today,
            "location": f"Remoto · {country}" if country else ("Remoto" if job.is_remote else job.location),
            "mexico_eligible": country is None,
            "pay": pay_str,
            "pay_note": pay_note,
            "platform": platform["name"],
            "platform_id": source["platform_id"],
            "published": job.updated_at,
            "source": f"ATS {job.ats} ({source['id']}) {today}",
            "status": "open",
            "summary": summary_text,
            "title": job.title,
            "type": _derive_role_type(job.title, job.description_text[:400]),
            "url": clean_url_keep_https(job.url),
        }
        if platform.get("referral_url"):
            candidate["referral_url"] = platform["referral_url"]

        schema_errors = list(item_validator.iter_errors(candidate))
        if schema_errors:
            reasons.append("schema_validation_failed")

        if mode != "publish":
            reasons.append("referral_not_verified")

        if reasons:
            quarantined.append(_quarantine_entry(job, reasons, candidate))
            continue

        seen_ids.add(rid)
        seen_urls.add(curl)
        seen_triples.add(triple)
        publishable.append(candidate)

    return publishable, quarantined, duplicates, sorted(set(verified_existing_ids))


def clean_url_keep_https(url: str) -> str:
    """Elimina parámetros utm_* conservando el link específico HTTPS del rol."""
    parsed = urlparse((url or "").strip())
    kept = [(k, v) for k, v in parse_qsl(parsed.query) if not k.lower().startswith("utm_")]
    return urlunparse(parsed._replace(query=urlencode(kept)))
