"""Tests del glosario (data/glossary.json y su generación en scripts/build.py)."""

import copy
import json
import re
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _open_role_ids(roles):
    return {
        r["id"] for r in roles
        if r.get("status") == "open" and r.get("mexico_eligible") is True
    }


def _post_slugs():
    slugs = set()
    for path in (DATA / "posts").glob("*.md"):
        frontmatter, _ = B.parse_post_file(path)
        if str(frontmatter.get("draft", "")).strip().lower() == "true":
            continue
        slugs.add(frontmatter["slug"])
    return slugs


# --- Validación de los datos reales ---


def test_glosario_real_pasa_validacion():
    glossary = load("glossary.json")
    roles = load("roles.json")
    assert B.validate_glossary(glossary, roles, _post_slugs()) == []


def test_glosario_tiene_entre_12_y_30_terminos():
    # 15 técnicos + 10 de letra chica (loop 20 dic 2026 ronda 22:27).
    glossary = load("glossary.json")
    assert 12 <= len(glossary) <= 30
    ids = {t["id"] for t in glossary}
    assert {"up-to", "per-task", "w-8ben", "talent-pool"} <= ids


def test_glosario_sin_ids_duplicados_y_con_definicion_corta():
    glossary = load("glossary.json")
    ids = [t["id"] for t in glossary]
    assert len(ids) == len(set(ids))
    for term in glossary:
        assert term["definition"].strip()
        assert term["example"].strip()
        # Definición de 1–3 frases: si necesita más, merece una guía.
        sentences = [s for s in re.split(r"\.\s+", term["definition"].strip()) if s]
        assert len(sentences) <= 3, f"{term['id']}: definición demasiado larga"
        assert term["related_roles"] or term["related_posts"], (
            f"{term['id']}: sin rol ni guía relacionada"
        )


def test_glosario_pasa_jsonschema():
    assert B.validate_jsonschema(
        load("glossary.json"), REPO / "data/schemas/glossary.schema.json", "glossary.json"
    ) == []


# --- Casos de error del validador ---


def test_validate_glossary_rechaza_duplicados_y_campos_vacios():
    glossary = load("glossary.json")
    roles = load("roles.json")
    slugs = _post_slugs()

    bad = copy.deepcopy(glossary)
    bad.append(copy.deepcopy(bad[0]))
    assert any("duplicado" in e for e in B.validate_glossary(bad, roles, slugs))

    bad = copy.deepcopy(glossary)
    bad[0]["definition"] = "   "
    assert any("definition" in e for e in B.validate_glossary(bad, roles, slugs))

    bad = copy.deepcopy(glossary)
    bad[0]["term_es"] = ""
    assert any("term_es" in e for e in B.validate_glossary(bad, roles, slugs))


def test_validate_glossary_rechaza_enlaces_a_rol_cerrado_o_inexistente():
    glossary = load("glossary.json")
    roles = load("roles.json")
    slugs = _post_slugs()

    bad = copy.deepcopy(glossary)
    bad[0]["related_roles"] = ["rol-que-no-existe"]
    assert any("no existe" in e or "inexistente" in e for e in B.validate_glossary(bad, roles, slugs))

    bad_roles = copy.deepcopy(roles)
    closed_id = bad_roles[0]["id"]
    bad_roles[0]["status"] = "closed"
    bad = copy.deepcopy(glossary)
    bad[0]["related_roles"] = [closed_id]
    bad[0]["related_posts"] = []
    assert any("no abierto" in e for e in B.validate_glossary(bad, bad_roles, slugs))


def test_validate_glossary_rechaza_enlaces_a_guia_en_borrador():
    glossary = load("glossary.json")
    roles = load("roles.json")
    slugs = _post_slugs()
    # El post del perfil existe como archivo; si no estuviera publicado
    # (como era en la rama), enlazarlo desde el glosario debe fallar.
    assert "como-armar-tu-perfil-para-que-te-seleccionen" in slugs
    slugs.discard("como-armar-tu-perfil-para-que-te-seleccionen")

    bad = copy.deepcopy(glossary)
    bad[0]["related_roles"] = []
    bad[0]["related_posts"] = ["como-armar-tu-perfil-para-que-te-seleccionen"]
    assert any("borrador" in e for e in B.validate_glossary(bad, roles, slugs))


def test_validate_glossary_rechaza_termino_sin_relacion():
    glossary = load("glossary.json")
    roles = load("roles.json")
    slugs = _post_slugs()

    bad = copy.deepcopy(glossary)
    bad[0]["related_roles"] = []
    bad[0]["related_posts"] = []
    assert any("ningún rol" in e for e in B.validate_glossary(bad, roles, slugs))


# --- Render de un término ---


def test_render_glossary_term_enlaza_rol_y_guia():
    roles = {r["id"]: r for r in load("roles.json")}
    posts = {"que-es-el-entrenamiento-de-ia-y-cuanto-se-gana": {"title": "Guía de prueba"}}
    term = {
        "id": "rlhf",
        "term": "RLHF",
        "term_es": "Aprendizaje por refuerzo con retroalimentación humana",
        "definition": "Definición de prueba.",
        "example": "Ejemplo de prueba.",
        "related_roles": ["rubrics-expert-generalist-mercor"],
        "related_posts": ["que-es-el-entrenamiento-de-ia-y-cuanto-se-gana"],
    }
    out = B.render_glossary_term(term, roles, posts)
    assert 'id="rlhf"' in out
    assert 'href="/empleos/#rol-rubrics-expert-generalist-mercor"' in out
    assert 'href="/guias/que-es-el-entrenamiento-de-ia-y-cuanto-se-gana"' in out
    assert "Aprendizaje por refuerzo" in out
    assert "Ejemplo:" in out


# --- Build completo: página, sitemap y navegación ---


def test_build_genera_glosario_y_sitemap(tmp_path):
    B.build_site(tmp_path)
    glosario = tmp_path / "glosario" / "index.html"
    assert glosario.is_file()
    html_out = glosario.read_text(encoding="utf-8")
    glossary = load("glossary.json")
    assert len(glossary) >= 12
    for term in glossary:
        assert f'id="{term["id"]}"' in html_out, f"falta el término {term['id']}"
        assert term["term"] in html_out
    assert 'id="glossary-search"' in html_out
    assert 'id="glossary-empty"' in html_out
    assert "glossary-counter" in html_out
    # Menú y pie simples 19 dic: glosario vive en sitemap/Guías, no en nav ni pie.

    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/glosario/</loc>" not in sitemap

    home = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'href="/glosario/"' not in home.split("<footer", 1)[1]


def test_build_check_only_con_glosario(tmp_path):
    B.build_site(tmp_path, check_only=True)


def test_glosario_micro_paginas_solo_con_referido(tmp_path):
    """Loop 20 dic 2026: micro-página por término solo con vacantes
    abiertas con referido y relación declarada; nunca «mencionan»."""
    B.build_site(tmp_path)
    glossary = load("glossary.json")
    roles = {r["id"]: r for r in load("roles.json") if r["status"] == "open"}
    platforms = {p["id"]: p for p in load("platforms.json")}
    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    index = (tmp_path / "glosario" / "index.html").read_text(encoding="utf-8")
    assert "mencionan este concepto" not in index
    made = 0
    for term in glossary:
        term_roles = B.glossary_term_roles(term, roles, platforms)
        page = tmp_path / "glosario" / term["id"] / "index.html"
        if len(term_roles) < 2:
            assert not page.exists(), term["id"]
            continue
        made += 1
        html_out = page.read_text(encoding="utf-8")
        assert f"Qué es {term['term']}" in html_out
        assert "con referido donde este concepto es parte del trabajo" in html_out
        assert f'href="/glosario/{term["id"]}/"' in index
        assert f"<loc>https://trabajaia.com/glosario/{term['id']}/</loc>" not in sitemap
        for role in term_roles:
            assert f"/empleos/{role['id']}/?utm_source=glosario" in html_out
    assert made >= 5
    # Sin referido declarado: anotación y QA rater no generan página.
    assert not (tmp_path / "glosario" / "anotacion" / "index.html").exists()
    assert not (tmp_path / "glosario" / "qa-rater" / "index.html").exists()


def test_aprende_antes_de_postular_solo_declarado_y_referido():
    glossary = load("glossary.json")
    roles = {r["id"]: r for r in load("roles.json") if r.get("status") == "open"}
    platforms = {p["id"]: p for p in load("platforms.json")}
    con_termino = [r for r in roles.values()
                   if any(r["id"] in (t.get("related_roles") or []) for t in glossary)
                   and B.has_referral(r, platforms.get(r["platform_id"]))]
    assert con_termino
    html_out = B.glossary_learn_html(con_termino[0], glossary, roles, platforms)
    assert "Aprende antes de postular" in html_out
    assert "no implican que aparezcan ni se exijan" in html_out
    assert "/glosario/" in html_out
    sin_termino = [r for r in roles.values()
                   if not any(r["id"] in (t.get("related_roles") or []) for t in glossary)]
    assert B.glossary_learn_html(sin_termino[0], glossary, roles, platforms) == ""


def test_letra_chica_solo_pagina_con_relacion_real(tmp_path):
    """Loop 20 dic 2026 ronda 22:27: «up to» tiene 2 vacantes AnyoneAI
    con pay_note literal «Up to» y referido → micro-página. Los demás
    términos de letra chica sin relación declarada con vacantes quedan
    como ancla en el índice, sin tarjetas inventadas."""
    B.build_site(tmp_path)
    assert (tmp_path / "glosario" / "up-to" / "index.html").is_file()
    for slug in ("w-8ben", "talent-pool", "empty-queue",
                 "independent-contractor", "work-authorization"):
        assert not (tmp_path / "glosario" / slug / "index.html").exists(), slug
    index = (tmp_path / "glosario" / "index.html").read_text(encoding="utf-8")
    for slug in ("up-to", "per-task", "w-8ben", "golden-response"):
        assert f'id="{slug}"' in index
    qv = (tmp_path / "que-significa-esta-vacante" / "index.html").read_text(
        encoding="utf-8")
    assert 'href="/glosario/up-to/"' in qv
    assert 'href="/glosario/#w-8ben"' in qv
