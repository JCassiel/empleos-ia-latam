"""Tests del blog (/guias/): frontmatter, validación y generación."""

import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
POSTS = DATA / "posts"

PLATFORMS_BY_ID = {"mercor": "Mercor", "micro1": "micro1"}


def write_post(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def valid_post_md(**overrides):
    fm = {
        "title": "Post de prueba",
        "slug": "post-de-prueba",
        "description": "Descripción del post.",
        "date": "2026-12-02",
        "author": "Cassiel",
        "platform": "mercor",
        "tags": '["guía"]',
    }
    fm.update(overrides)
    lines = []
    for key, value in fm.items():
        if value is None:
            lines.append(f"{key}: null")
        elif isinstance(value, str) and value.startswith("["):
            lines.append(f"{key}: {value}")
        else:
            lines.append(f'{key}: "{value}"')
    return "---\n" + "\n".join(lines) + "\n---\n\nContenido del post.\n"


# --- Frontmatter ---


def test_parse_post_frontmatter_valido():
    fm, body = B.parse_post_file(POSTS / "como-postular-a-mercor-desde-mexico.md")
    assert fm["slug"] == "como-postular-a-mercor-desde-mexico"
    assert fm["platform"] == "mercor"
    assert fm["tags"] == ["mercor", "guía", "postular"]
    assert "Yo llevo desde 2024" in body


def test_parse_post_frontmatter_platform_null():
    fm, _ = B.parse_post_file(POSTS / "comparativa-pagas-plataformas-ia-2026.md")
    assert fm["platform"] is None
    assert fm["tags"] == ["paga", "comparativa", "guía"]


def test_parse_post_frontmatter_sin_cierre(tmp_path):
    path = write_post(tmp_path, "roto.md", "---\ntitle: x\n")
    with pytest.raises(ValueError, match="sin cierre"):
        B.parse_post_file(path)


def test_render_post_markdown_tabla():
    html = B.render_post_markdown("| A | B |\n|---|---|\n| 1 | 2 |\n")
    assert "<table>" in html
    assert "<th>A</th>" in html
    assert "<td>2</td>" in html


# --- Carga y validación ---


def test_load_posts_reales():
    posts, errors = B.load_posts(POSTS, PLATFORMS_BY_ID | {"micro1": "micro1"})
    assert errors == []
    assert {p["slug"] for p in posts} == {
        "como-postular-a-mercor-desde-mexico",
        "comparativa-pagas-plataformas-ia-2026",
        "como-es-la-entrevista-de-micro1-con-zara",
        "que-es-el-entrenamiento-de-ia-y-cuanto-se-gana",
        "errores-comunes-al-postular-a-trabajos-de-ia",
    }
    # La comparativa lleva tabla renderizada; el de micro1, el enlace a empleos.
    pay = next(p for p in posts if p["slug"] == "comparativa-pagas-plataformas-ia-2026")
    assert "<table>" in pay["body_html"]
    assert "$11,908" in pay["body_html"]
    micro1 = next(p for p in posts if p["slug"] == "como-es-la-entrevista-de-micro1-con-zara")
    assert "20 a 40 minutos" in micro1["body_html"]
    assert "<!-- REVISAR:" not in micro1["body_html"]
    que_es = next(p for p in posts if p["slug"] == "que-es-el-entrenamiento-de-ia-y-cuanto-se-gana")
    assert "Evaluar respuestas" in que_es["body_html"]
    assert "$11,908" in que_es["body_html"]
    errores = next(p for p in posts if p["slug"] == "errores-comunes-al-postular-a-trabajos-de-ia")
    assert "Checklist antes de postular" in errores["body_html"]
    assert "Rubric Reviewer" in errores["body_html"]


def test_load_posts_slug_no_coincide_con_archivo(tmp_path):
    write_post(tmp_path, "otro-nombre.md", valid_post_md())
    _, errors = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("no coincide con el nombre del archivo" in e for e in errors)


def test_load_posts_plataforma_desconocida(tmp_path):
    write_post(tmp_path, "post-de-prueba.md", valid_post_md(platform="noexiste"))
    _, errors = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("plataforma desconocida" in e for e in errors)


def test_load_posts_fecha_invalida(tmp_path):
    write_post(tmp_path, "post-de-prueba.md", valid_post_md(date="2026-13-40"))
    _, errors = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("fecha" in e for e in errors)


def test_load_posts_punto_por_revisar_bloquea(tmp_path):
    content = valid_post_md() + "\n<!-- REVISAR: algo pendiente -->\n"
    write_post(tmp_path, "post-de-prueba.md", content)
    _, errors = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("por revisar" in e for e in errors)


# --- JSON-LD y tarjetas ---


def test_build_post_jsonld():
    post = {
        "title": "Post de prueba",
        "description": "Descripción.",
        "date": "2026-12-02",
        "author": "Cassiel",
        "slug": "post-de-prueba",
    }
    ld = B.build_post_jsonld(post, "trabajaia.com")
    payload = json.loads(ld.split(">", 1)[1].rsplit("<", 1)[0])
    assert payload["@type"] == "BlogPosting"
    assert payload["mainEntityOfPage"]["@id"] == "https://trabajaia.com/guias/post-de-prueba"


def test_render_post_card():
    tpl = (REPO / "src/templates/partials/post_card.html").read_text(encoding="utf-8")
    post = {
        "slug": "post-de-prueba",
        "title": "Post de prueba",
        "description": "Descripción.",
        "date": "2026-12-02",
        "date_label": "2 de diciembre de 2026",
        "platform": "mercor",
        "platform_name": "Mercor",
        "tags": ["guía"],
    }
    card = B.render_post_card(tpl, post)
    assert 'href="/guias/post-de-prueba"' in card
    assert "Mercor" in card
    assert "guía" in card


# --- Generación completa ---


def test_build_site_incluye_blog(tmp_path):
    out = tmp_path / "site"
    B.build_site(out_dir=out, check_only=False)
    index = (out / "guias/index.html").read_text(encoding="utf-8")
    assert "Guías para trabajar entrenando IA" in index
    for slug in (
        "como-postular-a-mercor-desde-mexico",
        "comparativa-pagas-plataformas-ia-2026",
        "como-es-la-entrevista-de-micro1-con-zara",
        "que-es-el-entrenamiento-de-ia-y-cuanto-se-gana",
        "errores-comunes-al-postular-a-trabajos-de-ia",
    ):
        assert f"/guias/{slug}" in index
        post_html = (out / f"guias/{slug}.html").read_text(encoding="utf-8")
        assert '"@type": "BlogPosting"' in post_html
        assert 'href="/guias/"' in post_html  # nav Guías
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/guias/</loc>" in sitemap
    assert "<loc>https://trabajaia.com/guias/comparativa-pagas-plataformas-ia-2026</loc>" in sitemap
    pay_html = (out / "guias/comparativa-pagas-plataformas-ia-2026.html").read_text(encoding="utf-8")
    assert "<table>" in pay_html


def test_build_site_check_only_cuenta_guias(capsys):
    B.build_site(out_dir=Path("/tmp/no-se-escribe"), check_only=True)
    assert "5 guías" in capsys.readouterr().out
