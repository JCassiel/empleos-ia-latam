#!/usr/bin/env python3
"""Wrapper diario: pipeline ATS + build + SEO gates + REPORT.md.

Al final genera la alerta de canal (WhatsApp/Telegram) solo si hoy entró
una vacante nueva verificada hoy con referido; si nada califica, silencio
(rc 3 de alerta_diaria_canal.py) y se borra cualquier alerta vieja para
que nunca se publique un aviso de otro día. La alerta queda en
data/pipeline/alerta_canal.txt lista para publicar; este wrapper no
publica en el canal (eso requiere la sesión vinculada).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALERTA_REL = Path("data/pipeline/alerta_canal.txt")
ALERTA_TG_REL = Path("data/pipeline/alerta_telegram.txt")


def run_alerta(root=ROOT, runner=subprocess.run):
    """Devuelve (estado, texto): 'lista' | 'silencio' | 'error'."""
    destino = Path(root) / ALERTA_REL
    destino_tg = Path(root) / ALERTA_TG_REL
    r = runner([sys.executable, "scripts/alerta_diaria_canal.py", "--canal", "whatsapp"],
               cwd=root, capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        destino.parent.mkdir(parents=True, exist_ok=True)
        texto = r.stdout.strip()
        destino.write_text(texto + "\n", encoding="utf-8")
        r_tg = runner([sys.executable, "scripts/alerta_diaria_canal.py", "--canal", "telegram"],
                      cwd=root, capture_output=True, text=True)
        if r_tg.returncode == 0 and r_tg.stdout.strip():
            destino_tg.write_text(r_tg.stdout.strip() + "\n", encoding="utf-8")
        else:
            destino_tg.unlink(missing_ok=True)
        return "lista", texto
    destino.unlink(missing_ok=True)
    destino_tg.unlink(missing_ok=True)
    if r.returncode == 3:
        return "silencio", ""
    return "error", (r.stdout + r.stderr)[-1000:]


def main(root=ROOT):
    steps = [[sys.executable, "scripts/pipeline/run.py", "--out-dir", "data/pipeline"],
             [sys.executable, "scripts/build.py"],
             [sys.executable, "scripts/pipeline/seo_gates.py", "--site-dir", "site",
              "--domain", "trabajaia.com", "--report", "data/pipeline/seo_report.json"]]
    # Empleos LATAM: si la fuente falla se conserva el dato anterior (el build
    # filtra vencidas); nunca tumbar el pipeline ni cerrar todo por una fuente.
    optional = [[sys.executable, "scripts/pipeline/empleos_latam.py"]]
    lines = ["# Pipeline diario TrabajaIA\n"]
    ok = True
    for s in optional:
        r = subprocess.run(s, cwd=root, capture_output=True, text=True)
        lines.append(f"## {' '.join(s)} (opcional)\n\n```\n{(r.stdout + r.stderr)[-3000:]}\n```\n")
    for s in steps:
        r = subprocess.run(s, cwd=root, capture_output=True, text=True)
        lines.append(f"## {' '.join(s)}\n\n```\n{(r.stdout + r.stderr)[-3000:]}\n```\n")
        if r.returncode != 0:
            ok = False
            break
    if ok:
        estado, texto = run_alerta(root)
        detalle = {"lista": f"Alerta lista en {ALERTA_REL}:\n\n{texto}",
                   "silencio": "Sin vacante nueva verificada hoy: silencio, no se publica relleno.",
                   "error": f"La alerta falló (no tumba el pipeline):\n{texto}"}[estado]
        lines.append(f"## Alerta de canal ({estado})\n\n{detalle}\n")
    (Path(root) / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
