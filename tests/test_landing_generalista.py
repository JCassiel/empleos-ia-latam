from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_generalista_solo_referido():
    build = (ROOT / "scripts/build.py").read_text()
    assert '"slug": "generalista"' in build
    bloque = build.split('"slug": "generalista"')[1][:2000]
    assert "has_referral" in bloque
    assert "Evaluación generalista" in bloque
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert 'href="/generalista/"' in tpl
