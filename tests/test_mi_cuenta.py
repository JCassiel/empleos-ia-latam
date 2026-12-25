def test_mi_cuenta_page_generated_and_accessible(generated_site):
    page = generated_site / "mi-cuenta" / "index.html"
    assert page.is_file(), "site/mi-cuenta/index.html debe generarse en el build"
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


def test_header_links_to_mi_cuenta(generated_site):
    home = (generated_site / "index.html").read_text(encoding="utf-8")
    assert 'href="/mi-cuenta/"' in home


def test_mi_cuenta_css_supports_reduced_motion(generated_site):
    css = (generated_site / "mi-cuenta.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion: reduce" in css
    assert "var(--canvas)" in css
    assert "var(--surface)" in css
    assert "var(--text)" in css
