import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build


def test_landing_faq_visible_y_schema_coinciden():
    visible, jsonld = build.landing_faq(
        "Vacantes en español", 10, "el título dice Spanish",
        "revisados el 28 dic")
    assert "Preguntas frecuentes" in visible
    assert "Hoy hay 10 roles abiertos" in visible
    d = json.loads(re.search(r">(.+)</script>", jsonld).group(1))
    assert d["@type"] == "FAQPage" and len(d["mainEntity"]) == 2
    assert "10 roles" in d["mainEntity"][0]["acceptedAnswer"]["text"]
    assert "Cassiel" not in visible + jsonld


def test_landing_faq_vacia_honesta():
    visible, _ = build.landing_faq("X", 0, "criterio", "sin roles")
    assert "Hoy no hay roles" in visible


def test_landing_faq_paga_solo_con_mediana():
    visible, jsonld = build.landing_faq(
        "X", 10, "criterio", "revisados el 28 dic",
        " · mediana publicada US$40/h (n=8) · top 10% desde US$90/h")
    assert "¿Cuánto pagan estos roles?" in visible
    assert "mediana publicada US$40/h (n=8)" in visible
    d = json.loads(re.search(r">(.+)</script>", jsonld).group(1))
    assert len(d["mainEntity"]) == 3
    assert "top 10% desde US$90/h" in d["mainEntity"][2]["acceptedAnswer"]["text"]
    visible2, _ = build.landing_faq("X", 2, "criterio", "hoy", "")
    assert "¿Cuánto pagan" not in visible2


def test_landing_faq_nuevas_solo_con_conteo_real():
    visible, jsonld = build.landing_faq(
        "X", 10, "criterio", "revisados el 28 dic", "",
        "2 vacantes se agregaron el 28 dic 2026")
    assert "¿Hay vacantes nuevas en esta lista?" in visible
    assert "2 vacantes se agregaron el 28 dic 2026" in visible
    d = json.loads(re.search(r">(.+)</script>", jsonld).group(1))
    assert any("nuevas" in q["name"] for q in d["mainEntity"])
    visible2, _ = build.landing_faq("X", 10, "criterio", "hoy", "", "")
    assert "¿Hay vacantes nuevas" not in visible2
