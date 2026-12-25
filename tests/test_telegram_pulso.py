from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_paginas_hoy_enlazan_canal_telegram():
    for name in ["pulso.html", "con-vacantes-hoy.html", "novedades.html", "mejor-pagadas.html", "contratando.html", "acepta-mexico.html", "descubre.html", "plataformas.html", "sin-experiencia.html"]:
        html = (ROOT / "src/templates" / name).read_text(encoding="utf-8")
        assert "https://t.me/trabajaia" in html, name


def test_contratando_telegram_intercalado_con_utm():
    html = (ROOT / "src/templates/contratando.html").read_text(encoding="utf-8")
    assert "https://t.me/trabajaia?utm_source=contratando&utm_medium=telegram" in html
    assert "no alertas personalizadas" in html
