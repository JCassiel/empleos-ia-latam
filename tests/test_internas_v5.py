"""Tests del diseño v5 Editorial Mineral ("La Mesa de Criterio" + Tino) en secciones internas."""

import json
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def test_internas_v5_tino_y_trust_banner_es_y_en(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    roles = json.loads((DATA / "roles.json").read_text(encoding="utf-8"))
    platforms = json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))
    active_ids = {
        p["id"] for p in platforms if p["status"] == "active" and p.get("mexico_eligible") is not False
    }
    open_roles = [
        r for r in roles if r["status"] == "open" and r["platform_id"] in active_ids and (r["mexico_eligible"] or str(r.get("location","")).startswith("Remoto · "))
    ]
    sample_role_id = open_roles[0]["id"]
    en_role_id = next(r["id"] for r in open_roles if r.get("summary_en"))
    sample_guide = sorted((out / "guias").glob("*.html"))[0]
    assert sample_guide.name != "index.html" or len(list((out / "guias").glob("*.html"))) > 1
    first_guide = next(p for p in sorted((out / "guias").glob("*.html")) if p.name != "index.html")

    es_pages = [
        out / "plataformas" / "index.html",
        out / "plataformas" / "mercor.html",
        out / "plataformas" / "mercor" / "es-legitima" / "index.html",
        out / "empleos" / "index.html",
        out / "empleos" / sample_role_id / "index.html",
        out / "guias" / "index.html",
        first_guide,
        out / "estafas" / "index.html",
        out / "publicar-vacante" / "index.html",
        out / "calculadora" / "index.html",
        out / "academia" / "index.html",
        out / "es-legitima" / "index.html",
        out / "indice-ia" / "index.html",
        out / "como-verificamos" / "index.html",
    ]
    for path in es_pages:
        assert path.is_file(), f"Falta página interna esperada: {path}"
        html = path.read_text(encoding="utf-8")
        assert '<symbol id="tino-svg"' in html, path
        assert 'class="tino-icon"' in html, path
        assert 'href="#tino-svg"' in html, path
        assert 'class="trust-banner"' not in html, path  # UX Apple 19 dic
        assert "menu-pref" in html, path  # selector idioma en menú (20 dic)
        assert 'class="brand-mark"' not in html, path
        assert 'Trabaja<span class="ia">IA</span>' in html, path
        assert 'rel="canonical"' in html, path
        assert 'property="og:title"' in html, path
        assert 'name="twitter:card"' in html, path

    en_pages = [
        out / "en" / "platforms" / "index.html",
        out / "en" / "platforms" / "mercor.html",
        out / "en" / "jobs" / "index.html",
        out / "en" / "jobs" / en_role_id / "index.html",
        out / "en" / "guides" / "index.html",
        out / "en" / "calculator" / "index.html",
    ]
    for path in en_pages:
        assert path.is_file(), f"Falta página EN esperada: {path}"
        html = path.read_text(encoding="utf-8")
        assert '<symbol id="tino-svg"' in html, path
        assert 'href="#tino-svg"' in html, path
        assert 'class="trust-banner"' not in html, path  # UX Apple 19 dic
        assert "menu-pref" in html, path  # selector idioma en menú (20 dic)
        assert 'class="brand-mark"' not in html, path


def test_internas_v5_css_editorial_mineral_y_tablas_movil(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    css = (out / "main.css").read_text(encoding="utf-8")
    for token in (
        "--canvas: #0e1216",
        "--copper: #f07b5b",
        "--ink-blue: #7ac0de",
        "--canvas: #f6f3ec",
        "--copper: #b53d20",
        "--ink-blue: #16425b",
        "--font-serif:",
        ".trust-banner",
        ".tino-icon",
        "repeating-linear-gradient(45deg, var(--trama)",
        "prefers-reduced-motion: reduce",
        "html.reduced-motion",
        "overflow-x: clip",
    ):
        assert token in css, f"Falta regla Editorial Mineral en main.css: {token}"
    assert "#c8f542" not in css.lower()
    assert "#0e1513" not in css.lower()

    for rel in (
        Path("plataformas/mercor/es-legitima/index.html"),
        Path("estafas/index.html"),
        Path("es-legitima/index.html"),
        Path("indice-ia/index.html"),
    ):
        page_html = (out / rel).read_text(encoding="utf-8")
        assert '<div class="table-scroll">' in page_html, rel


def test_internas_v5_preserva_seo_referidos_y_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    plats_html = (out / "plataformas" / "index.html").read_text(encoding="utf-8")
    assert '<link rel="canonical" href="https://trabajaia.com/plataformas/">' in plats_html
    assert 'hreflang="en" href="https://trabajaia.com/en/platforms/"' in plats_html
    assert "work.mercor.com?referralCode=" in plats_html

    jobs_html = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert '<link rel="canonical" href="https://trabajaia.com/empleos/">' in jobs_html
    assert 'hreflang="en" href="https://trabajaia.com/en/jobs/"' in jobs_html
    # JobPosting solo en fichas, no en el listado (Google for Jobs).
    assert '"@type": "JobPosting"' not in jobs_html
    assert "app.alignerr.com/signin?referral-code=" in jobs_html

    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    for route in ("/plataformas/", "/empleos/", "/estafas/", "/publicar-vacante/", "/plataformas/mercor/es-legitima/"):
        assert f"https://trabajaia.com{route}</loc>" in sitemap
    assert (out / "feed.xml").is_file()
