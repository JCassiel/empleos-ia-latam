"""Empleos LATAM: colector con atribución, expiración y sección secundaria."""
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts" / "pipeline"))

from empleos_latam import is_live, normalize_jobicy, normalize_remoteok  # noqa: E402


def test_jobicy_normaliza_con_atribucion_y_expiracion():
    job = normalize_jobicy({
        "id": 1, "jobTitle": "AI Deployment Strategist - Mexico",
        "companyName": "Axion", "jobGeo": "Mexico", "jobType": ["Full-Time"],
        "jobLevel": "Senior", "jobIndustry": ["AI"], "jobExcerpt": "Hola",
        "url": "https://jobicy.com/jobs/1-x",
        "pubDate": "2026-12-19T12:00:00+00:00",
        "expiryDate": "2027-01-18T23:59:59+00:00",
    })
    assert job["source"] == "Jobicy"
    assert job["apply_url"] == job["source_url"] == "https://jobicy.com/jobs/1-x"
    assert job["expires"] == "2027-01-18"
    assert is_live(job, date(2026, 12, 19))
    assert not is_live(job, date(2027, 1, 19))


def test_remoteok_solo_latam_worldwide_mexico():
    base = {"id": "9", "position": "Engineer", "company": "Acme",
            "url": "https://remoteok.com/remote-jobs/9",
            "date": "2026-12-19T00:00:00+00:00", "tags": ["dev"],
            "description": "<p>Hola</p>", "salary_min": 50000, "salary_max": 80000}
    assert normalize_remoteok({**base, "location": "United States"}) is None
    job = normalize_remoteok({**base, "location": "Latin America"})
    assert job["source"] == "Remote OK" and job["expires"] == "2027-02-02"
    assert "US$50,000" in job["salary"]


def test_seccion_secundaria_en_build_y_home():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["empleos-latam/index.html"]' in build
    assert "JobPosting" in build.split("Empleos LATAM (/empleos-latam/)")[1][:16000]
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    # Referido primero (toggle estilo Humans Wanted, Cassiel 19 dic 22:20):
    # el segmento Entrenamiento IA va primero y activo; Empleos LATAM es
    # el segundo segmento. El botón swipe sigue siendo el CTA del hero.
    assert 'class="mode-toggle"' in home
    assert home.index("Entrenamiento IA") < home.index("/empleos-latam/")
    assert 'href="/" aria-current="page">Entrenamiento IA' in home
    assert "Haz match con vacantes" in home
    tpl = (REPO / "src/templates/empleos-latam.html").read_text(encoding="utf-8")
    assert "no tienen enlace de referido" in tpl
    assert "prefers-reduced-motion" in tpl
    # Aviso mínimo móvil (Cassiel 19 dic 23:10): 1-2 líneas, sin caja.
    assert "Transparencia:</strong>" not in tpl
    assert ".latam-note{color:var(--muted);font-size:13px" in tpl


def test_hubs_pseo_elegibilidad_y_filtro_mexico():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert '("mexico", "mexico"' in build and "len(hub_jobs) < 5" in build
    # LATAM/Anywhere también elegible desde México (filtro y hub).
    assert 'keys.append("mexico")' in build
    tpl = (REPO / "src/templates/empleos-latam.html").read_text(encoding="utf-8")
    assert "{{{ hubs_html }}}" in tpl and "{{ h1_label }}" in tpl


def test_onboarding_perfil_1_minuto_y_chips_simples():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "Tu perfil en 1 minuto" in home
    for chip in ("Cualquier paga", "Solo con paga publicada",
                 "Cualquier horario", "Sin experiencia"):
        assert chip in home
    # Los chips filtran de verdad sobre el mismo estado que los qchips.
    assert "data-simple=\"anyPay\"" in home
    assert "state.quick.withPay = false" in home
    assert "state.quick.sinExp = !state.quick.sinExp" in home
    assert "prefers-reduced-motion" in home


def test_onboarding_v2_conteo_vivo_url_y_relaja_filtros():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    # CTA del perfil con conteo vivo según diagnóstico.
    assert "function diagMatchCount()" in home
    assert "'Ver ' + n + ' vacantes para mí'" in home
    # Chips reflejados en URL compartible y leídos al abrir el enlace.
    assert "url.searchParams.set('paga', 'publicada')" in home
    assert "url.searchParams.set('experiencia', 'sin-experiencia')" in home
    assert "params.get('paga') === 'publicada'" in home
    # 0 resultados: relajar paga -> experiencia con conteos, nunca vacío seco.
    assert "data-relax" in home
    assert "Aceptar paga por consultar" in home
    assert "Incluir roles con experiencia" in home


def test_hubs_mexico_por_area_solo_con_3_vivas():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert '"/empleos-latam/mexico/{slug}/"' in build
    assert "len(area_jobs) < 3" in build
    assert "México · {html.escape(label)}" in build
    # Sin referido en esta sección: el hub no inventa enlace de referido.
    assert "Sin referido: aplicas directo en la fuente" in build


def test_barra_inferior_sin_confianza_y_hubs_colapsados():
    # Cassiel 19 dic 23:11: fuera Confianza de la barra inferior, botones
    # más grandes; Centro de Confianza sigue discreto en el pie.
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    from build import home_bottom_nav

    nav = home_bottom_nav()
    css = (REPO / "src/styles/home-bottom-nav.css").read_text(encoding="utf-8")
    assert "Confianza" not in nav
    assert nav.count("bnav-btn") == 4
    assert "grid-template-columns: repeat(4," in css
    assert "min-height: 64px" in css
    assert 'data-open="trust"' in home  # pie
    # Hubs /empleos-latam/ colapsados: primera vacante en primer pantallazo,
    # enlaces siguen en el DOM para SEO.
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'class="latam-hubs-more"' in build
    assert "Explorar por país y área" in build


def test_excerpt_decodifica_entidades_html():
    job = normalize_jobicy({
        "id": 2, "jobTitle": "Engineer", "companyName": "Acme",
        "jobGeo": "LATAM", "jobExcerpt": "We&rsquo;re hiring&hellip; &amp; growing",
        "url": "https://jobicy.com/jobs/2-x",
        "pubDate": "2026-12-19", "expiryDate": "2027-01-18",
    })
    assert job["excerpt"] == "We’re hiring… & growing"
    assert "&hellip;" not in job["excerpt"]


def test_jobposting_latam_uses_source_employment_geography_and_dates(tmp_path, monkeypatch):
    import json
    import re
    import build as B

    cases = (
        ("contrato", ["Contract", "Part-Time"], "LATAM, Canada"),
        ("global", [], "Worldwide"),
        ("pais", ["Full-Time"], "Brazil"),
    )
    jobs = []
    for slug, types, geo in cases:
        job = normalize_jobicy({
            "id": slug, "jobTitle": slug, "companyName": "Empresa de prueba",
            "jobGeo": geo, "jobType": types, "jobExcerpt": "Texto de prueba",
            "url": f"https://jobicy.com/jobs/{slug}",
            "pubDate": "2026-12-19T12:00:00+00:00",
            "expiryDate": "2027-01-18T23:59:59+00:00",
        })
        jobs.append(job)
    remoteok = normalize_remoteok({
        "id": "7", "position": "Remota", "company": "Empresa",
        "location": "Latin America", "date": "2026-12-19",
        "url": "https://remoteok.com/remote-jobs/7",
    })
    jobs.append(remoteok)
    unknown_date = {**jobs[0], "slug": "sin-fecha", "published": "", "title": "Sin fecha"}
    jobs.append(unknown_date)
    excluded = [
        {**jobs[0], "slug": "enlace-aplicar-inseguro", "apply_url": "http://example.org/aplicar"},
        {**jobs[0], "slug": "enlace-fuente-incompleto", "source_url": "https://"},
        {**jobs[0], "slug": "vacante-vencida", "expires": "2026-12-24"},
    ]
    load_json = B.load_json

    def load_fixture(path):
        return {"jobs": jobs + excluded} if path.name == "empleos_latam.json" else load_json(path)

    monkeypatch.setattr(B, "load_json", load_fixture)
    monkeypatch.setattr(B, "hoy_mexico", lambda: date(2026, 12, 25))
    out = tmp_path / "site"
    B.build_site(out)
    articles = {}
    postings = {}
    for job in jobs:
        article = (out / "empleos-latam" / job["slug"] / "index.html").read_text()
        articles[job["title"]] = article
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', article, flags=re.S)
        payloads = [json.loads(block) for block in blocks]
        postings[job["title"]] = next(
            (payload for payload in payloads if payload.get("@type") == "JobPosting"), None
        )

    assert postings["contrato"]["employmentType"] == ["CONTRACTOR", "PART_TIME"]
    assert postings["contrato"]["applicantLocationRequirements"] == [
        {"@type": "AdministrativeArea", "name": "Latin America"},
        {"@type": "Country", "name": "Canada"},
    ]
    assert "employmentType" not in postings["global"]
    assert "applicantLocationRequirements" not in postings["global"]
    assert postings["pais"]["employmentType"] == "FULL_TIME"
    assert postings["pais"]["applicantLocationRequirements"] == {"@type": "Country", "name": "Brazil"}
    assert postings["contrato"]["validThrough"] == "2027-01-18"
    assert '<time datetime="2027-01-18">2027-01-18</time>' in articles["contrato"]
    assert postings["Remota"]["datePosted"] == "2026-12-19"
    assert "validThrough" not in postings["Remota"]
    assert remoteok["expires"] not in articles["Remota"]
    index = (out / "empleos-latam" / "index.html").read_text()
    assert remoteok["expires"] not in index
    assert postings["Sin fecha"] is None
    sitemap = (out / "sitemap.xml").read_text()
    for job in excluded:
        slug = job["slug"]
        assert not (out / "empleos-latam" / slug).exists()
        assert f"/empleos-latam/{slug}/" not in index
        assert f"/empleos-latam/{slug}/" not in sitemap
