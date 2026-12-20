"""WebSite/SearchAction + búsqueda enlazable ?q= (loop 17 dic 2026)."""
import json
from pathlib import Path

import build as B

ROOT = Path(__file__).resolve().parents[1]


def test_website_jsonld_search_action():
    html = B.build_website_jsonld(
        {"site_name": "TrabajaIA", "domain": "trabajaia.com", "language": "es-MX"})
    data = json.loads(html.removeprefix('<script type="application/ld+json">')
                      .removesuffix("</script>"))
    assert data["@type"] == "WebSite"
    action = data["potentialAction"]
    assert action["@type"] == "SearchAction"
    assert action["target"]["urlTemplate"] == \
        "https://trabajaia.com/?q={search_term_string}"
    assert "Cassiel" not in html


def test_home_lee_y_sincroniza_q():
    tpl = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
    assert "{{{ website_jsonld_html }}}" in tpl
    assert "params.get('q')" in tpl
    assert "params.get('paga')" in tpl
    assert "url.searchParams.set('q'" in tpl
