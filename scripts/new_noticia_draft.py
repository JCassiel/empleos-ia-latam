#!/usr/bin/env python3
"""Genera un borrador seguro (status: draft) para Noticias y blog de TrabajaIA.

Nunca publica ni modifica site/. Todos los borradores nacen en
data/noticias/drafts/ y requieren verificación/aprobación manual de Manolo
antes de moverse a data/noticias/ con status: published.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fechas import hoy_mexico  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
DRAFTS_DIR = REPO_ROOT / "data" / "noticias" / "drafts"
VALID_CATEGORIES = (
    "trabajo-y-empleo",
    "mejorar-en-el-trabajo",
    "herramientas-ia",
    "carreras-del-futuro",
    "educacion",
    "busqueda-de-empleo",
)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", value.lower().strip()).strip("-")
    if not slug or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"Slug inválido: {value!r}")
    return slug


def build_draft_content(slug: str, title: str, category: str, today: str) -> str:
    return f"""---
title: "{title}"
slug: "{slug}"
description: "Resumen breve y preciso (máx. 160 caracteres, sin clickbait)."
category: "{category}"
date: "{today}"
updated: "{today}"
status: "draft"
drafted_by: "Gemini"
approved_by: ""
approved_at: ""
cover_image: ""
cover_alt: "Describe claramente la imagen de portada 1600x900"
cover_caption: "Pie de foto verificable (opcional)"
cover_credit: "Crédito o fuente de la imagen"
referral_id: ""
en_corto:
  - "Punto clave 1 basado en una fuente verificada."
  - "Punto clave 2: qué implica para quien busca o mejora su empleo."
  - "Punto clave 3: paso práctico inmediato."
sources:
  - title: "Fuente primaria — completar"
    url: "https://ejemplo.org/fuente-primaria"
    date: "{today}"
---

## Qué pasó (hechos verificados)

Describe los hechos concretos usando únicamente información confirmada en las fuentes citadas. Si un dato no puede verificarse, omítelo.

## Qué significa para tu trabajo (análisis / consejo)

Separa claramente la opinión o recomendación editorial de los hechos reportados.

## Cómo aplicarlo hoy

- Paso 1 concreto y realista.
- Paso 2 concreto y realista.

<!--
CHECKLIST DE VERIFICACIÓN PARA MANOLO (antes de publicar):
[ ] Fuentes primarias confiables citadas con URL y fecha.
[ ] Sin cifras, estadísticas, citas, fechas, salarios ni vacantes inventadas.
[ ] Enlaces revisados y funcionando.
[ ] Portada 1600x900 con derechos confirmados, alt text, caption y crédito.
[ ] SEO listo: title, description, slug, category y "En corto" sin clickbait.
[ ] Si usa referral_id, confirmar URL real aprobada en data/noticias_referrals.json y aviso de comisión.
[ ] Mover a data/noticias/{slug}.md y cambiar status: "published", approved_by: "Manolo", approved_at: "{today}".
-->
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Crea un borrador de Noticias y blog (nunca publica).")
    parser.add_argument("--slug", required=True, help="Identificador URL en kebab-case.")
    parser.add_argument("--title", required=True, help="Titular preciso sin clickbait.")
    parser.add_argument("--category", choices=VALID_CATEGORIES, default="trabajo-y-empleo")
    args = parser.parse_args(argv)

    slug = slugify(args.slug)
    today = hoy_mexico().isoformat()
    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    target = DRAFTS_DIR / f"{today}-{slug}.md"
    if target.exists():
        print(f"Ya existe el borrador: {target}", file=sys.stderr)
        return 1
    target.write_text(build_draft_content(slug, args.title.replace('"', '\\"'), args.category, today), encoding="utf-8")
    print(f"Borrador creado (no publicado): {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
