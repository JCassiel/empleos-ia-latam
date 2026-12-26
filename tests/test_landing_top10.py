from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_landing_top10_solo_con_muestra():
    build = (ROOT / "scripts/build.py").read_text()
    assert "top 10% desde US$" in build
    assert "if n >= 10:" in build.rsplit("top 10% desde",1)[0][-500:]
