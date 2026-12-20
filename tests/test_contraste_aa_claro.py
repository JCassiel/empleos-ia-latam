"""Contraste AA tema claro (loop 20 dic 2026 ronda 16:57): muted oscuro
suficiente sobre canvas/subtle/surface y sin opacidad que lo diluya."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _lum(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
           for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _ratio(fg, bg):
    hi, lo = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_muted_claro_aa_sobre_fondos():
    for bg in ("#f6f3ec", "#ece6da", "#ffffff"):
        assert _ratio("#4e5763", bg) >= 4.5, bg


def test_tokens_y_opacidad_en_plantillas():
    home = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert "--muted:#4E5763" in home and "#59626E" not in home
    assert "--muted: #4e5763" in css and "--ink-mute: #4e5763" in css
    assert ".search-box input::placeholder{color:var(--muted);opacity:1}" in home
    assert "opacity:.85" not in home.split(".mode-toggle .mode-n")[1][:120]
    assert "opacity: 1;" in css.split('input[type="search"]::placeholder {')[1][:120]
