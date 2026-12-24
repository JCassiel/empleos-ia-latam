from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "site"


def test_mi_cuenta_page_generated_and_accessible():
    page = DIST / "mi-cuenta" / "index.html"
    assert page.is_file(), "dist/mi-cuenta/index.html debe generarse en el build"
    html = page.read_text(encoding="utf-8")

    assert "<h1 id=\"cuenta-titulo\">Mi cuenta</h1>" in html
    assert 'role="progressbar"' in html
    assert 'aria-valuemin="0"' in html
    assert 'aria-valuemax="100"' in html
    assert 'id="cuenta-avatar"' in html
    assert 'id="cuenta-guardadas-list"' in html
    assert 'id="cuenta-aplicadas-list"' in html
    assert "/cuenta-core.js" in html
    assert "/mi-cuenta.js" in html
    assert "/mi-cuenta.css" in html


def test_header_links_to_mi_cuenta():
    home = (DIST / "index.html").read_text(encoding="utf-8")
    assert 'href="/mi-cuenta/"' in home


def test_mi_cuenta_css_supports_reduced_motion():
    css = (DIST / "mi-cuenta.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion: reduce" in css
    assert "var(--canvas)" in css
    assert "var(--surface)" in css
    assert "var(--text)" in css
