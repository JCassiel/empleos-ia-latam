from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_voz_audio_solo_referido():
    build = (ROOT / "scripts/build.py").read_text()
    assert '"slug": "voz-y-audio"' in build
    bloque = build.split('"slug": "voz-y-audio"')[1][:2000]
    assert "has_referral" in bloque
    assert "spanish" in bloque
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert 'href="/voz-y-audio/"' in tpl
