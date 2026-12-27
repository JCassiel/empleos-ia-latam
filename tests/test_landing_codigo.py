from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_codigo_solo_referido():
    build = (ROOT / "scripts/build.py").read_text()
    assert '"slug": "codigo"' in build
    bloque = build.split('"slug": "codigo"')[1][:2000]
    assert "has_referral" in bloque
    assert "Evaluación de código" in bloque
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert 'href="/codigo/"' in tpl
