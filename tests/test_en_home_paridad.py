"""Paridad home EN con la ES simplificada (Cassiel 20 dic 2026 12:35)."""
from pathlib import Path

TPL = Path(__file__).resolve().parents[1] / "src" / "templates" / "en" / "index.html"


def test_en_home_paridad_es():
    t = TPL.read_text(encoding="utf-8")
    # Título primero, sin kicker de radar
    assert "AI JOBS" not in t
    assert t.index("<h1") < t.index('class="mode-toggle"')
    mode_toggle = t.split('class="mode-toggle"', 1)[1].split("</nav>", 1)[0]
    assert ">AI Training</a>" in mode_toggle and ">LATAM Jobs</a>" in mode_toggle
    assert "roles_count" not in mode_toggle and "platforms_count" not in mode_toggle
    assert t.index("{{ roles_count }} open roles · Latest review on {{ reviewed_label }}") < t.index('class="mode-toggle"')
    # Match grande + buscador sin selector MX + filtros tras botón
    assert "Match with roles" in t and "hero-match-btn" in t
    assert "country-select" not in t and ">Filters</a>" in t
    # Perfil 1 minuto un paso a la vez
    assert "Your profile in 1 minute" in t and 'data-step="2"' in t
    # Sin secciones largas anteriores
    for gone in ("Which role suits you?", "Platform directory", "Struggling to find work", "Browse by type of work"):
        assert gone not in t
    # Herramientas tarjeta grandes + paginación compacta real
    assert "tool-tile" in t and "min-height:80px" in t
    assert "en-page-label" in t and "Page " in t
