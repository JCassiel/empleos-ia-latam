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
