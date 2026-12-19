"""El alta por correo (Buttondown) debe quedar cableada en ES y EN.

Regresión: los formularios vivían con action="#" y el botón deshabilitado
("Próximamente"), así que ningún visitante podía suscribirse.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ENDPOINT = "https://buttondown.com/api/emails/embed-subscribe/trabajaia"


def _read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def test_formulario_es_apunta_a_buttondown_con_tag_es():
    html = _read("src/templates/index.html")
    assert f'action="{ENDPOINT}"' in html
    assert 'name="email"' in html
    assert 'value="1" name="embed"' in html
    assert 'value="es" name="tag"' in html
    assert "Próximamente podrás recibir alertas" not in html


def test_formulario_en_apunta_a_buttondown_con_tag_en():
    html = _read("src/templates/en/index.html")
    assert f'action="{ENDPOINT}"' in html
    assert 'name="email"' in html
    assert 'value="1" name="embed"' in html
    assert 'value="en" name="tag"' in html
    assert "Soon you'll be able to receive alerts" not in html


def test_novedades_tambien_captura_correos():
    html = _read("src/templates/novedades.html")
    assert f'action="{ENDPOINT}"' in html
    assert 'value="trabajaia-novedades-es" name="metadata__origen"' in html
