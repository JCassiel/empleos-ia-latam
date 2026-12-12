"""Tests unitarios y de integración sin red para el pipeline autónomo Pareto v1."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.error import URLError

import pytest

from pipeline.collectors import RawATSJob, collect_ashby, collect_greenhouse, collect_lever
from pipeline.freshness import evaluate_freshness
from pipeline.fx import FRANKFURTER_API_URL, update_fx
from pipeline.normalize import canonical_url, dedup_keys, evaluate_and_normalize
from pipeline.registry import effective_mode, load_sources, validate_source_policy
from pipeline.run import run_pipeline
from sync_vacancies import RATES_API_URL

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
ATS_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "ats"


def _base_source(**overrides) -> dict:
    src = {
        "id": "mercor-test",
        "platform_id": "mercor",
        "company": "Mercor",
        "ats": "greenhouse",
        "board_token": "exampleboard",
        "enabled": True,
        "mode": "publish",
        "referral_allowed": True,
        "referral_evidence": "Verified in data/platforms.json",
        "region_filter": {
            "require_remote": True,
            "include_patterns": ["mexico", "latam", "worldwide", "remote"],
            "exclude_patterns": ["san francisco", "london", "us only"],
        },
        "role_filter": {
            "include_keywords": ["ai trainer", "evaluator", "annotator", "linguist", "rlhf", "rubric"],
            "exclude_keywords": ["sales", "account executive", "strategic project lead"],
        },
        "notes": "Test source",
    }
    src.update(overrides)
    return src


def test_load_real_sources_registry_validates():
    sources = load_sources()
    assert len(sources) >= 3
    for src in sources:
        # Ninguna fuente real en la entrega inicial debe auto-publicar sin permiso explícito.
        if src["referral_allowed"] is not True:
            assert effective_mode(src) != "publish"


def test_registry_blocks_publish_when_referral_unverified():
    src_no_ref = _base_source(mode="publish", referral_allowed=False, referral_evidence=None)
    assert effective_mode(src_no_ref) == "quarantine_only"
    assert "publish_blocked_unverified_referral" in validate_source_policy(src_no_ref)

    src_no_ev = _base_source(mode="publish", referral_allowed=True, referral_evidence=None)
    assert effective_mode(src_no_ev) == "quarantine_only"

    src_ok = _base_source(mode="publish", referral_allowed=True, referral_evidence="Programa oficial")
    assert effective_mode(src_ok) == "publish"
    assert validate_source_policy(src_ok) == []


def test_registry_rejects_unknown_platform_id(tmp_path):
    bad = [_base_source(platform_id="plataforma-inexistente")]
    sources_file = tmp_path / "sources.json"
    sources_file.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="platform_id desconocido"):
        load_sources(sources_path=sources_file)


def test_collectors_parse_greenhouse_lever_ashby_fixtures():
    gh_payload = json.loads((ATS_FIXTURES / "greenhouse_sample.json").read_text(encoding="utf-8"))
    lever_payload = json.loads((ATS_FIXTURES / "lever_sample.json").read_text(encoding="utf-8"))
    ashby_payload = json.loads((ATS_FIXTURES / "ashby_sample.json").read_text(encoding="utf-8"))

    gh_jobs = collect_greenhouse(_base_source(ats="greenhouse"), fetcher=lambda _u: gh_payload)
    assert len(gh_jobs) == 3
    assert gh_jobs[0].title == "Spanish AI Trainer & Evaluator"
    assert gh_jobs[0].is_remote is True
    assert "$25-$35/hr" in gh_jobs[0].compensation_text

    lv_jobs = collect_lever(_base_source(ats="lever"), fetcher=lambda _u: lever_payload)
    assert len(lv_jobs) == 2
    assert lv_jobs[0].is_remote is True
    assert lv_jobs[1].is_remote is False
    assert lv_jobs[0].compensation_text == "$18–$24/hr"

    ab_jobs = collect_ashby(_base_source(ats="ashby"), fetcher=lambda _u: ashby_payload)
    assert len(ab_jobs) == 2
    assert ab_jobs[0].is_remote is True
    assert "Mexico" in ab_jobs[0].location
    assert "$40 – $55 /hr" in ab_jobs[0].compensation_text


def test_normalize_dedup_and_quarantine_reasons():
    platforms = {p["id"]: p for p in json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))}
    role_schema = json.loads((DATA / "schemas" / "roles.schema.json").read_text(encoding="utf-8"))
    gh_payload = json.loads((ATS_FIXTURES / "greenhouse_sample.json").read_text(encoding="utf-8"))
    raw_jobs = collect_greenhouse(_base_source(ats="greenhouse"), fetcher=lambda _u: gh_payload)

    # Añadir un duplicado por URL con distinto tracking UTM y mismo id potencial.
    dup_job = RawATSJob(
        source_id="mercor-test",
        platform_id="mercor",
        company="Mercor",
        ats="greenhouse",
        external_id="900101-dup",
        title="Spanish AI Trainer Evaluator",  # distinto título exacto, misma URL sin UTM
        location="Remote LATAM",
        is_remote=True,
        url="https://boards.greenhouse.io/exampleboard/jobs/900101/?utm_medium=cpc",
        department="AI Annotation",
        updated_at="2026-12-10",
        description_text="Spanish AI Trainer $25/hr",
        compensation_text="$25/hr",
    )

    pub, quar, dups, verified = evaluate_and_normalize(
        raw_jobs=raw_jobs + [dup_job],
        source=_base_source(mode="publish", referral_allowed=True),
        platform=platforms["mercor"],
        existing_roles=[],
        today="2026-12-12",
        role_schema=role_schema,
    )

    assert verified == []
    assert len(pub) == 1
    assert pub[0]["id"] == "spanish-ai-trainer-evaluator-mercor"
    assert pub[0]["pay"] == "$25–$35/hora"
    assert pub[0]["url"] == "https://boards.greenhouse.io/exampleboard/jobs/900101"
    assert pub[0]["first_seen"] == "2026-12-12"

    # Sales en SF + Low Pay $4/hr deben ir a cuarentena con motivos claros.
    assert len(quar) == 2
    by_ext = {q["external_id"]: q["reasons"] for q in quar}
    assert "not_remote" in by_ext["900102"]
    assert "corporate_or_excluded_role" in by_ext["900102"]
    assert "pay_below_floor" in by_ext["900103"]

    # Duplicado por URL canónica detectado.
    assert len(dups) == 1
    assert "duplicate_url" in dups[0]["reasons"]
    assert canonical_url("https://Example.com/jobs/1/?utm_source=x") == "https://example.com/jobs/1"
    assert dedup_keys(pub[0])[0] == "spanish-ai-trainer-evaluator-mercor"


def test_quarantine_enforced_when_source_lacks_referral():
    platforms = {p["id"]: p for p in json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))}
    role_schema = json.loads((DATA / "schemas" / "roles.schema.json").read_text(encoding="utf-8"))
    ab_payload = json.loads((ATS_FIXTURES / "ashby_sample.json").read_text(encoding="utf-8"))
    raw_jobs = collect_ashby(_base_source(ats="ashby"), fetcher=lambda _u: ab_payload)

    pub, quar, _dups, _ver = evaluate_and_normalize(
        raw_jobs=raw_jobs,
        source=_base_source(ats="ashby", mode="publish", referral_allowed=False, referral_evidence=None),
        platform=platforms["mercor"],
        existing_roles=[],
        today="2026-12-12",
        role_schema=role_schema,
    )
    assert pub == []
    assert len(quar) == 2
    assert any("referral_not_verified" in q["reasons"] for q in quar)


def test_freshness_classifies_and_optional_expiry():
    sample_roles = [
        {"id": "fresh-role", "platform_id": "mercor", "status": "open", "first_seen": "2026-12-10", "last_verified": "2026-12-10"},
        {"id": "aging-role", "platform_id": "mercor", "status": "open", "first_seen": "2026-11-20", "last_verified": "2026-11-22"},
        {"id": "stale-role", "platform_id": "mercor", "status": "open", "first_seen": "2026-10-01", "last_verified": "2026-10-01"},
        {"id": "closed-role", "platform_id": "mercor", "status": "closed", "first_seen": "2026-09-01", "last_verified": "2026-09-01"},
    ]
    out_flag_only, summary = evaluate_freshness(sample_roles, today="2026-12-12", expire_stale=False)
    assert summary["fresh_count"] == 1
    assert summary["aging_count"] == 1
    assert summary["stale_count"] == 1
    assert summary["expired_count"] == 0
    assert out_flag_only[2]["status"] == "open"

    out_expired, summary_exp = evaluate_freshness(sample_roles, today="2026-12-12", expire_stale=True)
    assert summary_exp["expired_count"] == 1
    assert summary_exp["expired_ids"] == ["stale-role"]
    assert out_expired[2]["status"] == "closed"
    assert out_expired[2]["closed_on"] == "2026-12-12"
    assert "Expirado automáticamente" in out_expired[2]["closed_reason"]


def test_fx_primary_secondary_and_cached_fallbacks(tmp_path):
    rates_file = tmp_path / "rates.json"
    rates_file.write_text(
        json.dumps(
            {
                "base": "USD",
                "date": "2026-12-01",
                "source": "ExchangeRate-API (open.er-api.com)",
                "rates": {"ARS": 1500.0, "BRL": 5.5, "CLP": 980.0, "COP": 3400.0, "EUR": 0.91, "INR": 90.0, "MXN": 19.5, "PEN": 3.4},
            }
        ),
        encoding="utf-8",
    )

    # 1. Primaria exitosa
    primary_payload = {
        "result": "success",
        "base_code": "USD",
        "time_last_update_utc": "Sat, 12 Dec 2026 00:02:31 +0000",
        "rates": {"ARS": 1600, "BRL": 5.7, "CLP": 1020, "COP": 3500, "EUR": 0.92, "INR": 92, "MXN": 19.91, "PEN": 3.45},
    }
    changed, rep = update_fx(rates_path=rates_file, today="2026-12-12", fetcher=lambda _u: primary_payload)
    assert changed is True
    assert rep["status"] == "ok"
    assert rep["usd_mxn"] == 19.91
    assert rep["date"] == "2026-12-12"

    # 2. Primaria falla -> secundaria (Frankfurter)
    def sec_only(url: str):
        if url == RATES_API_URL:
            raise URLError("primary down")
        if url == FRANKFURTER_API_URL:
            return {"base": "USD", "date": "2026-12-11", "rates": {"MXN": 19.77, "EUR": 0.92, "BRL": 5.71, "INR": 92.1}}
        raise AssertionError(f"URL inesperada {url}")

    changed_sec, rep_sec = update_fx(rates_path=rates_file, today="2026-12-12", fetcher=sec_only)
    assert changed_sec is False
    assert rep_sec["status"] == "fallback_secondary_partial"
    assert rep_sec["usd_mxn"] == 19.77
    assert rep_sec["date"] == "2026-12-11"
    # La caché local conserva su fecha real (2026-12-12).
    assert json.loads(rates_file.read_text(encoding="utf-8"))["date"] == "2026-12-12"

    # 3. Ambas fallan -> caché antiguo marcado stale si >3 días
    rates_file.write_text(
        json.dumps({"base": "USD", "date": "2026-12-01", "source": "cached", "rates": {"MXN": 19.4, "BRL": 5.5, "COP": 3400, "ARS": 1500, "CLP": 980, "PEN": 3.4, "EUR": 0.91, "INR": 90}}),
        encoding="utf-8",
    )

    def both_fail(_u: str):
        raise URLError("offline")

    changed_cached, rep_cached = update_fx(rates_path=rates_file, today="2026-12-12", fetcher=both_fail)
    assert changed_cached is False
    assert rep_cached["status"] == "fallback_cached"
    assert rep_cached["date"] == "2026-12-01"
    assert rep_cached["is_stale"] is True


def test_run_pipeline_writes_heartbeat_quarantine_exceptions_isolating_errors(tmp_path):
    sources = [
        _base_source(id="ok-source", ats="greenhouse", mode="quarantine_only", referral_allowed=False, referral_evidence=None),
        _base_source(id="broken-source", ats="lever", board_token="failme", mode="quarantine_only", referral_allowed=False, referral_evidence=None),
    ]
    sources_path = tmp_path / "sources.json"
    sources_path.write_text(json.dumps(sources), encoding="utf-8")

    roles_path = tmp_path / "roles.json"
    roles_path.write_text((DATA / "roles.json").read_text(encoding="utf-8"), encoding="utf-8")

    rates_path = tmp_path / "rates.json"
    rates_path.write_text((DATA / "rates.json").read_text(encoding="utf-8"), encoding="utf-8")

    out_dir = tmp_path / "pipeline_out"
    gh_payload = json.loads((ATS_FIXTURES / "greenhouse_sample.json").read_text(encoding="utf-8"))

    def fake_ats(url: str):
        if "failme" in url:
            raise URLError("timeout simulado")
        return gh_payload

    hb = run_pipeline(
        sources_path=sources_path,
        roles_path=roles_path,
        rates_path=rates_path,
        out_dir=out_dir,
        today="2026-12-12",
        dry_run=True,
        skip_fx=True,
        ats_fetcher=fake_ats,
    )

    assert hb["status"] == "error"
    assert hb["totals"]["fetched"] == 3
    assert hb["totals"]["quarantined"] == 3
    assert hb["totals"]["collector_errors"] == 1
    assert (out_dir / "heartbeat.json").is_file()
    assert (out_dir / "quarantine.json").is_file()
    assert (out_dir / "exceptions.json").is_file()
    assert (out_dir / "run_report.md").is_file()
    exc_data = json.loads((out_dir / "exceptions.json").read_text(encoding="utf-8"))
    assert any(e["category"] == "collector_failure" and e["target"] == "broken-source" for e in exc_data["exceptions"])
