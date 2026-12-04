# Fase 2 de /en/: las guías en inglés

Fecha: 3 dic 2026. Estado: completa y desplegada.

## Alcance

Solo las 24 guías de `/guias/`. La Academia queda fuera (fase aparte, sigue
solo en español). El feed general y el RSS por área no se tocaron: siguen
siendo solo en español, como en la Fase 1.

## Datos

- Fuentes en inglés: `data/posts_en/<slug>.md`, mismo slug, fecha,
  `updated`, autor, plataforma, imagen e `image_credit` que el archivo ES.
  Título, descripción (≤160 caracteres), tags e `image_alt` traducidos.
- Reglas de traducción: cifras idénticas a las ES (sin cifras nuevas, sin
  cifras de paga fuera de `roles.json`/`platforms.json`); comas decimales →
  puntos (`4,45%` → `4.45%`); `USD/hora` → `USD/hr`, `h/semana` → `h/week`.
- Enlaces internos de cada guía apuntan a las versiones `/en/` de roles y
  plataformas cuando existen (`/empleos/` → `/en/jobs/`,
  `/plataformas/<id>` → `/en/platforms/<id>`,
  `/guias/<slug>` → `/en/guides/<slug>`, sin barra final). `/academia/` y
  `/mexico/` se conservan (no tienen versión inglesa).
- Validación: `load_posts` con `lang="en"` aplica las mismas reglas que en
  ES (slug == nombre de archivo, descripción ≤160, fechas válidas, imagen
  existente, sin marcadores `<!-- REVISAR: -->`).

## URLs

- Índice: `/en/guides/` (antes enlazaba a `/guias/` en el nav y el pie).
- Detalle: `/en/guides/<slug>.html` (sin barra final, igual que en ES).
- `hreflang` en ambos sentidos en índice y en cada guía; `lang_switch_url`
  cruzado (`/guias/<slug>` ↔ `/en/guides/<slug>`).
- Sitemap: 124 → 149 URLs (índice + 24 guías). Páginas totales: 129 → 154.

## Cambios en build.py

- `POSTS_EN_DIR = data/posts_en`; `load_posts(..., lang="en")` usa
  `format_date_en` para `date_label`.
- `build_post_jsonld(..., lang)` usa `/en/guides/<slug>` como `@id` en EN.
- `render_post_card(..., lang)` enlaza la plataforma a `/en/platforms/` en EN.
- Nuevas plantillas: `src/templates/en/guia.html`,
  `src/templates/en/guias.html`, `src/templates/en/post_card.html`
  (espejos de las ES, con los textos de UI en inglés).
- Sección 6c: índice y detalle de guías EN, espejo de la sección 6.
- Marcadores `(in Spanish)` eliminados en los 4 puntos donde existían:
  1. `platform_trust_html` (guía anti-estafa en la ficha de plataforma EN).
  2. Guías relacionadas en la ficha de rol EN (`render_role_detail`).
  3. Bloque "Full guide" de preparación de prueba en la ficha de rol EN.
  4. Nota del filtro "sin experiencia" en `src/templates/main.js`
     (ahora enlaza a `/en/guides/como-postularse-sin-experiencia`).
- La ficha de rol EN y su bloque de preparación usan `posts_en`
  (antes usaban los posts ES).
- Glosario EN: las guías relacionadas ahora enlazan a `/en/guides/`
  (antes no se enlazaban; el docstring decía "hasta la Fase 2").

## Tests

269 en verde (266 + 3 nuevos):

- `test_en_guias_paridad_con_es_y_sin_marcador_espanol`: paridad de slugs
  ES/EN (24) y ningún `(in Spanish)` en ninguna página ni en `main.js`.
- `test_en_guias_enlaces_internos_son_en`: los cuerpos EN solo enlazan
  a `/en/` (salvo `/academia/` y `/mexico/`).
- `test_en_guias_descripciones_max_160`: meta descriptions EN ≤160.
- Actualizados: conteos de páginas 129 → 154 y sitemap 124 → 149
  (`test_build_v5_radar_completo`, `test_build_genera_404_fuera_del_sitemap`,
  `test_rss_por_area`); `test_build_sin_agregadores_fuera_de_guias`
  excluye también `en/guides/`; los dos tests EN que afirmaban
  `(in Spanish)` ahora afirman su ausencia y el enlace EN.

## Banderas encontradas al traducir (no corregidas: la traducción es fiel al ES)

1. La guía de Mercor (`como-postular-a-mercor-desde-mexico`) y la de
   errores comunes dicen que el rechazo de AI Evaluation Rubric Reviewer
   fue "porque no era el perfil que buscaban"; la Academia v1.1 corrige
   que el motivo NO está documentado (solo "Not selected"). ¿Corregir las
   guías ES (y sus EN) igual?
2. La guía de niveles (`como-subir-de-rol-sencillo-a-rol-de-100-dolares`)
   dice "15 roles abiertos, revisión del 1 dic 2026"; el sitio tiene
   13 roles ahora (cifra desactualizada en ES).
3. La guía de pagos: el cuerpo dice comisión de recepción PayPal
   "4,45% + US$0,30" pero su sección de Fuentes dice "3,95% + comisión
   fija nacional, +0,50% por pago internacional" (inconsistencia en el ES).
4. La descripción EN de la comparativa de plataformas nuevas se acortó a
   126 caracteres para quedar bajo el tope de 160 (la traducción literal
   llegaba justo a 160).

## Corrección de las 4 banderas (3 dic 2026, aprobada por Cassiel)

Commits: `b67588e` (bandera 1), `71996ad` (bandera 2), `3e8ad9a` (bandera 3),
`0f37e0b` (bandera 4). Las 4 en ES y EN.

1. Rechazo Rubrics Reviewer: ya no hay motivo inventado. Ambas guías dicen
   ahora solo que llegó un «Not selected» y que no dijeron por qué (misma
   formulación que la Academia v1.1). `updated: 2026-12-03` en los 4 archivos.
2. Guía de niveles: «13 roles abiertos, revisión del 3 dic 2026» (antes 15,
   1 dic). La mención histórica de la ficha TELUS verificada en la revisión
   del 1 dic 2026 se deja tal cual (es un hecho pasado, no la cifra actual).
3. Guía de pagos: verificada contra la página de comisiones de PayPal México
   (consultada 3 dic 2026): nacionales 3,95% + comisión fija (MX$4,00 en
   pesos); internacionales +0,50% adicional; conversión 3,5%. El cuerpo
   (4,45% + US$0,30 para recibir un pago comercial desde el extranjero) era
   correcto: 3,95% + 0,50% = 4,45% y la fija en USD es US$0,30. Las Fuentes
   ahora explicitan ese desglose para que cuerpo y Fuentes estén de acuerdo.
4. Descripción EN de la comparativa: restablecida la traducción fiel, 160
   caracteres exactos (tope: 160).
