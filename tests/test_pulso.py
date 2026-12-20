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
