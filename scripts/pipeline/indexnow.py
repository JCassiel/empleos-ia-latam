"""Envío incremental a IndexNow solo para URLs nuevas/modificadas y solo con secreto."""

from __future__ import annotations

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request, urlopen

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "pipeline"

from . import ROOT_DIR

INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
USER_AGENT = "TrabajaIA/1.0 (+https://trabajaia.com)"


def parse_sitemap_entries(sitemap_path: Path) -> dict[str, str]:
    """Devuelve `{loc: lastmod}` a partir de `site/sitemap.xml`."""
    if not sitemap_path.is_file():
        raise ValueError(f"Sitemap no encontrado: {sitemap_path}")
    root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    out: dict[str, str] = {}
    for url_el in root.findall("sm:url", ns):
        loc = (url_el.findtext("sm:loc", default="", namespaces=ns) or "").strip()
        lastmod = (url_el.findtext("sm:lastmod", default="", namespaces=ns) or "").strip()
        if loc:
            out[loc] = lastmod
    return out


def compute_changed_urls(current: dict[str, str], previous: dict[str, str]) -> list[str]:
    """Devuelve en orden determinista las URLs nuevas o cuyo `lastmod` cambió."""
    return sorted(loc for loc, lmod in current.items() if previous.get(loc) != lmod)


def _default_poster(endpoint: str, payload: dict[str, Any]) -> int:
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        endpoint,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": USER_AGENT,
        },
    )
    with urlopen(req, timeout=20) as resp:
        return int(resp.status)


def submit_indexnow(
    *,
    site_dir: Path,
    domain: str,
    state_file: Path,
    api_key: str | None = None,
    write_key_file: bool = False,
    dry_run: bool = False,
    poster: Callable[[str, dict[str, Any]], int] | None = None,
) -> dict[str, Any]:
    """Envía solo URLs nuevas/cambiadas a IndexNow cuando `INDEXNOW_KEY` está configurada."""
    key = (api_key if api_key is not None else os.environ.get("INDEXNOW_KEY", "")).strip()
    if not key:
        return {
            "status": "skipped",
            "reason": "INDEXNOW_KEY_missing",
            "submitted_count": 0,
        }

    sitemap_entries = parse_sitemap_entries(site_dir / "sitemap.xml")
    previous: dict[str, str] = {}
    if state_file.is_file():
        try:
            loaded = json.loads(state_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("urls"), dict):
                previous = loaded["urls"]
        except (OSError, json.JSONDecodeError):
            previous = {}

    changed_urls = compute_changed_urls(sitemap_entries, previous)

    if write_key_file and not dry_run:
        key_path = site_dir / f"{key}.txt"
        key_path.write_text(key, encoding="utf-8")

    if not changed_urls:
        return {
            "status": "unchanged",
            "submitted_count": 0,
            "http_status": None,
        }

    batch = changed_urls[:10000]
    payload = {
        "host": domain,
        "key": key,
        "keyLocation": f"https://{domain}/{key}.txt",
        "urlList": batch,
    }

    if dry_run:
        return {
            "status": "dry_run",
            "submitted_count": len(batch),
            "http_status": None,
        }

    post_fn = poster or _default_poster
    status_code = post_fn(INDEXNOW_ENDPOINT, payload)
    if status_code not in (200, 202):
        raise RuntimeError(f"IndexNow devolvió HTTP {status_code}")

    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(
        json.dumps({"urls": sitemap_entries}, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {
        "status": "submitted",
        "submitted_count": len(batch),
        "http_status": status_code,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Envío incremental a IndexNow (solo con INDEXNOW_KEY)")
    parser.add_argument("--site-dir", type=Path, default=ROOT_DIR / "site")
    parser.add_argument("--domain", default="trabajaia.com")
    parser.add_argument("--state-file", type=Path, default=ROOT_DIR / "data" / "pipeline" / "indexnow_state.json")
    parser.add_argument("--write-key-file", action="store_true", help="Escribe {KEY}.txt en site_dir sin exponer la clave.")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        res = submit_indexnow(
            site_dir=args.site_dir,
            domain=args.domain,
            state_file=args.state_file,
            write_key_file=args.write_key_file,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"Error IndexNow: {exc}", file=sys.stderr)
        return 1
    print(f"IndexNow: estado={res['status']}, urls_enviadas={res['submitted_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
