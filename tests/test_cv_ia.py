"""Viñetas de CV honestas (/cv-ia/, loop 20 dic 2026).

Sin experiencia inventada: nada de [plataforma] ni porcentajes; aviso
NDA; bloques EN con lang="en"; copiar local sin fetch/storage.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_cv_ia_honesta_y_local():
    tpl = (REPO / "src" / "templates" / "cv-ia.html").read_text(encoding="utf-8")
    for forbidden in ("fetch(", "localStorage", "sessionStorage",
                      "[plataforma]", "[platform]"):
        assert forbidden not in tpl
    assert "confidencialidad (NDA)" in tpl
    assert "solo con experiencia real" in tpl
    assert tpl.count('data-lang="en" lang="en"') == 15
    assert tpl.count('data-lang="es"') == 15
    assert "/empleos/?utm_source=cv-ia" in tpl
    assert "min-height:44px" in tpl


def test_cv_ia_en_build_y_sitemap(tmp_path):
    import build as B
    B.build_site(tmp_path)
    page = tmp_path / "cv-ia" / "index.html"
    assert page.is_file()
    assert "Tu CV para entrenar IA" in page.read_text(encoding="utf-8")
    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/cv-ia/</loc>" not in sitemap
