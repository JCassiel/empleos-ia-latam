"""Tests de la página de inicio V5 ("La Mesa de Criterio" + Tino) generada desde JSON."""

import json
import re
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def _extract_json_script(html_text: str, script_id: str):
    m = re.search(
        rf'<script type="application/json" id="{re.escape(script_id)}">(.*?)</script>',
        html_text,
        re.DOTALL,
    )
    assert m is not None, f"Falta el bloque JSON #{script_id} en index.html"
    return json.loads(m.group(1).replace(r"\u003c", "<"))


def test_home_v5_genera_roles_y_plataformas_dinamicamente(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")

    roles_data = json.loads((DATA / "roles.json").read_text(encoding="utf-8"))
    platforms_data = json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))
    active_ids = {p["id"] for p in platforms_data if p["status"] == "active" and p.get("mexico_eligible") is not False}
    open_roles = [r for r in roles_data if r["status"] == "open" and r["platform_id"] in active_ids and (r["mexico_eligible"] or str(r.get("location","")).startswith("Remoto · "))]
    plat_with_roles = {r["platform_id"] for r in open_roles}

    embedded_roles = _extract_json_script(home, "v5-roles-data")
    embedded_plats = _extract_json_script(home, "v5-platforms-data")
    assert len(embedded_roles) == len(open_roles)
    assert {r["id"] for r in embedded_roles} == {r["id"] for r in open_roles}
    assert set(embedded_plats.keys()) == plat_with_roles
    mx_count = sum(1 for r in open_roles if r["mexico_eligible"] is True)
    assert f"{mx_count} de {len(open_roles)} vacantes abiertas en el catálogo figuran como elegibles desde México" in home
    assert f'value="MX">MX ({mx_count})</option>' in home


def test_home_v5_cambia_cuando_cambia_roles_json(tmp_path, monkeypatch):
    real_load = B.load_json

    def load_with_extra_role(path):
        data = real_load(path)
        if Path(path).name == "roles.json":
            extra = dict(data[0])
            extra["id"] = "qa-synthetic-check-mercor"
            extra["title"] = "QA Synthetic Check Role"
            extra["pay"] = "$99/hora"
            return data + [extra]
        return data

    monkeypatch.setattr(B, "load_json", load_with_extra_role)
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")

    expected_count = len([r for r in real_load(DATA / "roles.json") if r["status"] == "open" and (r["mexico_eligible"] or str(r.get("location","")).startswith("Remoto · "))]) + 1
    embedded_roles = _extract_json_script(home, "v5-roles-data")
    assert len(embedded_roles) == expected_count
    extra_item = next(r for r in embedded_roles if r["id"] == "qa-synthetic-check-mercor")
    assert extra_item["title"] == "QA Synthetic Check Role"
    assert extra_item["payMin"] == 99.0
    mx_count = sum(1 for r in embedded_roles if r["mexicoEligible"] is True)
    assert f"{mx_count} de {expected_count} vacantes abiertas en el catálogo figuran como elegibles desde México" in home
    assert f'value="MX">MX ({mx_count})</option>' in home


def test_home_v5_preserva_seo_jsonld_y_subpaginas(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")

    assert '<link rel="canonical" href="https://trabajaia.com/">' in home
    assert '<link rel="alternate" hreflang="es" href="https://trabajaia.com/">' in home
    assert '<link rel="alternate" hreflang="en" href="https://trabajaia.com/en/">' in home
    assert '<link rel="alternate" hreflang="x-default" href="https://trabajaia.com/">' in home
    assert '<meta property="og:title"' in home
    assert '<meta property="og:description"' in home
    assert '<meta property="og:image" content="https://trabajaia.com/og-image.jpg">' in home
    assert '<meta name="twitter:card" content="summary_large_image">' in home
    assert '"@type": "FAQPage"' in home
    # JobPosting solo en fichas, no en home (Google for Jobs, 20 dic).
    assert '"@type": "JobPosting"' not in home

    for route in ("/empleos/", "/plataformas/", "/academia/", "/en/", "/como-verificamos/", "/calculadora/"):
        assert f'href="{route}"' in home


def test_home_v5_preserva_referidos_y_sin_textos_demo(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")

    embedded_roles = _extract_json_script(home, "v5-roles-data")
    apply_urls = [r["applyUrl"] for r in embedded_roles]
    assert any("work.mercor.com?referralCode=" in u for u in apply_urls)
    assert any("app.alignerr.com/signin?referral-code=" in u for u in apply_urls)
    assert any("jobs.micro1.ai/post/" in u and "referralCode=" in u for u in apply_urls)
    assert any("jobs.anyoneai.com/?via=" in u for u in apply_urls)
    for r in embedded_roles:
        assert not B._is_aggregator_url(r["applyUrl"])

    lower_home = home.lower()
    for forbidden in (
        "prototipo",
        "datos de ejemplo",
        "(demo)",
        "demo-banner",
        "plataforma alfa",
        "núcleo beta",
        "datos gamma",
        "red delta",
        "estudio épsilon",
        "taller zeta",
        "sample_jobs",
        "sample_referrals",
        "ejemplo.",
    ):
        assert forbidden not in lower_home, f"Texto de prototipo inesperado en home: {forbidden}"


def test_home_v5_frescura_anti_ghosting(tmp_path):
    """Anti-ghosting: frescura honesta en tarjetas, sin fechas fijas que envejezcan."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")

    # Chip de filtro por verificación reciente y su lógica completa
    assert 'data-qchip="freshWeek">Verificadas esta semana</button>' in home
    assert "state.quick.freshWeek" in home
    # Etiqueta honesta sin alarma roja: >14 días muestra la fecha de verificación
    assert "Sin reverificar hace" not in home
    assert "fresh-stale" not in home
    assert "Verificada el " in home
    assert "Verificada hoy" in home
    assert "freshnessLabel" in home
    # «Reciente» dinámico (≤7 días), nunca una fecha fija en el código
    assert "firstSeen >= '2026" not in home
    assert "daysAgo(job.firstSeen) <= 7" in home
    # Orden «Más recientes» = verificadas más recientemente primero
    assert "(b.lastVerified || b.firstSeen" in home


def test_reporte_vacante_cerrada_en_ficha_y_detalle(tmp_path):
    """Anti-ghosting: reporte en un clic desde la ficha y el detalle."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "Reportar si ya cerró" in home
    assert "mailto:contacto@trabajaia.com?subject=" in home
    roles = json.loads((DATA / "roles.json").read_text(encoding="utf-8"))
    role = next(r for r in roles if r["status"] == "open")
    detail = (out / "empleos" / role["id"] / "index.html").read_text(encoding="utf-8")
    assert "Reportar vacante cerrada o sin tareas" in detail
    assert f"subject=Reporte%20de%20vacante%3A%20{role['id']}" in detail


def test_home_chips_espanol_y_desde_100(tmp_path):
    """Atajos del feed: En español (solo título) y Desde US$100/h (paga mínima)."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    # Primeros chips: en móvil solo se ven tres, estos deben caber.
    assert home.index('data-qchip="sinExp"') < home.index('data-qchip="esEspanol"') < home.index('data-qchip="pay100"') < home.index('data-qchip="solidas"')
    assert 'data-qchip="pay100">Desde US$100/h</button>' in home
    assert "job.payMin >= 100" in home
    assert "params.get('idioma') === 'espanol'" in home
    assert '"esEspanol":true' in home


def test_landings_chip_en_espanol_y_desde_100(tmp_path):
    """Landings indexables de los chips: mismo criterio honesto, solo referido."""
    out = tmp_path / "site"
    B.build_site(out)
    esp = (out / "en-espanol" / "index.html").read_text(encoding="utf-8")
    assert "Vacantes de entrenamiento de IA en español" in esp
    assert "el título del rol pide Spanish/español" in esp
    assert "trabajaia-en-espanol-es" in esp
    cien = (out / "desde-100-usd" / "index.html").read_text(encoding="utf-8")
    assert "Vacantes de IA desde US$100 por hora" in cien
    assert "paga mínima publicada de US$100/h o más" in cien
    assert "un rango «hasta» no cuenta" in cien
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    # Con >=3 roles reales entran al sitemap (10 en español, 14 desde 100
    # según el chip de la ronda anterior; el mínimo real puede variar).
    assert "https://trabajaia.com/en-espanol/" not in sitemap
    assert "https://trabajaia.com/desde-100-usd/" not in sitemap
    sencilla = (out / "entrada-sencilla" / "index.html").read_text(encoding="utf-8")
    assert "Vacantes de entrada sencilla para entrenar IA" in sencilla
    assert "estimación de TrabajaIA" in sencilla
    assert "no promete aceptación" in sencilla
    assert "trabajaia-entrada-sencilla-es" in sencilla
    assert "https://trabajaia.com/entrada-sencilla/" not in sitemap
    # Compactas 390px (ronda 11:27): encabezado corto, aviso corto visible,
    # criterio+aviso completo en desplegable bajo la lista, mediana real.
    for page in (esp, cien, sencilla):
        assert "page-header--compact" in page
        assert "Cómo se eligen estos roles" in page
        assert "mediana publicada US$" in page
        assert page.index("ledger ledger--standalone") < page.index("Cómo se eligen estos roles")
    assert "pueden pedir inglés" in esp
    assert "no garantiza horas" in cien


def test_rss_por_landing_chip(tmp_path):
    """RSS por landing: mismo criterio, enlace a ficha UTM, nunca referido directo."""
    out = tmp_path / "site"
    B.build_site(out)
    for slug in ("en-espanol", "desde-100-usd", "entrada-sencilla"):
        feed = (out / f"{slug}.xml").read_text(encoding="utf-8")
        assert "<rss" in feed and feed.count("<item>") >= 3
        assert f"utm_source=rss&amp;utm_medium={slug}" in feed
        assert "referido verificado" in feed
        assert "referral" not in feed.lower().split("referido verificado")[0][-200:]
        page = (out / slug / "index.html").read_text(encoding="utf-8")
        assert f'href="/{slug}.xml" aria-label="Seguir vacantes' in page and ">Seguir por RSS</a>" in page
    assert "en-espanol.xml" not in (out / "sitemap.xml").read_text(encoding="utf-8")


def test_recordatorio_semanal_landings_chip(tmp_path):
    """Recordatorio sin correo: .ics semanal + Google Calendar con UTM
    a la landing (nunca al referido) y píldoras 44px bajo la lista."""
    out = tmp_path / "site"
    B.build_site(out)
    for slug in ("en-espanol", "desde-100-usd", "entrada-sencilla"):
        ics = (out / f"recordatorio-{slug}.ics").read_text(encoding="utf-8")
        assert "BEGIN:VCALENDAR" in ics and "RRULE:FREQ=WEEKLY;BYDAY=MO" in ics
        assert f"utm_source=recordatorio" in ics and f"utm_campaign={slug}" in ics
        assert "nunca pagues por postular" in ics
        page = (out / slug / "index.html").read_text(encoding="utf-8")
        assert f'href="/recordatorio-{slug}.ics" download' in page
        assert "calendar.google.com/calendar/render?action=TEMPLATE" in page
        assert "Recordarme revisar en PC (sin correo)" in page
        assert page.index("ledger ledger--standalone") < page.index("Recordarme revisar en PC")
    css = (out / "main.css").read_text(encoding="utf-8")
    assert ".landing-actions a" in css and "min-height: 44px" in css
    assert ".page-header--compact .breadcrumb a" in css
