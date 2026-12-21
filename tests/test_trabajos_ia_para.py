"""Trabajos de IA por perfil /trabajos-ia-para/ (loop 20 dic 2026
ronda 22:42, idea Gemini 21:57 + Astra 6.3 Light 22:42).

Competencias EN copiables + vacantes compatibles solo con referido
verificado; noindex si un perfil queda sin vacantes; nunca promete
selección, elegibilidad ni pago.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = (ROOT / "scripts/build.py").read_text()
TPL = (ROOT / "src/templates/trabajos-ia-para.html").read_text()
TE = (ROOT / "src/templates/traducir-experiencia-a-ia.html").read_text()


def test_perfiles_registrados_y_sitemap():
    for slug in ("docentes", "finanzas", "atencion-al-cliente"):
        assert f'"slug": "{slug}"' in BUILD
    assert 'pages["trabajos-ia-para/index.html"]' in BUILD
    assert 'sitemap_paths.append("/trabajos-ia-para/")' in BUILD
    assert "noindex, follow" in BUILD  # perfil sin vacantes no indexa


def test_solo_referido_y_honestidad():
    assert "has_referral(r, platform_by_id.get" in BUILD
    assert "Hoy no encontramos vacantes abiertas relacionadas" in BUILD
    assert "garantiza selección, horas ni pagos" in TPL
    assert "Inventar experiencia se nota" in TPL
    assert "Ninguna plataforma legítima te pide dinero por WhatsApp" in TPL
    assert "fetch(" not in TPL and "localStorage" not in TPL


def test_tactiles_y_enlazado():
    assert "min-height:52px" in TPL  # CTA ancho completo
    assert "min-height:44px" in TPL  # copiar frase
    assert 'href="/descubre/' in TPL
    assert 'href="/que-significa-esta-vacante/"' in TPL
    assert 'href="/trabajos-ia-para/"' in TE
