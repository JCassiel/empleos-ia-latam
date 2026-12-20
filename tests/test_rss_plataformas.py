"""RSS por plataforma (loop 19 dic 2026, distribución/conversión):
alerta sin cuenta ni correo para quien sigue una sola plataforma.
Un feed por plataforma activa con sus roles abiertos, enlazado
visible + autodiscovery desde la ficha, con UTM a la ficha del rol
(que es donde vive el referido). No entra al sitemap."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_rss_por_plataforma(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    platforms = [p for p in load("platforms.json") if p["status"] == "active"]
    roles = load("roles.json")
    assert platforms
    for p in platforms:
        pid = p["id"]
        feed_path = out / "plataformas" / pid / "feed.xml"
        assert feed_path.is_file(), pid
        root = ET.fromstring(feed_path.read_text(encoding="utf-8"))
        channel = root.find("channel")
        assert channel.find("title").text == f"TrabajaIA — Roles en {p['name']}"
        expected = [
            r for r in roles
            if r["status"] == "open" and (r["mexico_eligible"] or str(r.get("location","")).startswith("Remoto · "))
            and r["platform_id"] == pid
        ]
        items = channel.findall("item")
        assert len(items) == len(expected), pid
        for item in items:
            link = item.find("link").text
            assert "/empleos/" in link
            assert "utm_medium=alerta-plataforma" in link
            assert f"utm_campaign={pid}" in link
        page = (out / "plataformas" / f"{pid}.html").read_text(encoding="utf-8")
        assert f'href="/plataformas/{pid}/feed.xml"' in page
        assert "Alertas RSS" in page
    assert "feed.xml" not in (out / "sitemap.xml").read_text(encoding="utf-8")
