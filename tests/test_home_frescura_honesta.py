import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_reviewed_label_con_denominador():
    src = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    assert "revisadas ese día" in src
    home = (ROOT / "site/index.html").read_text(encoding="utf-8")
    m = re.search(r"Tablero revisado el [^<]*?(\d+) de (\d+) revisadas ese día", home)
    assert m and 0 < int(m.group(1)) <= int(m.group(2))
