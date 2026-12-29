"""Tests para compuertas SEO, sitemap por fechas reales, IndexNow y workflow."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import build as B
from pipeline.indexnow import compute_changed_urls, parse_sitemap_entries, submit_indexnow
from pipeline.seo_gates import run_seo_gates

REPO = Path(__file__).resolve().parent.parent


def test_seo_gates_pass_on_built_site(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    report = run_seo_gates(site_dir=out, domain="trabajaia.com")
    assert report["ok"] is True, f"Errores SEO inesperados: {report['errors']}"
    assert report["pages_checked"] >= 230
    assert report["sitemap_urls"] >= 200


def test_seo_gates_catches_missing_canonical_and_broken_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    # Quitar canonical del home y romper robots.txt + sitemap
    home_file = out / "index.html"
    home_text = home_file.read_text(encoding="utf-8")
    home_file.write_text(
        home_text.replace('<link rel="canonical" href="https://trabajaia.com/">', ""),
        encoding="utf-8",
    )
    (out / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")

    sitemap_file = out / "sitemap.xml"
    sitemap_file.write_text(
        sitemap_file.read_text(encoding="utf-8").replace(
            "https://trabajaia.com/empleos/", "https://trabajaia.com/no-existe-pagina/"
        ),
        encoding="utf-8",
    )

    report = run_seo_gates(site_dir=out, domain="trabajaia.com")
    assert report["ok"] is False
    joined = "\n".join(report["errors"])
    assert "falta <link rel='canonical'>" in joined
    assert "robots.txt" in joined
    assert "página inexistente" in joined


def test_seo_gates_rejects_noindex_and_mismatched_canonical_in_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)

    jobs_file = out / "empleos" / "index.html"
    jobs_html = jobs_file.read_text(encoding="utf-8")
    jobs_file.write_text(
        jobs_html.replace(
            '<link rel="canonical" href="https://trabajaia.com/empleos/">',
            '<link rel="canonical" href="https://trabajaia.com/">'
            '<meta name="robots" content="noindex, follow">',
        ),
        encoding="utf-8",
    )

    report = run_seo_gates(site_dir=out, domain="trabajaia.com")
    assert not report["ok"]
    assert any("no coincide con la canónica" in error for error in report["errors"])
    assert any("página con noindex" in error for error in report["errors"])


def test_sitemap_uses_real_per_role_and_per_post_lastmod(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    roles = json.loads((REPO / "data" / "roles.json").read_text(encoding="utf-8"))
    open_roles = {r["id"]: r for r in roles if r["status"] == "open"}

    entries = parse_sitemap_entries(out / "sitemap.xml")
    for rid, role in open_roles.items():
        loc = f"https://trabajaia.com/empleos/{rid}/"
        expected = role.get("last_verified") or role["first_seen"]
        assert entries[loc] == expected

    # Ningún /404.html en sitemap y XML parsea correctamente
    ET.fromstring((out / "sitemap.xml").read_text(encoding="utf-8"))
    assert "https://trabajaia.com/404.html" not in entries


def test_indexnow_skips_without_secret_and_submits_only_changed_urls(tmp_path, monkeypatch):
    monkeypatch.delenv("INDEXNOW_KEY", raising=False)
    site_dir = tmp_path / "site"
    site_dir.mkdir()
    (site_dir / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        '  <url><loc>https://trabajaia.com/</loc><lastmod>2026-12-12</lastmod></url>\n'
        '  <url><loc>https://trabajaia.com/empleos/a/</loc><lastmod>2026-12-10</lastmod></url>\n'
        '</urlset>\n',
        encoding="utf-8",
    )
    state_file = tmp_path / "indexnow_state.json"

    # 1. Sin secreto: omite limpiamente sin lanzar excepción ni escribir archivos.
    res_skip = submit_indexnow(site_dir=site_dir, domain="trabajaia.com", state_file=state_file)
    assert res_skip["status"] == "skipped"
    assert res_skip["submitted_count"] == 0
    assert not state_file.exists()

    # 2. Con secreto + estado previo donde "/" ya estaba enviado el 2026-12-12: solo envía /empleos/a/.
    state_file.write_text(
        json.dumps({"urls": {"https://trabajaia.com/": "2026-12-12"}}),
        encoding="utf-8",
    )
    posted_calls: list[dict] = []

    def fake_poster(_endpoint: str, payload: dict) -> int:
        posted_calls.append(payload)
        return 200

    changed = compute_changed_urls(
        parse_sitemap_entries(site_dir / "sitemap.xml"),
        {"https://trabajaia.com/": "2026-12-12"},
    )
    assert changed == ["https://trabajaia.com/empleos/a/"]

    res_ok = submit_indexnow(
        site_dir=site_dir,
        domain="trabajaia.com",
        state_file=state_file,
        api_key="test-indexnow-key-123",
        write_key_file=True,
        poster=fake_poster,
    )
    assert res_ok["status"] == "submitted"
    assert res_ok["submitted_count"] == 1
    assert (site_dir / "test-indexnow-key-123.txt").read_text(encoding="utf-8") == "test-indexnow-key-123"
    assert posted_calls[0]["urlList"] == ["https://trabajaia.com/empleos/a/"]


def test_workflow_daily_pipeline_has_conditional_secrets_and_no_literals():
    wf_path = REPO / ".github" / "workflows" / "daily-pipeline.yml"
    assert wf_path.is_file()
    text = wf_path.read_text(encoding="utf-8")
    assert "schedule:" in text
    assert "workflow_dispatch:" in text
    # Sin secretos de deploy: el workflow solo cosecha y commitea;
    # el despliegue lo hace el cron de Manolo (respaldo documentado).
    assert "CLOUDFLARE_API_TOKEN" not in text
    assert "secrets." in text  # solo referencias, nunca literales
    # Nunca debe contener tokens ni claves reales embebidas.
    for forbidden in ("cfut_", "cfat_", "ghp_", "github_pat_"):
        assert forbidden not in text


def test_pareto_seo_pages_generated_in_build_and_sitemap(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    entries = parse_sitemap_entries(out / "sitemap.xml")

    for rel_path, canon_path in (
        ("plataformas/mercor/es-legitima/index.html", "/plataformas/mercor/es-legitima/"),
        ("plataformas/terac/es-legitima/index.html", "/plataformas/terac/es-legitima/"),
        ("estafas/index.html", "/estafas/"),
        ("publicar-vacante/index.html", "/publicar-vacante/"),
    ):
        page_file = out / rel_path
        assert page_file.is_file(), f"Falta página Pareto {rel_path}"
        html_text = page_file.read_text(encoding="utf-8")
        assert f'<link rel="canonical" href="https://trabajaia.com{canon_path}">' in html_text
        if canon_path in ("/plataformas/", "/empleos/", "/es-legitima/"):
            assert f"https://trabajaia.com{canon_path}" in entries

    estafas_html = (out / "estafas" / "index.html").read_text(encoding="utf-8")
    assert "mercor.com" in estafas_html
    assert "terac.com" in estafas_html
    pub_html = (out / "publicar-vacante" / "index.html").read_text(encoding="utf-8")
    assert "Greenhouse" in pub_html
    assert "fuentes ATS configuradas" in pub_html


def test_build_headers_seguridad_sin_csp():
    headers = B.build_headers()
    assert headers.startswith("/*\n")
    assert "X-Frame-Options: DENY" in headers
    assert "X-Content-Type-Options: nosniff" in headers
    assert "Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()" in headers
    # Sin CSP general a propósito: scripts/estilos inline la
    # romperían. Única excepción: frame-ancestors en /embed/* para
    # el widget incrustable (loop 20 dic 2026).
    assert headers.count("Content-Security-Policy") == 1
    assert "Content-Security-Policy: frame-ancestors *" in headers
    assert headers.index("/embed/*") < headers.index(
        "Content-Security-Policy")


def test_worker_aplica_cabeceras_en_direct_upload():
    worker = (REPO / "src" / "worker" / "_worker.js").read_text(encoding="utf-8")
    assert "env.ASSETS.fetch(request)" in worker
    for header in ("X-Frame-Options", "Permissions-Policy",
                   "Cross-Origin-Opener-Policy"):
        assert header in worker
