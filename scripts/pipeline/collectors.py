"""Colectores para APIs públicas de tableros ATS (Greenhouse, Lever, Ashby)."""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.parse import quote
from urllib.request import Request, urlopen

USER_AGENT = "TrabajaIA/1.0 (+https://trabajaia.com)"
DEFAULT_TIMEOUT_SECONDS = 20

REMOTE_HINT_RE = re.compile(
    r"\b(remote|remoto|remota|anywhere|worldwide|global|work from home|wfh|teletrabajo|latam|latin america|mexico|méxico)\b",
    re.IGNORECASE,
)


@dataclass
class RawATSJob:
    source_id: str
    platform_id: str
    company: str
    ats: str
    external_id: str
    title: str
    location: str
    is_remote: bool
    url: str
    department: str
    updated_at: str | None
    description_text: str
    compensation_text: str


def default_json_fetcher(url: str) -> Any:
    """Pide un endpoint JSON público con User-Agent identificable."""
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=DEFAULT_TIMEOUT_SECONDS) as resp:
        return json.loads(resp.read().decode("utf-8"))


def strip_html(raw_html: str) -> str:
    """Convierte HTML escapado o crudo a texto plano limpio."""
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    without_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", unescaped, flags=re.S | re.I)
    without_tags = re.sub(r"<[^>]+>", " ", without_scripts)
    return re.sub(r"\s+", " ", without_tags).strip()


def _normalize_iso_date(value: Any) -> str | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
    text = str(value).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", text)
    return m.group(1) if m else None


def _extract_comp_snippet(text: str) -> str:
    """Busca una mención explícita de tarifa por hora/compensación en el texto."""
    if not text:
        return ""
    m = re.search(
        r"\$\s*\d+(?:\.\d+)?(?:\s*[–-]\s*\$?\d+(?:\.\d+)?)?\s*(?:USD)?\s*/\s*(?:hr|hour|hora)\b",
        text,
        re.IGNORECASE,
    )
    if m:
        return m.group(0).strip()
    return ""


def collect_greenhouse(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Recolecta vacantes públicas desde boards-api.greenhouse.io."""
    fetch = fetcher or default_json_fetcher
    token = quote(str(source["board_token"]), safe="")
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
    payload = fetch(url)
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise ValueError(f"Respuesta Greenhouse inesperada para '{source['id']}'")

    results: list[RawATSJob] = []
    for item in payload["jobs"]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        job_url = str(item.get("absolute_url") or "").strip()
        if not title or not job_url:
            continue
        loc_obj = item.get("location")
        location = str(loc_obj.get("name") if isinstance(loc_obj, dict) else loc_obj or "").strip()
        departments = item.get("departments") or []
        dept = ""
        if isinstance(departments, list) and departments and isinstance(departments[0], dict):
            dept = str(departments[0].get("name") or "").strip()
        desc = strip_html(str(item.get("content") or ""))
        is_remote = bool(REMOTE_HINT_RE.search(location)) or "remote" in title.lower()
        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="greenhouse",
                external_id=str(item.get("id") or job_url),
                title=title,
                location=location or "Sin ubicación",
                is_remote=is_remote,
                url=job_url,
                department=dept,
                updated_at=_normalize_iso_date(item.get("updated_at") or item.get("first_published")),
                description_text=desc,
                compensation_text=_extract_comp_snippet(desc),
            )
        )
    return results


def collect_lever(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Recolecta vacantes públicas desde api.lever.co/v0/postings."""
    fetch = fetcher or default_json_fetcher
    token = quote(str(source["board_token"]), safe="")
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    payload = fetch(url)
    if not isinstance(payload, list):
        raise ValueError(f"Respuesta Lever inesperada para '{source['id']}'")

    results: list[RawATSJob] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        title = str(item.get("text") or item.get("title") or "").strip()
        job_url = str(item.get("hostedUrl") or item.get("applyUrl") or "").strip()
        if not title or not job_url:
            continue
        cats = item.get("categories") if isinstance(item.get("categories"), dict) else {}
        location = str(cats.get("location") or "").strip()
        all_locs = cats.get("allLocations") if isinstance(cats.get("allLocations"), list) else []
        if not location and all_locs:
            location = ", ".join(str(x) for x in all_locs if x)
        dept = str(cats.get("department") or cats.get("team") or "").strip()
        workplace = str(item.get("workplaceType") or "").strip().lower()
        is_remote = workplace == "remote" or bool(REMOTE_HINT_RE.search(location)) or "remote" in title.lower()
        desc = strip_html(str(item.get("description") or item.get("descriptionPlain") or ""))
        comp = ""
        salary_range = item.get("salaryRange")
        if isinstance(salary_range, dict) and salary_range.get("min"):
            interval = str(salary_range.get("interval") or "").lower()
            if "hour" in interval:
                smin = salary_range.get("min")
                smax = salary_range.get("max")
                comp = f"${smin}–${smax}/hr" if smax else f"${smin}/hr"
        if not comp:
            comp = _extract_comp_snippet(desc)
        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="lever",
                external_id=str(item.get("id") or job_url),
                title=title,
                location=location or "Sin ubicación",
                is_remote=is_remote,
                url=job_url,
                department=dept,
                updated_at=_normalize_iso_date(item.get("createdAt")),
                description_text=desc,
                compensation_text=comp,
            )
        )
    return results


def collect_ashby(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Recolecta vacantes públicas desde api.ashbyhq.com/posting-api."""
    fetch = fetcher or default_json_fetcher
    token = quote(str(source["board_token"]), safe="")
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true"
    payload = fetch(url)
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise ValueError(f"Respuesta Ashby inesperada para '{source['id']}'")

    results: list[RawATSJob] = []
    for item in payload["jobs"]:
        if not isinstance(item, dict):
            continue
        if item.get("isListed") is False:
            continue
        title = str(item.get("title") or "").strip()
        job_url = str(item.get("jobUrl") or item.get("applyUrl") or "").strip()
        if not title or not job_url:
            continue
        location = str(item.get("location") or "").strip()
        sec_locs = item.get("secondaryLocations") or []
        if isinstance(sec_locs, list) and sec_locs:
            extra_locs = [
                str(x.get("location") or "").strip()
                for x in sec_locs
                if isinstance(x, dict) and x.get("location")
            ]
            if extra_locs:
                location = ", ".join([p for p in [location, *extra_locs] if p])
        is_remote = (
            bool(item.get("isRemote"))
            or str(item.get("workplaceType") or "").strip().lower() == "remote"
            or bool(REMOTE_HINT_RE.search(location))
        )
        dept = str(item.get("department") or item.get("team") or "").strip()
        desc = strip_html(
            str(item.get("descriptionHtml") or item.get("descriptionPlain") or "")
        )
        comp = ""
        comp_obj = item.get("compensation")
        if isinstance(comp_obj, dict):
            comp_summary = str(comp_obj.get("compensationTierSummary") or "").strip()
            if comp_summary and ("/hr" in comp_summary.lower() or "hour" in comp_summary.lower()):
                comp = comp_summary.replace("per hour", "/hr")
        if not comp:
            comp = _extract_comp_snippet(desc)
        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="ashby",
                external_id=str(item.get("id") or job_url),
                title=title,
                location=location or "Sin ubicación",
                is_remote=is_remote,
                url=job_url,
                department=dept,
                updated_at=_normalize_iso_date(item.get("publishedAt")),
                description_text=desc,
                compensation_text=comp,
            )
        )
    return results


COLLECTORS: dict[str, Callable[[dict[str, Any], Callable[[str], Any] | None], list[RawATSJob]]] = {
    "greenhouse": collect_greenhouse,
    "lever": collect_lever,
    "ashby": collect_ashby,
}


def collect_source(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Despacha la recolección al colector ATS configurado para `source`."""
    ats = str(source.get("ats") or "").lower()
    fn = COLLECTORS.get(ats)
    if fn is None:
        raise ValueError(f"ATS no soportado '{ats}' en fuente '{source.get('id')}'")
    return fn(source, fetcher=fetcher)
