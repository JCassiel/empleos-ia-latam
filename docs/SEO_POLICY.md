# Política SEO Semana 1 — TrabajaIA + Gangaka (75/25)

## Tope editorial semanal
- **Máximo 5 URLs editoriales nuevas por semana** entre **TrabajaIA** y **Gangaka** combinados (enfoque 75% TrabajaIA / 25% Gangaka).
- **No se generan noticias diarias Discover nuevas** en el build ni en el pipeline diario de TrabajaIA. El contenido existente en `data/noticias/` se conserva sin borrar, con `noindex, follow` y fuera de `sitemap.xml`.

## Higiene de indexación (TrabajaIA)
- **Meta de sitemap:** ~200–280 URLs fuertes (actualizado tras poda Semana 1).
- **Indexables:** home, vacantes IA vivas (`/empleos/<id>/`), hubs `/plataformas/<slug>`, guías evergreen ES (`/guias/`), comparativas, categorías, alternativas, páginas de país LATAM y `/empleos-latam/` consolidado.
- **Noindex, follow y fuera de sitemap:** `/noticias/*`, fichas individuales `/empleos-latam/<slug>/`, páginas secundarias `/en/*`, doorways duplicados `/trabajar-en-*`, subpáginas thin (<3 vacantes activas) y URLs con parámetros de filtro/paginación (`X-Robots-Tag: noindex, follow` vía Worker).
- **Vacantes cerradas/expiradas:** fuera de sitemap y redirección `301` en `_redirects` hacia `/plataformas/<platform_id>/`.
- **JobPosting JSON-LD:** solo en vacantes IA vivas con campos completos (`datePosted`, `validThrough` máx. 30 días renovable, `hiringOrganization`, `TELECOMMUTE`, `applicantLocationRequirements`, `baseSalary` solo verificado).

## Lenguaje prohibido
Ningún texto nuevo o plantilla editorial puede prometer:
- «garantizado» (salvo negación explícita)
- «dinero fácil»
- «contratación segura»

Verificado automáticamente por `tests/test_seo_hygiene.py`.
