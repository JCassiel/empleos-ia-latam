"""Alerta diaria de canal: solo nuevas verificadas hoy con referido."""
import importlib.util
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "alerta", ROOT / "scripts/alerta_diaria_canal.py")
alerta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(alerta)

TODAY = date(2026, 12, 31)


def role(**kw):
    base = {"id": "rol-x", "title": "Rol X", "platform": "Terac",
            "pay": "$150/hora", "difficulty": "alta", "status": "open",
            "mexico_eligible": True, "referral_url": "https://example.com/r",
            "first_seen": "2026-12-31", "last_verified": "2026-12-31"}
    base.update(kw)
    return base


def test_alerta_titular_y_cifra_en_primeras_dos_lineas():
    text = alerta.build_alert([role()], today=TODAY)
    lines = text.splitlines()
    assert "Rol X" in lines[0]
    assert "$150/hora" in lines[1] and "Terac" in lines[1]
    assert "https://trabajaia.com/empleos/rol-x/?utm_source=whatsapp" in text
    assert "Nunca pagues" in text


def test_silencio_si_no_es_nueva_o_no_verificada_hoy():
    assert alerta.build_alert([role(first_seen="2026-12-30")], today=TODAY) is None
    assert alerta.build_alert([role(last_verified="2026-12-30")], today=TODAY) is None


def test_silencio_sin_referido_o_cerrada_o_no_mexico():
    assert alerta.build_alert([role(referral_url=None)], today=TODAY) is None
    assert alerta.build_alert([role(status="closed")], today=TODAY) is None
    assert alerta.build_alert([role(mexico_eligible=False)], today=TODAY) is None
