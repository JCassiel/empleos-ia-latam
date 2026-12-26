from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def test_plataformas_en_corto_piden_espanol():
    tpl=(ROOT/"src/templates/plataformas.html").read_text()
    assert "{{ spanish_roles_count }} piden español" in tpl
    assert "/en-espanol/?utm_source=plataformas" in tpl
    build=(ROOT/"scripts/build.py").read_text()
    assert '"spanish_roles_count"' in build
