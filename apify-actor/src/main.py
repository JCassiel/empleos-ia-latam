"""Apify Actor entrypoint for LATAM AI Jobs Extractor.

Reuses the existing normalized dataset (data/roles.json) without modifying
upstream scrapers or publishing anything externally. Supports local dry-run
when `apify` SDK is not installed.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROLES_PATH = REPO_ROOT / "data" / "roles.json"

REQUIRED_FIELDS = ("id", "title", "platform_id", "url")


def _parse_hourly_top(pay: str | None) -> float | None:
    if not pay:
        return None
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", str(pay))]
    return max(nums) if nums else None


def normalize_role(role: dict[str, Any]) -> dict[str, Any]:
    platform_id = str(role.get("platform_id") or "").strip()
    role_id = str(role.get("id") or "").strip()
    url = str(role.get("url") or role.get("apply_url") or f"https://trabajaia.com/empleos/{role_id}/").strip()
    return {
        "id": role_id,
        "title": str(role.get("title_en") or role.get("title") or "").strip(),
        "platform_id": platform_id,
        "platform": str(role.get("platform") or platform_id).strip(),
        "category": str(role.get("category") or role.get("type") or "general").strip(),
        "pay": str(role.get("pay") or "").strip(),
        "countries": list(role.get("countries") or []),
        "location": str(role.get("location_en") or role.get("location") or "LATAM / Remote").strip(),
        "url": url,
        "verified_date": str(role.get("verified_date") or role.get("last_verified") or "").strip(),
    }


def validate_item(item: dict[str, Any]) -> bool:
    return all(bool(item.get(f)) for f in REQUIRED_FIELDS)


def extract_roles(
    roles_path: Path = DEFAULT_ROLES_PATH,
    countries: list[str] | None = None,
    min_hourly_pay_usd: float = 0.0,
    limit: int = 200,
) -> list[dict[str, Any]]:
    raw = json.loads(roles_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw_roles = raw.get("roles") or raw.get("items") or []
    else:
        raw_roles = raw

    wanted_countries = {c.upper() for c in (countries or [])}
    seen_ids: set[str] = set()
    results: list[dict[str, Any]] = []

    for r in raw_roles:
        item = normalize_role(r)
        if not validate_item(item) or item["id"] in seen_ids:
            continue
        if wanted_countries and item["countries"]:
            role_countries = {c.upper() for c in item["countries"]}
            if not (wanted_countries & role_countries):
                continue
        if min_hourly_pay_usd > 0:
            top = _parse_hourly_top(item["pay"])
            if top is None or top < min_hourly_pay_usd:
                continue
        seen_ids.add(item["id"])
        results.append(item)
        if len(results) >= limit:
            break
    return results


def main() -> None:
    actor_input = {
        "countries": ["MX", "CO", "AR", "CL", "PE"],
        "minHourlyPayUsd": float(os.environ.get("MIN_HOURLY_PAY_USD", "0")),
        "limit": int(os.environ.get("MAX_RESULTS", "200")),
    }
    items = extract_roles(
        countries=actor_input["countries"],
        min_hourly_pay_usd=actor_input["minHourlyPayUsd"],
        limit=actor_input["limit"],
    )
    print(f"Validated {len(items)} roles from {DEFAULT_ROLES_PATH}")
    if items:
        print(json.dumps(items[:2], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
