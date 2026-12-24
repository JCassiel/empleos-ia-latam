"""Haz match /descubre/: mazo swipe solo con referido + botón hero."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_descubre_template_y_hero():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ("ME INTERESA", "PASO", "btn-undo", "trabajaia:mesa",
                   "prefers-reduced-motion", "pointerdown", "Tus matches"):
        assert needle in tpl
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "Haz match con vacantes" in home and "/descubre/" in home
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["descubre/index.html"]' in build
    assert "has_referral" in build.split("Haz match (/descubre/)")[1][:600]


def test_etiqueta_referido_con_fecha_real():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    assert "referral-label" in tpl and "c.referralLabel" in tpl
    assert "Sin comisión" not in tpl and "Empresa verificada" not in tpl
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert "Referido · enlace verif." in build
    assert 'r.get("last_verified") or r["first_seen"]' in build


def test_puente_mi_mesa_visible_y_hash():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ('id="mesa-pill"', 'href="/#mesa"', "updateMesaPill",
                   "Ver Mi cuenta (", "preSaved", "min-height:44px"):
        assert needle in tpl
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "openMesaFromHash" in home and "location.hash === '#mesa'" in home


def test_mi_mesa_filtros_seguimiento():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    for needle in ("data-mesa-filter", "mesaFilter", "pendingRef",
                   "te falta postular a ", "Seguir en Haz match",
                   "utm_source=mi-mesa", "aria-pressed"):
        assert needle in home
    # conteos solo de vacantes activas (entries ya filtradas contra JOBS)
    assert "Object.entries(state.mesa).filter(([id]) => JOBS.some(j => j.id === id))" in home


def test_comparte_tu_match_whatsapp_interno():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ("Comparte tu match", "shareUrl", "wa.me/?text=",
                   "encodeURIComponent", "utm_campaign=match_swipe",
                   "c.detailUrl", "Tarifa publicada: ",
                   "sujetos a la evaluación", "min-height:44px",
                   "aria-live=\"polite\"", "hideShare"):
        assert needle in tpl
    # el mensaje nunca lleva el enlace de referido directo
    assert "applyUrl" not in tpl.split("function shareUrl")[1].split("function showShare")[0]

def test_descubre_tactiles_44_y_svg_sin_tofu():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in (".detail-link{display:flex", "min-height:44px;margin:-8px 0 -6px",
                   'class="detail-link"', ".match-btn svg", ":focus-visible{outline:3px",
                   ".match-summary li a{display:inline-flex"):
        assert needle in tpl
    # glifos que salen tofu en algunos sistemas fuera de los botones
    for glyph in (">✕</button>", ">↩</button>", ">♥</button>"):
        assert glyph not in tpl
    assert tpl.count('aria-hidden="true"><path') >= 2
    assert "@media (max-width:480px)" in tpl and "height:min(456px,54dvh)" in tpl
    # resumen no aplastado por flex y compartir dentro del fold 390x844
    for needle in (".swipe-card .summary{font-size:14.5px;line-height:1.35;flex:0 0 auto;min-height:2.7em",
                   "-webkit-line-clamp:3", ".match-btn{width:52px;height:52px}",
                   ".share-slot{min-height:44px", "margin-top:4px}",
                   ".match-note a{display:inline-flex;align-items:center;min-height:44px"):
        assert needle in tpl, needle
    css = (REPO / "src/styles/main.css").read_text(encoding="utf-8")
    assert "min-height: 44px;\n  margin-block: -8px;" in css

def test_contraste_aplicar_aa_y_borde_deshacer():
    # Degradado claro: texto blanco AA (>=4.5:1) en cada parada;
    # antes #d35e38=3.87 y #c88a2b=2.95 (auditoría 390 ronda 14:12).
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    def ratio(a, b):
        l1, l2 = lum(a), lum(b)
        return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
    for stop in ("#b53d20", "#b84a26", "#9a5a14"):
        assert ratio("#ffffff", stop) >= 4.5, stop
    # degradado oscuro con texto #0e1216 también AA
    for stop in ("#f07b5b", "#e8b85c"):
        assert ratio("#0e1216", stop) >= 4.5, stop
    css = (REPO / "src/styles/main.css").read_text(encoding="utf-8")
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "#b84a26 55%, #9a5a14" in css and "#B84A26 55%,#9A5A14" in home
    assert "#c88a2b 100%" not in css
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    # borde Deshacer identificable (>=3:1 no textual): --muted en claro/oscuro
    assert ".match-btn.undo{width:48px;height:48px;color:var(--muted);border-color:var(--muted)}" in tpl
    assert ratio("#59626e", "#ffffff") >= 3 and ratio("#939ca6", "#151b21") >= 3


def test_submazos_filtrables_descubre():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ('data-deck="espanol"', 'data-deck="sin-experiencia"',
                   'data-deck="mejor-pagadas"', "aria-pressed", "loadDeck",
                   "get('mazo')", "window.history.replaceState",
                   "c.spanish", "c.noExp", "(c.payMax||0)>=100",
                   ".deck-chip{flex:none;min-height:44px", "btn-all-deck", "Tope US$100+/h"):
        assert needle in tpl, needle
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert '"spanish": "español" in' in build
    assert '"noExp": bool(r.get("sin_experiencia"))' in build


def test_descubre_jsonld_itemlist_solo_fichas_internas():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    seg = build.split("def descubre_jsonld")[1].split("def embed_roles")[0]
    assert "CollectionPage" in seg and "ItemList" in seg
    assert "/empleos/{c['id']}/" in seg and "numberOfItems" in seg
    assert "applyUrl" not in seg and "referral" not in seg
    assert "extra_head_html=descubre_jsonld(match_cards" in build


def test_descubre_hover_aplicar_conserva_contraste():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    assert ".apply-btn:hover{text-decoration:none;filter:brightness(1.06);color:var(--copper-fg)}" in tpl


def test_mazo_del_dia_top10_compartible():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ('data-deck="hoy"', "★ Top 10 de hoy",
                   "hoyIds[c.id]", "(hoyPorPlat[c.platform]||0)<3",
                   "Tarifa publicada, no garantizada",
                   "DECKS[name](c,i)", "mazo=hoy&", "utm_campaign=mazo_hoy",
                   "tarifa publicada ≠ ganancia garantizada"):
        assert needle in tpl, needle


def test_captacion_email_tras_tercer_match():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ('id="match-email" hidden',
                   "buttondown.com/api/emails/embed-subscribe/trabajaia",
                   "trabajaia-descubre-3matches",
                   "liked.length<3",
                   "trabajaia:descubre-email",
                   'id="match-email-close"',
                   ".match-email[hidden]{display:none}",
                   "min-height:44px;padding:10px 12px"):
        assert needle in tpl, needle


def test_recuperar_postulaciones_pendientes():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ("showPending", "pending-wrap", "trabajaia:descubre-pendientes",
                   "24*60*60*1000", "rec.status!=='Guardada'", "activeIds[id]",
                   "por revisar →", "descubre-pendientes-cierre",
                   "72*60*60*1000", "countPending",
                   "has-pending", "pending-close"):
        assert needle in tpl
    # sin fecha válida no se afirma antigüedad; nunca referido directo
    assert "if(t&&t<cutoff)n++" in tpl
    assert "applyUrl" not in tpl.split("function countPending")[1].split("pending-close")[0]
    assert "utm_medium=pendientes" not in tpl  # sin UTM interno (Gemini+Astra)
