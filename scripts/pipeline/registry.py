"""Registro y política de fuentes públicas de ATS (`data/sources.json`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from . import ROOT_DIR

DEFAULT_SOURCES_PATH = ROOT_DIR / "data" / "sources.json"
DEFAULT_PLATFORMS_PATH = ROOT_DIR / "data" / "platforms.json"
DEFAULT_SOURCES_SCHEMA_PATH = ROOT_DIR / "data" / "schemas" / "sources.schema.json"


def _load_json(path: Path) -> Any:
    if not path.is_file():
        raise ValueError(f"Archivo no encontrado: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido en {path}: {exc}") from exc


def effective_mode(source: dict[str, Any]) -> str:
    """Devuelve el modo efectivo aplicando la regla de permiso de referidos.

    Invariante de seguridad: ninguna fuente puede operar en modo 'publish'
    si no está habilitada o si no tiene `referral_allowed is True` junto con
    `referral_evidence` no vacía. En ese caso se degrada a 'quarantine_only'.
    """
    if not source.get("enabled") or source.get("mode") == "disabled":
        return "disabled"
    referral_ok = source.get("referral_allowed") is True and bool(
        str(source.get("referral_evidence") or "").strip()
    )
    if not referral_ok:
        return "quarantine_only"
    mode = str(source.get("mode") or "quarantine_only")
    return mode if mode in ("publish", "quarantine_only", "disabled") else "quarantine_only"


def validate_source_policy(source: dict[str, Any]) -> list[str]:
    """Devuelve códigos de advertencia de política para la fuente dada."""
    warnings: list[str] = []
    if source.get("enabled") and source.get("mode") == "publish" and effective_mode(source) != "publish":
        warnings.append("publish_blocked_unverified_referral")
    return warnings


def load_sources(
    sources_path: Path = DEFAULT_SOURCES_PATH,
    platforms_path: Path = DEFAULT_PLATFORMS_PATH,
    schema_path: Path = DEFAULT_SOURCES_SCHEMA_PATH,
) -> list[dict[str, Any]]:
    """Carga y valida `data/sources.json` contra su esquema y `platforms.json`."""
    sources = _load_json(sources_path)
    platforms = _load_json(platforms_path)
    schema = _load_json(schema_path)

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(sources), key=lambda e: list(e.absolute_path))
    if errors:
        first = errors[0]
        loc = ".".join(str(p) for p in first.absolute_path) or "root"
        raise ValueError(f"Esquema inválido en {sources_path} ({loc}): {first.message}")

    known_platforms = {p["id"] for p in platforms if isinstance(p, dict) and "id" in p}
    seen_ids: set[str] = set()
    for src in sources:
        sid = src["id"]
        if sid in seen_ids:
            raise ValueError(f"ID de fuente duplicado en {sources_path}: '{sid}'")
        seen_ids.add(sid)
        if src["platform_id"] not in known_platforms:
            raise ValueError(
                f"Fuente '{sid}' referencia platform_id desconocido '{src['platform_id']}'"
            )
    return sources
