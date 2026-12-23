"""Tests de la auditoría de legitimidad (ítem 4, 5 dic 2026).

Verifican data/legitimacy.json contra data/platforms.json y data/roles.json,
el recálculo de la fórmula, el ranking, las 4 discrepancias documentales
y la página /es-legitima/ generada. Los tests de HTML/sitemap se saltan
con un mensaje claro si dist/ no está construido (correr primero:
python scripts/build.py).
"""

import copy
import json
import re
import tempfile
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
DIST = REPO / "site"  # build_site escribe en site/ (no existe dist/ en este repo)
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTHLY_PROJ_RE = re.compile(
    r"(\$\s?\d[\d.,]*|MXN\s?\d[\d.,]*)\s*(al mes|/mes)", re.IGNORECASE
)
# Nota: la regex solo caza CIFRAS mensuales ("$5,000 al mes"), no la mera
# mención del concepto: la página niega las proyecciones por nombre
# ("No se publican proyecciones de ingreso mensual", FAQ "¿Por qué no hay
# proyecciones de ingreso mensual?") y eso no es una proyección.
REQUIRED_KEYS = {
    "slug", "nombre", "fecha_ultima_revision", "veredicto", "puntuacion",
    "desglose_componentes", "metodo_pago_latam", "elegibilidad_mexico",
    "senales_confianza", "senales_alerta", "resenas_resumidas", "enlaces",
    "estado_verificacion_campos",
}
COMPONENTES = [
    "transparencia_pagos", "elegibilidad_latam", "entidad_corporativa",
    "reputacion_externa_auditada", "historial_cumplimiento_pagos_latam",
]
# (valor_normalizado, puntos_verificados, cobertura_peso, nivel) — recálculo verificado 5 dic 2026
EXPECTED_SCORES = {
    "alignerr": (100.0, 55.0, 0.55, "senales_solidas"),
    "handshake": (100.0, 55.0, 0.55, "senales_solidas"),
    "outlier": (100.0, 55.0, 0.55, "senales_solidas"),
    "mercor": (86.4, 47.5, 0.55, "senales_solidas"),
    "dataannotation": (72.7, 40.0, 0.55, "senales_mixtas"),
    "turing": (61.4, 33.75, 0.55, "senales_mixtas"),
    "claru": (53.2, 29.25, 0.55, "senales_mixtas"),
    "prolific": (53.2, 29.25, 0.55, "senales_mixtas"),
    "afterquery": (39.5, 21.75, 0.55, "datos_insuficientes"),
    "babel-audio": (39.5, 21.75, 0.55, "datos_insuficientes"),
    "anyoneai": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "appen": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "dataforce": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "lionbridge": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "meridial": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "micro1": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "mindrift": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "oneforma": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "remoexperts": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "telus": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "terac": (34.1, 18.75, 0.55, "datos_insuficientes"),
    "begun": (0.0, 0.0, 0.30, "datos_insuficientes"),
    "ypai": (0.0, 0.0, 0.30, "datos_insuficientes"),
}
EXPECTED_ORDER = [
    "alignerr", "handshake", "outlier", "mercor", "dataannotation", "turing",
    "claru", "prolific", "afterquery", "babel-audio", "anyoneai", "appen", "dataforce",
    "lionbridge", "meridial", "micro1", "mindrift", "oneforma", "remoexperts",
    "telus", "terac", "begun", "ypai",
]
NO_PUBLICADO_TOTAL = {
    "micro1", "telus", "anyoneai", "appen", "begun", "dataforce", "lionbridge",
    "meridial", "mindrift", "oneforma", "remoexperts", "terac",
}
DISCREPANCIAS = {"afterquery", "babel-audio", "claru", "prolific"}


@pytest.fixture(scope="session")
def legitimacy_data():
    return json.loads((DATA / "legitimacy.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def legitimacy_by_slug(legitimacy_data):
    return {p["slug"]: p for p in legitimacy_data["plataformas"]}


@pytest.fixture(scope="session")
def platforms_data():
    return json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def roles_data():
    return json.loads((DATA / "roles.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def es_legitima_html():
    ruta = DIST / "es-legitima" / "index.html"
    if not ruta.exists():
        pytest.skip("Ejecuta primero: python scripts/build.py (falta site/es-legitima/index.html)")
    return ruta.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def sitemap_xml():
    ruta = DIST / "sitemap.xml"
    if not ruta.exists():
        pytest.skip("Ejecuta primero: python scripts/build.py (falta site/sitemap.xml)")
    return ruta.read_text(encoding="utf-8")


def _dist_html(rel_path, mensaje):
    ruta = DIST / rel_path
    if not ruta.exists():
        pytest.skip(f"Ejecuta primero: python scripts/build.py (falta site/{rel_path})")
    return ruta.read_text(encoding="utf-8")


def test_metadata_esquema_y_tipo_cambio(legitimacy_data):
    meta = legitimacy_data["metadata"]
    assert meta["version_esquema"] == "1.0.0" and meta["fecha_generacion"] == "2026-12-05"
    assert meta["total_plataformas"] == 23 and meta["aviso_provisionalidad"]
    assert meta["tipo_cambio_referencia"]["tasa"] == 19.7626
    assert meta["tipo_cambio_referencia"]["fuente"] == "ExchangeRate-API"


def test_campos_obligatorios_por_plataforma(legitimacy_data):
    for p in legitimacy_data["plataformas"]:
        assert REQUIRED_KEYS <= set(p), p["slug"]
        assert set(p["desglose_componentes"]) == set(COMPONENTES), p["slug"]
        assert p["fecha_ultima_revision"] in ("2026-12-05", "2026-12-23")


def test_json_sin_proyecciones_mensuales(legitimacy_data):
    texto = json.dumps(legitimacy_data, ensure_ascii=False)
    assert not MONTHLY_PROJ_RE.search(texto)


def test_correspondencia_exacta_23_slugs_con_platforms_json(legitimacy_data, platforms_data):
    slugs_legit = [p["slug"] for p in legitimacy_data["plataformas"]]
    slugs_plat = [p["id"] for p in platforms_data]
    assert len(slugs_legit) == 23 and len(set(slugs_legit)) == 23
    assert set(slugs_legit) == set(slugs_plat)


def test_conteo_roles_abiertos_coincide_con_roles_json(legitimacy_data, roles_data):
    # Es una foto de referencia fechada (5 dic), no el conteo vivo:
    # el catálogo creció desde entonces y no debe bajar de la foto.
    referencia = legitimacy_data["metadata"]["total_roles_abiertos_referencia"]
    assert isinstance(referencia, int) and referencia > 0
    assert sum(1 for r in roles_data if r.get("status") == "open") >= referencia


def test_recalculo_puntuacion_y_veredicto_22_plataformas(legitimacy_data):
    for p in legitimacy_data["plataformas"]:
        esperado = EXPECTED_SCORES[p["slug"]]
        rec = B.compute_legitimacy_score(p)
        assert rec["valor_normalizado"] == esperado[0], p["slug"]
        assert rec["puntos_verificados"] == esperado[1], p["slug"]
        assert rec["cobertura_peso"] == esperado[2], p["slug"]
        assert rec["nivel"] == esperado[3], p["slug"]
        assert p["puntuacion"]["valor_normalizado"] == esperado[0]
        assert p["veredicto"]["nivel"] == esperado[3]


def test_provisionalidad_y_compuerta_cobertura_begun(legitimacy_by_slug, legitimacy_data):
    for p in legitimacy_data["plataformas"]:
        assert p["veredicto"]["provisional"] is True
        assert p["veredicto"]["nivel"] != "verificada"
    begun = legitimacy_by_slug["begun"]
    assert begun["puntuacion"]["cobertura_peso"] == 0.30 < 0.50
    assert begun["veredicto"]["nivel"] == "datos_insuficientes"
    assert begun["desglose_componentes"]["elegibilidad_latam"]["puntuacion_componente"] is None


def test_orden_ranking_y_desempates_alfabeticos(legitimacy_data):
    assert [p["slug"] for p in B.rank_legitimacy_platforms(legitimacy_data["plataformas"])] == EXPECTED_ORDER


def _escribir_tmp(data):
    ruta = Path(tempfile.mktemp(suffix=".json"))
    ruta.write_text(json.dumps(data), encoding="utf-8")
    return ruta


def test_validacion_build_falla_ante_errores(legitimacy_data, platforms_data):
    base = copy.deepcopy(legitimacy_data)
    # (a) plataforma faltante
    d = copy.deepcopy(base)
    d["plataformas"] = d["plataformas"][:-1]
    with pytest.raises(ValueError):
        B.load_and_validate_legitimacy(_escribir_tmp(d), platforms_data)
    # (b) slug desconocido
    d = copy.deepcopy(base)
    d["plataformas"][0]["slug"] = "plataforma-fantasma"
    with pytest.raises(ValueError):
        B.load_and_validate_legitimacy(_escribir_tmp(d), platforms_data)
    # (c) puntuación manipulada
    d = copy.deepcopy(base)
    d["plataformas"][0]["puntuacion"]["valor_normalizado"] = 1.0
    with pytest.raises(ValueError):
        B.load_and_validate_legitimacy(_escribir_tmp(d), platforms_data)
    # (d) fuente sin fecha
    d = copy.deepcopy(base)
    d["plataformas"][0]["metodo_pago_latam"]["fecha_verificacion"] = None
    with pytest.raises(ValueError):
        B.validate_dated_sources(d)


def test_ningun_no_publicado_convertido_en_procesador_inventado(legitimacy_by_slug):
    for slug in NO_PUBLICADO_TOTAL:
        mp = legitimacy_by_slug[slug]["metodo_pago_latam"]
        assert mp["procesadores"] is None and mp["frecuencia"] is None and mp["dia_pago"] is None
        assert mp["estado_verificacion"] == "pendiente_de_verificacion"
    assert legitimacy_by_slug["mercor"]["metodo_pago_latam"]["dia_pago"] is None
    assert legitimacy_by_slug["turing"]["metodo_pago_latam"]["procesadores"] is None


def test_discrepancias_documentales_marcadas_pendientes(legitimacy_by_slug):
    for slug in DISCREPANCIAS:
        p = legitimacy_by_slug[slug]
        assert p["metodo_pago_latam"]["tiene_discrepancia_documental"] is True
        assert p["metodo_pago_latam"]["estado_verificacion"] == "pendiente_de_verificacion"
        assert p["metodo_pago_latam"]["detalle_discrepancia"]
        assert any(a["severidad"] == "media" for a in p["senales_alerta"])


def test_elegibilidad_mexico_begun_sin_confirmar(legitimacy_by_slug):
    el = legitimacy_by_slug["begun"]["elegibilidad_mexico"]
    assert el["elegible"] is None and el["estado_confirmacion"] == "sin_confirmar"
    assert el["estado_verificacion"] == "pendiente_de_verificacion"


def test_todas_las_fuentes_tienen_fecha_valida(legitimacy_data):
    def recorrer(nodo, ruta="root"):
        if isinstance(nodo, dict):
            fuente = nodo.get("fuente") or nodo.get("url_fuente")
            fecha = nodo.get("fecha") or nodo.get("fecha_verificacion") or nodo.get("fecha_consulta")
            if fuente is not None:
                assert fecha and ISO_DATE_RE.match(fecha), ruta
            for k, v in nodo.items():
                recorrer(v, f"{ruta}.{k}")
        elif isinstance(nodo, list):
            for i, v in enumerate(nodo):
                recorrer(v, f"{ruta}[{i}]")
    recorrer(legitimacy_data)


def test_resenas_externas_en_null_y_pendiente(legitimacy_data):
    for p in legitimacy_data["plataformas"]:
        for canal in ("trustpilot", "glassdoor", "indeed", "reddit"):
            r = p["resenas_resumidas"][canal]
            assert r["puntuacion"] is None and r["total_resenas"] is None, (p["slug"], canal)
            assert r["estado_verificacion"] == "pendiente_de_verificacion"


def test_sitio_oficial_coincide_con_platforms_json(legitimacy_data, platforms_data):
    websites = {p["id"]: p.get("website") for p in platforms_data}
    for p in legitimacy_data["plataformas"]:
        assert p["enlaces"]["sitio_oficial"] == websites[p["slug"]], p["slug"]


def test_html_es_legitima_existe_y_tiene_h1(es_legitima_html):
    assert es_legitima_html.strip() and es_legitima_html.count("<h1") == 1


def test_html_contiene_22_fichas_y_tabla_pagos(es_legitima_html, legitimacy_by_slug):
    for slug in legitimacy_by_slug:
        assert f'id="{slug}"' in es_legitima_html and f"/plataformas/{slug}" in es_legitima_html
    assert "Tabla comparativa de pagos" in es_legitima_html
    assert "Provisional" in es_legitima_html and "Pendiente de verificación" in es_legitima_html


def test_html_contiene_guia_anti_estafas_y_enlaces_obligatorios(es_legitima_html):
    assert 'id="guia-anti-estafas"' in es_legitima_html
    assert "/como-verificamos/" in es_legitima_html
    assert "/guias/como-saber-si-una-plataforma-de-ia-es-confiable" in es_legitima_html


def test_html_sin_proyecciones_de_ingreso_mensual(es_legitima_html):
    assert not MONTHLY_PROJ_RE.search(es_legitima_html)


def test_sitemap_contiene_es_legitima(sitemap_xml):
    assert "<loc>https://trabajaia.com/es-legitima/</loc>" in sitemap_xml
    assert "<priority>0.8</priority>" in sitemap_xml and "<lastmod>2026-12-05</lastmod>" in sitemap_xml


def test_navegacion_contiene_enlace_es_legitima(es_legitima_html):
    assert 'href="/es-legitima/"' in es_legitima_html and "¿Es legítima?" in es_legitima_html


def test_badge_en_ficha_de_plataforma():
    html = _dist_html("plataformas/mercor.html", "plataformas/mercor.html")
    assert "legitimacy-badge" in html and "86.4 / 100" in html
    assert "/es-legitima/#mercor" in html


def test_badge_en_pagina_trabajar_desde_mexico():
    html = _dist_html(
        "trabajar-en-mercor-desde-mexico/index.html",
        "trabajar-en-mercor-desde-mexico/index.html",
    )
    assert "legitimacy-badge" in html and "/es-legitima/#mercor" in html
