"""Actualización de tasas de cambio USD→MXN con fuentes de respaldo y control de vigencia."""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.request import Request, urlopen

from fechas import hoy_mexico
from sync_vacancies import (  # type: ignore[import-not-found]
    RATES_API_URL,
    RATES_PATH,
    RATES_SOURCE_NAME,
    REQUIRED_CURRENCIES,
    TRACKED_CURRENCIES,
    write_json_atomic,
)

FRANKFURTER_API_URL = "https://api.frankfurter.dev/v1/latest?base=USD"
FRANKFURTER_SOURCE_NAME = "Frankfurter / ECB (api.frankfurter.dev)"
USER_AGENT = "TrabajaIA/1.0 (+https://trabajaia.com)"
DEFAULT_TIMEOUT = 15


def _default_fx_fetcher(url: str) -> dict[str, Any]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=DEFAULT_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _parse_open_er(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("result") != "success":
        raise ValueError(f"open.er-api resultado inesperado: {payload.get('result')}")
    if payload.get("base_code") != "USD":
        raise ValueError(f"Base inesperada: {payload.get('base_code')}")

    rate_date: str | None = None
    if payload.get("time_last_update_utc"):
        rate_date = (
            parsedate_to_datetime(str(payload["time_last_update_utc"]))
            .astimezone(timezone.utc)
            .date()
            .isoformat()
        )
    elif payload.get("time_last_update_unix"):
        rate_date = datetime.fromtimestamp(
            float(payload["time_last_update_unix"]), tz=timezone.utc
        ).date().isoformat()
    if not rate_date:
        raise ValueError("open.er-api sin fecha de actualización")

    raw_rates = payload.get("rates")
    if not isinstance(raw_rates, dict):
        raise ValueError("open.er-api sin objeto 'rates'")

    filtered: dict[str, float] = {}
    for code in TRACKED_CURRENCIES:
        val = raw_rates.get(code)
        if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val) and val > 0:
            filtered[code] = round(float(val), 4)
    missing = [code for code in REQUIRED_CURRENCIES if code not in filtered]
    if missing:
        raise ValueError(f"Faltan monedas obligatorias: {', '.join(missing)}")

    return {"base": "USD", "date": rate_date, "source": RATES_SOURCE_NAME, "rates": filtered}


def _parse_frankfurter(payload: dict[str, Any]) -> dict[str, Any]:
    if str(payload.get("base") or "").upper() != "USD":
        raise ValueError(f"Frankfurter base inesperada: {payload.get('base')}")
    rate_date = str(payload.get("date") or "").strip()[:10]
    if not rate_date:
        raise ValueError("Frankfurter sin fecha")
    date.fromisoformat(rate_date)

    raw_rates = payload.get("rates")
    if not isinstance(raw_rates, dict) or not isinstance(raw_rates.get("MXN"), (int, float)):
        raise ValueError("Frankfurter sin tasa MXN válida")

    filtered: dict[str, float] = {}
    for code in TRACKED_CURRENCIES:
        val = raw_rates.get(code)
        if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val) and val > 0:
            filtered[code] = round(float(val), 4)
    if "MXN" not in filtered:
        raise ValueError("Frankfurter no incluye MXN")

    return {"base": "USD", "date": rate_date, "source": FRANKFURTER_SOURCE_NAME, "rates": filtered}


def _calc_age_days(date_str: str | None, today_str: str) -> int | None:
    if not date_str:
        return None
    try:
        d = date.fromisoformat(date_str[:10])
        t = date.fromisoformat(today_str[:10])
        return max(0, (t - d).days)
    except ValueError:
        return None


def update_fx(
    rates_path: Path = RATES_PATH,
    today: str | None = None,
    dry_run: bool = False,
    fetcher: Callable[[str], dict[str, Any]] | None = None,
    max_stale_days: int = 3,
) -> tuple[bool, dict[str, Any]]:
    """Actualiza tasas USD→MXN desde fuente primaria, secundaria o caché real con fecha.

    Nunca inventa tasas ni reetiqueta una tasa vieja con la fecha de hoy.
    """
    today_str = today or hoy_mexico().isoformat()
    fetch = fetcher or _default_fx_fetcher

    existing: dict[str, Any] | None = None
    if rates_path.is_file():
        try:
            existing = json.loads(rates_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            existing = None

    errors: list[str] = []

    # 1. Fuente primaria (ExchangeRate-API, trae todas las monedas LATAM).
    try:
        primary_data = _parse_open_er(fetch(RATES_API_URL))
        age_days = _calc_age_days(primary_data["date"], today_str)
        changed = existing != primary_data
        if changed and not dry_run:
            write_json_atomic(rates_path, primary_data)
        return changed, {
            "status": "ok" if changed or existing == primary_data else "unchanged",
            "provider": primary_data["source"],
            "date": primary_data["date"],
            "usd_mxn": primary_data["rates"]["MXN"],
            "age_days": age_days,
            "is_stale": age_days is not None and age_days > max_stale_days,
            "changed": changed,
            "errors": errors,
        }
    except (URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
        errors.append(f"primary: {exc}")

    # 2. Fuente secundaria (Frankfurter / BCE).
    try:
        sec_data = _parse_frankfurter(fetch(FRANKFURTER_API_URL))
        age_days = _calc_age_days(sec_data["date"], today_str)
        has_all_required = all(code in sec_data["rates"] for code in REQUIRED_CURRENCIES)
        if has_all_required:
            changed = existing != sec_data
            if changed and not dry_run:
                write_json_atomic(rates_path, sec_data)
            return changed, {
                "status": "fallback_secondary",
                "provider": sec_data["source"],
                "date": sec_data["date"],
                "usd_mxn": sec_data["rates"]["MXN"],
                "age_days": age_days,
                "is_stale": age_days is not None and age_days > max_stale_days,
                "changed": changed,
                "errors": errors,
            }
        # Frankfurter (BCE) no cubre todas las monedas LATAM (p. ej. COP/ARS/CLP/PEN);
        # conservamos data/rates.json con su fecha real para no romper build.py ni
        # mezclar fechas de monedas distintas, y reportamos el MXN vivo de respaldo.
        return False, {
            "status": "fallback_secondary_partial",
            "provider": sec_data["source"],
            "date": sec_data["date"],
            "usd_mxn": sec_data["rates"]["MXN"],
            "cached_date": (existing or {}).get("date"),
            "cached_usd_mxn": ((existing or {}).get("rates") or {}).get("MXN"),
            "age_days": age_days,
            "is_stale": age_days is not None and age_days > max_stale_days,
            "changed": False,
            "errors": errors,
        }
    except (URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
        errors.append(f"secondary: {exc}")

    # 3. Respaldo caché existente (conservando exactamente su fecha real).
    if existing and isinstance(existing.get("rates"), dict) and "MXN" in existing["rates"]:
        cached_date = existing.get("date")
        age_days = _calc_age_days(cached_date, today_str)
        is_stale = age_days is None or age_days > max_stale_days
        return False, {
            "status": "fallback_cached",
            "provider": existing.get("source") or "cached",
            "date": cached_date,
            "usd_mxn": existing["rates"]["MXN"],
            "age_days": age_days,
            "is_stale": is_stale,
            "changed": False,
            "errors": errors,
        }

    return False, {
        "status": "error",
        "provider": None,
        "date": None,
        "usd_mxn": None,
        "age_days": None,
        "is_stale": True,
        "changed": False,
        "errors": errors + ["no hay caché local válido de rates.json"],
    }
