"""Franja viva en comparativas: conteo solo con referido, 0 honesto."""
import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", REPO / "scripts" / "build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def test_comparativa_mercor_outlier_viva(tmp_path):
    B.build_site(tmp_path)
    page = (tmp_path / "comparativas/mercor-vs-outlier/index.html").read_text(encoding="utf-8")
    assert "Al corte de esta página" in page
    assert re.search(r"<strong>Mercor</strong><span>[1-9]\d* vacantes? con referido", page)
    assert "Sin vacantes con enlace de referido hoy en TrabajaIA" in page
    assert "sin referido hoy" in page
    assert "conserva sus cifras del 5 de diciembre de 2026" in page
    assert "utm_source=comparativa" in page
