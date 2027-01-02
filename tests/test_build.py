"""Tests de scripts/build.py: funciones puras y validación de los datos reales."""

import copy
from html import escape
import json
import re
from datetime import date as _date
from datetime import timedelta as _timedelta
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def open_roles():
    """Roles publicados hoy, derivados de los datos (nunca un número fijo:
    el catálogo crece y los conteos escritos a mano envejecen solos)."""
    active = {p["id"] for p in load("platforms.json")
              if p["status"] == "active" and p.get("mexico_eligible") is not False}
    return [r for r in load("roles.json")
            if r["status"] == "open" and r["platform_id"] in active
            and (r["mexico_eligible"]
                 or str(r.get("location", "")).startswith("Remoto · "))]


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


def test_pay_stats_from_roles_mediana_rango_y_n():
    # La típica es la mediana de los puntos medios: ($30–60 -> 45),
    # ($40 -> 40), ($85–110 -> 97.5) => mediana 45.
    roles = [
        {"pay": "$30–60/hora"},
        {"pay": "$40/hora"},
        {"pay": "$85–110/hora"},
    ]
    stats = B.pay_stats_from_roles(roles)
    assert stats == {"n": 3, "typical": 45.0, "low": 30.0, "top": 110.0}


def test_pay_stats_from_roles_un_solo_rol():
    stats = B.pay_stats_from_roles([{"pay": "$10–$20/hora"}])
    assert stats == {"n": 1, "typical": 15.0, "low": 10.0, "top": 20.0}


def test_pay_stats_from_roles_hasta_usa_el_tope_como_punto():
    stats = B.pay_stats_from_roles([{"pay": "Hasta $40 USD/hora"}])
    assert stats == {"n": 1, "typical": 40.0, "low": 40.0, "top": 40.0}


def test_pay_stats_from_roles_sin_paga_por_hora_devuelve_none():
    assert B.pay_stats_from_roles([]) is None
    assert B.pay_stats_from_roles([{"pay": "$54/tarea (SME)"}]) is None
    assert B.pay_stats_from_roles([{"pay": "Varía por rol"}]) is None
    assert B.pay_stats_from_roles([{"pay": None}]) is None
    # Un rol sin paga no contamina a los que sí la tienen.
    stats = B.pay_stats_from_roles([{"pay": "$54/tarea"}, {"pay": "$20/hora"}])
    assert stats == {"n": 1, "typical": 20.0, "low": 20.0, "top": 20.0}


def test_pay_stats_html_con_stats_es_y_muestra_pequena():
    html = B.pay_stats_html({"n": 1, "typical": 45.0, "low": 30.0, "top": 60.0}, "es", heading=True)
    assert "Estadísticas de paga" in html
    assert "Paga típica (mediana)" in html
    assert "$45 USD/hora" in html
    assert "$30–$60 USD/hora" in html
    assert "Paga declarada en los roles listados" in html
    assert "Muestra pequeña: solo 1 tarifa publicada" in html


def test_pay_stats_html_con_stats_sin_aviso_cuando_muestra_suficiente():
    html = B.pay_stats_html({"n": 5, "typical": 30.0, "low": 8.0, "top": 40.0}, "es", heading=False)
    assert "Paga típica (mediana)" in html
    assert "$30 USD/hora" in html
    assert "Muestra pequeña" not in html
    # Sin encabezado no hay sección con título.
    assert "<h2" not in html


def test_pay_stats_html_sin_stats_no_inventa_cifras():
    html = B.pay_stats_html(None, "es", heading=True)
    assert "Todavía no hay tarifas publicadas" in html
    assert "Paga típica (mediana)" not in html
    assert "$" not in html
    html_en = B.pay_stats_html(None, "en", heading=True)
    assert "No rates have been posted" in html_en
    assert "Typical pay (median)" not in html_en


def test_pay_stats_html_en():
    html = B.pay_stats_html({"n": 7, "typical": 80.0, "low": 35.0, "top": 120.0}, "en", heading=True)
    assert "Pay statistics" in html
    assert "Typical pay (median)" in html
    assert "$80 USD/hr" in html
    assert "$35–$120 USD/hr" in html
    assert "Pay posted in the listed roles" in html
    assert "Small sample" not in html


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


def test_calculator_role_rows_dieciseis_con_paga_y_uno_sin_paga():
    roles = load("roles.json")
    paid_html, unpaid_html = B.build_calculator_role_rows(roles, _platforms_by_id())
    open_roles = [r for r in roles if r["status"] == "open"]
    paid = [r for r in open_roles if B.parse_pay_top(r.get("pay")) is not None]
    unpaid = [r for r in open_roles if B.parse_pay_top(r.get("pay")) is None]
    assert paid_html.count("<tr>") == len(paid)
    assert unpaid_html.count("<li>") == len(unpaid)
    for r in unpaid:
        assert r["title"] in unpaid_html
    # Sin paga no hay ninguna cifra mensual.
    assert "USD/mes" not in unpaid_html


def test_calculator_role_rows_mensual_coincide_con_compute_monthly_potential():
    roles = load("roles.json")
    paid_html, _ = B.build_calculator_role_rows(roles, _platforms_by_id())
    comparable = [r for r in roles if r["status"] == "open"
                  and r.get("first_week_sprint_pay_usd") is None]
    tops = sorted({B.parse_pay_top(r.get("pay")) for r in comparable} - {None}, reverse=True)
    for top in (tops[0], tops[-1]):
        monthly = B.compute_monthly_potential(top, 40)
        assert f"${monthly:,.0f} USD/mes" in paid_html
    first_monthly_row = next(row for row in paid_html.split("<tr>") if "USD/mes" in row)
    assert f"${tops[0]:g}/hora" in first_monthly_row


def test_calculator_role_rows_aplicar_usa_referido_del_rol():
    roles = load("roles.json")
    paid_html, _ = B.build_calculator_role_rows(roles, _platforms_by_id())
    # Un rol abierto con referral_url propio: el botón Aplicar lo usa
    # (el de micro1 cerro el 31 dic 2026; no fijar un rol concreto).
    con_referido = [r for r in roles if r["status"] == "open"
                    and r.get("referral_url") and B.parse_pay_top(r.get("pay"))]
    assert con_referido
    assert any(r["referral_url"].split("?")[0] in paid_html
               for r in con_referido)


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


def test_calculator_platform_rows_dieciocho_con_rango_y_cuatro_sin_rango():
    platforms = load("platforms.json")
    ranged_html, other_html = B.build_calculator_platform_rows(platforms)
    assert ranged_html.count("<tr>") == 19
    assert other_html.count("<li>") == 4
    # DataForce paga por tarea: va aparte con su texto original, sin convertir.
    assert "DataForce" in other_html
    assert "$54/tarea" in other_html
    # Babel Audio paga por hora de audio, no por hora trabajada: también va aparte.
    assert "Babel Audio" in other_html
    # Ordenadas por tope descendente: Mercor ($150) va primera.
    assert ranged_html.split("<tr>")[1].startswith("<td><a href=\"/plataformas/mercor\">Mercor</a></td>")


def test_build_site_genera_calculadora(tmp_path):
    B.build_site(tmp_path)
    calc = (tmp_path / "calculadora" / "index.html").read_text(encoding="utf-8")
    assert "Calculadora de sueldo" in calc
    # Aviso visible, junto al resultado.
    assert "Estimado, no garantizado." in calc
    # 19 opciones de moneda: USD + las 18 de rates.json (solo el select de
    # moneda; el bloque bruto vs neto tiene sus propios selects).
    currency_select = re.search(
        r'<select id="calc-currency">(.*?)</select>', calc, re.S
    )
    assert currency_select is not None
    assert currency_select.group(1).count("<option value=") == 19
    # Resultado por defecto (30 USD/hora, 20 h/semana) precalculado en el build.
    assert "$2,598 USD/mes" in calc
    # Las filas enlazan a la página de detalle del rol y a aplicar.
    # Ancla dinamica: el rol micro1 cerro 31 dic 2026; basta una fila
    # real enlazando a su ficha (no un id que expira).
    assert re.search(r'href="/empleos/[a-z0-9-]+/"', calc)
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
        "id": "spanish-linguistic-expert-mercor",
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


def test_build_job_posting_jsonld_rango_lleva_min_y_max():
    # Loop nocturno 14 dic: el rango publicado va completo a Google for
    # Jobs como minValue/maxValue, sin inventar un valor único.
    data = _ld_json(_ld_role(pay="$85–110/hora"))
    assert data["@type"] == "JobPosting"
    value = data["baseSalary"]["value"]
    assert value["minValue"] == 85.0
    assert value["maxValue"] == 110.0
    assert "value" not in value
    assert data["directApply"] is False
    # Sin documentación de tipo de empleo, el campo se omite.
    assert "employmentType" not in data
    assert "validThrough" in data


def test_build_job_posting_jsonld_hasta_solo_max_y_terac_contractor():
    data = _ld_json(_ld_role(pay="Hasta $40 USD/hora", platform_id="terac", platform="Terac"))
    value = data["baseSalary"]["value"]
    assert value["maxValue"] == 40.0
    assert "minValue" not in value and "value" not in value
    # Terac documenta contratista independiente en platforms.json.
    assert data["employmentType"] == "CONTRACTOR"


def test_build_job_posting_jsonld_sin_paga_no_genera_bloque():
    assert B.build_job_posting_jsonld(_ld_role(pay=None)) == ""


def test_build_role_meta_description_larga_con_paga_y_dificultad():
    # SEO 2 dic 2026: antes era solo el summary (62–140 caracteres; los
    # de Mercor, 62–74, quedaban cortos para Google). Ahora suma paga,
    # dificultad y elegibilidad, con tope de 160 caracteres.
    roles = load("roles.json")
    for role in roles:
        for lang in ("es", "en"):
            desc = B.build_role_meta_description(role, lang)
            summary = role["summary"] if lang == "es" else (
                role.get("summary_en") or role["summary"])
            if role.get("first_week_sprint_pay_usd") is not None:
                assert B.role_pay_label(role, lang) in desc
                assert B.role_schedule_label(role, lang) in desc
                assert len(desc) <= 160
                continue
            if "…" in desc:
                assert summary.startswith(desc.split("…", 1)[0]), role["id"]
            else:
                assert desc.startswith(summary), role["id"]
            assert len(desc) <= 160, f"{role['id']} {lang}: {len(desc)}"
            pay = B.pay_to_en(role["pay"]) if lang == "en" else role["pay"]
            # Sin paga publicada (AI Trainer Specialist, Alignerr, 4 dic):
            # el builder omite la frase de paga; no hay nada que exigir.
            if pay:
                assert pay in desc, role["id"]


def test_build_role_meta_description_conserva_paga_con_resumen_largo():
    summary = "Trabajo remoto de revisión y evaluación de respuestas generadas por inteligencia artificial. " * 2
    role = _ld_role(summary=summary.strip(), pay="$17–25 USD/hora")

    desc = B.build_role_meta_description(role)
    prefix, pay = desc.split("… ")
    assert summary.startswith(f"{prefix} ")
    assert pay == "Paga $17–25 USD/hora."
    assert len(desc) <= 160


def test_build_role_page_title_ctr_con_paga_y_elegibilidad():
    # Rutina CTR 20 dic 2026: la paga publicada decide el clic y va en
    # el título; «desde México» solo si consta mexico_eligible; sin
    # paga no se inventa ninguna.
    for role in load("roles.json"):
        for lang in ("es", "en"):
            title = B.build_role_page_title(role, "TrabajaIA", lang)
            assert title.endswith("| TrabajaIA"), role["id"]
            pay = B.role_pay_label(role, lang)
            if pay:
                assert f"({pay})" in title, (role["id"], title)
            mx = "remote from Mexico" if lang == "en" else "remoto desde México"
            if not role.get("mexico_eligible"):
                assert mx not in title, (role["id"], title)
                # Variantes por país: título único con el país declarado.
                loc = str(role.get("location") or "")
                if "·" in loc:
                    assert loc.split("·", 1)[1].strip() in title, (role["id"], title)
    titles = [B.build_role_page_title(r, "TrabajaIA") for r in load("roles.json")]
    assert len(titles) == len(set(titles)), "títulos de ficha duplicados"


def test_build_platform_meta_description_larga_con_roles_y_elegibilidad():
    # SEO 2 dic 2026: antes era solo "{nombre}: {pay_range}. {focus}."
    # (79 caracteres en Mercor). Ahora suma roles abiertos y elegibilidad.
    platforms = load("platforms.json")
    roles = load("roles.json")
    counts = {}
    for role in roles:
        counts[role["platform_id"]] = counts.get(role["platform_id"], 0) + 1
    for platform in platforms:
        for lang in ("es", "en"):
            desc = B.build_platform_meta_description(
                platform, counts.get(platform["id"], 0), lang)
            if lang == "en":
                old_pay = platform.get("pay_range_en") or platform["pay_range"]
                old_focus = platform.get("focus_en") or platform["focus"]
            else:
                old_pay = platform["pay_range"]
                old_focus = platform["focus"]
            old = f"{platform['name']}: {old_pay}. {old_focus}."
            if len(old) <= 130:
                assert len(desc) > len(old), platform["id"]
            assert len(desc) <= 160, f"{platform['id']} {lang}: {len(desc)}"
            if platform.get("mexico_eligible") is True:
                assert ("Acepta México." in desc if lang == "es"
                        else "Accepts Mexico." in desc), platform["id"]
            if counts.get(platform["id"], 0):
                assert str(counts[platform["id"]]) in desc, platform["id"]


def test_build_site_meta_description_rol_y_plataforma(tmp_path):
    # La descripción larga llega a las páginas generadas (ES y EN).
    out = tmp_path / "site"
    B.build_site(out)
    rol = (out / "empleos" / "spanish-linguistic-expert-mercor"
           / "index.html").read_text(encoding="utf-8")
    assert "Paga $40/hora" in rol
    assert "Dificultad: sencilla" in rol
    rol_en = (out / "en" / "jobs" / "spanish-linguistic-expert-mercor"
              / "index.html").read_text(encoding="utf-8")
    assert "Pays $40/hr" in rol_en
    assert "Difficulty: easy" in rol_en
    plataforma = (out / "plataformas" / "mercor.html").read_text(
        encoding="utf-8")
    mercor_open = sum(1 for r in load("roles.json")
                      if r["platform_id"] == "mercor" and r["status"] == "open")
    assert f"{mercor_open} roles abiertos en TrabajaIA" in plataforma
    assert "Acepta México" in plataforma
    plataforma_en = (out / "en" / "platforms" / "mercor.html").read_text(
        encoding="utf-8")
    mercor_en = sum(1 for r in load("roles.json")
                    if r["platform_id"] == "mercor" and r["status"] == "open"
                    and B.is_en_ready_role(r))
    assert f"{mercor_en} open roles listed here" in plataforma_en
    assert "Accepts Mexico" in plataforma_en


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


# --- Frescura (P2-6) ---


def _fresh_role(**overrides):
    role = {
        "first_seen": "2026-11-25",
        "last_verified": "2026-12-01",
        "published": None,
    }
    role.update(overrides)
    return role


def test_freshness_label_hoy_un_dia_y_varios():
    today = _date(2026, 12, 2)
    assert B.freshness_label(_fresh_role(last_verified="2026-12-02"), today) == (
        "2026-12-02",
        "Verificado hoy (2 de diciembre de 2026)",
    )
    assert B.freshness_label(_fresh_role(last_verified="2026-12-01"), today) == (
        "2026-12-01",
        "Verificado hace 1 día (1 de diciembre de 2026)",
    )
    assert B.freshness_label(_fresh_role(last_verified="2026-11-25"), today) == (
        "2026-11-25",
        "Verificado hace 7 días (25 de noviembre de 2026)",
    )


def test_freshness_label_publicado_no_usa_last_verified():
    today = _date(2026, 12, 2)
    assert B.freshness_label(
        _fresh_role(published="2026-11-30", last_verified="2026-12-01"), today
    ) == ("2026-11-30", "Publicado el 30 de noviembre de 2026")


def test_freshness_label_sin_last_verified_usa_first_seen():
    today = _date(2026, 12, 2)
    role = _fresh_role()
    del role["last_verified"]
    assert B.freshness_label(role, today) == (
        "2026-11-25",
        "Verificado hace 7 días (25 de noviembre de 2026)",
    )


def test_is_stale_mas_de_30_dias():
    today = _date(2026, 12, 2)
    assert B.is_stale(_fresh_role(last_verified="2026-11-01"), today) is True
    assert B.is_stale(_fresh_role(last_verified="2026-11-02"), today) is False
    assert B.is_stale(_fresh_role(last_verified="2026-12-01"), today) is False


def test_validate_roles_rechaza_cerrado_sin_motivo_y_abierto_con_cierre():
    platforms = load("platforms.json")
    roles = load("roles.json")
    _, platform_ids = B.validate_platforms(platforms)

    bad = copy.deepcopy(roles)
    bad[0]["status"] = "closed"
    bad[0]["closed_reason"] = None
    assert any("closed_reason" in e for e in B.validate_roles(bad, platform_ids))

    bad = copy.deepcopy(roles)
    bad[0]["closed_reason"] = "El tablero lo dice"
    assert any("cerrado" in e or "closed" in e for e in B.validate_roles(bad, platform_ids))

    bad = copy.deepcopy(roles)
    del bad[0]["last_verified"]
    assert any("last_verified" in e for e in B.validate_roles(bad, platform_ids))


def test_render_role_detail_aviso_si_lleva_mas_de_30_dias():
    empleo_tpl = (REPO / "src/templates/empleo.html").read_text(encoding="utf-8")
    old = B.hoy_mexico() - _timedelta(days=40)
    role = _card_role(
        published=None,
        first_seen=old.isoformat(),
        last_verified=old.isoformat(),
    )
    html_out = B.render_role_detail(
        empleo_tpl, role, _card_platform(), [], [], "trabajaia.com"
    )
    assert "más de 30 días sin re-verificar" in html_out
    assert "Verificado hace 40 días" in html_out

    ayer = (B.hoy_mexico() - _timedelta(days=1)).isoformat()
    fresh = _card_role(published=None, first_seen=ayer, last_verified=ayer)
    html_fresh = B.render_role_detail(
        empleo_tpl, fresh, _card_platform(), [], [], "trabajaia.com"
    )
    assert "sin re-verificar" not in html_fresh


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


# --- Regla durable 2 dic 2026: ningún "Aplicar" a agregadores ---

AGREGADOR_URLS = [
    "https://aitrainer.work/jobs/telus/global-ai-expert-evaluator",
    "https://aitrainerhq.com/job/abc",
    "https://aitrainer.jobs/jobs/1-x",
    "https://aitraining.jobs/jobs/x-1",
    "https://remotive.com/remote/jobs/x",
    "https://www.talent.com/view?id=1",
    "https://humanswanted.io/jobs/x",
    "https://robottraining.jobs/platforms/x",
    "https://jobgether.com/offer/x",
    "https://careers.sh/en/company/mercor/jobs/1",
    "https://himalayas.app/companies/mercor/jobs/x",
    "https://jobs.aitrainer.work/jobs/x",
]

AGREGADOR_DOMAINS = (
    "aitrainer.work",
    "aitrainerhq.com",
    "aitrainer.jobs",
    "aitraining.jobs",
    "remotive.com",
    "talent.com",
    "humanswanted.io",
    "robottraining.jobs",
    "jobgether.com",
    "careers.sh",
    "himalayas.app",
)


@pytest.mark.parametrize("url", AGREGADOR_URLS)
def test_role_apply_url_ignora_url_agregador(url):
    role = _card_role(url=url)
    assert B.role_apply_url(role, _card_platform(referral_url=None)) == (
        "https://www.micro1.com"
    )


def test_role_apply_url_url_agregador_con_referral_usa_referral():
    role = _card_role(url="https://aitrainer.work/jobs/x")
    assert B.role_apply_url(role, _card_platform()) == (
        "https://refer.micro1.ai/referral/jobs?referralCode=general"
    )


def test_build_job_posting_jsonld_url_sin_agregador():
    # Loop 20 dic 2026: la url del JobPosting es la canónica interna de
    # la ficha (Google for Jobs), nunca el agregador ni el referido.
    role = _card_role(url="https://aitrainer.work/jobs/x")
    block = B.build_job_posting_jsonld(role, _card_platform(referral_url=None))
    assert '"url": "https://trabajaia.com/empleos/spanish-bilingual-expert-mexico-micro1/"' in block
    assert "aitrainer.work" not in block
    en = B.build_job_posting_jsonld(role, _card_platform(), lang="en")
    assert '"url": "https://trabajaia.com/en/jobs/spanish-bilingual-expert-mexico-micro1/"' in en
    assert B.build_job_posting_jsonld(_ld_role(id=None)) == ""


def test_platform_target_url_apply_agregador_usa_sitio_oficial():
    platform = _card_platform(
        referral_url=None,
        apply_url="https://humanswanted.io/jobs/x",
        website="https://www.micro1.com",
    )
    assert B.platform_target_url(platform) == "https://www.micro1.com"


# --- Regla 14 dic 2026: referido real primero, sin referido secundario ---

def test_has_referral_exige_marcador_real():
    # Una URL oficial sin código en referral_url NO es referido.
    assert not B.has_referral(_card_role(), _card_platform(referral_url="https://www.micro1.com"))
    assert not B.has_referral(_card_role(), _card_platform(referral_url=None))
    assert B.has_referral(_card_role(), _card_platform())
    assert B.has_referral(
        _card_role(referral_url="https://jobs.anyoneai.com/?via=jesus-cassiel"),
        _card_platform(referral_url=None),
    )


def test_roles_reales_sin_referido_son_solo_telus_y_outlier():
    roles = load("roles.json")
    platforms = {p["id"]: p for p in load("platforms.json")}
    sin_referido = {
        r["id"] for r in roles
        if r["status"] == "open" and not B.has_referral(r, platforms.get(r["platform_id"]))
    }
    assert sin_referido == {
        "global-ai-expert-evaluator-telus",
        "quality-assurance-rater-spanish-speakers-in-mexico-telus",
        "android-ai-evaluator-spanish-mexico-outlier",
    }


def test_ficha_sin_referido_avisa_sin_comision(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    telus = (out / "empleos" / "global-ai-expert-evaluator-telus" / "index.html").read_text(encoding="utf-8")
    assert "no tiene enlace de referido" in telus
    assert "no gana comisión" in telus
    # Y una ficha con referido mantiene el aviso de comisión.
    mercor = (out / "empleos" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    assert "enlace de referido, la plataforma puede pagarnos" in mercor


def test_build_sin_agregadores_fuera_de_guias(tmp_path):
    # Las guías (ES y EN) citan agregadores como fuentes; fuera de ellas,
    # ningún href ni JSON-LD puede apuntar a un competidor.
    out = tmp_path / "site"
    B.build_site(out)
    for html_file in out.rglob("*.html"):
        rel = html_file.relative_to(out)
        if rel.parts and rel.parts[0] == "guias":
            continue
        if rel.parts[:2] == ("en", "guides"):
            continue
        text = html_file.read_text(encoding="utf-8")
        for domain in AGREGADOR_DOMAINS:
            assert domain not in text, f"{domain} en {rel}"


def test_render_role_card_usa_referral_del_rol():
    role = _card_role(referral_url="https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc")
    html_out = B.render_role_card(ROLE_CARD_TPL, role, _card_platform())
    assert (
        'class="btn btn--accent" href="https://refer.micro1.ai/referral/jobs/spanish?referralCode=abc"'
        in html_out
    )


def test_render_role_card_sin_referral_del_rol_usa_referral_de_plataforma():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert (
        'class="btn btn--accent" href="https://refer.micro1.ai/referral/jobs?referralCode=general"'
        in html_out
    )


def test_render_role_card_sin_referrales_usa_url_del_rol():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform(referral_url=None))
    assert 'class="btn btn--accent" href="https://example.com/jobs/spanish"' in html_out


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


# --- v4 "La Nómina": barra de paga, mensual con spans y recibo ---


def test_parse_pay_low_rango_y_simple():
    assert B.parse_pay_low("$85–110/hora") == 85.0
    assert B.parse_pay_low("$35/hora") == 35.0
    assert B.parse_pay_low("$9–$10/hora") == 9.0


def test_parse_pay_low_sin_paga_por_hora():
    assert B.parse_pay_low(None) is None
    assert B.parse_pay_low("No publicada") is None
    assert B.parse_pay_low("$54/task") is None


def test_role_pay_display_rango_muestra_minimo_y_maximo_con_mxn():
    # Ítem 1 (5 dic 2026): rango completo, nunca "Hasta" delante, y el
    # equivalente en MXN solo para el tope, con la tasa de rates.json.
    rate = B.mxn_rate()
    assert rate is not None
    mxn = B.format_currency(int(round(110.0 * rate)))
    display, cls, has_pay, low, top = B.role_pay_display("$85–$110/hora")
    assert display == f"$85–$110 USD/hora (hasta ≈ {mxn} MXN/hora)"
    assert cls == "role-pay role-pay--known"
    assert has_pay is True
    assert (low, top) == (85.0, 110.0)


def test_role_pay_display_tarifa_unica_sin_hasta():
    display, _, _, low, top = B.role_pay_display("$200/hora")
    assert display.startswith("$200 USD/hora")
    assert "Hasta $200" not in display
    assert (low, top) == (200.0, 200.0)


def test_role_pay_display_sin_paga():
    display, cls, has_pay, low, top = B.role_pay_display(None)
    assert display == "Paga no publicada"
    assert cls == "role-pay role-pay--unknown"
    assert has_pay is False
    assert (low, top) == (None, None)


def test_role_pay_display_en_usa_hr_y_up_to():
    display, _, _, _, _ = B.role_pay_display("$85–$110/hora", "en")
    assert display.startswith("$85–$110 USD/hr")
    assert "USD/hora" not in display
    assert "Paga no publicada" not in display
    display, _, _, _, _ = B.role_pay_display(None, "en")
    assert display == "Pay not published"


def test_role_hours_note_html_sin_horas_no_proyecta():
    # Ítem 1: sin horas publicadas no hay mensual ni proyección: la nota
    # dice que no hay sueldo fijo y que las horas no están garantizadas.
    note = B.role_hours_note_html(_card_role(hours_per_week=None))
    assert 'class="role-hours-note"' in note
    assert "Sin sueldo fijo" in note
    assert "no están garantizadas" in note
    assert "USD/mes" not in note


def test_role_hours_note_html_con_horas_cita_el_dato():
    note = B.role_hours_note_html(_card_role(hours_per_week=25))
    assert "25 h/semana" in note
    assert "no es una garantía de horas" in note
    assert "USD/mes" not in note


def test_role_hours_note_html_sin_paga_pide_preguntar():
    note = B.role_hours_note_html(_card_role(pay=None))
    assert "no publica la tarifa" in note
    assert "Pregunta la tarifa antes de aceptar" in note


def test_role_verified_html_usa_last_verified_del_rol():
    out = B.role_verified_html(_card_role())
    assert 'class="role-verified"' in out
    assert "Verificado el" in out
    assert "USD/mes" not in out


def test_platform_range_label_deriva_de_los_roles():
    # Ítem 1: con roles verificados el rango es el de los roles (mínimo
    # de los mínimos a máximo de los máximos), no el de la plataforma.
    roles = load("roles.json")
    mercor_roles = [r for r in roles if r["platform_id"] == "mercor"]
    platforms = {p["id"]: p for p in load("platforms.json")}
    ranges = [x for r in mercor_roles if r["status"] == "open"
              for x in [B.parse_pay_range(r.get("pay"))] if x]
    lows = [lo for lo, _ in ranges if lo is not None]
    highs = [hi for _, hi in ranges if hi is not None]
    label = f"${min(lows):g}–${max(highs):g}"
    assert B.platform_range_label(platforms["mercor"], mercor_roles) == f"{label} USD/hora"
    assert B.platform_range_label(platforms["mercor"], mercor_roles, "en") == f"{label} USD/hr"
    # Sin roles, se muestra el rango que publica la propia plataforma.
    assert B.platform_range_label(platforms["dataannotation"], []) == platforms["dataannotation"].get("pay_range", "")


def test_render_platform_logo_mercor_usa_archivo():
    # Logo oficial de Mercor (marca cuadrada de su favicon,
    # verificada visualmente 2 dic 2026): ya no usa el fallback.
    assert B.find_platform_logo("mercor") == "mercor.png"
    out = B.render_platform_logo("mercor", "Mercor")
    assert 'src="/logos/mercor.png"' in out
    assert 'alt="Logo de Mercor"' in out


def test_render_platform_logo_sin_archivo_usa_iniciales():
    # Sin archivo de logo, el fallback es una baldosa oscura con las
    # iniciales, visible y legible (nunca un hueco vacío).
    out = B.render_platform_logo("sin-logo", "Sin Logo")
    assert 'class="platform-logo platform-logo--fallback"' in out
    assert ">SL<" in out


def test_ledger_action_tiene_espacio_entre_botones():
    # 3 dic 2026: en la ficha de Mercor, "Compartir por WhatsApp" y
    # "Me postulé" se veían pegados ("Compartir por WhatsAppMe postulé")
    # porque .ledger-action era flex sin gap. El mismo gap que ya tenía
    # .platform-detail-actions (0.75rem) + wrap para pantallas angostas.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    block = css.split(".ledger-action {", 1)[1].split("}", 1)[0]
    assert "gap: 0.75rem" in block
    assert "flex-wrap: wrap" in block


def test_role_pay_display_en_sin_hasta_delante():
    # 5 dic 2026 (ítem 1): en /en/ tampoco hay "Up to" delante de un
    # rango ni de una tarifa única; el "up to" vive solo en el sufijo MXN.
    display, _, _, _, _ = B.role_pay_display("$85–$110/hora", "en")
    assert not display.startswith("Up to")
    display, _, _, _, _ = B.role_pay_display("$200/hora", "en")
    assert not display.startswith("Up to")


def test_render_platform_logo_en_usa_alt_en_ingles():
    out = B.render_platform_logo("mercor", "Mercor", lang="en")
    assert 'alt="Mercor logo"' in out
    assert "Logo de" not in out


def test_render_role_card_sin_mensual_con_nota_y_verificado():
    # Ítem 1 (5 dic 2026): la tarjeta de lista ya no lleva barra de paga
    # ni mensual (eso era proyectar un sueldo). Lleva la tarifa por hora
    # completa, la nota honesta de horas, su fecha de verificación y el
    # enlace a /como-verificamos/. Tampoco lleva resumen ni WhatsApp.
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert 'class="pay-bar"' not in html_out
    assert 'class="role-monthly"' not in html_out
    assert "USD/mes" not in html_out
    assert 'class="card-summary"' not in html_out
    assert "wa.me" not in html_out
    assert "Compartir por WhatsApp" not in html_out
    # Tarifa por hora completa del fixture ($16–$45/hora), con su
    # equivalente en MXN.
    assert "$16–$45 USD/hora" in html_out
    # Nota de horas (20 h/semana publicadas) + fecha + enlace.
    assert 'class="role-hours-note"' in html_out
    assert "20 h/semana" in html_out
    assert 'class="role-verified"' in html_out
    assert 'href="/como-verificamos/"' in html_out
    # El botón de aplicar es lima: en v5 el lima es solo para la paga
    # y para aplicar.
    assert 'class="btn btn--accent"' in html_out
    # Lo esencial sigue: título, plataforma, dificultad, elegibilidad.
    assert "Spanish Bilingual Expert (Mexico)" in html_out
    assert "micro1" in html_out
    assert "sencilla" in html_out
    assert "Remoto" in html_out


def test_render_role_card_sin_horas_no_proyecta_mensual():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(hours_per_week=None), _card_platform())
    assert "USD/mes" not in html_out
    assert "role-monthly" not in html_out
    assert "Sin sueldo fijo" in html_out


def test_render_role_card_sin_horas_lleva_nota_estandar():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(hours_per_week=None), _card_platform())
    assert '<p class="role-hours-note">Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.</p>' in html_out


def test_render_role_card_con_horas_cita_el_dato():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(hours_per_week=40), _card_platform())
    assert "40 h/semana" in html_out
    assert "no es una garantía de horas" in html_out
    assert "USD/mes" not in html_out


def test_render_role_card_sin_paga_no_lleva_barra_ni_mensual():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(pay=None), _card_platform())
    assert "Paga no publicada" in html_out
    assert 'class="pay-bar"' not in html_out
    assert 'class="role-monthly"' not in html_out
    assert "no publica la tarifa" in html_out


def test_filter_buttons_activo_lleva_clase_y_atributo():
    # El estado activo se expresa igual en todos los grupos: clase
    # chip--active + aria-pressed="true", como el botón "25 h".
    out = B.build_filter_buttons([("", "Todas"), ("mercor", "Mercor")])
    assert '<button class="chip chip--active" type="button" value="" aria-pressed="true">Todas</button>' in out
    assert '<button class="chip" type="button" value="mercor" aria-pressed="false">Mercor</button>' in out


def test_build_v5_radar_completo(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    html_files = list(out.rglob("*.html"))
    # Sin número fijo: cada rol/página nueva lo mueve. El sitemap debe
    # cubrir todas las páginas HTML salvo 404 y países sin roles.
    sitemap_urls = (out / "sitemap.xml").read_text(encoding="utf-8").count("<url>")
    assert len(html_files) >= sitemap_urls
    assert 200 <= sitemap_urls <= 280

    home = (out / "index.html").read_text(encoding="utf-8")
    assert "hero.webp" not in home
    assert "vacantes abiertas en el catálogo figuran como elegibles desde México" in home
    assert "USD/hora" in home
    assert "application/ld+json" in home

    empleos = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    roles = load("roles.json")
    # Ítem 1 (5 dic 2026): las tarjetas de lista ya no llevan barra de
    # paga ni mensual; llevan la tarifa por hora, la nota de horas, su
    # fecha de verificación y el enlace a /como-verificamos/.
    assert empleos.count('class="pay-bar"') == 0
    assert empleos.count('class="role-monthly"') == 0
    assert "USD/mes" not in empleos
    assert "role-hours-note" in empleos
    assert "role-verified" in empleos
    assert 'href="/como-verificamos/"' in empleos
    # JSON-LD de listado: CollectionPage+ItemList, nunca JobPosting
    # en tarjetas (Google for Jobs, loop 20 dic 2026).
    assert "application/ld+json" in empleos
    assert '"@type":"CollectionPage"' in empleos
    assert 'JobPosting' not in empleos
    # Encabezado honesto de paga: la tarifa máxima publicada, sin total
    # mensual inventado.
    top_pay = max(B.parse_pay_top(r.get("pay")) or 0 for r in roles if r["status"] == "open")
    assert f"Hasta ${top_pay:g} USD/hora" in empleos
    assert "Sin sueldo fijo" in empleos
    assert "TOTAL ESTIMADO" not in empleos


def test_build_genera_404_fuera_del_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    not_found = (out / "404.html").read_text(encoding="utf-8")
    assert "Página no encontrada" in not_found
    assert 'href="/"' in not_found
    assert 'href="/empleos/"' in not_found
    assert 'href="/plataformas/"' in not_found
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "404.html" not in sitemap
    html_count = len(list(out.rglob("*.html")))
    # Fuera del sitemap solo quedan 404 y países sin roles verificados.
    assert 200 <= sitemap.count("<url>") <= 280 and html_count > sitemap.count("<url>")


def test_build_pagina_de_rol_con_jobposting_y_breadcrumb(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    assert "<title>Rubrics Expert – Generalist ($85–110/hora) — Mercor | TrabajaIA</title>" in page
    assert 'rel="canonical" href="https://trabajaia.com/empleos/rubrics-expert-generalist-mercor/"' in page
    # JobPosting solo en la ficha, con url canónica interna; el
    # referido va en el botón Aplicar (abajo), no en el JSON-LD.
    assert '"@type": "JobPosting"' in page
    assert '"url": "https://trabajaia.com/empleos/rubrics-expert-generalist-mercor/"' in page
    # BreadcrumbList Inicio > Empleos > rol.
    assert '"@type": "BreadcrumbList"' in page
    assert "trabajaia.com/empleos/" in page
    # Botón de aplicar con el referido (con & escapado en el atributo) y
    # enlace a la plataforma.
    assert 'href="https://work.mercor.com?referralCode=6b1f8df6-9521-4b9c-a742-4ca42c8847c1&amp;utm_campaign=platform&amp;utm_medium=direct&amp;utm_source=referral"' in page
    assert 'href="/plataformas/mercor"' in page
    # Resumen y datos del rol.
    assert "Rubrics Expert – Generalist" in page
    assert "Alta" in page


def test_build_pagina_de_rol_sin_horas_lleva_nota_estandar(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "mexican-spanish-linguistic-expert-mercor" / "index.html").read_text(encoding="utf-8")
    assert "Sin sueldo fijo" in page
    assert "Horas no publicadas" in page
    assert "USD/mes" not in page
    assert "monthly-estimate" not in page


def test_build_todas_las_paginas_de_rol_en_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = B.load_json(B.DATA_DIR / "roles.json")
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    open_roles = [r for r in roles if r["status"] == "open" and r["mexico_eligible"]]
    for role in open_roles:
        assert f"/empleos/{role['id']}/" in sitemap
        assert (out / "empleos" / role["id"] / "index.html").is_file()


def test_sitemap_lastmod_global_es_verificacion_mas_reciente(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = B.load_json(B.DATA_DIR / "roles.json")
    open_roles = [r for r in roles if r["status"] == "open" and r["mexico_eligible"]]
    esperado = max(
        d for r in open_roles
        for d in (r.get("last_verified"), r.get("first_seen")) if d
    )
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    bloque_home = sitemap.split("<loc>https://trabajaia.com/</loc>")[1].split("</url>")[0]
    assert f"<lastmod>{esperado}</lastmod>" in bloque_home


def test_render_role_card_titulo_enlaza_a_pagina_de_rol():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert '<h3 class="card-title"><a href="/empleos/spanish-bilingual-expert-mexico-micro1/">Spanish Bilingual Expert (Mexico)</a></h3>' in html_out


def test_render_role_card_lleva_fecha_para_ordenar():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert 'data-first-seen="2026-12-01"' in html_out
    assert 'data-pay-top="45.0"' in html_out
    assert 'data-difficulty="sencilla"' in html_out


def test_whatsapp_share_url_codifica_mensaje_y_pagina():
    url = B.whatsapp_share_url("Rol de prueba — Mercor · Hasta $40 USD/hora — TrabajaIA", "/empleos/rol-de-prueba/")
    assert url.startswith("https://wa.me/?text=")
    assert " " not in url
    assert "trabajaia.com%2Fempleos%2Frol-de-prueba%2F" in url
    assert "%E2%80%94" in url  # guion largo codificado
    # Distribución medible (19 dic): UTM de origen en la URL compartida.
    assert "utm_source%3Dwhatsapp" in url
    assert "utm_medium%3Dshare" in url


def test_telegram_share_url_codifica_destino_y_texto():
    url = B.telegram_share_url("Guía — TrabajaIA", "/guias/prueba")
    assert url.startswith("https://t.me/share/url?url=")
    assert " " not in url
    assert "trabajaia.com%2Fguias%2Fprueba%3Futm_source%3Dtelegram" in url
    assert "utm_campaign%3Dcompartir" in url


def test_linkedin_share_url_codifica_destino_con_utm():
    # Distribución 19 dic: LinkedIn detrás de WhatsApp/Telegram; solo
    # viaja la URL de TrabajaIA con UTM, nunca la de aplicar.
    url = B.linkedin_share_url("Rol — TrabajaIA", "/empleos/rol-de-prueba/")
    assert url.startswith("https://www.linkedin.com/sharing/share-offsite/?url=")
    assert " " not in url
    assert "trabajaia.com%2Fempleos%2Frol-de-prueba%2F%3Futm_source%3Dlinkedin" in url
    assert "utm_medium%3Dshare" in url
    assert "utm_campaign%3Dcompartir" in url


def test_build_mejor_pagadas_ranking_referido_compartible(tmp_path):
    # Distribución/conversión 19 dic: ranking automático compartible,
    # solo roles con referido, en sitemap y enlazado desde novedades.
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "mejor-pagadas" / "index.html").read_text(encoding="utf-8")
    assert "mejor pagados desde México" in page
    assert "utm_source%3Dwhatsapp" in page
    assert "utm_source%3Dtelegram" in page
    assert "trabajaia-mejor-pagadas-es" in page
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "/mejor-pagadas/" in sitemap
    novedades = (out / "novedades" / "index.html").read_text(encoding="utf-8")
    assert 'href="/mejor-pagadas/"' in novedades


def test_render_role_card_sin_compartir_whatsapp_en_lista():
    # Mobile-first 3 dic 2026: el compartir por WhatsApp salió de la
    # tarjeta de lista; sigue en la página de detalle del rol (ver
    # test_build_pagina_de_rol_y_guia_llevan_compartir). El helper
    # whatsapp_share_url tampoco se toca.
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert "https://wa.me/?text=" not in html_out
    assert "Compartir por WhatsApp" not in html_out


def test_render_role_card_lleva_seguimiento():
    html_out = B.render_role_card(ROLE_CARD_TPL, _card_role(), _card_platform())
    assert 'data-track-role="spanish-bilingual-expert-mexico-micro1"' in html_out
    assert 'data-label-off="Me postulé"' in html_out
    assert 'aria-pressed="false"' in html_out


def test_build_empleos_tiene_panel_mis_postulaciones(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert 'id="mis-postulaciones"' in page
    assert 'id="mis-postulaciones-list"' in page
    assert "Se guarda solo en este navegador." in page
    detail = (out / "empleos" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    assert 'data-track-role="rubrics-expert-generalist-mercor"' in detail
    assert "Me postulé a este rol" in detail


def test_build_pagina_de_area_con_paga_y_guias(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "categorias" / "finanzas-contabilidad.html").read_text(encoding="utf-8")
    assert "Finanzas / contabilidad" in page
    # Paga típica calculada desde los roles del área, no inventada.
    assert "Paga publicada de" in page
    assert "USD/hora" in page
    areas = (out / "areas" / "index.html").read_text(encoding="utf-8")
    assert "<title>Áreas de trabajo — TrabajaIA</title>" in areas
    assert 'href="/categorias/finanzas-contabilidad"' in areas
    assert "Finanzas / contabilidad" in areas
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "/areas/" in sitemap


def test_build_estadisticas_de_paga_en_pagina_de_area(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = [r for r in load("roles.json") if r["status"] == "open"]
    for slug, tipo in (("finanzas-contabilidad", "Finanzas / contabilidad"),
                       ("evaluacion-en-espanol", "Evaluación en español")):
        page = (out / "categorias" / f"{slug}.html").read_text(encoding="utf-8")
        stats = B.pay_stats_from_roles([r for r in roles if r["type"] == tipo])
        assert stats is not None
        assert "Estadísticas de paga" in page
        assert "Paga típica (mediana)" in page
        assert f"{B.format_currency(stats['typical'])} USD/hora" in page
        assert f"{B.format_currency(stats['low'])}–{B.format_currency(stats['top'])} USD/hora" in page
        assert "Paga declarada en los roles listados" in page or "Tarifas publicadas" in page
        if stats["n"] < B.PAY_STATS_MIN_SAMPLE:
            assert f"Muestra pequeña: solo {stats['n']}" in page
        else:
            assert "Muestra pequeña" not in page


def test_build_estadisticas_de_paga_en_ficha_de_plataforma(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = [r for r in load("roles.json")
             if r["status"] == "open" and r["platform_id"] == "mercor"]
    stats = B.pay_stats_from_roles(roles)
    assert stats is not None and stats["n"] >= B.PAY_STATS_MIN_SAMPLE
    mercor = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert "Estadísticas de paga" in mercor
    assert f"{B.format_currency(stats['typical'])} USD/hora" in mercor
    assert f"{B.format_currency(stats['low'])}–{B.format_currency(stats['top'])} USD/hora" in mercor
    assert "Tarifas publicadas" in mercor
    assert "Muestra pequeña" not in mercor
    mercor_en = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    stats_en = B.pay_stats_from_roles([r for r in roles if B.is_en_ready_role(r)])
    assert "Pay statistics" in mercor_en
    assert "Typical pay (median)" in mercor_en
    assert f"{B.format_currency(stats_en['typical'])} USD/hr" in mercor_en
    assert f"{B.format_currency(stats_en['low'])}–{B.format_currency(stats_en['top'])} USD/hr" in mercor_en
    assert "Small sample" not in mercor_en


def test_build_estadisticas_de_paga_sin_roles_no_inventa_cifras(tmp_path):
    # DataAnnotation no tiene roles listados: estado honesto, sin típica.
    # AfterQuery y OneForma traen estimados en su pay_range ("típico;
    # mediana $80", "Mediana ~$10"): jamás se publican como típica.
    out = tmp_path / "site"
    B.build_site(out)
    for pid in ("dataannotation", "afterquery", "oneforma"):
        page = (out / "plataformas" / f"{pid}.html").read_text(encoding="utf-8")
        assert "Todavía no hay tarifas publicadas" in page
        assert "Paga típica (mediana)" not in page
        page_en = (out / "en" / "platforms" / f"{pid}.html").read_text(encoding="utf-8")
        assert "No rates have been posted" in page_en
        assert "Typical pay (median)" not in page_en


def test_platform_faq_items_tres_preguntas_es():
    items = B.platform_faq_items(
        {"name": "Mercor", "mexico_eligible": True, "pay_range": "$40–150 USD/hora"},
        5,
    )
    assert len(items) == 3
    questions = [q for q, _ in items]
    assert questions == [
        "¿Es confiable Mercor?",
        "¿Cuánto paga Mercor?",
        "¿Acepta personas en México?",
    ]
    assert "5 roles abiertos" in items[0][1]
    assert "$40–150 USD/hora" in items[1][1]
    assert items[2][1] == "Sí. Tiene 5 roles abiertos elegibles desde México."


def test_platform_faq_items_casos_limite():
    sin_roles = B.platform_faq_items(
        {"name": "X", "mexico_eligible": True, "pay_range": None}, 0
    )
    assert "No tenemos roles abiertos listados de X hoy." in sin_roles[0][1]
    assert sin_roles[1][1] == "No publica un rango de paga en nuestro tablero."
    assert sin_roles[2][1] == "Sí, pero hoy no tenemos roles abiertos listados de X."
    sin_mx = B.platform_faq_items(
        {"name": "Y", "mexico_eligible": False, "pay_range": "$10 USD/hora"}, 2
    )
    assert "elegibilidad desde México no está confirmada" in sin_mx[0][1]
    assert "no está confirmada" in sin_mx[2][1]
    sin_mx_sin_roles = B.platform_faq_items(
        {"name": "Z", "mexico_eligible": "unverified", "pay_range": "$10 USD/hora"}, 0
    )
    assert "No está confirmado" in sin_mx_sin_roles[2][1]


def test_platform_faq_items_en():
    items = B.platform_faq_items(
        {"name": "Mercor", "mexico_eligible": True, "pay_range": "$40–150 USD/hora",
         "pay_range_en": "Up to $150 USD/hr"},
        5,
        "en",
    )
    assert [q for q, _ in items] == [
        "Is Mercor trustworthy?",
        "How much does Mercor pay?",
        "Does it accept people in Mexico?",
    ]
    assert "Up to $150 USD/hr" in items[1][1]
    assert items[2][1] == "Yes. It has 5 open roles eligible from Mexico."


def _platform_faq_json(platform, role_count, lang="es"):
    out = B.build_platform_faq_jsonld(platform, role_count, lang)
    assert out.startswith('<script type="application/ld+json">')
    assert out.endswith("</script>")
    inner = out[len('<script type="application/ld+json">') : -len("</script>")]
    return json.loads(inner)


def test_build_platform_faq_jsonld_valido():
    data = _platform_faq_json(
        {"name": "Mercor", "mexico_eligible": True, "pay_range": "$40–150 USD/hora"}, 5
    )
    assert data["@type"] == "FAQPage"
    assert len(data["mainEntity"]) == 3
    for item in data["mainEntity"]:
        assert item["@type"] == "Question"
        assert item["name"]
        assert item["acceptedAnswer"]["@type"] == "Answer"
        assert item["acceptedAnswer"]["text"]
    assert data["mainEntity"][0]["name"] == "¿Es confiable Mercor?"


def test_build_platform_faq_jsonld_no_cierra_el_script():
    # Ningún texto puede romper el bloque <script> con un "</script>".
    out = B.build_platform_faq_jsonld(
        {"name": "X</script>", "mexico_eligible": True, "pay_range": "$1</script> USD/hora"}, 1
    )
    assert out.count("</script>") == 1
    assert out.endswith("</script>")


def test_build_paginas_plataforma_llevan_faqpage_que_coincide_con_lo_visible(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    for platform_file in sorted((out / "plataformas").glob("*.html")):
        if platform_file.name == "index.html":
            continue  # el índice de plataformas no es una ficha
        page = platform_file.read_text(encoding="utf-8")
        assert page.count('"@type": "FAQPage"') == 1, platform_file
        start = page.index('<script type="application/ld+json">{"@context": "https://schema.org", "@type": "FAQPage"')
        end = page.index("</script>", start)
        inner = page[start + len('<script type="application/ld+json">') : end]
        data = json.loads(inner)
        assert len(data["mainEntity"]) == 3, platform_file
        # Cada pregunta y cada respuesta del JSON-LD está visible en la página.
        for item in data["mainEntity"]:
            assert item["name"] in page, platform_file
            assert item["acceptedAnswer"]["text"] in page, platform_file
    for platform_file in sorted((out / "en" / "platforms").glob("*.html")):
        if platform_file.name == "index.html":
            continue  # el índice de plataformas no es una ficha
        page = platform_file.read_text(encoding="utf-8")
        assert page.count('"@type": "FAQPage"') == 1, platform_file
        assert "trustworthy?" in page, platform_file


def test_platform_trust_html_veredictos():
    con_roles = B.platform_trust_html(
        {"name": "Mercor", "mexico_eligible": True, "pay_range": "$40–150 USD/hora", "website": "https://mercor.com"},
        5,
    )
    assert "¿Es confiable Mercor?" in con_roles
    assert "5 roles abiertos" in con_roles
    assert "¿Cuánto paga Mercor?" in con_roles
    assert "Sí. Tiene 5 roles abiertos elegibles desde México." in con_roles
    assert "/guias/como-saber-si-una-plataforma-de-ia-es-confiable" in con_roles
    assert "ninguna plataforma legítima te pide dinero para trabajar" in con_roles
    sin_roles = B.platform_trust_html(
        {"name": "X", "mexico_eligible": True, "pay_range": None, "website": "https://x.com"},
        0,
    )
    assert "No tenemos roles abiertos listados de X hoy." in sin_roles
    sin_mx = B.platform_trust_html(
        {"name": "Y", "mexico_eligible": False, "pay_range": "$10 USD/hora", "website": "https://y.com"},
        2,
    )
    assert "elegibilidad desde México no está confirmada" in sin_mx


def test_build_pagina_plataforma_lleva_es_confiable(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert "¿Es confiable Mercor?" in page
    assert "¿Cuánto paga Mercor?" in page
    assert "¿Acepta personas en México?" in page
    n_mercor = sum(1 for r in open_roles() if r["platform_id"] == "mercor")
    assert f"Sí. Tiene {n_mercor} roles abiertos elegibles desde México." in page
    # Nunca se promete seguridad absoluta.
    assert "100 % segura" not in page
    assert "100% segura" not in page
    for html_file in out.rglob("*.html"):
        assert "100 % segura" not in html_file.read_text(encoding="utf-8")


def test_build_paginas_plataforma_llevan_breadcrumb_jsonld(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert '"@type": "BreadcrumbList"' in page
    assert '"name": "Plataformas"' in page
    assert "https://trabajaia.com/plataformas/mercor" in page
    en_page = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    assert '"@type": "BreadcrumbList"' in en_page
    assert '"name": "Platforms"' in en_page
    assert "https://trabajaia.com/en/platforms/mercor" in en_page


def test_build_ficha_en_sin_espanol_en_alt_ni_etiquetas(tmp_path):
    # 3 dic 2026: la ficha EN de Mercor llevaba el alt del logo y el
    # aria-label de la barra en español, y el pie "Enlaces del pie".
    # La ficha ES conserva sus textos en español.
    out = tmp_path / "site"
    B.build_site(out)
    en_page = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    assert 'alt="Mercor logo"' in en_page
    assert 'aria-label="Footer links"' in en_page
    # Ítem 1 (5 dic 2026): la barra de paga ya no existe en ningún lado,
    # así que su aria-label en inglés se verifica por la tarifa por hora
    # en inglés en la página de detalle del rol.
    en_role = (out / "en" / "jobs" / "spanish-linguistic-expert-mercor" / "index.html").read_text(encoding="utf-8")
    assert "$40 USD/hr" in en_role
    assert "USD/hora" not in en_role
    assert 'alt="Logo de' not in en_page
    assert "Rango de paga de" not in en_page
    assert "Tarifa de" not in en_page
    assert 'aria-label="Enlaces del pie"' not in en_page
    es_page = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert 'alt="Logo de Mercor"' in es_page
    assert 'aria-label="Enlaces del pie"' in es_page
    # Mismo defecto en otras páginas EN: home y calculadora.
    en_home = (out / "en" / "index.html").read_text(encoding="utf-8")
    assert 'aria-label="Job type"' in en_home  # paridad ES/EN 20 dic: sin stats en hero
    assert "Resumen del catálogo" not in en_home
    en_calc = (out / "en" / "calculator" / "index.html").read_text(encoding="utf-8")
    assert 'aria-label="Pay shortcuts"' in en_calc
    assert "Atajos de paga" not in en_calc


def test_build_pagina_de_rol_con_guia_lleva_que_esperar(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "spanish-bilingual-expert-mexico-micro1" / "index.html").read_text(encoding="utf-8")
    assert "Qué esperar en la prueba" in page
    assert "Videoentrevista con Zara" in page
    assert "entrevista de práctica gratuita" in page
    assert "/guias/como-es-la-entrevista-de-micro1-con-zara" in page


def test_build_pagina_de_rol_sin_guia_no_lleva_que_esperar(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    # TELUS no tiene guía de preparación: el bloque no aparece.
    page = (out / "empleos" / "global-ai-expert-evaluator-telus" / "index.html").read_text(encoding="utf-8")
    assert "Qué esperar en la prueba" not in page


def test_build_pagina_de_rol_lleva_pasos_para_postularte(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    assert "Pasos para postularte" in page
    assert "enlace mágico" in page
    assert "background check" in page
    assert "Advertencias:" in page
    assert "sin VPN" in page
    assert "4 semanas" in page
    # Nota honesta: el proceso es de la plataforma y puede cambiar.
    assert "pueden cambiar" in page
    page_micro1 = (out / "empleos" / "spanish-bilingual-expert-mexico-micro1" / "index.html").read_text(encoding="utf-8")
    assert "Crea tu cuenta en micro1" in page_micro1
    assert "tu único intento" in page_micro1


def test_build_pagina_de_rol_sin_proceso_documentado_lleva_aviso_honesto(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    # TELUS no tiene proceso documentado: la sección lo dice en vez de
    # inventar pasos.
    page = (out / "empleos" / "global-ai-expert-evaluator-telus" / "index.html").read_text(encoding="utf-8")
    assert "Pasos para postularte" in page
    assert "no publica un paso a paso" in page
    assert "revisa la publicación original" in page


def test_build_todos_los_roles_llevan_pasos_para_postularte(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = open_roles()
    assert roles
    for role in roles:
        es = (out / "empleos" / role["id"] / "index.html").read_text(encoding="utf-8")
        assert "Pasos para postularte" in es, role["id"]
        # La ficha EN solo existe si el rol tiene campos _en (regla P2-4).
        if B.is_en_ready_role(role):
            en = (out / "en" / "jobs" / role["id"] / "index.html").read_text(encoding="utf-8")
            assert "Steps to apply" in en, role["id"]


def test_en_pagina_de_rol_lleva_steps_to_apply(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "en" / "jobs" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    assert "Steps to apply" in page
    assert "magic link" in page
    assert "without a VPN" in page
    assert "Watch out for:" in page
    head, _, _ = page.partition('<h2 id="titulo-guias">')
    assert "USD/hora" not in head


def test_validate_platforms_apply_steps():
    platforms = load("platforms.json")
    mercor = next(p for p in platforms if p["id"] == "mercor")
    errors, _ = B.validate_platforms([mercor])
    assert errors == []

    bad_en = copy.deepcopy(mercor)
    bad_en["apply_steps_en"] = bad_en["apply_steps_en"][:-1]
    errors, _ = B.validate_platforms([bad_en])
    assert any("apply_steps_en" in e for e in errors)

    bad_empty = copy.deepcopy(mercor)
    bad_empty["apply_steps"] = []
    errors, _ = B.validate_platforms([bad_empty])
    assert any("apply_steps" in e for e in errors)

    bad_warn = copy.deepcopy(mercor)
    del bad_warn["apply_steps"]
    del bad_warn["apply_steps_en"]
    errors, _ = B.validate_platforms([bad_warn])
    assert any("apply_warnings" in e and "sin 'apply_steps'" in e for e in errors)

    bad_warn_en = copy.deepcopy(mercor)
    bad_warn_en["apply_warnings_en"] = bad_warn_en["apply_warnings_en"][:-1]
    errors, _ = B.validate_platforms([bad_warn_en])
    assert any("apply_warnings_en" in e for e in errors)


def test_apply_steps_html_sin_plataforma():
    assert B.apply_steps_html(None) == ""
    assert B.apply_steps_html(None, "en") == ""


def test_build_tabla_de_cobro_en_directorio(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "plataformas" / "index.html").read_text(encoding="utf-8")
    assert "Cómo cobra cada plataforma" in page
    assert 'id="tabla-cobro"' in page
    # Filas documentadas: medio, frecuencia y día de pago.
    assert "Mercor" in page and "Stripe" in page and "Semanal" in page
    assert "Cada martes" in page  # Outlier
    assert "Viernes" in page  # Alignerr
    assert "Mensual" in page  # Turing: frecuencia sí, medio no
    assert "Quincenal" in page  # Claru
    # Lo no documentado se marca, no se inventa.
    assert "No publicado" in page
    # La tabla habla de cómo y cuándo se cobra, no de cuánto: sin cifras.
    table = page[page.find('id="tabla-cobro"'):]
    table = table[: table.find("</table>")]
    assert "$" not in table
    assert "USD" not in table
    # Nota honesta de fuentes y de que las condiciones pueden cambiar.
    assert "pueden cambiar" in page


def test_build_ficha_de_plataforma_lleva_como_te_pagan(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert "Cómo te pagan" in page
    assert "Stripe" in page
    assert "Semanal" in page
    assert "Ver la tabla de cobro de todas las plataformas" in page
    assert "/plataformas/#tabla-cobro" in page
    # micro1 no tiene términos documentados: los tres campos dicen
    # "No publicado" en vez de inventar.
    page_micro1 = (out / "plataformas" / "micro1.html").read_text(encoding="utf-8")
    assert "Cómo te pagan" in page_micro1
    assert page_micro1.count("No publicado") == 3


def test_build_todas_las_fichas_llevan_como_te_pagan(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    platforms = load("platforms.json")
    assert len(platforms) == 23
    for p in platforms:
        es = (out / "plataformas" / f"{p['id']}.html").read_text(encoding="utf-8")
        assert "Cómo te pagan" in es, p["id"]
    for en_page in sorted((out / "en" / "platforms").glob("*.html")):
        if en_page.name == "index.html":
            continue  # El directorio lleva la tabla, no el bloque de ficha.
        text = en_page.read_text(encoding="utf-8")
        assert "How you get paid" in text, en_page.name


def test_en_tabla_de_cobro(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "en" / "platforms" / "index.html").read_text(encoding="utf-8")
    assert "How each platform pays" in page
    assert 'id="pay-table"' in page
    assert "Every Tuesday" in page  # Outlier
    assert "Weekly" in page
    assert "Monthly" in page  # Turing
    assert "Not published" in page
    table = page[page.find('id="pay-table"'):]
    table = table[: table.find("</table>")]
    assert "$" not in table
    page_mercor = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    assert "How you get paid" in page_mercor
    assert "See the pay table for all platforms" in page_mercor


def test_validate_platforms_pay_terms():
    platforms = load("platforms.json")
    mercor = next(p for p in platforms if p["id"] == "mercor")
    errors, _ = B.validate_platforms([mercor])
    assert errors == []

    bad_en = copy.deepcopy(mercor)
    bad_en["pay_method_en"] = ""
    errors, _ = B.validate_platforms([bad_en])
    assert any("pay_method_en" in e for e in errors)

    bad_day = copy.deepcopy(mercor)
    bad_day["pay_day"] = "Viernes"
    bad_day["pay_day_en"] = "Friday"
    del bad_day["pay_frequency"]
    del bad_day["pay_frequency_en"]
    errors, _ = B.validate_platforms([bad_day])
    assert any("pay_day" in e and "sin 'pay_frequency'" in e for e in errors)

    bad_orphan_en = copy.deepcopy(mercor)
    del bad_orphan_en["pay_method"]
    errors, _ = B.validate_platforms([bad_orphan_en])
    assert any("pay_method_en" in e for e in errors)


def test_pay_terms_html_sin_plataforma():
    assert B.pay_terms_html(None) == ""
    assert B.pay_terms_html(None, "en") == ""


def test_pay_terms_table_sin_cifras_de_paga():
    # Guardián: la tabla solo usa medio/frecuencia/día; nunca el pay_range.
    platforms = load("platforms.json")
    html_es = B.pay_terms_table_html(platforms, "es")
    assert "$" not in html_es
    assert "USD" not in html_es
    html_en = B.pay_terms_table_html(platforms, "en")
    assert "$" not in html_en


def test_build_novedades_y_feed(tmp_path):
    import xml.etree.ElementTree as ET

    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "novedades" / "index.html").read_text(encoding="utf-8")
    assert "<title>Novedades — TrabajaIA</title>" in page
    assert "Roles nuevos" in page
    assert "Últimas guías" in page
    last = max(r.get("last_verified") or r["first_seen"] for r in open_roles())
    assert f"Última actualización del tablero: {B.format_date_es(last)}" in page
    assert 'href="/feed.xml"' in page
    # El feed es XML válido, con los roles nuevos y las últimas guías.
    feed = (out / "feed.xml").read_text(encoding="utf-8")
    root = ET.fromstring(feed)
    assert root.tag == "rss"
    channel = root.find("channel")
    assert channel.find("title").text == "TrabajaIA — Novedades"
    items = channel.findall("item")
    assert len(items) >= 5  # roles nuevos de la ventana + últimas guías; sin total fijo
    links = [i.find("link").text for i in items]
    assert any("/empleos/" in link for link in links)
    assert all("https://trabajaia.com/" in link for link in links)
    # Fechas en RFC 2822 y en orden cronológico descendente.
    from email.utils import parsedate_to_datetime

    pub_dates = [parsedate_to_datetime(i.find("pubDate").text) for i in items]
    assert all(pub.tzinfo is not None for pub in pub_dates)
    assert pub_dates == sorted(pub_dates, reverse=True)
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert (out / "novedades" / "index.html").is_file() and "/novedades/" not in sitemap


def test_rss_por_area(tmp_path):
    """RSS por área (T-RSS, 3 dic 2026): un feed por área con TODOS sus
    roles abiertos (no solo los nuevos), ordenados por first_seen
    descendente, enlazado desde la página del área (visible + autodiscovery
    en el head). El feed general sigue igual (16 ítems) y los feeds por
    área no entran al sitemap ni suman páginas HTML, como /feed.xml."""
    import xml.etree.ElementTree as ET

    from email.utils import parsedate_to_datetime

    out = tmp_path / "site"
    B.build_site(out)
    roles = load("roles.json")
    platforms = load("platforms.json")
    active_ids = {
        p["id"]
        for p in platforms
        if p["status"] == "active" and p["mexico_eligible"] is not False
    }
    open_roles = [
        r
        for r in roles
        if r["status"] == "open" and (r["mexico_eligible"] or str(r.get("location","")).startswith("Remoto · ")) and r["platform_id"] in active_ids
    ]
    areas = sorted({r["type"] for r in open_roles})
    assert len(areas) >= 8
    for ctype in areas:
        slug = B.slugify(ctype)
        page = (out / "categorias" / f"{slug}.html").read_text(encoding="utf-8")
        assert f'href="/categorias/{slug}/feed.xml"' in page  # enlace visible
        assert f'title="TrabajaIA — {ctype}"' in page  # autodiscovery en el head
        feed = (out / "categorias" / slug / "feed.xml").read_text(encoding="utf-8")
        root = ET.fromstring(feed)
        assert root.tag == "rss"
        channel = root.find("channel")
        assert channel.find("title").text == f"TrabajaIA — {ctype}"
        assert channel.find("link").text == f"https://trabajaia.com/categorias/{slug}"
        assert "elegibles desde México" in channel.find("description").text
        expected = sorted(
            [r for r in open_roles if r["type"] == ctype],
            key=lambda r: (r["first_seen"], r["id"]),
            reverse=True,
        )
        items = channel.findall("item")
        assert len(items) == len(expected)
        links = [i.find("link").text for i in items]
        assert links == [f"https://trabajaia.com/empleos/{r['id']}/" for r in expected]
        pub_dates = [parsedate_to_datetime(i.find("pubDate").text) for i in items]
        assert all(pub.tzinfo is not None for pub in pub_dates)
        assert pub_dates == sorted(pub_dates, reverse=True)
    feed = (out / "feed.xml").read_text(encoding="utf-8")
    assert len(ET.fromstring(feed).find("channel").findall("item")) >= 5
    # Los feeds por área no entran al sitemap (como /feed.xml).
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "feed.xml" not in sitemap


def test_academia_indice_y_seis_modulos(tmp_path):
    """Academia v1 (3 dic 2026): índice /academia/ + 6 módulos, cada uno
    con dificultad y tiempo estimado; enlazada desde el menú, el pie y la home."""
    out = tmp_path / "site"
    B.build_site(out)
    index = (out / "academia" / "index.html").read_text(encoding="utf-8")
    assert "<title>Academia: prepárate para los assessments — TrabajaIA</title>" in index
    assert "6 módulos publicados" in index
    slugs = [
        "como-leer-una-rubrica-de-evaluacion",
        "como-pasar-un-assessment-de-entrenamiento-de-ia",
        "que-es-un-golden-response-y-como-escribirlo",
        "python-basico-para-evaluar-codigo",
        "revision-de-codigo-que-miran-los-evaluadores",
        "errores-comunes-al-postularse",
    ]
    for slug in slugs:
        assert f'href="/academia/{slug}"' in index
        page = (out / "academia" / f"{slug}.html").read_text(encoding="utf-8")
        assert 'href="/academia/"' in page  # breadcrumb + pie del módulo
        assert "min de lectura" in page
        assert 'class="badge badge--' in page
        assert "Más módulos de la Academia" in page
        assert "Compartir:" in page
    # Orden pedagógico en el índice: rúbrica, assessment, golden,
    # Python, revisión de código, errores.
    posiciones = [index.index(f'href="/academia/{s}"') for s in slugs]
    assert posiciones == sorted(posiciones)
    # En el sitemap: índice + 6 módulos.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert (out / "academia" / "index.html").is_file() and "/academia/" not in sitemap
    for slug in slugs:
        assert f"/academia/{slug}" not in sitemap
    # Enlazada desde la home y el menú (pie simple 19 dic: fuera del pie).
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/academia/"' in home
    assert "Ir a la Academia" in home
    home_header = home.split("<header", 1)[1].split("</header>", 1)[0]
    assert 'href="/academia/"' not in home_header  # nav simple 19 dic
    assert 'href="/academia/"' not in home.split("<footer", 1)[1]


def test_load_modules_rechaza_dificultad_tiempo_y_orden(tmp_path):
    """El loader de la Academia rechaza dificultad inválida, tiempo
    ausente y orden duplicado; un módulo válido pasa."""
    import textwrap

    base = textwrap.dedent('''\
        ---
        title: "Módulo de prueba"
        slug: "{slug}"
        description: "Descripción corta."
        date: 2026-12-03
        author: Cassiel
        platform: null
        tags: ["prueba"]
        dificultad: {dificultad}
        tiempo_min: {tiempo}
        orden: {orden}
        ---

        Cuerpo del módulo.
        ''')
    d = tmp_path / "academia"
    d.mkdir()
    (d / "modulo-bueno.md").write_text(
        base.format(slug="modulo-bueno", dificultad="media", tiempo="5", orden="1"),
        encoding="utf-8",
    )
    modules, errors = B.load_modules(d, set())
    assert errors == []
    assert [m["slug"] for m in modules] == ["modulo-bueno"]
    assert modules[0]["tiempo_min"] == 5
    assert modules[0]["orden"] == 1
    (d / "modulo-malo.md").write_text(
        base.format(slug="modulo-malo", dificultad="difícil", tiempo="0", orden="1"),
        encoding="utf-8",
    )
    _, errors = B.load_modules(d, set())
    assert any("dificultad" in e for e in errors)
    assert any("tiempo_min" in e for e in errors)
    assert any("orden" in e for e in errors)


def test_academia_cifras_de_paga_salen_del_catalogo():
    """Regla dura: ninguna cifra de paga inventada en la Academia.
    Cada cantidad con $ (incluidos los extremos de un rango $A–B) tiene
    que aparecer en la paga de algún rol o en el rango de alguna plataforma."""
    import re

    def pay_numbers(text):
        nums = set(re.findall(r"\$([\d,]+)", text))
        nums |= set(re.findall(r"–\s*\$?([\d,]+)", text))
        return nums

    roles = load("roles.json")
    platforms = load("platforms.json")
    catalogo = set()
    for r in roles:
        catalogo |= pay_numbers(r.get("pay") or "")
    for p in platforms:
        catalogo |= pay_numbers(p.get("pay_range", ""))
    assert catalogo, "el catálogo no tiene cifras de paga"
    for path in sorted((REPO / "data" / "academia").glob("*.md")):
        body = path.read_text(encoding="utf-8").split("---", 2)[2]
        fuera = pay_numbers(body) - catalogo
        assert fuera == set(), f"{path.name}: cifras fuera del catálogo: {sorted(fuera)}"


def test_academia_modulos_enlazan_al_catalogo():
    """Cada módulo enlaza al menos a un rol, plataforma o guía real
    (nada de módulos huérfanos): el test global de enlaces rotos ya
    verifica que esos enlaces resuelvan."""
    for path in sorted((REPO / "data" / "academia").glob("*.md")):
        body = path.read_text(encoding="utf-8")
        assert (
            "https://trabajaia.com/empleos/" in body
            or "https://trabajaia.com/plataformas/" in body
            or "https://trabajaia.com/guias/" in body
        ), f"{path.name}: sin enlaces al catálogo"


def test_academia_sin_certificado_ni_garantias(tmp_path):
    """Academia v1.1 (3 dic 2026, pedido de Cassiel): la Academia nunca
    promete certificación ni contratación. El aviso está en el índice
    y en el módulo de errores comunes."""
    out = tmp_path / "site"
    B.build_site(out)
    index = (out / "academia" / "index.html").read_text(encoding="utf-8")
    assert "no hay certificado" in index
    assert "no hay garantía de contratación ni de paga" in index
    errores = (REPO / "data" / "academia" / "errores-comunes-al-postularse.md").read_text(
        encoding="utf-8"
    )
    assert "no da certificado" in errores
    assert "No hay garantía de contratación ni de paga" in errores


def test_build_paginas_por_pais(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    mexico = (out / "mexico" / "index.html").read_text(encoding="utf-8")
    assert "<title>Trabajos de entrenamiento de IA en México — TrabajaIA</title>" in mexico
    mx_roles = [r for r in open_roles() if r["location"] == "Remoto"]
    assert f"{len(mx_roles)} roles abiertos verificados" in mexico
    assert "Plataformas verificadas en México" in mexico
    # Roles específicos por país (AnyoneAI CO/AR/PE/EC): aparecen en su
    # país con referido y NO inflan México.
    for slug, pais in (("colombia", "Colombia"), ("argentina", "Argentina"),
                       ("peru", "Perú"), ("ecuador", "Ecuador")):
        page = (out / slug / "index.html").read_text(encoding="utf-8")
        n = len([r for r in open_roles()
                 if r["location"] == f"Remoto · {pais}"])
        assert n >= 1 and f"{n} roles abiertos verificados" in page, slug
        assert "AnyoneAI" in page
    chile = (out / "chile" / "index.html").read_text(encoding="utf-8")
    assert "Aún no tenemos roles con elegibilidad verificada para Chile." in chile
    paises = (out / "paises" / "index.html").read_text(encoding="utf-8")
    assert 'href="/mexico/"' in paises and 'href="/ecuador/"' in paises
    assert f"{len(mx_roles)} roles verificados" in paises
    assert "Próximamente — aún sin roles verificados" in paises
    assert 'href="/mexico/#que-esperar"' in paises
    # Países con roles + índice al sitemap; Chile (sin roles) no.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    for slug in ("mexico", "colombia", "argentina", "peru", "ecuador"):
        assert f"/{slug}/" in sitemap, slug
    assert "/paises/" in sitemap
    assert "/chile/" not in sitemap


def test_mexico_profunda_que_esperar(tmp_path):
    """T-MX: /paises/mexico/ es la página profunda (qué esperar, cobro,
    impuestos, español mexicano, FAQ) y los demás países no llevan extra."""
    out = tmp_path / "site"
    B.build_site(out)
    mexico = (out / "mexico" / "index.html").read_text(encoding="utf-8")
    assert "Qué esperar trabajando desde México" in mexico
    assert "no asesoría fiscal" in mexico
    assert "consulta a un contador" in mexico
    # Cobro: tabla con medios y frecuencias documentadas, sin cifras.
    assert "guias/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos" in mexico
    assert "outlier.ai/faq" in mexico
    for row in ("Mercor", "Outlier", "Babel Audio", "Prolific"):
        assert row in mexico
    assert "cada martes" in mexico
    # Español mexicano: los 5 roles que lo piden explícitamente.
    for rid in (
        "mexican-spanish-linguistic-expert-mercor",
        "spanish-audio-recording-expert-mexico-micro1",
        "spanish-bilingual-expert-mexico-micro1",
        "android-ai-evaluator-spanish-mexico-outlier",
        "quality-assurance-rater-spanish-speakers-in-mexico-telus",
    ):
        assert f"/empleos/{rid}/" in mexico
    # FAQ propia de la página.
    for q in (
        "¿Puedo trabajar entrenando IA desde México?",
        "¿Cómo me pagan?",
        "¿Necesito RFC para empezar?",
        "¿Piden español de México o sirve el español neutro?",
        "¿Cuánto se gana?",
    ):
        assert q in mexico
    # Meta descripción enriquecida (≤160 caracteres).
    meta = mexico.split('name="description" content="', 1)[1].split('"', 1)[0]
    assert "SAT/RESICO" in meta
    assert len(meta) <= 160
    # Colombia SÍ lleva contenido extra desde el 5 dic 2026 (ítem 6):
    # "Qué esperar trabajando desde Colombia", sin cifras de paga
    # (la ausencia de "$" se verifica a nivel de archivo en
    # test_mexico_profunda_sin_cifras_de_paga).
    colombia = (out / "colombia" / "index.html").read_text(encoding="utf-8")
    assert "Qué esperar trabajando desde Colombia" in colombia
    # Meta descripción genérica para Colombia (SAT/RESICO es solo México).
    colombia_meta = colombia.split('name="description" content="', 1)[1].split('"', 1)[0]
    assert "SAT/RESICO" not in colombia_meta
    assert len(colombia_meta) <= 160


def test_mexico_profunda_sin_cifras_de_paga(tmp_path):
    """T-MX: el contenido de país nunca introduce cifras de paga: esas
    salen solo de roles.json/platforms.json."""
    extra = (B.DATA_DIR / "countries" / "mexico.md").read_text(encoding="utf-8")
    assert "$" not in extra
    colombia_extra = (B.DATA_DIR / "countries" / "colombia.md").read_text(encoding="utf-8")
    assert "$" not in colombia_extra
    assert "Qué esperar trabajando desde Colombia" in B.load_country_extra("colombia")
    assert "Qué esperar" in B.load_country_extra("mexico")


def test_guia_cobros_enlaza_pagina_mexico(tmp_path):
    """T-MX: la guía de cobros enlaza a la página de México y lleva
    fecha de actualización."""
    out = tmp_path / "site"
    B.build_site(out)
    guia = (
        out / "guias" / "como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos.html"
    ).read_text(encoding="utf-8")
    assert 'href="https://trabajaia.com/mexico/"' in guia
    assert "Actualizado el" in guia


def test_build_pagina_de_rol_y_guia_llevan_compartir(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    # Loop 20 dic: compartir compacto en una línea, no tres botones
    # grandes antes del detalle; Aplicar sigue protagonista.
    assert 'class="job-share" role="group" aria-label="Compartir esta vacante"' in page
    assert "Compartir por WhatsApp</a>" not in page
    assert page.index("Aplicar en") < page.index('class="job-share"') < page.index("La vacante de un vistazo")
    assert "wa.me/?text=" in page
    assert "t.me/share/url?url=" in page
    assert "trabajaia.com%2Fempleos%2Frubrics-expert-generalist-mercor%2F" in page
    # Loop 20 dic 15:57: copiar enlace interno con UTM propio, 44px.
    assert 'data-copy-link' in page and 'Copiar enlace' in page
    css = (out / "main.css").read_text(encoding="utf-8")
    assert "height: 44px" in css.split(".job-share-control {")[1][:200]
    assert 'data-copy-link="https://trabajaia.com/empleos/rubrics-expert-generalist-mercor/?utm_source=copy_link' in page
    first_post = sorted(B.POSTS_DIR.glob("*.md"))[0]
    slug = first_post.name.removesuffix(".md")
    guide = (out / "guias" / f"{slug}.html").read_text(encoding="utf-8")
    assert "wa.me/?text=" in guide
    assert "t.me/share/url?url=" in guide
    assert f"trabajaia.com%2Fguias%2F{slug}" in guide


def test_build_empleos_tiene_orden_y_contador(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    # Selector de orden con las tres opciones (P1-11).
    assert '<select id="sort-roles" name="orden">' in page
    assert '<option value="paga">Mayor paga</option>' in page
    assert '<option value="recientes">Más recientes</option>' in page
    assert '<option value="faciles">Más fáciles</option>' in page
    # Lista plana donde el JS coloca las tarjetas ordenadas.
    assert '<div id="roles-sorted" class="ledger" hidden></div>' in page
    # Contador de resultados (ya existía: se actualiza con los filtros).
    assert 'id="roles-counter"' in page
    roles = open_roles()
    n = len(roles)
    mx = sum(1 for r in roles if r["mexico_eligible"] is True)
    assert f"Mostrando {n} de {n} roles" in page
    assert f"{mx} de {n} vacantes abiertas en este listado figuran como elegibles desde México" in page

    en_platform_ids = {p["id"] for p in load("platforms.json") if B.is_en_ready_platform(p)}
    en_roles = [r for r in roles if r["platform_id"] in en_platform_ids and B.is_en_ready_role(r)]
    en_total = len(en_roles)
    en_mx = sum(1 for r in en_roles if r["mexico_eligible"] is True)
    en_page = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    assert f"Showing {en_total} of {en_total} roles" in en_page
    assert f"{en_mx} of {en_total} open roles on this page are listed as eligible from Mexico" in en_page


def test_build_empleos_tiene_filtros_colapsables(tmp_path):
    # Mobile-first 3 dic 2026: botón «Filtros» de marca con contador de
    # filtros activos y panel desplegable (colapsado en móvil, abierto
    # en escritorio). El formulario y sus hooks no cambian.
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert 'id="filters-toggle"' in page
    assert 'aria-controls="roles-filters"' in page
    assert 'aria-expanded=' in page
    assert 'id="filters-count"' in page
    assert 'class="btn btn--accent filters-toggle"' in page
    assert 'id="roles-filters"' in page
    en_page = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    assert 'id="filters-toggle"' in en_page
    assert 'aria-controls="roles-filters"' in en_page
    assert 'id="filters-count"' in en_page
    assert ">Filters<" in en_page
    # El CSS solo colapsa el panel en móvil (<768 px): en escritorio
    # sigue visible aunque lleve la clase.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".filters.filters--collapsed" in css
    assert "@media (max-width: 767px)" in css
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "filters--collapsed" in js
    assert "filters-count" in js


def test_filtro_paga_minima_en_empleos(tmp_path):
    # T-FILT 3 dic 2026: grupo "Paga mínima" visible en /empleos/ y
    # /en/jobs/, con las mismas opciones y la nota honesta que avisa
    # que los roles sin paga publicada no aparecen con el filtro activo.
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert 'data-filter="minimo"' in page
    assert "<legend>Paga mínima por hora</legend>" in page
    for value in ("10", "15", "20", "30"):
        assert f'value="{value}"' in page
    assert "Desde $10/hora" in page
    assert "Desde $30/hora" in page
    assert 'id="minpay-note"' in page
    en_page = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    assert 'data-filter="minimo"' in en_page
    assert "<legend>Minimum pay per hour</legend>" in en_page
    assert "From $10/hr" in en_page
    assert "From $30/hr" in en_page
    assert 'id="minpay-note"' in en_page
    # El JS acepta las 4 opciones visibles + el 40 del recomendador, y
    # la nota honesta existe en ambos idiomas.
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert 'MINPAY_OPTIONS = ["10", "15", "20", "30", "40"]' in js
    assert "meetsMinPay(role.payTop, minimum)" in js
    assert "minPayNote:" in js
    assert "Los roles sin paga publicada no aparecen con este filtro." in js
    assert "Roles without posted pay do not appear with this filter." in js
    assert "minpay-note" in js
    # El CSS de la nota existe (mismo tratamiento que las demás notas).
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".filter-note {" in css
    # Conteos derivados del catálogo con la semántica del filtro
    # (tope del rango >= mínimo; sin paga publicada no aparece).
    tops = [B.parse_pay_top(r.get("pay")) for r in open_roles()]
    paid_tops = [t for t in tops if t is not None]
    assert 0 < len(paid_tops) <= len(tops)
    counts = {m: sum(1 for t in paid_tops if t >= m) for m in (10, 15, 20, 30, 40)}
    assert counts[10] >= counts[15] >= counts[20] >= counts[30] >= counts[40] > 0


def test_filtro_paga_minima_nodo(tmp_path):
    # El predicado real del build (window.__trabajaiaMinPay) con los
    # topes reales del catálogo: semántica + conteos.
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    tops = [B.parse_pay_top(r.get("pay")) for r in open_roles()]
    harness = Path(__file__).resolve().parent / "fixtures" / "minpay_filter.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js"), json.dumps(tops)],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Paga mínima OK" in run.stdout
    paid_tops = [t for t in tops if t is not None]
    expected = "Counts: " + " ".join(
        f"{m}={sum(1 for t in paid_tops if t >= m)}" for m in (10, 15, 20, 30, 40))
    assert expected in run.stdout


def test_filtro_sin_experiencia_en_empleos(tmp_path):
    # T-NOEXP 3 dic 2026: grupo "Sin experiencia" visible en /empleos/ y
    # /en/jobs/, con la nota honesta que avisa que solo aparecen los roles
    # documentados como que no piden título ni experiencia previa.
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert 'data-filter="sin_experiencia"' in page
    assert "<legend>Sin experiencia</legend>" in page
    assert "Solo sin experiencia" in page
    assert 'id="noexp-note"' in page
    en_page = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    assert 'data-filter="sin_experiencia"' in en_page
    assert "<legend>No experience</legend>" in en_page
    assert "No experience only" in en_page
    assert 'id="noexp-note"' in en_page
    # El JS registra el campo en filterFields y la nota existe en ambos idiomas.
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert 'sin_experiencia: "sinExperiencia"' in js
    assert "noexpNote:" in js
    assert "no documentan sus requisitos" in js
    assert "do not document their requirements" in js
    assert "noexp-note" in js
    # La nota enlaza la guía (en español en ambos idiomas, como las demás guías),
    # en su forma canónica sin barra final (como enlaza el índice de guías).
    # En el archivo la comilla va escapada (\"), así se lee el literal.
    assert '/guias/como-postularse-sin-experiencia\\">' in js
    # Las tarjetas llevan el dato: 5 verdaderos (los del Nivel 1 de la guía
    # de niveles) y 12 falsos; el de grabación de voz de micro1 es sencillo
    # pero sus requisitos no están documentados, así que queda fuera.
    n_sin = sum(1 for r in open_roles() if r.get("sin_experiencia"))
    assert page.count('data-sin-experiencia="true"') == n_sin
    assert page.count('data-sin-experiencia="false"') == len(open_roles()) - n_sin
    roles = load("roles.json")
    assert [r["id"] for r in roles if r.get("sin_experiencia")] == [
        "quality-assurance-rater-spanish-speakers-in-mexico-telus",
        "android-ai-evaluator-spanish-mexico-outlier",
        "mexican-spanish-linguistic-expert-mercor",
        "generalist-for-queries-testing-vision-mercor",
        "spanish-linguistic-expert-mercor",
    ]
    audio = next(r for r in roles if r["id"] == "spanish-audio-recording-expert-mexico-micro1")
    assert not audio.get("sin_experiencia")
    # El esquema acepta el campo booleano y rechaza un valor no booleano.
    assert B.validate_jsonschema(roles, REPO / "data/schemas/roles.schema.json", "roles.json") == []
    bad = [dict(roles[0], sin_experiencia="sí")]
    assert B.validate_jsonschema(bad, REPO / "data/schemas/roles.schema.json", "roles.json") != []
    # La guía existe, es válida y su imagen también.
    guide = (out / "guias" / "como-postularse-sin-experiencia.html").read_text(encoding="utf-8")
    assert "Cómo postularse sin experiencia" in guide
    assert "Mexican Spanish Linguistic Expert" in guide
    assert "no está en el filtro" in guide


def test_compat_score_puro():
    # Top 8, 3 dic 2026: la puntuación de referencia (Python) con los
    # mismos casos que el harness Node (tests/fixtures/compat_score.js).
    # +30 área, +20 sin experiencia con flag, dificultad = filtro duro.
    espanol_sin_exp = {"type": "Evaluación en español", "difficulty": "sencilla", "sin_experiencia": True}
    finanzas_media = {"type": "Finanzas / contabilidad", "difficulty": "media", "sin_experiencia": None}
    rubricas_alta = {"type": "Rúbricas / evaluación", "difficulty": "alta", "sin_experiencia": None}
    assert B.compat_score(espanol_sin_exp, "Evaluación en español", True, "alta") == 50
    # Sin flag no suma, pero tampoco se excluye: la ausencia del flag no
    # significa que el rol exija experiencia.
    assert B.compat_score(finanzas_media, "Evaluación en español", True, "alta") == 0
    assert B.compat_score(rubricas_alta, None, False, "sencilla") is None
    assert B.compat_score(espanol_sin_exp, None, False, "alta") == 0
    assert B.compat_label(50) == ("Encaja con tu perfil", "compat-label--alta")
    assert B.compat_label(30) == ("Te puede encajar", "compat-label--media")
    assert B.compat_label(0) == ("Fuera de tu área", "compat-label--baja")
    # Razones: solo hechos documentados; el rol sin flag avisa que no
    # está documentado si exige experiencia, no lo afirma.
    assert B.compat_reasons(espanol_sin_exp, "Evaluación en español", True) == [
        ("area", "De tu área: Evaluación en español"),
        ("noexp", "Marcado como apto sin experiencia"),
    ]
    assert B.compat_reasons(finanzas_media, "Finanzas / contabilidad", True) == [
        ("area", "De tu área: Finanzas / contabilidad"),
        ("noexp-unknown", "No documentado si exige experiencia: revisa la ficha del rol"),
    ]


def test_simulador_contar_palabras():
    # Top 9, 3 dic 2026: el conteo que muestra la página (brevedad <100).
    assert B.simulador_contar_palabras(B.SIMULADOR_TEXTO["es"]) == 61
    assert B.simulador_contar_palabras(B.SIMULADOR_TEXTO["en"]) == 57
    for lang in ("es", "en"):
        buena, mala = B.SIMULADOR_RESPUESTAS[lang]
        assert B.simulador_contar_palabras(buena["texto"]) < 100
        assert B.simulador_contar_palabras(mala["texto"]) < 100
    assert B.simulador_contar_palabras(B.SIMULADOR_RESPUESTAS["es"][0]["texto"]) == 53
    assert B.simulador_contar_palabras(B.SIMULADOR_RESPUESTAS["es"][1]["texto"]) == 41
    assert B.simulador_contar_palabras("") == 0
    assert B.simulador_contar_palabras("  dos   palabras\n") == 2


def test_simulador_evaluar_rubrica():
    # Top 9: mismos casos que el harness Node (tests/fixtures/simulador.js).
    # La buena cumple los 3 criterios; la mala falla fidelidad y cobertura
    # pero cumple brevedad: los criterios no se compensan.
    assert B.simulador_evaluar_rubrica(
        "respuesta-buena", {"fidelidad": True, "cobertura": True, "brevedad": True}
    ) == {"fidelidad": True, "cobertura": True, "brevedad": True}
    assert B.simulador_evaluar_rubrica(
        "respuesta-mala", {"fidelidad": False, "cobertura": False, "brevedad": True}
    ) == {"fidelidad": True, "cobertura": True, "brevedad": True}
    assert B.simulador_evaluar_rubrica(
        "respuesta-mala", {"fidelidad": True, "cobertura": True, "brevedad": True}
    ) == {"fidelidad": False, "cobertura": False, "brevedad": True}
    # Sin elegir un criterio, no coincide con lo esperado.
    assert B.simulador_evaluar_rubrica("respuesta-buena", {}) == {
        "fidelidad": False, "cobertura": False, "brevedad": False,
    }


def test_simulador_tarjetas_solo_datos_documentados():
    # Top 9: cada tarjeta clasifica ítems reales de platforms.json; los
    # índices existen, la fuente existe y la guía enlazada existe en ES y EN.
    platforms = {p["id"]: p for p in load("platforms.json")}
    posts_es = {p.stem for p in (REPO / "data" / "posts").glob("*.md")}
    posts_en = {p.stem for p in (REPO / "data" / "posts_en").glob("*.md")}
    assert len(B.SIMULADOR_TARJETAS) == 8
    for platform_id, fuente, proceso_idx, evalua_idx, consejos_idx, guia in B.SIMULADOR_TARJETAS:
        platform = platforms[platform_id]
        items = platform.get(fuente) or []
        items_en = platform.get(f"{fuente}_en") or []
        assert items, f"{platform_id} sin {fuente}"
        assert len(items_en) == len(items), f"{platform_id}: {fuente}_en incompleto"
        for idx in list(proceso_idx or []) + list(evalua_idx) + list(consejos_idx):
            assert 0 <= idx < len(items), f"{platform_id}: índice {idx} fuera de {fuente}"
        slug = guia or platform.get("test_prep_guide")
        assert slug in posts_es, f"guía ES inexistente: {slug}"
        assert slug in posts_en, f"guía EN inexistente: {slug}"


def test_mapa_compatibilidad_paginas(tmp_path):
    # Top 8, 3 dic 2026: /compatibilidad/ y /en/compatibility/ con las 3
    # preguntas, los 17 roles abiertos y el semáforo de cada uno.
    out = tmp_path / "site"
    B.build_site(out)
    roles = open_roles()
    page = (out / "compatibilidad" / "index.html").read_text(encoding="utf-8")
    en_page = (out / "en" / "compatibility" / "index.html").read_text(encoding="utf-8")
    en_roles = [r for r in roles if B.is_en_ready_role(r)]
    for body, body_roles in ((page, roles), (en_page, en_roles)):
        assert body.count('class="compat-item"') == len(body_roles)
        assert 'data-question="experiencia"' in body
        assert 'data-question="area"' in body
        assert 'data-question="dificultad"' in body
        assert body.count("semaforo-badge--") == len(body_roles)
        assert "No predice que te contraten" in body or "does not predict" in body
        for role in body_roles:
            assert f"/empleos/{role['id']}/" in body or f"/en/jobs/{role['id']}/" in body
    n_sin = sum(1 for r in roles if r.get("sin_experiencia"))
    n_sin_en = sum(1 for r in en_roles if r.get("sin_experiencia"))
    assert page.count("Marcado como apto sin experiencia") == n_sin
    assert page.count("No documentado si exige experiencia") == len(roles) - n_sin
    assert en_page.count("Marked as suitable with no experience") == n_sin_en
    assert en_page.count("Not documented whether it requires experience") == len(en_roles) - n_sin_en
    # Sin JS el orden es por tope de paga: primero el rol de mayor tope.
    top_role = max(roles, key=lambda r: B.parse_pay_top(r.get("pay")) or 0)
    first = page.index('class="compat-item"')
    assert top_role["id"] in page[first:first + 1200]
    # Sitemap, hreflang, menú, pie y cruce desde la calculadora.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/compatibilidad/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/compatibility/</loc>" not in sitemap
    assert 'hreflang="en" href="https://trabajaia.com/en/compatibility/"' in page
    assert 'hreflang="es" href="https://trabajaia.com/compatibilidad/"' in en_page
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/compatibilidad/"' in home
    assert "https://trabajaia.com/en/compatibility/" not in sitemap  # pie simple: fuera de home EN
    assert 'href="/compatibilidad/"' in (out / "calculadora" / "index.html").read_text(encoding="utf-8")
    assert 'href="/en/compatibility/"' in (out / "en" / "calculator" / "index.html").read_text(encoding="utf-8")
    # Sin promesas de contratación ni probabilidades inventadas.
    for body in (page, en_page):
        assert "probabilidad" not in body.lower()
        assert "garantizado" not in body.lower() or "no garantizado" in body.lower()
        assert "seguro que te contratan" not in body.lower()


def test_mapa_compatibilidad_nodo(tmp_path):
    # El predicado real del build (window.__trabajaiaCompat) con los
    # mismos casos que test_compat_score_puro.
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "compat_score.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Compatibilidad OK" in run.stdout


def test_simulador_paginas(tmp_path):
    # Top 9, 3 dic 2026: /simulador/ y /en/simulator/ con las 3 secciones,
    # el disclaimer, las 8 tarjetas y los cruces (menú, pie, Academia,
    # calculadora).
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "simulador" / "index.html").read_text(encoding="utf-8")
    en_page = (out / "en" / "simulator" / "index.html").read_text(encoding="utf-8")
    for body in (page, en_page):
        # Las 3 secciones + disclaimer + marca de ejemplo de práctica.
        assert 'id="titulo-rubrica"' in body
        assert 'id="titulo-golden"' in body
        assert 'id="titulo-entrevista"' in body
        assert "Practicar no garantiza que te seleccionen" in body or "does not guarantee you will be selected" in body
        assert body.count('<span class="sim-badge">Ejemplo de práctica</span>') == 3 or body.count('<span class="sim-badge">Practice example</span>') == 3
        assert "NO es el examen real" in body or "NOT the real test" in body
        # Ejercicio A: texto, rúbrica, 2 respuestas con conteo y botones.
        assert 'id="simulador-rubrica"' in body
        assert body.count('class="sim-respuesta"') == 2
        assert body.count('data-criterio="fidelidad"') == 2
        assert body.count('data-criterio="cobertura"') == 2
        assert body.count('data-criterio="brevedad"') == 2
        assert "53 palabras" in body or "49 words" in body
        assert "41 palabras" in body or "41 words" in body
        # Ejercicio B: textarea + 5 puntos + ejemplo mala vs. buena.
        assert 'id="simulador-golden-texto"' in body
        assert body.count('class="sim-check"') == 5
        assert "Primero anota todo lo que ganas" in body or "First write down everything you earn" in body
        assert "Hacer un presupuesto es muy importante" in body or "Making a budget is very important" in body
        # Sección C: 8 tarjetas, una por plataforma documentada.
        assert body.count('class="sim-card"') == 8
        for platform_id in ("mercor", "alignerr", "micro1", "terac", "anyoneai", "outlier", "dataannotation", "remoexperts"):
            assert f'data-platform="{platform_id}"' in body
        # Aviso honesto de proceso no documentado, sin inventar escenario.
        assert "Proceso no documentado" in body or "Undocumented process" in body
        assert "TELUS" in body and "Handshake" in body
        # Sin promesas de contratación ni probabilidades inventadas.
        assert "probabilidad" not in body.lower()
        assert "garantizado" not in body.lower() or "no garantizado" in body.lower()
        assert "seguro que te contratan" not in body.lower()
        assert "te seleccionen" in body.lower() or "you will be selected" in body.lower()
    # Guías enlazadas: las 8, en su idioma.
    for slug in ("como-postular-a-mercor-desde-mexico", "como-es-la-entrevista-de-alignerr",
                 "como-es-la-entrevista-de-micro1-con-zara", "guia-terac-anotacion-finanzas",
                 "guia-anyoneai-finanzas-contabilidad",
                 "comparativa-roles-sencillos-outlier-dataannotation-telus",
                 "guia-dataannotation-starter-assessment", "guia-remoexperts-examen-entrada"):
        assert f"/guias/{slug}/" in page
        assert f"/en/guides/{slug}/" in en_page
    # Sitemap, hreflang, menú, pie y cruces desde Academia y calculadora.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/simulador/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/simulator/</loc>" not in sitemap
    assert 'hreflang="en" href="https://trabajaia.com/en/simulator/"' in page
    assert 'hreflang="es" href="https://trabajaia.com/simulador/"' in en_page
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/simulador/"' in home
    assert "https://trabajaia.com/en/simulator/" not in sitemap
    academia = (out / "academia" / "index.html").read_text(encoding="utf-8")
    assert 'href="/simulador/"' in academia
    assert 'href="/simulador/"' in (out / "calculadora" / "index.html").read_text(encoding="utf-8")
    assert 'href="/en/simulator/"' in (out / "en" / "calculator" / "index.html").read_text(encoding="utf-8")


def test_saturacion_por_plataforma_puro():
    # Índice de saturación: orden por roles abiertos desc, desempate por
    # rol más reciente; nuevos = first_seen dentro de los últimos 30 días
    # (el día del corte incluido); plataformas sin roles al final, con
    # ultimo_rol y dias_desde_ultimo en None.
    hoy = _date(2026, 12, 4)
    platforms = [
        {"id": "a", "name": "A"},
        {"id": "b", "name": "B"},
        {"id": "c", "name": "C"},
        {"id": "d", "name": "D"},
        {"id": "e", "name": "E"},
    ]

    def rol(pid, first_seen):
        return {"platform_id": pid, "status": "open", "first_seen": first_seen}

    roles = [
        rol("a", "2026-12-03"), rol("a", "2026-11-20"), rol("a", "2026-11-03"),
        rol("b", "2026-12-01"), rol("b", "2026-11-25"),
        rol("c", "2026-12-03"), rol("c", "2026-11-30"),
        rol("e", "2026-11-04"),
    ]
    filas = B.saturacion_por_plataforma(platforms, roles, today=hoy)
    assert [f["platform"]["id"] for f in filas] == ["a", "c", "b", "e", "d"]
    por_id = {f["platform"]["id"]: f for f in filas}
    assert por_id["a"]["roles_abiertos"] == 3
    assert por_id["a"]["nuevos_30d"] == 2  # el del 2026-11-03 queda fuera
    assert por_id["a"]["ultimo_rol"] == "2026-12-03"
    assert por_id["a"]["dias_desde_ultimo"] == 1
    assert por_id["c"]["roles_abiertos"] == 2  # empate con B, más reciente
    assert por_id["b"]["dias_desde_ultimo"] == 3
    assert por_id["e"]["nuevos_30d"] == 1  # justo en el corte (hoy - 30 días)
    assert por_id["e"]["dias_desde_ultimo"] == 30
    assert por_id["d"]["roles_abiertos"] == 0
    assert por_id["d"]["nuevos_30d"] == 0
    assert por_id["d"]["ultimo_rol"] is None
    assert por_id["d"]["dias_desde_ultimo"] is None


def test_saturacion_dias_label():
    assert B.saturacion_dias_label(None) == "—"
    assert B.saturacion_dias_label(0) == "Hoy"
    assert B.saturacion_dias_label(0, "en") == "Today"
    assert B.saturacion_dias_label(1) == "Hace 1 día"
    assert B.saturacion_dias_label(1, "en") == "1 day ago"
    assert B.saturacion_dias_label(5) == "Hace 5 días"
    assert B.saturacion_dias_label(5, "en") == "5 days ago"


def test_indice_saturacion_paginas(tmp_path):
    # Índice de saturación, 4 dic 2026: /saturacion/ y /en/saturation/
    # con una fila por plataforma activa, orden del helper, enlaces a
    # ficha y a roles, ventana de observación y avisos de honestidad.
    out = tmp_path / "site"
    B.build_site(out)
    roles = [r for r in load("roles.json") if r.get("status") == "open"]
    platforms = load("platforms.json")
    hoy = B.hoy_mexico()
    page = (out / "saturacion" / "index.html").read_text(encoding="utf-8")
    en_page = (out / "en" / "saturation" / "index.html").read_text(encoding="utf-8")
    # El orden de filas del HTML es el del helper puro.
    esperado = B.saturacion_por_plataforma(platforms, roles, today=hoy)
    orden_html = re.findall(r'<tr data-platform="([^"]+)">', page)
    assert orden_html == [f["platform"]["id"] for f in esperado]
    assert re.findall(r'<tr data-platform="([^"]+)">', en_page) == orden_html
    assert len(orden_html) == len(platforms)
    # Resumen y ventana, calculados desde los datos reales.
    n_con_roles = sum(1 for f in esperado if f["roles_abiertos"] > 0)
    ventana_inicio = min(r["first_seen"] for r in roles)
    for body, inicio in (
        (page, B.format_date_es(ventana_inicio)),
        (en_page, B.format_date_en(ventana_inicio)),
    ):
        assert f"{len(roles)} roles abiertos" in body or f"{len(roles)} open roles" in body
        assert inicio in body
        assert "Sin roles publicados" in body or "No roles published" in body
    assert page.count("<td>Sin roles publicados</td>") == len(platforms) - n_con_roles
    assert en_page.count("<td>No roles published</td>") == len(platforms) - n_con_roles
    # La primera fila es la plataforma con más roles abiertos.
    top = max(esperado, key=lambda f: f["roles_abiertos"])
    assert orden_html[0] == top["platform"]["id"]
    assert top["roles_abiertos"] == sum(
        1 for r in roles if r["platform_id"] == top["platform"]["id"]
    )
    # Cada plataforma enlaza a su ficha y (si tiene roles) a sus roles.
    for f in esperado:
        pid = f["platform"]["id"]
        assert f'href="/plataformas/{pid}"' in page
        assert f'href="/en/platforms/{pid}"' in en_page
        if f["roles_abiertos"] > 0:
            assert f'href="/empleos/?platform={pid}"' in page
            assert f'href="/en/jobs/?platform={pid}"' in en_page
            assert f">{f['roles_abiertos']}</a>" in page
    # Días desde el último rol nuevo de la plataforma más reciente.
    mas_reciente = max(
        (f for f in esperado if f["ultimo_rol"]), key=lambda f: f["ultimo_rol"]
    )
    dias = (hoy - _date.fromisoformat(mas_reciente["ultimo_rol"])).days
    assert B.saturacion_dias_label(dias) in page
    # Honestidad: el índice mide solo lo publicado en TrabajaIA, la
    # ventana es corta y el ritmo no es una tasa estable; sin promesas.
    for body in (page, en_page):
        assert "solo los roles publicados en TrabajaIA" in body or "only the roles published on TrabajaIA" in body
        assert "volumen total de proyectos" in body or "total project volume" in body
        assert "tasa estable" in body or "stable rate" in body
        assert "probabilidad" not in body.lower()
        assert "garantizado" not in body.lower()
        assert "seguro que te contratan" not in body.lower()
        assert "promesa de contratación" in body or "promise of hiring" in body
    # Sitemap, hreflang, menú y pie.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/saturacion/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/saturation/</loc>" not in sitemap
    assert 'hreflang="en" href="https://trabajaia.com/en/saturation/"' in page
    assert 'hreflang="es" href="https://trabajaia.com/saturacion/"' in en_page
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/saturacion/"' in home
    assert "https://trabajaia.com/en/saturation/" not in sitemap
    # Pie simple 19 dic: el cruce desde calculadora ya no va en el pie.


# --- Zona horaria del build (America/Mexico_City) ---


def test_hoy_mexico_es_la_fecha_en_america_mexico_city():
    from datetime import datetime as _datetime
    from zoneinfo import ZoneInfo as _ZoneInfo

    assert B.hoy_mexico() == _datetime.now(_ZoneInfo("America/Mexico_City")).date()


def test_frescura_usa_fecha_de_mexico_por_defecto(monkeypatch):
    # Sin `today` explícito, la frescura se calcula desde la fecha en
    # México, no desde la UTC de la VM: un rol verificado «hoy» en México
    # no puede salir como «hace 1 día» por un build de madrugada UTC.
    monkeypatch.setattr(B, "hoy_mexico", lambda: _date(2026, 12, 3))
    role = _card_role(
        published=None, first_seen="2026-12-03", last_verified="2026-12-03"
    )
    assert B.freshness_label(role) == (
        "2026-12-03",
        "Verificado hoy (3 de diciembre de 2026)",
    )
    assert B.is_stale(role) is False


def test_build_saturacion_ventana_en_hora_de_mexico(tmp_path, monkeypatch):
    # El build fecha la ventana de saturación en hora de México: con la
    # VM en 4 dic UTC y México aún en 3 dic, la ventana dice «3 de
    # diciembre de 2026», no «4 de diciembre de 2026». La tabla sí puede
    # mostrar el 4 dic: es la fecha del rol más reciente (Alignerr, 4 dic),
    # un dato, no la fecha de la ventana.
    monkeypatch.setattr(B, "hoy_mexico", lambda: _date(2026, 12, 3))
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "saturacion" / "index.html").read_text(encoding="utf-8")
    en_page = (out / "en" / "saturation" / "index.html").read_text(encoding="utf-8")
    assert "ventana del 25 de noviembre de 2026 al 3 de diciembre de 2026" in page
    assert "al 4 de diciembre de 2026" not in page
    assert "December 3, 2026" in en_page
    assert "to December 4, 2026" not in en_page


def test_simulador_nodo(tmp_path):
    # La lógica pura real del build (window.__trabajaiaSimulador) con
    # los mismos casos que test_simulador_evaluar_rubrica.
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "simulador.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Simulador OK" in run.stdout


# --- Calculadora de Poder Adquisitivo Local (conjunta, «la siguiente
# ola», 3 dic 2026) ---


def test_poder_adquisitivo_meses():
    # Mismos casos que el harness Node (tests/fixtures/poder_adquisitivo.js).
    assert B.poder_adquisitivo_meses(279, 203388) == 1
    assert B.poder_adquisitivo_meses(26999, 203388) == 1
    assert B.poder_adquisitivo_meses(26999, 15000) == 2
    assert B.poder_adquisitivo_meses(27000, 9000) == 3
    assert B.poder_adquisitivo_meses(27001, 9000) == 4
    assert B.poder_adquisitivo_meses(15000, 15000) == 1
    assert B.poder_adquisitivo_meses(100, None) is None
    assert B.poder_adquisitivo_meses(100, 0) is None
    assert B.poder_adquisitivo_meses(100, -5) is None
    assert B.poder_adquisitivo_meses(0, 100) is None
    assert B.poder_adquisitivo_meses("26999", "15000") == 2
    assert B.poder_adquisitivo_meses("no-numerico", 100) is None


def test_poder_adquisitivo_alcanza():
    # Mismos casos que el harness Node.
    assert B.poder_adquisitivo_alcanza(279, 203388) is True
    assert B.poder_adquisitivo_alcanza(26999, 15000) is False
    assert B.poder_adquisitivo_alcanza(15000, 15000) is True
    assert B.poder_adquisitivo_alcanza(100, None) is None


def test_poder_adquisitivo_neto_mxn():
    # Reutiliza compute_net: Stripe neto = bruto; Wise rango; PayPal
    # con el ejemplo de la guía (US$100 en un pago -> ~US$90,65).
    rate = 19.5716
    assert B.poder_adquisitivo_neto_mxn(B.compute_net(1000, "stripe"), rate) == (
        1000 * rate, 1000 * rate,
    )
    wise = B.poder_adquisitivo_neto_mxn(B.compute_net(1000, "wise"), rate)
    assert wise == (1000 * 0.99 * rate, 1000 * 0.996 * rate)
    paypal = B.poder_adquisitivo_neto_mxn(B.compute_net(100, "paypal", 1), rate)
    assert paypal is not None
    assert abs(paypal[0] / rate - 90.65) < 0.01
    assert B.poder_adquisitivo_neto_mxn(None, rate) is None
    assert B.poder_adquisitivo_neto_mxn(B.compute_net(100, "stripe"), None) is None
    assert B.poder_adquisitivo_neto_mxn(B.compute_net(100, "stripe"), 0) is None


def test_poder_adquisitivo_rol_default():
    # Rol de MENOR paga entre roles con medio documentado; los de TELUS,
    # micro1 y AnyoneAI quedan fuera (sin pay_method). Hoy 8 candidatos,
    # topes 10, 35, 40, 40, 80, 110, 120, 120: gana Android AI Evaluator
    # - Spanish (Mexico) (Outlier, $8–$10/hora, PayPal) con tope $10/hora.
    roles = load("roles.json")
    platforms = {p["id"]: p for p in load("platforms.json")}
    open_roles = [r for r in roles if r["status"] == "open" and r["mexico_eligible"]]
    default = B.poder_adquisitivo_rol_default(open_roles, platforms)
    assert default is not None
    assert default["id"] == "android-ai-evaluator-spanish-mexico-outlier"
    assert B.parse_pay_top(default["pay"]) == 10.0
    # Menor tope gana, sin importar la mediana.
    sinteticos = [
        {"id": "a-bajo", "platform_id": "mercor", "pay": "$10/hora"},
        {"id": "b-medio-bajo", "platform_id": "mercor", "pay": "$40/hora"},
        {"id": "c-medio-alto", "platform_id": "mercor", "pay": "$80/hora"},
        {"id": "d-alto", "platform_id": "mercor", "pay": "$120/hora"},
    ]
    assert (
        B.poder_adquisitivo_rol_default(sinteticos, platforms)["id"]
        == "a-bajo"
    )
    # Empate de tope: gana el de menor piso; luego menor id.
    assert (
        B.poder_adquisitivo_rol_default(
            [
                {"id": "a-rango", "platform_id": "mercor", "pay": "$8–$10/hora"},
                {"id": "b-plano", "platform_id": "mercor", "pay": "$10/hora"},
            ],
            platforms,
        )["id"]
        == "a-rango"
    )
    # Sin roles con neto no hay valor inicial.
    sin_neto = [r for r in open_roles if r["platform_id"] in ("telus", "micro1", "anyoneai")]
    assert B.poder_adquisitivo_rol_default(sin_neto, platforms) is None
    assert B.poder_adquisitivo_rol_default([], platforms) is None


def test_poder_adquisitivo_resumen():
    products = [
        {"id": "a", "name": "A", "category": "audio", "price_mxn": 279},
        {"id": "b", "name": "B", "category": "audio", "price_mxn": 15000},
        {"id": "c", "name": "C", "category": "tv", "price_mxn": 26999},
    ]
    resumen = B.poder_adquisitivo_resumen(products, 15000)
    assert resumen["total"] == 3
    assert resumen["alcanzan"] == 2
    assert resumen["mas_barato"]["id"] == "a"
    assert resumen["mas_caro"]["id"] == "c"
    assert resumen["meses_mas_caro"] == 2
    # Sin neto no hay conteo de «alcanzan», pero sí total y extremos.
    sin_neto = B.poder_adquisitivo_resumen(products, None)
    assert sin_neto["alcanzan"] is None
    assert sin_neto["meses_mas_caro"] is None
    assert sin_neto["total"] == 3


def test_poder_adquisitivo_filas_html():
    products = [
        {"id": "skullcandy-smokin-buds-xt", "name": "Skullcandy Smokin' Buds XT",
         "category": "audio", "price_mxn": 279, "source_date": "2026-12-02"},
        {"id": "rog-xbox-ally-x20-2026", "name": "ROG Xbox Ally X20 (2026)",
         "category": "handhelds", "price_mxn": 26999, "source_date": "2026-12-01"},
    ]
    rows = B.poder_adquisitivo_filas_html(products, 15000)
    # Orden por precio, ficha en gangaka.com, badge solo si alcanza.
    assert rows.index("skullcandy-smokin-buds-xt") < rows.index("rog-xbox-ally-x20-2026")
    assert 'href="https://gangaka.com/producto/skullcandy-smokin-buds-xt/"' in rows
    assert 'href="https://gangaka.com/producto/rog-xbox-ally-x20-2026/"' in rows
    assert "$279 MXN" in rows
    assert "$26,999 MXN" in rows
    assert "Te alcanza en 1 mes" in rows
    assert "2 meses" in rows
    assert 'data-price-mxn="279"' in rows
    # Sin neto: meses en «—», sin badge ni cifras inventadas.
    sin_neto = B.poder_adquisitivo_filas_html(products, None)
    assert "Te alcanza en 1 mes" not in sin_neto
    assert "<td class=\"pap-meses\">—</td>" in sin_neto
    en_rows = B.poder_adquisitivo_filas_html(products, 15000, "en")
    assert "Fits in 1 month" in en_rows
    assert "2 months" in en_rows


def test_poder_adquisitivo_snapshot():
    # La foto fechada: 173 productos verificados en MXN, ids únicos,
    # precios positivos y fecha de snapshot válida.
    snapshot = load("gangaka_snapshot.json")
    assert snapshot["currency"] == "MXN"
    assert B.is_valid_date(snapshot["snapshot_date"])
    products = snapshot["products"]
    assert len(products) == 173
    assert len({p["id"] for p in products}) == len(products)
    for product in products:
        assert product["name"] and product["category"]
        assert isinstance(product["price_mxn"], (int, float))
        assert product["price_mxn"] > 0
        assert B.is_valid_date(product["source_date"])
    assert min(p["price_mxn"] for p in products) == 169
    assert max(p["price_mxn"] for p in products) == 26999


def test_poder_adquisitivo_paginas(tmp_path):
    # Calculadora de Poder Adquisitivo Local, 3 dic 2026: /poder-adquisitivo/
    # y /en/purchasing-power/ con panel, 16 roles, tabla de 173 productos
    # del snapshot, foto fechada y cruces (menú, pie, calculadora).
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "poder-adquisitivo" / "index.html").read_text(encoding="utf-8")
    en_page = (out / "en" / "purchasing-power" / "index.html").read_text(encoding="utf-8")
    snapshot = load("gangaka_snapshot.json")
    for body in (page, en_page):
        assert 'id="poder-adquisitivo"' in body
        assert 'id="pap-rol"' in body
        assert 'id="pap-horas"' in body
        assert 'id="pap-roles-data"' in body
        assert 'id="pap-cuerpo"' in body
        # 16 roles con paga por hora en el selector; el valor inicial es
        # el rol de menor paga con neto documentado: Android AI Evaluator
        # $8–$10/hora (Outlier, PayPal).
        assert body.count("<option value=") >= 16
        assert 'value="android-ai-evaluator-spanish-mexico-outlier" selected' in body
        # Tabla: una fila por producto del snapshot, con ficha en Gangaka.
        n_prod = len(snapshot["products"])
        assert body.count("<tr data-product-id=") == n_prod
        assert body.count('href="https://gangaka.com/producto/') == n_prod
        top_price = max(pr["price_mxn"] for pr in snapshot["products"])
        assert f"${top_price:,.0f} MXN" in body
        # Foto fechada, nunca precio actual; tasa con fecha y fuente.
        assert (B.format_date_es(snapshot["snapshot_date"]) in body
                or B.format_date_en(snapshot["snapshot_date"]) in body)
        assert "no el precio actual" in body or "not the current price" in body
        rates = load("rates.json")
        assert (B.format_date_es(rates["date"]) in body
                or B.format_date_en(rates["date"]) in body)
        assert f"{rates['rates']['MXN']} MXN" in body
        assert "ExchangeRate-API" in body
        # El neto del rol por defecto: $10 × 20 h × 4,33 = $866 USD
        # (PayPal semanal: 4,45% + US$0,30 por pago + IVA + conversión
        # 3,5% + IVA) ≈ MX$15,543 con la tasa del 5 dic (19.7626).
        assert "$866 USD" in body
        # Neto MXN derivado de la tasa vigente (cambia a diario).
        ctx = B.poder_adquisitivo_context(
            open_roles(), _platforms_by_id(), snapshot["products"],
            load("rates.json"), snapshot["snapshot_date"],
            "en" if body is en_page else "es")
        assert ctx["neto_mxn_text"] in body
        # Resumen: el neto queda por debajo de los 3 productos más caros
        # del snapshot (MX$26,999, MX$25,690.24 y MX$18,904), así que 170
        # caben en un mes y 3 necesitan 2 meses: el gradiente ya se ve en
        # la primera impresión.
        m_alc = re.search(r'id="pap-alcanzan">(\d+)<', body)
        assert m_alc is not None
        assert body.count('data-meses="2"') == n_prod - int(m_alc.group(1))
        # Sin promesas de contratación ni de precios futuros: «garantizado»
        # solo aparece dentro del disclaimer «No son un salario garantizado».
        assert "probabilidad" not in body.lower()
        assert "probability" not in body.lower()
        assert "garantizado" not in body.lower() or "no son un salario garantizado" in body.lower()
        assert "guaranteed" not in body.lower() or "not a guaranteed salary" in body.lower()
        assert "seguro que te contratan" not in body.lower()
        assert "precio futuro" not in body.lower()
    # El rol sin medio (TELUS $45–$160) está en el selector pero el JSON
    # lo marca sin medios: al elegirlo el JS muestra «no publicado».
    assert '"id":"global-ai-expert-evaluator-telus","pay_top":160.0,"methods":[]' in page
    assert '"id":"market-research-expert-insights-ai-trainer-mercor","pay_top":120.0,"methods":["stripe"]' in page
    # Sitemap, hreflang, menú, pie y cruces desde la calculadora.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/poder-adquisitivo/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/purchasing-power/</loc>" not in sitemap
    assert 'hreflang="en" href="https://trabajaia.com/en/purchasing-power/"' in page
    assert 'hreflang="es" href="https://trabajaia.com/poder-adquisitivo/"' in en_page
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/poder-adquisitivo/"' in home
    assert "https://trabajaia.com/en/purchasing-power/" not in sitemap
    assert 'href="/poder-adquisitivo/"' in (out / "calculadora" / "index.html").read_text(encoding="utf-8")
    assert 'href="/en/purchasing-power/"' in (out / "en" / "calculator" / "index.html").read_text(encoding="utf-8")


def test_poder_adquisitivo_nodo(tmp_path):
    # La lógica pura real del build (window.__trabajaiaPoderAdquisitivo)
    # con los mismos casos que test_poder_adquisitivo_meses y
    # test_poder_adquisitivo_alcanza.
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "poder_adquisitivo.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Poder adquisitivo OK" in run.stdout


def test_badge_filtros_contraste():
    # 3 dic 2026: el badge llevaba lima sobre crema (ilegible). Par
    # invertido tinta/fondo: legible en oscuro y seguirá siéndolo en
    # el tema claro (los tokens se invierten juntos).
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    block = css.split(".filters-count {", 1)[1].split("}", 1)[0]
    assert "background: var(--ink)" in block
    assert "color: var(--bg)" in block


def _theme_tokens(css, selector):
    block = css.split(selector, 1)[1].split("}", 1)[0]
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", block))


def _luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(fg, bg):
    lo, hi = sorted((_luminance(fg), _luminance(bg)))
    return (hi + 0.05) / (lo + 0.05)


def test_tema_claro_y_oscuro_contraste_aa():
    # Tema claro/oscuro Editorial Mineral ("La Mesa de Criterio"):
    # ningún texto principal por debajo de WCAG AA (4.5:1) en ningún
    # tema, sobre fondo ni sobre superficie.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    dark = _theme_tokens(css, ":root {")
    light = {**dark, **_theme_tokens(css, 'html[data-theme="light"] {')}
    assert dark["canvas"] == "#0e1216"
    assert dark["copper"] == "#f07b5b"
    assert dark["ink-blue"] == "#7ac0de"
    assert light["canvas"] == "#f6f3ec"
    assert light["copper"] == "#b53d20"
    assert light["ink-blue"] == "#16425b"
    for name, tokens in (("oscuro", dark), ("claro", light)):
        for fg_key in ("ink", "ink-soft", "ink-mute", "copper", "ink-blue", "pay-conf-fg", "coral-text"):
            for bg_key in ("bg", "surface"):
                ratio = _contrast(tokens[fg_key], tokens[bg_key])
                assert ratio >= 4.5, f"{name}: {fg_key} sobre {bg_key} = {ratio:.2f}"
        assert _contrast(tokens["copper-fg"], tokens["copper"]) >= 4.5, name
        assert _contrast(tokens["ink-blue-fg"], tokens["ink-blue"]) >= 4.5, name
        assert _contrast(tokens["pay-conf-fg"], tokens["pay-conf-bg"]) >= 4.5, name


def test_tema_toggle_y_persistencia(tmp_path):
    # Toggle en el header (ES y EN), script inline anti-FOUC en base.html
    # (elección guardada > hora del día, ?tema= solo previsualiza) y
    # persistencia en localStorage desde main.js.
    base = (REPO / "src" / "templates" / "base.html").read_text(encoding="utf-8")
    assert "trabajaia:tema" in base
    assert 'setAttribute("data-theme"' in base
    assert "getHours()" in base
    assert 'tema' in base and '"claro"' in base and '"oscuro"' in base
    header = (REPO / "src" / "templates" / "partials" / "header.html").read_text(encoding="utf-8")
    assert 'id="theme-toggle"' in header
    assert 'class="btn btn--ghost theme-toggle"' in header
    assert 'aria-label="{{ theme_toggle_aria }}"' in header
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert 'localStorage.getItem' in js or 'localStorage.setItem' in js
    assert 'localStorage.setItem(THEME_KEY, theme)' in js
    assert "themeToLight" in js and "themeToDark" in js
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert 'id="theme-toggle"' in page
    assert "Cambiar tema" in page
    en_page = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    assert 'id="theme-toggle"' in en_page
    assert "Switch theme" in en_page
    # El script inline va antes de la hoja de estilos (si no, hay flash).
    assert base.index("trabajaia:tema") < base.index('rel="stylesheet"')


def test_nav_movil_menu_hamburguesa():
    # Menú hamburguesa 3 dic 2026 (como Gangaka, captura de Cassiel
    # 15:42): el nav con scroll horizontal desaparece. En móvil una
    # sola fila — marca, Empleos, toggle y hamburguesa — y el resto
    # vive en el panel. La cápsula de idioma va en el panel en móvil
    # y junto al toggle en escritorio (nunca como enlace directo).
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    # El nav ya no desliza horizontalmente en móvil.
    mobile = css.split("@media (max-width: 38rem)", 1)[1].split("@media", 1)[0]
    assert "overflow-x: auto" not in mobile
    assert "scrollbar-width: none" not in mobile
    # El footer-nav también desbordaba (7 enlaces en una fila sin wrap
    # ensanchaban la página a 873 px a 390 px de viewport).
    assert ".footer-nav {" in mobile
    assert "flex-wrap: wrap" in mobile
    # Panel del menú: existe y es flotante (desplegable) en móvil y
    # en escritorio (5 dic 2026: el nav completo en línea saturaba
    # el header); sin JS queda como fila de enlaces visibles.
    assert ".site-nav--menu" in css
    assert "grid-template-rows: 0fr" in css
    assert "grid-template-rows: 1fr" in css
    assert "@media (min-width: 768px) and (max-width: 1023px)" not in css
    assert "flex-basis: 100%" in css
    assert "nav-desktop-only" in css
    # La hamburguesa ya no se esconde en escritorio.
    desktop = css.split("@media (min-width: 768px)", 1)[1].split("@media", 1)[0]
    assert ".btn.menu-toggle {\n    display: none;" not in desktop


def test_header_movil_compacto(tmp_path):
    """Header móvil compacto con menú hamburguesa (3 dic 2026, como
    Gangaka): antes 103 px de alto a 390 px (marca + toggle en una
    fila, nav con scroll en otra). Ahora una sola fila: marca (enlace
    a inicio, sin botón «Inicio»), Empleos, toggle Tema solo icono y
    hamburguesa; Guías, Academia, Calculadora, Compatibilidad,
    Simulador, Saturación, Poder adquisitivo, Glosario y Novedades
    viven en el panel, con la cápsula de idioma en su fila superior.
    En escritorio (5 dic 2026) quedan visibles Empleos, Plataformas,
    ¿Es legítima? e Índice de Pagas junto a la hamburguesa; el resto
    vive en el panel desplegable y la cápsula queda junto al toggle."""
    header = (REPO / "src" / "templates" / "partials" / "header.html").read_text(
        encoding="utf-8")
    # Sin botón «Inicio»: la marca lleva al inicio.
    assert ">Inicio<" not in header
    assert ">Home<" not in header
    assert 'href="{{ brand_href }}"' in header
    assert 'aria-label="{{ brand_aria_label }}"' in header
    assert "nav_inicio_class" not in header
    assert "nav_inicio_href" not in header
    # Empleos, Plataformas, ¿Es legítima? e Índice fuera del menú
    # (en el nav principal); el resto dentro del panel. Plataformas,
    # ¿Es legítima? e Índice solo se ven en escritorio.
    assert 'href="{{ nav_empleos_href }}"' in header
    assert 'href="{{ nav_plataformas_href }}"' in header
    assert 'href="{{ nav_guias_href }}"' in header
    assert 'href="{{ nav_calculadora_href }}"' in header
    assert 'href="{{ nav_novedades_href }}"' in header
    primary = header.split('id="menu-panel"', 1)[0]
    assert "nav_plataformas_href" in primary  # nav escritorio 2 enlaces (19 dic)
    for key in ("es_legitima", "indice_ia"):
        assert f"nav_{key}_href" not in primary
    assert primary.count('class="nav-desktop-only') == 1
    # El panel contiene Plataformas, ¿Es legítima? e Índice solo para
    # móvil (nav-mobile-only, ocultos en ≥768 px), además de Guías,
    # Academia, Calculadora, Compatibilidad, Simulador, Saturación,
    # Poder adquisitivo, Glosario, Novedades y la cápsula; Empleos
    # permanece fuera del panel.
    panel = header.split('id="menu-panel"', 1)[1]
    assert 'nav_empleos_href' not in panel
    assert "nav_plataformas_href" in panel
    assert 'class="nav-mobile-only {{ nav_plataformas_class }}"' in panel
    for key in ("es_legitima", "indice_ia"):
        assert f"nav_{key}_href" in panel
    # Panel simplificado por intención (19 dic 2026, Cassiel): solo
    # Guías, Calculadora y Alertas; Academia/herramientas/glosario
    # viven en Guías, Calculadora y el pie, no en la hamburguesa.
    for key in ("guias", "calculadora", "novedades"):
        assert f"nav_{key}_href" in panel
    for key in ("academia", "compatibilidad", "simulador",
                "saturacion", "poder_adquisitivo", "glosario"):
        assert f"nav_{key}_href" not in panel
    # Cápsula de idioma: una en el header (escritorio) y una en el
    # panel (móvil); ambas enlazan a la misma página en el otro
    # idioma. Nada de enlace directo «English»/«Español» en el nav.
    assert "lang_switch_html" not in header
    # Selector de idioma segmentado solo en el menú (20 dic).
    assert 'class="menu-pref"' in header
    assert header.count('href="{{ lang_switch_url }}"') == 1
    assert "{{ lang_current }}" in header and "{{ lang_other }}" in header
    assert panel.index("menu-pref") < panel.index("nav_guias_href")
    # Hamburguesa con su panel (aria).
    assert 'id="menu-toggle"' in header
    assert 'aria-expanded="false"' in header
    assert 'aria-controls="menu-panel"' in header
    assert 'aria-label="{{ menu_toggle_aria_open }}"' in header
    assert 'id="menu-panel"' in header
    assert 'class="menu-toggle-lines"' in header
    assert 'class="btn btn--ghost theme-toggle"' in header
    # Sin JS el menú no deja la navegación rota: la clase se pone en
    # el script inline de base.html, antes de pintar.
    base = (REPO / "src" / "templates" / "base.html").read_text(encoding="utf-8")
    assert 'classList.add("js")' in base
    # Lógica en main.js: máquina de estados + cierre por enlace,
    # Escape y clic fuera.
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "menuNextState" in js
    assert "initMenu()" in js
    assert "__trabajaiaMenu" in js
    assert '"Escape"' in js
    assert 'closest("#menu-panel")' in js
    assert 'closest("a")' in js
    assert "menuClose" in js and "menuOpen" in js
    # CSS: hamburguesa a X, panel con animación y sin-JS visible.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".menu-toggle" in css
    assert 'menu-toggle[aria-expanded="true"]' in css
    assert "grid-template-rows: 0fr" in css
    assert "grid-template-rows: 1fr" in css
    assert "menu--open" in css
    assert "html:not(.js) .menu-toggle" in css
    assert "html:not(.js) .site-nav--menu" in css
    assert "@media (min-width: 768px)" in css
    assert ".menu-pref" in css
    # Sin píldoras redondas: El Radar usa radios pequeños.
    assert "border-radius: 999px" not in css
    # En el sitio construido: header con hamburguesa y panel, cápsula
    # a /en/ en la home y a /empleos/ en la versión inglesa. (El pie
    # sí enlaza «Inicio»/«Home»: las aserciones van sobre el header.)
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    home_header = home.split("<header", 1)[1].split("</header>", 1)[0]
    assert 'id="menu-toggle"' in home_header
    assert 'id="menu-panel"' in home_header
    assert 'href="/en/"' in home_header
    assert home_header.count("menu-pref") == 2  # idioma + moneda separados (20 dic)
    assert ">EN</a>" in home_header  # selector segmentado en menú (20 dic)
    assert ">Inicio<" not in home_header
    en_jobs = (out / "en" / "jobs" / "index.html").read_text(encoding="utf-8")
    en_header = en_jobs.split("<header", 1)[1].split("</header>", 1)[0]
    assert 'id="menu-toggle"' in en_header
    assert 'href="/empleos/"' in en_header
    assert ">Español<" not in en_header
    assert ">Home<" not in en_header


def test_menu_movil_nodo(tmp_path):
    """La máquina de estados del menú (main.js real del build):
    toggle invierte; Escape, clic fuera y tocar un enlace cierran;
    un evento desconocido no cambia nada."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "menu_toggle.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Menú OK" in run.stdout


# --- v5 "La Mesa de Criterio": identidad Editorial Mineral ---


def test_identidad_v5_tokens_el_radar():
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert "--canvas: #0e1216" in css
    assert "--copper: #f07b5b" in css
    assert "--ink-blue: #7ac0de" in css
    assert "--canvas: #f6f3ec" in css
    assert "--copper: #b53d20" in css
    assert "--ink-blue: #16425b" in css
    assert '"Space Grotesk"' in css
    assert '"IBM Plex Mono"' in css
    assert "--font-serif" in css
    assert "prefers-reduced-motion: reduce" in css
    assert "html.reduced-motion" in css
    # Los colores anteriores de v4 y El Radar (#c8f542 / #0e1513) desaparecen.
    assert "#0f7a55" not in css.lower()
    assert "#2547ff" not in css.lower()
    assert "#c8f542" not in css.lower()
    assert "#0e1513" not in css.lower()
    assert "Archivo" not in css
    assert "JetBrains Mono" not in css
    # Contenedor contenido: las filas no se estiran en pantallas anchas.
    assert "max-width: 1120px" in css
    # Sin píldoras 999px.
    assert "border-radius: 999px" not in css


def test_base_html_tema_oscuro_y_fuentes_radar():
    base = (REPO / "src" / "templates" / "base.html").read_text(encoding="utf-8")
    assert 'content="#0e1216"' in base
    assert 'id="tino-svg"' in base
    assert "Space+Grotesk" in base
    assert "IBM+Plex+Mono" in base


def test_build_v5_css_generado_es_oscuro(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    css = (out / "main.css").read_text(encoding="utf-8")
    assert "--canvas: #0e1216" in css
    assert "--copper: #f07b5b" in css
    assert "--copper: #b53d20" in css
    empleos = (out / "empleos" / "index.html").read_text(encoding="utf-8")
    assert 'content="#0e1216"' in empleos
    assert 'href="#tino-svg"' in empleos


# --- Versión en inglés (Fase 1, P2-4) ---


def _open_roles_and_platforms():
    roles = load("roles.json")
    platforms = load("platforms.json")
    active = [p for p in platforms if p["status"] == "active" and p.get("mexico_eligible") is not False]
    active_ids = {p["id"] for p in active}
    open_roles = [r for r in roles if r["status"] == "open" and (r["mexico_eligible"] or str(r.get("location","")).startswith("Remoto · ")) and r["platform_id"] in active_ids]
    return open_roles, active


def test_en_todos_los_roles_y_plataformas_listos():
    open_roles, active = _open_roles_and_platforms()
    assert open_roles and active
    # Solo los roles con campos _en se publican en /en/ (regla P2-4);
    # el resto vive solo en español, sin enlaces EN rotos.
    en_roles = [r for r in open_roles if B.is_en_ready_role(r)]
    assert 0 < len(en_roles) <= len(open_roles)
    for platform in active:
        assert B.is_en_ready_platform(platform), platform["id"]
    for term in load("glossary.json"):
        assert term.get("term_en") and term.get("definition_en") and term.get("example_en"), term["id"]


def test_pay_to_en():
    assert B.pay_to_en("$30/hora") == "$30/hr"
    assert B.pay_to_en("$45–$160/hora") == "$45–$160/hr"
    assert B.pay_to_en("$54/tarea") == "$54/tarea"
    assert B.pay_to_en(None) is None


def test_format_date_en():
    assert B.format_date_en("2026-12-02") == "December 2, 2026"


def test_freshness_label_en():
    role = {"first_seen": "2026-12-01", "last_verified": "2026-12-02"}
    _, label = B.freshness_label(role, today=_date(2026, 12, 2), lang="en")
    assert label == "Verified today (December 2, 2026)"


def test_build_faq_jsonld_en_cinco_preguntas():
    block = B.build_faq_jsonld("Posted rates range from $6 USD to $160 USD per hour.", "en")
    assert "What are AI training jobs?" in block
    assert "How do I apply?" in block
    assert "¿Qué son" not in block


def test_en_paginas_existen_con_hreflang(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    open_roles, active = _open_roles_and_platforms()
    en_home = (out / "en" / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in en_home
    assert 'og:locale" content="en_US"' in en_home
    assert 'hreflang="es" href="https://trabajaia.com/"' in en_home
    assert 'hreflang="en" href="https://trabajaia.com/en/"' in en_home
    assert 'hreflang="x-default" href="https://trabajaia.com/"' in en_home
    assert "AI training jobs for Latin America" in en_home
    assert "Match with roles" in en_home  # paridad ES/EN 20 dic: sin stat de paga en hero
    for role in [r for r in open_roles if B.is_en_ready_role(r)]:
        page = (out / "en" / "jobs" / role["id"] / "index.html").read_text(encoding="utf-8")
        assert f'hreflang="en" href="https://trabajaia.com/en/jobs/{role["id"]}/"' in page
    for platform in active:
        assert (out / "en" / "platforms" / f"{platform['id']}.html").is_file()
    assert (out / "en" / "calculator" / "index.html").is_file()
    assert (out / "en" / "glossary" / "index.html").is_file()
    assert (out / "en" / "guides" / "index.html").is_file()
    guides_index = (out / "en" / "guides" / "index.html").read_text(encoding="utf-8")
    assert "Guides for working training AI" in guides_index
    assert "59 guides published" in guides_index
    es_slugs = sorted(p.stem for p in (REPO / "data" / "posts").glob("*.md"))
    assert len(es_slugs) == 59
    for slug in es_slugs:
        guide = (out / "en" / "guides" / f"{slug}.html").read_text(encoding="utf-8")
        assert f'hreflang="es" href="https://trabajaia.com/guias/{slug}"' in guide
        assert f'hreflang="en" href="https://trabajaia.com/en/guides/{slug}"' in guide
    sample = (out / "en" / "guides" / "guia-telus-global-ai-expert.html").read_text(encoding="utf-8")
    assert "December 1, 2026" in sample
    assert "More guides" in sample
    assert 'href="/en/platforms/telus"' in sample
    es_home = (out / "index.html").read_text(encoding="utf-8")
    assert 'hreflang="en" href="https://trabajaia.com/en/"' in es_home
    assert 'href="/en/"' in es_home  # cambio de idioma en la cabecera


def test_rol_sin_en_no_enlaza_a_pagina_inglesa_inexistente(tmp_path, monkeypatch):
    # Regresión 4 dic 2026: la ficha ES de un rol sin _en emitía hreflang
    # y cápsula hacia /en/jobs/<id>/, que no existe (404). Sin _en no debe
    # haber ningún enlace a esa ruta; la cápsula cae a /en/ (existe).
    real_load = B.load_json

    def load_sin_en(path):
        data = real_load(path)
        if path.name == "roles.json":
            data = [dict(r) for r in data]
            for role in data:
                if role["id"] == "ai-trainer-specialist-alignerr":
                    role.pop("summary_en", None)
                    role.pop("type_en", None)
        return data

    monkeypatch.setattr(B, "load_json", load_sin_en)
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "empleos" / "ai-trainer-specialist-alignerr" / "index.html").read_text(encoding="utf-8")
    assert 'href="https://trabajaia.com/en/jobs/ai-trainer-specialist-alignerr/"' not in page
    assert 'href="/en/jobs/ai-trainer-specialist-alignerr/"' not in page
    assert not (out / "en" / "jobs" / "ai-trainer-specialist-alignerr" / "index.html").is_file()


def test_en_pagina_de_rol_usa_summary_en_y_referido(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "en" / "jobs" / "rubrics-expert-generalist-mercor" / "index.html").read_text(encoding="utf-8")
    roles = load("roles.json")
    role = next(r for r in roles if r["id"] == "rubrics-expert-generalist-mercor")
    assert role["summary_en"] in page
    assert role["summary"] not in page
    assert "Apply at Mercor" in page
    # El equivalente MXN se calcula con la tasa vigente de rates.json:
    # nunca un monto fijo, que la cosecha diaria deja obsoleto (14 dic).
    rate = B.mxn_rate()
    assert rate is not None
    mxn = B.format_currency(int(round(110.0 * rate)))
    assert f'<span class="job-pay role-pay role-pay--known">$85–$110 USD/hr (up to ≈ {mxn} MXN/hr)</span>' in page
    # Ítem 1 (5 dic 2026): la ficha ya no publica ningún mensual; el neto
    # se calcula por cada $100 USD brutos.
    assert "USD/mo" not in page
    assert "For every <strong>$100 USD gross</strong>" in page
    # Desde la Fase 2 las guías relacionadas también son en inglés: ni
    # "USD/hora" ni "USD/mes" aparecen en toda la página.
    assert "USD/hora" not in page
    assert "USD/mes" not in page
    assert "6b1f8df6-9521-4b9c-a742-4ca42c8847c1" in page  # referido de Mercor
    assert "What to expect in the assessment" in page
    assert "(in Spanish)" not in page
    slug = "como-postular-a-mercor-desde-mexico"
    post, _ = B.parse_post_file(DATA / "posts_en" / f"{slug}.md")
    assert f'<a href="/en/guides/{slug}">{post["title"]}</a>' in page


def test_en_pagina_de_plataforma_lleva_referido_y_confianza(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    assert "Is Mercor trustworthy?" in page
    assert "Accepts Mexico" in page
    assert "$40–150 USD/hr" in page
    assert "6b1f8df6-9521-4b9c-a742-4ca42c8847c1" in page
    assert "(in Spanish)" not in page
    # La guía anti-estafa ya existe en inglés (Fase 2).
    assert 'href="/en/guides/como-saber-si-una-plataforma-de-ia-es-confiable"' in page
    assert "How to tell if an AI training platform is trustworthy" in page


def test_en_glosario_usa_term_en_y_solo_roles(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "en" / "glossary" / "index.html").read_text(encoding="utf-8")
    assert "Rubric" in page
    assert '<span class="glossary-term-es">Rúbrica</span>' in page
    assert "Example:" in page
    assert "Ejemplo:" not in page
    assert "Guía:" not in page
    assert 'href="/en/jobs/#rol-' in page
    # 25 términos: 15 técnicos + 10 de letra chica (loop 20 dic 2026).
    assert "Showing 25 of 25 terms" in page


def test_en_calculadora_enlaces_y_unidades(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "en" / "calculator" / "index.html").read_text(encoding="utf-8")
    assert 'href="/en/jobs/' in page
    assert 'href="/en/platforms/' in page
    assert "USD/hr" in page
    assert "USD/mo" in page
    assert "USD/hora" not in page
    assert "USD/mes" not in page
    assert "Pay calculator" in page


def test_en_sitemap_incluye_en(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://trabajaia.com/en/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/jobs/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/platforms/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/calculator/</loc>" not in sitemap
    assert "<loc>https://trabajaia.com/en/glossary/</loc>" not in sitemap
    open_roles, _ = _open_roles_and_platforms()
    for role in open_roles:
        assert f"/en/jobs/{role['id']}/" not in sitemap
    assert "<loc>https://trabajaia.com/en/guides/</loc>" not in sitemap
    es_slugs = sorted(p.stem for p in (REPO / "data" / "posts").glob("*.md"))
    for slug in es_slugs:
        assert f"<loc>https://trabajaia.com/en/guides/{slug}</loc>" not in sitemap


def test_en_guias_paridad_con_es(generated_site):
    """Cada guía ES tiene su versión EN y ambas se generan con el mismo slug."""
    es_slugs = sorted(p.stem for p in (REPO / "data" / "posts").glob("*.md"))
    en_slugs = sorted(p.stem for p in (REPO / "data" / "posts_en").glob("*.md"))
    assert es_slugs == en_slugs
    assert es_slugs
    for slug in es_slugs:
        assert (generated_site / "guias" / f"{slug}.html").is_file()
        assert (generated_site / "en" / "guides" / f"{slug}.html").is_file()


def test_en_guias_enlaces_internos_son_en_o_indican_el_idioma(generated_site):
    """Acepta fichas en español cuando la guía las identifica como tales."""
    allowed = ("/en/", "/academia", "/mexico", "/como-verificamos")
    for source in (REPO / "data" / "posts_en").glob("*.md"):
        text = source.read_text(encoding="utf-8")
        output = (generated_site / "en" / "guides" / f"{source.stem}.html").read_text(encoding="utf-8")
        urls = re.findall(r"https://trabajaia\.com(/[^)\s\"']*)", text)
        urls += re.findall(r"\]\((/[^)\s]+)\)", text)
        for url in urls:
            if url.startswith(allowed):
                continue
            match = re.fullmatch(r"/empleos/([a-z0-9-]+)/?([?#].*)?", url)
            assert match, f"{url} en {source.name}"
            role_id = match[1]
            suffix = escape(match[2] or "", quote=True)
            if (generated_site / "en" / "jobs" / role_id / "index.html").is_file():
                assert f'href="/en/jobs/{role_id}/{suffix}"' in output
            else:
                assert (generated_site / "empleos" / role_id / "index.html").is_file()
                assert f'href="/empleos/{role_id}/{suffix}" hreflang="es"' in output


def test_localize_guide_job_links_preserves_query_fragment_and_title():
    original = (
        '<a href="https://trabajaia.com/empleos/english-role/?ref=guide#paga" title="Vacante">Rol</a>'
        '<a href="/empleos/spanish-role/">Rol en español</a>'
        '<a href="https://other.example/empleos/spanish-role/">Otro sitio</a>'
    )
    rendered = B.localize_guide_job_links(original, {"english-role"}, "trabajaia.com")
    assert rendered == (
        '<a href="/en/jobs/english-role/?ref=guide#paga" title="Vacante">Rol</a>'
        '<a href="/empleos/spanish-role/" hreflang="es">Rol en español</a>'
        '<a href="https://other.example/empleos/spanish-role/">Otro sitio</a>'
    )


def test_en_guias_descripciones_max_160():
    """Fase 2 /en/: la meta description de cada guía EN tiene ≤160
    caracteres (tope de validación de build.py)."""
    platforms = load("platforms.json")
    platforms_by_id = {p["id"]: p["name"] for p in platforms}
    posts_en, errors, _ = B.load_posts(REPO / "data" / "posts_en", platforms_by_id, lang="en")
    assert errors == []
    assert len(posts_en) == 59
    for post in posts_en:
        assert len(post["description"]) <= 160, post["slug"]


# --- Validación de borradores (load_posts) ---


def _escribir_post_fixture(posts_dir, stem, draft=False, **overrides):
    body = overrides.pop("_body", None) or "Cuerpo de prueba.\n"
    fm = {
        "title": "Post de prueba",
        "slug": stem,
        "description": "Descripción de prueba.",
        "date": "2026-12-02",
        "author": "Cassiel",
        "platform": None,
        "tags": '["prueba"]',
    }
    fm.update(overrides)
    lines = []
    for key, value in fm.items():
        if value is None:
            lines.append(f"{key}: null")
        elif isinstance(value, str) and value.startswith("["):
            lines.append(f"{key}: {value}")
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        else:
            lines.append(f'{key}: "{value}"')
    if draft:
        lines.append("draft: true")
    (posts_dir / f"{stem}.md").write_text(
        "---\n" + "\n".join(lines) + "\n---\n\n" + body, encoding="utf-8"
    )


def test_load_posts_borrador_valido_cuenta_pero_no_se_genera(tmp_path):
    posts_dir = tmp_path / "posts"
    posts_dir.mkdir()
    _escribir_post_fixture(posts_dir, "post-publicado")
    _escribir_post_fixture(posts_dir, "post-borrador", draft=True)
    posts, errors, drafts = B.load_posts(posts_dir, {"mercor": "Mercor"})
    assert errors == []
    assert drafts == 1
    assert [p["slug"] for p in posts] == ["post-publicado"]


def test_load_posts_borrador_con_revisar_rompe_el_build(tmp_path):
    posts_dir = tmp_path / "posts"
    posts_dir.mkdir()
    _escribir_post_fixture(
        posts_dir, "post-borrador", draft=True, _body="Texto <!-- REVISAR: falta el precio -->\n"
    )
    _, errors, drafts = B.load_posts(posts_dir, {"mercor": "Mercor"})
    assert drafts == 0
    assert any("post-borrador" in e and "revisar" in e for e in errors)


def test_load_posts_borrador_con_slug_invalido_rompe_el_build(tmp_path):
    posts_dir = tmp_path / "posts"
    posts_dir.mkdir()
    _escribir_post_fixture(posts_dir, "post-borrador", draft=True, slug="otro-slug")
    _, errors, drafts = B.load_posts(posts_dir, {"mercor": "Mercor"})
    assert drafts == 0
    assert any("post-borrador" in e and "no coincide" in e for e in errors)


def test_load_posts_borrador_no_roba_slug_a_publicado(tmp_path):
    # El borrador se procesa en segunda pasada: el publicado conserva su
    # slug y el borrador con slug de otro archivo da error, no al revés.
    posts_dir = tmp_path / "posts"
    posts_dir.mkdir()
    _escribir_post_fixture(posts_dir, "a-borrador", draft=True, slug="mi-post")
    _escribir_post_fixture(posts_dir, "mi-post")
    posts, errors, drafts = B.load_posts(posts_dir, {"mercor": "Mercor"})
    assert [p["slug"] for p in posts] == ["mi-post"]
    assert drafts == 0
    assert any("a-borrador" in e for e in errors)


def test_validate_post_file_updated():
    base = {
        "title": "T",
        "slug": "mi-post",
        "description": "D",
        "date": "2026-12-01",
        "author": "Cassiel",
        "platform": None,
    }
    fm = dict(base, updated="2026-12-02")
    errors, _, _ = B.validate_post_file(fm, "Cuerpo.", "mi-post", {}, set())
    assert errors == []
    fm = dict(base, updated="2026-11-30")
    errors, _, _ = B.validate_post_file(fm, "Cuerpo.", "mi-post", {}, set())
    assert any("anterior a la de publicación" in e for e in errors)
    fm = dict(base, updated="2 dic 2026")
    errors, _, _ = B.validate_post_file(fm, "Cuerpo.", "mi-post", {}, set())
    assert any("actualización inválida" in e for e in errors)


def test_validate_post_file_description_larga_es_error():
    fm = {
        "title": "T",
        "slug": "mi-post",
        "description": "x" * 161,
        "date": "2026-12-02",
        "author": "Cassiel",
        "platform": None,
    }
    errors, _, _ = B.validate_post_file(fm, "Cuerpo.", "mi-post", {}, set())
    assert any("160" in e for e in errors)


def test_build_todas_las_paginas_con_meta_description_corta(tmp_path):
    import html as html_lib
    import re

    out = tmp_path / "site"
    B.build_site(out)
    pat = re.compile(r'<meta name="description" content="([^"]*)"')
    sin: list[str] = []
    largas: list[tuple[str, int]] = []
    for html_file in sorted(out.rglob("*.html")):
        text = html_file.read_text(encoding="utf-8")
        match = pat.search(text)
        rel = str(html_file.relative_to(out))
        if not match:
            sin.append(rel)
        elif len(html_lib.unescape(match.group(1))) > 160:
            largas.append((rel, len(html_lib.unescape(match.group(1)))))
    assert sin == []
    assert largas == []


def _existe_destino_interno(out: Path, href: str) -> bool:
    """Un href interno (/ruta o /ruta#ancla o /ruta?query) resuelve a un archivo del build."""
    path = href.split("?", 1)[0].split("#", 1)[0]
    if not path:
        return True
    if path.startswith("/"):
        target = out / path.lstrip("/")
    else:
        return True  # enlaces relativos: el sitio solo usa absolutos; no bloquear por ellos
    if target.is_file():
        return True
    if (target / "index.html").is_file():
        return True
    if target.with_suffix(".html").is_file():
        return True
    return False


def test_build_sin_enlaces_internos_rotos(tmp_path):
    import re

    out = tmp_path / "site"
    B.build_site(out)
    pat = re.compile(r'''(?:href|src|content)="(https://trabajaia\.com/[^"]+|/[^"]+)"''')
    rotos: list[tuple[str, str]] = []
    for html_file in sorted(out.rglob("*.html")):
        text = html_file.read_text(encoding="utf-8")
        for href in pat.findall(text):
            if href.startswith("https://trabajaia.com/"):
                href = href[len("https://trabajaia.com"):]
            if href.startswith(("mailto:", "tel:", "data:", "javascript:", "//", "#")):
                continue
            if not _existe_destino_interno(out, href):
                rotos.append((str(html_file.relative_to(out)), href))
    assert rotos == []


# --- Calculadora de ingreso neto real + semáforo (auditoría Gemini Top 2) ---


def test_compute_net_paypal_coincide_con_ejemplo_de_la_guia():
    # La guía: US$100 por PayPal en un pago -> US$94,49 tras la recepción
    # (4,45% + US$0,30 + IVA) y ~US$90,65 tras la conversión (~9% total).
    result = B.compute_net(100.0, "paypal", 1)
    assert result is not None
    assert result["receive_fee"] + result["fixed_fee"] == pytest.approx(5.51, abs=0.01)
    assert result["fixed_included"] is True
    assert result["net"] == pytest.approx(90.65, abs=0.01)


def test_compute_net_paypal_sin_frecuencia_no_resta_la_fija():
    sin_freq = B.compute_net(100.0, "paypal", None)
    con_freq = B.compute_net(100.0, "paypal", 1)
    assert sin_freq is not None and con_freq is not None
    assert sin_freq["fixed_included"] is False
    assert sin_freq["fixed_fee"] == 0.0
    assert sin_freq["net"] > con_freq["net"]


def test_compute_net_stripe_sin_comision_documentada():
    result = B.compute_net(1000.0, "stripe", 4.33)
    assert result is not None
    assert result["net"] == 1000.0
    assert result["receive_fee"] == 0.0
    assert result["fx_fee"] == 0.0


def test_compute_net_wise_devuelve_rango():
    result = B.compute_net(1000.0, "wise")
    assert result is not None
    assert result["net"] is None
    assert result["net_min"] == pytest.approx(990.0)
    assert result["net_max"] == pytest.approx(996.0)


def test_compute_net_metodo_sin_comision_documentada_devuelve_none():
    assert B.compute_net(1000.0, "airtm") is None
    assert B.compute_net(1000.0, "dots") is None


def test_pay_method_options_solo_medios_con_comision_conocida():
    assert B.pay_method_options("Stripe") == ["stripe"]
    assert B.pay_method_options("PayPal") == ["paypal"]
    assert B.pay_method_options("Stripe o PayPal") == ["stripe", "paypal"]
    assert B.pay_method_options("PayPal, Airtm o transferencia ACH") == ["paypal"]
    assert B.pay_method_options("Dots (PayPal, Venmo y tarjetas)") == []
    assert B.pay_method_options(None) == []


def test_truth_semaphore_niveles_con_datos_reales():
    roles = {r["id"]: r for r in load("roles.json")}
    plats = {p["id"]: p for p in load("platforms.json")}
    anyoneai = roles["financial-analysis-accounting-expert-anyoneai"]
    score, _ = B.truth_semaphore(anyoneai, plats["anyoneai"])
    assert score == 4
    assert B.semaforo_level(score) == "verde"
    mercor = roles["rubrics-expert-generalist-mercor"]
    score, _ = B.truth_semaphore(mercor, plats["mercor"])
    assert score == 3
    assert B.semaforo_level(score) == "ambar"
    telus = roles["global-ai-expert-evaluator-telus"]
    score, _ = B.truth_semaphore(telus, plats["telus"])
    assert score == 2
    assert B.semaforo_level(score) == "rojo"


def test_truth_semaphore_sin_plataforma_no_inventa_pasos():
    role = _card_role()
    _, checks = B.truth_semaphore(role, None)
    assert ("steps", False) in checks


def test_semaforo_html_muestra_los_cuatro_datos_y_el_aviso():
    empleo_tpl = (REPO / "src/templates/empleo.html").read_text(encoding="utf-8")
    role = _card_role(mexico_eligible=True, project_duration="2 meses")
    html_out = B.render_role_detail(
        empleo_tpl, role, _card_platform(apply_steps=["Paso 1"]), [], [], "trabajaia.com"
    )
    assert "Semáforo de veracidad y estabilidad del rol" in html_out
    assert "Información completa" in html_out
    assert "4 de 4 datos documentados" in html_out
    assert "Paga publicada · Documentado" in html_out
    assert "Duración del proyecto documentada · Documentado" in html_out
    assert "No es una garantía de contratación, paga ni estabilidad" in html_out


def test_semaforo_badge_en_tarjeta_de_rol():
    html_out = B.render_role_card(
        ROLE_CARD_TPL,
        _card_role(mexico_eligible=True),
        _card_platform(apply_steps=["Paso 1"]),
    )
    assert "Información parcial" in html_out
    assert "semaforo-badge--ambar" in html_out


def test_role_net_html_stripe_sin_comision_y_con_nota_fiscal():
    role = _card_role(pay="$80/hora", hours_per_week=25)
    platform = _card_platform(pay_method="Stripe", pay_frequency="Semanal")
    html_out = B.role_net_html(role, platform)
    assert "Bruto vs neto en este rol" in html_out
    # Ítem 1 (5 dic 2026): base explícita por cada $100 USD brutos, nunca
    # un mensual inventado (antes: $8,660 USD/mes a 80 × 25 × 4,33).
    assert "Por cada <strong>$100 USD brutos</strong>" in html_out
    assert "(tope $80/hora)" in html_out
    assert "USD/mes" not in html_out
    assert "Sin comisión de cobro documentada" in html_out
    assert "RESICO" in html_out
    assert "/mexico/" in html_out


def test_role_net_html_paypal_muestra_desglose_y_onboarding():
    roles = {r["id"]: r for r in load("roles.json")}
    plats = {p["id"]: p for p in load("platforms.json")}
    role = roles["android-ai-evaluator-spanish-mexico-outlier"]
    html_out = B.role_net_html(role, plats["outlier"])
    assert "PayPal" in html_out
    assert "Recepción" in html_out
    assert "Conversión" in html_out
    assert "Onboarding sin paga" in html_out
    assert "30–90 minutos por proyecto" in html_out



def test_role_net_html_mini_calculadora_mxn_editable():
    roles = {r["id"]: r for r in load("roles.json")}
    plats = {p["id"]: p for p in load("platforms.json")}
    role = roles["android-ai-evaluator-spanish-mexico-outlier"]
    html_out = B.role_net_html(role, plats["outlier"])
    assert "data-mini-neto" in html_out
    assert "Estimar en MXN (antes de impuestos)" in html_out
    assert "data-mini-hours" in html_out and 'value="10"' in html_out
    assert "data-mini-fee" in html_out
    assert "MXN/mes estimado" in html_out
    assert "no es un sueldo" in html_out
    sin_medio = B.role_net_html(_card_role(pay="$30/hora"), _card_platform())
    assert "data-mini-neto" not in sin_medio


def test_role_net_html_sin_medio_no_inventa_neto():
    role = _card_role(pay="$30/hora", hours_per_week=20)
    html_out = B.role_net_html(role, _card_platform())
    assert "Medio de cobro no publicado" in html_out
    assert "no se puede estimar el neto" in html_out
    assert "<table" not in html_out


def test_role_net_html_y_semaforo_en():
    roles = {r["id"]: r for r in load("roles.json")}
    plats = {p["id"]: p for p in load("platforms.json")}
    role = roles["rubrics-expert-generalist-mercor"]
    net_en = B.role_net_html(role, plats["mercor"], "en")
    assert "Gross vs net for this role" in net_en
    assert "No collection fee documented" in net_en
    assert "RESICO" in net_en
    assert "/mexico/" in net_en
    sem_en = B.semaforo_html(role, plats["mercor"], "en")
    assert "Role truthfulness and stability traffic light" in sem_en
    assert "Partial information" in sem_en
    assert "This is not a guarantee of hiring, pay, or stability" in sem_en


def test_build_site_calculadora_tiene_bruto_vs_neto(tmp_path):
    B.build_site(tmp_path)
    calc = (tmp_path / "calculadora" / "index.html").read_text(encoding="utf-8")
    assert "De bruto a neto" in calc
    assert 'id="net-method"' in calc
    assert 'id="net-frequency"' in calc
    assert "$2,598 USD" in calc  # bruto por defecto (30 × 20 × 4,33)
    assert "Neto mensual" in calc
    assert "RESICO" in calc
    calc_en = (tmp_path / "en" / "calculator" / "index.html").read_text(encoding="utf-8")
    assert "From gross to net" in calc_en
    assert 'id="net-method"' in calc_en
    assert "Net per month" in calc_en


def test_build_site_fichas_tienen_semaforo_y_neto(tmp_path):
    B.build_site(tmp_path)
    for lang_path, level_label, net_title in (
        ("empleos/rubrics-expert-generalist-mercor", "Información parcial", "Bruto vs neto"),
        ("en/jobs/rubrics-expert-generalist-mercor", "Partial information", "Gross vs net"),
    ):
        page = (tmp_path / lang_path / "index.html").read_text(encoding="utf-8")
        assert "semaforo--ambar" in page
        assert level_label in page
        assert net_title in page
    telus = (tmp_path / "empleos" / "global-ai-expert-evaluator-telus" / "index.html").read_text(encoding="utf-8")
    assert "semaforo--rojo" in telus
    assert "Medio de cobro no publicado" in telus
    assert "no se puede estimar el neto" in telus
    anyoneai = (tmp_path / "empleos" / "financial-analysis-accounting-expert-anyoneai" / "index.html").read_text(encoding="utf-8")
    assert "semaforo--verde" in anyoneai


# --- Páginas programáticas «Trabajar en [Plataforma] desde México» ---


def test_trabajar_slug_es_y_en():
    assert B.trabajar_slug("mercor") == "trabajar-en-mercor-desde-mexico"
    assert B.trabajar_slug("mercor", "en") == "work-at-mercor-from-mexico"
    assert B.trabajar_slug("babel-audio", "en") == "work-at-babel-audio-from-mexico"


def test_build_trabajar_meta_description_corta_todas_las_plataformas():
    platforms = load("platforms.json")
    for platform in platforms:
        for lang in ("es", "en"):
            for n in (0, 7):
                desc = B.build_trabajar_meta_description(platform, n, lang)
                assert len(desc) <= 160, f"{platform['id']} {lang} {n}: {len(desc)}"
    mercor = next(p for p in platforms if p["id"] == "mercor")
    assert B.build_trabajar_meta_description(mercor, 7).startswith(
        "Trabajar en Mercor desde México: $40–150 USD/hora."
    )
    assert "7 roles abiertos en TrabajaIA" in B.build_trabajar_meta_description(mercor, 7)
    assert "Acepta México" in B.build_trabajar_meta_description(mercor, 7)


def test_trabajar_page_blocks_elegibilidad_y_semaforo():
    platforms = {p["id"]: p for p in load("platforms.json")}
    roles = load("roles.json")
    mercor_roles = [r for r in roles if r["platform_id"] == "mercor"]
    blocks = B.trabajar_page_blocks(platforms["mercor"], mercor_roles)
    assert "acepta personas en México" in blocks["eligibility_html"]
    n_mercor = sum(1 for r in mercor_roles if r["status"] == "open")
    assert f"{n_mercor} roles abiertos" in blocks["eligibility_html"]
    assert "Paga declarada por la plataforma" in blocks["declared_pay_html"]
    assert "$40–150 USD/hora" in blocks["declared_pay_html"]
    assert "Cada rol listado lleva su semáforo" in blocks["semaforo_note_html"]
    # Sin elegibilidad verificada: nota honesta, nunca afirmar que sí.
    for pid in ("dataannotation", "begun"):
        blocks = B.trabajar_page_blocks(platforms[pid], [])
        assert "Elegibilidad desde México no verificada" in blocks["eligibility_html"]
        assert "Sin roles listados no hay semáforo" in blocks["semaforo_note_html"]
        assert "no se inventa uno para" in blocks["semaforo_note_html"]
    # Sin pay_range: estado vacío honesto (ninguna plataforma hoy, pero
    # el código no debe inventar una paga).
    sin_paga = dict(platforms["claru"])
    sin_paga["pay_range"] = None
    sin_paga["pay_range_en"] = None
    blocks = B.trabajar_page_blocks(sin_paga, [], "en")
    assert "No posted pay" in blocks["declared_pay_html"]


def test_build_trabajar_paginas_es_y_en(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    platforms = load("platforms.json")
    assert len(platforms) == 23
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    for platform in platforms:
        pid = platform["id"]
        es_path = f"/trabajar-en-{pid}-desde-mexico/"
        en_path = f"/en/work-at-{pid}-from-mexico/"
        assert es_path not in sitemap
        assert en_path not in sitemap
        es_file = out / f"trabajar-en-{pid}-desde-mexico" / "index.html"
        en_file = out / "en" / f"work-at-{pid}-from-mexico" / "index.html"
        assert es_file.is_file()
        assert en_file.is_file()
        es = es_file.read_text(encoding="utf-8")
        en = en_file.read_text(encoding="utf-8")
        assert f"<title>Trabajar en {platform['name']} desde México — TrabajaIA</title>" in es
        assert f"<title>Work at {platform['name']} from Mexico — TrabajaIA</title>" in en
        # hreflang ES <-> EN en ambas.
        assert f'hreflang="en" href="https://trabajaia.com{en_path}"' in es
        assert f'hreflang="es" href="https://trabajaia.com{es_path}"' in en
        # Enlace de vuelta a la ficha de plataforma.
        assert f'href="/plataformas/{pid}"' in es
        assert f'href="/en/platforms/{pid}"' in en
        # Paga declarada por la plataforma, etiquetada como tal.
        assert "Paga declarada por la plataforma" in es
        assert "Pay stated by the platform" in en
        # Cómo te pagan (con datos o «No publicado», nunca inventado).
        assert "Cómo te pagan" in es
        assert "How you get paid" in en
    # Con roles (Mercor, 10): estadísticas desde los roles, pasos y
    # semáforo por rol (un badge por tarjeta de rol).
    mercor = (out / "trabajar-en-mercor-desde-mexico" / "index.html").read_text(encoding="utf-8")
    assert "Paga típica (mediana)" in mercor
    assert "Pasos para postularte" in mercor
    n_mercor = sum(1 for r in open_roles() if r["platform_id"] == "mercor")
    assert mercor.count('class="semaforo-badge') == n_mercor  # un badge por rol
    assert f"{n_mercor} roles listados" in mercor
    # Sin roles (Claru): estado vacío honesto, sin semáforo inventado,
    # proceso no documentado.
    claru = (out / "trabajar-en-claru-desde-mexico" / "index.html").read_text(encoding="utf-8")
    assert "No tenemos roles individuales listados" in claru
    assert "Sin roles listados no hay semáforo" in claru
    assert "semaforo-badge" not in claru
    assert "no publica un paso a paso" in claru
    # Sin elegibilidad verificada: nota honesta en la propia página.
    dataannotation = (out / "trabajar-en-dataannotation-desde-mexico" / "index.html").read_text(encoding="utf-8")
    assert "Elegibilidad desde México no verificada" in dataannotation
    assert "Elegibilidad sin confirmar" in dataannotation
    # TELUS no tiene proceso documentado: nota honesta, no pasos inventados.
    telus = (out / "trabajar-en-telus-desde-mexico" / "index.html").read_text(encoding="utf-8")
    assert "no publica un paso a paso" in telus
    assert "Paga típica (mediana)" in telus  # sí tiene 2 roles con paga
    # Enlace desde cada ficha de plataforma (ES + EN).
    ficha = (out / "plataformas" / "mercor.html").read_text(encoding="utf-8")
    assert 'href="/trabajar-en-mercor-desde-mexico/"' in ficha
    ficha_en = (out / "en" / "platforms" / "mercor.html").read_text(encoding="utf-8")
    assert 'href="/en/work-at-mercor-from-mexico/"' in ficha_en
    # Enlace desde /mexico/: las 22 plataformas.
    mexico = (out / "mexico" / "index.html").read_text(encoding="utf-8")
    assert "Trabajar en cada plataforma desde México" in mexico
    for platform in platforms:
        assert f'href="/trabajar-en-{platform["id"]}-desde-mexico/"' in mexico


def test_build_sin_experiencia_solo_referido_mexico(tmp_path):
    # Landing principiante 19 dic: solo sin_experiencia + México + referido.
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "mexico" / "entrenamiento-ia-sin-experiencia" / "index.html").read_text(encoding="utf-8")
    assert "sin experiencia desde México" in page
    assert "trabajaia-sin-experiencia-es" in page
    assert "TELUS" not in page and "Outlier" not in page
    # Frescura + paga visible (loop 20 dic): sin inventar hora.
    assert "Revisados por última vez el" in page
    assert "con paga publicada" in page
    assert "{{ freshness_label }}" not in page
    mexico = (out / "mexico" / "index.html").read_text(encoding="utf-8")
    assert "/mexico/entrenamiento-ia-sin-experiencia/" in mexico


def test_direct_apply_html_secundario_y_contador_ia():
    html_out = B.direct_apply_html(_card_role(), _card_platform(), "es", 74, 77)
    assert "Directo sin referido" in html_out
    assert "https://example.com/jobs/spanish" in html_out
    assert "74 de 77 vacantes IA con enlace de referido en este corte" in html_out
    # Sin referido no se duplica el enlace directo (ya es el CTA).
    sin = B.direct_apply_html(_card_role(), _card_platform(referral_url=None), "es", 74, 77)
    assert "Directo sin referido" not in sin
    assert "74 de 77" in sin


def test_terac_senior_design_terms_in_es_en_and_derivatives(tmp_path):
    B.build_site(tmp_path)
    role_id = "senior-designers-art-directors-help-detect-ai-generated-design-terac"
    for prefix, terms, schedule, apply in (
        ("empleos", "Sprint de la primera semana: US$350/hora, luego US$250/hora",
         "10–20 h/semana durante 3–5 semanas", "Aplicar en Terac"),
        ("en/jobs", "First-week sprint: US$350/hr, then US$250/hr",
         "10–20 h/week for 3–5 weeks", "Apply at Terac"),
    ):
        html = (tmp_path / prefix / role_id / "index.html").read_text()
        data = [json.loads(block) for block in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', html, re.S
        )]
        posting = next(item for item in data if item["@type"] == "JobPosting")
        assert terms in posting["description"]
        assert schedule in posting["description"]
        assert "baseSalary" not in posting
        assert terms in html and schedule in html
        assert "https://terac.com/refer/24a8f6c7" in html
        assert "https://terac.com/opportunities/qlduP6QFzFhLPZCt" in html
        assert apply in html

    home = (tmp_path / "index.html").read_text()
    roles = load("roles.json")
    platforms = {platform["id"]: platform for platform in load("platforms.json")}
    role = next(role for role in roles if role["id"] == role_id)
    [card], _, _ = B.build_home_v5_payload([role], [], platforms, {}, {})
    assert card["payMin"] == card["payMax"] == 250
    assert card["firstWeekSprintPayUsd"] == 350
    assert card["publishedSchedule"] == "10–20 h/semana durante 3–5 semanas"
    assert card["pay"] in home
    api = json.loads((tmp_path / "api/vacantes.json").read_text())
    entry = next(item for item in api["vacantes"] if item["id"] == role_id)
    assert entry["paga_publicada"] == card["pay"]
    assert entry["paga_sprint_primera_semana_usd_hora"] == 350
    assert entry["paga_max_usd_hora"] == 250
    assert entry["dedicacion_publicada"] == card["publishedSchedule"]


def test_terac_video_closed_history_keeps_urls_out_of_active_catalog(tmp_path):
    import xml.etree.ElementTree as ET

    B.build_site(tmp_path)
    role_id = "video-annotators-paid-task-on-ai-training-data-terac"
    role = next(item for item in load("roles.json") if item["id"] == role_id)
    assert B.build_job_posting_jsonld(role) == ""

    xml_ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sitemap = ET.parse(tmp_path / "sitemap.xml")
    dates = {
        item.findtext("s:loc", namespaces=xml_ns): item.findtext("s:lastmod", namespaces=xml_ns)
        for item in sitemap.findall("s:url", xml_ns)
    }
    for prefix, status, verified in (
        ("empleos", "Cerrada por Terac", "Cierre verificado el"),
        ("en/jobs", "Closed by Terac", "Closure verified on"),
    ):
        path = f"{prefix}/{role_id}/"
        page = (tmp_path / path / "index.html").read_text()
        assert status in page
        assert verified in page
        assert '<time datetime="2026-12-21">' in page
        assert role["url"] in page
        assert "terac.com/refer/" not in page
        assert "sticky-apply" not in page
        assert "JobPosting" not in page
        assert f'<link rel="canonical" href="https://trabajaia.com/{path}">' in page
        # Ficha cerrada fuera del sitemap (poda 1 ene 2027: el sitemap
        # no apunta a fichas cerradas con 301/noindex).
        assert f"https://trabajaia.com/{path}" not in dates

    for path in ("index.html", "en/index.html", "empleos/index.html", "en/jobs/index.html",
                 "vacantes.json", "api/vacantes.json", "descubre/index.html", "feed.xml"):
        assert role_id not in (tmp_path / path).read_text(), path
