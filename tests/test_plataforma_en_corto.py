from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_ficha_plataforma_en_corto_es_en():
    for name in ["plataforma.html", "en/plataforma.html"]:
        html = (ROOT / "src/templates" / name).read_text(encoding="utf-8")
        assert "{{{ quick_html }}}" in html, name
    build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    assert build.count("platform_quick_html(platform, p_roles") == 2
    assert "elegibles desde México" in build

    assert "mx_pct" in build and "({mx_pct}%)" in build
