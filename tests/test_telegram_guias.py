from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_guias_es_en_enlazan_canal_telegram():
    for rel in ("src/templates/guia.html", "src/templates/en/guia.html"):
        html = (ROOT / rel).read_text(encoding="utf-8")
        assert "https://t.me/trabajaia" in html, rel
