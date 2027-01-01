"""Colector «Empleos LATAM» (sección secundaria, sin referido).

Fuentes gratuitas con atribución obligatoria:
- Jobicy API (geo=latam): acreditar a Jobicy con enlace directo y que el
  botón de aplicar vaya a la URL original del feed.
- Remote OK API: enlace de vuelta con follow (sin nofollow) a la URL en
  Remote OK y mención de la fuente; solo vacantes cuya ubicación declara
  Latin America / Worldwide / Mexico.

La sección IA de referidos nunca se mezcla con esta: aquí el botón va a la
fuente original y la ficha lo dice sin rodeos. Las vacantes expiran solas:
Jobicy trae expiryDate; Remote OK se retira a los 45 días de publicado.
El build filtra lo vencido aunque el colector no haya corrido ese día.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
import urllib.request
from datetime import date, timedelta
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fechas import hoy_mexico  # noqa: E402

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "empleos_latam.json"
JOBICY_URL = "https://jobicy.com/api/v2/remote-jobs?count=50&geo=latam"
REMOTEOK_URL = "https://remoteok.com/api"
REMOTEOK_MAX_AGE_DAYS = 45
_LATAM_LOCATION = re.compile(r"latin america|worldwide|mexico|méxico|latam", re.I)


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")[:80]


def clean_excerpt(text: str) -> str:
    """Texto plano sin entidades HTML («&hellip;» → «…») ni etiquetas."""
    plain = text or ""
    for _ in range(3):  # algunas fuentes doblemente codifican (&amp;hellip;)
        decoded = html.unescape(plain)
        if decoded == plain:
            break
        plain = decoded
    plain = re.sub(r"<[^>]+>", " ", plain)
    plain = re.sub(r"\s+", " ", plain).strip()[:420]
    return re.sub(r"&[a-zA-Z#0-9]*$", "…", plain)  # entidad truncada al cortar


def _date_only(value: str | None) -> str:
    return (value or "")[:10]


def normalize_jobicy(job: dict) -> dict | None:
    if not job.get("jobTitle") or not job.get("url"):
        return None
    return {
        "id": f"jobicy-{job['id']}",
        "slug": slugify(f"{job['jobTitle']}-{job.get('companyName','')}") + f"-{job['id']}",
        "title": job["jobTitle"].strip(),
        "company": (job.get("companyName") or "").strip(),
        "geo": (job.get("jobGeo") or "LATAM").strip(),
        "type": ", ".join(job.get("jobType") or []),
        "level": (job.get("jobLevel") or "").strip(),
        "industry": ", ".join(job.get("jobIndustry") or []),
        "excerpt": clean_excerpt(job.get("jobExcerpt") or ""),
        "salary": "",
        "source": "Jobicy",
        "source_url": job["url"],
        "apply_url": job["url"],
        "published": _date_only(job.get("pubDate")),
        "expires": _date_only(job.get("expiryDate")),
    }


def normalize_remoteok(job: dict, today: date | None = None) -> dict | None:
    location = job.get("location") or ""
    if not job.get("position") or not job.get("url"):
        return None
    if not _LATAM_LOCATION.search(location):
        return None
    published = _date_only(job.get("date"))
    try:
        expires = (date.fromisoformat(published) + timedelta(days=REMOTEOK_MAX_AGE_DAYS)).isoformat()
    except ValueError:
        return None
    salary = ""
    if job.get("salary_min") and job.get("salary_max"):
        salary = f"US${int(job['salary_min']):,}–{int(job['salary_max']):,} / año"
    excerpt = job.get("description") or ""
    return {
        "id": f"remoteok-{job['id']}",
        "slug": slugify(f"{job['position']}-{job.get('company','')}") + f"-{job['id']}",
        "title": job["position"].strip(),
        "company": (job.get("company") or "").strip(),
        "geo": location.strip(),
        "type": "",
        "level": "",
        "industry": ", ".join(job.get("tags") or []),
        "excerpt": clean_excerpt(excerpt),
        "salary": salary,
        "source": "Remote OK",
        "source_url": job["url"],
        "apply_url": job["url"],
        "published": published,
        "expires": expires,
    }


def is_live(job: dict, today: date) -> bool:
    try:
        return date.fromisoformat(job["expires"]) >= today
    except (KeyError, ValueError):
        return False


def _fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "TrabajaIA/1.0 (+https://trabajaia.com/empleos-latam/)"})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - URLs fijas
        return json.loads(resp.read().decode("utf-8"))


def collect(today: date | None = None) -> list[dict]:
    today = today or hoy_mexico()
    jobs: list[dict] = []
    for raw in _fetch_json(JOBICY_URL).get("jobs", []):
        job = normalize_jobicy(raw)
        if job:
            jobs.append(job)
    for raw in _fetch_json(REMOTEOK_URL)[1:]:  # [0] = aviso legal de la API
        job = normalize_remoteok(raw, today)
        if job:
            jobs.append(job)
    seen: set[str] = set()
    live = []
    for job in sorted(jobs, key=lambda j: j["published"], reverse=True):
        key = (job["title"].lower(), job["company"].lower())
        if key in seen or not is_live(job, today):
            continue
        seen.add(key)
        live.append(job)
    return live


def main() -> int:
    jobs = collect()
    DATA_FILE.write_text(
        json.dumps({"updated": hoy_mexico().isoformat(), "jobs": jobs},
                   ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(f"empleos_latam: {len(jobs)} vacantes vivas -> {DATA_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
