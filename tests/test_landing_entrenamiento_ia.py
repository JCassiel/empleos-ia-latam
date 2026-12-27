from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_entrenamiento_ia_solo_referido():
    build = (ROOT / "scripts/build.py").read_text()
    assert '"slug": "entrenamiento-ia"' in build
    bloque = build.split('"slug": "entrenamiento-ia"')[1][:2000]
    assert "has_referral" in bloque
    assert "Entrenamiento de IA" in bloque
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert 'href="/entrenamiento-ia/"' in tpl
