# scripts/ingest.py
#!/usr/bin/env python3
"""Ingesta determinista de roles para Empleos IA LATAM.

Lee un archivo JSON de roles nuevos (mismo esquema que data/roles.json),
agrega los roles nuevos por 'id', actualiza los existentes conservando
su 'first_seen' original y marca como 'closed' los roles abiertos que ya
no aparecen en la entrada (salvo con --add-only, que nunca cierra).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ROLES_PATH = ROOT_DIR / "data" / "roles.json"
DEFAULT_PLATFORMS_PATH = ROOT_DIR / "data" / "platforms.json"

REQUIRED_ROLE_FIELDS = (
    "id",
    "title",
    "platform",
    "platform_id",
    "url",
    "location",
    "mexico_eligible",
    "type",
    "difficulty",
    "summary",
    "first_seen",
    "source",
    "status",
)


def load_json_list(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise ValueError(f"Archivo no encontrado: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido en {path}: {exc}") from exc
    if not isinstance(data, list):
        raise ValueError(f"{path} debe contener un arreglo JSON.")
    return data


def validate_incoming_roles(
    incoming: list[dict[str, Any]],
    known_platform_ids: set[str],
) -> list[dict[str, Any]]:
    seen: set[str] = set()
    valid_roles: list[dict[str, Any]] = []

    for idx, role in enumerate(incoming):
        if not isinstance(role, dict):
            raise ValueError(f"Entrada[{idx}]: cada rol debe ser un objeto JSON.")

        for field in REQUIRED_ROLE_FIELDS:
            if field not in role:
                raise ValueError(f"Entrada[{idx}]: falta el campo requerido '{field}'.")

        rid = role["id"]
        if not isinstance(rid, str) or not rid.strip():
            raise ValueError(f"Entrada[{idx}]: 'id' debe ser texto no vacío.")
        if rid in seen:
            raise ValueError(f"Entrada[{idx}]: 'id' duplicado '{rid}' en el archivo de entrada.")
        seen.add(rid)

        if role["platform_id"] not in known_platform_ids:
            raise ValueError(
                f"Entrada[{idx}] ({rid}): 'platform_id' '{role['platform_id']}' "
                "no existe en platforms.json."
            )

        # Según DATA_SCHEMA.md, un rol con mexico_eligible: false no entra en roles.json.
        if role.get("mexico_eligible") is not True:
            continue

        valid_roles.append(role)

    return valid_roles


def merge_roles(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    close_missing: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    existing_by_id = {role["id"]: dict(role) for role in existing}
    incoming_by_id = {role["id"]: dict(role) for role in incoming}

    stats = {"added": 0, "updated": 0, "reopened": 0, "closed": 0}
    merged: list[dict[str, Any]] = []

    # 1. Procesar roles que ya existían.
    for role in existing:
        rid = role["id"]
        if rid in incoming_by_id:
            updated = dict(incoming_by_id[rid])
            # Conservar la fecha original en que se vio por primera vez.
            updated["first_seen"] = role.get("first_seen") or updated["first_seen"]
            if role.get("status") == "closed" and updated.get("status") == "open":
                stats["reopened"] += 1
            elif updated != role:
                stats["updated"] += 1
            merged.append(updated)
        else:
            current = dict(role)
            if close_missing and current.get("status") == "open":
                current["status"] = "closed"
                stats["closed"] += 1
            merged.append(current)

    # 2. Agregar roles nuevos al inicio para mantener visibilidad reciente.
    new_roles: list[dict[str, Any]] = []
    for role in incoming:
        if role["id"] not in existing_by_id:
            new_roles.append(dict(role))
            stats["added"] += 1

    return new_roles + merged, stats


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Actualiza data/roles.json a partir de un JSON con los roles vigentes: "
            "agrega nuevos por id y marca como 'closed' los que ya no aparecen."
        )
    )
    parser.add_argument(
        "input_file",
        type=Path,
        help="Ruta al archivo JSON con los roles actuales (mismo esquema que data/roles.json).",
    )
    parser.add_argument(
        "--roles",
        type=Path,
        default=DEFAULT_ROLES_PATH,
        help="Ruta a data/roles.json (por defecto: data/roles.json).",
    )
    parser.add_argument(
        "--platforms",
        type=Path,
        default=DEFAULT_PLATFORMS_PATH,
        help="Ruta a data/platforms.json para validar platform_id.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra los cambios sin modificar data/roles.json.",
    )
    parser.add_argument(
        "--add-only",
        action="store_true",
        help=(
            "Solo agrega roles nuevos y actualiza los que vienen en la entrada; "
            "nunca cierra roles ausentes de la entrada. Para sincronizaciones "
            "parciales (p. ej. desde seen_vacancies.json), donde la ausencia no "
            "significa que el rol cerró."
        ),
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        platforms = load_json_list(args.platforms)
        known_platform_ids = {p["id"] for p in platforms if isinstance(p, dict) and "id" in p}
        existing_roles = load_json_list(args.roles)
        incoming_raw = load_json_list(args.input_file)
        incoming_valid = validate_incoming_roles(incoming_raw, known_platform_ids)
        merged, stats = merge_roles(
            existing_roles, incoming_valid, close_missing=not args.add_only
        )

        if not args.dry_run:
            formatted = json.dumps(merged, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            args.roles.write_text(formatted, encoding="utf-8")

        prefix = "[simulación] " if args.dry_run else ""
        print(
            f"{prefix}Ingesta completada: "
            f"{stats['added']} agregados, "
            f"{stats['updated']} actualizados, "
            f"{stats['reopened']} reabiertos, "
            f"{stats['closed']} cerrados."
        )
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
