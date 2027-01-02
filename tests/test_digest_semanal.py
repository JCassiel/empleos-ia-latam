"""Digest semanal: enlaces a ficha con UTM, nunca al agregador."""
import json
from datetime import date
from pathlib import Path

import digest_semanal as D

REPO = Path(__file__).resolve().parent.parent


def test_digest_enlaces_solo_ficha_con_utm():
    roles = json.loads((REPO / "data/roles.json").read_text(encoding="utf-8"))
    platforms = json.loads((REPO / "data/platforms.json").read_text(encoding="utf-8"))
    out = D.build_digest(roles, platforms, today=date(2026, 12, 19))
    assert "trabajaia.com/empleos/" in out
    assert "utm_source=telegram" in out
    assert "aitrainer" not in out
    assert "mediana" in out


def test_pay_top_rango():
    assert D.pay_top("$25–$35/hora") == 35.0
    assert D.pay_top("") is None


def test_digest_excluye_roles_sin_referido():
    roles = [
        {"id": "con-ref", "title": "Con Ref", "platform": "Alignerr",
         "platform_id": "alignerr", "pay": "$40/hora", "status": "open",
         "mexico_eligible": True, "referral_url": None,
         "first_seen": "2026-12-19"},
        {"id": "sin-ref", "title": "Sin Ref", "platform": "Telus",
         "platform_id": "telus", "pay": "$99/hora", "status": "open",
         "mexico_eligible": True, "referral_url": None,
         "first_seen": "2026-12-19"},
    ]
    platforms = [
        {"id": "alignerr", "status": "active", "mexico_eligible": True,
         "referral_url": "https://alignerr.example/ref"},
        {"id": "telus", "status": "active", "mexico_eligible": True,
         "referral_url": None},
    ]
    out = D.build_digest(roles, platforms, today=date(2026, 12, 19))
    assert "con-ref" in out
    assert "sin-ref" not in out
    assert "1 roles abiertos" in out

