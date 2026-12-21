"""Loop 21 dic 2026 ronda 10:42: guías ejemplos/errores enlazan a
/contratando/ (conversión a vacantes con referido)."""
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "src" / "templates"
def test_ejemplos():
    h=(T/"ejemplos-tareas-entrenamiento-ia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=ejemplos-tareas' in h and 'href="/mejor-pagadas/"' in h
def test_errores():
    h=(T/"errores-anotacion-ia.html").read_text(encoding="utf-8")
    assert 'href="/contratando/?utm_source=errores-anotacion' in h and 'href="/mejor-pagadas/"' in h
