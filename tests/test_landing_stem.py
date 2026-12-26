from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_stem_solo_referido():
    build = (ROOT / "scripts/build.py").read_text()
    assert '"slug": "stem"' in build
    bloque = build.split('"slug": "stem"')[1][:2000]
    assert "has_referral" in bloque
    assert "Especialista STEM" in bloque
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert 'href="/stem/"' in tpl
