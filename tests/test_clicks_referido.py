"""Medición de clics de referido (checklist GPT-6.3 #4, 22 dic 2026)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_beacon_en_main_y_descubre():
    main = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    descubre = (ROOT / "src/templates/descubre.html").read_text(encoding="utf-8")
    assert "/api/clicks" in main
    assert "sponsored" in main
    assert "sendBeacon" in main
    # Descubre ya carga main.js mediante la plantilla base.
    assert "/api/clicks" not in descubre
    assert "/main.js?" in (ROOT / "src/templates/base.html").read_text()


def test_worker_cuenta_por_pagina_sin_datos_personales():
    worker = (ROOT / "src/worker/_worker.js").read_text(encoding="utf-8")
    assert '"/api/clicks"' in worker
    assert "clics:total:${page}" in worker
    assert "COMUNIDAD_KV" in worker
    # El payload solo lleva página y host: nada de IP/cookies en el conteo.
    clicks = worker.split("async function clicks", 1)[1].split("\n}", 1)[0]
    assert "cf-connecting-ip" not in clicks
    assert "cookie" not in clicks.lower()


def test_kv_comunidad_cache_isolate():
    # KV 26 dic 2026: listados de comunidad cacheados 45 s en el
    # isolate (la respuesta personal no va al edge).
    from pathlib import Path
    worker = (Path(__file__).resolve().parent.parent / "src" / "worker" / "_worker.js").read_text(encoding="utf-8")
    assert "listCache" in worker and "45000" in worker
