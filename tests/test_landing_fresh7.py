from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_fresh7_en_landings():
    build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    tpl = (ROOT / "src/templates/landing-chip.html").read_text(encoding="utf-8")
    assert "_landing_fresh7_label" in build
    assert "revisados en los últimos 7 días" in build
    assert "{{ fresh7_label }}" in tpl
