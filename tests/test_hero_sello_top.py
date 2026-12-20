"""Hero TrabajaIA: sello de revisión honesto + Top mejor pagadas."""
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent

def test_hero_sello_y_top():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "Tablero revisado el {{ reviewed_label }}" in home
    assert "/mejor-pagadas/?utm_source=home" in home
    assert "Haz match con vacantes" in home
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert '"reviewed_label"' in build and "last_verified" in build.split('"reviewed_label"')[1][:300]
