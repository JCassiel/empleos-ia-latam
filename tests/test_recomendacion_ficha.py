from datetime import timedelta

from build import hoy_mexico, role_recommendation


def vacancy(role_id, pay, **overrides):
    return {
        "id": role_id,
        "type": "Evaluación",
        "status": "open",
        "pay": pay,
        "last_verified": hoy_mexico().isoformat(),
        **overrides,
    }


def test_compares_minimum_with_other_open_roles_of_same_type():
    role = vacancy("target", "$30–100/hora")
    catalog = [
        role,
        vacancy("first", "$10–200/hora"),
        vacancy("second", "$20/hora"),
        vacancy("third", "$40/hora"),
        vacancy("closed", "$100/hora", status="closed"),
        vacancy("other-type", "$100/hora", type="Voz"),
        vacancy("ceiling", "Hasta $100/hora"),
        vacancy("task", "$50/tarea"),
        vacancy("no-unit", "$500"),
    ]
    label, basis = role_recommendation(role, catalog, "es")
    assert label == "Priorízala por la paga."
    assert "US$30/h frente a US$20/h" in basis
    assert "otras 3 vacantes" in basis
    label, basis = role_recommendation({**role, "pay": "$15/hora"}, catalog, "en")
    assert label == "Compare higher-paying options first."
    assert "across 3 other open roles" in basis
    assert role_recommendation({**role, "pay": "$20/hora"}, catalog, "en")[0] == "On par for pay."


def test_missing_pay_small_sample_and_stale_verification():
    role = vacancy("target", "$20/hora")
    peers = [vacancy(str(i), "$10/hora") for i in range(3)]
    assert role_recommendation(role, peers[:2], "es")[0] == "Compara según tu perfil."
    assert role_recommendation({**role, "pay": None}, peers, "en")[0] == "Compare on fit."
    old = (hoy_mexico() - timedelta(days=31)).isoformat()
    label, basis = role_recommendation({**role, "last_verified": old}, peers, "es")
    assert label == "Confirma primero que sigue abierta."
    assert "otras 3 vacantes" in basis
