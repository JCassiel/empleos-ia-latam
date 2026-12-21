"""Bordes de controles >=3:1 (loop 21 dic ronda 02:57, AntiGravity 390)."""
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "src/styles/main.css").read_text(encoding="utf-8")


def _lum(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _ratio(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def test_border_strong_oscuro_y_claro_sobre_3_a_1():
    assert "--border-strong: #5d7185" in CSS
    assert 'html[data-theme="light"] { --border-strong: #96876a; }' in CSS
    assert _ratio("5d7185", "151b21") >= 3.0  # oscuro sobre --surface
    assert _ratio("96876a", "f6f3ec") >= 3.0  # claro sobre --canvas
    assert _ratio("96876a", "ffffff") >= 3.0  # claro sobre --surface


def test_controles_usan_border_strong():
    bloque = CSS.split("Contraste de bordes de controles", 1)[1]
    for selector in ('input[type="email"]', "select", ".btn--ghost"):
        assert selector in bloque
    assert "border-color: var(--border-strong);" in bloque
