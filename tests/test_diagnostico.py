"""Diagnóstico exprés /diagnostico/ (loop 20 dic 2026 ronda 12:27):
3 preguntas sin cuenta, una por paso, filtra /vacantes.json (solo
referido verificado) con campos registrados; idioma solo si el rol
pide español, horas solo excluye carga declarada mayor al tramo y
lo no especificado se etiqueta. URL solo con respuestas allowlist.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_diagnostico_indexable_en_sitemap():
    build = (ROOT / "scripts/build.py").read_text()
    assert 'pages["diagnostico/index.html"]' in build
    assert 'canonical_path="/diagnostico/"' in build
    assert 'sitemap_paths.append("/diagnostico/")' in build


def test_diagnostico_filtra_solo_referido_campos_registrados():
    tpl = (ROOT / "src/templates/diagnostico.html").read_text()
    assert "fetch('/vacantes.json')" in tpl
    # Idioma duro solo con evidencia registrada; sin rellenar.
    assert "if((idioma||answers.idioma)==='es'){ if(!isSpanish(r)) return null;" in tpl
    assert "No rellenamos con vacantes sin referido" in tpl
    assert "carga no especificada por la plataforma" in tpl
    assert "if(r.hours_per_week>CAP[answers.horas]) return null;" in tpl
    # Sin promesas y con captación segmentada por perfil.
    assert "No promete elegibilidad, aceptación, horas ni ingresos" in tpl
    assert 'name="metadata__perfil"' in tpl
    assert "trabajaia-diagnostico-es" in tpl
    # Allowlist de parámetros y táctiles grandes.
    assert "ALLOW={idioma:" in tpl
    assert "min-height:56px" in tpl
    assert 'role="progressbar"' in tpl


def test_feed_vacantes_trae_campos_diagnostico():
    build = (ROOT / "scripts/build.py").read_text()
    assert '"type": r.get("type")' in build
    assert '"hours_per_week": r.get("hours_per_week")' in build
    assert '"sin_experiencia": bool(r.get("sin_experiencia"))' in build


def test_landings_chip_enlazan_diagnostico():
    tpl = (ROOT / "src/templates/landing-chip.html").read_text()
    assert "/diagnostico/?utm_source=landing" in tpl


def test_simulador_ingles_sin_inventar_requisito():
    tpl = (ROOT / "src/templates/diagnostico.html").read_text()
    # Solo perfil solo-español y solo si el conteo real crece.
    assert "if(answers.idioma==='es'){" in tpl
    assert "if(simCount-scored.length>=2){" in tpl
    assert "score(r,'en-basico')" in tpl
    # Honestidad: no registramos nivel de inglés por vacante.
    assert "No registramos el nivel de inglés por rol" in tpl
    assert "confírmalo en cada ficha" in tpl
    assert 'id="diag-sim-btn"' in tpl
    assert "min-height:48px" in tpl


def test_contraste_gradiente_cobre_oscuro():
    # Texto sobre degradado cobre: blanco en claro, oscuro en tema
    # oscuro (degradado claro); nunca #fff fijo.
    for name in ("index.html", "descubre.html", "empleos-latam.html"):
        tpl = (ROOT / "src/templates" / name).read_text()
        assert "background:var(--grad-copper);color:#fff" not in tpl, name
        assert "background:var(--grad-copper);color:var(--copper-fg)" in tpl, name


def test_tactiles_confianza_y_continuar_en_fold_movil():
    home = (ROOT / "src/templates/index.html").read_text()
    # Enlaces de confianza >=44px y reserva real para la barra fija
    # (safe-area incluida), sin caja grande ni duplicar el menú.
    assert ".trust-line button,.trust-line a{" in home
    assert "min-height:44px;min-width:44px" in home
    assert "scroll-padding-bottom:calc(88px + env(safe-area-inset-bottom))" in home
    assert "padding-bottom:calc(88px + env(safe-area-inset-bottom))" in home
    diag = (ROOT / "src/templates/diagnostico.html").read_text()
    # Continuar cabe en 390x844: compacto móvil sin ocultar texto.
    assert ".page-header--compact .breadcrumb{display:none}" in diag
    assert ".diag-opt{min-height:52px;padding:6px 12px}" in diag
    assert ".diag-nav .btn{min-height:48px}" in diag
