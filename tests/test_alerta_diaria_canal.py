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


def test_pulso_semanal_solo_referido_mx_first_seen_7d():
    roles = [role(),
             role(id="b", platform="Alignerr", first_seen="2026-12-26"),
             role(id="c", platform="Mercor", first_seen="2026-12-20"),
             role(id="d", platform="YPAI", first_seen="2026-12-30",
                  referral_url=None)]
    assert alerta.pulso_semanal(roles, today=TODAY) == (2, 2)
    text = alerta.build_alert(roles, today=TODAY)
    assert "Pulso semanal: 2 plataformas agregaron 2 vacantes nuevas en 7 días" in text
    assert "/pulso/?utm_source=whatsapp" in text
    # Una sola plataforma no es tendencia: se omite.
    assert "Pulso semanal" not in alerta.build_alert([role()], today=TODAY)


def test_plataforma_que_mas_agrego_solo_n3_sin_empate():
    roles = [role(),
             role(id="b", first_seen="2026-12-29"),
             role(id="c", first_seen="2026-12-28"),
             role(id="d", platform="Alignerr", first_seen="2026-12-30")]
    assert alerta.plataforma_que_mas_agrego(roles, today=TODAY) == ("Terac", 3)
    assert "la que más agregó: Terac (3)" in alerta.build_alert(roles, today=TODAY)
    empate = roles + [role(id="e", platform="Alignerr", first_seen="2026-12-29"),
                      role(id="f", platform="Alignerr", first_seen="2026-12-28")]
    assert alerta.plataforma_que_mas_agrego(empate, today=TODAY) is None
    assert "la que más agregó" not in alerta.build_alert(empate, today=TODAY)
    # n=2 no califica.
    assert alerta.plataforma_que_mas_agrego(roles[:2], today=TODAY) is None


def test_mejor_pagada_nueva_7d_distinta_sin_empate():
    roles = [role(pay="US$50/h"),
             role(id="b", platform="Alignerr", first_seen="2026-12-29", pay="US$80/h"),
             role(id="c", platform="Mercor", first_seen="2026-12-20", pay="US$200/h")]
    assert alerta.mejor_pagada_nueva_7d(roles, today=TODAY, excluir_id="rol-x")["id"] == "b"
    assert "La mejor pagada nueva en 7 días" in alerta.build_alert(roles, today=TODAY)
    empate = roles + [role(id="d", platform="YPAI", first_seen="2026-12-28", pay="US$80/h")]
    assert alerta.mejor_pagada_nueva_7d(empate, today=TODAY, excluir_id="rol-x") is None


def test_hoy_por_defecto_es_fecha_mexico_no_utc():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    assert alerta.hoy_mexico() == datetime.now(
        ZoneInfo("America/Mexico_City")).date()


def test_alerta_lista_demas_nuevas_de_hoy_hasta_2():
    roles=[role(), role(id="b", title="Rol B", pay="US$80/h"),
           role(id="c", title="Rol C", pay="US$60/h"),
           role(id="d", title="Rol D", pay="US$40/h")]
    text=alerta.build_alert(roles, today=TODAY)
    assert "3 vacante(s) nueva(s) más hoy" in text
    assert "Rol B" in text and "Rol C" in text and "Rol D" not in text
    assert "nueva(s) más hoy" not in alerta.build_alert([role()], today=TODAY)


def test_nuevas_50_mas_7d_solo_n2_paga_parseable():
    roles = [role(pay="US$150/h"),
             role(id="b", platform="Alignerr", first_seen="2026-12-29", pay="US$50-80/h"),
             role(id="c", platform="Mercor", first_seen="2026-12-28", pay="paga en ficha"),
             role(id="d", platform="YPAI", first_seen="2026-12-20", pay="US$200/h")]
    assert alerta.nuevas_50_mas_7d(roles, today=TODAY) == 2
    assert "2 vacantes nuevas de US$50+/h en 7 días" in alerta.build_alert(roles, today=TODAY)
    assert "US$50+/h en 7 días" not in alerta.build_alert(roles[:1], today=TODAY)


def test_cerradas_7d_solo_closed_on_registrado_en_ventana():
    roles = [role(),
             role(id="b", status="closed", closed_on="2026-12-31"),
             role(id="c", status="closed", closed_on="2026-12-26"),
             role(id="d", status="closed", closed_on="2026-12-20"),
             role(id="e", status="closed", closed_on=None)]
    assert alerta.cerradas_7d(roles, today=TODAY) == 2
    assert "2 vacante(s) cerraron en 7 días" in alerta.build_alert(roles, today=TODAY)
    assert "cerraron en 7 días" not in alerta.build_alert(roles[:2], today=TODAY)


def test_plataforma_cerrada_mas_reciente_solo_closed_on_sin_empate():
    roles = [role(),
             role(id="b", platform="Alignerr", status="closed", closed_on="2026-12-31"),
             role(id="c", platform="Mercor", status="closed", closed_on="2026-12-26")]
    assert alerta.plataforma_cerrada_mas_reciente(roles, today=TODAY) == "Alignerr"
    assert "la más reciente, en Alignerr" in alerta.build_alert(roles, today=TODAY)
    empate = roles + [role(id="d", platform="YPAI", status="closed",
                           closed_on="2026-12-31")]
    assert alerta.plataforma_cerrada_mas_reciente(empate, today=TODAY) is None
    assert "la más reciente, en" not in alerta.build_alert(empate, today=TODAY)


def test_fecha_cerrada_mas_reciente_solo_closed_on_registrado():
    roles = [role(),
             role(id="b", platform="Alignerr", status="closed", closed_on="2026-12-31"),
             role(id="c", platform="Mercor", status="closed", closed_on="2026-12-26")]
    assert alerta.fecha_cerrada_mas_reciente(roles, today=TODAY) == "2026-12-31"
    assert "la más reciente, en Alignerr, el 2026-12-31" in alerta.build_alert(roles, today=TODAY)
    assert alerta.fecha_cerrada_mas_reciente([role()], today=TODAY) is None


def test_guardian_sin_date_today_en_scripts():
    # Bug 31 dic: date.today() UTC silenciaba de noche CST.
    from pathlib import Path
    scripts = Path(__file__).resolve().parent.parent / "scripts"
    culpables = [f.name for f in scripts.rglob("*.py")
                 if "date.today()" in f.read_text(encoding="utf-8")]
    assert culpables == []


def test_segunda_plataforma_que_mas_agrego_solo_n3_sin_empate():
    roles = [role()] + [role(id=f"t{i}", first_seen="2026-12-30")
                        for i in range(3)] \
        + [role(id=f"a{i}", platform="Alignerr", first_seen="2026-12-29")
           for i in range(3)]
    # Terac 4, Alignerr 3: segunda califica.
    assert alerta.segunda_plataforma_que_mas_agrego(roles, today=TODAY) == ("Alignerr", 3)
    assert "la que más agregó: Terac (4); la segunda: Alignerr (3)" in alerta.build_alert(roles, today=TODAY)
    empate = roles + [role(id="m0", platform="Mercor", first_seen="2026-12-29"),
                      role(id="m1", platform="Mercor", first_seen="2026-12-29"),
                      role(id="m2", platform="Mercor", first_seen="2026-12-29")]
    assert alerta.segunda_plataforma_que_mas_agrego(empate, today=TODAY) is None
    assert "la segunda" not in alerta.build_alert(empate, today=TODAY)


def test_hereda_referral_de_plataforma():
    roles = [role(id="ypai-1", platform="YPAI", platform_id="ypai",
                  referral_url=None)]
    platforms = [{"id": "ypai", "referral_url": "https://ypai.example/ref"}]
    assert alerta.build_alert(roles, today=TODAY) is None
    text = alerta.build_alert(roles, today=TODAY, platforms=platforms)
    assert text is not None and "ypai-1" in text

