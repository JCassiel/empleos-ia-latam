"""Regression tests for safe Pareto audit fixes (UX 390px, Visual, SEO, A11y, Perf)."""

import json
import re
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent


def _jsonld_blocks(html_text: str) -> list[dict]:
    blocks = []
    for raw in re.findall(
        r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>',
        html_text,
        re.S | re.I,
    ):
        blocks.append(json.loads(raw))
    return blocks


def test_pay_terms_and_more_posts_wrapped_in_container(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    mercor = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert (
        '<section class="section detail-related" aria-labelledby="titulo-cobro">'
        '<div class="container">'
    ) in mercor
    mercor_en = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    assert (
        '<section class="section detail-related" aria-labelledby="titulo-cobro">'
        '<div class="container">'
    ) in mercor_en

    es_guide = (out / "guias" / "como-postular-a-mercor-desde-mexico.html").read_text(
        encoding="utf-8"
    )
    assert '<section class="more-posts"><div class="container"><h2>Más guías</h2>' in es_guide

    en_guide = (out / "en" / "guides" / "setup-remoto-para-entrenar-ia.html").read_text(
        encoding="utf-8"
    )
    assert '<section class="more-posts"><div class="container"><h2>More guides</h2>' in en_guide


def test_main_js_guards_against_duplicate_mxn():
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert 'currency === "MXN" && /\\bMXN\\b/.test(payEl.textContent)' in js
    assert 'currency === "MXN" && /\\bMXN\\b/.test(el.textContent)' in js


def test_category_subtitle_matches_stats_range(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "categorias" / "evaluacion-en-espanol.html").read_text(encoding="utf-8")
    sub = re.search(r'<p class="page-subtitle">(.*?)</p>', page, re.S)
    assert sub is not None
    # Rango en subtítulo y estadísticas debe salir del mismo cálculo (low–top)
    stats_match = re.search(
        r"Rango publicado</dt><dd class=\"stat-value\">([^<]+)</dd>",
        page,
    )
    assert stats_match is not None
    low_str = stats_match.group(1).split("–")[0].split()[0]
    assert f"Paga publicada de {low_str}" in sub.group(1)
    # Encabezado h2 sr-only evita salto h1 -> h3
    assert '<h2 class="sr-only">Roles abiertos en Evaluación en español</h2>' in page


def test_mobile_menu_includes_primary_sections_and_clean_svg_icons(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".nav-mobile-only" in css
    assert ".site-nav--menu a.nav-mobile-only" in css
    assert ".detail-related" in css
    assert ".sr-only" in css

    jobs = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    header = jobs.split("<header", 1)[1].split("</header>", 1)[0]
    panel = header.split('id="menu-panel"', 1)[1]
    assert 'href="/plataformas/"' in panel
    assert 'href="/es-legitima/"' in panel
    assert 'href="/indice-ia/"' in panel
    assert '<svg class="theme-toggle-icon"' in header


def test_seo_404_noindex_article_og_and_structured_data(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    not_found = (out / "404.html").read_text(encoding="utf-8")
    assert '<meta name="robots" content="noindex, follow">' in not_found

    # Organization JSON-LD on ES & EN homes
    for rel in ("index.html", "en/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        types = [b.get("@type") for b in _jsonld_blocks(html_text)]
        assert "Organization" in types, f"Falta Organization en {rel}"
        assert '<meta property="og:image:alt"' in html_text
        assert '<meta name="twitter:image:alt"' in html_text
        assert ('<meta name="robots" content="max-image-preview:large">' in html_text
                or '<meta name="robots" content="noindex, follow">' in html_text)

    # ItemList + BreadcrumbList on platforms directory (ES & EN)
    for rel in ("plataformas/index.html", "en/platforms/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        types = [b.get("@type") for b in _jsonld_blocks(html_text)]
        assert "ItemList" in types, f"Falta ItemList en {rel}"
        assert "BreadcrumbList" in types, f"Falta BreadcrumbList en {rel}"

    # Article OG + published_time + BlogPosting.publisher on guides
    es_guide = (out / "guias" / "como-postular-a-mercor-desde-mexico.html").read_text(
        encoding="utf-8"
    )
    assert '<meta property="og:type" content="article">' in es_guide
    assert '<meta property="article:published_time"' in es_guide
    assert '<meta property="og:image:alt"' in es_guide
    assert '<meta name="robots" content="max-image-preview:large">' in es_guide
    blog_ld = next(b for b in _jsonld_blocks(es_guide) if b.get("@type") == "BlogPosting")
    assert blog_ld["publisher"]["@type"] == "Organization"
    assert blog_ld["inLanguage"] == "es-MX"


def test_perf_nonblocking_fonts_image_dims_and_hero_priority(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    for rel in ("index.html", "empleos/index.html", "en/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        assert 'rel="preload" as="style" href="https://fonts.googleapis.com/' in html_text
        assert '<noscript><link rel="stylesheet" href="https://fonts.googleapis.com/' in html_text

    guias = (out / "guias" / "index.html").read_text(encoding="utf-8")
    imgs = re.findall(r'<img class="post-card-image"[^>]+>', guias)
    assert len(imgs) >= 1
    assert 'fetchpriority="high"' in imgs[0]
    assert 'loading="lazy"' not in imgs[0]
    for img in imgs:
        assert 'width="' in img and 'height="' in img, img

    es_guide = (out / "guias" / "como-postular-a-mercor-desde-mexico.html").read_text(
        encoding="utf-8"
    )
    assert 'fetchpriority="high"' in es_guide

    mercor = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    hero_logo = re.search(r'<img class="platform-logo"[^>]+width="56"[^>]*>', mercor)
    assert hero_logo is not None
    assert 'loading="lazy"' not in hero_logo.group(0)


def test_home_v5_a11y_semantics_contrast_and_theme_color(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")

    assert '<meta name="theme-color" content="#f6f3ec">' in home
    assert "🎛" not in home
    assert '<h2 id="titulo-vacantes-feed" class="sr-only">Vacantes abiertas verificadas</h2>' in home
    assert '<h3 class="job-title-heading"><button type="button" class="job-title"' in home
    assert "<label>1. Dificultad cómoda</label>" not in home
    assert "<legend>1. Dificultad cómoda</legend>" in home
    assert "setBackgroundInert" in home
    assert 'aria-controls="job-list"' in home
    assert ">EN</a>" in home  # selector idioma en menú (20 dic)
    assert "fmtPayShortUSD(job)" in home
