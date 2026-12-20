from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_estafas_tabla_tarjetas_movil():
    build = (ROOT/"scripts/build.py").read_text(encoding="utf-8")
    css = (ROOT/"src/styles/main.css").read_text(encoding="utf-8")
    assert 'class="data-table estafas-table"' in build
    for label in ("Plataforma","Dominio oficial","México","Veredicto"):
        assert f'data-label=\\"{label}\\"' in build or f'data-label="{label}"' in build
    assert ".estafas-table td::before" in css and "attr(data-label)" in css
