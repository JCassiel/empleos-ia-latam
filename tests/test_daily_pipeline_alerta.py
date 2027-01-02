"""Pipeline diario: la alerta de canal sale sola o hay silencio."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "daily_pipeline", ROOT / "scripts/daily_pipeline.py")
dp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dp)


def runner(rc, out=""):
    return lambda *a, **k: SimpleNamespace(returncode=rc, stdout=out, stderr="")


def test_alerta_lista_se_escribe(tmp_path):
    estado, texto = dp.run_alerta(tmp_path, runner(0, "🆕 Nueva vacante\n"))
    assert estado == "lista" and "Nueva vacante" in texto
    assert (tmp_path / dp.ALERTA_REL).read_text(encoding="utf-8").strip() == "🆕 Nueva vacante"
    assert (tmp_path / dp.ALERTA_TG_REL).read_text(encoding="utf-8").strip() == "🆕 Nueva vacante"


def test_silencio_borra_alerta_vieja(tmp_path):
    destino = tmp_path / dp.ALERTA_REL
    destino_tg = tmp_path / dp.ALERTA_TG_REL
    destino.parent.mkdir(parents=True)
    destino.write_text("aviso de ayer\n", encoding="utf-8")
    destino_tg.write_text("aviso tg de ayer\n", encoding="utf-8")
    estado, _ = dp.run_alerta(tmp_path, runner(3))
    assert estado == "silencio"
    assert not destino.exists()
    assert not destino_tg.exists()


def test_error_no_deja_alerta(tmp_path):
    estado, _ = dp.run_alerta(tmp_path, runner(1, "boom"))
    assert estado == "error"
    assert not (tmp_path / dp.ALERTA_REL).exists()
    assert not (tmp_path / dp.ALERTA_TG_REL).exists()

