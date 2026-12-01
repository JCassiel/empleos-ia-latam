"""Tests de scripts/ingest.py: validación de entrada y fusión de roles."""

import pytest

import ingest as I

KNOWN = {"mercor", "outlier"}


def valid_role(**overrides):
    role = {
        "id": "qa-rater-mercor",
        "title": "QA Rater",
        "platform": "Mercor",
        "platform_id": "mercor",
        "pay": "$9/hora",
        "pay_note": None,
        "url": "https://mercor.com/jobs/qa",
        "location": "Remoto",
        "mexico_eligible": True,
        "published": None,
        "closes": None,
        "type": "Entrenamiento de IA",
        "difficulty": "sencilla",
        "hours_per_week": None,
        "summary": "Rol de prueba.",
        "first_seen": "2026-12-01",
        "source": "Revisión diaria de vacantes 2026-12-01",
        "status": "open",
    }
    role.update(overrides)
    return role


def test_validate_incoming_acepta_rol_valido():
    assert I.validate_incoming_roles([valid_role()], KNOWN) == [valid_role()]


def test_validate_incoming_descarta_no_elegible_mexico():
    out = I.validate_incoming_roles([valid_role(mexico_eligible=False)], KNOWN)
    assert out == []


def test_validate_incoming_rechaza_campo_faltante():
    role = valid_role()
    del role["title"]
    with pytest.raises(ValueError, match="falta el campo requerido 'title'"):
        I.validate_incoming_roles([role], KNOWN)


def test_validate_incoming_rechaza_id_duplicado_en_entrada():
    with pytest.raises(ValueError, match="duplicado"):
        I.validate_incoming_roles([valid_role(), valid_role()], KNOWN)


def test_validate_incoming_rechaza_plataforma_desconocida():
    with pytest.raises(ValueError, match="no existe en platforms.json"):
        I.validate_incoming_roles([valid_role(platform_id="otra")], KNOWN)


def test_merge_agrega_nuevos_al_inicio():
    merged, stats = I.merge_roles([valid_role()], [valid_role(), valid_role(id="nuevo-outlier", platform_id="outlier")])
    assert stats["added"] == 1
    assert merged[0]["id"] == "nuevo-outlier"


def test_merge_conserva_first_seen_original_al_actualizar():
    old = valid_role(first_seen="2026-11-20", pay="$9/hora")
    new = valid_role(first_seen="2026-12-01", pay="$10/hora")
    merged, stats = I.merge_roles([old], [new])
    assert merged[0]["first_seen"] == "2026-11-20"
    assert merged[0]["pay"] == "$10/hora"
    assert stats["updated"] == 1


def test_merge_cierra_los_que_ya_no_aparecen():
    merged, stats = I.merge_roles([valid_role()], [])
    assert merged[0]["status"] == "closed"
    assert stats["closed"] == 1


def test_merge_no_cierra_si_close_missing_false():
    merged, stats = I.merge_roles([valid_role()], [], close_missing=False)
    assert merged[0]["status"] == "open"
    assert stats["closed"] == 0


def test_merge_reabre_rol_cerrado_que_vuelve():
    old = valid_role(status="closed")
    merged, stats = I.merge_roles([old], [valid_role(status="open")])
    assert merged[0]["status"] == "open"
    assert stats["reopened"] == 1
