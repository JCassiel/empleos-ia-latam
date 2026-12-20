"""Desbloqueo AnyoneAI 19 dic 2026: Expert global + AI Training por país LATAM."""
import json
from pathlib import Path

from pipeline.collectors import RawATSJob
from pipeline.normalize import evaluate_and_normalize

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def _job(title, location, ext):
    return RawATSJob(
        source_id="anyoneai-board", platform_id="anyoneai", company="AnyoneAI",
        ats="anyoneai_board", external_id=ext, title=title, location=location,
        is_remote=True, url=f"https://jobs.anyoneai.com/jobs/{ext}",
        department="", updated_at="2026-12-19",
        description_text="AI training tasks", compensation_text="$30 - $60 /hr",
    )


def test_expert_global_y_ai_training_por_pais():
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    source = next(s for s in sources if s["id"] == "anyoneai-board")
    platforms = {p["id"]: p for p in json.loads((DATA / "platforms.json").read_text(encoding="utf-8"))}
    schema = json.loads((DATA / "schemas" / "roles.schema.json").read_text(encoding="utf-8"))
    jobs = [
        _job("Accounting Expert", "Fully Remote", "a1"),
        _job("Chemistry AI Training Expert", "Colombia - Fully Remote", "a2"),
        _job("Mathematics Expert", "Argentina - Fully Remote", "a3"),  # sin AI Training: cuarentena
        _job("Marketing Expert", "Fully Remote", "a4"),  # excluido corporativo
    ]
    pub, quar, _dups, _ver = evaluate_and_normalize(
        raw_jobs=jobs, source=source, platform=platforms["anyoneai"],
        existing_roles=[], today="2026-12-19", role_schema=schema,
    )
    by_id = {r["id"]: r for r in pub}
    assert by_id["accounting-expert-anyoneai"]["mexico_eligible"] is True
    col = by_id["chemistry-ai-training-expert-colombia-anyoneai"]
    assert col["mexico_eligible"] is False
    assert col["location"] == "Remoto · Colombia"
    assert "no a México" in col["summary"]
    assert {q["external_id"] for q in quar} == {"a3", "a4"}
