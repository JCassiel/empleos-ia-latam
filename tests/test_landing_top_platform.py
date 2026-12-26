from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_top_platform_solo_maximo_unico():
    build = (ROOT / "scripts/build.py").read_text()
    assert "la que más tiene es" in build
    assert "list(counts.values()).count(top_n) > 1" in build
    assert "{{ top_platform_label }}" in (ROOT / "src/templates/landing-chip.html").read_text()
