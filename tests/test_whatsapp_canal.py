"""Canal WhatsApp TrabajaIA enlazado (creado 29 dic, sin enlace hasta 30 dic)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CANAL = "https://whatsapp.com/channel/0029VbGzXCUF1YlUyPHX9D13"

def test_canal_en_footer_home_y_noticias_con_utm():
    build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    home = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
    noticias = (ROOT / "src/templates/noticias.html").read_text(encoding="utf-8")
    assert f"{CANAL}?utm_source=footer&utm_medium=whatsapp-channel" in build
    assert f"{CANAL}?utm_source=home&utm_medium=whatsapp-channel" in home
    assert f"{CANAL}?utm_source=noticias&utm_medium=whatsapp-channel" in noticias

def test_canal_en_descubre_y_novedades_con_utm():
    for name in ("descubre", "novedades"):
        html = (ROOT / f"src/templates/{name}.html").read_text(encoding="utf-8")
        assert f"{CANAL}?utm_source={name}&utm_medium=whatsapp-channel" in html, name
