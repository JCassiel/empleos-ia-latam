"""Cabecera compacta /mejor-pagadas/ (loop 21 dic 2026 ronda 01:12).

AntiGravity 390 en vivo: primera vacante en y=976, «Novedades» dejaba un
· huérfano y la fila de compartir ocupaba 92px. Cabecera compacta ya
auditada en landings chip, subtítulo corto, atajo al #1 y correo en una
línea: la primera tarjeta debe asomar en el primer pantallazo.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_cabecera_compacta_mejor_pagadas():
    html = (ROOT / "src/templates/mejor-pagadas.html").read_text(encoding="utf-8")
    assert 'class="page-header page-header--compact"' in html
    assert 'class="section section--compact"' in html
    assert 'href="#titulo-mejor-pagadas">Ir al #1' in html
    # Sin H2 redundante (ronda 01:42): el ancla vive en la sección y la
    # primera tarjeta sube ~70px hacia el primer pantallazo.
    assert 'id="titulo-mejor-pagadas"' in html
    assert "section-header--compact" not in html
    assert "Novedades de la semana" not in html
    assert "Alerta del top 10% por correo, gratis" in html
    # La captación y el compartir táctil se quedan: solo se compactan.
    assert "buttondown.com/api/emails/embed-subscribe/trabajaia" in html
    assert '<p class="share-line"><span>Compartir:</span>' in html
