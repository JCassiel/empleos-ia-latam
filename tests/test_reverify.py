"""Tests de scripts/reverify_roles.py: clasificación y confirmaciones humanas."""

import copy

import pytest

import reverify_roles as R


def _role(**overrides):
    role = {
        "id": "spanish-linguistic-expert-mercor",
        "title": "Spanish Linguistic Expert",
        "platform": "Mercor",
        "platform_id": "mercor",
        "url": "https://aitrainerhq.com/job/j6lydc2oi-spanish-linguistic-expert",
        "first_seen": "2026-11-29",
        "last_verified": "2026-11-29",
        "closed_on": None,
        "closed_reason": None,
        "status": "open",
    }
    role.update(overrides)
    return role


def _fetch(status=200, final_url=None, text="", error=None):
    def fake(url):
        return R.FetchResult(status, final_url or url, text, error=error)

    return fake


# --- classify ---


def test_classify_listed_cuando_el_titulo_aparece():
    text = "<html><h1>Spanish Linguistic Expert</h1><p>Remote, $40/hr</p></html>"
    verdict, _ = R.classify(_role(), _fetch(text=text)("x"))
    assert verdict == "listed"


def test_classify_likely_closed_por_marcador():
    text = "<html><p>This job is no longer accepting applications.</p></html>"
    verdict, evidence = R.classify(_role(), _fetch(text=text)("x"))
    assert verdict == "likely_closed"
    assert "no longer accepting" in evidence


def test_classify_marcador_en_script_no_cuenta():
    # talent.com: el catálogo de mensajes de la interfaz vive en <script>;
    # no dice nada del rol. Solo vale el texto visible.
    text = (
        '<html><script>{"error_messages":{"no_longer_accepting":'
        '"No longer accepting applications"}}</script>'
        "<h1>Spanish Linguistic Expert</h1></html>"
    )
    verdict, _ = R.classify(_role(), _fetch(text=text)("x"))
    assert verdict == "listed"


def test_classify_gone_en_404():
    verdict, _ = R.classify(_role(), _fetch(status=404)("x"))
    assert verdict == "gone"


def test_classify_blocked_en_403_y_en_error_de_red():
    verdict, _ = R.classify(_role(), _fetch(status=403)("x"))
    assert verdict == "blocked"
    verdict, _ = R.classify(_role(), _fetch(status=None, error="timed out")("x"))
    assert verdict == "blocked"


def test_classify_redirected_a_indice():
    verdict, _ = R.classify(
        _role(), _fetch(final_url="https://aitrainerhq.com/jobs", text="<html>jobs</html>")("x")
    )
    assert verdict == "redirected"


def test_classify_uncertain_sin_senales():
    verdict, _ = R.classify(_role(), _fetch(text="<html><p>Algo de texto</p></html>")("x"))
    assert verdict == "uncertain"


# --- check_roles ---


def test_check_roles_solo_revisa_abiertos():
    roles = [_role(), _role(id="cerrado", status="closed")]
    results = R.check_roles(roles, _fetch(text="Spanish Linguistic Expert"), delay=0)
    assert [r["id"] for r in results] == ["spanish-linguistic-expert-mercor"]
    assert results[0]["verdict"] == "listed"


def test_render_report_avisa_que_no_cierra_nada():
    results = [
        {"id": "a", "title": "A", "platform": "P", "url": "https://x",
         "http_status": 200, "final_url": "https://x", "verdict": "listed",
         "evidence": "el título aparece"},
    ]
    report = R.render_report(results, "2026-12-02")
    assert "NO cierra roles ni actualiza `last_verified`" in report
    assert "**listed**: 1" in report


# --- apply_confirmations ---


def test_apply_verificado_actualiza_last_verified():
    roles = [_role()]
    merged, stats = R.apply_confirmations(
        roles,
        {"spanish-linguistic-expert-mercor": {
            "still_open": True,
            "evidence": "Sigue activa en el tablero (navegador)",
            "checked_on": "2026-12-02",
        }},
        today="2026-12-02",
    )
    assert merged[0]["last_verified"] == "2026-12-02"
    assert merged[0]["status"] == "open"
    assert stats == {"verified": 1, "closed": 0, "skipped": 0}


def test_apply_cierre_con_evidencia():
    roles = [_role()]
    merged, stats = R.apply_confirmations(
        roles,
        {"spanish-linguistic-expert-mercor": {
            "still_open": False,
            "evidence": "Lever muestra 'This job is no longer available'",
            "checked_on": "2026-12-02",
        }},
        today="2026-12-02",
    )
    assert merged[0]["status"] == "closed"
    assert merged[0]["closed_reason"] == "Lever muestra 'This job is no longer available'"
    assert merged[0]["closed_on"] == "2026-12-02"
    assert stats["closed"] == 1


def test_apply_rechaza_cierre_sin_evidencia_y_rol_desconocido():
    roles = [_role()]
    with pytest.raises(ValueError, match="evidence"):
        R.apply_confirmations(
            roles,
            {"spanish-linguistic-expert-mercor": {"still_open": False, "evidence": "  "}},
            today="2026-12-02",
        )
    with pytest.raises(ValueError, match="no existe"):
        R.apply_confirmations(
            roles,
            {"rol-que-no-existe": {"still_open": True, "evidence": "x"}},
            today="2026-12-02",
        )


def test_apply_rechaza_fecha_futura_y_no_toca_los_dem():
    roles = [_role(), _role(id="otro", title="Otro rol")]
    with pytest.raises(ValueError, match="futuro"):
        R.apply_confirmations(
            roles,
            {"spanish-linguistic-expert-mercor": {
                "still_open": True, "evidence": "x", "checked_on": "2026-12-03",
            }},
            today="2026-12-02",
        )
    merged, stats = R.apply_confirmations(
        roles,
        {"spanish-linguistic-expert-mercor": {
            "still_open": True, "evidence": "x", "checked_on": "2026-12-02",
        }},
        today="2026-12-02",
    )
    assert merged[1]["last_verified"] == "2026-11-29"
    assert stats["verified"] == 1


def test_apply_salta_rol_ya_cerrado():
    roles = [_role(status="closed", closed_on="2026-12-01", closed_reason="Tablero")]
    merged, stats = R.apply_confirmations(
        roles,
        {"spanish-linguistic-expert-mercor": {"still_open": True, "evidence": "x"}},
        today="2026-12-02",
    )
    assert merged[0]["status"] == "closed"
    assert stats["skipped"] == 1
