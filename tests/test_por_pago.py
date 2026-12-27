"""Métodos de cobro /por-pago/ (loop 20 dic 2026): solo pay_method
registrado, resto «No publicado», conteo solo con referido verificado
y plataforma multi-método repetida sin duplicar el total."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

PLATS = [
    {"id": "mercor", "name": "Mercor", "pay_method": "Stripe",
     "pay_frequency": "Semanal"},
    {"id": "alignerr", "name": "Alignerr", "pay_method": "Stripe o PayPal",
     "pay_frequency": "Semanal", "pay_day": "Viernes"},
    {"id": "outlier", "name": "Outlier",
     "pay_method": "PayPal, Airtm o transferencia ACH",
     "pay_frequency": "Semanal", "pay_day": "Cada martes"},
    {"id": "anyoneai", "name": "AnyoneAI"},
]
BY_ID = {p["id"]: p for p in PLATS}


def _role(rid, pid, ref="https://x.example/?via=cassiel"):
    return {"id": rid, "platform_id": pid, "referral_url": ref}


def test_grupos_por_metodo_y_no_publicado():
    roles = [_role("a", "mercor"), _role("b", "mercor"),
             _role("c", "alignerr"), _role("d", "anyoneai", ref=None)]
    groups, unpublished = B.por_pago_groups(PLATS, roles, BY_ID)
    by_method = {g["method"]: [r["id"] for r in g["rows"]] for g in groups}
    assert by_method["Stripe"] == ["mercor", "alignerr"]
    assert by_method["PayPal"] == ["alignerr", "outlier"]
    assert by_method["Airtm"] == ["outlier"]
    assert by_method["ACH"] == ["outlier"]
    assert [r["id"] for r in unpublished] == ["anyoneai"]
    # Sin referido no cuenta, aunque la vacante exista.
    assert unpublished[0]["referral_count"] == 0


def test_html_honesto_sin_rellenar():
    groups, unpublished = B.por_pago_groups(PLATS, [_role("a", "mercor")], BY_ID)
    chips, sections = B.por_pago_html(groups, unpublished)
    assert 'href="/por-pago/stripe/"' in chips  # >=2 con referido: landing
    assert "Método no publicado" in sections
    assert "Frecuencia: No publicada" in sections  # AnyoneAI
    assert "Día de pago: Viernes" in sections
    assert "Ver 1 vacante con referido" in sections
    assert "Sin vacantes con referido hoy" in sections
    assert "/plataformas/mercor/?utm_source=por-pago" in sections


def test_chip_pago_en_tarjeta_solo_registrado():
    chip = B.pay_chip_html(PLATS[0])  # Mercor Stripe semanal
    assert "Stripe · semanal ›" in chip
    assert "/por-pago/?utm_source=plataformas&amp;utm_medium=chip-pago#pago-stripe" in chip
    multi = B.pay_chip_html(PLATS[2])  # Outlier: 3 métodos, freq una vez
    assert multi.count('class="pay-chip"') == 3
    assert multi.count("· semanal</span>") == 1
    assert B.pay_chip_html(PLATS[3]) == ""  # sin método: fila oculta
    assert B.pay_chip_html(PLATS[0], lang="en") == ""  # /por-pago/ solo ES
    sin_freq = B.pay_chip_html({"id": "x", "name": "X", "pay_method": "PayPal"})
    assert "PayPal ›" in sin_freq and "·" not in sin_freq.split("PayPal")[1].split("<")[0]


def test_chip_solo_frecuencia_texto_plano():
    chip = B.pay_chip_html({"id": "t", "name": "Turing",
                            "pay_frequency": "Mensual"})
    assert "Pago mensual" in chip and "<a " not in chip


def test_landing_metodo_filas_y_chip():
    roles = [_role("a", "mercor"), _role("b", "alignerr")]
    groups, _ = B.por_pago_groups(PLATS, roles, BY_ID)
    stripe = next(g for g in groups if g["method"] == "Stripe")
    rows = B.por_pago_metodo_rows_html(stripe)
    assert "utm_source=por-pago-metodo" in rows
    assert "Mercor" in rows and "Alignerr" in rows
    chips, _sections = B.por_pago_html(groups, [])
    # Stripe (2 plataformas con referido) enlaza a su landing;
    # Airtm (1 plataforma) queda como ancla, sin página flaca.
    assert 'href="/por-pago/stripe/"' in chips
    assert 'href="#pago-airtm"' in chips


def test_estado_vacio_neutro_y_compartir_tras_listado():
    # AntiGravity 20 dic: «Sin vacantes…» no es CTA (neutro, sin
    # cobre) y compartir va tras el listado, no en la cabecera.
    groups, unpublished = B.por_pago_groups(PLATS, [_role("a", "mercor")], BY_ID)
    _chips, sections = B.por_pago_html(groups, unpublished)
    assert 'class="pago-cta pago-cta--vacio">Sin vacantes' in sections
    assert 'class="pago-cta">Ver 1 vacante' in sections
    for tpl in ("por-pago.html", "por-pago-metodo.html"):
        html_tpl = (ROOT / "src/templates" / tpl).read_text()
        assert ".pago-cta--vacio{color:inherit" in html_tpl
        assert html_tpl.index("Compártela:") > html_tpl.index(
            "groups_html" if tpl == "por-pago.html" else "rows_html")
    pago_tpl = (ROOT / "src/templates/por-pago.html").read_text()
    assert "{{ apariciones_count }} menciones por método" in pago_tpl


def test_no_publicado_colapsado_y_tabla_es_colapsada():
    # Compresión 390px (AntiGravity 20 dic): filas sin método y tabla
    # final del directorio colapsadas; EN sin /por-pago/ queda abierta.
    groups, unpublished = B.por_pago_groups(PLATS, [], BY_ID)
    _, sections = B.por_pago_html(groups, unpublished)
    # AnyoneAI sin referido hoy: colapsada, no borrada.
    assert '<details class="pago-grupo pago-sin-metodo"' in sections
    assert "Otras 1 sin método publicado ni vacantes con referido hoy" in sections
    assert "AnyoneAI" in sections
    # Con referido y sin método: visible, nunca colapsada (AntiGravity).
    roles2 = [_role("d", "anyoneai")]
    _, sections2 = B.por_pago_html(*B.por_pago_groups(PLATS, roles2, BY_ID))
    assert "Con referido hoy · método no publicado" in sections2
    assert "pago-sin-metodo" not in sections2
    es = B.pay_terms_table_html(PLATS, "es")
    assert '<details class="pay-table-details"' in es
    assert "Cómo cobra cada plataforma · ver tabla" in es
    assert "/por-pago/?utm_source=plataformas" in es
    en = B.pay_terms_table_html(
        [{"id": "x", "name": "X"}], "en")
    assert "<details" not in en and "How each platform pays" in en


def test_resumen_en_corto_ordena_por_plataformas():
    roles = [_role("a", "mercor"), _role("c", "alignerr")]
    groups, _ = B.por_pago_groups(PLATS, roles, BY_ID)
    html = B.por_pago_resumen_html(groups)
    assert "En corto" in html
    # Stripe y PayPal empatan a 2 plataformas; Stripe suma 2 vacantes
    # con referido (mercor+alignerr) contra 1 de PayPal (alignerr).
    assert html.index("Stripe") < html.index("PayPal")
    assert "2 plataformas, 2 vacantes con referido" in html
    assert 'href="/por-pago/stripe/"' in html
    assert B.por_pago_resumen_html([]) == ""


def test_chips_con_conteo_vacantes_referido():
    roles = [_role("a", "mercor"), _role("b", "mercor"),
             _role("c", "alignerr")]
    groups, _ = B.por_pago_groups(PLATS, roles, BY_ID)
    chips, _ = B.por_pago_html(groups, [])
    assert "Stripe · 3 vacantes ›" in chips
    assert "PayPal · 1 vacante" in chips
    assert "Airtm ·" not in chips  # sin referido: sin conteo inventado
