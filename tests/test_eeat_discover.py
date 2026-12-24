"""Tests for visible E-E-A-T author bio block in TrabajaIA ES and EN guides."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


def test_es_guide_has_visible_author_bio_and_disclosure():
    pages = sorted((SITE / "guias").glob("*.html"))
    assert pages, "No built ES guide pages found"
    html = pages[0].read_text(encoding="utf-8")
    assert 'class="author-bio"' in html
    assert 'href="/como-verificamos/"' in html
    assert "Divulgación:" in html


def test_en_guide_has_visible_author_bio_and_disclosure():
    pages = sorted((SITE / "en" / "guides").glob("*.html"))
    assert pages, "No built EN guide pages found"
    html = pages[0].read_text(encoding="utf-8")
    assert 'class="author-bio"' in html
    assert 'href="/como-verificamos/"' in html
    assert "Disclosure:" in html


def test_setup_remoto_guide_links_to_gangaka():
    page = SITE / "guias" / "setup-remoto-para-entrenar-ia.html"
    assert page.is_file(), f"Missing {page}"
    html = page.read_text(encoding="utf-8")
    assert "https://gangaka.com/setup-remoto/" in html
