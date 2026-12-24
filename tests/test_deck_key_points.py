"""Deck + caja «En corto» en guías (formato Xataka, 21 dic 2026)."""

import build as B


def test_deck_y_key_points_se_renderizan():
    post = {
        "deck": "Una bajada que añade información.",
        "key_points": ["Punto uno.", "Punto dos.", "Punto tres."],
    }
    deck_html, key_html = B.post_deck_key_points_html(post)
    assert 'class="post-deck"' in deck_html
    assert "Una bajada" in deck_html
    assert 'class="key-points"' in key_html
    assert "En corto" in key_html
    assert key_html.count("<li>") == 3


def test_sin_campos_no_renderiza_nada():
    assert B.post_deck_key_points_html({}) == ("", "")
    assert B.post_deck_key_points_html({"key_points": ["solo uno"]}) == ("", "")


def test_escapa_html():
    deck_html, _ = B.post_deck_key_points_html({"deck": "<script>x</script>"})
    assert "<script>" not in deck_html


def test_guia_anyoneai_en_vivo_con_en_corto(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    html = (out / "guias/anyoneai-desde-mexico-cuanto-paga-2026.html").read_text(
        encoding="utf-8"
    )
    assert 'class="post-deck"' in html
    assert 'class="key-points"' in html
    assert "En corto" in html
    for folder, label in (("guias", "En corto"), ("en/guides", "In short")):
        for guide in (out / folder).glob("*.html"):
            if guide.name == "index.html":
                continue
            content = guide.read_text(encoding="utf-8")
            assert 'class="post-deck"' in content, guide
            assert f'<aside class="key-points" aria-label="{label}">' in content, guide
