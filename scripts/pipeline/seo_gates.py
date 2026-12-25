"""Compuertas automáticas de SEO para el sitio generado (`site/`)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "pipeline"

from . import ROOT_DIR

DEFAULT_SITE_DIR = ROOT_DIR / "site"
DEFAULT_DOMAIN = "trabajaia.com"

CANONICAL_RE = re.compile(r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']+)["\']', re.I)
OG_TITLE_RE = re.compile(r'<meta\s+property=["\']og:title["\']\s+content=["\'][^"\']+["\']', re.I)
OG_DESC_RE = re.compile(r'<meta\s+property=["\']og:description["\']\s+content=["\'][^"\']+["\']', re.I)
TWITTER_CARD_RE = re.compile(r'<meta\s+name=["\']twitter:card["\']\s+content=["\'][^"\']+["\']', re.I)
HREFLANG_RE = re.compile(r'<link\s+rel=["\']alternate["\']\s+hreflang=["\'](es|en|x-default)["\']\s+href=["\']https://[^"\']+["\']', re.I)
ROBOTS_META_RE = re.compile(
    r"""<meta\s+name=["'](?:robots|googlebot)["']\s+content=["']([^"']*)["']""",
    re.I,
)
JSONLD_RE = re.compile(r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>', re.S | re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _extract_jsonld_types(html_text: str) -> tuple[list[str], list[str]]:
    types: list[str] = []
    errors: list[str] = []
    for raw_block in JSONLD_RE.findall(html_text):
        try:
            parsed = json.loads(raw_block)
        except json.JSONDecodeError as exc:
            errors.append(f"JSON-LD inválido: {exc}")
            continue
        objs = parsed if isinstance(parsed, list) else [parsed]
        for obj in objs:
            if isinstance(obj, dict) and "@type" in obj:
                t = obj["@type"]
                if isinstance(t, list):
                    types.extend(str(x) for x in t)
                else:
                    types.append(str(t))
    return types, errors


def _sitemap_page(site_dir: Path, domain: str, loc: str) -> Path | None:
    parsed = urlparse(loc)
    if parsed.scheme != "https" or parsed.netloc != domain:
        return None
    rel = parsed.path.strip("/")
    if not rel:
        return site_dir / "index.html"
    candidate = site_dir / rel
    for path in (candidate, candidate / "index.html", site_dir / f"{rel}.html"):
        if path.is_file():
            return path
    return None


def _is_bilingual_rel(site_dir: Path, rel_posix: str) -> bool:
    if rel_posix in ("index.html", "en/index.html"):
        return True
    if rel_posix.startswith("en/jobs/") and rel_posix != "en/jobs/index.html":
        return True
    if rel_posix.startswith("empleos/") and rel_posix != "empleos/index.html":
        parts = rel_posix.split("/")
        role_id = parts[1] if len(parts) >= 3 else ""
        return bool(role_id and (site_dir / "en" / "jobs" / role_id / "index.html").is_file())
    if rel_posix.startswith("plataformas/") and rel_posix != "plataformas/index.html":
        slug = rel_posix.removeprefix("plataformas/")
        return (site_dir / "en" / "platforms" / slug).is_file()
    if rel_posix.startswith("en/platforms/") and rel_posix != "en/platforms/index.html":
        return True
    return False


def run_seo_gates(site_dir: Path = DEFAULT_SITE_DIR, domain: str = DEFAULT_DOMAIN) -> dict[str, Any]:
    """Ejecuta todas las compuertas SEO sobre `site_dir` y devuelve el reporte."""
    errors: list[str] = []
    if not site_dir.is_dir():
        return {"ok": False, "domain": domain, "pages_checked": 0, "sitemap_urls": 0, "errors": [f"No existe {site_dir}"]}

    html_files = sorted(site_dir.rglob("*.html"))
    pages_checked = 0
    job_posting_pages = 0
    page_metadata: dict[Path, tuple[str, bool]] = {}
    for path in html_files:
        rel = path.relative_to(site_dir).as_posix()
        if rel == "404.html":
            continue
        pages_checked += 1
        text = path.read_text(encoding="utf-8")

        can_match = CANONICAL_RE.search(text)
        canonical = unescape(can_match.group(1)) if can_match else ""
        noindex = any(
            {"noindex", "none"}.intersection(re.split(r"[,\s]+", directives.lower()))
            for directives in ROBOTS_META_RE.findall(text)
        )
        page_metadata[path] = (canonical, noindex)
        if not can_match:
            errors.append(f"{rel}: falta <link rel='canonical'>")
        elif not can_match.group(1).startswith(f"https://{domain}/"):
            errors.append(f"{rel}: canonical fuera de dominio ({can_match.group(1)})")

        if not OG_TITLE_RE.search(text):
            errors.append(f"{rel}: falta meta og:title")
        if not OG_DESC_RE.search(text):
            errors.append(f"{rel}: falta meta og:description")
        if not TWITTER_CARD_RE.search(text):
            errors.append(f"{rel}: falta meta twitter:card")

        if _is_bilingual_rel(site_dir, rel):
            langs = {m.lower() for m in HREFLANG_RE.findall(text)}
            missing_langs = {"es", "en", "x-default"} - langs
            if missing_langs:
                errors.append(f"{rel}: faltan etiquetas hreflang {sorted(missing_langs)}")

        jsonld_types, jsonld_errors = _extract_jsonld_types(text)
        for jerr in jsonld_errors:
            errors.append(f"{rel}: {jerr}")

        if rel == "index.html":
            if "FAQPage" not in jsonld_types:
                errors.append("index.html: falta JSON-LD FAQPage")
            if "JobPosting" in jsonld_types:
                errors.append("index.html: JobPosting solo va en la ficha, no en home")
        elif rel in ("empleos/index.html", "en/jobs/index.html"):
            if "JobPosting" in jsonld_types:
                errors.append(f"{rel}: JobPosting solo va en la ficha, no en listados")
        elif rel.startswith(("empleos/", "en/jobs/")) and 'data-job-status="closed"' in text:
            if "JobPosting" in jsonld_types:
                errors.append(f"{rel}: una ficha histórica no puede emitir JobPosting")
        elif rel.startswith("empleos/") and rel != "empleos/index.html":
            if "JobPosting" in jsonld_types:
                job_posting_pages += 1
            elif "Paga no publicada" not in text and "No publicada" not in text:
                errors.append(f"{rel}: falta JSON-LD JobPosting en rol con paga publicada")

    if job_posting_pages == 0:
        errors.append("No se encontró JSON-LD JobPosting en las fichas /empleos/*/")

    # Sitemap XML
    sitemap_path = site_dir / "sitemap.xml"
    sitemap_urls = 0
    if not sitemap_path.is_file():
        errors.append("Falta sitemap.xml")
    else:
        try:
            root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            seen_locs: set[str] = set()
            for url_el in root.findall("sm:url", ns):
                sitemap_urls += 1
                loc = (url_el.findtext("sm:loc", default="", namespaces=ns) or "").strip()
                lastmod = (url_el.findtext("sm:lastmod", default="", namespaces=ns) or "").strip()
                if not loc.startswith(f"https://{domain}/"):
                    errors.append(f"sitemap.xml: <loc> inválido '{loc}'")
                if loc.endswith("/404.html"):
                    errors.append("sitemap.xml: no debe incluir /404.html")
                if loc in seen_locs:
                    errors.append(f"sitemap.xml: <loc> duplicado '{loc}'")
                seen_locs.add(loc)
                if not DATE_RE.match(lastmod):
                    errors.append(f"sitemap.xml: <lastmod> inválido '{lastmod}' en '{loc}'")
                if loc:
                    metadata = page_metadata.get(_sitemap_page(site_dir, domain, loc))
                    if metadata is None:
                        errors.append(f"sitemap.xml: <loc> apunta a página inexistente '{loc}'")
                    else:
                        canonical, noindex = metadata
                        if canonical != loc:
                            errors.append(
                                f"sitemap.xml: <loc> no coincide con la canónica de su página '{loc}'"
                            )
                        if noindex:
                            errors.append(f"sitemap.xml: <loc> apunta a página con noindex '{loc}'")
            if sitemap_urls == 0:
                errors.append("sitemap.xml: no contiene URLs")
        except ET.ParseError as exc:
            errors.append(f"sitemap.xml inválido XML: {exc}")

    # robots.txt
    robots_path = site_dir / "robots.txt"
    if not robots_path.is_file():
        errors.append("Falta robots.txt")
    else:
        robots_text = robots_path.read_text(encoding="utf-8")
        expected_sitemap_line = f"Sitemap: https://{domain}/sitemap.xml"
        if expected_sitemap_line not in robots_text:
            errors.append(f"robots.txt: falta '{expected_sitemap_line}'")

    return {
        "ok": len(errors) == 0,
        "domain": domain,
        "pages_checked": pages_checked,
        "sitemap_urls": sitemap_urls,
        "error_count": len(errors),
        "errors": errors,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compuertas SEO automáticas para TrabajaIA")
    parser.add_argument("--site-dir", type=Path, default=DEFAULT_SITE_DIR)
    parser.add_argument("--domain", default=DEFAULT_DOMAIN)
    parser.add_argument("--report", type=Path, default=None, help="Ruta opcional para guardar JSON.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = run_seo_gates(site_dir=args.site_dir, domain=args.domain)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not report["ok"]:
        print(f"SEO GATES FALLARON ({report['error_count']} errores):", file=sys.stderr)
        for err in report["errors"][:25]:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(
        f"SEO gates OK: {report['pages_checked']} páginas HTML y "
        f"{report['sitemap_urls']} URLs en sitemap verificadas."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
