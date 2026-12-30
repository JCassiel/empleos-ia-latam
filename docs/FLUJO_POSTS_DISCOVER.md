# Flujo de posts Discover en TrabajaIA

**Fecha:** 2026-12-29  
**Estrategia vigente:** 75% TrabajaIA / 25% Gangaka · **Máximo 5 URLs editoriales nuevas por semana entre ambos sitios** (TrabajaIA: 3–4/semana). Cero contenido de relleno.

## 1. Plantilla `vacante_plataforma` / `guia_discover` en `scripts/build.py`

Soportada en `src/templates/guia.html` y `src/templates/noticia.html` con retrocompatibilidad total:
- Título gancho honesto con plataforma/rol y paga real.
- Portada **1600×900** sin texto (`>=1200px`).
- Primer párrafo / `deck` con **paga y elegibilidad**.
- **Botón/tarjeta de aplicar arriba** (`apply_top_html`) con enlace de referido y **aviso de referido junto al enlace**.
- **Pros y contras** breves de la plataforma (`pros`, `contras`).
- **FAQ** (`faq`, HTML + JSON-LD `FAQPage`).
- Fecha real de actualización (`updated`) y verificación de paga (`pay_verified`).

## 2. Flujo automatizado y linter bloqueante

Script: `scripts/discover_posts.py`

```bash
# 1. Auditar guías y noticias actuales
python3 scripts/discover_posts.py audit

# 2. Generar borrador desde plataformas verificadas
python3 scripts/discover_posts.py generate --platform <id>

# 3. Validar antes de publicar
python3 scripts/discover_posts.py lint data/drafts/<slug>.md --today YYYY-MM-DD --check-weekly

# 4. Publicar solo si pasa linter y tope semanal
python3 scripts/discover_posts.py generate --platform <id> --publish --max-weekly 4
```

El linter **bloquea** publicar si falta `pay_verified` de hoy, imagen grande (`>=1200px`), enlace de referido, aviso junto al enlace, `pros`/`contras`, `faq` o si se excede el tope semanal.
