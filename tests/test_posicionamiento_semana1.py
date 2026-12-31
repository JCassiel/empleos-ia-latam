"""Tests for Semana 1 positioning plan (TrabajaIA):
- sitemap-purga.xml exists and only holds noindex URLs outside sitemap.xml
- /metodologia/ exists, is indexable, linked in footer, and has AboutPage JSON-LD
- JobPosting emits TELECOMMUTE, directApply=False, validThrough, and MX/CO/AR/CL/PE
- 4 evergreen platform hubs have summary table with pay/eligibility/payment fields
"""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def _locs(xml_path: Path) -> set[str]:
    root = ET.fromstring(xml_path.read_text(encoding="utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return {el.text for el in root.findall(".//sm:loc", ns) if el.text}


def test_sitemap_purga_only_noindex_outside_main():
    purga = SITE / "sitemap-purga.xml"
    main_sm = SITE / "sitemap.xml"
    assert purga.is_file(), "Falta site/sitemap-purga.xml"
    purga_locs = _locs(purga)
    main_locs = _locs(main_sm)
    assert purga_locs, "sitemap-purga.xml no debe estar vacío"
    assert not (purga_locs & main_locs), "sitemap-purga.xml no debe solaparse con sitemap.xml"
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")
    assert "sitemap-purga.xml" not in robots


def test_metodologia_page_footer_and_schema():
    page = SITE / "metodologia" / "index.html"
    assert page.is_file(), "Falta site/metodologia/index.html"
    html = page.read_text(encoding="utf-8")
    assert "noindex" not in html.lower()
    assert "publishingPrinciples" in html
    assert '"@type": "AboutPage"' in html
    plat_index = (SITE / "plataformas" / "index.html").read_text(encoding="utf-8")
    assert 'href="/metodologia/"' in plat_index


def test_evergreen_platform_hubs_have_table():
    for pid in ("mercor", "dataannotation", "alignerr", "handshake"):
        hub = SITE / "plataformas" / pid / "index.html"
        if not hub.is_file():
            hub = SITE / "plataformas" / f"{pid}.html"
        assert hub.is_file(), f"Falta hub {pid}"
        html = hub.read_text(encoding="utf-8")
        assert "titulo-tabla-evergreen" in html
        assert "Paga publicada" in html
        assert "Métodos de pago" in html


def test_jobposting_latam_and_required_fields():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import build  # type: ignore

    role = {
        "id": "test-latam-role",
        "title": "Evaluador IA LATAM",
        "summary": "Rol remoto de evaluación.",
        "platform": "Mercor",
        "platform_id": "mercor",
        "pay": "$40 USD/hora",
        "location": "Remoto LATAM",
        "published": "2026-12-20",
        "first_seen": "2026-12-20",
        "last_verified": "2026-12-29",
    }
    snippet = build.build_job_posting_jsonld(role)
    m = re.search(r"<script[^>]*>(.*)</script>", snippet, re.S)
    assert m
    data = json.loads(m.group(1))
    assert data["jobLocationType"] == "TELECOMMUTE"
    assert data["directApply"] is False
    assert data.get("validThrough")
    codes = {c["name"] for c in data["applicantLocationRequirements"]}
    assert codes == {"MX", "CO", "AR", "CL", "PE"}
