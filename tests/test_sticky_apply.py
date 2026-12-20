"""CTA fijo móvil en ficha (loop 19 dic 2026): paga + aplicar al alcance
del pulgar en móvil, reutilizando el mismo apply_url de referido."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_ficha_es_en_tienen_sticky_apply_con_mismo_href():
    for tpl in ("src/templates/empleo.html", "src/templates/en/empleo.html"):
        html = (ROOT / tpl).read_text(encoding="utf-8")
        assert 'class="sticky-apply"' in html
        assert html.count('href="{{ apply_url }}"') == 3  # hero, cómo aplicar, sticky
        assert "{{ pay_display }}" in html.split('class="sticky-apply"')[1]


def test_sticky_apply_solo_movil():
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".sticky-apply { display: none; }" in css
    bloque = css.split(".sticky-apply { display: none; }")[1]
    assert "@media (max-width: 767px)" in bloque
    assert "position: fixed" in bloque
    assert "safe-area-inset-bottom" in bloque


def test_sticky_apply_solo_tras_scroll():
    # Gemini/Astra 20 dic: no duplicar Aplicar en el primer pantallazo.
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert "initStickyApply" in js and "IntersectionObserver" in js
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".sticky-apply--hidden" in css
    assert "prefers-reduced-motion" in css
