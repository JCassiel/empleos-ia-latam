"""Colectores para APIs públicas de tableros ATS (Greenhouse, Lever, Ashby)."""

from __future__ import annotations

import html
import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.parse import quote, urljoin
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


def default_text_fetcher(url: str) -> str:
    """Pide una página pública HTML/XML con User-Agent identificable."""
    req = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urlopen(req, timeout=DEFAULT_TIMEOUT_SECONDS) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def _safe_text_fetch(
    url: str,
    fetcher: Callable[[str], Any] | None,
    delay: float = 0.0,
) -> str | None:
    """Obtiene texto HTML/XML o devuelve None si falla una sub-petición opcional."""
    fetch = fetcher or default_text_fetcher
    if fetcher is None and delay > 0:
        time.sleep(delay)
    try:
        res = fetch(url)
        return res if isinstance(res, str) else None
    except Exception:
        return None


def _normalize_hourly_comp(raw: str) -> str:
    """Normaliza cadenas como '$80 – $150 per hour' o 'US$30–US$80 per hour' a '$30–$80/hr'."""
    text = re.sub(r"\s+", " ", (raw or "")).strip()
    if not text:
        return ""
    m = re.search(
        r"(?:US\s*)?\$\s*(\d+(?:\.\d+)?)(?:\s*[–-]\s*(?:US\s*)?\$?\s*(\d+(?:\.\d+)?))?\s*(?:USD)?\s*(?:/\s*(?:hr|hour|hora)|per\s+hour)\b",
        text,
        re.IGNORECASE,
    )
    if m:
        low, high = m.group(1), m.group(2)
        return f"${low}–${high}/hr" if high else f"${low}/hr"
    m_up = re.search(
        r"Up\s+to\s+(?:US\s*\$?\s*)?(\d+(?:\.\d+)?)\s*(?:USD)?\s*(?:/\s*(?:hr|hour)|per\s+hour)\b",
        text,
        re.IGNORECASE,
    )
    if m_up:
        return f"Up to ${m_up.group(1)}/hr"
    return ""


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


def collect_anyoneai_board(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Recolecta vacantes públicas desde jobs.anyoneai.com (sin login)."""
    fetch = fetcher or default_text_fetcher
    base_url = str(source.get("board_url") or "https://jobs.anyoneai.com/")
    raw_html = str(fetch(base_url))

    card_pattern = re.compile(
        r'<a[^>]+href="(/jobs/[0-9a-f-]{36})"[^>]*></a>(.*?)<a[^>]+href="\1"[^>]*>\s*Apply',
        re.S | re.I,
    )
    results: list[RawATSJob] = []
    seen_hrefs: set[str] = set()
    detail_fetches = 0
    max_details = int(source.get("max_items") or 30)

    for m in card_pattern.finditer(raw_html):
        rel_href, inner = m.group(1), m.group(2)
        if rel_href in seen_hrefs:
            continue
        seen_hrefs.add(rel_href)
        h3 = re.search(r"<h3[^>]*>(.*?)</h3>", inner, re.S | re.I)
        title = strip_html(h3.group(1)) if h3 else ""
        if not title:
            continue
        spans = [strip_html(s) for s in re.findall(r"<span[^>]*>(.*?)</span>", inner, re.S | re.I)]
        spans = [s for s in spans if s]

        pay_raw = next((s for s in spans if "$" in s), "")
        comp = _normalize_hourly_comp(pay_raw) or pay_raw
        dept_candidates = [s for s in spans if s in ("AI Training", "STEM", "Software Engineering", "Finance", "Anyone AI Internal Team")]
        dept = dept_candidates[0] if dept_candidates else ""
        location = next(
            (
                s
                for s in spans
                if s != pay_raw
                and s != dept
                and not re.search(r"\b(?:mo|wk|d|day|days|week|month)s?\s+ago\b", s, re.I)
            ),
            "Sin ubicación",
        )
        is_remote = bool(REMOTE_HINT_RE.search(location))
        job_url = urljoin(base_url, rel_href)
        desc = f"{title} ({dept}) — {location}".strip(" —-")

        # Inspeccionar ficha pública solo para candidatas potencialmente elegibles en MX/Remoto.
        loc_low = location.lower()
        looks_mx_or_global = "mexico" in loc_low or "méxico" in loc_low or loc_low == "fully remote" or "latam" in loc_low
        if looks_mx_or_global and "internal team" not in dept.lower() and detail_fetches < max_details:
            detail_html = _safe_text_fetch(job_url, fetcher, delay=0.15)
            if detail_html:
                detail_fetches += 1
                detail_text = strip_html(detail_html)
                desc = detail_text[:3000]
                detail_comp = _normalize_hourly_comp(detail_text) or _extract_comp_snippet(detail_text)
                if detail_comp:
                    comp = detail_comp
                elif not comp:
                    comp = ""

        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="anyoneai_board",
                external_id=rel_href.rsplit("/", 1)[-1],
                title=title,
                location=location,
                is_remote=is_remote,
                url=job_url,
                department=dept,
                updated_at=None,
                description_text=desc,
                compensation_text=comp,
            )
        )
    return results


def collect_terac_board(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Recolecta oportunidades públicas desde terac.com/opportunities (respetando robots.txt)."""
    fetch = fetcher or default_text_fetcher
    base_url = str(source.get("board_url") or "https://terac.com/opportunities")
    raw_html = str(fetch(base_url))

    card_pattern = re.compile(
        r'<a\b[^>]+href="(/opportunities/[A-Za-z0-9_-]+)"[^>]*>(.*?)</a>',
        re.S | re.I,
    )
    results: list[RawATSJob] = []
    seen_hrefs: set[str] = set()
    detail_fetches = 0
    max_details = int(source.get("max_items") or 25)
    role_filter = source.get("role_filter") or {}
    inc_kw = [str(k).lower() for k in role_filter.get("include_keywords", [])]
    exc_kw = [str(k).lower() for k in role_filter.get("exclude_keywords", [])]

    for m in card_pattern.finditer(raw_html):
        rel_href, inner = m.group(1), m.group(2)
        if rel_href in seen_hrefs:
            continue
        seen_hrefs.add(rel_href)
        title_m = re.search(
            r'class="[^"]*font-semibold[^"]*"[^>]*>(.*?)</div>',
            inner,
            re.S | re.I,
        )
        title = strip_html(title_m.group(1)) if title_m else ""
        if not title:
            continue
        card_text = strip_html(inner)
        if "this listing has closed" in card_text.lower():
            continue

        job_url = urljoin("https://terac.com", rel_href)
        desc = card_text
        comp = _normalize_hourly_comp(card_text)
        location = "Remote" if "remote" in card_text.lower() else "Sin ubicación"
        is_remote = "remote" in card_text.lower()

        # Solo abrir detalle en candidatas de IA/evaluación para verificar modalidad y paga reales.
        title_low = title.lower()
        worth_detail = (
            (not exc_kw or not any(k in title_low for k in exc_kw))
            and (not inc_kw or any(k in title_low or k in card_text.lower() for k in inc_kw))
        )
        if worth_detail and detail_fetches < max_details:
            detail_html = _safe_text_fetch(job_url, fetcher, delay=0.2)
            if detail_html:
                detail_fetches += 1
                detail_text = strip_html(detail_html)
                if "this listing has closed" in detail_text.lower():
                    continue
                desc = detail_text[:3500]
                if "remote" in detail_text.lower():
                    is_remote = True
                    location = "Remote"
                pay_hourly = _normalize_hourly_comp(detail_text)
                if pay_hourly:
                    comp = pay_hourly
                else:
                    earn_m = re.search(
                        r"Earn\s+\$[\d,]+(?:\s+per\s+[a-zA-Z]+|\s+one-time)?",
                        detail_text,
                        re.I,
                    )
                    if earn_m:
                        comp = earn_m.group(0).strip()

        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="terac_board",
                external_id=rel_href.rsplit("/", 1)[-1],
                title=title,
                location=location,
                is_remote=is_remote,
                url=job_url,
                department="AI Training",
                updated_at=None,
                description_text=desc,
                compensation_text=comp,
            )
        )
    return results


def collect_alignerr_board(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Recolecta roles públicos desde www.alignerr.com/jobs (sin login)."""
    fetch = fetcher or default_text_fetcher
    base_url = str(source.get("board_url") or "https://www.alignerr.com/jobs")
    raw_html = str(fetch(base_url))

    card_pattern = re.compile(
        r'<a\b[^>]+href="(/jobs/[^"]+)"[^>]*>(.*?)</a>',
        re.S | re.I,
    )
    results: list[RawATSJob] = []
    seen_hrefs: set[str] = set()
    detail_by_title: dict[str, str] = {}
    max_details = int(source.get("max_items") or 12)

    for m in card_pattern.finditer(raw_html):
        rel_href, inner = m.group(1), m.group(2)
        if rel_href in seen_hrefs:
            continue
        seen_hrefs.add(rel_href)
        h3 = re.search(r"<h3[^>]*>(.*?)</h3>", inner, re.S | re.I)
        title = strip_html(h3.group(1)) if h3 else ""
        if not title:
            continue
        ps = [strip_html(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", inner, re.S | re.I)]
        summary_p = ps[0] if len(ps) >= 1 else ""
        comp_raw = next((p for p in ps[1:] if "$" in p), "")
        comp = _normalize_hourly_comp(comp_raw) or comp_raw
        location = next((p for p in ps[1:] if p and p != comp_raw), "Remote")
        is_remote = bool(REMOTE_HINT_RE.search(location))
        job_url = urljoin("https://www.alignerr.com", rel_href)

        # Desduplicar consultas de detalle por título exacto para respetar ritmo y verificar EE.UU.-only.
        desc = summary_p
        if title not in detail_by_title and len(detail_by_title) < max_details:
            detail_html = _safe_text_fetch(job_url, fetcher, delay=0.2)
            if detail_html:
                detail_by_title[title] = strip_html(detail_html)[:3500]
            else:
                detail_by_title[title] = summary_p
        if title in detail_by_title:
            desc = detail_by_title[title]

        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="alignerr_board",
                external_id=rel_href.rsplit("/", 1)[-1],
                title=title,
                location=location,
                is_remote=is_remote,
                url=job_url,
                department="AI Training",
                updated_at=None,
                description_text=desc,
                compensation_text=comp,
            )
        )
    return results


def collect_micro1_sitemap(
    source: dict[str, Any],
    fetcher: Callable[[str], Any] | None = None,
) -> list[RawATSJob]:
    """Inspecciona el sitemap público de jobs.micro1.ai y sus metas públicas SSR."""
    fetch = fetcher or default_text_fetcher
    sitemap_url = str(source.get("board_url") or "https://jobs.micro1.ai/sitemap.xml")
    xml_text = str(fetch(sitemap_url))
    locs = re.findall(r"<loc>(https://jobs\.micro1\.ai/post/[^<]+)</loc>", xml_text)
    max_items = int(source.get("max_items") or 10)

    results: list[RawATSJob] = []
    for post_url in locs[:max_items]:
        page_html = _safe_text_fetch(post_url, fetcher, delay=0.2)
        if not page_html:
            continue
        title_m = re.search(r"<title[^>]*>(.*?)</title>", page_html, re.S | re.I)
        raw_title = strip_html(title_m.group(1)) if title_m else ""
        title = re.sub(r"\s*\|\s*Apply on Job\s*$", "", raw_title, flags=re.I).strip()
        desc_m = re.search(
            r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']',
            page_html,
            re.I,
        )
        desc = strip_html(desc_m.group(1)) if desc_m else ""
        # La página SSR de micro1 no expone ubicación, elegibilidad LATAM ni tarifa.
        results.append(
            RawATSJob(
                source_id=source["id"],
                platform_id=source["platform_id"],
                company=source["company"],
                ats="micro1_sitemap",
                external_id=post_url.rstrip("/").rsplit("/", 1)[-1],
                title=title,
                location="Sin ubicación pública en SSR",
                is_remote=bool(REMOTE_HINT_RE.search(f"{title} {desc}")),
                url=post_url,
                department="",
                updated_at=None,
                description_text=desc,
                compensation_text=_extract_comp_snippet(desc),
            )
        )
    return results


COLLECTORS: dict[str, Callable[[dict[str, Any], Callable[[str], Any] | None], list[RawATSJob]]] = {
    "greenhouse": collect_greenhouse,
    "lever": collect_lever,
    "ashby": collect_ashby,
    "anyoneai_board": collect_anyoneai_board,
    "terac_board": collect_terac_board,
    "alignerr_board": collect_alignerr_board,
    "micro1_sitemap": collect_micro1_sitemap,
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
