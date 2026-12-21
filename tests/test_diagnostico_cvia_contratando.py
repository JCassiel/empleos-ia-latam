"""Loop 21 dic 2026 ronda 10:27: /diagnostico/ y /cv-ia/ enlazan a
/contratando/ (conversión a vacantes con referido)."""
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "src" / "templates"
def test_diagnostico():
    h=(T/"diagnostico.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=diagnostico' in h and 'href="/mejor-pagadas/"' in h
def test_cvia():
    h=(T/"cv-ia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=cv-ia' in h and 'href="/mejor-pagadas/"' in h
