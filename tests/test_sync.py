"""Tests de scripts/sync_vacancies.py: reglas de calidad del pipeline.

Estas reglas son el corazón del proyecto: qué se publica y qué no.
El caso más importante: un rol aplicado y RECHAZADO jamás se publica
(el Mercor Rubric Reviewer), aunque el resto de sus datos sea válido.
"""

import json

import sync_vacancies as S

PLATFORMS = {S.norm_name("Mercor"): {"id": "mercor", "name": "Mercor"}}


def entry(**overrides):
    e = {
        "title": "Spanish Linguistic Expert",
        "platform": "Mercor",
        "url": "https://mercor.com/jobs/spanish",
        "status": "ALERTADO",
        "note": "",
        "pay": "$50/hr",
        "first_seen": "2026-12-01",
    }
    e.update(overrides)
    return e


# --- parse_pay: la paga nunca se inventa ni se recorta ---


def test_parse_pay_simple():
    assert S.parse_pay("$35/hora") == ("$35/hora", None, 35.0)
    assert S.parse_pay("$120/hr") == ("$120/hora", None, 120.0)


def test_parse_pay_rango_con_guion_y_un_solo_signo():
    # Forma real de los datos: "$85-110/hr" (un solo $, guion).
    # El rango completo debe conservarse, no solo el mínimo.
    assert S.parse_pay("$85-110/hr") == ("$85–$110/hora", None, 85.0)


def test_parse_pay_rango_con_guion_largo_y_hora():
    assert S.parse_pay("$85–110/hora") == ("$85–$110/hora", None, 85.0)
    assert S.parse_pay("$40–75/hora") == ("$40–$75/hora", None, 40.0)


def test_parse_pay_rango_con_dos_signos():
    assert S.parse_pay("$85-$110/hr") == ("$85–$110/hora", None, 85.0)


def test_parse_pay_por_tarea_no_inventa_hora():
    pay, note, low = S.parse_pay("$54/task")
    assert pay is None
    assert note == "$54/task"
    assert low is None


def test_parse_pay_sin_paga():
    assert S.parse_pay("not published") == (None, "No publicada.", None)
    assert S.parse_pay("") == (None, "No publicada.", None)


def test_parse_pay_estimado_no_es_paga_publicada():
    # "not published (est. $12-25/hr)": el estimado no es una paga
    # verificada; se conserva como contexto en la nota, no como paga.
    assert S.parse_pay("not published (est. $12-25/hr)") == (
        None, "No publicada. (est. $12-25/hr)", None,
    )


def test_parse_pay_below_sin_cifra():
    assert S.parse_pay("$9/hr - BELOW floor") == ("$9/hora", "BELOW floor", 9.0)


# --- derive_difficulty ---


def test_derive_difficulty():
    assert S.derive_difficulty({"title": "QA Rater", "status": "", "note": ""}) == "sencilla"
    assert S.derive_difficulty({"title": "Search Engine Evaluator", "status": "", "note": ""}) == "sencilla"
    assert S.derive_difficulty({"title": "Rubrics Expert", "status": "", "note": "difícil"}) == "alta"
    assert S.derive_difficulty({"title": "Finance Specialist", "status": "", "note": "CPA"}) == "alta"
    assert S.derive_difficulty({"title": "Data Analysis Expert", "status": "", "note": ""}) == "media"
    # Recalibración 14 dic 2026: piso de paga alto = especialista.
    assert S.derive_difficulty({"title": "Finance Experts", "pay": "$100/hora"}) == "alta"
    assert S.derive_difficulty({"title": "Accountant", "pay": "$80–$150/hora"}) == "alta"
    assert S.derive_difficulty({"title": "Generalist Annotator", "pay": "$20–$160/hora"}) == "media"
    assert S.derive_difficulty({"title": "Board-Certified Dermatologists", "pay": "$200/hora"}) == "alta"
    assert S.derive_difficulty({"title": "Spanish Bilingual Expert", "pay": "$30/hora"}) == "media"


# --- decide: la decisión de publicar ---


def test_decide_publica_rol_valido():
    role, reason = S.decide(entry(), PLATFORMS)
    assert reason == ""
    assert role is not None
    assert role["id"] == "spanish-linguistic-expert-mercor"
    assert role["pay"] == "$50/hora"
    assert role["mexico_eligible"] is True
    assert role["status"] == "open"
    # P2-6: un rol nuevo nace verificado en su first_seen.
    assert role["last_verified"] == role["first_seen"] == "2026-12-01"


def test_decide_publica_rol_con_estimado_como_paga_no_publicada():
    role, reason = S.decide(entry(pay="not published (est. $12-25/hr)"), PLATFORMS)
    assert role is not None, reason
    assert role["pay"] is None
    assert role["pay_note"] == "No publicada. (est. $12-25/hr)"


def test_decide_nunca_publica_rol_rechazado():
    # El caso del Rubric Reviewer: aplicado y "Not selected".
    role, reason = S.decide(
        entry(title="AI Evaluation Rubric Reviewer", status="applied", note="Not selected", pay="$40–75/hora"),
        PLATFORMS,
    )
    assert role is None
    assert "no publicable" in reason


def test_decide_nunca_publica_declined_ni_us_only():
    for status, note in [
        ("ALERTADO", "declined"),
        ("ALERTADO", "us only"),
        ("ALERTADO", "mexico not eligible"),
        ("ALERTADO", "master"),
    ]:
        role, _ = S.decide(entry(status=status, note=note), PLATFORMS)
        assert role is None, f"debió saltar: status={status} note={note}"


def test_decide_publica_rol_sencillo_desde_6():
    # Regla laxa (1 dic 2026): los roles sencillos se publican desde $6/hora.
    role, reason = S.decide(entry(title="Search Engine Evaluator", pay="$6/hr"), PLATFORMS)
    assert role is not None, reason
    assert role["difficulty"] == "sencilla"


def test_decide_publica_rol_sencillo_9_dolares():
    role, reason = S.decide(entry(title="QA Rater", pay="$9/hr"), PLATFORMS)
    assert role is not None, reason


def test_decide_salta_rol_medio_bajo_10():
    role, reason = S.decide(entry(title="Generalist Evaluator", pay="$9/hr"), PLATFORMS)
    assert role is None
    assert "bajo el piso" in reason


def test_decide_salta_paga_menor_que_6_aunque_sea_sencillo():
    role, reason = S.decide(entry(title="Search Engine Evaluator", pay="$5/hr"), PLATFORMS)
    assert role is None
    assert "bajo el piso" in reason


def test_decide_reevalua_excluded_below_floor_para_rol_sencillo():
    role, reason = S.decide(
        entry(title="Search Engine Evaluator", status="EXCLUDED - below floor", pay="$9/hr"),
        PLATFORMS,
    )
    assert role is not None, reason


def test_decide_salta_falta_titulo_url_o_https():
    assert S.decide(entry(title=""), PLATFORMS)[0] is None
    assert S.decide(entry(url=""), PLATFORMS)[0] is None
    assert S.decide(entry(url="http://mercor.com/jobs/x"), PLATFORMS)[0] is None


def test_decide_salta_url_indice_y_plataforma_desconocida():
    assert S.decide(entry(url="https://aitrainerhq.com/jobs"), PLATFORMS)[0] is None
    assert S.decide(entry(platform="Plataforma Nueva"), PLATFORMS)[0] is None


def test_decide_salta_first_seen_invalido():
    assert S.decide(entry(first_seen="01/12/2026"), PLATFORMS)[0] is None
    assert S.decide(entry(first_seen=""), PLATFORMS)[0] is None


def test_slugify_y_norm_name():
    assert S.slugify("Evaluación en español") == "evaluacion-en-espanol"
    assert S.norm_name("Mercor") == "mercor"
    assert S.norm_name("TELUS Digital AI") == "telus digital ai"


# --- Logs estructurados (Fase A) ---


def test_format_decision_reproduce_formato_md():
    add = {"decision": "ADD", "platform": "Mercor", "title": "Spanish Linguistic Expert", "reason": "", "role_id": "spanish-linguistic-expert-mercor"}
    assert S.format_decision(add) == "ADD  Mercor | Spanish Linguistic Expert — id spanish-linguistic-expert-mercor"
    skip = {"decision": "SKIP", "platform": "Mercor", "title": "AI Evaluation Rubric Reviewer", "reason": "status no publicable (applied)", "role_id": None}
    assert S.format_decision(skip) == "SKIP Mercor | AI Evaluation Rubric Reviewer — status no publicable (applied)"


def test_build_log_payload_es_consultable():
    decisions = [
        {"decision": "ADD", "platform": "Mercor", "title": "Spanish Linguistic Expert", "reason": "", "role_id": "spanish-linguistic-expert-mercor"},
        {"decision": "SKIP", "platform": "Mercor", "title": "AI Evaluation Rubric Reviewer", "reason": "status no publicable (applied)", "role_id": None},
    ]
    payload = S.build_log_payload("2026-12-01", "actualizadas", True, 73, 1, decisions, deploy="OK", commit="datos: 1 roles nuevos")
    assert payload["reviewed"] == 73
    assert payload["new"] == 1
    assert payload["deploy"] == "OK"
    assert json.loads(json.dumps(payload)) == payload  # serializable a JSON
    rechazados = [d for d in payload["decisions"] if d["decision"] == "SKIP" and "no publicable" in d["reason"]]
    assert len(rechazados) == 1
    assert rechazados[0]["title"] == "AI Evaluation Rubric Reviewer"


def test_write_logs_escribe_md_y_json(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "LOG_DIR", tmp_path)
    payload = S.build_log_payload("2026-12-01", "ok", False, 0, 0, [])
    S.write_logs("2026-12-01", ["# Sync 2026-12-01", ""], payload)
    assert (tmp_path / "sync-log-2026-12-01.md").exists()
    data = json.loads((tmp_path / "sync-log-2026-12-01.json").read_text(encoding="utf-8"))
    assert data["date"] == "2026-12-01"
    assert data["decisions"] == []
