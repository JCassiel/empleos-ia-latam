#!/usr/bin/env python3
"""Wrapper diario: pipeline ATS + build + SEO gates + REPORT.md"""
import subprocess, sys, pathlib
root=pathlib.Path(__file__).resolve().parent.parent
steps=[[sys.executable,"scripts/pipeline/run.py","--out-dir","data/pipeline"],[sys.executable,"scripts/build.py"],[sys.executable,"scripts/pipeline/seo_gates.py","--site-dir","site","--domain","trabajaia.com","--report","data/pipeline/seo_report.json"]]
# Empleos LATAM: si la fuente falla se conserva el dato anterior (el build
# filtra vencidas); nunca tumbar el pipeline ni cerrar todo por una fuente.
optional=[[sys.executable,"scripts/pipeline/empleos_latam.py"]]
lines=["# Pipeline diario TrabajaIA\n"]
ok=True
for s in optional:
    r=subprocess.run(s,cwd=root,capture_output=True,text=True)
    lines.append(f"## {' '.join(s)} (opcional)\n\n```\n{(r.stdout+r.stderr)[-3000:]}\n```\n")
for s in steps:
    r=subprocess.run(s,cwd=root,capture_output=True,text=True)
    lines.append(f"## {' '.join(s)}\n\n```\n{(r.stdout+r.stderr)[-3000:]}\n```\n")
    if r.returncode!=0: ok=False; break
(root/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
sys.exit(0 if ok else 1)
