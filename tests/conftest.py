"""Configuración común de los tests: los scripts viven en scripts/."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))


@pytest.fixture(scope="session")
def generated_site(tmp_path_factory):
    """Sitio generado para pruebas que solo leen los archivos de salida."""
    from build import build_site

    out = tmp_path_factory.mktemp("trabajaia") / "site"
    build_site(out)
    return out
