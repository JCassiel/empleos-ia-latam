"""Pulso semanal IA LATAM (loop 20 dic 2026): solo referido verificado,
mediana con muestra, CSV CC BY con enlace a ficha."""
import csv, importlib.util, io
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def role(rid, pay, ref="https://x.example/?via=cassiel", seen="2026-12-19"):
    return {"id": rid, "title": f"Rol {rid}", "platform": "Plat",
            "platform_id": "plat", "pay": pay, "difficulty": "media",
            "location": "Remoto", "first_seen": seen,
            "last_verified": "2026-12-19", "referral_url": ref}

PLAT = {"plat": {"name": "Plat", "eligible_countries": ["MX", "CO"],
                 "referral_url": None}}

def test_solo_referido_y_mediana_con_muestra():
    roles = [role("a", "$10–$20/hora"), role("b", "$30–$50/hora"),
             role("c", "Hasta $99/hora"), role("d", "$100–$200/hora", ref=None)]
    d = B.pulso_semanal_data(roles, PLAT)
    assert d["total"] == 3  # sin referido fuera
    assert d["median_n"] == 2  # "Hasta" no entra a la mediana
    assert d["median"] == 27.5
    assert ("México", "/mexico/", 3) in d["countries"]
    assert d["mexico_count"] == 3
    assert d["top_platform"] == ("Plat", "/plataformas/plat", 3)
    tpl = (ROOT / "src/templates/pulso.html").read_text()
    assert "En corto hoy" in tpl and "{{ mexico_count }}" in tpl
    assert "Qué cambió: {{ new_count }}" in tpl

def test_csv_enlaza_a_ficha_con_utm():
    text = B.pulso_csv([role("a", "$10/hora")], "trabajaia.com")
    rows = list(csv.DictReader(io.StringIO(text)))
    assert rows[0]["licencia"] == "CC BY 4.0"
    assert rows[0]["ficha_url"] == (
        "https://trabajaia.com/empleos/a/?utm_source=pulso&utm_medium=csv")

def test_filas_enlazan_listados():
    html = B.pulso_rows_html([("México", "/mexico/", 10), ("Perú", "/peru/", 5)])
    assert 'href="/mexico/?utm_source=pulso&utm_medium=fila"' in html
    assert "width:50%" in html

def test_datos_abiertos_solo_referido_y_mediana_n_minimo():
    def r(rid, typ, pay, ref="https://x.example/?via=cassiel"):
        d = role(rid, pay, ref=ref); d["type"] = typ; return d
    roles = [r(f"a{i}", "STEM", f"${10+i}–$20/hora") for i in range(5)]
    roles += [r(f"b{i}", "Voz", "$30/hora") for i in range(3)]
    roles += [r("c", "STEM", "$999/hora", ref=None),
              r("d", "STEM", "Hasta $500/hora")]
    rows = B.datos_abiertos_rows(roles, PLAT)
    stem = next(x for x in rows if x["type"] == "STEM")
    assert stem["count"] == 6 and stem["n"] == 5  # sin referido y «hasta» fuera
    assert stem["median_min"] == 12
    voz = next(x for x in rows if x["type"] == "Voz")
    assert voz["median_min"] is None  # n<5: sin mediana
    assert "n=3 bajo: sin mediana" in B.datos_abiertos_rows_html(rows)

def test_privacidad_visible_sin_absolutos():
    tpl = (ROOT / "src/templates/privacidad.html").read_text()
    for needle in ("Buttondown", "localStorage", 'id="referidos"',
                   "contacto@trabajaia.com", "Cloudflare"):
        assert needle in tpl
    for banned in ("cero rastreo", "sin cookies", "no recopilamos"):
        assert banned not in tpl.lower()
    build = (ROOT / "scripts/build.py").read_text()
    assert '("/privacidad/", "Privacidad")' in build
    assert 'sitemap_paths.append("/privacidad/")' in build
    home = (ROOT / "src/templates/index.html").read_text()
    assert '<a href="/privacidad/">Privacidad</a>' in home

def test_verificar_dominio_catalogo_registrado_sin_declarar_estafa():
    plats = [
        {"id": "mercor", "name": "Mercor", "website": "https://mercor.com",
         "apply_url": "https://work.mercor.com/jobs",
         "referral_url": "https://work.mercor.com/?referralCode=x"},
        {"id": "sin-dominio", "name": "Sin dominio"},
    ]
    roles = [{"platform_id": "mercor"}]
    catalog = B.verificar_dominio_catalog(plats, roles, {p["id"]: p for p in plats})
    assert catalog == [{
        "id": "mercor", "name": "Mercor",
        "domains": ["mercor.com", "work.mercor.com"],
        "href": "/plataformas/mercor/", "roles": 1,
    }]
    tpl = (ROOT / "src/templates/verificar-dominio.html").read_text()
    for needle in ("no prueba que sea estafa", "no se envía ni se guarda",
                   "xn--", "Subdominio de", "/estafas/", "/detector-estafas/",
                   "vd-share", "min-height:44px", "2px solid var(--ink-mute",
                   ".vd-input::placeholder"):
        assert needle in tpl
    for banned in ("fetch(", "localStorage"):
        assert banned not in tpl
    build = (ROOT / "scripts/build.py").read_text()
    assert 'sitemap_paths.append("/verificar-dominio/")' in build
    assert 'href="/verificar-dominio/"' in build


def test_detector_estafas_local_sin_acusar():
    tpl = (ROOT / "src/templates/detector-estafas.html").read_text()
    for needle in ("no se envía ni se guarda", "no prueba que sea estafa",
                   "/verificar-dominio/", "/estafas/", "/descubre/",
                   "aria-live"):
        assert needle in tpl
    for banned in ("fetch(", "localStorage"):
        assert banned not in tpl
    build = (ROOT / "scripts/build.py").read_text()
    assert 'sitemap_paths.append("/detector-estafas/")' in build
    assert 'href="/detector-estafas/"' in build
    home = (ROOT / "src/templates/index.html").read_text()
    assert "¿Te llegó una oferta rara? Revisa el mensaje" in home
    assert 'href="/detector-estafas/"' in home
