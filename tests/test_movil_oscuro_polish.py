"""Regresiones: polish móvil 390px/oscuro, JSON-LD en categorías y captación."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
SITE = ROOT / "site"


def test_calc_panel_usa_tokens_de_tema():
    m = re.search(r"\.calc-panel\{[^}]*\}", CSS)
    assert m and "background:var(--surface)" in m.group(0)
    assert "#fff" not in m.group(0)


def test_footer_usa_var_border():
    m = re.search(r"\.site-footer\{[^}]*\}", CSS)
    assert m and "var(--border)" in m.group(0)


def test_header_movil_tactil_44px():
    assert "min-width:44px;min-height:44px" in CSS


def test_sticky_apply_safe_area():
    assert "calc(76px + env(safe-area-inset-bottom))" in CSS


def test_categorias_tienen_jsonld_collectionpage():
    cat_dir = SITE / "categorias"
    html_files = [p for p in cat_dir.glob("*.html")]
    assert html_files, "Faltan páginas de categoría en site/categorias/"
    sample = html_files[0].read_text(encoding="utf-8")
    blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', sample, re.S
    )
    types = [json.loads(b).get("@type") for b in blocks]
    assert "CollectionPage" in types
    assert "BreadcrumbList" in types


def test_captacion_presente_en_plantillas_clave():
    for tpl in ("noticia.html", "empleos.html", "plataforma.html",
                "categoria.html", "pais.html"):
        text = (ROOT / "src/templates" / tpl).read_text(encoding="utf-8")
        assert "buttondown.com/api/emails/embed-subscribe/trabajaia" in text, tpl
        assert "t.me/trabajaia" in text, tpl
        assert "whatsapp.com/channel/0029VbGzXCUF1YlUyPHX9D13" in text, tpl
