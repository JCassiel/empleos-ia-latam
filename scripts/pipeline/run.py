"""Orquestador del pipeline diario de vacantes, frescura, FX y observabilidad."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "pipeline"

from fechas import hoy_mexico
from ingest import load_json_list, merge_roles  # type: ignore[import-not-found]
from sync_vacancies import RATES_PATH, write_json_atomic  # type: ignore[import-not-found]

from . import ROOT_DIR
from .collectors import collect_source
from .freshness import evaluate_freshness
from .fx import update_fx
from .normalize import DEFAULT_ROLES_SCHEMA_PATH, evaluate_and_normalize
from .registry import (
    DEFAULT_PLATFORMS_PATH,
    DEFAULT_SOURCES_PATH,
    DEFAULT_SOURCES_SCHEMA_PATH,
    effective_mode,
    load_sources,
    validate_source_policy,
)

DEFAULT_ROLES_PATH = ROOT_DIR / "data" / "roles.json"
DEFAULT_PIPELINE_OUT_DIR = ROOT_DIR / "data" / "pipeline"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_text_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _render_markdown_report(heartbeat: dict[str, Any], exceptions: list[dict[str, Any]]) -> str:
    lines = [
        f"# Reporte del Pipeline — {heartbeat['run_date']}",
        "",
        f"- **Estado general:** `{heartbeat['status']}` (dry_run={heartbeat['dry_run']})",
        f"- **Ejecutado (UTC):** `{heartbeat['run_at_utc']}`",
        f"- **Roles en catálogo:** {heartbeat['totals']['catalog_roles_after']} "
        f"(+{heartbeat['totals']['added']} nuevos, {heartbeat['totals']['updated']} actualizados, "
        f"{heartbeat['totals']['quarantined']} en cuarentena, {heartbeat['totals']['duplicates']} duplicados)",
    ]
    fx = heartbeat["fx"]
    lines.append(
        f"- **FX USD→MXN:** `{fx.get('usd_mxn')}` MXN (fecha `{fx.get('date')}`, fuente `{fx.get('provider')}`, estado `{fx.get('status')}`)"
    )
    fr = heartbeat["freshness"]
    lines.append(
        f"- **Frescura abiertos:** {fr['fresh_count']} vigentes, {fr['aging_count']} por revisar (> {fr['aging_threshold_days']}d), "
        f"{fr['stale_count']} obsoletos (> {fr['stale_threshold_days']}d)"
    )
    lines.extend(["", "## Fuentes ATS", "", "| Fuente | ATS | Modo efectivo | Traídas | Publicables | Cuarentena | Duplicados | Error |", "|---|---|---|---|---|---|---|---|"])
    for src in heartbeat["sources"]:
        err = src["error"] or "—"
        lines.append(
            f"| `{src['id']}` | `{src['ats']}` | `{src['effective_mode']}` | "
            f"{src['fetched']} | {src['publishable']} | {src['quarantined']} | {src['duplicates']} | {err} |"
        )
    if exceptions:
        lines.extend(["", "## Excepciones y alertas", ""])
        for exc in exceptions:
            lines.append(f"- **[{exc['severity'].upper()}]** `{exc['category']}` (`{exc['target']}`): {exc['message']}")
    return "\n".join(lines) + "\n"


def run_pipeline(
    *,
    sources_path: Path = DEFAULT_SOURCES_PATH,
    platforms_path: Path = DEFAULT_PLATFORMS_PATH,
    sources_schema_path: Path = DEFAULT_SOURCES_SCHEMA_PATH,
    roles_path: Path = DEFAULT_ROLES_PATH,
    roles_schema_path: Path = DEFAULT_ROLES_SCHEMA_PATH,
    rates_path: Path = RATES_PATH,
    out_dir: Path = DEFAULT_PIPELINE_OUT_DIR,
    today: str | None = None,
    dry_run: bool = False,
    skip_collectors: bool = False,
    skip_fx: bool = False,
    expire_stale: bool = False,
    ats_fetcher: Callable[[str], Any] | None = None,
    fx_fetcher: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Ejecuta el pipeline completo y genera heartbeat, cuarentena, excepciones y reporte."""
    today_str = today or hoy_mexico().isoformat()
    run_at_utc = _utc_now_iso()

    platforms = load_json_list(platforms_path)
    platforms_by_id = {p["id"]: p for p in platforms if isinstance(p, dict) and "id" in p}
    existing_roles = load_json_list(roles_path)
    role_schema = json.loads(roles_schema_path.read_text(encoding="utf-8"))
    sources = load_sources(sources_path, platforms_path, sources_schema_path)

    source_reports: list[dict[str, Any]] = []
    quarantine_items: list[dict[str, Any]] = []
    exceptions: list[dict[str, Any]] = []
    publishable_batch: list[dict[str, Any]] = []
    verified_existing_ids: set[str] = set()
    collector_errors = 0

    working_roles = [dict(r) for r in existing_roles]

    for src in sources:
        sid = src["id"]
        eff_mode = effective_mode(src)
        for warning in validate_source_policy(src):
            exceptions.append(
                {
                    "severity": "warning",
                    "category": "source_policy",
                    "target": sid,
                    "message": f"Bloqueado publish -> quarantine_only ({warning})",
                }
            )

        if eff_mode == "disabled" or skip_collectors:
            source_reports.append(
                {
                    "id": sid,
                    "platform_id": src["platform_id"],
                    "ats": src["ats"],
                    "configured_mode": src["mode"],
                    "effective_mode": eff_mode,
                    "fetched": 0,
                    "publishable": 0,
                    "quarantined": 0,
                    "duplicates": 0,
                    "verified_existing": 0,
                    "error": None,
                }
            )
            continue

        try:
            raw_jobs = collect_source(src, fetcher=ats_fetcher)
            pub, quar, dups, verified = evaluate_and_normalize(
                raw_jobs=raw_jobs,
                source=src,
                platform=platforms_by_id[src["platform_id"]],
                existing_roles=working_roles,
                today=today_str,
                role_schema=role_schema,
            )
            publishable_batch.extend(pub)
            working_roles.extend(pub)
            quarantine_items.extend(quar)
            verified_existing_ids.update(verified)
            source_reports.append(
                {
                    "id": sid,
                    "platform_id": src["platform_id"],
                    "ats": src["ats"],
                    "configured_mode": src["mode"],
                    "effective_mode": eff_mode,
                    "fetched": len(raw_jobs),
                    "publishable": len(pub),
                    "quarantined": len(quar),
                    "duplicates": len(dups),
                    "verified_existing": len(verified),
                    "error": None,
                }
            )
        except Exception as exc:
            collector_errors += 1
            err_msg = str(exc)
            exceptions.append(
                {
                    "severity": "error",
                    "category": "collector_failure",
                    "target": sid,
                    "message": err_msg,
                }
            )
            source_reports.append(
                {
                    "id": sid,
                    "platform_id": src["platform_id"],
                    "ats": src["ats"],
                    "configured_mode": src["mode"],
                    "effective_mode": eff_mode,
                    "fetched": 0,
                    "publishable": 0,
                    "quarantined": 0,
                    "duplicates": 0,
                    "verified_existing": 0,
                    "error": err_msg,
                }
            )

    # Re-verificar existentes vistos vivos en fuentes en modo publish.
    verified_updates: list[dict[str, Any]] = []
    if verified_existing_ids:
        for role in existing_roles:
            if role["id"] in verified_existing_ids and role.get("last_verified") != today_str:
                bumped = dict(role)
                bumped["last_verified"] = today_str
                verified_updates.append(bumped)

    merged_roles, merge_stats = merge_roles(
        existing_roles, publishable_batch + verified_updates, today=today_str
    )
    after_freshness_roles, freshness_summary = evaluate_freshness(
        merged_roles, today=today_str, expire_stale=expire_stale
    )

    for stale in freshness_summary["stale_roles"]:
        exceptions.append(
            {
                "severity": "warning",
                "category": "stale_role",
                "target": stale["id"],
                "message": (
                    f"Rol abierto con {stale['age_days']} días sin verificar "
                    f"(last_verified={stale['last_verified']})"
                ),
            }
        )

    roles_changed = after_freshness_roles != existing_roles
    if roles_changed and not dry_run:
        formatted = json.dumps(after_freshness_roles, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        _write_text_atomic(roles_path, formatted)

    if skip_fx:
        fx_changed = False
        fx_report: dict[str, Any] = {
            "status": "skipped",
            "provider": None,
            "date": None,
            "usd_mxn": None,
            "age_days": None,
            "is_stale": False,
            "changed": False,
            "errors": [],
        }
    else:
        fx_changed, fx_report = update_fx(
            rates_path=rates_path, today=today_str, dry_run=dry_run, fetcher=fx_fetcher
        )
        if fx_report.get("status") == "error":
            exceptions.append(
                {
                    "severity": "error",
                    "category": "fx_failure",
                    "target": "rates.json",
                    "message": "; ".join(fx_report.get("errors") or ["error desconocido"]),
                }
            )
        elif fx_report.get("status") in ("fallback_secondary", "fallback_secondary_partial", "fallback_cached"):
            exceptions.append(
                {
                    "severity": "warning",
                    "category": "fx_fallback",
                    "target": "rates.json",
                    "message": (
                        f"Estado FX={fx_report['status']} (fuente={fx_report.get('provider')}, "
                        f"fecha={fx_report.get('date')}, errors={fx_report.get('errors')})"
                    ),
                }
            )
        if fx_report.get("is_stale"):
            exceptions.append(
                {
                    "severity": "warning",
                    "category": "fx_stale",
                    "target": "rates.json",
                    "message": f"Tasa USD→MXN desactualizada (fecha={fx_report.get('date')}, age_days={fx_report.get('age_days')})",
                }
            )

    has_error = any(e["severity"] == "error" for e in exceptions)
    has_warning = any(e["severity"] == "warning" for e in exceptions)
    status = "error" if has_error else ("degraded" if has_warning else "ok")

    heartbeat = {
        "schema_version": "1.0",
        "run_at_utc": run_at_utc,
        "run_date": today_str,
        "status": status,
        "dry_run": dry_run,
        "totals": {
            "sources_configured": len(sources),
            "sources_active": sum(1 for s in source_reports if s["effective_mode"] != "disabled"),
            "fetched": sum(s["fetched"] for s in source_reports),
            "publishable": len(publishable_batch),
            "added": merge_stats["added"],
            "updated": merge_stats["updated"],
            "quarantined": len(quarantine_items),
            "duplicates": sum(s["duplicates"] for s in source_reports),
            "collector_errors": collector_errors,
            "roles_changed": roles_changed,
            "fx_changed": fx_changed,
            "catalog_roles_after": len(after_freshness_roles),
        },
        "sources": source_reports,
        "freshness": freshness_summary,
        "fx": fx_report,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    write_json_atomic(out_dir / "heartbeat.json", heartbeat)
    write_json_atomic(
        out_dir / "quarantine.json",
        {
            "generated_at_utc": run_at_utc,
            "run_date": today_str,
            "count": len(quarantine_items),
            "items": quarantine_items,
        },
    )
    write_json_atomic(
        out_dir / "exceptions.json",
        {
            "generated_at_utc": run_at_utc,
            "run_date": today_str,
            "count": len(exceptions),
            "exceptions": exceptions,
        },
    )
    _write_text_atomic(out_dir / "run_report.md", _render_markdown_report(heartbeat, exceptions))
    return heartbeat


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline autónomo Pareto v1 de TrabajaIA")
    parser.add_argument("--dry-run", action="store_true", help="No modifica data/roles.json ni data/rates.json.")
    parser.add_argument("--skip-collectors", action="store_true", help="Omite llamadas a ATS externos.")
    parser.add_argument("--skip-fx", action="store_true", help="Omite descarga de tasas de cambio.")
    parser.add_argument("--expire-stale", action="store_true", help="Cierra roles abiertos con >30 días sin verificar.")
    parser.add_argument("--fail-on-error", action="store_true", help="Sale con código 1 si heartbeat.status == 'error'.")
    parser.add_argument("--today", default=None, help="Fecha lógica AAAA-MM-DD (por defecto: hoy México).")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_PIPELINE_OUT_DIR, help="Directorio para artefactos de pipeline.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    hb = run_pipeline(
        out_dir=args.out_dir,
        today=args.today,
        dry_run=args.dry_run,
        skip_collectors=args.skip_collectors,
        skip_fx=args.skip_fx,
        expire_stale=args.expire_stale,
    )
    print(
        f"Pipeline {hb['status']} ({hb['run_date']}): "
        f"{hb['totals']['fetched']} vacantes recolectadas, "
        f"{hb['totals']['added']} agregadas, "
        f"{hb['totals']['quarantined']} en cuarentena, "
        f"{hb['totals']['collector_errors']} errores."
    )
    if args.fail_on_error and hb["status"] == "error":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
