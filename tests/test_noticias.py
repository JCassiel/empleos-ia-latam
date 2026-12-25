"""Pruebas para la sección Noticias y blog y su flujo editorial seguro."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build as build_mod  # noqa: E402
import new_noticia_draft as draft_mod  # noqa: E402


def test_drafts_and_unapproved_noticias_are_excluded(tmp_path: Path) -> None:
    noticias_dir = tmp_path / "noticias"
    drafts_dir = noticias_dir / "drafts"
    drafts_dir.mkdir(parents=True)

    # In drafts/ folder — always ignored
    (drafts_dir / "borrador.md").write_text(
        '---\ntitle: "Borrador"\nslug: "borrador"\ndate: "2026-12-24"\nstatus: "published"\napproved_by: "Manolo"\napproved_at: "2026-12-24"\n---\nTexto',
        encoding="utf-8",
    )
    # status: draft
    (noticias_dir / "sin-publicar.md").write_text(
        '---\ntitle: "Sin publicar"\nslug: "sin-publicar"\ndate: "2026-12-24"\nstatus: "draft"\napproved_by: "Manolo"\napproved_at: "2026-12-24"\n---\nTexto',
        encoding="utf-8",
    )
    # Missing approved_by
    (noticias_dir / "sin-aprobacion.md").write_text(
        '---\ntitle: "Sin aprobación"\nslug: "sin-aprobacion"\ndate: "2026-12-24"\nstatus: "published"\napproved_by: ""\napproved_at: "2026-12-24"\n---\nTexto',
        encoding="utf-8",
    )
    # Properly approved and published
    (noticias_dir / "nota-aprobada.md").write_text(
        """---
title: "Nota aprobada de prueba"
slug: "nota-aprobada"
description: "Descripción verificable."
category: "herramientas-ia"
date: "2026-12-24"
updated: "2026-12-24"
status: "published"
drafted_by: "Gemini"
approved_by: "Manolo"
approved_at: "2026-12-24"
en_corto:
  - "Primer punto verificado."
  - "Segundo punto útil."
sources:
  - title: "Fuente oficial"
    url: "https://example.org/informe"
    date: "2026-12-24"
---

Contenido principal verificado.
""",
        encoding="utf-8",
    )

    loaded = build_mod.load_noticias(noticias_dir)
    assert [n["slug"] for n in loaded] == ["nota-aprobada"]
    assert loaded[0]["en_corto"] == ["Primer punto verificado.", "Segundo punto útil."]
    assert loaded[0]["approved_by"] == "Manolo"
    assert loaded[0]["reading_minutes"] == 1


def test_referral_block_is_safe_by_default() -> None:
    cfg = {
        "inactivo": {"enabled": False, "url": "https://example.org/ref", "label": "Inactivo"},
        "sin-url": {"enabled": True, "url": "", "label": "Sin URL"},
        "http-inseguro": {"enabled": True, "url": "http://example.org/ref", "label": "HTTP"},
        "activo": {
            "enabled": True,
            "url": "https://example.org/recurso",
            "label": "Recurso verificado",
            "description": "Herramienta útil.",
            "cta": "Ver recurso",
        },
    }
    assert build_mod.render_noticia_referral("", cfg) == ""
    assert build_mod.render_noticia_referral("no-existe", cfg) == ""
    assert build_mod.render_noticia_referral("inactivo", cfg) == ""
    assert build_mod.render_noticia_referral("sin-url", cfg) == ""
    assert build_mod.render_noticia_referral("http-inseguro", cfg) == ""

    rendered = build_mod.render_noticia_referral("activo", cfg)
    assert 'rel="sponsored nofollow noopener"' in rendered
    assert 'target="_blank"' in rendered
    assert "comisión" in rendered.lower()
    assert "https://example.org/recurso" in rendered


def test_default_repo_referrals_are_disabled() -> None:
    data = json.loads((REPO_ROOT / "data" / "noticias_referrals.json").read_text(encoding="utf-8"))
    for entry in data.get("referrals", {}).values():
        assert entry.get("enabled") is False
        assert entry.get("url") == ""


def test_draft_template_generator_creates_draft_only() -> None:
    content = draft_mod.build_draft_content("prueba-tema", "Titular de prueba", "educacion", "2026-12-24")
    assert 'status: "draft"' in content
    assert 'approved_by: ""' in content
    assert 'approved_at: ""' in content
    assert "en_corto:" in content
    assert "CHECKLIST DE VERIFICACIÓN PARA MANOLO" in content


def test_header_home_and_noticias_empty_state_in_templates() -> None:
    header = (REPO_ROOT / "src" / "templates" / "partials" / "header.html").read_text(encoding="utf-8")
    index = (REPO_ROOT / "src" / "templates" / "index.html").read_text(encoding="utf-8")
    noticias_tpl = (REPO_ROOT / "src" / "templates" / "noticias.html").read_text(encoding="utf-8")
    noticia_tpl = (REPO_ROOT / "src" / "templates" / "noticia.html").read_text(encoding="utf-8")

    assert "nav_noticias_href" in header
    assert "noticias_home_html" in index
    assert "/noticias/feed.xml" in noticias_tpl
    assert "{{{ en_corto_html }}}" in noticia_tpl
    assert "{{{ cover_html }}}" in noticia_tpl
    assert "{{{ referral_html }}}" in noticia_tpl
    assert "{{{ sources_html }}}" in noticia_tpl
    assert "Aún no hay noticias publicadas." in build_mod.render_noticias_cards([])


def test_sitemap_uses_editorial_dates(tmp_path, monkeypatch):
    from pipeline.indexnow import parse_sitemap_entries

    noticias = tmp_path / "noticias"
    noticias.mkdir()
    for slug, published, updated in (
        ("corregida", "2026-12-20", "2026-12-22"),
        ("fecha-anterior", "2026-12-21", "2026-12-19"),
        ("fecha-invalida", "2026-12-19", "2026-12-99"),
    ):
        (noticias / f"{slug}.md").write_text(
            f'---\ntitle: "{slug}"\ndate: "{published}"\nupdated: "{updated}"\n'
            'status: "published"\napproved_by: "Manolo"\napproved_at: "2026-12-21"\n'
            '---\nTexto',
            encoding="utf-8",
        )
    published_noticias = build_mod.load_noticias(noticias)
    monkeypatch.setattr(build_mod, "load_noticias", lambda: published_noticias)
    out = tmp_path / "site"
    build_mod.build_site(out)
    entries = parse_sitemap_entries(out / "sitemap.xml")
    prefix = "https://trabajaia.com/noticias/"
    assert entries[prefix] == "2026-12-22"
    assert entries[prefix + "corregida/"] == "2026-12-22"
    assert entries[prefix + "fecha-anterior/"] == "2026-12-21"
    assert entries[prefix + "fecha-invalida/"] == "2026-12-19"


def test_noticia_social_metadata_accepts_https_cover(tmp_path, monkeypatch):
    noticias = tmp_path / "noticias"
    noticias.mkdir()
    description = "Una descripción editorial extensa con información verificable. " * 3
    (noticias / "nota.md").write_text(
        '---\ntitle: "Una nota"\ndate: "2026-12-20"\nupdated: "2026-12-22"\n'
        f'description: "{description.strip()}"\n'
        'status: "published"\napproved_by: "Manolo"\napproved_at: "2026-12-20"\n'
        'cover_image: "https://example.org/portada.webp"\ncover_alt: "Escritorio"\n'
        '---\nTexto',
        encoding="utf-8",
    )
    published_noticias = build_mod.load_noticias(noticias)
    monkeypatch.setattr(build_mod, "load_noticias", lambda: published_noticias)
    out = tmp_path / "site"
    build_mod.build_site(out)
    article = (out / "noticias/nota/index.html").read_text(encoding="utf-8")
    meta_description = article.split('<meta name="description" content="', 1)[1].split('"', 1)[0]
    assert len(meta_description) <= 160
    assert meta_description.endswith("…")
    assert description.startswith(meta_description[:-1])
    assert '<meta property="og:type" content="article">' in article
    assert '<meta property="og:image" content="https://example.org/portada.webp">' in article
    assert '<meta name="twitter:image" content="https://example.org/portada.webp">' in article
    assert '<meta property="og:image:alt" content="Escritorio">' in article
    assert '<meta property="article:published_time" content="2026-12-20">' in article
    assert '<meta property="article:modified_time" content="2026-12-22">' in article
    assert '<time datetime="2026-12-20">20 de diciembre de 2026</time>' in article
    assert '<time datetime="2026-12-22">22 de diciembre de 2026</time>' in article
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', article, flags=re.S)
    payloads = [json.loads(block) for block in blocks]
    breadcrumb = next(payload for payload in payloads if payload.get("@type") == "BreadcrumbList")
    assert [item["item"] for item in breadcrumb["itemListElement"]] == [
        "https://trabajaia.com/",
        "https://trabajaia.com/noticias/",
        "https://trabajaia.com/noticias/nota/",
    ]
    index = (out / "noticias/index.html").read_text(encoding="utf-8")
    assert '<meta property="og:type" content="website">' in index
    assert '<meta property="og:image" content="https://trabajaia.com/og-image.jpg">' in index


def test_noticia_links_to_sections_and_related_articles(tmp_path, monkeypatch):
    noticias = tmp_path / "noticias"
    noticias.mkdir()
    for slug, category, body in (
        ("larga", "educacion", "## Acción & datos\n\n### Detalle\n\n## Acción & datos\n\n## Paso tres\n\n## Paso cuatro"),
        ("breve", "educacion", "## Sección única"),
        ("otro-tema", "herramientas-ia", "Contenido de otro tema"),
    ):
        (noticias / f"{slug}.md").write_text(
            f'---\ntitle: "{slug}"\ncategory: "{category}"\ndate: "2026-12-20"\n'
            'status: "published"\napproved_by: "Manolo"\napproved_at: "2026-12-20"\n'
            f'---\n{body}',
            encoding="utf-8",
        )
    published_noticias = build_mod.load_noticias(noticias)
    monkeypatch.setattr(build_mod, "load_noticias", lambda: published_noticias)
    out = tmp_path / "site"
    build_mod.build_site(out)
    article = (out / "noticias/larga/index.html").read_text(encoding="utf-8")
    toc = article.split('<nav class="noticia-toc" aria-label="En esta nota">', 1)[1].split("</nav>", 1)[0]
    assert 'href="#accion-datos">Acción &amp; datos</a>' in toc
    assert 'href="#accion-datos_1">Acción &amp; datos</a>' in toc
    assert '<h2 id="accion-datos">' in article
    assert '<h2 id="accion-datos_1">' in article
    assert 'href="#detalle"' not in toc
    brief = (out / "noticias/breve/index.html").read_text(encoding="utf-8")
    assert 'class="noticia-toc"' not in brief
    related = article.split('<h2 id="titulo-noticias-relacionadas">', 1)[1].split("</section>", 1)[0]
    assert '<a href="/noticias/breve/">breve</a>' in related
    assert '/noticias/larga/' not in related
    assert '/noticias/otro-tema/' not in related
    other = (out / "noticias/otro-tema/index.html").read_text(encoding="utf-8")
    assert 'id="titulo-noticias-relacionadas"' not in other
