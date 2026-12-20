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
    assert 'href="#pago-stripe"' in chips
    assert "Método no publicado" in sections
    assert "Frecuencia: No publicada" in sections  # AnyoneAI
    assert "Día de pago: Viernes" in sections
    assert "Ver 1 vacante con referido" in sections
    assert "Sin vacantes con referido hoy" in sections
    assert "/plataformas/mercor/?utm_source=por-pago" in sections
