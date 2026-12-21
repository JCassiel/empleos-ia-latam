from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_estafas_tabla_tarjetas_movil():
    build = (ROOT/"scripts/build.py").read_text(encoding="utf-8")
    css = (ROOT/"src/styles/main.css").read_text(encoding="utf-8")
    assert 'class="data-table estafas-table"' in build
    for label in ("Plataforma","Dominio oficial","México","Veredicto"):
        assert f'data-label=\\"{label}\\"' in build or f'data-label="{label}"' in build
    assert ".estafas-table td::before" in css and "attr(data-label)" in css

def test_estafas_alternativas_reales_puente():
    build = (ROOT/"scripts/build.py").read_text(encoding="utf-8")
    css = (ROOT/"src/styles/main.css").read_text(encoding="utf-8")
    assert "Alternativas reales hoy" in build
    assert 'utm_source=estafas&utm_medium=puente' in build
    assert "has_referral(r, _plat_by_id.get" in build
    assert ".estafas-alt a" in css and "min-height:64px" in css.split(".estafas-alt a",1)[1][:200]
