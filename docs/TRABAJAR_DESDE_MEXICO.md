# Páginas programáticas «Trabajar en [Plataforma] desde México»

Auditoría Gemini Top 5 (3 dic 2026). Una página por plataforma activa, en
español y en inglés, generada solo desde los datos — nada inventado, sin
promesas de contratación ni de paga.

## URLs

| Idioma | Patrón | Ejemplo |
|---|---|---|
| ES | `/trabajar-en-<id>-desde-mexico/` | `/trabajar-en-mercor-desde-mexico/` |
| EN | `/en/work-at-<id>-from-mexico/` | `/en/work-at-mercor-from-mexico/` |

22 plataformas × 2 idiomas = **44 páginas**. Total del sitio: 198 páginas,
193 URLs en el sitemap (198 − `404.html` − 4 países sin roles verificados).

## Fuentes de datos (únicas)

- `data/platforms.json`: nombre, `focus`/`focus_en`, `notes`/`notes_en`,
  `pay_range`/`pay_range_en`, `pay_method`/`pay_frequency`/`pay_day`
  (y sus variantes `_en`), `apply_steps`/`apply_steps_en`,
  `referral_url`, `website`, `mexico_eligible`, `eligible_countries`.
- `data/roles.json`: los 13 roles listados (Mercor 7, TELUS Digital AI
  Community 2, micro1 2, Outlier 1, AnyoneAI 1). Las otras 17 plataformas
  no tienen roles listados y sus páginas lo dicen.
- `data/countries/mexico.md`: contexto general de México, enlazado desde
  cada página (no duplicado en ellas).

## Contenido de cada página (en este orden)

1. **Qué es la plataforma**: `focus` + `notes` (ES/EN).
2. **Elegibilidad desde México**: verificada (`mexico_eligible=true`) o
   nota honesta «Elegibilidad desde México no verificada» para
   `dataannotation` y `begun` (`mexico_eligible="unverified"`). Nunca se
   afirma elegibilidad que no está documentada.
3. **Paga**: si hay roles listados, estadísticas computadas con
   `pay_stats_from_roles` (típica = mediana de puntos medios, rango
   min–máx) + `pay_stats_html`; además, el `pay_range` documentado de la
   plataforma, etiquetado como «Paga declarada por la plataforma» (no es
   una estadística). Sin roles: solo el `pay_range` si existe; si tampoco
   hay `pay_range`, estado vacío honesto («Sin paga publicada»).
4. **Pasos para postularse**: `apply_steps_html` si existen; si no, nota
   honesta («proceso no documentado»). TELUS no tiene proceso documentado.
5. **Cómo te pagan**: `pay_terms_html` (medio/frecuencia/día); sin datos,
   «No publicado».
6. **Semáforo**: el badge de cada rol listado (`semaforo_badge_html`,
   verde 4/4, ámbar 3/4, rojo ≤2/4 según `truth_semaphore`). Sin roles,
   nota honesta: el semáforo es por rol, no se inventa uno de plataforma.

Además: sección de confianza reutilizada de la ficha (`platform_trust_html`
+ FAQPage JSON-LD con las mismas preguntas visibles) y BreadcrumbList
JSON-LD con la misma ruta que el breadcrumb visible.

## Solo México (por ahora)

Solo México tiene elegibilidad documentada; los demás países LATAM
(CO/AR/CL/PE) siguen siendo vacíos honestos sin entrar al sitemap. La
estructura está lista para más países: el slug lo genera `trabajar_slug`
por idioma y el bloque de enlaces de la página de país (`trabajar_html`
en `pais.html`) solo se rellena para `MX` hoy; cuando otro país tenga
elegibilidad documentada, ese bloque se generaliza por código de país.

## Enlaces y SEO

- Cada ficha de plataforma (ES + EN) enlaza a su página
  «Trabajar en…» (`plataforma.html`, `en/plataforma.html`).
- `/mexico/` enlaza las 22 páginas en el bloque «Trabajar en cada
  plataforma desde México».
- Cada página «Trabajar en…» enlaza de vuelta a su ficha de plataforma
  y a `/mexico/`.
- `hreflang` ES↔EN (+ `x-default` al ES) en ambas versiones; las 44 URLs
  entran al sitemap.
- Meta description ≤160 caracteres (`build_trabajar_meta_description`,
  mismo patrón de tope que `build_platform_meta_description`); el test
  global `test_build_todas_las_paginas_con_meta_description_corta` lo
  cubre.
- Títulos: «Trabajar en \<Plataforma> desde México — TrabajaIA» /
  «Work at \<Plataforma> from Mexico — TrabajaIA».
- Breadcrumb visible y JSON-LD: ES `Inicio > Trabajar desde México >
  <Plataforma>`; EN `Home > Platforms > <Plataforma>` (no existe página
  `/en/mexico/`, así que la versión EN no inventa esa ruta).

## Implementación

- Plantillas nuevas (se decidió no reutilizar `plataforma.html`: la
  estructura difiere — elegibilidad, paga declarada, pasos y semáforo
  por rol — y mezclar ambas habría complicado los dos usos):
  `src/templates/trabajar.html`, `src/templates/en/trabajar.html`.
- Helpers nuevos en `scripts/build.py` (junto a
  `build_platform_meta_description`): `trabajar_slug`,
  `build_trabajar_meta_description`, `trabajar_page_blocks`
  (elegibilidad, paga declarada y nota del semáforo).
- Generación: sección **4b** (ES, tras las fichas de plataforma) y
  sección **9h** (EN, tras las fichas EN), reutilizando sin duplicar
  `pay_stats_from_roles`, `pay_stats_html`, `apply_steps_html`,
  `pay_terms_html`, `semaforo_badge_html`, `truth_semaphore`,
  `build_breadcrumb_jsonld`, `build_platform_faq_jsonld`,
  `platform_trust_html`, `hreflang_html` y `render_role_card`.
- Tests (`tests/test_build.py`): slugs ES/EN, meta description ≤160 para
  las 22 plataformas × 2 idiomas, bloques de elegibilidad/paga/semáforo
  (incluidos los casos `unverified` y sin `pay_range`), y un test de
  build completo con las 44 páginas, hreflang, enlaces (ficha ↔ trabajar
  ↔ `/mexico/`), badges por rol y estados vacíos honestos. Conteos
  actualizados: 154 → 198 páginas, 149 → 193 URLs de sitemap.
