"""Tests del Índice de Pagas IA LATAM (ítem 5, 5 dic 2026).

Adaptado del entregable de Gemini (chat "Índice Pagas IA LATAM"):
- los tests importan `build` directamente, como el resto del repo;
- el HTML de /indice-ia/ lo genera build_site con render_page (no
  write_indice_ia_artifacts, que escribe solo JSON + 2 CSV + llms.txt);
- no existe dist/ en este repo: el build escribe en site/ y los tests de
  página completa construyen el sitio en tmp_path, como test_build.py.
"""

import csv
import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"

MERCOR_FIXTURE_ROLES = [
    {"platform": "Mercor", "title": "Business Strategy", "pay": "$200"},
    {"platform": "Mercor", "title": "Finance", "pay": "$60–180"},
    {"platform": "Mercor", "title": "Market Research", "pay": "$120"},
    {"platform": "Mercor", "title": "Rubrics Tech", "pay": "$80–120"},
    {"platform": "Mercor", "title": "Rubrics Generalist", "pay": "$85–110"},
    {"platform": "Mercor", "title": "Senior Product Panelist", "pay": "$75–100"},
    {"platform": "Mercor", "title": "Data Analysis", "pay": "$80"},
    {"platform": "Mercor", "title": "Spanish Linguistic", "pay": "$40", "language": "Español"},
    {"platform": "Mercor", "title": "Mexican Spanish", "pay": "$40", "language": "Español"},
    {"platform": "Mercor", "title": "Generalist Queries", "pay": "$35"},
]


@pytest.mark.parametrize(
    ("raw_pay", "expected"),
    [
        ("$85–110/hora", {"min_usd": 85.0, "max_usd": 110.0, "midpoint_usd": 97.5}),
        ("$75-100/hr", {"min_usd": 75.0, "max_usd": 100.0, "midpoint_usd": 87.5}),
        ("$60—180", {"min_usd": 60.0, "max_usd": 180.0, "midpoint_usd": 120.0}),
        ("USD $80 - $120 / hora", {"min_usd": 80.0, "max_usd": 120.0, "midpoint_usd": 100.0}),
        ("$200", {"min_usd": 200.0, "max_usd": 200.0, "midpoint_usd": 200.0}),
        ("$40/hora", {"min_usd": 40.0, "max_usd": 40.0, "midpoint_usd": 40.0}),
        ("$22.50/hr", {"min_usd": 22.5, "max_usd": 22.5, "midpoint_usd": 22.5}),
        ("$1,200", {"min_usd": 1200.0, "max_usd": 1200.0, "midpoint_usd": 1200.0}),
        ("$85,50/hora", {"min_usd": 85.5, "max_usd": 85.5, "midpoint_usd": 85.5}),
        ("$1,200–1,500/hora", {"min_usd": 1200.0, "max_usd": 1500.0, "midpoint_usd": 1350.0}),
    ],
)
def test_parse_pay_usd_valid_formats(raw_pay: str, expected: dict[str, float]) -> None:
    assert B.parse_pay_usd(raw_pay) == expected


@pytest.mark.parametrize(
    "invalid_pay",
    [
        None,
        "",
        "   ",
        "No publicada",
        "no publicado",
        "A convenir",
        "Por definir",
        "Confidencial",
        "Sin tarifa",
        "$120–80/hora",
        "$20 bono + $50/hora",
        "$0/hora",
    ],
)
def test_parse_pay_usd_rejects_unpublished_or_ambiguous(invalid_pay: str | None) -> None:
    assert B.parse_pay_usd(invalid_pay) is None


def test_compute_median_standard_rules() -> None:
    assert B.compute_median([]) is None
    assert B.compute_median([45.0]) == 45.0
    assert B.compute_median([9.0]) == 9.0
    assert B.compute_median([20.0, 25.0]) == 22.50
    assert B.compute_median([100.0, 10.0, 50.0]) == 50.0

    mercor_midpoints = [35.0, 40.0, 40.0, 80.0, 87.5, 97.5, 100.0, 120.0, 120.0, 200.0]
    assert B.compute_median(mercor_midpoints) == 92.50


def test_usd_to_mxn_conversion() -> None:
    rate = 19.7626
    assert B.usd_to_mxn(92.50, rate) == 1828.04
    assert B.usd_to_mxn(40.00, rate) == 790.50
    assert B.usd_to_mxn(None, rate) is None


def test_load_mxn_rate_real_file() -> None:
    # Derivado del archivo real: la tasa cambia a diario.
    rates = json.loads((DATA / "rates.json").read_text(encoding="utf-8"))
    rate, updated_at = B.load_mxn_rate(DATA / "rates.json")
    assert rate == rates["rates"]["MXN"]
    assert updated_at == rates["date"]


def test_build_pay_index_excludes_unpublished_and_groups_dimensions() -> None:
    roles = [
        *MERCOR_FIXTURE_ROLES,
        {"platform": "Alignerr", "title": "Generalist AI Trainer", "pay": "No publicada"},
        {"platform": "AnyoneAI", "title": "AI Engineer Evaluator", "pay": "$45/hora", "area": "Ingeniería"},
    ]
    platforms = [{"name": "Mercor"}, {"name": "Alignerr"}, {"name": "AnyoneAI"}, {"name": "PlataformaVacía"}]

    data = B.build_pay_index_data(roles=roles, platforms=platforms, mxn_rate=19.7626, updated_at="2026-12-05")

    assert data["meta"]["licencia"] == "CC BY 4.0"
    assert data["meta"]["total_plataformas_monitoreadas"] == 4
    assert data["meta"]["total_roles_activos"] == 12
    assert data["meta"]["roles_con_paga_publicada"] == 11
    assert data["meta"]["roles_sin_paga_publicada"] == 1

    by_plat = {row["grupo"]: row for row in data["medianas_por_plataforma"]}
    assert by_plat["Mercor"]["roles_con_paga_n"] == 10
    assert by_plat["Mercor"]["mediana_usd"] == 92.50
    assert by_plat["Mercor"]["mediana_mxn"] == 1828.04
    assert by_plat["Mercor"]["rango_min_usd"] == 35.00
    assert by_plat["Mercor"]["rango_max_usd"] == 200.00

    assert by_plat["Alignerr"]["roles_listados"] == 1
    assert by_plat["Alignerr"]["roles_con_paga_n"] == 0
    assert by_plat["Alignerr"]["mediana_usd"] is None
    assert by_plat["Alignerr"]["estado"] == "No publicada"

    by_lang = {row["grupo"]: row for row in data["medianas_por_idioma"]}
    assert by_lang["Español"]["roles_con_paga_n"] == 2
    assert by_lang["Español"]["mediana_usd"] == 40.00

    by_area = {row["grupo"]: row for row in data["medianas_por_area"]}
    assert by_area["Ingeniería"]["roles_con_paga_n"] == 1
    assert by_area["Ingeniería"]["mediana_usd"] == 45.00


def test_medianas_reales_desde_roles_json() -> None:
    """Las medianas del build real (no del snapshot de Gemini).

    TELUS sí tiene mediana computable con los datos reales ($45–$160 y
    $9–$10 -> puntos medios 102.5 y 9.5 -> mediana $56.00); el snapshot
    de Gemini la dejaba en null porque no tenía los puntos medios.
    roles.json no tiene campos language/area: esas agrupaciones salen
    vacías y la página lo dice, en vez de inventarlas.
    """
    roles = json.loads((DATA / "roles.json").read_text(encoding="utf-8"))
    platforms = json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))
    rate, updated_at = B.load_mxn_rate(DATA / "rates.json")
    data = B.build_pay_index_data(roles=roles, platforms=platforms, mxn_rate=rate, updated_at=updated_at)

    open_roles = [r for r in roles if r.get("status") == "open"]
    paid_roles = [r for r in open_roles if B.parse_pay_range(r.get("pay"))]
    assert data["meta"]["total_roles_activos"] == len(open_roles)
    assert data["meta"]["roles_con_paga_publicada"] == len(paid_roles)
    assert data["meta"]["roles_sin_paga_publicada"] == len(open_roles) - len(paid_roles)

    by_plat = {row["grupo"]: row for row in data["medianas_por_plataforma"]}
    for name in ("Mercor", "TELUS Digital AI Community", "AnyoneAI", "micro1", "Outlier"):
        stats = B.pay_stats_from_roles(
            [r for r in open_roles if r["platform"] == name])
        assert stats is not None, name
        assert by_plat[name]["mediana_usd"] == round(stats["typical"], 2), name
        assert by_plat[name]["mediana_mxn"] == B.usd_to_mxn(round(stats["typical"], 2), rate), name
    assert by_plat["TELUS Digital AI Community"]["estado"] == "Verificada"
    alignerr_paid = [r for r in paid_roles if r["platform"] == "Alignerr"]
    if not alignerr_paid:
        assert by_plat["Alignerr"]["mediana_usd"] is None
        assert by_plat["Alignerr"]["estado"] == "No publicada"
    assert data["medianas_por_idioma"] == []
    assert data["medianas_por_area"] == []
    paid = [r for r in data["roles"] if r["incluido_en_mediana"]]
    assert len(paid) == len(paid_roles)
    assert all(r["titulo"] and r["paga_texto"] for r in paid)


def test_artifacts_json_csv_llms(tmp_path: Path) -> None:
    rate, updated_at = B.load_mxn_rate(DATA / "rates.json")
    assert rate and updated_at

    roles = [
        *MERCOR_FIXTURE_ROLES,
        {"platform": "Alignerr", "title": "Unpublished Role", "pay": "No publicada"},
    ]
    platforms = [{"name": "Mercor"}, {"name": "Alignerr"}]

    index_data = B.build_pay_index_data(roles=roles, platforms=platforms, mxn_rate=rate, updated_at=updated_at)
    written = B.write_indice_ia_artifacts(tmp_path, index_data)

    assert len(written) == 4
    assert (tmp_path / "indice-ia" / "indice-ia.json").exists()
    assert (tmp_path / "indice-ia" / "indice-ia-roles.csv").exists()
    assert (tmp_path / "indice-ia" / "indice-ia-medianas.csv").exists()
    assert (tmp_path / "llms.txt").exists()

    json_payload = json.loads((tmp_path / "indice-ia" / "indice-ia.json").read_text(encoding="utf-8"))
    assert json_payload["meta"]["licencia"] == "CC BY 4.0"
    assert len(json_payload["roles"]) == 11

    with (tmp_path / "indice-ia" / "indice-ia-roles.csv").open(encoding="utf-8") as fh:
        role_rows = list(csv.DictReader(fh))
    assert len(role_rows) == 10
    assert all(r["licencia"] == "CC BY 4.0" for r in role_rows)

    with (tmp_path / "indice-ia" / "indice-ia-medianas.csv").open(encoding="utf-8") as fh:
        median_rows = list(csv.DictReader(fh))
    mercor_csv = next(r for r in median_rows if r["dimension"] == "plataforma" and r["grupo"] == "Mercor")
    assert mercor_csv["mediana_usd"] == "92.50"
    assert mercor_csv["mediana_mxn"] == f"{B.usd_to_mxn(92.50, rate):.2f}"

    llms_text = B.render_llms_txt(index_data)
    assert "https://trabajaia.com/indice-ia/" in llms_text
    assert "CC BY 4.0" in llms_text
    assert "$92.50 USD/h" in llms_text
    assert str(rate) in llms_text


def test_indice_ia_pagina_en_build_completo(tmp_path):
    """El build completo genera /indice-ia/ con el chrome del sitio."""
    out = tmp_path / "site"
    B.build_site(out)
    html_text = (out / "indice-ia" / "index.html").read_text(encoding="utf-8")
    assert html_text.strip() and html_text.count("<h1") == 1
    assert "Índice de Pagas IA LATAM" in html_text
    roles = json.loads((DATA / "roles.json").read_text(encoding="utf-8"))
    rate, _ = B.load_mxn_rate(DATA / "rates.json")
    mercor = B.pay_stats_from_roles(
        [r for r in roles if r.get("status") == "open" and r["platform"] == "Mercor"])
    assert f"${mercor['typical']:,.2f}" in html_text
    assert f"${B.usd_to_mxn(round(mercor['typical'], 2), rate):,.2f}" in html_text
    telus = B.pay_stats_from_roles(
        [r for r in roles if r.get("status") == "open"
         and r["platform"] == "TELUS Digital AI Community"])
    assert f"${telus['typical']:,.2f}" in html_text
    assert "No publicada" in html_text
    assert "Sin desglose verificable" in html_text
    assert "Mediana estadística de los puntos medios" in html_text
    assert 'href="/indice-ia/"' in html_text
    # Artefactos en el sitio construido.
    assert (out / "indice-ia" / "indice-ia.json").exists()
    assert (out / "llms.txt").exists()
    with (out / "indice-ia" / "indice-ia-roles.csv").open(encoding="utf-8") as fh:
        paid_n = sum(1 for r in roles if r.get("status") == "open"
                     and B.parse_pay_range(r.get("pay")))
        assert len(list(csv.DictReader(fh))) == paid_n
    # Sitemap con prioridad 0.9 y lastmod del tipo de cambio.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/indice-ia/</loc>" in sitemap
    assert "<priority>0.9</priority>" in sitemap
    lastmod = max(r.get("last_verified") or r["first_seen"]
                  for r in roles if r.get("status") == "open")
    assert f"<lastmod>{lastmod}</lastmod>" in sitemap
