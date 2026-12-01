"""Tests de scripts/build.py: funciones puras y validación de los datos reales."""

import copy
import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


# --- Funciones puras ---


def test_parse_pay_top_range_y_simple():
    assert B.parse_pay_top("$85–110/hora") == 110.0
    assert B.parse_pay_top("$35/hora") == 35.0
    assert B.parse_pay_top("$120/hora") == 120.0


def test_parse_pay_top_sin_paga_por_hora():
    assert B.parse_pay_top(None) is None
    assert B.parse_pay_top("No publicada") is None
    assert B.parse_pay_top("$54/task") is None


def test_format_currency():
    assert B.format_currency(11908) == "$11,908"
    assert B.format_currency(110.5) == "$110.50"
    assert B.format_currency(0) == "$0"


def test_compute_monthly_potential_caso_real():
    # $110/hora x 25 h/semana = $11,908 USD/mes (el caso verificado en vivo).
    assert B.compute_monthly_potential(110, 25) == 11908
    assert B.compute_monthly_potential(35, 40) == 6062


def test_compute_monthly_potential_sin_datos():
    assert B.compute_monthly_potential(35, None) is None
    assert B.compute_monthly_potential(None, 25) is None


def test_slugify():
    assert B.slugify("Evaluación en español") == "evaluacion-en-espanol"
    assert B.slugify("Mercor") == "mercor"
    assert B.slugify("") == "otros"


def test_is_valid_date():
    assert B.is_valid_date("2026-12-01") is True
    assert B.is_valid_date("2026-13-01") is False
    assert B.is_valid_date("01/12/2026") is False
    assert B.is_valid_date(None) is False


def test_is_https_url():
    assert B.is_https_url("https://trabajaia.com") is True
    assert B.is_https_url("http://trabajaia.com") is False
    assert B.is_https_url("https://exa mple.com") is False
    assert B.is_https_url(None) is False


def test_get_initials():
    assert B.get_initials("Rise Data Labs") == "RD"
    assert B.get_initials("Mercor") == "ME"
    assert B.get_initials("") == "IA"


def test_render_template_escapa_y_raw():
    out = B.render_template("Hola {{name}}, {{{html}}}", {"name": "<b>x</b>", "html": "<b>x</b>"})
    assert out == "Hola &lt;b&gt;x&lt;/b&gt;, <b>x</b>"


def test_render_template_clave_faltante_falla():
    with pytest.raises(KeyError):
        B.render_template("Hola {{name}}", {})


def test_format_date_es():
    assert B.format_date_es("2026-12-01") == "1 de diciembre de 2026"


def _ld_json(role):
    out = B.build_job_posting_jsonld(role)
    assert out.startswith('<script type="application/ld+json">')
    assert out.endswith("</script>")
    inner = out[len('<script type="application/ld+json">') : -len("</script>")]
    return json.loads(inner)


def _ld_role(**overrides):
    role = {
        "title": "Spanish Linguistic Expert",
        "summary": "Rol de prueba",
        "url": "https://example.com/jobs/1",
        "pay": "$40/hora",
        "platform": "Mercor",
        "first_seen": "2026-12-01",
    }
    role.update(overrides)
    return role


def test_build_job_posting_jsonld_paga_simple_lleva_base_salary():
    data = _ld_json(_ld_role())
    assert data["@type"] == "JobPosting"
    assert data["baseSalary"]["value"]["value"] == 40.0
    assert data["baseSalary"]["value"]["unitText"] == "HOUR"
    assert data["baseSalary"]["currency"] == "USD"


def test_build_job_posting_jsonld_rango_no_lleva_base_salary():
    # Solo las pagas de un solo valor llevan baseSalary; un rango no.
    data = _ld_json(_ld_role(pay="$85–110/hora"))
    assert data["@type"] == "JobPosting"
    assert "baseSalary" not in data


def test_build_job_posting_jsonld_sin_paga_no_genera_bloque():
    assert B.build_job_posting_jsonld(_ld_role(pay=None)) == ""


# --- Validación de los datos reales (el build --check en forma de test) ---


def test_datos_reales_pasan_validacion():
    site = load("site.json")
    platforms = load("platforms.json")
    roles = load("roles.json")
    rates = load("rates.json")
    assert B.validate_site(site) == []
    assert B.validate_rates(rates) == []
    platform_errors, platform_ids = B.validate_platforms(platforms)
    assert platform_errors == []
    assert B.validate_roles(roles, platform_ids) == []


def test_build_site_check_only_con_datos_reales(tmp_path):
    B.build_site(tmp_path, check_only=True)


# --- Validación JSON Schema (data/schemas/) ---


def test_jsonschema_datos_reales_pasan():
    assert B.validate_jsonschema(load("roles.json"), REPO / "data/schemas/roles.schema.json", "roles.json") == []
    assert B.validate_jsonschema(load("platforms.json"), REPO / "data/schemas/platforms.schema.json", "platforms.json") == []


def test_jsonschema_rechaza_rol_sin_titulo_y_dificultad_mala():
    roles = load("roles.json")
    bad = copy.deepcopy(roles)
    del bad[0]["title"]
    errors = B.validate_jsonschema(bad, REPO / "data/schemas/roles.schema.json", "roles.json")
    assert any("title" in e for e in errors)

    bad = copy.deepcopy(roles)
    bad[0]["difficulty"] = "facil"
    errors = B.validate_jsonschema(bad, REPO / "data/schemas/roles.schema.json", "roles.json")
    assert any("difficulty" in e for e in errors)

    bad = copy.deepcopy(roles)
    bad[0]["url"] = "http://no-seguro.com/x"
    errors = B.validate_jsonschema(bad, REPO / "data/schemas/roles.schema.json", "roles.json")
    assert any("url" in e for e in errors)


def test_jsonschema_rechaza_plataforma_sin_referral_url_y_campo_extra():
    platforms = load("platforms.json")
    bad = copy.deepcopy(platforms)
    del bad[0]["referral_url"]
    errors = B.validate_jsonschema(bad, REPO / "data/schemas/platforms.schema.json", "platforms.json")
    assert any("referral_url" in e for e in errors)

    bad = copy.deepcopy(platforms)
    bad[0]["campo_que_no_existe"] = "x"
    errors = B.validate_jsonschema(bad, REPO / "data/schemas/platforms.schema.json", "platforms.json")
    assert errors, "additionalProperties: false debe rechazar campos extra"


# --- Casos de error de los validadores ---


def test_validate_rates_rechaza_base_distinta_y_tasas_malas():
    rates = load("rates.json")
    bad = copy.deepcopy(rates)
    bad["base"] = "MXN"
    assert any("base" in e for e in B.validate_rates(bad))

    bad = copy.deepcopy(rates)
    del bad["rates"]["MXN"]
    assert any("MXN" in e for e in B.validate_rates(bad))

    bad = copy.deepcopy(rates)
    bad["rates"]["MXN"] = -1
    assert any("MXN" in e for e in B.validate_rates(bad))


def test_validate_site_rechaza_dominio_con_protocolo_y_campos_vacios():
    site = load("site.json")
    bad = copy.deepcopy(site)
    bad["domain"] = "https://trabajaia.com"
    assert any("domain" in e for e in B.validate_site(bad))

    bad = copy.deepcopy(site)
    bad["h1"] = "   "
    assert any("h1" in e for e in B.validate_site(bad))


def test_validate_platforms_rechaza_duplicados_y_campos_malos():
    platforms = load("platforms.json")
    bad = copy.deepcopy(platforms)
    bad.append(copy.deepcopy(bad[0]))
    errors, _ = B.validate_platforms(bad)
    assert any("duplicado" in e for e in errors)

    bad = copy.deepcopy(platforms)
    bad[0]["referral_url"] = "http://no-seguro.com/x"
    errors, _ = B.validate_platforms(bad)
    assert any("referral_url" in e for e in errors)

    bad = copy.deepcopy(platforms)
    bad[0]["mexico_eligible"] = "yes"
    errors, _ = B.validate_platforms(bad)
    assert any("mexico_eligible" in e for e in errors)


def test_validate_roles_rechaza_plataforma_inexistente_y_dificultad_mala():
    platforms = load("platforms.json")
    roles = load("roles.json")
    _, platform_ids = B.validate_platforms(platforms)

    bad = copy.deepcopy(roles)
    bad[0]["platform_id"] = "plataforma-que-no-existe"
    assert any("no existe" in e for e in B.validate_roles(bad, platform_ids))

    bad = copy.deepcopy(roles)
    bad[0]["difficulty"] = "facil"
    assert any("difficulty" in e for e in B.validate_roles(bad, platform_ids))

    bad = copy.deepcopy(roles)
    bad[0]["id"] = bad[1]["id"]
    assert any("duplicado" in e for e in B.validate_roles(bad, platform_ids))
