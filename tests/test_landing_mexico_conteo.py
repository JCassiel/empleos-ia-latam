from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_conteo_mexico():
    build = (ROOT / "scripts/build.py").read_text()
    assert "elegibles desde México" in build
    assert "mexico_eligible" in build
    assert "{{ mexico_label }}" in (ROOT / "src/templates/landing-chip.html").read_text()
