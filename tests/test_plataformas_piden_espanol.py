from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def test_plataformas_en_corto_piden_espanol():
    tpl=(ROOT/"src/templates/plataformas.html").read_text()
    assert "{{ spanish_roles_count }} piden español" in tpl
    assert "/en-espanol/?utm_source=plataformas" in tpl
    build=(ROOT/"scripts/build.py").read_text()
    assert '"spanish_roles_count"' in build

def test_ficha_plataforma_piden_espanol():
    build=(ROOT/"scripts/build.py").read_text()
    assert "piden español en el título" in build
    assert "ask for Spanish in the title" in build
    assert "utm_source=plataforma" in build
