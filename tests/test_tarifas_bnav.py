from pathlib import Path
def test_tarifas_bnav_apunta_a_mejor_pagadas():
    html = Path("src/templates/index.html").read_text(encoding="utf-8")
    assert '<a href="/mejor-pagadas/" class="bnav-btn">' in html
    assert '<a href="#indice-tarifas" class="bnav-btn">' not in html
