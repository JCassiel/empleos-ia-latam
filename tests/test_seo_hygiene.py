"""Tests de higiene SEO y lenguaje prohibido (Semana 1)."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

FORBIDDEN_PROMISES = [
    re.compile(r"(?<!no\s)(?<!no está\s)(?<!no están\s)(?<!ni\s)\bgarantizad[oa]s?\b", re.I),
    re.compile(r"\bdinero\s+f[aá]cil\b", re.I),
    re.compile(r"\bcontrataci[oó]n\s+segura\b", re.I),
]

REQUIRED_HUBS = [
    "mercor",
    "alignerr",
    "outlier",
    "anyoneai",
    "micro1",
    "ypai",
    "telus",
    "dataannotation",
]


def _read_sitemap_urls() -> list[str]:
    sm = SITE / "sitemap.xml"
    assert sm.is_file(), "Falta site/sitemap.xml (ejecuta scripts/build.py)"
    tree = ET.parse(sm)
    return [el.text for el in tree.iter() if el.tag.endswith("loc") and el.text]


def test_sitemap_url_count_in_target_range():
    urls = _read_sitemap_urls()
    assert 200 <= len(urls) <= 280, f"Sitemap tiene {len(urls)} URLs (meta: 200-280)"
    assert not any("/noticias/" in u for u in urls), "Noticias Discover no deben estar en sitemap"
    assert not any(re.search(r"/empleos-latam/[^/]+/?$", u) for u in urls), (
        "Fichas individuales /empleos-latam/<slug>/ no deben estar en sitemap"
    )


def test_noticias_and_latam_detail_are_noindex_single_tag():
    noticias_index = (SITE / "noticias" / "index.html").read_text(encoding="utf-8")
    tags = re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', noticias_index, re.I)
    assert tags == ["noindex, follow"], f"/noticias/ robots meta inesperado: {tags}"

    noticia_dirs = sorted(p for p in (SITE / "noticias").iterdir() if p.is_dir())
    assert noticia_dirs, "El contenido existente de noticias no debe borrarse"
    sample = (noticia_dirs[0] / "index.html").read_text(encoding="utf-8")
    sample_tags = re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', sample, re.I)
    assert sample_tags == ["noindex, follow"], f"Nota Discover robots inesperado: {sample_tags}"

    latam_dirs = sorted(p for p in (SITE / "empleos-latam").iterdir() if p.is_dir() and p.name != "mexico")
    detail = next((d / "index.html" for d in latam_dirs if "SIN REFERIDO" in (d / "index.html").read_text(encoding="utf-8")), None)
    assert detail is not None, "Debe existir al menos una ficha /empleos-latam/<slug>/"
    dtags = re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', detail.read_text(encoding="utf-8"), re.I)
    assert dtags == ["noindex, follow"], f"Ficha empleos-latam robots inesperado: {dtags}"


def test_required_platform_hubs_exist():
    for slug in REQUIRED_HUBS:
        hub = SITE / "plataformas" / f"{slug}.html"
        hub_dir = SITE / "plataformas" / slug / "index.html"
        assert hub.is_file() or hub_dir.is_file(), f"Falta hub /plataformas/{slug}/"


def test_jobposting_has_valid_through_max_30_days():
    today = date.today()
    checked = 0
    for f in sorted((SITE / "empleos").glob("*/index.html")):
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError:
                continue
            if data.get("@type") == "JobPosting":
                checked += 1
                assert data.get("datePosted"), f"Falta datePosted en {f}"
                assert data.get("hiringOrganization"), f"Falta hiringOrganization en {f}"
                assert data.get("jobLocationType") == "TELECOMMUTE", f"Falta TELECOMMUTE en {f}"
                assert data.get("applicantLocationRequirements"), f"Falta applicantLocationRequirements en {f}"
                vt = data.get("validThrough")
                assert vt, f"Falta validThrough en {f}"
                vt_date = date.fromisoformat(vt[:10])
                delta = (vt_date - today).days
                assert 0 <= delta <= 31, f"validThrough fuera de rango (<=30d) en {f}: {vt} (delta={delta})"
    assert checked >= 100, f"Se esperaban >=100 JobPosting vivos, hubo {checked}"


def test_no_forbidden_promises_in_key_templates():
    targets = [
        ROOT / "src" / "templates" / "index.html",
        ROOT / "src" / "templates" / "plataforma.html",
        ROOT / "docs" / "SEO_POLICY.md",
    ]
    for path in targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        # Ignore policy listing lines that intentionally quote banned phrases
        if path.name == "SEO_POLICY.md":
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if "prometen horas fijas garantizadas" in line.lower():
                continue
            for pat in FORBIDDEN_PROMISES:
                match = pat.search(line)
                assert not match, f"Promesa prohibida '{match.group(0)}' en {path}:{lineno}"


def test_closed_roles_have_301_redirects():
    redirects = (SITE / "_redirects").read_text(encoding="utf-8")
    roles = json.loads((ROOT / "data" / "roles.json").read_text(encoding="utf-8"))
    for role in roles:
        if role.get("status") == "closed":
            rid = role["id"]
            pid = role["platform_id"]
            assert f"/empleos/{rid}/ /plataformas/{pid}/ 301!" in redirects


def test_seo_policy_documents_weekly_cap():
    policy = (ROOT / "docs" / "SEO_POLICY.md").read_text(encoding="utf-8")
    assert "5 URLs editoriales nuevas por semana" in policy


def test_cobrar_usd_latam_is_indexable_and_in_sitemap():
    # Guía de monetización prioritaria: noindex también la deja fuera
    # de AI Overviews/AI Mode, así que debe quedar indexable.
    page = (SITE / "cobrar-usd-latam" / "index.html").read_text(encoding="utf-8")
    tags = re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', page, re.I)
    assert tags and "noindex" not in tags[0], f"/cobrar-usd-latam/ no debe ser noindex: {tags}"
    assert any(u.endswith("/cobrar-usd-latam/") for u in _read_sitemap_urls())


def test_sitemap_no_apunta_a_redirecciones_ni_cerradas_y_descubre_indexable():
    # Las fichas cerradas responden 301 a su plataforma: en el sitemap
    # solo desperdician rastreo. /descubre/ (swipe insignia) sí indexa.
    urls = _read_sitemap_urls()
    redirects = (SITE / "_redirects").read_text(encoding="utf-8")
    redirect_sources = {
        line.split()[0] for line in redirects.splitlines()
        if line.split() and line.split()[0].startswith("/")
    }
    for url in urls:
        path = "/" + url.split("/", 3)[3] if url.count("/") >= 3 else "/"
        assert path not in redirect_sources, f"Sitemap apunta a 301: {url}"
    roles = json.loads((ROOT / "data" / "roles.json").read_text(encoding="utf-8"))
    for role in roles:
        if role.get("status") == "closed":
            assert not any(u.endswith(f"/empleos/{role['id']}/") for u in urls)
    page = (SITE / "descubre" / "index.html").read_text(encoding="utf-8")
    tags = re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', page, re.I)
    assert tags and "noindex" not in tags[0], f"/descubre/ no debe ser noindex: {tags}"
    assert any(u.endswith("/descubre/") for u in urls)


def test_worker_redirige_fichas_cerradas():
    # El Worker sirve ASSETS y se salta _redirects: el mapa de
    # cerradas debe venir inyectado en site/_worker.js por el build.
    worker = (SITE / "_worker.js").read_text(encoding="utf-8")
    assert "__CLOSED_REDIRECTS__" not in worker
    roles = json.loads((ROOT / "data" / "roles.json").read_text(encoding="utf-8"))
    for role in roles:
        if role.get("status") == "closed":
            assert f'"/empleos/{role["id"]}/": "/plataformas/{role["platform_id"]}/"' in worker
