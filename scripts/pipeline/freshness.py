"""Control de frescura, envejecimiento y expiración explícita de vacantes."""

from __future__ import annotations

from datetime import date
from typing import Any

from fechas import hoy_mexico


def _parse_iso_date(raw: Any) -> date | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw.strip()[:10])
    except ValueError:
        return None


def evaluate_freshness(
    roles: list[dict[str, Any]],
    today: str | None = None,
    aging_days: int = 14,
    stale_days: int = 30,
    expire_stale: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Evalúa la antigüedad desde `last_verified` para todos los roles abiertos.

    Por defecto (`expire_stale=False`) solo clasifica y reporta los roles viejos
    sin cerrarlos silenciosamente (regla P2-6). Con `expire_stale=True`, marca
    los roles con >`stale_days` días como `status="closed"` con `closed_reason`
    y `closed_on` explícitos.
    """
    today_str = today or hoy_mexico().isoformat()
    today_date = date.fromisoformat(today_str)

    updated_roles: list[dict[str, Any]] = []
    fresh_count = 0
    aging_roles: list[dict[str, Any]] = []
    stale_roles: list[dict[str, Any]] = []
    expired_ids: list[str] = []

    for role in roles:
        copy = dict(role)
        if copy.get("status") != "open":
            updated_roles.append(copy)
            continue

        ref_str = copy.get("last_verified") or copy.get("first_seen")
        ref_date = _parse_iso_date(ref_str)
        if ref_date is None:
            stale_roles.append(
                {
                    "id": copy["id"],
                    "platform_id": copy.get("platform_id"),
                    "last_verified": ref_str,
                    "age_days": None,
                    "reason": "missing_or_invalid_last_verified",
                }
            )
            updated_roles.append(copy)
            continue

        age = max(0, (today_date - ref_date).days)
        if age > stale_days:
            stale_roles.append(
                {
                    "id": copy["id"],
                    "platform_id": copy.get("platform_id"),
                    "last_verified": str(ref_str),
                    "age_days": age,
                    "reason": f"stale_over_{stale_days}d",
                }
            )
            if expire_stale:
                copy["status"] = "closed"
                copy["closed_on"] = today_str
                copy["closed_reason"] = (
                    f"Expirado automáticamente: más de {stale_days} días sin verificación (última: {ref_str})."
                )
                expired_ids.append(copy["id"])
        elif age > aging_days:
            aging_roles.append(
                {
                    "id": copy["id"],
                    "platform_id": copy.get("platform_id"),
                    "last_verified": str(ref_str),
                    "age_days": age,
                }
            )
        else:
            fresh_count += 1

        updated_roles.append(copy)

    summary = {
        "today": today_str,
        "aging_threshold_days": aging_days,
        "stale_threshold_days": stale_days,
        "total_open_before": fresh_count + len(aging_roles) + len(stale_roles),
        "fresh_count": fresh_count,
        "aging_count": len(aging_roles),
        "stale_count": len(stale_roles),
        "expired_count": len(expired_ids),
        "expired_ids": expired_ids,
        "aging_roles": aging_roles,
        "stale_roles": stale_roles,
    }
    return updated_roles, summary
