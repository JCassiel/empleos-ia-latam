import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build


def test_landing_faq_visible_y_schema_coinciden():
    visible, jsonld = build.landing_faq(
        "Vacantes en español", 10, "el título dice Spanish",
        "revisados el 28 dic")
    assert "Preguntas frecuentes" in visible
    assert "Hoy hay 10 roles abiertos" in visible
    d = json.loads(re.search(r">(.+)</script>", jsonld).group(1))
    assert d["@type"] == "FAQPage" and len(d["mainEntity"]) == 2
    assert "10 roles" in d["mainEntity"][0]["acceptedAnswer"]["text"]
    assert "Cassiel" not in visible + jsonld


def test_landing_faq_vacia_honesta():
    visible, _ = build.landing_faq("X", 0, "criterio", "sin roles")
    assert "Hoy no hay roles" in visible


def test_landing_faq_paga_solo_con_mediana():
    visible, jsonld = build.landing_faq(
        "X", 10, "criterio", "revisados el 28 dic",
        " · mediana publicada US$40/h (n=8) · top 10% desde US$90/h")
    assert "¿Cuánto pagan estos roles?" in visible
    assert "mediana publicada US$40/h (n=8)" in visible
    d = json.loads(re.search(r">(.+)</script>", jsonld).group(1))
    assert len(d["mainEntity"]) == 3
    assert "top 10% desde US$90/h" in d["mainEntity"][2]["acceptedAnswer"]["text"]
    visible2, _ = build.landing_faq("X", 2, "criterio", "hoy", "")
    assert "¿Cuánto pagan" not in visible2


def test_landing_faq_nuevas_solo_con_conteo_real():
    visible, jsonld = build.landing_faq(
        "X", 10, "criterio", "revisados el 28 dic", "",
        "2 vacantes se agregaron el 28 dic 2026")
    assert "¿Hay vacantes nuevas en esta lista?" in visible
    assert "2 vacantes se agregaron el 28 dic 2026" in visible
    d = json.loads(re.search(r">(.+)</script>", jsonld).group(1))
    assert any("nuevas" in q["name"] for q in d["mainEntity"])
    visible2, _ = build.landing_faq("X", 10, "criterio", "hoy", "", "")
    assert "¿Hay vacantes nuevas" not in visible2


def test_top_pay_platform_solo_mediana_n3_sin_empate():
    roles = ([{"platform": "A", "pay": "$40-60/hora"}] * 3
             + [{"platform": "B", "pay": "$10-20/hora"}] * 3
             + [{"platform": "C", "pay": "Hasta $200/hora"}] * 5)
    label = build.top_pay_platform_label(roles)
    assert label.startswith("A, con mediana publicada de US$50/h en 3 roles")
    assert build.top_pay_platform_label(roles[:2]) == ""
    empate = ([{"platform": "A", "pay": "$50/hora"}] * 3
              + [{"platform": "B", "pay": "$50/hora"}] * 3)
    assert build.top_pay_platform_label(empate) == ""
    visible, jsonld = build.landing_faq(
        "X", 6, "criterio", "hoy", "", "", label)
    assert "¿Qué plataforma paga más en esta lista?" in visible
    assert "mediana publicada de US$50/h" in jsonld


def test_most_roles_platform_n3_sin_empate_ni_duplicar_paga():
    roles = ([{"platform": "A"}] * 4 + [{"platform": "B"}] * 3
             + [{"platform": "C"}] * 1)
    label = build.most_roles_platform_label(roles)
    assert label == "A, con 4 de los 8 roles de esta lista"
    assert build.most_roles_platform_label(roles[:2]) == ""
    empate = [{"platform": "A"}] * 3 + [{"platform": "B"}] * 3
    assert build.most_roles_platform_label(empate) == ""
    # misma plataforma que la FAQ de paga: se fusiona, no se omite
    assert build.most_roles_platform_label(
        roles, "A, con mediana publicada de US$50/h en 3 roles") == label
    visible, jsonld = build.landing_faq(
        "X", 8, "criterio", "hoy", "", "", "", label)
    assert "¿Qué plataforma tiene más vacantes en esta lista?" in visible
    assert "4 de los 8 roles" in jsonld


def test_landing_faq_combinada_misma_plataforma_lidera_ambas():
    visible, jsonld = build.landing_faq(
        "X", 8, "criterio", "hoy", "", "",
        "A, con mediana publicada de US$50/h en 3 roles",
        "A, con 4 de los 8 roles de esta lista")
    assert "¿Qué plataforma tiene más vacantes y paga más en esta lista?" in visible
    assert "4 de los 8 roles" in visible and "US$50/h" in visible
    assert "¿Qué plataforma paga más en esta lista?" not in visible
    assert "tiene más vacantes y paga más" in jsonld
    # distintas: dos FAQ separadas
    v2, _ = build.landing_faq(
        "X", 8, "criterio", "hoy", "", "",
        "A, con mediana publicada de US$50/h en 3 roles",
        "B, con 4 de los 8 roles de esta lista")
    assert "¿Qué plataforma paga más en esta lista?" in v2
    assert "¿Qué plataforma tiene más vacantes en esta lista?" in v2


def test_landing_faq_elegibilidad_mexico_solo_registrada():
    roles = [{"mexico_eligible": True}, {"mexico_eligible": True},
             {"mexico_eligible": False}, {}]
    label = build.mexico_eligible_label(roles)
    assert label == ("Sí: 2 de los 4 roles de esta lista están "
                     "registrados como elegibles desde México")
    visible, jsonld = build.landing_faq(
        "X", 4, "criterio", "hoy", "", "", "", "", label)
    assert "¿Puedo postular desde México?" in visible
    assert "2 de los 4 roles" in jsonld
    assert build.mexico_eligible_label([]) == ""
    assert build.mexico_eligible_label([{"mexico_eligible": False}]) == ""
    v2, _ = build.landing_faq("X", 2, "criterio", "hoy")
    assert "¿Puedo postular desde México?" not in v2


def test_landing_share_text_conteo_vivo_solo_con_roles():
    roles = [{"platform_id": "a"}, {"platform_id": "a"}, {"platform_id": "b"}]
    txt = build.landing_share_text("Vacantes en español", roles)
    assert txt == "Vacantes en español: 3 roles abiertos en 2 plataformas hoy"
    assert build.landing_share_text("Vacantes en español", []) == "Vacantes en español"
    uno = build.landing_share_text("X", [{"platform": "A"}])
    assert uno == "X: 1 rol abierto en 1 plataforma hoy"


def test_landing_share_text_mediana_solo_n3_rangos_completos():
    roles = [{"platform_id": "a", "pay": "$40-60/hora"},
             {"platform_id": "b", "pay": "$20-40/hora"},
             {"platform_id": "c", "pay": "$10-30/hora"},
             {"platform_id": "d", "pay": "Hasta $200/hora"}]
    txt = build.landing_share_text("Vacantes", roles)
    assert "mediana publicada US$30/h" in txt
    pocos = build.landing_share_text("Vacantes", roles[:2])
    assert "mediana" not in pocos


def test_landing_share_text_altos_50_solo_con_muestra():
    roles = [{"platform_id": "a", "pay": "$40-60/hora"},
             {"platform_id": "b", "pay": "$60-80/hora"},
             {"platform_id": "c", "pay": "$10-30/hora"}]
    txt = build.landing_share_text("Vacantes", roles)
    assert "2 en US$50+/h" in txt
    pocos = build.landing_share_text("Vacantes", roles[:2])
    assert "US$50+" not in pocos


def test_landing_share_text_elegibles_mexico_solo_registrados():
    roles = [{"platform_id": "a", "mexico_eligible": True},
             {"platform_id": "b", "mexico_eligible": True},
             {"platform_id": "c", "mexico_eligible": False}]
    assert "2 elegibles desde México" in build.landing_share_text("V", roles)
    todos = build.landing_share_text("V", roles[:2])
    assert "todos elegibles desde México" in todos
    ninguno = build.landing_share_text("V", [{"platform_id": "x"}])
    assert "elegibles desde México" not in ninguno


def test_landing_share_text_plataforma_top_solo_sin_empate():
    roles = ([{"platform": "Mercor"}] * 4 + [{"platform": "Alignerr"}] * 2)
    assert "más en Mercor (4)" in build.landing_share_text("V", roles)
    empate = [{"platform": "A"}] * 3 + [{"platform": "B"}] * 3
    assert "más en" not in build.landing_share_text("V", empate)
    pocos = [{"platform": "A"}] * 2
    assert "más en" not in build.landing_share_text("V", pocos)



def test_landing_share_text_rango_habitual_solo_n8():
    roles = [{"platform_id": str(i), "pay": f"${v}-{v}/hora"}
             for i, v in enumerate([10, 20, 30, 40, 50, 60, 70, 80])]
    txt = build.landing_share_text("Vacantes", roles)
    assert "rango habitual US$27.5–62.5/h" in txt
    pocos = build.landing_share_text("Vacantes", roles[:7])
    assert "rango habitual" not in pocos
    iguales = [{"platform_id": str(i), "pay": "$30-30/hora"} for i in range(8)]
    assert "rango habitual" not in build.landing_share_text("V", iguales)


def test_landing_share_text_nuevas_ultima_revision_solo_fecha_alta():
    roles = [{"platform_id": "a", "first_seen": "2026-12-28",
              "last_verified": "2026-12-28"},
             {"platform_id": "b", "first_seen": "2026-12-28",
              "last_verified": "2026-12-27"},
             {"platform_id": "c", "first_seen": "2026-12-20",
              "last_verified": "2026-12-28"}]
    txt = build.landing_share_text("V", roles)
    assert "2 agregadas en la última revisión (2026-12-28)" in txt
    sin = build.landing_share_text("V", roles[2:])
    assert "última revisión" not in sin
    todas = build.landing_share_text("V", roles[:2])
    assert "última revisión" not in todas


def test_landing_share_text_agregadas_7_dias_solo_suma_sobre_ultima():
    roles = [{"platform_id": "a", "first_seen": "2026-12-29",
              "last_verified": "2026-12-29"},
             {"platform_id": "b", "first_seen": "2026-12-24",
              "last_verified": "2026-12-29"},
             {"platform_id": "c", "first_seen": "2026-12-10",
              "last_verified": "2026-12-29"}]
    txt = build.landing_share_text("V", roles)
    assert "1 agregada en la última revisión (2026-12-29)" in txt
    assert "2 agregadas en los 7 días previos a la última revisión (2026-12-29)" in txt
    # Sin suma sobre la ultima revision no se repite el dato.
    sin_suma = build.landing_share_text("V", [roles[0], roles[2]])
    assert "7 días previos" not in sin_suma
    # Todas dentro de 7 dias: no se presume (seria el total).
    todas = build.landing_share_text("V", roles[:2])
    assert "7 días previos" not in todas


def test_landing_share_text_revisadas_7d_solo_last_verified():
    roles = [{"platform_id": "a", "last_verified": "2026-12-29"},
             {"platform_id": "b", "last_verified": "2026-12-25"},
             {"platform_id": "c", "last_verified": "2026-11-25"}]
    txt = build.landing_share_text("V", roles)
    assert "2 revisadas en los 7 días previos a la última revisión (2026-12-29)" in txt
    todas = build.landing_share_text("V", roles[:2])
    assert "revisadas en los 7 días" not in todas


def test_share_plataforma_que_mas_agrego_en_7_dias_solo_real():
    roles = ([{"platform": "Mercor", "first_seen": "2026-12-28",
               "last_verified": "2026-12-29"}] * 3
             + [{"platform": "Alignerr", "first_seen": "2026-12-01",
                 "last_verified": "2026-12-29"}] * 2)
    txt = build.landing_share_text("Roles", roles)
    assert "la que más agregó en 7 días: Mercor (3)" in txt
    empate = ([{"platform": "Mercor", "first_seen": "2026-12-28",
                "last_verified": "2026-12-29"}] * 3
              + [{"platform": "Alignerr", "first_seen": "2026-12-28",
                  "last_verified": "2026-12-29"}] * 3)
    assert "la que más agregó" not in build.landing_share_text("Roles", empate)


def test_share_plataformas_que_agregaron_en_7_dias_solo_amplitud():
    roles = ([{"platform": "Mercor", "first_seen": "2026-12-28",
               "last_verified": "2026-12-29"}]
             + [{"platform": "Alignerr", "first_seen": "2026-12-27",
                 "last_verified": "2026-12-29"}]
             + [{"platform": "Terac", "first_seen": "2026-12-01",
                 "last_verified": "2026-12-29"}] * 2)
    assert "2 plataformas agregaron en 7 días" in build.landing_share_text("Roles", roles)
    una = roles[:1] + roles[2:]
    assert "plataformas agregaron" not in build.landing_share_text("Roles", una)



def test_share_ritmo_7_dias_frente_a_previos_solo_ambas_ventanas():
    roles = ([{"platform": "Mercor", "first_seen": "2026-12-28",
               "last_verified": "2026-12-29"}] * 2
             + [{"platform": "Alignerr", "first_seen": "2026-12-20",
                 "last_verified": "2026-12-29"}]
             + [{"platform": "Terac", "first_seen": "2026-12-01",
                 "last_verified": "2026-12-29"}] * 2)
    assert "ritmo: 2 agregadas en 7 días frente a 1 en los 7 previos" in build.landing_share_text("Roles", roles)
    sin_previas = roles[:2] + roles[3:]
    assert "ritmo:" not in build.landing_share_text("Roles", sin_previas)


def test_share_la_que_mas_acelero_solo_ambas_ventanas_sin_empate():
    roles = ([{"platform": "Mercor", "first_seen": "2026-12-28",
               "last_verified": "2026-12-29"}] * 4
             + [{"platform": "Mercor", "first_seen": "2026-12-20",
                 "last_verified": "2026-12-29"}]
             + [{"platform": "Terac", "first_seen": "2026-12-01",
                 "last_verified": "2026-12-29"}] * 2)
    assert "la que más aceleró: Mercor (4 en 7 días frente a 1 en los 7 previos)" in build.landing_share_text("Roles", roles)
    sin_previas = roles[:4] + roles[5:]
    assert "aceleró" not in build.landing_share_text("Roles", sin_previas)


def test_share_plataformas_sin_altas_pero_abiertas_solo_verificadas():
    roles = ([{"platform": "Mercor", "first_seen": "2026-12-01", "last_verified": "2026-12-29"}] * 2
             + [{"platform": "Terac", "first_seen": "2026-12-02", "last_verified": "2026-12-28"}] * 2)
    assert "2 plataformas sin altas en 7 días pero con vacantes abiertas" in build.landing_share_text("Roles", roles)
    viejas = roles[:2] + [dict(r, last_verified="2026-12-10") for r in roles[2:]]
    assert "sin altas" not in build.landing_share_text("Roles", viejas)


def test_faq_plataformas_quietas_solo_verificadas():
    roles = ([{"platform": "Mercor", "first_seen": "2026-12-01", "last_verified": "2026-12-29"}] * 2
             + [{"platform": "Terac", "first_seen": "2026-12-02", "last_verified": "2026-12-28"}] * 2)
    label = build.quiet_platforms_label(roles)
    assert "2 plataformas de esta lista (Mercor (2 roles abiertos), Terac (2 roles abiertos))" in label
    visible, jsonld = build.landing_faq("X", 4, "c", "f", quiet_label=label)
    assert "¿Sigue habiendo trabajo si no hay vacantes nuevas?" in visible
    assert "¿Sigue habiendo trabajo si no hay vacantes nuevas?" in jsonld
    viejas = roles[:2] + [dict(r, last_verified="2026-12-10") for r in roles[2:]]
    assert build.quiet_platforms_label(viejas) == ""
    con_altas = [dict(r, first_seen="2026-12-29") if r["platform"] == "Terac" else r for r in roles]
    assert build.quiet_platforms_label(con_altas) == ""
    # Loop 30 dic 2026 05:53: enlace solo si la ficha existe.
    con_id = [dict(r, platform_id=r["platform"].lower()) for r in roles]
    links = build.quiet_platform_links(con_id, {"mercor"})
    assert links == {"Mercor": "mercor"}
    visible2, jsonld2 = build.landing_faq(
        "X", 4, "c", "f", quiet_label=label, quiet_links=links)
    assert '<a href="/plataformas/mercor/">Mercor</a> (2 roles abiertos)' in visible2
    assert "/plataformas/mercor/" not in jsonld2


def test_faq_plataforma_top_enlaza_ficha_solo_si_existe():
    roles = [{"platform": "Mercor", "platform_id": "mercor"},
             {"platform": "Terac", "platform_id": "terac"}]
    links = build.platform_label_links(
        ["Mercor, con mediana publicada de US$50/h en 3 roles",
         "Terac, con 5 de los 9 roles de esta lista"], roles, {"mercor"})
    assert links == {"Mercor": "mercor"}
    visible, jsonld = build.landing_faq(
        "X", 9, "c", "f", "", "",
        "Mercor, con mediana publicada de US$50/h en 3 roles",
        "Terac, con 5 de los 9 roles de esta lista",
        platform_links=links)
    assert '<a href="/plataformas/mercor/">Mercor</a>,' in visible
    assert "/plataformas/terac/" not in visible
    assert "/plataformas/mercor/" not in jsonld


def test_faq_como_pagan_solo_metodo_registrado():
    roles = [{"platform_id": "a"}, {"platform_id": "a"},
             {"platform_id": "b"}, {"platform_id": "c"}]
    plats = {"a": {"pay_method": "Stripe o PayPal"},
             "b": {"pay_method": "PayPal"},
             "c": {"pay_method": "Por confirmar"}}
    label = build.pay_methods_label(roles, plats)
    assert label == "PayPal (2 de 2 plataformas con método registrado), Stripe"
    assert build.pay_methods_label(roles[3:], plats) == ""
    visible, jsonld = build.landing_faq("X", 4, "c", "f",
                                        pay_methods=label)
    assert "¿Cómo pagan estas plataformas?" in visible
    assert '<a href="/por-pago/">en TrabajaIA</a>' in visible
    assert "/por-pago/" not in jsonld
    visible2, _ = build.landing_faq("X", 4, "c", "f")
    assert "¿Cómo pagan" not in visible2


def test_faq_como_pagan_enlaza_metodo_solo_con_landing():
    visible, jsonld = build.landing_faq(
        "X", 4, "c", "f", pay_methods="PayPal, Stripe",
        pay_method_links={"Stripe": "stripe"})
    assert '<a href="/por-pago/stripe/">Stripe</a>.' in visible
    assert "/por-pago/paypal/" not in visible
    assert "/por-pago/" not in jsonld


def test_faq_como_pagan_suma_plataformas_metodo_top():
    roles = [{"platform_id": "a"}, {"platform_id": "b"},
             {"platform_id": "c"}, {"platform_id": "c"}]
    plats = {"a": {"pay_method": "PayPal"},
             "b": {"pay_method": "PayPal"},
             "c": {"pay_method": "Stripe"}}
    label = build.pay_methods_label(roles, plats)
    assert label == "PayPal (2 de 3 plataformas con método registrado), Stripe"
    visible, jsonld = build.landing_faq(
        "X", 4, "c", "f", pay_methods=label,
        pay_method_links={"PayPal": "paypal"})
    assert '<a href="/por-pago/paypal/">PayPal</a> (2 de 3' in visible
    assert "/por-pago/paypal/" not in jsonld
    # Empate de plataformas entre metodos: sin conteo presumido.
    roles2 = [{"platform_id": "a"}, {"platform_id": "c"}]
    assert build.pay_methods_label(roles2, plats) == "PayPal, Stripe"


def test_faq_como_pagan_nombra_plataforma_unica_metodo_top():
    roles = [{"platform_id": "a"}, {"platform_id": "a"},
             {"platform_id": "b"}]
    plats = {"a": {"name": "Mercor", "pay_method": "Stripe"},
             "b": {"name": "Otra", "pay_method": "PayPal"}}
    assert build.pay_methods_label(roles, plats) == "Stripe (en Mercor), PayPal (en Otra)"
    # Sin nombre registrado no se inventa plataforma.
    plats["a"] = {"pay_method": "Stripe"}
    assert build.pay_methods_label(roles, plats) == "Stripe, PayPal (en Otra)"


def test_faq_como_pagan_enlaza_plataforma_nombrada_solo_si_existe():
    plats = {"mercor": {"name": "Mercor", "pay_method": "Stripe"},
             "b": {"name": "Otra", "pay_method": "PayPal"}}
    label = "Stripe (en Mercor), PayPal"
    links = build.pay_method_platform_link(label, plats)
    assert links == {"Mercor": "mercor"}
    assert build.pay_method_platform_link("Stripe (en Nadie), PayPal", plats) == {}
    assert build.pay_method_platform_link("Stripe, PayPal", plats) == {}
    visible, jsonld = build.landing_faq(
        "X", 4, "c", "f", pay_methods=label, pay_platform_links=links)
    assert '(en <a href="/plataformas/mercor/">Mercor</a>)' in visible
    assert "/plataformas/mercor/" not in jsonld


def test_landing_faq_pago_enlaza_calculadora_usd():
    visible, jsonld = build.landing_faq(
        "X", 10, "criterio", "hoy", pay_methods="PayPal (8)")
    assert '/cobrar-usd-latam/?utm_source=landing-faq' in visible
    assert "calcula cuánto te queda neto" in visible
    assert "<a href" not in jsonld.split("acceptedAnswer")[-1]
    visible2, _ = build.landing_faq("X", 10, "criterio", "hoy")
    assert "cobrar-usd-latam" not in visible2


def test_faq_como_pagan_segundo_metodo_plataforma_distinta():
    roles = [{"platform_id": "a"}, {"platform_id": "a"},
             {"platform_id": "b"}, {"platform_id": "b"}]
    plats = {"a": {"name": "Mercor", "pay_method": "Stripe o PayPal"},
             "b": {"name": "Otra", "pay_method": "PayPal"}}
    label = build.pay_methods_label(roles, plats)
    # PayPal lo usan dos plataformas: no se nombra una sola.
    assert "(en Otra)" not in label
    links = build.pay_method_platform_link(
        "Stripe (en Mercor), PayPal (en Otra)", plats)
    assert links == {"Mercor": "a", "Otra": "b"}


def test_faq_como_pagan_tercer_metodo_plataforma_distinta():
    roles = [{"platform_id": "a"}, {"platform_id": "a"},
             {"platform_id": "b"}, {"platform_id": "c"}]
    plats = {"a": {"name": "Mercor", "pay_method": "Stripe"},
             "b": {"name": "Otra", "pay_method": "PayPal"},
             "c": {"name": "Tercera", "pay_method": "Airtm"}}
    label = build.pay_methods_label(roles, plats)
    assert label == "Stripe (en Mercor), Airtm (en Tercera), PayPal (en Otra)" or \
        "(en Tercera)" in label and "(en Otra)" in label
    # Plataforma repetida en dos metodos: se nombra una sola vez.
    plats2 = {"a": {"name": "Mercor", "pay_method": "Stripe"},
              "b": {"name": "Otra", "pay_method": "PayPal o Airtm"}}
    label2 = build.pay_methods_label(roles[:3], plats2)
    assert label2.count("(en Otra)") <= 1
