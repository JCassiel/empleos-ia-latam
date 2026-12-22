"""Entrada al catálogo y fecha de revisión de TrabajaIA."""
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent

def test_hero_enlaza_al_catalogo_y_guia():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "Tablero revisado el {{ reviewed_label }}" in home
    assert 'href="/empleos/">Explorar vacantes</a>' in home
    assert 'href="/mexico/#que-esperar">Guía para México</a>' in home
    assert "Haz match con vacantes" in home
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert '"reviewed_label"' in build and "last_verified" in build.split('"reviewed_label"')[1][:300]

def test_contador_referido_honesto():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "{{ referral_roles_count }} de {{ roles_count }} vacantes IA con enlace de referido" in home
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert '"referral_roles_count"' in build and "has_referral" in build.split('"referral_roles_count"')[1][:200]
