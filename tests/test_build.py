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


def test_parse_pay_range_rangos_y_simples():
    assert B.parse_pay_range("$85–110/hora") == (85.0, 110.0)
    assert B.parse_pay_range("$85-110/hora") == (85.0, 110.0)
    assert B.parse_pay_range("$9–$10/hora") == (9.0, 10.0)
    assert B.parse_pay_range("$35/hora") == (35.0, 35.0)
    assert B.parse_pay_range("$120/hora") == (120.0, 120.0)
    assert B.parse_pay_range("$40–150 USD/hora") == (40.0, 150.0)
    assert B.parse_pay_range("$6–8 USD/hora (roles sencillos)") == (6.0, 8.0)


def test_parse_pay_range_hasta_solo_conoce_el_tope():
    assert B.parse_pay_range("Hasta $40 USD/hora") == (None, 40.0)
    assert B.parse_pay_range("Hasta $25 USD/hora") == (None, 25.0)


def test_parse_pay_range_no_por_hora_devuelve_none():
    assert B.parse_pay_range(None) is None
    assert B.parse_pay_range("$54/tarea (SME)") is None
    assert B.parse_pay_range("Varía por rol") is None
    assert B.parse_pay_range("Varía por proyecto") is None
    assert B.parse_pay_range("No publicada (varía por proyecto)") is None
    assert B.parse_pay_range("Por proyecto (verificar cada uno)") is None


def test_parse_pay_range_multiples_segmentos_solo_cuenta_los_por_hora():
    # Mindrift: voz hasta $20, especialistas hasta $110.
    assert B.parse_pay_range("Hasta $20 USD/hora (voz); especialistas hasta $110 USD/hora") == (20.0, 110.0)
    # Terac: $40/hora por anotación; el $1,400 es por problema, no por hora.
    assert B.parse_pay_range("$40 USD/hora (anotación); $1,400 por problema aceptado (finanzas)") == (40.0, 40.0)
    assert B.parse_pay_range("Mediana ~$10 USD/hora") == (10.0, 10.0)


def test_validate_roles_rechaza_paga_por_hora_no_parseable():
    roles = load("roles.json")
    bad = copy.deepcopy(roles)
    bad[0]["pay"] = "$mucho/hora"
    errors = B.validate_roles(bad, {p["id"] for p in load("platforms.json")})
    assert any("parseable" in e for e in errors)


def test_validate_platforms_rechaza_pay_range_por_hora_no_parseable():
    platforms = load("platforms.json")
    bad = copy.deepcopy(platforms)
    bad[0]["pay_range"] = "$mucho/hora"
    errors, _ = B.validate_platforms(bad)
    assert any("parseable" in e for e in errors)


def test_validate_roles_acepta_paga_por_tarea_sin_convertir():
    roles = load("roles.json")
    bad = copy.deepcopy(roles)
    bad[0]["pay"] = "$54/tarea"
    errors = B.validate_roles(bad, {p["id"] for p in load("platforms.json")})
    assert not any("parseable" in e for e in errors)


# --- Calculadora de sueldo (/calculadora/) ---


def _platforms_by_id():
    return {p["id"]: p for p in load("platforms.json")}


def test_calculator_role_rows_doce_con_paga_y_dos_sin_paga():
    roles = load("roles.json")
    paid_html, unpaid_html = B.build_calculator_role_rows(roles, _platforms_by_id())
    assert paid_html.count("<tr>") == 12
    assert unpaid_html.count("<li>") == 2
    assert "Spanish Language Evaluator" in unpaid_html
    assert "AI Training Contributor" in unpaid_html
    # Sin paga no hay ninguna cifra mensual.
    assert "USD/mes" not in unpaid_html


def test_calculator_role_rows_mensual_coincide_con_compute_monthly_potential():
    roles = load("roles.json")
    paid_html, _ = B.build_calculator_role_rows(roles, _platforms_by_id())
    # Tope $120/hora a 40 h/semana: 120 * 40 * 4.33 = 20,784.
    assert "$20,784 USD/mes" in paid_html
    # Tope $6/hora a 10 h/semana: 6 * 10 * 4.33 = 260.
    assert "$260 USD/mes" in paid_html
    # Ordenados por tope descendente: el primer rol es de tope $120.
    first_row = paid_html.split("<tr>")[1]
    assert "$120/hora" in first_row or "$80–120/hora" in first_row


def test_calculator_role_rows_aplicar_usa_referido_del_rol():
    roles = load("roles.json")
    paid_html, _ = B.build_calculator_role_rows(roles, _platforms_by_id())
    # El rol de micro1 tiene referral_url propio: el botón Aplicar lo usa.
    assert "jobs.micro1.ai/post/909317e2-a084-453a-8e79-9670d891b1cd?referralCode=" in paid_html


def test_calculator_role_rows_paga_por_tarea_no_se_convierte():
    roles = load("roles.json")
    task_role = copy.deepcopy(roles[0])
    task_role.update({"id": "sme-task-creator-dataforce", "title": "SME Task Creator",
                      "platform": "DataForce", "platform_id": "dataforce",
                      "pay": "$54/tarea", "pay_note": None, "difficulty": "media"})
    paid_html, unpaid_html = B.build_calculator_role_rows([task_role], _platforms_by_id())
    assert paid_html == ""
    assert "SME Task Creator" in unpaid_html
    assert "USD/mes" not in unpaid_html


def test_calculator_platform_rows_diecinueve_con_rango_y_cinco_sin_rango():
    platforms = load("platforms.json")
    ranged_html, other_html = B.build_calculator_platform_rows(platforms)
    assert ranged_html.count("<tr>") == 19
    assert other_html.count("<li>") == 5
    # DataForce paga por tarea: va aparte con su texto original, sin convertir.
    assert "DataForce" in other_html
    assert "$54/tarea" in other_html
    # Ordenadas por tope descendente: Mercor ($150) va primera.
    assert ranged_html.split("<tr>")[1].startswith("<td><a href=\"/plataformas/mercor\">Mercor</a></td>")


def test_build_site_genera_calculadora(tmp_path):
    B.build_site(tmp_path)
    calc = (tmp_path / "calculadora" / "index.html").read_text(encoding="utf-8")
    assert "Calculadora de sueldo" in calc
    # Aviso visible, junto al resultado.
    assert "Estimado, no garantizado." in calc
    # 19 opciones de moneda: USD + las 18 de rates.json.
    assert calc.count("<option value=") == 19
    # Resultado por defecto (30 USD/hora, 20 h/semana) precalculado en el build.
    assert "$2,598 USD/mes" in calc
    # Las filas enlazan al rol en /empleos/ y a aplicar.
    assert "/empleos/#rol-spanish-bilingual-expert-mexico-micro1" in calc
    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/calculadora/</loc>" in sitemap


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


def _faq_json(faq_pay="Las tarifas publicadas van de $35 USD a $120 USD por hora."):
    out = B.build_faq_jsonld(faq_pay)
    assert out.startswith('<script type="application/ld+json">')
    assert out.endswith("</script>")
    inner = out[len('<script type="application/ld+json">') : -len("</script>")]
    return json.loads(inner)


def test_build_faq_jsonld_cinco_preguntas():
    data = _faq_json()
    assert data["@type"] == "FAQPage"
    assert len(data["mainEntity"]) == 5
    questions = [item["name"] for item in data["mainEntity"]]
    assert questions[0] == "¿Qué son los trabajos de entrenamiento de IA?"
    assert questions[1] == "¿Cuánto pagan?"
    assert questions[4] == "¿Cómo aplico?"
    for item in data["mainEntity"]:
        assert item["@type"] == "Question"
        assert item["acceptedAnswer"]["@type"] == "Answer"
        assert item["acceptedAnswer"]["text"]


def test_build_faq_jsonld_respuesta_de_paga_usa_faq_pay():
    data = _faq_json("Las tarifas publicadas van de $35 USD a $120 USD por hora.")
    pay_answer = data["mainEntity"][1]["acceptedAnswer"]["text"]
    assert pay_answer.startswith("Las tarifas publicadas van de $35 USD a $120 USD por hora.")
    assert "El máximo publicado no garantiza ingresos." in pay_answer


def test_build_faq_jsonld_no_cierra_el_script():
    # Ningún texto puede romper el bloque <script> con un "</script>".
    out = B.build_faq_jsonld("paga con </script> inyectado")
    assert out.count("</script>") == 1
    assert out.endswith("</script>")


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


# --- Link de referido por rol (referral_url en roles.json) ---

ROLE_CARD_TPL = (REPO / "src/templates/partials/role_card.html").read_text(encoding="utf-8")


def _card_role(**overrides):
    role = {
        "id": "spanish-bilingual-expert-mexico-micro1",
        "title": "Spanish Bilingual Expert (Mexico)",
        "platform": "micro1",
        "platform_id": "micro1",
        "type": "Evaluación en español",
        "location": "Remoto",
        "summary": "Rol de prueba",
        "difficulty": "sencilla",
        "pay": "$16–45/hora",
        "pay_note": None,
        "hours_per_week": 20,
        "published": "2026-12-01",
        "closes": None,
        "first_seen": "2026-12-01",
        "url": "https://example.com/jobs/spanish",
    }
    role.update(overrides)
    return role


def _card_platform(**overrides):
    platform = {
        "id": "micro1",
        "name": "micro1",
        "website": "https://www.micro1.com",
        "apply_url": "https://www.micro1.com",
        "referral_url": "https://refer.micro1.ai/referral/jobs?referralCode=general",
        "pay_range": "$16–45/hora",
        "mexico_eligible": True,
        "focus": "Experto en español (México)",
        "notes": None,
        "status": "active",
    }
    platform.update(overrides)
    return platform


def test_role_apply_url_preferencia_rol_sobre_plataforma():
    role = _card_role(referral_url="https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc")
    assert B.role_apply_url(role, _card_platform()) == (
        "https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc"
    )


def test_role_apply_url_sin_referral_del_rol_usa_referral_de_plataforma():
    assert B.role_apply_url(_card_role(), _card_platform()) == (
        "https://refer.micro1.ai/referral/jobs?referralCode=general"
    )


def test_role_apply_url_sin_referrales_usa_url_del_rol():
    assert B.role_apply_url(_card_role(), _card_platform(referral_url=None)) == (
        "https://example.com/jobs/spanish"
    )


def test_role_apply_url_sin_url_del_rol_usa_apply_de_plataforma():
    role = _card_role(url=None)
    assert B.role_apply_url(role, _card_platform(referral_url=None)) == "https://www.micro1.com"


def test_role_apply_url_sin_plataforma_usa_url_del_rol():
    assert B.role_apply_url(_card_role()) == "https://example.com/jobs/spanish"


def test_render_role_card_usa_referral_del_rol():
    role = _card_role(referral_url="https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc")
    html_out = B.render_role_card(ROLE_CARD_TPL, role, _card_platform())
    assert (
        'class="btn btn--primary" href="https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc"'
        in html_out
    )


def test_render_role_card_sin_referral_del_rol_usa_referral_de_plataforma():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert (
        'class="btn btn--primary" href="https://refer.micro1.ai/referral/jobs?referralCode=general"'
        in html_out
    )


def test_render_role_card_sin_referrales_usa_url_del_rol():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform(referral_url=None))
    assert 'class="btn btn--primary" href="https://example.com/jobs/spanish"' in html_out


def test_jsonschema_acepta_referral_url_en_rol_y_rechaza_no_https():
    roles = load("roles.json")
    ok = copy.deepcopy(roles)
    ok[0]["referral_url"] = "https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc"
    assert B.validate_jsonschema(ok, REPO / "data/schemas/roles.schema.json", "roles.json") == []

    bad = copy.deepcopy(roles)
    bad[0]["referral_url"] = "http://no-seguro.com/x"
    errors = B.validate_jsonschema(bad, REPO / "data/schemas/roles.schema.json", "roles.json")
    assert any("referral_url" in e for e in errors)


def test_validate_roles_rechaza_referral_url_mala_y_acepta_buena():
    platforms = load("platforms.json")
    roles = load("roles.json")
    _, platform_ids = B.validate_platforms(platforms)

    bad = copy.deepcopy(roles)
    bad[0]["referral_url"] = "http://no-seguro.com/x"
    assert any("referral_url" in e for e in B.validate_roles(bad, platform_ids))

    ok = copy.deepcopy(roles)
    ok[0]["referral_url"] = "https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc"
    assert B.validate_roles(ok, platform_ids) == []
