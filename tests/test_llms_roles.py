"""llms.txt con vacantes abiertas (loop de mejora 17 dic 2026)."""
import build as B

def test_llms_vacantes_referido_primero_con_paga_y_fecha():
    roles = [
        {"id": "sin-ref", "platform": "TELUS", "title": "Rol Sin Referido",
         "pay": "$10/hora", "last_verified": "2026-12-17"},
        {"id": "con-ref", "platform": "Mercor", "title": "Rol Con Referido",
         "pay": "$40/hora", "referral_url": "https://example.com/r",
         "last_verified": "2026-12-16"},
        {"platform": "Mercor", "title": "Sin Ficha", "pay": "$99/hora"},
    ]
    data = B.build_pay_index_data(roles=roles, platforms=[{"name": "Mercor"}],
                                  mxn_rate=20.0, updated_at="2026-12-17")
    text = B.render_llms_txt(data)
    assert "## Vacantes abiertas verificadas" in text
    assert text.index("con-ref") < text.index("sin-ref")
    assert "$40/hora (verificado 2026-12-16)" in text
    assert "Sin Ficha" not in text
    assert "https://trabajaia.com/guias/" in text
