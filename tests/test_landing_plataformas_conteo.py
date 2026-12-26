from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_chip_muestra_conteo_plataformas():
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert "{{ platforms_label }}" in tpl
    build = (ROOT / "scripts/build.py").read_text()
    assert '"platforms_label"' in build
    assert "platform_id" in build.split('"platforms_label"')[1][:400]
