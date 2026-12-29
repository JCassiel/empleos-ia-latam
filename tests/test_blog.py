"""Tests del blog (/guias/): frontmatter, validación y generación."""

import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
POSTS = DATA / "posts"

PLATFORMS_BY_ID = {"mercor": "Mercor", "micro1": "micro1", "alignerr": "Alignerr", "dataannotation": "DataAnnotation", "terac": "Terac", "anyoneai": "AnyoneAI", "remoexperts": "RemoExperts", "telus": "TELUS Digital AI Community"}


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
    posts, errors, _ = B.load_posts(POSTS, PLATFORMS_BY_ID | {"micro1": "micro1"})
    assert errors == []
    assert {p["slug"] for p in posts} == {
        "como-postular-a-mercor-desde-mexico",
        "comparativa-pagas-plataformas-ia-2026",
        "como-es-la-entrevista-de-micro1-con-zara",
        "que-es-el-entrenamiento-de-ia-y-cuanto-se-gana",
        "errores-comunes-al-postular-a-trabajos-de-ia",
        "como-es-la-entrevista-de-alignerr",
        "cuanto-tarda-cada-plataforma-en-responder",
        "como-saber-si-una-plataforma-de-ia-es-confiable",
        "como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos",
        "guia-dataannotation-starter-assessment",
        "guia-terac-anotacion-finanzas",
        "guia-anyoneai-finanzas-contabilidad",
        "que-es-una-rubrica-y-como-hacerla-bien",
        "como-pasar-la-verificacion-de-identidad",
        "como-elegir-tu-primera-plataforma",
        "guia-remoexperts-examen-entrada",
        "guia-telus-global-ai-expert",
        "como-subir-de-rol-sencillo-a-rol-de-100-dolares",
        "como-armar-tu-perfil-para-que-te-seleccionen",
        "comparativa-finanzas-ia-anyoneai-terac-mercor",
        "comparativa-roles-sencillos-outlier-dataannotation-telus",
        "comparativa-plataformas-nuevas-2026-afterquery-prolific-babel-audio",
        "comparativa-mercor-micro1-alignerr-espanol",
        "como-postularse-sin-experiencia",
        "setup-remoto-para-entrenar-ia",
            "cuanto-pagan-trabajos-ia-en-espanol-mexico-diciembre-2026",
            "cuanto-pagan-trabajos-ia-segun-dificultad-mexico-2026",
            "trabajos-ia-voz-audio-espanol-mexico-2026",
            "trabajos-ia-video-anotacion-mexico-2026",
            "trabajos-ia-sin-experiencia-mexico-2026",
            "trabajos-ia-para-estudiantes-mexico-2026",
            "trabajos-ia-medio-tiempo-mexico-2026",
            "trabajos-ia-para-madres-padres-mexico-2026",
            "cuanto-tarda-primer-pago-trabajos-ia-mexico-2026",
            "cuanto-te-queda-neto-trabajos-ia-mexico-2026",
            "formulario-w8ben-trabajos-ia-mexico-2026",
            "trabajos-ia-jubilados-personas-mayores-mexico-2026",
                "horas-salario-minimo-trabajos-ia-mexico-2026",
        "trabajos-ia-mejor-pagados-por-profesion-mexico-2026",
        "trabajos-ia-para-contadores-mexico-2026",
        "trabajos-ia-para-cientificos-mexico-2026",
        "trabajos-ia-para-abogados-mexico-2026",
        "trabajos-ia-para-product-managers-mexico-2026",
        "trabajos-ia-para-disenadores-mexico-2026",
        "trabajos-ia-para-programadores-mexico-2026",
        "trabajos-ia-para-economistas-negocios-mexico-2026",
        "trabajos-ia-para-compliance-gobierno-seguros-mexico-2026",
        "trabajos-ia-para-medicos-mexico-2026",
        "anyoneai-desde-mexico-cuanto-paga-2026",
        "terac-desde-mexico-cuanto-paga-2026",
        "mercor-desde-mexico-cuanto-paga-2026",
        "alignerr-desde-mexico-cuanto-paga-2026",
        "telus-vs-micro1-trabajos-ia-en-espanol",
        "cuanto-pagan-trabajos-ia-para-marketing-mexico",
        "ypai-tres-vacantes-entrenamiento-ia-mexico",
        "micro1-desde-mexico-cuanto-paga-2026",
        "habilidades-para-trabajos-de-ia-en-2027",
        "trabajo-remoto-con-ia-que-esperar",
        "plataformas-entrenamiento-ia-referido-activo-2026",
    }

    # El post 7 (perfil) ya está publicado.
    # El post 10 (cobro) ya está publicado: marco "primero cobrar".
    cobro = next(p for p in posts if p["slug"] == "como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos")
    assert "Primero lo primero" in cobro["body_html"]
    assert "RESICO" in cobro["body_html"]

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
    habilidades = next(p for p in posts if p["slug"] == "habilidades-para-trabajos-de-ia-en-2027")
    assert "¿Qué habilidades pedirán los trabajos de IA en 2027?" in habilidades["title"]
    assert len(habilidades["key_points"]) == 3
    assert "/empleos/" in habilidades["body_html"]
    remoto = next(p for p in posts if p["slug"] == "trabajo-remoto-con-ia-que-esperar")
    assert "Trabajo remoto con IA" in remoto["title"]
    assert len(remoto["key_points"]) == 3
    assert "/empleos/" in remoto["body_html"]


def test_load_posts_slug_no_coincide_con_archivo(tmp_path):
    write_post(tmp_path, "otro-nombre.md", valid_post_md())
    _, errors, _ = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("no coincide con el nombre del archivo" in e for e in errors)


def test_load_posts_plataforma_desconocida(tmp_path):
    write_post(tmp_path, "post-de-prueba.md", valid_post_md(platform="noexiste"))
    _, errors, _ = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("plataforma desconocida" in e for e in errors)


def test_load_posts_fecha_invalida(tmp_path):
    write_post(tmp_path, "post-de-prueba.md", valid_post_md(date="2026-13-40"))
    _, errors, _ = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("fecha" in e for e in errors)


def test_load_posts_punto_por_revisar_bloquea(tmp_path):
    content = valid_post_md() + "\n<!-- REVISAR: algo pendiente -->\n"
    write_post(tmp_path, "post-de-prueba.md", content)
    _, errors, _ = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("por revisar" in e for e in errors)


def test_jpeg_dimensions_reales():
    assert B.jpeg_dimensions(REPO / "src/assets/blog/como-postular-a-mercor-desde-mexico.jpg") == (1125, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/comparativa-pagas-plataformas-ia-2026.jpg") == (1125, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/como-es-la-entrevista-de-micro1-con-zara.jpg") == (1124, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/que-es-el-entrenamiento-de-ia-y-cuanto-se-gana.jpg") == (1260, 708)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/errores-comunes-al-postular-a-trabajos-de-ia.jpg") == (1125, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/como-es-la-entrevista-de-alignerr.jpg") == (1125, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/como-armar-tu-perfil-para-que-te-seleccionen.jpg") == (1132, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos.jpg") == (1125, 750)
    assert B.jpeg_dimensions(REPO / "src/assets/blog/FUENTES.md") is None


def test_load_posts_reales_con_imagen():
    posts, errors, _ = B.load_posts(POSTS, PLATFORMS_BY_ID | {"micro1": "micro1"})
    assert errors == []
    for post in posts:
        assert post["image_url"].startswith("/blog/")
        assert post["image_width"] and post["image_height"]
        assert post["image_alt"].strip()
        assert post["image_credit"].strip()


def test_guia_habilidades_2027_en_es_y_en():
    for directory, expected in ((POSTS, "¿Qué habilidades pedirán"), (DATA / "posts_en", "What skills will AI jobs ask for")):
        posts, errors, _ = B.load_posts(directory, PLATFORMS_BY_ID | {"micro1": "micro1"}, "en" if directory.name == "posts_en" else "es")
        assert errors == []
        post = next(p for p in posts if p["slug"] == "habilidades-para-trabajos-de-ia-en-2027")
        assert expected in post["title"]
        assert len(post["key_points"]) == 3


def test_load_posts_imagen_faltante_es_error(tmp_path):
    content = valid_post_md(image="no-existe.jpg", image_alt="Alt de prueba")
    write_post(tmp_path, "post-de-prueba.md", content)
    _, errors, _ = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("no encontrada" in e and "no-existe.jpg" in e for e in errors)


def test_load_posts_borrador_se_excluye(tmp_path):
    content = valid_post_md(draft="true")
    write_post(tmp_path, "post-de-prueba.md", content)
    posts, errors, drafts = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert posts == []
    assert errors == []
    assert drafts == 1
    # Un borrador roto SÍ se valida: rompe el build como un publicado.
    write_post(tmp_path, "roto.md", '---\nslug: "no-coincide"\ndraft: true\n---\n\n')
    posts, errors, drafts = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert drafts == 1
    assert any("roto.md" in e and "no coincide" in e for e in errors)
    content = valid_post_md(image="como-postular-a-mercor-desde-mexico.jpg")
    write_post(tmp_path, "post-de-prueba.md", content)
    _, errors, _ = B.load_posts(tmp_path, PLATFORMS_BY_ID)
    assert any("image_alt" in e for e in errors)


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


def test_build_post_jsonld_con_imagen():
    post = {
        "title": "Post de prueba",
        "description": "Descripción.",
        "date": "2026-12-02",
        "author": "Cassiel",
        "slug": "post-de-prueba",
        "image_url": "/blog/post-de-prueba.jpg",
    }
    ld = B.build_post_jsonld(post, "trabajaia.com")
    payload = json.loads(ld.split(">", 1)[1].rsplit("<", 1)[0])
    assert payload["image"] == "https://trabajaia.com/blog/post-de-prueba.jpg"


def test_build_pagina_guia_lleva_breadcrumb_jsonld_y_visible(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "guias" / "como-postular-a-mercor-desde-mexico.html").read_text(
        encoding="utf-8"
    )
    assert '"@type": "BreadcrumbList"' in page
    assert '"name": "Guías"' in page
    assert "https://trabajaia.com/guias/como-postular-a-mercor-desde-mexico" in page
    assert 'aria-label="Ruta de navegación"' in page
    assert 'href="/guias/"' in page


def test_build_pagina_guia_actualizada_muestra_actualizado_el(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "guias" / "que-es-el-entrenamiento-de-ia-y-cuanto-se-gana.html").read_text(
        encoding="utf-8"
    )
    assert "Actualizado el" in page
    assert '<time datetime="2026-12-02">2 de diciembre de 2026</time>' in page
    assert '"dateModified": "2026-12-02"' in page


def test_build_pagina_guia_sin_actualizar_no_muestra_actualizado_el(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "guias" / "como-elegir-tu-primera-plataforma.html").read_text(
        encoding="utf-8"
    )
    assert "Actualizado el" not in page
    assert '"dateModified"' not in page


def test_build_guias_corregidas_muestran_actualizado_el_3_dic(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    for slug in (
        "como-postular-a-mercor-desde-mexico",
        "errores-comunes-al-postular-a-trabajos-de-ia",
        "como-subir-de-rol-sencillo-a-rol-de-100-dolares",
    ):
        page = (out / "guias" / f"{slug}.html").read_text(encoding="utf-8")
        assert "Actualizado el" in page
        assert '<time datetime="2026-12-03">3 de diciembre de 2026</time>' in page
        assert '"dateModified": "2026-12-03"' in page


def test_render_post_card_con_imagen():
    tpl = (REPO / "src/templates/partials/post_card.html").read_text(encoding="utf-8")
    post = {
        "slug": "post-de-prueba",
        "title": "Post de prueba",
        "description": "Descripción.",
        "date": "2026-12-02",
        "date_label": "2 de diciembre de 2026",
        "platform": None,
        "platform_name": "",
        "tags": ["guía"],
        "image_url": "/blog/post-de-prueba.jpg",
        "image_alt": "Alt de prueba",
    }
    card = B.render_post_card(tpl, post)
    assert '<img class="post-card-image" src="/blog/post-de-prueba.jpg"' in card
    assert 'alt="Alt de prueba"' in card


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
        "como-es-la-entrevista-de-alignerr",
        "como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos",
        "guia-dataannotation-starter-assessment",
        "guia-terac-anotacion-finanzas",
        "guia-anyoneai-finanzas-contabilidad",
        "que-es-una-rubrica-y-como-hacerla-bien",
        "como-pasar-la-verificacion-de-identidad",
        "como-elegir-tu-primera-plataforma",
        "guia-remoexperts-examen-entrada",
        "guia-telus-global-ai-expert",
        "como-subir-de-rol-sencillo-a-rol-de-100-dolares",
        "como-armar-tu-perfil-para-que-te-seleccionen",
        "comparativa-finanzas-ia-anyoneai-terac-mercor",
        "comparativa-roles-sencillos-outlier-dataannotation-telus",
        "comparativa-plataformas-nuevas-2026-afterquery-prolific-babel-audio",
        "comparativa-mercor-micro1-alignerr-espanol",
    ):
        assert f"/guias/{slug}" in index
        post_html = (out / f"guias/{slug}.html").read_text(encoding="utf-8")
        assert '"@type": "BlogPosting"' in post_html
        assert 'href="/guias/"' in post_html  # nav Guías
        # Imagen del post: copiada a /blog/, figura en el post y og:image propio.
        assert (out / f"blog/{slug}.jpg").is_file()
        assert '<figure class="post-hero">' in post_html
        assert f'src="/blog/{slug}.jpg"' in post_html
        assert f'content="https://trabajaia.com/blog/{slug}.jpg"' in post_html
        assert "Foto:" in post_html

    # El post 7 (perfil) ya está publicado: se genera y aparece en el índice
    # (lo cubre el bucle de arriba, con imagen y JSON-LD).
    # El post 10 (cobro) ya está publicado: se genera y aparece en el índice
    # (lo cubre el bucle de arriba, con imagen y JSON-LD).

    assert '<img class="post-card-image"' in index
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/guias/</loc>" in sitemap
    assert "<loc>https://trabajaia.com/guias/comparativa-pagas-plataformas-ia-2026</loc>" in sitemap
    pay_html = (out / "guias/comparativa-pagas-plataformas-ia-2026.html").read_text(encoding="utf-8")
    assert "<table>" in pay_html


def test_build_site_check_only_cuenta_guias(capsys):
    B.build_site(out_dir=Path("/tmp/no-se-escribe"), check_only=True)
    out = capsys.readouterr().out

    assert "59 guías" in out
    assert "borrador" not in out


def test_guia_setup_remoto_requisitos_documentados_y_enlace_gangaka(tmp_path):
    """Top 6 (3 dic 2026): la guía «Setup remoto para entrenar IA» existe
    en ES y EN con el mismo slug, cita solo requisitos documentados en
    platforms.json (Alignerr: laptop + cámara; Mercor: sin VPN) y enlaza
    a la página de setup de Gangaka. Sin cifras de paga inventadas."""
    out = tmp_path / "site"
    B.build_site(out)
    slug = "setup-remoto-para-entrenar-ia"
    es = (out / f"guias/{slug}.html").read_text(encoding="utf-8")
    en = (out / f"en/guides/{slug}.html").read_text(encoding="utf-8")
    for folder, page in (("posts", es), ("posts_en", en)):
        post, _ = B.parse_post_file(DATA / folder / f"{slug}.md")
        assert f'<h1 class="post-title">{post["title"]}</h1>' in page
    assert "Sin cámara, la entrevista se marca como fallida" in es
    assert "Without a camera, the interview is marked as failed" in en
    assert "desde julio de 2026" in es
    assert "since July 2026" in en
    assert "https://gangaka.com/setup-remoto/" in es
    assert "https://gangaka.com/setup-remoto/" in en
    es_body = es.split('<div class="post-content">', 1)[1].split("</div>", 1)[0]
    en_body = en.split('<div class="post-content">', 1)[1].split("</div>", 1)[0]
    assert "USD/hora" not in es_body
    assert "USD/hr" not in en_body
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>https://trabajaia.com/guias/{slug}</loc>" in sitemap
    assert (out / "en" / "guides" / f"{slug}.html").is_file() or (out / "en" / "guides" / slug / "index.html").is_file()
    assert f"<loc>https://trabajaia.com/en/guides/{slug}</loc>" not in sitemap

