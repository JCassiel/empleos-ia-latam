"""OG dinámica fechada top vacantes (loop 20 dic 23:27): compartir
/mejor-pagadas/ y /descubre/ con dato vivo, sin og:image roto."""
import re
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)


def test_og_top_generada_y_enlazada(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    for page_path in ("mejor-pagadas/index.html", "descubre/index.html"):
        page = (out / page_path).read_text(encoding="utf-8")
        m = re.search(r'property="og:image" content="https://[^"]+/(og-top-\d{8}\.png)"', page)
        assert m, page_path
        img = out / m.group(1)
        assert img.is_file() and img.stat().st_size > 5000
        assert img.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "og-image.jpg" in home  # la home conserva la OG de marca


def test_og_sin_umbral_no_inventa(tmp_path):
    dest = tmp_path / "og.png"
    assert B.write_og_top_image(dest, None, 77, "20 de diciembre de 2026")
    assert dest.is_file()
