"""Loop 27 dic 2026: ficha de plataforma con método registrado enlaza
a /por-pago/ y a la guía de cobro desde México; sin método, no."""
from build import pay_terms_html


def test_con_metodo_enlaza_por_pago_y_guia():
    html = pay_terms_html({"pay_method": "PayPal"}, "es")
    assert "/por-pago/?utm_source=plataforma" in html
    assert "Cómo cobras desde México" in html


def test_sin_metodo_no_inventa_enlaces():
    html = pay_terms_html({}, "es")
    assert "/por-pago/" not in html
    assert "No publicado" in html
