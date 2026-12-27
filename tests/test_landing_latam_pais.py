from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_desglose_latam_por_pais_declarado():
    build = (ROOT / "scripts/build.py").read_text()
    assert "_landing_latam_label" in build
    assert "también en" in build
    assert "{{ latam_label }}" in (ROOT / "src/templates/landing-chip.html").read_text()
