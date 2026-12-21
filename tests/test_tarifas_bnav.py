import build as B


def test_tarifas_bnav_apunta_a_mejor_pagadas_localizado():
    es = B.home_bottom_nav()
    en = B.home_bottom_nav("en")
    assert '<a href="/mejor-pagadas/" class="bnav-btn">' in es
    assert '<a href="#indice-tarifas" class="bnav-btn">' not in es
    assert '<a href="/en/best-paying/" class="bnav-btn">' in en
    assert 'href="/en/jobs/#filters-toggle"' in en
    assert 'aria-controls="en-mesa"' in en


def test_home_navigation_and_en_ranking_preserve_the_referral_filter(tmp_path):
    B.build_site(tmp_path)
    for home in ("index.html", "en/index.html"):
        page = (tmp_path / home).read_text()
        assert page.count('<nav class="bottom-nav"') == 1

    en_ranking = (tmp_path / "en/best-paying/index.html").read_text()
    es_ranking = (tmp_path / "mejor-pagadas/index.html").read_text()
    assert 'hreflang="es" href="https://trabajaia.com/mejor-pagadas/"' in en_ranking
    assert 'hreflang="en" href="https://trabajaia.com/en/best-paying/"' in es_ranking
    assert 'senior-designers-art-directors-help-detect-ai-generated-design-terac' in en_ranking
    assert 'video-annotators-paid-task-on-ai-training-data-terac' not in en_ranking
    assert 'quality-assurance-rater-spanish-speakers-in-mexico-telus' not in en_ranking
