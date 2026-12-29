# Auditoría v3 — Empleos IA LATAM

Primera auditoría visual + técnica. Fecha: **1 dic 2026, ~12:22 CST**.
Método: revisión visual en vivo en Chrome (Mac, viewport ~1.778–1.870 × 1.080 px),
verificación de los archivos servidos (DoH + `curl --resolve`), comparación del
CSS/JS v2 vs v3 (`git show`), y capturas en PDF (home 9 págs., /empleos/ 8 págs.,
/plataformas/ 6 págs.) guardadas en
`workspace/.hatch-browser/outputs/browser-task:46bc9cc9-c510-58a6-824a-26e78354ef5d/`.

## Resumen

El CSS y el JS **en el servidor son los de la v3** (verificado byte a byte:
`main.css` 20.177 bytes, md5 `787bf296…`, igual en local, en la URL del
despliegue y en el dominio propio; `main.js` 8.350 bytes, también el nuevo).

Lo que se ve roto en el navegador es, con alta probabilidad, **caché viejo**:
el dominio sirve `main.css`/`main.js` con `Cache-Control: public,
max-age=14400` (4 horas). El navegador había cargado la v2 a las ~11:05 y a
las ~12:22 seguía sirviendo esos archivos. La v2 no tiene `.step-icon`,
`.choice-group` ni código del recomendador, y su `.hero-media img` es
`width: 100%` sin tope — exactamente los síntomas observados.

Pendiente de confirmar con un navegador sin caché (URL del despliegue
`https://2f4e70cf.empleos-ia-latam.pages.dev`, que el navegador nunca visitó):
si ahí la v3 se ve bien, el código está bien y el arreglo es cache-busting +
recarga forzada. Si ahí también se ve rota, hay un bug real en el CSS v3.

## Por sección

| Sección | Estado | Detalle |
|---|---|---|
| Header / nav | OK | Barra navy, Inicio / Empleos / Plataformas, legible, sin desborde. |
| Héroe (home) | MAL | Imagen ~1.360×980 px, ocupa todo el primer viewport, recortada a la derecha (la persona se corta), columna blanca vacía ~420 px a la izquierda, título y botones bajo el fold; héroe ~1.900 px de alto en total. |
| Banner "Empieza sin experiencia" | OK | Tarjeta normal, texto legible, botón oscuro, sin desborde. |
| Pasos "Cómo empezar en 4 pasos" | MUY MAL | Una columna; cada paso ~1.400–1.600 px de alto por iconos gigantes (paso 1: círculo ~1.000 px de ancho y >600 px de alto; pasos 2–4: ~550–700 px). Numeración duplicada: "1. 1", "2. 2", "3. 3", "4. 4" (marcador de lista + número en línea). |
| Roles destacados | OK | Grid 2 columnas, tarjetas ~480 px, logos ~35–40 px, paga, etiquetas y "Aplicar" normales. |
| Recomendador "¿Qué rol te conviene?" | MAL / VACÍO | Solo título y párrafo; sin controles, sin botones, sin resultados (~150 px vacíos). El panel queda oculto porque el JS viejo no lo muestra (la v2 no tiene ese código). |
| Categorías (home) | PARCIAL | Los 8 enlaces se ven como texto subrayado corrido, sin chips, con los conteos pegados a las etiquetas y cortes a mitad de frase. |
| Directorio de plataformas (home) | CASI OK | Grid 3 columnas, tarjetas ~340 px, logos ~40 px. Excepción: Rise Data Labs sin logo (solo texto "RD"). |
| FAQ | OK | Una columna, preguntas legibles, sin solapamientos. |
| Newsletter | PARCIAL | Título y texto bien; formulario diminuto (input ~140 px), botón "Avísame" desactivado, nota "Próximamente podrás recibir alertas." Placeholder intencional, no bug de layout (backend en fase 2). |
| Footer | OK | Navy, tres columnas, enlaces legibles. |
| Filtros de /empleos/ | MUY MAL | Todos los grupos solapados en una caja ~1.000×550 px: buscador de ~10 px de ancho, "Limpiar filtros" tapado, Dificultad oculta tras Tipo de trabajo, Tipo de ~950 px solapando a los demás, Paga de ~60 px con texto en 3 líneas. Muchos controles no clicables. Ocurre a ancho completo de escritorio, no es un tema responsive. |
| Tarjetas de roles (/empleos/) | OK | Grid 2 columnas, logos ~35–40 px, sin desborde. Cosmético: algunas tarjetas tienen ~80 px de hueco antes del pie "Aplicar" por igualar alturas. |
| /plataformas/ | CASI OK | Todo normal (3 columnas, logos ~40 px, botones). Solo Rise Data Labs sin logo. |
| Imágenes / red | OK | Ninguna imagen rota; todos los `<img>` cargan (logos verificados en el markup). El héroe carga pero gigante. Rise no tiene `<img>` en el markup: falta el asset, no es un 404 (la URL de su logo reescribe a la home por el fallback de Pages). |

## Diagnóstico (evidencia)

- Las reglas que "faltan" en el render (`.hero-media { max-width: 360px }`,
  `.hero-media img { max-height: 150px }`, `.step-icon { width: 1.45rem }`,
  `.chip`, `.choice-group`, `.filter-toolbar`) **sí existen** en el CSS v3
  y están fuera de media queries (líneas 168, 173, 353, 363, 410, 436), así
  que con el CSS correcto se aplicarían a cualquier ancho.
- En el CSS v2 (`git show 4e133e0`): `.hero-media` existe pero su `img` es
  `width: 100%` sin tope; `.step-icon`: 0 coincidencias; `.choice-group`: 0;
  `recommend-`: 0; `.chip`: 6 (chips de categorías v2, otra estructura).
  El JS v2 (4.101 bytes) no menciona el recomendador; el v3 (8.350 bytes) sí.
- Cabeceras del dominio propio para `main.css`: `Cache-Control: public,
  max-age=14400, must-revalidate`, `ETag` presente, `cf-cache-status:
  REVALIDATED`. 4 horas de caché explican que a las 12:22 el navegador
  siguiera con los archivos v2 cargados a las ~11:05.

## Orden de corrección por secciones (acordado con Cassiel, 1 dic 2026)

Una sección a la vez con Gemini Neon; cada una se despliega y Cassiel la
revisa antes de pasar a la siguiente. Solo se modifica esa sección.

1. **Héroe** + cache-busting de assets (que el arreglo llegue al navegador y
   no vuelva a pasar: URLs versionadas por hash de contenido en `main.css` y
   `main.js`).
2. **Filtros de /empleos/** (barra amontonada).
3. **Pasos** (iconos gigantes + numeración duplicada).
4. **Recomendador** (sección vacía).
5. **Categorías** (chips).
6. **Logo de Rise Data Labs** (sin asset).
7. **Newsletter** (solo cuando haya backend, fase 2).

## Veredicto de la prueba sin caché (1 dic 2026, ~12:27)

Prueba en navegador cloud sin caché (URL del despliegue 2f4e70cf, ventana
1919×998 px): **todo se ve bien**. Héroe compacto (imagen ~1/3 del ancho,
título + botones + stats sin bajar), pasos con iconos ~20 px, recomendador
con las 3 preguntas y botones, filtros de /empleos/ en filas limpias sin
solapamientos, 14 roles, estilos completos. **Conclusión: el código v3 está
bien; lo roto era caché viejo en el navegador de la Mac.**

Actualización del plan: los puntos 2–5 pasan a ser **verificación con caché
fresco** (recarga forzada Cmd+Shift+R en la Mac): si algo sigue mal ahí,
entonces sí se corrige con Gemini Neon por sección. Lo que sí se corrige ya:
el punto 1 (cache-busting, para que cada despliegue llegue con archivos
nuevos y esto no vuelva a pasar) y el punto 6 (logo de Rise, falta el asset).

## Moneda: el potencial mensual se leía como pesos (1 dic 2026, ~12:33)

Hallazgo (Cassiel, con captura desde su celular): las cifras de paga y
potencial mensual se mostraban con "$" sin moneda; en México se leen como
MXN. La cifra era correcta en USD (110 USD/h × 25 h/sem × 4.33 sem/mes =
11,907.5 USD/mes), pero engañosa: en MXN serían ~$234,000/mes (tipo de
cambio ~19.66 al 1 dic 2026, Finnhub/Bloomberg).

Arreglo inmediato (despliegue 92a7c6d9, verificado en vivo): todas las
cifras llevan "USD" — tarjetas de rol ("Hasta $110 USD/hora",
"Hasta $11,908 USD/mes"), stat del héroe, FAQ, chips del recomendador,
rangos de plataforma (19) y notas (Appen $2.75 USD/hora). Verificado: 0
"/hora" o "/mes" sin USD en el sitio generado (34 páginas).

Siguiente (en curso con Gemini Neon, brief en
`docs/BRIEF_GEMINI_MONEDA_LOCAL.md`): conversión a moneda local por país —
detección por zona horaria/idioma del navegador, tasas diarias en
`data/rates.json` actualizadas por el sync, muestra local + USD, y sin JS
sigue en USD.

## SECCIÓN 2: barra de filtros de /empleos/ — resuelta, era caché (1 dic 2026, ~14:02)

Verificación visual en el navegador de la Mac de Cassiel (hard refresh
Cmd+Shift+R, solo lectura): la barra de filtros se ve bien — botones tipo
píldora con estilo, separados y legibles (Plataforma, Dificultad, Tipo de
trabajo, Paga + búsqueda + "Limpiar filtros"); nada amontonado, sin
desbordes; las tarjetas de roles se ven normales (14 de 14 roles, paga en
USD y MXN). Conclusión: lo que Cassiel reportó como "amontonado" era la
caché vieja (CSS v2 sobre HTML v3); el cache-busting por hash ya lo
resolvió. No hizo falta ninguna corrección con Gemini. Quedan las demás
secciones por revisar una por una con Cassiel.

## Auditoría técnica (barrido de enlaces) — sin hallazgos (1 dic 2026, ~14:08)

Barrido por curl del sitio en vivo: sitemap con 34 URLs, **las 34
devuelven 200**; robots.txt correcto (Allow: / + Sitemap); home con
og:image (1200×630) y JSON-LD presentes (3 etiquetas og:image + 6 bloques
JobPosting de los roles destacados — el HTML del dominio ya sirve las
etiquetas nuevas, la caché del edge se actualizó); assets clave en 200
(og-image.jpg, main.css, main.js, favicon.svg, hero.webp). Sin enlaces
rotos ni hallazgos. Próxima revisión: monitoreo 19:00.

## 1 dic 2026 ~14:40 — Fase A: tests + CI, y un bug real en parse_pay

- **Tests (51, todos en verde):** `tests/` con pytest cubre `build.py`
  (parseo de paga, mensual, validación de datos reales), `ingest.py`
  (validación de entrada, fusión, cierre/reapertura) y
  `sync_vacancies.py` (reglas HARD_SKIP, pisos de paga, decisión de
  publicar). `build.py --check` pasa: 14 roles abiertos, 24 plataformas
  activas, 34 páginas.
- **CI:** `.github/workflows/ci.yml` — en cada push corre pytest +
  `build.py --check`. **Pendiente de subir: GitHub rechazó el push del
  workflow (al token le falta el scope `workflow`); el archivo queda en
  local hasta que se resuelva.**
- **Bug encontrado y corregido (sync_vacancies.py, `parse_pay`):** los
  rangos de paga con un solo signo de dólar ("$85-110/hr", la forma
  real de los datos en seen_vacancies.json) se recortaban al mínimo
  ("$85/hora") y el rango entero terminaba en `pay_note`. Ahora el
  rango se conserva ("$85–$110/hora") y la nota queda limpia. Los roles
  ya publicados no se vieron afectados (venían de la ingesta manual con
  el rango completo).
- **Limitación conocida (no corregida, para la siguiente ronda de
  calidad):** una entrada como "not published (est. $12-25/hr)" se
  trata como paga publicada porque el estimado contiene cifras con $.
  El sync debería exigir que la paga sea el contenido principal del
  texto, no un estimado entre paréntesis.

## 1 dic 2026 ~14:45 — Fase A: validación JSON Schema

- **Esquemas:** `data/schemas/roles.schema.json` y
  `data/schemas/platforms.schema.json` (contrato formal de los datos:
  campos requeridos, enums de dificultad/estado, URLs https, fechas
  AAAA-MM-DD, `additionalProperties: false`).
- **`build.py --check` ahora aplica los esquemas** además de los
  validadores propios. Si el paquete `jsonschema` no está instalado, el
  build lo omite con advertencia y sigue siendo solo-stdlib.
- **Tests:** 3 nuevos (54 en total, todos en verde); los datos reales
  pasan el esquema. CI local actualizado para instalar jsonschema
  (el workflow sigue pendiente de subir a GitHub por el scope).
- De la Fase A solo quedan los logs estructurados (JSON) del sync.

## 1 dic 2026 ~14:50 — Fase A completa: logs estructurados del sync

- **Logs JSON:** cada sync escribe `sync-log-AAAA-MM-DD.json` junto al
  `.md` (formato del .md sin cambios). El JSON lleva fecha, tasas,
  revisados, nuevos, deploy, commit y las decisiones estructuradas
  (ADD/SKIP con plataforma, título, motivo e id del rol).
- **Uso:** consultable con jq/Python, p. ej. filtrar los SKIP por
  "no publicable" para auditar que el Rubric Reviewer rechazado nunca
  se publica. 3 tests nuevos (57 en total, todos en verde); dry-run
  del sync verificado (sin roles nuevos ni tasas nuevas, no escribe
  nada). Con esto la Fase A queda completa (tests + CI + jsonschema +
  logs); la Fase B (Postgres/DuckDB, dbt, Prefect) sigue en el plan
  para enero-febrero.

## 1 dic 2026 ~14:55 — Resuelto: estimados no se publican como paga

- La limitación anotada a las ~14:40 queda corregida: `parse_pay`
  ahora trata cualquier paga con "not published" como no publicada,
  aunque traiga un estimado con $ entre paréntesis. El estimado se
  conserva como contexto en `pay_note` ("No publicada.
  (est. $12-25/hr)"), no como paga. La única entrada afectada era
  Turing | Audio/Voice/Annotation Trainer, que además ya se saltaba
  por su status ("reviewed"), así que no cambia nada en vivo.
- 2 tests nuevos (59 en total, todos en verde); dry-run del sync y
  `build --check` verificados.

## 1 dic 2026 ~14:50 — Blog adelantado a diciembre (petición de Cassiel)

- **Infraestructura `/guias/` construida:** posts en
  `data/posts/*.md` (frontmatter + Markdown), `build.py` los convierte
  a HTML (paquete `markdown`, extensión de tablas — única dependencia
  no-stdlib del generador, justificada en `docs/ARCHITECTURE.md` §12),
  genera `/guias/` + `/guias/<slug>` con JSON-LD `BlogPosting`, los suma
  al sitemap y agrega "Guías" al nav. 13 tests nuevos (72 en total,
  todos en verde); build genera 38 páginas (34 + 4 del blog).
- **3 posts listos (sin publicar, pendientes de su aprobación):**
  Mercor, comparativa de pagas (tabla de 24 plataformas verificada
  cifra por cifra contra `platforms.json`; elegibilidad sin confirmar
  marcada), micro1/Zara (duración 20–40 min, idioma español a
  petición, retakes sin política clara — se dice así —, respuesta
  hasta 30 días; verificado por búsqueda).
- **Candado de calidad:** un post con `<!-- REVISAR: -->` hace fallar
  el build; los 4 puntos que aparecieron se resolvieron antes de
  seguir (investigación + verificación de las 24 cifras de la tabla).
- **Cadencia:** objetivo 3 posts/semana (4 solo con el flujo aceitado);
  si una semana no da para 3 buenos, se publican 2. El cuello de
  botella es la revisión de Cassiel (texto exacto antes de publicar).
- Docs actualizados: ARCHITECTURE (§12), DATA_SCHEMA (formato de
  posts), RUNBOOK (dependencia `markdown`), PLAN (blog en Mes 1),
  BLOG_BORRADORES (índice de posts listos + esquema 4–5).

## 1 dic 2026 — Publicación del blog (5 guías, 40 páginas)

- **Despliegue `0a43ed64`** (commit `fbb2eed`): el blog sale en vivo con
  5 posts (Mercor, comparativa de pagas, micro1/Zara, qué es el
  entrenamiento de IA, errores comunes) + índice `/guias/`. El sitio
  pasa de 34 a 40 páginas; sitemap con 40 entradas.
- **Fechas:** los 5 posts llevan fecha 2026-12-01 (día real de
  publicación); las fechas escalonadas previstas (2, 4 y 5 dic) se
  corrigieron para no publicar con fecha futura.
- **Post 6 (Alignerr) NO publicado:** Cassiel aprobó el texto de los
  5 primeros pero no ha revisado el 6º, así que quedó como borrador
  con `draft: true`. Nuevo soporte de borradores en el build
  (`load_posts` devuelve también el conteo; `--check` muestra
  "5 guías (1 borrador)"; los borradores se excluyen sin validarse).
  78 tests en verde, incluido un test nuevo del mecanismo de borradores.
- **Lección (build):** no encadenar commits a `pytest ... | tail -1`:
  `tail` devuelve 0 aunque pytest falle y el commit entra con tests
  rotos (pasó al publicar el post 6: 2 tests fallaron y el commit
  `d1d3983` entró igual; corregido con `0194f1d`). Registrado en
  `~/AGENTS.md`.
- **Caché del dominio:** tras el despliegue, `trabajaia.com/guias/`
  devolvía 200 pero con el contenido viejo (0 tarjetas, sitemap con
  34 entradas) mientras la URL de despliegue ya servía el blog
  correcto — el conocido retraso de caché de borde (hasta ~4 h).
  Revisión visual pedida sobre la URL de despliegue; reenvío del
  sitemap en Search Console pendiente de que el dominio sirva las
  40 entradas.

- **Revisión visual del blog (1 dic 2026, ~14:58, URL de despliegue
  `0a43ed64`):** índice `/guias/` con exactamente 5 tarjetas, todas
  con su imagen cargada, título, fecha "1 de diciembre de 2026",
  descripción y tags; ningún post de Alignerr (solo se menciona el
  nombre dentro de la descripción de la comparativa). Post de Mercor
  completo: figura con la foto y el pie exacto "Foto: SHVETS
  production / Pexels", tabla de pagas con 7 filas legible, secciones
  completas y "Más guías" con 3 tarjetas. Sin problemas de diseño
  (sin texto cortado, imágenes rotas, desbordes ni tarjetas
  amontonadas). Nota cosmética: la rejilla de 2 columnas deja la 5ª
  tarjeta sola en su fila — normal con número impar, no es defecto.

- **Sitemap reenviado (1 dic 2026, ~14:58):** el sitemap en vivo ya
  muestra las 40 entradas (la caché del dominio se actualizó: antes
  del reenvío mi curl veía 34). Reenviado en Search Console
  (propiedad trabajaia.com): estado "Correcto", enviado 1 dic 2026.
  Las "34 páginas descubiertas" que muestra la tabla son de la
  lectura anterior de Google; el conteo debe subir a 40 en su próxima
  lectura.

## 2026-12-01 — Publicación del post 6 (Alignerr)

- Cassiel revisó los posts 6 y 7 y los aprobó tal cual ("me parecen
  perfectos") a las 15:04. Decisión de cadencia: publicar el 6 hoy
  y el 7 mañana (2 dic) para no concentrar 7 posts en un solo día y
  mantener contenido fresco durante la semana.
- Post 6 publicado: "Cómo es la entrevista de Alignerr (y cómo
  prepararte)", fecha 2026-12-01, draft eliminado. Tests: 3 tests de
  test_blog.py actualizados para esperar 6 guías (1 borrador);
  suite 78/78 en verde. Build --check: 6 guías (1 borrador),
  41 páginas. Despliegue 68b791c6, post verificado 200 en la URL
  de despliegue; sitemap con 7 entradas de /guias/ (índice + 6 posts).
- Post 7 ("Cómo armar tu perfil para que te seleccionen") queda
  programado para el 2 dic ~10:00 mediante cron runonce
  (publica-post-7-blog): quita draft, fecha 2026-12-02, tests,
  build, deploy y verificación.
- Sitemap NO reenviado todavía en Search Console: se reenvía tras
  publicar el post 7 (2 dic), con 42 páginas.

## 2026-12-01 (tarde) — P0 mejora continua: FAQPage + indexación manual

- JSON-LD FAQPage en home: build.py genera el bloque con las mismas 5
  preguntas visibles (la respuesta de paga es dinámica, igual que en la
  plantilla). 3 tests nuevos en test_build.py; suite 91/91 en verde.
  Despliegue d1d07ea6, verificado en vivo: 1 bloque FAQPage, 5 preguntas.
  Commit 91051c6.
- Indexación manual en Search Console: pedida para home, /empleos/,
  /plataformas/ y /guias/ (las 4 estaban "URL is not on Google",
  descubiertas sin indexar; la prueba en vivo pasó y Search Console
  confirmó "Se ha solicitado la indexación" en cada una).
- Cambio de dirección COMPLETO: propiedad de dominio cassielrom.com
  agregada y verificada por DNS (registro TXT en la raíz de la zona,
  NO borrar) y cambio de dirección configurado desde la propiedad
  https://empleos.cassielrom.com/ hacia trabajaia.com (inicio 1 dic
  2026, validación 301 + verificación de ambos sitios OK). El intento
  desde la propiedad de dominio falló porque cassielrom.com raíz no
  tiene DNS (solo existe el subdominio empleos) y el traslado es solo
  del subdominio, no de todo el dominio.
- Documentos del primer consolidado de mejora continua guardados en el
  repo (commit 2d4789b): MEJORA_CONTINUA_2026-12-01.md, PROPUESTA_SEO,
  PROPUESTA_SECCIONES, PLAN_DIFUSION_SEMANA.
- Discrepancia detectada por el coordinador (sin corregir aún):
  platforms.json dice Mercor "$40–150/hora" pero ningún rol del sitio
  pasa de $120/hora — no citar $150 en contenido hasta verificarlo.
- Post 8 publicado 1 dic 2026 (despliegue `92ad0095`, 42 páginas, 7 guías
  publicadas + 1 borrador): "Cuánto tarda cada plataforma en responder
  (y qué hacer mientras)" (aprobado por Cassiel el mismo día). Verificado
  en vivo: 200, título correcto, sitemap con 8 entradas /guias/.
  Sitemap reenviado en Search Console 1 dic 16:10–16:12 (se quitó y se
  volvió a enviar, estado "Correcto"; 40 páginas descubiertas en la
  última lectura, se actualizará a 42 cuando Google lo relea).

- Discrepancia Mercor resuelta 1 dic 2026 (verificado, no era error):
  platforms.json dice "$40–150/hora" y los 7 roles de Mercor del sitio
  llegan solo a $120/hora. Mercor sí publica roles de hasta $150/hora
  (Open Source Maintainer $150/h, Investment Banking Experts $150/h,
  Senior SWE $120–180/h; mediana $90, 80% central $40–150 — fuentes:
  howtoaijobs.com, refolk.ai, aitrainerboard.com, aitrainingpay.com,
  consultadas 1 dic 2026). Esos roles de $150 son de especialista y no
  están en el subconjunto elegible desde México del sitio. Regla
  documentada en DATA_SCHEMA.md: `pay_range` es el rango típico
  publicado por la plataforma, no el min/máx de los roles del sitio.
- Post 9 publicado 1 dic 2026 (despliegue 3f09c1b4): "Cómo saber si una
  plataforma de entrenamiento de IA es confiable (y cómo detectar
  estafas)" (slug como-saber-si-una-plataforma-de-ia-es-confiable).
  Aprobado por Cassiel 1 dic 16:21. Imagen: mano con candado de latón,
  Nathan Thomas / Pexels (foto 36740854, 1125x750, verificada
  visualmente). Tests 91/91, build 43 páginas, 8 guías / 1 borrador
  (post 7 sigue en borrador; se publica 2 dic por cron). Sitemap: 9
  entradas /guias/. Cron publica-post-7-blog corregido el mismo día
  (8 guías/1 borrador, 43 páginas, sitemap 9).
- Referido de Alignerr CARGADO 1 dic 2026, 17:39 (despliegue 3772b718,
  commit de40c67; tests 91/91, build 43 páginas). Cassiel calificó
  "Qualified" en Spanish Workspace Evaluator el mismo día (entrevista
  con Zara hecha por él; onboarding completo + Stripe listo) y eso
  desbloqueó /referrals. Alignerr no expone link general como texto:
  solo botones "Copy link" por vacante. El link cargado es el de
  Senior Software Engineer — AI Evaluation & Benchmarks ($80–100/h):
  app.alignerr.com/signin?referral-code=fd383f23-61a0-4ecd-941b-
  db3864bce3d6&program=b7f918c0-4ef7-11f1-9dec-3d76718b1a77&
  referralJobId=952ca34f-ddf2-4cbf-8ac2-bdc3750f628c. Obtenido leyendo
  el portapapeles de su Mac con control directo (la Mac estaba
  bloqueada; Cassiel la desbloqueó y se reintentó; el pegado en la
  barra de direcciones reveló el link y se verificó que carga la
  página real de registro). Verificado en vivo: el botón "Aplicar" de
  /plataformas/alignerr apunta al link (2 ocurrencias). Discrepancia
  de términos: la página en vivo muestra "Project referrals"
  CC-Agentic-Coding-Taiga "20% of earnings · up to $300 per
  referral", distinto de los $150 fijos de las fuentes secundarias;
  la página en vivo manda. Segundo link por vacante (Senior SWE —
  Agentic Coding) sin cargar.

## 2026-12-01 (tarde, ~19:00) — Monitoreo de la tarde: sitio en vivo OK, 3 roles nuevos en vivo, hallazgo: soft 404

- En vivo verificado (DoH + `curl --resolve`, IPs Cloudflare
  104.21.56.5 / 172.67.175.31): home 200, /empleos/ 200,
  /plataformas/ 200, /plataformas/telus/ 308 → /plataformas/telus 200,
  /categorias/evaluacion-en-espanol 200 (título correcto). Sitemap en
  vivo idéntico al local (43 URLs) y las 43 devuelven 200. robots.txt
  correcto (Allow: / + Sitemap). Assets sin rotos: main.css, main.js,
  hero.webp, og-image.jpg, favicon.svg y logos de Mercor, TELUS, RWS y
  Outlier, todos 200.
- Sync de hoy (sync-log-2026-12-01.md, commit 7c8b6e1): 3 roles nuevos
  agregados y verificados en vivo en home, /empleos/ y
  /plataformas/telus — TELUS Digital AI Community Quality Assurance
  Rater $9–10/h, RWS TrainAI Search Engine Evaluator $6/h, Outlier
  Android AI Evaluator $8–10/h. Ninguna plataforma del sync marcada
  como "no está en platforms.json": TELUS, RWS y Outlier ya estaban en
  platforms.json (24 plataformas). Nada que agregar.
- Enlaces "Aplicar" de los 14 roles: 11 devuelven 200 por curl. Mercor
  (Rubrics Generalist y Rubrics Tech) y TELUS devuelven 403 por
  anti-bot, verificados vivos por fetch de navegador (Mercor Rubrics
  Generalist $85–110/h, publicado 28 nov 2026; TELUS QA Rater $9/h,
  exige residencia en México 5 años). aitraining.jobs (AnyoneAI)
  devuelve 429 por rate limit, no roto. Sin enlaces rotos ni roles
  desactualizados detectados en este barrido.
- **HALLAZGO (nuevo, SEO): soft 404 — cualquier URL inexistente
  devuelve 200 con el contenido de la home** (misma canónica
  `https://trabajaia.com/`). Verificado en /no-existe-xyz/,
  /categorias/linguistica/, /blog/ y /glosario/. No existe `404.html`
  en el repo ni `_redirects`. Impacto: URLs basura indexables y
  presupuesto de rastreo gastado, justo cuando se hizo el cambio de
  dirección y se pidió indexación en Search Console. Arreglo: publicar
  un `404.html` (Cloudflare Pages lo sirve con estado 404) con enlaces
  a home, /empleos/ y /plataformas/. Avisado a Cassiel 1 dic ~19:00.
- Nota: /glosario/ no existe en producción por diseño (revertido a la
  rama draft/glosario en f7e21e0); ninguna página en vivo enlaza a él,
  así que no hay enlace roto. Al publicarlo, verificar que entre al
  sitemap (hoy no está, correcto mientras la página no exista).
- Pendiente conocido que persiste: Rise Data Labs sigue sin logo
  (iniciales como fallback) — ya registrado en la auditoría v3.

## 2026-12-02 (mañana, ~09:30) — Monitoreo de la mañana: sitio en vivo OK, sin roles nuevos

- En vivo verificado (DoH + `curl --resolve`, IPs Cloudflare
  104.21.56.5 / 172.67.175.31): home 200, /empleos/ 200,
  /plataformas/ 200, /plataformas/mercor 200 (título correcto),
  /categorias/evaluacion-en-espanol 200 (título correcto).
  Sitemap en vivo idéntico al local (55 URLs, subió de 43: +19
  guías y +1 plataforma, Begun) y las 55 devuelven 200.
  robots.txt 200. Assets sin rotos: main.css, main.js, hero.webp,
  og-image.jpg, favicon.svg y logos de Mercor, TELUS, AnyoneAI,
  Lilt, micro1 y Outlier, todos 200.
- Sync de hoy (sync-log-2026-12-02.md): 88 roles revisados, 0
  nuevos para el sitio; sin ingest, build ni deploy. Ninguna
  plataforma del sync marcada como "no está en platforms.json".
  La revisión diaria (run-log-2026-12-02.md, 09:07) tampoco alertó
  roles nuevos que califiquen (Rise Data Labs matemáticas/ciencia
  exigen especialidad; resto excluido o bajo el piso). Nada que
  agregar.
- Enlaces "Aplicar" de los 3 roles más recientes (spot check):
  RWS Lever 200, Outlier (espejo aitrainer.work) 200, TELUS
  403 por anti-bot (mismo comportamiento que ayer, verificado vivo
  por navegador entonces; no roto). Sin enlaces rotos ni roles
  desactualizados detectados en este barrido.
- **Persiste el soft 404 (ya avisado a Cassiel 1 dic ~19:00, sin
  re-avisar):** /no-existe-xyz/ sigue devolviendo 200 con el
  título y la canónica de la home. No existe `404.html` en el repo
  ni `_redirects`. /blog/ también devuelve home (no es sección:
  `site/blog/` solo guarda las imágenes de las guías; ninguna
  página en vivo enlaza a /blog/ ni a /glosario/, así que no hay
  enlace roto por ese lado).
- Pendiente conocido que persiste: Rise Data Labs sigue sin logo
  (iniciales como fallback) — ya registrado en la auditoría v3.
  Sin mensaje a Cassiel: nada nuevo que valga avisar.

## 2026-12-02 (~10:00) — Publicación del post 7: "Cómo armar tu perfil para que te seleccionen"

- Post 7 publicado (aprobado por Cassiel el 1 dic 2026): se eliminó
  `draft: true` de data/posts/como-armar-tu-perfil-para-que-te-seleccionen.md;
  fecha 2026-12-02 sin tocar. Ahora 20 guías publicadas, 0 borradores.
- Tests actualizados (test_blog.py: 20 slugs, sin aserciones de borrador;
  test_build.py: 56 páginas). Suite 106/106 en verde (pytest reinstalado:
  la VM había sido reemplazada y pytest no existía).
- Build --check: 20 guías, 56 páginas. Build: sitio generado en
  site/ (56 páginas, 15 roles abiertos, 24 plataformas activas).
- Deploy 837f9c8c-d7f5-4d8c-a0a6-bd06425f75ae
  (https://837f9c8c.empleos-ia-latam.pages.dev). Nota DOMAIN ATTACH 400
  esperada (dominio ya agregado).
- Verificación en vivo: post 7 devuelve 200 en la URL de despliegue y en
  https://trabajaia.com/guias/como-armar-tu-perfil-para-que-te-seleccionen;
  sitemap con 21 entradas /guias/ (índice + 20 posts).
- Search Console: NO se pudo reenviar el sitemap
  https://trabajaia.com/sitemap.xml. El inicio de sesión en Google con
  jcasielromanmartinez@gmail.com no se completó: el servicio de
  credenciales perdió la conexión 6 veces en el paso de contraseña
  (sin evidencia de contraseña introducida ni rechazada). La pestaña
  quedó en la página de contraseña de Google. Pendiente: reintentarlo
  cuando el servicio esté disponible, o que Cassiel lo haga él mismo
  en el navegador.

## 2026-12-02 (~13:20) — P0-2: ningún botón "Aplicar" a agregadores competidores

Regla durable (Cassiel, 2 dic 2026): ningún botón de "Aplicar" en
TrabajaIA puede enlazar a agregadores competidores — siempre a la
página de aplicación propia de la plataforma, con nuestro link de
referido donde exista. Nunca regalar tráfico.

- `scripts/build.py`: `role_apply_url` ignora la URL de origen del
  rol si es de un agregador (`COMPETITOR_AGGREGATORS`: aitrainer.work,
  aitrainerhq.com, aitrainer.jobs, aitraining.jobs, remotive.com,
  talent.com, humanswanted.io, robottraining.jobs) y cae a la página
  propia de la plataforma. `build_job_posting_jsonld` usa la misma URL
  del botón (antes usaba `role["url"]` cruda). Nuevo helper
  `platform_target_url` para los botones "Postularme" de tarjetas y
  páginas de plataforma. `role["url"]` se conserva en data/ como
  procedencia (el sync diario deduplica por esa URL) pero nunca se
  expone. Test nuevo `test_build_sin_agregadores_fuera_de_guias`:
  ningún html fuera de /guias/ contiene dominio agregador.
- URLs de salida cambiadas (botón + JSON-LD; la URL de origen en
  data/roles.json no se tocó):
  - Global AI Expert & Evaluator (TELUS): aitrainer.work → https://jobs.telusdigital.com
  - Android AI Evaluator - Spanish (Outlier): aitrainer.work → https://outlier.ai
  - AI Training Contributor – Spanish (Lilt): aitrainerhq.com → https://lilt.com
  - Spanish Language Evaluator (Rise Data Labs): humanswanted.io → https://experts.risedatalabs.com/jobs
  - Spanish Bilingual Expert (micro1), Mexican Spanish Linguistic Expert, Market Research Expert, Data Analysis Expert, Generalist for Queries Testing Vision, Spanish Linguistic Expert (Mercor): el botón ya usaba el referido de la plataforma; el JSON-LD usaba la URL del agregador (aitrainerhq.com / remotive.com / talent.com) y ahora usa el referido.
  - Financial Analysis & Accounting Expert (AnyoneAI): el botón ya usaba el referido; el JSON-LD usaba aitraining.jobs y ahora usa el referido.
- `data/platforms.json`: Rise Data Labs con sitio propio — website
  https://risedatalabs.com, apply_url
  https://experts.risedatalabs.com/jobs (verificado por búsqueda:
  son los sitios oficiales de Rise Tech Inc.; antes ambos campos
  apuntaban a humanswanted.io).
- Guía TELUS: "Postula al rol en el listado (aitrainer.work)" →
  "Postula al rol en la bolsa de empleo de TELUS
  (jobs.telusdigital.com)".
- Quedan como citas de fuentes (no son botones de aplicar): 2 guías
  citan aitraining.jobs / aitrainer.jobs como fuente de datos
  (Surge AI, RemoExperts). No se tocan: no hay fuente propia que las
  sustituya y no regalan tráfico de aplicación.
- Commits: 545df83 (datos Rise), debf090 (guardia en build + tests),
  2689778 (guía TELUS). Suite 118/118 en verde.

## 2026-12-02 — Calculadora de sueldo fusionada a master (rama draft/calculadora)

- Página `/calculadora/` (rama draft/calculadora, 1 dic): deslizadores
  (USD/hora 6–150, horas/semana 5–40, moneda autodetectada de las 18 de
  `rates.json`), mensual estimado (tope × horas × 4,33) en USD +
  equivalente local, tablas de roles y de plataformas generadas en el
  build. Aviso visible: "Estimado, no garantizado".
- Nuevo `parse_pay_range()` en build.py + validación: el build falla si
  una paga con `/hora` no es parseable. 13 tests nuevos en la rama.
- Al fusionar (2 dic): CSS adaptado de las variables v4 (--navy-*, --white)
  a las variables v5 "El Radar" (--ink, --surface, --line, --lime, --coral);
  la calculadora entra en la navegación principal.

## 2026-12-02 — Monitoreo de la tarde (~19:00 CST)

- Sitio en vivo, sin errores (DoH + `curl --resolve` a 172.67.175.31):
  home, /empleos/, /plataformas/, /plataformas/mercor,
  /categorias/evaluacion-en-espanol, /en/, /calculadora/, /novedades/,
  /sitemap.xml, /robots.txt y /feed.xml en 200. Assets en 200:
  main.css, main.js, favicon.svg, logos (mercor, anyoneai, telus) y el
  script de email-decode de Cloudflare. Contenido actual: tasas con fecha
  2026-12-02 y 5 novedades fechadas 2026-12-02. Las URLs con `/` final
  devuelven 308 a la versión sin slash (canónica); sin slash, 200 directo.
- Roles: 12 en `data/roles.json`, todos con status `open`, y 12 tarjetas
  en /empleos/. Sin roles desactualizados según el sync de hoy.
- Sync diario de hoy (sync-log-2026-12-02): 88 roles revisados, 0 nuevos
  para el sitio, sin ingest, build ni deploy. Ninguna plataforma marcada
  como ausente de `platforms.json`; nada que agregar.
- Muestreo de enlaces de salida por curl: AnyoneAI 200, Outlier 200;
  Mercor 403 y TELUS 403 (bot-protection, comportamiento conocido, no
  rotos); AfterQuery 429 (rate limit transitorio desde la VM); referido
  general de micro1 404 (artefacto de SPA, conocido).
- Re-verificación en navegador (pendiente de la auditoría de referidos de
  hoy, ya resuelta): el referido general de micro1 SÍ carga —
  «Jesus invited you to apply for these roles», 24 vacantes visibles, sin
  error ni 404. jobs.telusdigital.com SÍ carga — «Careers at TELUS» con
  buscador y categorías — tras superar el Turnstile de Cloudflare; en el
  primer entorno el reto falló 3 veces y solo se superó al cambiar de
  entorno. Para un visitante real no es un bloqueo, pero el reto es
  agresivo: el botón de TELUS depende de que el usuario lo pase.
- SEO sin huecos nuevos detectados: home con meta description, canonical,
  og:image, 7 bloques JSON-LD; sitemap y feed en 200.
- Sin errores, sin roles ni plataformas nuevos que agregar, sin mejora
  concreta que valga avisar: no se mandó mensaje a Cassiel (regla de
  silencio del monitoreo).

## 2026-12-03 — Monitoreo de la mañana (~09:30 CST)

- Sitio en vivo, sin errores (DoH + `curl --resolve` a 104.21.56.5):
  home, /empleos/, /plataformas/, /plataformas/mercor (308 a la
  canónica sin slash, 200), /categorias/entrenamiento-de-ia, /en/,
  /novedades/, /sitemap.xml, /robots.txt y /feed.xml en 200. Assets en
  200: main.css, main.js, favicon.svg, logos (mercor, anyoneai, micro1,
  outlier, telus). Contenido actual: tasas con fecha 2026-12-03 y 1
  novedad fechada 2026-12-03.
- Roles: 12 en `data/roles.json`, todos con status `open`, y 12 tarjetas
  en /empleos/. Sitemap: 113 URLs.
- Sync diario de hoy (sync-log-2026-12-03): 97 roles revisados, 0 nuevos
  para el sitio; solo actualizó tasas de cambio (deploy OK).
- Plataformas marcadas "no está en platforms.json": RWS TrainAI, Lilt,
  Rise Data Labs — ya excluidas por la regla durable (sin programa de
  referidos; eliminadas 2 dic). Nada que agregar.
- Sovrano (nueva, del sync): evaluada y NO recomendada por ahora. Sus
  roles de experto y waitlists son solo EE. UU./Canadá/RU/Australia/
  Irlanda/UE/Turquía; México no aparece como elegible. Sí tiene programa
  de referidos (otros agregadores cobran comisión por ella), 36 roles
  abiertos, $40–$125 USD/hora en experto, pero la elegibilidad México
  del rol Spanish Speech Data Specialist no está verificada y la
  plataforma es de 2026 con historial de pago corto. Queda como
  candidata a verificar, no se agrega.
- HALLAZGO — rol que el sync no revisó: micro1 "Spanish Audio Recording
  Expert (Mexico)", $10–$20 USD/hora, remoto, publicado 2026-08-04 y
  todavía listado hoy (verificado en jobs.micro1.ai, rastreado
  2026-12-03 09:29 UTC). Grabar audio en español mexicano + transcribir
  + anotar; pide experiencia en grabación/transcripción. micro1 ya está
  en el sitio con referido funcionando. Candidato a agregar; se avisa a
  Cassiel (publicado hace 4 meses, tipo grabación de voz — requiere su
  decisión).
- Muestreo de enlaces de salida por curl: AnyoneAI 200, Outlier 200,
  micro1 (post con referralCode) 200. Mercor/TELUS 403 conocidos
  (bot-protection, no rotos).
- Mejora menor: 11 de 12 roles tienen `last_verified` entre 25–30 nov
  (solo 1 en 1 dic); el sync los revisa a diario pero no actualiza la
  fecha, así que el "Verificado hace X días" envejece. Idea: que el sync
  actualice `last_verified` cuando confirma que el rol sigue listado.
- Sin errores. Se avisa a Cassiel solo por el rol candidato de micro1.

## 3 dic 2026 ~17:00 — Academia TrabajaIA v1 (T-ACAD, plan de competencia)
- Sección nueva /academia/ (solo español, /en/ Fase 2 pendiente): índice + 6 módulos
  (leer una rúbrica, pasar un assessment, golden response, Python para evaluar
  código, revisión de código, errores comunes al postularse). Cada módulo con
  dificultad, tiempo estimado, fecha de actualización y enlaces al catálogo.
- Reglas: ninguna cifra de paga fuera de roles.json/platforms.json (test
  test_academia_cifras_de_paga_salen_del_catalogo); sin reviews inventadas;
  módulo 6 reutiliza y enlaza las guías existentes en vez de duplicarlas.
- Enlaces: menú hamburguesa (tras Guías), pie (ES/EN) y sección en la home.
  Sin certificado en v1 (eso es v2).
- Commits 076ed79 (datos) + 70ae81c (sitio) + 20087b2 (tests); 234 tests en
  verde; 128 páginas, sitemap 123 URLs, feed 15 (sin cambios). Deploy
  7fae949d, verificado en vivo (home 200, /academia/ 200, módulos 200,
  sitemap con 7 URLs /academia/, gangaka.com intacto).

## 3 dic 2026 ~17:00 — Academia v1.1: voz de insider (pedido de Cassiel 16:44)
- Los 6 módulos reescritos con voz de consejos de alguien que ya estuvo
  adentro: qué estudiar, qué sí puedes y qué no, errores reales de su
  propia búsqueda. Todo rastreable a MEMORY.md (su recorrido), al plan de
  competencia y a las FAQ oficiales de las plataformas.
- Hechos usados (documentados): entrevista con Zara en Alignerr el 1 dic,
  calificado el mismo día, Stripe listo; rechazo "Not selected" en el rol
  AI Evaluation Rubric Reviewer de Mercor (sin motivo declarado); Terac
  atorado en verificación por SMS y login solo por LinkedIn; OneForma y
  Appen bloqueados por dirección de calle; Aligned Labs con INE rechazada
  y cuenta bloqueada; Lionbridge sin enviar por el hCaptcha; Begun en 4/5
  pasos con la llamada de perfil pendiente; DataForce enviado el 29 nov.
- Aviso explícito en el índice y en el módulo 6: no hay certificado, no
  hay garantía de contratación ni de paga — la Academia prepara, no
  certifica ni coloca. Fijado por el test
  test_academia_sin_certificado_ni_garantias. Sin cifras de paga nuevas:
  todas siguen saliendo del catálogo (test existente en verde).
- Commits 025b20e (datos) + addfdc4 (sitio) + 916ddf6 (tests); 235 tests
  en verde; 128 páginas, sitemap 123 URLs (sin cambios de conteo).

## 3 dic 2026 ~17:00 — Estadísticas de paga en áreas y plataformas (T-PAYSTATS, plan de competencia)
- En cada página de área (/categorias/<área>/) y en cada ficha de plataforma
  (ES y EN): paga típica (mediana de los puntos medios de cada rol), rango
  publicado y nº de tarifas, calculados solo desde el `pay` publicado de
  los roles listados en esa página. Etiqueta de origen: "Paga declarada en
  los roles listados".
- Solo declarado, nunca estimado: nada se calcula desde el `pay_range`
  general de la plataforma (puede traer estimados: "Mediana ~$10" en
  OneForma, "mínimo por hora estimada" en Prolific, "típico; mediana $80"
  en AfterQuery), en línea con la regla del 1 dic ~14:55 (los estimados no
  se publican como paga). Plataformas sin roles listados (17 de 22) muestran
  el estado honesto sin ninguna cifra.
- Muestra pequeña: con menos de 3 tarifas se avisa ("Muestra pequeña: solo
  N tarifa(s) publicada(s)..."). Hoy 6 de 8 áreas y 3 de 5 plataformas con
  roles caen en ese aviso; solo Evaluación en español (n=5, típica $30,
  rango $8–$40) y Mercor (n=7, típica $80, rango $35–$120) no lo llevan.
- Commits cec85f8 (sitio) + 0893b66 (tests); 246 tests en verde (11 nuevos,
  incl. el guardián de que AfterQuery/OneForma/DataAnnotation nunca
  muestren típica); 128 páginas, sitemap 123 URLs (sin cambios de conteo).

## 3 dic 2026 ~17:05 — Ficha de aplicación por rol (T-PROC, plan de competencia)
- Cada ficha de rol (/empleos/<slug>/ y /en/jobs/<slug>/) lleva la sección
  "Pasos para postularte" / "Steps to apply", justo después del botón de
  aplicar: pasos ordenados + advertencias, y nota honesta de que los pasos
  son de la plataforma y pueden cambiar (confirmar en la publicación
  original).
- Proceso documentado en 8 plataformas (campos apply_steps /
  apply_steps_en / apply_warnings / apply_warnings_en en platforms.json,
  con schema + validación ES/EN): Mercor (6 pasos: cuenta Google con enlace
  mágico, perfil + CV, un clic, entrevista IA/evaluación/ID, contrato +
  fiscal + background check, cobro semanal; avisos: contesta en ~4 semanas,
  bloqueo de VPN/proxy/iCloud Private Relay desde julio 2026, checklist por
  rol), micro1 (práctica gratuita con Zara antes de la oficial; sin política
  pública de repetición), AnyoneAI (formulario Ashby sin cuenta; tarifa
  dentro del rango publicado $30–60 USD/hora, del catálogo; técnica en
  inglés), Outlier (screenings + ID, onboarding 30–90 min, onboarding de
  proyecto no pagado, cobro martes), Alignerr (Persona, Zara en vivo con
  cámara desde laptop, assessment, calibración), Terac (SMS obligatorio,
  LinkedIn, Stripe Identity), DataAnnotation (Starter Assessment de un solo
  intento; requisitos por track) y RemoExperts (examen de entrada de un solo
  intento; título universitario).
- Sin proceso documentado no se inventa nada: TELUS (2 roles) muestra el
  aviso honesto "no publica un paso a paso en esta ficha: revisa la
  publicación original". Las demás plataformas sin roles quedan igual hasta
  que aparezca un rol suyo.
- Diseño: el proceso es por plataforma (no por rol), para no duplicar el
  mismo proceso 7 veces en Mercor; la sección se titula "Pasos para
  postularte" porque la plantilla ya tiene un bloque "Cómo aplicar" con el
  botón. Reutiliza la clase .detail-related del bloque "Qué esperar en la
  prueba"; no se tocó la Academia, las estadísticas de paga ni el header.
- Commits 81741dd (datos) + efa35eb (sitio) + 0578319 (tests); 252 tests en
  verde (6 nuevos: sección en los 13 roles ES+EN, aviso honesto TELUS,
  validación de pasos/avisos ES/EN); 128 páginas, sitemap 123 URLs (sin
  cambios de conteo).

## 3 dic 2026 ~17:20 — Página México profunda (T-MX, plan de competencia)

- Decisión: no se creó una segunda guía de cobros/impuestos — esa profundidad ya
  existe en "Cómo te pagan desde México (PayPal, Wise y Stripe) e impuestos".
  T-MX profundiza /mexico/ como el equivalente en español de
  aitrainer.work/jobs/mexico: sección "Qué esperar trabajando desde México"
  (cómo te pagan, impuestos en resumen, español mexicano, FAQ propia) con
  enlace a la guía para el detalle.
- Contenido en data/countries/mexico.md, renderizado por load_country_extra()
  (vacío si no hay archivo: los demás países no cambian). Tabla de cobro solo
  con medios/frecuencias documentadas: Mercor (Stripe, semanal), Outlier
  (PayPal/Airtm/ACH, semanal cada martes — FAQ oficial outlier.ai/faq),
  Babel Audio (solo PayPal), Prolific (Dots, semanal). Aviso fiscal explícito:
  "información general, no asesoría fiscal; consulta a un contador". Sin
  cifras de paga en el contenido (test que prohíbe "$" en el archivo).
- La guía de cobros ahora enlaza a /mexico/ y lleva updated 2026-12-03; /paises/
  enlaza a /mexico/#que-esperar. Meta descripción de México enriquecida
  (SAT/RESICO, ≤160). Sin JSON-LD FAQ en v1 (seguimiento).
- Commits a558d2e (datos) + d518ea3 (sitio) + d1b2400 (fix enlace) + a338123
  (tests); 255 tests en verde (3 nuevos); 128 páginas, sitemap 123 URLs (sin
  cambios de conteo).

## 3 dic 2026 — Tabla de cobro por plataforma (T-PAYTAB)

- Tabla "Cómo cobra cada plataforma" en /plataformas/ (ES) y /en/platforms/
  (EN), con medio, frecuencia y día de pago por plataforma; cada ficha de
  plataforma lleva el bloque "Cómo te pagan" con sus tres datos y enlace a
  la tabla. Sin cifras de paga: la tabla habla de cómo y cuándo se cobra,
  no de cuánto (test que prohíbe "$" y "USD" en la tabla).
- Solo términos documentados; lo no publicado se marca "No publicado":
  Mercor (Stripe, semanal), Outlier (PayPal/Airtm/ACH, semanal cada martes),
  Alignerr (Stripe o PayPal, semanal, viernes), Handshake (Stripe, semanal,
  miércoles), Turing (mensual, medio no publicado), Claru (quincenal, medio
  no publicado), DataAnnotation (PayPal, frecuencia no publicada),
  Babel Audio (PayPal, frecuencia no publicada), Prolific (Dots, semanal).
  Las 13 restantes sin términos documentados muestran "No publicado".
- Fuentes por plataforma: Mercor, Outlier (FAQ oficial outlier.ai/faq),
  Babel Audio y Prolific — página /mexico/ y sus fuentes; Alignerr y
  Handshake — FAQ oficiales vía el plan de competencia (B7/B8);
  Turing y Claru — frecuencia publicada en las fichas de aitrainer.work
  (vía el plan de competencia §B, fuente secundaria; la tabla visible no
  nombra agregadores por la regla durable y el test anti-agregadores).
- Implementación: campos pay_method/pay_frequency/pay_day (+_en) en
  platforms.json + schema; helpers pay_terms_html() y
  pay_terms_table_html() en build.py; validación ES/EN espejada y
  pay_day sin pay_frequency rechazado; tabla con .table-scroll +
  .calc-table (sin CSS nuevo).
- Commits 7634b18 (datos) + 3ecd23f (sitio) + ed6b63d (tests); 262 tests en
  verde (7 nuevos); 128 páginas, sitemap 123 URLs (sin cambios de conteo).

## 3 dic 2026 — Filtro por paga mínima (T-FILT)

- Grupo "Paga mínima por hora" en /empleos/ (ES) y /en/jobs/ (EN), con
  opciones Desde $10/$15/$20/$30 por hora; funciona con los filtros y la
  ordenación que ya existen y se lee desde la URL (?minimo=15) para poder
  compartirse; el botón «Filtros» colapsable en móvil no cambia.
- La lógica ya existía para el recomendador (?minimo=15 o 40): el rol
  califica si su paga puede llegar al menos al mínimo (tope del rango >=
  mínimo). El filtro visible solo añade las opciones 10/20/30 al
  parámetro y el grupo en la página.
- Honestidad: con el filtro activo los roles sin paga publicada no
  aparecen, y la nota #minpay-note lo dice mientras está activo ("Solo
  se muestran roles con paga publicada que puede llegar al menos a $X
  USD/hora. Los roles sin paga publicada no aparecen con este filtro.").
  Hoy los 13 roles tienen paga publicada.
- Conteos reales del catálogo (tope >= mínimo): $10 → 13, $15 → 11,
  $20 → 11, $30 → 10, $40 → 8.
- Implementación: fieldset data-filter="minimo" en ambas plantillas;
  minpay_buttons_html en build.py; predicado puro meetsMinPay() +
  MINPAY_OPTIONS en main.js (hook window.__trabajaiaMinPay para el
  harness Node); regla .filter-note en main.css.
- Commits 7a1d352 (fix: nota de la tabla de cobro sin nombrar
  agregadores, cambio preexistente de T-PAYTAB) + 2a862fe (sitio) +
  a370b86 (tests); 264 tests en verde (2 nuevos); 128 páginas, sitemap
  123 URLs (sin cambios de conteo).

## 3 dic 2026 — Filtro sin experiencia + guía (T-NOEXP)

- Grupo "Sin experiencia" en /empleos/ (ES) y /en/jobs/ (EN), con
  opciones Todas / Solo sin experiencia; funciona con los filtros y la
  ordenación que ya existen y se lee desde la URL
  (?sin_experiencia=true) para poder compartirse; el botón «Filtros»
  colapsable en móvil no cambia.
- El filtro usa un campo explícito `sin_experiencia` en roles.json (5
  roles), no la dificultad: los 5 son los del Nivel 1 de la guía de
  niveles publicada, que dice que no piden título universitario ni
  experiencia especializada (Outlier Android $8–10, TELUS QA $9–10,
  Mercor Generalist $35, Mercor Mexican Spanish $40, Mercor Spanish
  Linguistic $40). El rol de grabación de voz de micro1 es sencillo
  pero sus requisitos no están documentados, así que queda fuera del
  filtro; la guía lo dice.
- Honestidad: con el filtro activo solo aparecen los roles
  documentados, y la nota #noexp-note lo dice mientras está activo y
  enlaza la guía nueva "Cómo postularse sin experiencia"
  (/guias/como-postularse-sin-experiencia/, foto Pexels de Vlada
  Karpovich, 1125x750, verificada visualmente, sin texto).
- La guía no promete contratación ni paga: qué piden los 5 roles, qué
  preparar (perfil completo, español, evaluación), errores (roles de
  experto sin dominio, DataAnnotation de un solo intento, perfil a
  medias, comparar solo la tarifa) y el orden para empezar. Alignerr
  se recomienda primero pero se advierte que ahora mismo no tiene un
  rol abierto en el directorio.
- Implementación: campo `sin_experiencia` (booleano, opcional) en
  roles.json + roles.schema.json; `sinExperiencia` en
  role_filter_data() y data-sin-experiencia en ambas tarjetas;
  noexp_buttons_html en build.py; `sin_experiencia` en filterFields de
  main.js (mecanismo genérico, sin predicado nuevo); nota con enlace
  en ambos idiomas. No se tocaron la Academia, las estadísticas de
  paga, la ficha de aplicación, /mexico/, la tabla de cobro ni el
  filtro de paga mínima.
- Commits 4491a2c (datos: 5 roles + esquema + guía + imagen) +
  3448d4d (sitio) + 002e869 (tests: conteos actualizados); 265 tests
  en verde (1 nuevo); 129 páginas, sitemap 124 URLs, 24 guías.

## RSS por área (T-RSS) — 3 dic 2026

- Un feed por área en /categorias/<slug>/feed.xml (8 áreas): TODOS los
  roles abiertos del área, ordenados por first_seen descendente (desempate
  por id, como open_roles), solo roles del catálogo. Título
  "TrabajaIA — <área>", enlace a la página del área, descripción con
  "elegibles desde México".
- Enlazado desde cada página de área: enlace visible "Suscribirse por
  RSS" en el encabezado (mismo patrón que /novedades/) + autodiscovery
  en el head (parámetro extra_head_html en render_page; el enlace
  general a /feed.xml sigue en todas las páginas).
- build_feed() generalizado con título/enlace/descripción opcionales; el
  feed general no cambia (15 ítems). Los feeds por área no entran al
  sitemap ni suman páginas HTML, como /feed.xml (129 páginas, sitemap
  124 URLs sin cambio).
- No se tocaron la Academia, las estadísticas de paga, la ficha de
  aplicación, /mexico/, la tabla de cobro ni los filtros de paga mínima
  y sin experiencia.
- Commits 4fe8bde (sitio) + 3a1f7e0 (tests: 1 nuevo test_rss_por_area);
  266 tests en verde.

## Monitoreo de la tarde — 3 dic 2026 ~19:00 CST

- Sitio en vivo y sin errores (DoH + `curl --resolve`,
  104.21.56.5 / 172.67.175.31): home, /empleos/, /plataformas/,
  /en/, /novedades/, /feed.xml y sitemap (124 URLs) en 200;
  /plataformas/mercor y /categorias/evaluacion-en-espanol en 200.
  /plataformas/mercor/ da 308 a /plataformas/mercor (canónico, esperado).
- Enlaces internos del home (36) + 21 más verificados uno por uno
  (secciones, 8 categorías, 6 fichas de rol, plataformas): todos 200.
  Assets en 200: main.css, main.js, favicon.svg, 5 logos del home,
  og-image.jpg (60 KB).
- Contenido actual: tasa 19.5716 MXN/USD con fecha 2026-12-03 en el
  home; feed con pubDate más reciente jue 3 dic 2026.
- Sync de hoy (sync-log-2026-12-03.md): 97 roles revisados, 0 nuevos;
  deploy OK; commit de tasas de cambio.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI (2 roles), Lilt y Rise Data Labs — las tres están en la lista
  de 13 eliminadas por no tener programa de referidos; exclusión
  correcta, sin acción.
- Sovrano (Spanish Speech Data Specialist, Native Speaker) — verificado
  y DESCARTADO por ahora: sí tiene programa de referidos según fuentes
  de terceros, pero el rol está "Application closed" en
  app.sovrano.ai (captura 26 nov 2026) a €8/hora, y sus roles de experto
  son solo US/CA/UK/AU/IE o EU/TR; elegibilidad desde México no
  establecida. Revisar de nuevo solo si el rol reabre con México
  elegible.
- Sin errores, sin roles nuevos y sin mejora concreta que valga la pena:
  no se avisó a Cassiel (regla del monitoreo).

## Monitoreo de la mañana — 4 dic 2026 ~09:30 CST

- Sitio en vivo y sin errores generales (DoH + `curl --resolve`,
  104.21.56.5 / 172.67.175.31): home, /empleos/, /plataformas/,
  /plataformas/mercor, /categorias/evaluacion-en-espanol, /en/,
  /novedades/, /feed.xml y /sitemap.xml en 200.
- Enlaces internos del home (39 únicos): todos 200 o 308.
  Assets en 200: main.css, main.js, favicon.svg, og-image.jpg
  (60 KB), 6 logos del home.
- Contenido actual: tasa 19.6817 MXN/USD con fecha 2026-12-04 en el
  home; feed con pubDate más reciente vie 4 dic 2026; sitemap 204
  URLs únicas (112 ES + 92 EN), igual al build local, sin duplicados
  e incluye el rol nuevo.
- Sync de hoy (sync-log-2026-12-04.md): 111 roles revisados,
  1 nuevo publicado — Alignerr | AI Trainer Specialist
  (ai-trainer-specialist-alignerr, first_seen y last_verified
  2026-12-04, dificultad sencilla, paga no publicada, elegible desde
  México). Ficha ES en vivo en 200, en el feed y en el sitemap; el
  botón Aplicar lleva al referral de Alignerr. Deploy OK; commit
  c2333c7 (datos + tasas).
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt y Rise Data Labs — las tres están en la lista de 13
  eliminadas por no tener programa de referidos; exclusión correcta,
  sin acción. Sovrano sigue igual que ayer (rol cerrado, €8/hora,
  elegibilidad desde México no establecida); sin cambio, sin acción.
- Roles sin desactualizar: último last_verified más viejo 2026-11-25
  (9 días, STALE_DAYS = 30). SpaceX (xAI/Grok) visto hoy sin rol que
  califique (solo EE. UU./Reino Unido/Canadá/Australia + ITAR).

### ERROR: la ficha nueva enlaza a su versión en inglés, que no existe (404)

- La ficha ES de AI Trainer Specialist (Alignerr) emite
  `<link rel="alternate" hreflang="en">` y dos cápsulas "EN" (menú y
  cabecera) a /en/jobs/ai-trainer-specialist-alignerr/, que devuelve
  404 en vivo. El índice /en/jobs/ tampoco lista el rol.
- Causa: el rol no tiene `summary_en` ni `type_en`, así que
  `is_en_ready_role()` (scripts/build.py:1049, regla P2-4) omite
  correctamente su ficha EN — pero la ficha ES emite el hreflang y el
  `lang_switch_url` incondicionalmente (scripts/build.py:5275). Es el
  único rol afectado: los otros 13 tienen ficha EN y todas las
  plataformas activas están completas en _en. El sitemap no incluye la
  URL EN inexistente (correcto).
- Arreglo: añadir `summary_en` + `type_en` al rol (entonces se genera
  su ficha EN) y/o hacer condicional el hreflang y la cápsula EN en el
  build cuando el rol no es EN-ready, para que el próximo rol sin _en
  no repita el enlace roto. Conviene además un test que verifique que
  todo hreflang y lang_switch_url apunta a una página generada.
- Se avisa a Cassiel: es un error en la página del rol recién
  publicado (enlace interno roto + hreflang a 404, afecta SEO).

## 4 dic 2026 ~09:40 — Corrección hreflang a 404 (rol Alignerr, publicado hoy)

- Hallazgo del monitoreo de la mañana: la ficha ES del rol nuevo
  (AI Trainer Specialist, Alignerr) enlazaba a su versión en inglés
  (/en/jobs/ai-trainer-specialist-alignerr/) que devolvía 404: el rol
  llegó del sync sin summary_en/type_en y el build no genera la ficha EN,
  pero emitía hreflang y cápsula EN incondicionalmente (build.py).
- Corrección aplicada y verificada en vivo: (1) datos: summary_en +
  type_en al rol; (2) fix: la ficha ES solo emite hreflang y cápsula EN
  si is_en_ready_role(role), si no la cápsula cae a /en/; (3) tests:
  regresión nueva + actualización de 15 tests que el sync había dejado
  en rojo (conteos 13->14 roles, feed 15->16, sitemap 203->205, páginas
  208->210, tasa 19.5716->19.6817, fecha 3->4 dic, neto poder
  adquisitivo MX$15,393->MX$15,480). Suite: 315 passed, 0 failed.
- Commits 29dff21 (datos) + 72bd30e (fix) + efd060f (tests), deploy
  6adae06d verificado en vivo: ES y EN del rol en 200, títulos correctos.
- Hueco de proceso: el sync (sync_vacancies.py) despliega sin correr
  pytest; el rol nuevo entró con 2 tests en rojo (EN) y 13 conteos
  desactualizados. Pendiente: que el sync corra la suite o al menos los
  tests de conteos antes de desplegar.

## 4 dic 2026 ~19:00 — Monitoreo de la tarde (todo en verde)

- Sitio en vivo sin errores: home, /empleos/, /plataformas/, plataforma
  (Alignerr, 308 trailing-slash -> 200), categoría
  /categorias/entrenamiento-de-ia, /academia/, /novedades/, /en/,
  /en/jobs/, feed.xml y sitemap.xml, todos en 200. Sin assets rotos:
  main.css, main.js, favicon.svg, los 6 logos y el script de
  Cloudflare, todos en 200.
- Corrección hreflang de la mañana verificada en vivo: la ficha EN del
  rol nuevo (AI Trainer Specialist, Alignerr) devuelve 200 con título
  correcto; la ficha ES también en 200. El error de la mañana está
  cerrado.
- Sync de hoy (sync-log-2026-12-04.md): 111 roles revisados, 1 nuevo
  publicado (Alignerr | AI Trainer Specialist, dificultad sencilla,
  paga no publicada, first_seen y last_verified 2026-12-04). El rol
  está en el feed (pubDate vie 4 dic 2026, 16 ítems) y en el sitemap.
  Deploy OK, commit c2333c7.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano — las mismas de la mañana,
  sin cambios: las tres primeras siguen excluidas por no tener programa
  de referidos; Sovrano sigue con rol cerrado y elegibilidad no
  establecida. Sin plataforma nueva que valga agregar.
- Frescura: 14 roles, ninguno con last_verified mayor a 30 días; el
  más viejo es 2026-11-25 (9 días). Sin roles desactualizados.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores, ni
  mejoras concretas nuevas, ni roles/plataformas nuevos pendientes.
  (El hueco de proceso del sync —despliega sin correr pytest— sigue
  pendiente, ya registrado en la mañana.)

## 5 dic 2026 ~09:30 — Monitoreo de la mañana (vivo en verde; tests en rojo en repo)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, /plataformas/mercor, /categorias/entrenamiento-de-ia,
  las 3 fichas nuevas y /en/jobs/ (14 fichas EN, 308 -> 200), todos en 200.
  Sin assets rotos: main.css, hero.webp, favicon.svg, og-image.jpg,
  sitemap.xml (208 URLs), feed.xml (19 ítems), robots.txt. Los 38 enlaces
  internos de la home devuelven 200.
- Sync de hoy (sync-log-2026-12-05.md): 120 roles revisados, 3 nuevos
  publicados, todos Mercor y dificultad alta — Business Strategy &
  Decision-Making Expert ($200/hora), Finance Expert ($60–180/hora),
  Senior Product Evaluation Panelist – Enterprise/B2B Software (Pilot)
  ($75–100/hora). Los 3 están en home, /empleos/, sitemap y feed, con
  enlace de aplicar a Mercor con código de referido. Deploy OK,
  commit 06bc87a; tasas actualizadas (1 USD = 19.7626 MXN). Ya fueron
  alertados a Cassiel en la revisión de vacantes de las 09:07, así que
  no se repite el aviso.
- Plataformas que el sync marcó "no está en platforms.json": RWS TrainAI,
  Lilt, Rise Data Labs y Sovrano — las mismas de ayer, sin cambios: las
  tres primeras siguen excluidas por no tener programa de referidos;
  Sovrano sigue con rol cerrado y elegibilidad no establecida. Sin
  plataforma nueva que valga agregar.
- Frescura: 17 roles, ninguno con last_verified mayor a 30 días; el más
  viejo es 2026-11-25 (10 días). 1 rol sin paga publicada (Alignerr AI
  Trainer Specialist, como ayer).
- Tests del repo en rojo: 23 failed, 292 passed (suite corrida en limpio
  tras instalar pytest — la VM no lo tenía). Todos los fallos son conteos
  desactualizados por el cambio de datos (roles 14->17, Mercor 7->10,
  sitemap 205->208, feed 16->19, páginas 210->213, fecha 4->5 dic, rangos
  de paga) más 3 tests EN que asumen ficha EN para cada rol abierto
  (test_en_sitemap_incluye_en, test_en_paginas_existen_con_hreflang,
  test_en_todos_los_roles_y_plataformas_listos). El sitio en vivo coincide
  con el build fresco (208 URLs en sitemap), así que no hay defecto en
  vivo: es el mismo hueco de proceso ya registrado — el sync despliega
  sin correr pytest ni actualizar los tests. Sigue pendiente.
- Mejora concreta pendiente (sin avisar, queda en cola): los 3 roles
  nuevos no tienen contenido _en y por tanto no tienen ficha EN; ayer el
  rol de Alignerr sí recibió summary_en/type_en el mismo día. Añadir _en
  a los 3 nuevos (o acotar los tests EN a roles con _en) cerraría los 3
  fallos EN y completaría la sección /en/.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores en vivo, ni
  mejoras urgentes, ni roles/plataformas nuevos pendientes.

## 5 dic 2026 ~19:00 — Monitoreo de la tarde (vivo en verde; tests en verde en repo)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, /plataformas/mercor, /categorias/entrenamiento-de-ia,
  /en/jobs/, sitemap.xml (224 URLs), feed.xml (19 ítems), robots.txt y
  llms.txt, todos en 200. Las 3 fichas nuevas dan 308 -> 200 (redirección
  a la URL con barra final, comportamiento normal). Sin assets rotos:
  /main.css, /main.js, favicon.svg, og-image.jpg y los 6 logos en 200;
  los 13 enlaces del menú principal en 200. Ojo: /assets/css/main.css y
  /assets/img/hero.webp dan 404, pero esas rutas ya no se usan (el CSS/JS
  vive en /main.css y /main.js en raíz); no es un defecto en vivo. Las
  fichas nuevas llevan el enlace de aplicar a Mercor con código de
  referido.
- Sync de hoy (sync-log-2026-12-05.md): 120 roles revisados, 3 nuevos
  publicados, todos Mercor y dificultad alta — Business Strategy &
  Decision-Making Expert ($200/hora), Finance Expert ($60–180/hora),
  Senior Product Evaluation Panelist – Enterprise/B2B Software (Pilot)
  ($75–100/hora). Ya alertados a Cassiel en la revisión de las 09:07,
  así que no se repite el aviso.
- Plataformas que el sync marcó "no está en platforms.json": RWS TrainAI,
  Lilt, Rise Data Labs y Sovrano — las mismas de la mañana, sin cambios:
  las tres primeras siguen excluidas por no tener programa de referidos;
  Sovrano sigue con rol cerrado y elegibilidad no establecida. Sin
  plataforma nueva que valga agregar.
- Frescura: 17 roles, ninguno con last_verified mayor a 30 días; el más
  viejo es 2026-11-25 (10 días). 1 rol sin paga publicada (Alignerr AI
  Trainer Specialist, como ayer).
- Resuelto desde la mañana: los 3 roles nuevos ya tienen contenido _en y
  sus fichas EN están en vivo (200); el sitemap creció de 208 a 224 URLs
  con los despliegues del día (/indice-ia/, /es-legitima/). Tests del repo
  en verde: 372 passed, 0 failed (a la mañana: 23 failed por conteos
  desactualizados y falta de _en; corregidos por los commits del día).
  Nota: la primera corrida de la tarde dio 84 fallos por falta del
  paquete `markdown` en esta VM (instalados pytest/jsonschema/markdown/
  blake3 según AGENTS.md); no era defecto del repo.
- El hueco de proceso del sync —despliega sin correr pytest— sigue sin
  corregirse como proceso, aunque la suite está en verde ahora.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores en vivo, ni
  mejoras urgentes, ni roles/plataformas nuevos pendientes.

## 6 dic 2026 ~09:30 — Monitoreo de la mañana (todo en verde)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, plataforma Mercor (308 -> 200), categoría
  entrenamiento-de-ia (308 -> 200), /academia/, /novedades/, /en/,
  /en/jobs/, sitemap.xml (224 URLs), feed.xml (19 ítems), robots.txt y
  llms.txt, todos en 200 con títulos correctos. Sin assets rotos:
  main.css, main.js, favicon.svg, og-image.jpg y los 6 logos en 200;
  los 43 enlaces internos de la home en 200.
- Sync de hoy (sync-log-2026-12-06.md): 123 roles revisados, 0 nuevos
  publicados; solo actualización de tasas (1 USD = 19.7685 MXN).
  Deploy OK.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano — las mismas de días
  anteriores, sin cambios: las tres primeras siguen excluidas por no
  tener programa de referidos; Sovrano sigue con rol cerrado y
  elegibilidad no establecida. Sin plataforma nueva que valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (11 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores). Los 17
  roles abiertos tienen contenido _en; fichas ES y EN verificadas en
  200 en 4 roles, incluida la de Alignerr.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos detectados esta mañana; sin idea concreta nueva que
  amerite aviso. El hueco de proceso del sync (despliega sin correr
  pytest) sigue pendiente, ya registrado en días anteriores.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores en vivo,
  ni mejoras urgentes, ni roles/plataformas nuevos pendientes.

## 6 dic 2026 ~19:00 — Monitoreo de la tarde (todo en verde)

- Sitio en vivo sin errores (DoH + curl --resolve, 172.67.175.31): home,
  /empleos/, /plataformas/, plataforma Mercor (/plataformas/mercor/ da
  308 -> 200 sin barra), categoría /categorias/entrenamiento-de-ia,
  /areas/, /academia/, /novedades/, /en/, /en/jobs/, /en/platforms/,
  sitemap.xml (224 URLs), feed.xml (19 ítems), robots.txt y llms.txt,
  todos en 200 con títulos correctos. Sin assets rotos: /main.css,
  /main.js, /favicon.svg y logos en 200. Los 43 enlaces internos de la
  home responden 200, salvo /cdn-cgi/l/email-protection (404 esperado:
  es la ruta de ofuscación de correo de Cloudflare sin el hash, no un
  enlace roto). Fichas verificadas: el botón de aplicar de Mercor y
  Alignerr va directo a la plataforma con código de referido.
- Sync de hoy (sync-log-2026-12-06.md): 123 roles revisados, 0 nuevos
  publicados; solo actualización de tasas (1 USD = 19.7685 MXN).
  Deploy OK, commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano — las mismas de la mañana,
  sin cambios: las tres primeras siguen excluidas por no tener
  programa de referidos (regla durable); Sovrano sigue con rol cerrado
  y elegibilidad no establecida. Sin plataforma nueva que valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (11 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores). Los 17 roles
  tienen contenido _en.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos detectados esta tarde; sin idea concreta nueva que
  amerite aviso. El hueco de proceso del sync (despliega sin correr
  pytest) sigue pendiente, ya registrado en días anteriores.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores en vivo,
  ni mejoras urgentes, ni roles/plataformas nuevos pendientes.

## 7 dic 2026 ~09:30 — Monitoreo de la mañana (todo en verde)

- Sitio en vivo sin errores (DoH + curl --resolve, 172.67.175.31): home,
  /empleos/, /plataformas/, plataforma Mercor (308 -> 200 sin barra),
  categoría /categorias/entrenamiento-de-ia (308 -> 200), /academia/,
  /novedades/, /en/, /en/jobs/, sitemap.xml (224 URLs), feed.xml
  (19 ítems), robots.txt y llms.txt, todos en 200 con títulos
  correctos. Sin assets rotos: /main.css, /main.js y /favicon.svg en
  200. Los 44 enlaces internos de la home responden 200, salvo
  /cdn-cgi/l/email-protection (404 esperado: ruta de ofuscación de
  correo de Cloudflare sin el hash, no un enlace roto).
- Sync de hoy (sync-log-2026-12-07.md): 126 roles revisados, 0 nuevos
  publicados; solo actualización de tasas (1 USD = 19.7658 MXN).
  Deploy OK, commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano — las mismas de días
  anteriores, sin cambios: las tres primeras siguen excluidas por no
  tener programa de referidos (regla durable); Sovrano sigue con rol
  cerrado y elegibilidad no establecida. Sin plataforma nueva que
  valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (12 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores). Los 17
  roles tienen summary_en.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos detectados esta mañana; sin idea concreta nueva que
  amerite aviso. El hueco de proceso del sync (despliega sin correr
  pytest) sigue pendiente, ya registrado en días anteriores.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores en vivo,
  ni mejoras urgentes, ni roles/plataformas nuevos pendientes.

## Auditoría semanal — 7 dic 2026 (lunes)

Método: barrido técnico por curl sobre el dominio canónico
(`trabajaia.com`; `empleos.cassielrom.com` responde 301 a `trabajaia.com`
desde el cambio de dirección del 1 dic, comportamiento correcto) +
auditoría visual en navegador cloud (escritorio 1920×1000, 6 páginas:
home, /empleos/, /plataformas/, /plataformas/mercor,
/categorias/entrenamiento-de-ia, /en/; capturas PDF en
`workspace/.hatch-browser/outputs/browser-task:44690dfe-b1a2-5131-97c7-60d61aad91c5/`).
**Móvil no verificado**: la herramienta visual no permitió cambiar el
viewport a ~390px; todo lo móvil de esta semana es inferencia, no
evidencia. La consola JS tampoco se expuso: en las vistas no se
observaron errores ni imágenes rotas (0 imágenes no disponibles), pero
eso no sustituye leer la consola.

### 1. Visual (escritorio)

| Sección | Severidad | Hallazgo |
|---|---|---|
| Ficha Mercor, "Cómo te pagan" | **Media** (rompe el layout de esa sección) | La sección queda pegada al borde izquierdo (x=0), fuera del contenedor centrado que usa el resto de la página; confirmado en dos cargas. El banner "Señales sólidas (Provisional)…" también va de borde a borde. "Estadísticas de paga" sí está centrada. En el HTML la sección es `<section class="detail-related">` hermana de la sección de estadísticas: revisar el contenedor en la plantilla de plataforma. |
| Header (todas) | Baja (molesto) | Enlaces se ven pegados ("EmpleosPlataformas¿Es legítima?Índice de Pagas"), glifo/cuadro roto en el botón de tema, y hamburguesa redundante junto a la navegación completa en escritorio. Ojo: el commit c943b6a (5 dic) cambió el header ("header limpio en escritorio"); revisar si es regresión de ese cambio. |
| Pie (todas) | Baja (cosmético) | Varios enlaces se parten en 2-3 líneas ("Poder adquisitivo", "¿Es legítima?", "Índice de Pagas", "Cómo verificamos"); la fila llega muy cerca del borde derecho. |
| /empleos/ | Baja (molesto) | "Me postulé" aparece como texto plano pegado al botón "Aplicar", sin jerarquía de botón; la paga se repite (grande + "(≈ $… MXN/hora)" debajo); el badge de dificultad queda flotando en la columna central. |
| /plataformas/ | Baja (cosmético) | Plataformas sin logo real muestran iniciales en caja (p. ej. "PR" en Prolific); inconsistente frente a las que sí tienen logo. Sin imágenes rotas. |
| Categoría | Baja (cosmético) | La tercera tarjeta de guía queda huérfana en su fila (normal con número impar). |
| Home y /en/ | — | Bien: hero claro, estadísticas legibles, tarjetas con logos correctos, sin desborde horizontal en escritorio en ninguna de las 6 páginas. |

### 2. Técnico (curl)

- **Sin hallazgos bloqueantes.** Las **224 URLs del sitemap devuelven
  200** (barrido completo), sin URLs `.html`, 224 locs únicos, todos en
  el dominio canónico `trabajaia.com` (96 en `/en/`).
- Enlaces internos de la home: 44 únicos; todos 200 salvo
  `/cdn-cgi/l/email-protection` (404 esperado: ruta de ofuscación de
  correo de Cloudflare sin hash, no es un enlace roto).
- `robots.txt` correcto (Allow: / + Sitemap). Assets en 200: `main.css`,
  `main.js`, `favicon.svg`, `og-image.jpg`, `hero.webp` y los logos
  referenciados (home: 6/6; /plataformas/: 19 con `src`).
- **Mejora vs. semana pasada: el 404 ya es real.** `/no-existe-xyz-auditoria/`
  devuelve 404 con título "Página no encontrada — TrabajaIA"
  (`site/404.html` existe y Pages lo sirve con estado 404). El soft-404
  reportado el 1 dic quedó corregido.
- Baja: `hero.webp` (144 KB en la raíz del build) no es referenciado por
  ningún HTML/CSS del sitio: asset huérfano que se sirve pero no se usa.
- Baja: `lastmod` uniforme `2026-12-05` en las 224 URLs del sitemap
  (correcto para los roles, que no cambiaron el 6-7 dic, pero impreciso
  como fecha por página).

### 3. Seguridad

- HTTPS correcto en ambos dominios (el subdominio viejo redirige 301).
- Cabeceras presentes: `x-content-type-options: nosniff` y
  `referrer-policy: strict-origin-when-cross-origin`.
- **Media-baja: faltan cabeceras duras.** Sin `Strict-Transport-Security`,
  sin `Content-Security-Policy`, sin `X-Frame-Options`/`frame-ancestors`,
  sin `Permissions-Policy`; no hay archivo `_headers` en el build. Para
  un sitio estático el riesgo es bajo, pero HSTS y
  `frame-ancestors 'none'` son un arreglo de minutos vía `_headers` de
  Pages o reglas de Cloudflare. `Access-Control-Allow-Origin: *` en el
  HTML es innecesario (riesgo bajo, contenido público).
- Sin secretos expuestos: búsqueda de patrones de claves/tokens/passwords
  en el HTML/JS/XML muestreado, 0 coincidencias.
- Enlaces externos con `rel="noopener"`: 0 faltantes en las páginas
  muestreadas (home, /empleos/, /plataformas/, Mercor y equivalentes EN).

### 4. SEO y descubrimiento

- Título, meta description (77-130 caracteres), Open Graph
  (`og:title`/`og:image` 1200×630) y canonical presentes y correctos en
  la muestra (home, /empleos/, /plataformas/, Mercor, categoría, /en/,
  /en/jobs/, /en/platforms/).
- JSON-LD válido: los 7 bloques de la home parsean (6 JobPosting +
  FAQPage); /empleos/ trae 16 JobPosting.
- `lastmod` uniforme ya anotado en §2.

### 5. UX móvil vs escritorio

- **No verificado en móvil esta semana** (limitación de la herramienta:
  no permitió viewport ~390px). Queda pendiente repetir la pasada visual
  en móvil real. En escritorio no hubo desborde horizontal en las 6
  páginas; riesgo inferido (no verificado): filtros y rejilla de 3
  columnas de /empleos/ y los enlaces pegados del header.

### 6. Tracción y retención (vs. competencia)

- Humans Wanted (dic 2026): lee ~5.074 proyectos abiertos cada pocas
  horas (3.030 con tarifa publicada), canal de Telegram con alertas
  cada ~3 h (26 posts en 7 días, 854 listings cubiertos), bot con
  `/alert` por profesión/idioma/país/plataforma, conector MCP para
  Claude/ChatGPT, entrevista de 3 minutos para matching y chequeo de
  legitimidad de mensajes de reclutador.
- Fortalezas propias que el competidor no tiene: foco México/LATAM en
  español, solo plataformas con referido (cada clic monetiza, regla
  durable), Academia, estadísticas de paga por área/plataforma,
  calculadora, RSS por área y filtros de paga mínima/sin experiencia.
- Propuestas concretas (orden Pareto):
  1. **Alertas de roles nuevos (Telegram o similar).** Es el principal
     motor de retención del competidor y hoy TrabajaIA no tiene ningún
     canal de aviso visible (0 menciones a Telegram en home/empleos; el
     ítem Telegram de la auditoría del 5 dic sigue como spec sin
     integrar). Encaja con el pipeline ETL ya mandatado: el sync diario
     publica, la alerta avisa.
  2. **"Lo nuevo esta semana" descubrible desde la home.** El
     feed/RSS existe pero es poco visible para quien no lo busca.
  3. No perseguir volumen: 17 roles filtrados (México + referido) contra
     ~5.074 sin filtrar es decisión de diseño, no defecto. El hueco real
     es descubrimiento/retención, no catálogo.
  4. MCP para agentes: bajo costo pero también bajo retorno por ahora
     (ya hay `llms.txt` + `feed.xml`); no prioritario.

### 7. Versión en inglés (/en/)

- `/en/`, `/en/jobs/`, `/en/platforms/`, `/en/platforms/mercor/` y la
  ficha `/en/jobs/finance-expert-mercor/` cargan en 200 con contenido en
  inglés correcto; el texto visible está limpio de español salvo el
  hallazgo siguiente.
- **Paridad de referidos verificada**: los conjuntos de enlaces externos
  son idénticos ES↔EN en /empleos/↔/en/jobs/ (17), /plataformas/↔/en/platforms/
  (22) y ficha de Mercor (12); la ficha de rol ES y EN usan la misma URL
  de aplicar con el mismo código de referido.
- `hreflang` es/en/x-default presente y correcto en home, empleos,
  plataformas, Mercor y ficha de rol (x-default → ES) en ambas versiones.
- **Baja-media: encabezado FAQ en español en /en/.** "Preguntas
  frecuentes" aparece visible sobre las preguntas en inglés de la home
  EN (verificado en el HTML servido). Es el único español visible
  detectado; el título del feed RSS en el `<head>` de las páginas EN
  también dice "Novedades" (no visible). El resto de palabras en español
  en el HTML EN vive en comentarios, no visible.
- Sin categorías en inglés (`/en/categories/` → 404, consistente con el
  sitemap: no hay `hreflang` en las 8 categorías ES). Correcto hoy;
  oportunidad si /en/ crece.

### Tests y proceso

- Suite del repo: **368 passed, 4 failed**. Los 4 fallos son expectativas
  desactualizadas por la tasa del 7 dic (19.7658 vs. 19.7626 que esperan
  3 tests de `test_indice_ia.py`) y la fecha del snapshot
  (`test_poder_adquisitivo_paginas`). El sitio en vivo sí trae la tasa
  nueva (19.7658 MXN/USD): no es defecto en vivo, es el mismo hueco de
  proceso ya registrado el 4-6 dic — el sync diario despliega sin correr
  pytest ni actualizar los tests de tasa/fecha. Severidad media (proceso).

### Frescura

17 roles abiertos; el `last_verified` más viejo es 2026-11-25 (12 días);
los 17 tienen `summary_en` (fichas EN completas en el sitemap: 17/17).
1 rol sin paga publicada (Alignerr AI Trainer Specialist).

### Veredicto

El sitio está sano en vivo (224/224 URLs en 200, 404 real, JSON-LD
válido, referidos ES/EN idénticos). Hallazgos accionables, ninguno
crítico: (1) sección "Cómo te pagan" fuera del contenedor en fichas de
plataforma [media], (2) "Preguntas frecuentes" en español en /en/
[baja-media], (3) suite en rojo por el proceso del sync [media,
proceso], (4) cabeceras de seguridad incompletas [media-baja],
(5) pasada móvil pendiente de verificar. Se avisa a Cassiel por (1) y
(2): son defectos visibles hoy en páginas en vivo.

## 7 dic 2026 ~19:00 — Monitoreo de la tarde (todo en verde)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, plataforma Mercor (/plataformas/mercor/ da
  308 -> 200 sin barra) y categoría /categorias/entrenamiento-de-ia
  (308 -> 200), además de /en/, /en/jobs/, sitemap.xml (224 URLs,
  lastmod uniforme 2026-12-05, sin cambio), feed.xml, robots.txt y
  llms.txt, todos en 200 con títulos, meta description, canonical y
  Open Graph correctos. 404 real verificado
  (/no-existe-xyz-monitoreo-tarde-2026-12-07/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos referenciados: /main.css,
  /main.js, /favicon.svg, /og-image.jpg, logos e imágenes de blog en
  200. Los 77 enlaces internos únicos de las 5 páginas revisadas
  responden 200. La tasa en vivo es la de hoy (1 USD = 19.7658 MXN).
- Sync de hoy (sync-log-2026-12-07.md): 126 roles revisados, 0 nuevos
  publicados; solo actualización de tasas. Deploy OK, commit de datos
  registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano — las mismas de la mañana,
  sin cambios: las tres primeras siguen excluidas por no tener
  programa de referidos (regla durable); Sovrano sigue excluida por
  paga bajo el piso (€8/hora, listado viejo). Sin plataforma nueva que
  valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (12 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos detectados esta tarde; sin idea concreta nueva que
  amerite aviso. Los huecos ya registrados en la auditoría semanal de
  hoy (cabeceras de seguridad incompletas, lastmod uniforme, proceso
  del sync sin pytest, pasada móvil pendiente) siguen igual, sin
  cambios esta tarde.
- Sin hallazgos nuevos que avisar a Cassiel: no hay errores en vivo,
  ni mejoras urgentes, ni roles/plataformas nuevos pendientes.

## 8 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 1 candidata nueva)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, plataforma Mercor (/plataformas/mercor/ da
  308 -> 200 sin barra) y categoría /categorias/entrenamiento-de-ia,
  además de /en/, /en/jobs/, sitemap.xml (224 URLs, lastmod uniforme
  2026-12-05, sin cambio), feed.xml, robots.txt y llms.txt, todos en
  200. 404 real verificado
  (/no-existe-xyz-monitoreo-manana-2026-12-08/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css, /main.js,
  /favicon.svg y /og-image.jpg en 200. Los 71 enlaces internos únicos
  de home, /empleos/ y /plataformas/ responden 200/308, ninguno roto.
  La tasa en vivo es la de hoy (1 USD = 19.8208 MXN).
- Sync de hoy (sync-log-2026-12-08.md): 128 roles revisados, 0 nuevos
  publicados; solo actualización de tasas. Deploy OK (Cloudflare
  Pages), commit 5817ca2 registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (las mismas de ayer, excluidas
  por regla durable sin referidos / paga bajo el piso) y **Grayder
  (nueva hoy)**: rol "Bilingual Medical Chat Translation Review
  (Latin American Spanish)" a $15/hr, México elegible, alertado en la
  revisión diaria de vacantes de hoy. No se puede publicar hasta
  verificar si Grayder tiene programa de referidos y su homepage
  oficial; es la única candidata nueva que vale investigar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (13 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos esta mañana. Persiste el hallazgo ya avisado ayer:
  "Preguntas frecuentes" en español visible en la home EN (1
  ocurrencia, sin cambio). Sin idea concreta nueva que amerite aviso
  más allá de verificar a Grayder.
- Se avisa a Cassiel solo por Grayder como candidata a investigar
  (referido por confirmar); no hay errores en vivo.

## 8 dic 2026 ~19:00 — Monitoreo de la tarde (sin cambios desde la mañana)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, plataforma Mercor (/plataformas/mercor/ da
  308 -> 200 sin barra) y categoría /categorias/entrenamiento-de-ia
  (308 -> 200), además de /en/, /en/jobs/, sitemap.xml (224 URLs,
  lastmod uniforme 2026-12-05, sin cambio), feed.xml, robots.txt y
  llms.txt, todos en 200 con título, meta description, canonical y
  Open Graph correctos; JSON-LD presente (7 bloques en home, 16 en
  /empleos/, 12 en Mercor). 404 real verificado
  (/no-existe-xyz-monitoreo-tarde-2026-12-08/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css?v=b444a88b,
  /main.js?v=a0e5a8c0, /favicon.svg y /og-image.jpg en 200. De 86
  enlaces internos únicos en las 5 páginas revisadas, los únicos que
  no responden 200/308 son 5 hrefs `/cdn-cgi/l/email-protection#...`
  de Cloudflare (correo ofuscado que se decodifica en el navegador;
  no son enlaces rotos). La tasa en vivo es la de hoy
  (1 USD = 19.8208 MXN).
- Sync de hoy (sync-log-2026-12-08.md): 128 roles revisados, 0 nuevos
  publicados; solo actualización de tasas. Deploy OK (Cloudflare
  Pages), commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla durable
  sin referidos / paga bajo el piso) y Grayder (nueva hoy, ya avisada
  esta mañana: rol de revisión de traducción médica ES-LATAM a
  $15/hr, México elegible; falta verificar programa de referidos y
  homepage oficial antes de poder publicarla). Sin otra plataforma
  nueva que valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (13 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos esta tarde. Persiste sin cambio el hallazgo ya avisado:
  "Preguntas frecuentes" en español visible en la home EN
  (1 ocurrencia). Sin idea concreta nueva que amerite aviso más allá
  de lo ya avisado esta mañana (Grayder).
- Sin errores en vivo ni hallazgos nuevos que avisar a Cassiel.

## 9 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH + curl --resolve, 104.21.56.5): home,
  /empleos/, /plataformas/, plataforma Mercor (/plataformas/mercor) y
  categoría /categorias/evaluacion-generalista, además de /en/,
  /en/jobs/, sitemap.xml, robots.txt, feed.xml y llms.txt, todos en
  200 con título, meta description, canonical y Open Graph correctos
  y lang es-MX. 404 real verificado
  (/no-existe-xyz-monitoreo-manana-2026-12-09/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css?v=b444a88b,
  /main.js?v=a0e5a8c0, /favicon.svg, /og-image.jpg y logos
  (mercor, alignerr, telus) en 200. Muestra de enlaces internos de
  /empleos/ (18 URLs de rol): todas en 200, ninguna rota. La tasa en
  vivo es la de hoy (1 USD = 19.8809 MXN).
- Sync de hoy (sync-log-2026-12-09.md): 132 roles revisados, 0 nuevos
  publicados; solo actualización de tasas de cambio. Deploy OK
  (Cloudflare Pages), commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla
  durable sin referidos / paga bajo el piso) y Grayder (ya avisada
  ayer 8 dic: rol de revisión de traducción médica ES-LATAM a
  $15/hr, México elegible; falta verificar programa de referidos y
  homepage oficial antes de poder publicarla). Sin plataforma nueva
  hoy que valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (14 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos esta mañana. Persiste sin cambio el hallazgo ya
  avisado: "Preguntas frecuentes" en español visible en la home EN
  (1 ocurrencia). Sin idea concreta nueva que amerite aviso más allá
  de lo ya avisado (Grayder).
- Sin errores en vivo ni hallazgos nuevos que avisar a Cassiel.

## 9 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH + `curl --resolve` a 172.67.175.31,
  DNS sintético del sandbox 198.18.9.46): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categorías
  /categorias/evaluacion-en-espanol y /categorias/entrenamiento-de-ia,
  además de /en/, /en/jobs/, sitemap.xml (224 URLs, lastmod uniforme
  2026-12-05, sin cambio), feed.xml, robots.txt y llms.txt, todos en
  200 con título, meta description, canonical y Open Graph correctos.
  404 real verificado
  (/no-existe-xyz-monitoreo-tarde-2026-12-09/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css?v=b444a88b,
  /main.js?v=a0e5a8c0, /favicon.svg y /og-image.jpg en 200; JSON-LD
  presente (7 bloques en home). Muestra de enlaces internos de
  /empleos/ (fichas de rol, /glosario/, /plataformas/mercor,
  categoría) en 200, ninguno roto. La tasa en vivo es la de hoy
  (1 USD = 19.8809 MXN).
- Sync de hoy (sync-log-2026-12-09.md): 132 roles revisados, 0 nuevos
  publicados; solo actualización de tasas de cambio. Deploy OK
  (Cloudflare Pages), commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla durable
  sin referidos / paga bajo el piso y elegibilidad) y Grayder (ya
  avisada el 8 dic; sin novedad esta tarde: falta verificar programa
  de referidos y homepage oficial antes de poder publicarla, y por la
  regla durable no se publica ninguna plataforma sin referido
  funcionando). Sin plataforma nueva hoy que valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (14 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos esta tarde. Persiste sin cambio el hallazgo ya
  avisado: "Preguntas frecuentes" en español visible en la home EN
  (1 ocurrencia). Sin idea concreta nueva que amerite aviso más allá
  de lo ya avisado (Grayder).
- Sin errores en vivo ni hallazgos nuevos que avisar a Cassiel.

## 10 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH + `curl --resolve` a 172.67.175.31):
  home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor) y categorías
  /categorias/evaluacion-en-espanol y /categorias/entrenamiento-de-ia,
  además de /en/, /en/jobs/, sitemap.xml (224 URLs, lastmod uniforme
  2026-12-05, sin cambio e idéntico al local), feed.xml, robots.txt y
  llms.txt, todos en 200 con título, meta description, canonical y
  Open Graph correctos y lang es-MX. 404 real verificado
  (/no-existe-xyz-monitoreo-manana-2026-12-10/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css?v=b444a88b,
  /main.js?v=a0e5a8c0, /favicon.svg, /og-image.jpg y logos (mercor,
  telus, micro1, alignerr) en 200. Muestra de enlaces internos de
  /empleos/ (fichas de rol incl. spanish-audio-recording-expert-mexico-
  micro1 y ai-trainer-specialist-alignerr, /plataformas/mercor,
  /categorias/evaluacion-generalista, /glosario/) en 200, ninguno roto.
  JSON-LD presente (7 bloques en home, 16 en /empleos/). La tasa en
  vivo es la de hoy (1 USD = 19.78 MXN).
- Sync de hoy (sync-log-2026-12-10.md): 136 roles revisados, 0 nuevos
  publicados; solo actualización de tasas de cambio. Deploy OK
  (Cloudflare Pages), commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla durable
  sin referidos / paga bajo el piso y elegibilidad) y Grayder (ya
  avisada el 8 dic y descartada: sin programa de referidos verificado
  no se publica ninguna plataforma). Sin plataforma nueva hoy que
  valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (15 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores). El rol de
  micro1 Spanish Audio Recording Expert avisado el 3 dic ya está en
  el catálogo (last_verified 2026-12-03).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos esta mañana. Persiste sin cambio el hallazgo ya
  avisado: "Preguntas frecuentes" en español visible en la home EN
  (1 ocurrencia). Sin idea concreta nueva que amerite aviso.
- Sin errores en vivo ni hallazgos nuevos que avisar a Cassiel.

## 10 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH + `curl --resolve` a 172.67.175.31):
  home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor) y categorías
  /categorias/evaluacion-generalista, /categorias/evaluacion-en-espanol
  y /categorias/entrenamiento-de-ia, además de /en/, /en/jobs/,
  sitemap.xml (224 URLs, lastmod uniforme 2026-12-05, sin cambio),
  feed.xml, robots.txt y llms.txt, todos en 200 con título, meta
  description, canonical y Open Graph correctos y lang es-MX
  (home EN con lang="en"). 404 real verificado
  (/no-existe-xyz-monitoreo-tarde-2026-12-10/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos:
  /main.css?v=b444a88b, /main.js?v=a0e5a8c0, /favicon.svg,
  /og-image.jpg y logos (mercor, telus, micro1, alignerr, anyoneai,
  outlier) en 200. Muestra de enlaces internos de /empleos/ (17
  fichas de rol, incl. spanish-audio-recording-expert-mexico-micro1 y
  ai-trainer-specialist-alignerr, y /glosario/) en 200, ninguno roto.
  JSON-LD presente (7 bloques en home, 16 en /empleos/). La tasa en
  vivo es la de hoy (1 USD = 19.78 MXN).
- Sync de hoy (sync-log-2026-12-10.md): 136 roles revisados, 0 nuevos
  publicados; solo actualización de tasas de cambio. Deploy OK
  (Cloudflare Pages), commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla durable
  sin referidos / paga bajo el piso y elegibilidad) y Grayder (ya
  avisada el 8 dic y descartada: sin programa de referidos verificado
  no se publica ninguna plataforma). Sin plataforma nueva hoy que
  valga agregar.
- Frescura: 17 roles abiertos, ninguno con last_verified mayor a 30
  días; el más viejo es 2026-11-25 (15 días). 1 rol sin paga publicada
  (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin huecos
  de SEO nuevos esta tarde. Persiste sin cambio el hallazgo ya
  avisado: "Preguntas frecuentes" en español visible en la home EN
  (1 ocurrencia). Sin idea concreta nueva que amerite aviso.
- Sin errores en vivo ni hallazgos nuevos que avisar a Cassiel.

## 11 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 2 roles nuevos publicados)

- Sitio en vivo sin errores (DoH + `curl --resolve` a 172.67.175.31):
  home, /empleos/, /plataformas/, plataformas Mercor
  (/plataformas/mercor) y Alignerr (/plataformas/alignerr) y
  categorías /categorias/evaluacion-en-espanol y
  /categorias/entrenamiento-de-ia, además de /en/, /en/jobs/,
  sitemap.xml (226 URLs, lastmod uniforme 2026-12-11, incluye los
  2 roles nuevos), feed.xml, robots.txt y llms.txt, todos en 200
  con título, meta description, canonical y Open Graph correctos.
  404 real verificado
  (/no-existe-xyz-monitoreo-manana-2026-12-11/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css?v=b444a88b,
  /main.js?v=a0e5a8c0, /favicon.svg, /og-image.jpg y logos
  (alignerr, anyoneai, appen, begun, claru, dataannotation,
  dataforce, handshake, lionbridge, mercor, meridial, micro1,
  mindrift, oneforma, outlier, remoexperts, telus, terac, turing)
  en 200. Los 46 enlaces internos de /empleos/ en 200, ninguno roto.
  JSON-LD presente (7 bloques en home, 18 en /empleos/). La tasa en
  vivo es la de hoy (1 USD = 19.9224 MXN).
- Sync de hoy (sync-log-2026-12-11.md): 141 roles revisados,
  2 nuevos publicados y ya en vivo con su ficha y botón de aplicar
  al referido propio de la plataforma (verificado en la ficha, sin
  exponer el agregador de origen): Alignerr "Spanish Language
  Expert: AI Search Quality Evaluation" ($25–$35/hora,
  /empleos/spanish-language-expert-ai-search-quality-evaluation-alignerr/)
  y Mercor "AI Chat Generalist (AI Interaction Specialist -
  Evaluator)" ($30/hora,
  /empleos/ai-chat-generalist-ai-interaction-specialist-evaluator-mercor/).
  Deploy OK (Cloudflare Pages), commit e113651.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla
  durable sin referidos / paga bajo el piso y elegibilidad) y
  Grayder (ya avisada el 8 dic y descartada). Sin plataforma nueva
  hoy que valga agregar.
- Frescura: 19 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (16 días). 1 rol sin paga
  publicada (Alignerr AI Trainer Specialist, como días anteriores).
- Mejora concreta (latente, sin impacto hoy): el rol nuevo de
  Mercor trae como URL de origen himalayas.app, que NO está en
  `COMPETITOR_AGGREGATORS` de scripts/build.py. Hoy no se expone
  porque el referido de Mercor tiene precedencia en
  `role_apply_url`, pero conviene agregar himalayas.app a la lista
  (y al test) para que la guardia cubra futuros roles sin referido
  de plataforma. No se modificó nada en este monitoreo.
- Persiste sin cambio el hallazgo ya avisado: "Preguntas
  frecuentes" en español visible en la home EN (1 ocurrencia).
- Sin errores en vivo. Aviso a Cassiel por los 2 roles nuevos
  publicados y la mejora latente de himalayas.app.

## 11 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedades desde la mañana)

- Sitio en vivo sin errores (DoH + `curl --resolve` a 172.67.175.31):
  home, /empleos/, /plataformas/, plataformas Mercor
  (/plataformas/mercor) y Alignerr (/plataformas/alignerr),
  categorías /categorias/evaluacion-en-espanol y
  /categorias/entrenamiento-de-ia, /en/, /en/jobs/, sitemap.xml
  (226 URLs, lastmod uniforme 2026-12-11), feed.xml, robots.txt y
  llms.txt, todos en 200. Las fichas de los 2 roles nuevos de hoy
  (Alignerr Spanish Language Expert y Mercor AI Chat Generalist)
  siguen en 200. 404 real verificado
  (/no-existe-xyz-monitoreo-tarde-2026-12-11/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css?v=b444a88b,
  /main.js?v=a0e5a8c0, /favicon.svg, /og-image.jpg y /hero.webp en
  200. Los 47 enlaces internos de /empleos/ en 200, ninguno roto.
  JSON-LD presente (7 bloques en home, 18 en /empleos/). La tasa en
  vivo sigue siendo la de hoy (1 USD = 19.9224 MXN), lang es-MX.
- Sync de hoy (sync-log-2026-12-11.md), sin cambio desde la mañana:
  141 roles revisados, 2 nuevos publicados (ya avisados en el
  monitoreo de la mañana), deploy OK y commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs, Sovrano y Grayder, todas ya
  evaluadas y excluidas/descartadas por regla durable sin referidos
  o paga/eligibilidad. Sin plataforma nueva que valga agregar.
- Frescura: 19 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (16 días). 1 rol sin paga
  publicada (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Persisten sin cambio los
  hallazgos ya avisados: "Preguntas frecuentes" en español en la
  home EN (1 ocurrencia) y himalayas.app fuera de
  `COMPETITOR_AGGREGATORS` en scripts/build.py (latente, sin
  exposición hoy). Sin idea concreta nueva que amerite aviso.
- Sin errores en vivo ni hallazgos nuevos que avisar a Cassiel.

## 12 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 2 roles nuevos publicados)

- Sitio en vivo sin errores (DoH + `curl --resolve` a 172.67.175.31):
  home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor) y categorías
  /categorias/evaluacion-en-espanol y
  /categorias/evaluacion-generalista, además de /en/, /en/jobs/,
  sitemap.xml (228 URLs, lastmod uniforme 2026-12-12, incluye los
  2 roles nuevos), feed.xml, robots.txt y llms.txt, todos en 200
  con título, meta description, canonical y Open Graph correctos,
  lang es-MX (home EN lang="en"). 404 real verificado
  (/no-existe-xyz-monitoreo-manana-2026-12-12/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos:
  /main.css?v=b444a88b, /main.js?v=a0e5a8c0, /favicon.svg,
  /og-image.jpg, /hero.webp y logos (mercor, alignerr, anyoneai,
  micro1, outlier, telus) en 200. Los 48 enlaces internos de
  /empleos/ en 200, ninguno roto. JSON-LD presente (7 bloques en
  home, 20 en /empleos/). La tasa en vivo es la de hoy
  (1 USD = 19.8831 MXN).
- Sync de hoy (sync-log-2026-12-12.md): 145 roles revisados,
  2 nuevos publicados y ya en vivo con su ficha y botón de aplicar
  al referido propio de Mercor (sin exponer aitrainer.work, que
  ya está en `COMPETITOR_AGGREGATORS`): Mercor "Experienced
  Generalist" ($45–$60/hora,
  /empleos/experienced-generalist-mercor/) y Mercor "Generalists"
  ($50/hora, /empleos/generalists-mercor/), ambos dificultad
  alta. Deploy OK (Cloudflare Pages), commit de datos registrado.
- Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI, Lilt, Rise Data Labs y Sovrano (excluidas por regla
  durable sin referidos / paga bajo el piso y elegibilidad) y
  Grayder (ya avisada el 8 dic y descartada). Sin plataforma nueva
  hoy que valga agregar.
- Frescura: 21 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (17 días). 1 rol sin paga
  publicada (Alignerr AI Trainer Specialist, como días anteriores).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Persisten sin cambio los
  hallazgos ya avisados: "Preguntas frecuentes" en español en la
  home EN (1 ocurrencia) y himalayas.app fuera de
  `COMPETITOR_AGGREGATORS` en scripts/build.py (latente, sin
  exposición hoy). Sin idea concreta nueva que amerite aviso.
- Sin errores en vivo. Aviso a Cassiel por los 2 roles nuevos
  publicados.
## 12 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; +27 roles de cosecha y rediseño V5 en vivo)

- Sitio en vivo sin errores (DoH Cloudflare/Google + `curl --resolve`
  a 172.67.175.31): home, /empleos/, /plataformas/, plataformas
  Mercor (/plataformas/mercor) y Alignerr (/plataformas/alignerr),
  categorías /categorias/evaluacion-en-espanol y
  /categorias/evaluacion-generalista, /en/, /en/jobs/, sitemap.xml
  (281 URLs, lastmod por fechas reales), feed.xml, robots.txt y
  llms.txt, todos en 200 con título, meta description, canonical y
  Open Graph correctos, lang es-MX (home EN lang="en"). 404 real
  verificado (/no-existe-xyz-monitoreo-tarde-2026-12-12/ -> 404
  "Página no encontrada — TrabajaIA"). Sin assets rotos: /main.css,
  /main.js, /favicon.svg, /og-image.jpg y /hero.webp en 200. Los 78
  enlaces internos de /empleos/ en 200, ninguno roto. JSON-LD
  presente (7 bloques en home, 46 en /empleos/). La tasa en vivo
  sigue siendo la de hoy (1 USD = 19.8831 MXN).
- Cambio grande desde la mañana (commits de hoy 14:23–16:42):
  rediseño V5 «La Mesa de Criterio» en home, pipeline/cosecha con
  adaptadores públicos y páginas SEO Pareto. Roles abiertos: 48
  (21 en la mañana). La cosecha agregó 27 roles (AnyoneAI 14,
  Terac 12, Alignerr 1; todos mexico_eligible=true,
  last_verified 2026-12-12) y ya están en vivo; fichas muestreadas
  (AnyoneAI Accountant, Terac Senior Designers, Alignerr Technical
  Project Builder) aplican con el referido propio de la plataforma
  (via=jesus-cassiel, terac.com/refer/, referral-code de Alignerr),
  sin exponer agregadores competidores. Páginas nuevas en 200:
  /plataformas/mercor/es-legitima/, /estafas/ y /publicar-vacante/.
- Sync de hoy (sync-log-2026-12-12.md), sin cambio desde la mañana:
  145 roles revisados, 2 nuevos de Mercor ya avisados, deploy OK.
  Plataformas que el sync marcó "no está en platforms.json": RWS
  TrainAI (2), Lilt, Rise Data Labs, Sovrano y Grayder, todas ya
  evaluadas y excluidas/descartadas. Sin plataforma nueva que valga
  agregar.
- Frescura: 48 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (17 días). Ahora son 2 roles
  sin paga publicada: Alignerr AI Trainer Specialist (como días
  anteriores) y el nuevo Terac Computational Biologists.
- Mejora concreta: 26 de los 27 roles cosechados quedaron con
  dificultad "media", incluidos Board-Certified Dermatologists
  ($200/hora), Senior Designers & Art Directors ($350/hora), Quant
  Finance Expert ($150/hora) y Legal Professionals ($115/hora);
  solo Computer Science PhD quedó "alta". Conviene recalibrar la
  dificultad de roles especialistas con credencial para no
  subestimarla frente al visitante.
- Observación de rendimiento: la home V5 pesa ~201 KB de HTML con
  CSS/JS inline (1 bloque <style>, 13 <script>, sin referencias a
  /main.css ni /main.js); funciona, pero pierde caché de assets.
  Vigilar si crece.
- Persisten sin cambio los hallazgos ya avisados: "Preguntas
  frecuentes" en español en la home EN (1 ocurrencia) y
  himalayas.app fuera de `COMPETITOR_AGGREGATORS` en
  scripts/build.py (latente, sin exposición hoy). /blog/ y
  /categorias/ dan 404 pero nada interno ni el sitemap los enlaza.
- Sin errores en vivo. Aviso a Cassiel por los 27 roles nuevos de
  la cosecha ya publicados y la recalibración de dificultad. No se
  modificó el sitio ni los datos en este monitoreo.
## 13 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 1 rol nuevo publicado)

- Sitio en vivo sin errores (DoH Cloudflare + `curl --resolve`
  a 172.67.175.31): home, /empleos/, /plataformas/, plataforma
  Mercor (/plataformas/mercor), categorías
  /categorias/evaluacion-en-espanol y
  /categorias/evaluacion-generalista, además de /en/, /en/jobs/,
  sitemap.xml (282 URLs, incluye el rol nuevo), feed.xml,
  robots.txt y llms.txt, todos en 200 con título, meta
  description, canonical y Open Graph correctos, lang es-MX
  (home EN lang="en"). 404 real verificado
  (/no-existe-xyz-monitoreo-manana-2026-12-13/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css,
  /main.js, /favicon.svg, /og-image.jpg, /hero.webp y logos
  (alignerr, anyoneai, mercor, micro1, outlier, telus, terac)
  en 200. Los 79 enlaces internos de /empleos/ en 200, ninguno
  roto. JSON-LD presente (7 bloques en home, 47 en /empleos/).
  La tasa en vivo es la de hoy (1 USD = 19.8545 MXN; el 19.8831
  en el HTML es solo el fallback del script). La home anuncia
  49 vacantes abiertas, consistente con roles.json.
- Sync de hoy (sync-log-2026-12-13.md): 149 roles revisados,
  1 nuevo publicado y ya en vivo con su ficha y botón de aplicar
  al referido propio de Mercor (sin exponer agregadores
  competidores): Mercor "Generalist Annotator — Health AI
  Conversation Quality Evaluation" ($20–$160/hora, dificultad
  sencilla, /empleos/generalist-annotator-health-ai-conversation-quality-evaluation-mercor/).
  Deploy OK (Cloudflare Pages), commit de datos registrado.
  La cosecha diaria de hoy no agregó roles (0 nuevas,
  27 reverificadas).
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano y Grayder,
  todas ya evaluadas y excluidas/descartadas en días anteriores
  (sin referidos / paga bajo el piso / elegibilidad). Sin
  plataforma nueva hoy que valga agregar.
- Frescura: 49 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (18 días). Siguen 2
  roles sin paga publicada: Alignerr AI Trainer Specialist y
  Terac Computational Biologists.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Persisten sin cambio los
  hallazgos ya avisados: recalibración de dificultad de roles
  especialistas (p. ej. Dermatologists $200/hora y Senior
  Designers $350/hora siguen "media"; el rol nuevo de Health AI
  entró como "sencilla" pese al rango $20–$160/hora),
  "Preguntas frecuentes" en español en la home EN (1
  ocurrencia) y himalayas.app fuera de `COMPETITOR_AGGREGATORS`
  en scripts/build.py (latente: la URL fuente del rol nuevo es
  de himalayas.app, pero el botón de aplicar va al referido de
  Mercor y no se expone en la ficha). Sin idea concreta nueva
  que amerite aviso aparte.
- Sin errores en vivo. Aviso a Cassiel por el rol nuevo
  publicado. No se modificó el sitio ni los datos en este
  monitoreo.
## 13 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin cambios desde la mañana)

- Sitio en vivo sin errores (DoH Cloudflare/Google + `curl --resolve`
  a 172.67.175.31): home, /empleos/, /plataformas/, plataforma
  Mercor (/plataformas/mercor), categorías
  /categorias/evaluacion-en-espanol y
  /categorias/evaluacion-generalista, además de /en/, /en/jobs/,
  sitemap.xml (282 URLs), feed.xml, robots.txt y llms.txt, todos
  en 200 con título, meta description, canonical y Open Graph
  correctos, lang es-MX (home EN lang="en"). 404 real verificado
  (/no-existe-xyz-monitoreo-tarde-2026-12-13/ -> 404 "Página no
  encontrada — TrabajaIA"). Sin assets rotos: /main.css, /main.js,
  /favicon.svg, /og-image.jpg, /hero.webp y logos PNG (alignerr,
  anyoneai, mercor, micro1, outlier, telus, terac) en 200. Los 80
  enlaces internos de /empleos/ en 200, ninguno roto. JSON-LD
  presente (7 bloques en home, 47 en /empleos/). La tasa en vivo
  sigue siendo la de hoy (1 USD = 19.8545 MXN; el 19.8831 en el
  HTML es solo el fallback del script). La home anuncia 49
  vacantes abiertas, consistente con roles.json.
- Sync de hoy (sync-log-2026-12-13.md), sin cambio desde la
  mañana: 149 roles revisados, 1 nuevo ya publicado y avisado
  (Mercor "Generalist Annotator — Health AI Conversation Quality
  Evaluation", $20–$160/hora, ficha en 200 con botón al referido
  propio de Mercor, sin exponer agregadores competidores).
  Deploy OK (Cloudflare Pages). Sin commits nuevos desde el
  monitoreo de la mañana.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano y Grayder, todas
  ya evaluadas y excluidas/descartadas en días anteriores. Sin
  plataforma nueva hoy que valga agregar.
- Frescura: 49 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (18 días). Siguen 2
  roles sin paga publicada: Alignerr AI Trainer Specialist y
  Terac Computational Biologists.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Persisten sin cambio los
  hallazgos ya avisados: recalibración de dificultad de roles
  especialistas (p. ej. el rol nuevo de Health AI sigue
  "sencilla" pese al rango $20–$160/hora), "Preguntas frecuentes"
  en español en la home EN (1 ocurrencia) y himalayas.app fuera
  de `COMPETITOR_AGGREGATORS` en scripts/build.py (latente, sin
  exposición en home, /empleos/ ni la ficha nueva). Sin idea
  concreta nueva que amerite aviso aparte.
- Sin errores en vivo y sin novedad que avisar a Cassiel (el rol
  nuevo ya se avisó en la mañana). No se modificó el sitio ni
  los datos en este monitoreo.
## 14 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 2 roles nuevos)

- Sitio en vivo sin errores (DoH Cloudflare/Google + `curl --resolve`
  a 172.67.175.31): home, /empleos/, /plataformas/, plataforma
  Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol, /en/, sitemap.xml y
  robots.txt, todos en 200 con título correcto, lang es-MX en home
  y 7 bloques JSON-LD. 404 real verificado
  (/no-existe-xyz-monitoreo-2026-12-14/ -> 404). Sin assets rotos:
  /main.css, /main.js, /favicon.svg, /og-image.jpg y /hero.webp en
  200. Los 82 enlaces internos de /empleos/ en 200, ninguno roto.
  La home anuncia 51 vacantes abiertas, consistente con roles.json
  (51 open).
- Sync de hoy (sync-log-2026-12-14.md): 152 roles revisados, 2
  nuevos publicados, deploy OK (Cloudflare Pages), commit 3db4f13:
  Mercor "Internet-Native Bilingual Evaluator Expert (Spanish –
  Latin America)" ($25/hora, media) y Mercor "Mexican ChatGPT User
  (Spanish ChatGPT Specialist - AI Trainer)" ($50/hora, media).
  Ambas fichas en 200, en sitemap y con botón de aplicar al
  referido propio de Mercor, sin exponer las URL fuente
  (jobgether.com / careers.sh).
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano y Grayder, todas
  ya evaluadas y excluidas en días anteriores (sin referido).
  Sin plataforma nueva hoy que valga agregar.
- Frescura: 51 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (19 días).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Persisten sin cambio los
  hallazgos ya avisados: "Preguntas frecuentes" en español en la
  home EN (1 ocurrencia) y agregadores fuente fuera de
  `COMPETITOR_AGGREGATORS` en scripts/build.py (himalayas.app ya
  anotado; hoy se suman jobgether.com y careers.sh como fuentes
  de los 2 roles nuevos, latente: no se exponen en las fichas).
  Sin idea concreta nueva que amerite aviso aparte.
- Sin errores en vivo. Aviso a Cassiel por los 2 roles nuevos
  publicados. No se modificó el sitio ni los datos en este
  monitoreo.

## 14 dic 2026 — Auditoría semanal (trabajaia.com; empleos.cassielrom.com 301 → canónico)

### 1. Visual (navegador cloud, escritorio 1920×959)
- Bien: hero y jerarquía claros, tarjetas alineadas sin cortes ni
  encimados, logos reales en /empleos/ y /plataformas/, sin imágenes
  rotas en home, /empleos/, /plataformas/, /plataformas/mercor,
  /categorias/evaluacion-en-espanol, /en/ y /en/jobs/.
- **Media (persiste desde el 7 dic):** en /plataformas/mercor la
  sección «Cómo te pagan» se sale del contenedor centrado y se pega al
  borde izquierdo a ancho completo; se ve como error de layout.
- **Media:** conversión MXN duplicada en tarjetas de home, /empleos/,
  plataforma, categoría y /en/jobs/ («$200 USD/hora (hasta ≈ $3,969
  MXN/hora)» y debajo «(≈ $3,969 MXN/hora)»).
- **Media-baja:** en /empleos/ y /en/jobs/ el panel de filtros viene
  expandido y ocupa más de una pantalla, empujando la primera vacante
  muy abajo (contradice la regla de filtros colapsados tras «Filtros»).
- Baja: glifo/icono roto antes de «Tema»/«Theme» y «Filtros» en casi
  todas las páginas; header de la home distinto al resto (selector USD,
  «Mi Mesa 0», hamburguesa junto a la nav completa); barra fija de
  búsqueda/filtros que tapa la franja superior al hacer scroll en la
  home; «Índice de pago» con media tarjeta blanca vacía; tarjetas de la
  home con iniciales en vez de logos; «Me postulé» como texto plano sin
  borde; plataformas con «0 roles abiertos» muestran botón naranja
  «Aplicar»; contraste justo del texto secundario gris sobre beige.
- **Media-baja:** en /categorias/evaluacion-en-espanol el subtítulo dice
  «$10–$50 USD/hora» y la estadística de abajo «$8–$50 USD/hora»:
  cifras inconsistentes en la misma pantalla.
- Consola: sin acceso a la consola en la herramienta; no se vieron
  errores en pantalla. No se afirma consola limpia.

### 2. Técnico (curl)
- Sin bloqueantes: home, /empleos/, /plataformas/, plataforma,
  categoría, /en/, /en/jobs/, /en/platforms/ en 200. Los 155 enlaces
  internos únicos de las 6 páginas clave en 200, ninguno roto, sin
  URLs `.html`. Sitemap válido: 284 locs, todos en trabajaia.com, los
  284 en 200, sin `.html`; `lastmod` uniforme 2026-12-14 en los 284
  (impreciso por página, persiste). robots.txt correcto (Allow: / +
  Sitemap). Assets en 200: main.css, main.js, hero.webp, favicon.svg,
  og-image.jpg y los 23 assets referenciados. 404 real verificado.
  http:// y www. redirigen 301 al canónico; /empleos sin barra 308.

### 3. Seguridad
- HTTPS correcto; cabeceras presentes: `x-content-type-options: nosniff`
  y `referrer-policy: strict-origin-when-cross-origin`.
- **Media-baja (persiste desde el 7 dic):** sin HSTS, sin CSP, sin
  X-Frame-Options/frame-ancestors, sin Permissions-Policy;
  `Access-Control-Allow-Origin: *` innecesario en el HTML. Arreglo de
  minutos vía `_headers` de Pages.
- Sin secretos expuestos (patrones de claves/tokens/passwords en HTML
  y main.js: 0 coincidencias). Enlaces externos `target="_blank"` todos
  con `rel="noopener"` (0 faltantes en las 6 páginas clave).

### 4. SEO y descubrimiento
- Título, meta description, canonical, Open Graph y hreflang
  es/en/x-default correctos en home, /empleos/, /plataformas/ y
  equivalentes EN; lang es-MX / en correctos.
- JSON-LD presente (home 7 bloques, /empleos/ 49, categoría 8) y
  JobPosting parsea, pero **media-baja:** a las fichas muestreadas les
  faltan `validThrough` y `employmentType`, y `baseSalary` falta cuando
  la paga no está publicada; eso debilita la elegibilidad/rich result
  en Google for Jobs. /plataformas/ y /en/platforms/ sin JSON-LD (baja).
  Categorías ES sin hreflang (no hay /en/categories/, consistente).
- Indexación: búsqueda `site:trabajaia.com` sin resultados en el
  buscador usado y la marca no aparece en la primera página de
  resultados para «trabajos entrenamiento IA Latinoamérica» (salen
  OpenTrain, aitrainers.jobs y Glassdoor). No prueba ausencia en
  Google, pero sí descubrimiento orgánico débil: verificar en Search
  Console. Severidad media (descubrimiento).

### 5. UX móvil vs escritorio
- **No verificado en móvil otra vez** (la ventana del navegador cloud
  no permite viewport ~390px); tercera semana con la pasada móvil
  pendiente. En escritorio no hubo desborde horizontal. Riesgo
  inferido: filtros expandidos de /empleos/ pesarán más en móvil.

### 6. Tracción y retención (vs. competencia)
- Humans Wanted hoy: «Get paid to teach AI», $40–$120+/hora, matching
  por teléfono («See my matches»), «2,500+ people applied», conteos por
  campo (Generalist 445 proyectos, Healthcare 330…) y ratings por
  plataforma. aitrainer.work: 6,205 empleos, calculadora de ganancias,
  «Get matched», empleos por país, academia y pay tracker. Ambos
  empujan matching/alertas como motor de retención; TrabajaIA sigue sin
  canal de aviso visible (la propuesta de alertas Telegram del 7 dic
  sigue sin integrar).
- Propuestas concretas (Pareto): (1) alertas de roles nuevos
  (Telegram/correo) enganchadas al sync diario — sigue siendo el hueco
  nº 1; (2) corregir la contradicción de conteo EN (ver §7) y el MXN
  duplicado, que restan confianza justo donde se decide aplicar;
  (3) «lo nuevo esta semana» visible desde la home; (4) completar
  JobPosting (validThrough/employmentType/baseSalary) para Google for
  Jobs como canal de descubrimiento gratuito.

### 7. Versión en inglés (/en/)
- /en/, /en/jobs/, /en/platforms/ y la ficha
  /en/jobs/finance-expert-mercor/ en 200, lang="en", contenido en
  inglés correcto, hreflang es/en/x-default correcto (x-default → ES)
  y el botón de aplicar EN lleva el mismo link de referido que su
  equivalente ES (verificado en la ficha Mercor: misma URL con
  referralCode). Sin frases truncadas ni errores evidentes.
- **Media:** contradicción visible de conteo: la barra superior de
  /en/ y /en/jobs/ dice «51 verified open roles» pero el hero y el
  listado dicen 17. La versión EN publica 17 fichas frente a 51 en ES:
  o se completa la paridad EN o el conteo superior debe reflejar las
  fichas EN; hoy se contradice en la misma pantalla.
- **Baja-media (persiste):** encabezado «Preguntas frecuentes» en
  español sobre el FAQ en inglés de /en/ (único español visible; el
  resto vive en comentarios HTML).

### Veredicto
Sitio sano en lo técnico (284/284 URLs en 200, sin enlaces rotos, sin
secretos, referidos ES/EN idénticos en la muestra). Accionables, ninguno
crítico: (1) conteo EN 51 vs 17 contradictorio [media], (2) «Cómo te
pagan» fuera del contenedor [media, persiste], (3) MXN duplicado en
tarjetas [media], (4) filtros expandidos en /empleos/ [media-baja],
(5) JobPosting incompleto para Google for Jobs [media-baja],
(6) cabeceras de seguridad incompletas [media-baja, persiste],
(7) descubrimiento orgánico débil / verificar Search Console [media],
(8) pasada móvil pendiente por tercera semana. Se avisa a Cassiel por
(1), (3) y (7): defectos visibles hoy y un hueco de descubrimiento.
No se modificó el sitio ni los datos; solo auditoría.

## 14 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin cambios desde la mañana y la auditoría semanal)

- Sitio en vivo sin errores (DoH Google + `curl --resolve` a
  104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor; con barra final 308 al canónico sin barra)
  y categoría /categorias/evaluacion-en-espanol (idem), todos en
  200 con título, meta description y canonical correctos;
  hreflang es/en/x-default en home, /empleos/, /plataformas/ y
  Mercor (categoría ES sin hreflang, consistente con que no hay
  /en/categories/). JSON-LD presente (home 7 bloques, /empleos/
  49, Mercor 18, categoría 8). Sitemap.xml y robots.txt en 200;
  sitemap con 284 locs. 404 real verificado
  (/no-existe-xyz-monitoreo-2026-12-14-tarde/ -> 404). Sin assets
  rotos: /main.css, /main.js, /favicon.svg, /og-image.jpg,
  /hero.webp, feed.xml, llms.txt y los logos referenciados en
  200. De 142 enlaces/assets internos únicos de las 5 páginas
  clave, 141 en 200; el restante es `/cdn-cgi/l/email-protection`
  sin el hash (protección de correo de Cloudflare en el footer,
  se decodifica con JS en el navegador; no es un enlace roto).
  La home y /empleos/ anuncian 51 vacantes/roles abiertos,
  consistente con roles.json (51 open).
- Sync de hoy (sync-log-2026-12-14.md), sin cambio desde la
  mañana: 152 roles revisados, 2 nuevos ya publicados y avisados
  (Mercor "Internet-Native Bilingual Evaluator Expert (Spanish –
  Latin America)", $25/hora, y Mercor "Mexican ChatGPT User
  (Spanish ChatGPT Specialist - AI Trainer)", $50/hora; ambas
  fichas en 200 esta tarde y presentes en el sitemap). Deploy OK
  (Cloudflare Pages). Sin commits nuevos desde la auditoría
  semanal de hoy (e8f203a).
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  todas ya evaluadas y excluidas en días anteriores por la regla
  durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva hoy que valga agregar.
- Frescura: 51 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (19 días, 3 roles) y 28
  roles fueron reverificados hoy (2026-12-14).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Persisten sin cambio los
  hallazgos ya avisados hoy en la auditoría semanal (conteo EN
  51 vs 17, MXN duplicado en tarjetas, "Cómo te pagan" fuera del
  contenedor en /plataformas/mercor, filtros expandidos en
  /empleos/, JobPosting sin validThrough/employmentType,
  cabeceras de seguridad incompletas y descubrimiento orgánico
  débil). Sin idea concreta nueva que amerite aviso aparte.
- Sin errores en vivo y sin novedad que avisar a Cassiel (los 2
  roles nuevos y los defectos de la auditoría semanal ya se
  avisaron hoy). No se modificó el sitio ni los datos en este
  monitoreo; solo se registró esta entrada.

## 15 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH Cloudflare + `curl --resolve` a
  104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor; con barra final 308 al canónico sin barra)
  y categoría /categorias/evaluacion-en-espanol (idem), todos en
  200 con título, meta description, canonical y og:title
  correctos en home. Sitemap.xml (284 locs) y robots.txt en 200;
  404 real verificado. Sin assets rotos: /main.css y /main.js en
  200. De 143 enlaces/assets internos únicos de las 5 páginas
  clave, 142 en 200/308; el restante es
  `/cdn-cgi/l/email-protection` sin el hash (protección de correo
  de Cloudflare, no es un enlace roto). La home anuncia 51
  vacantes abiertas, consistente con roles.json (51 open).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP).
- Sync de hoy (sync-log-2026-12-15.md): 155 roles revisados,
  0 nuevos para el sitio; 26 roles reverificados hoy
  (last_verified 2026-12-15). Commits del loop nocturno y del
  pipeline diario ya en el repo (671b1b9, 76918e3, 3b4decd).
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas en días anteriores por la
  regla durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva que valga agregar.
- Frescura: 51 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (20 días, 3 roles).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 15 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH Cloudflare + `curl --resolve` a
  104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor; con barra final 308 al canónico sin barra)
  y categoría /categorias/evaluacion-en-espanol, todos en 200 con
  título y canonical correctos. Sitemap.xml (284 locs) y
  robots.txt en 200; 404 real verificado. Sin assets rotos:
  /main.css, /main.js, /favicon.svg, /og-image.jpg, /hero.webp,
  feed.xml y llms.txt en 200. Los 140 enlaces/assets internos
  únicos de las 5 páginas clave responden 200/308, sin ninguno
  roto. La home anuncia 51 vacantes abiertas, consistente con
  roles.json (51 open). Cabeceras de seguridad presentes
  (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP). JSON-LD presente (home 7 bloques,
  /empleos/ 49, Mercor 18, categoría 8).
- Sync de hoy (sync-log-2026-12-15.md), sin cambio desde la
  mañana: 155 roles revisados, 0 nuevos para el sitio; 26 roles
  reverificados hoy (last_verified 2026-12-15). Sin commits
  nuevos desde el monitoreo de la mañana (671b1b9).
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas en días anteriores por la
  regla durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva que valga agregar.
- Frescura: 51 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (20 días, 3 roles).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 16 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH + `curl --resolve` a
  172.67.175.31): home, /empleos/, /plataformas/, /en/,
  plataforma Mercor (/plataformas/mercor; con barra final 308 al
  canónico sin barra), categoría
  /categorias/evaluacion-en-espanol, /areas/, /areas/medicos/ y
  una ficha de empleo, todos en 200 con título, meta description,
  canonical y og:title correctos en home. Sitemap.xml (285 locs,
  lastmod 2026-12-16) y robots.txt en 200; 404 real verificado.
  Sin assets rotos: /main.css, /favicon.svg, feed.xml y llms.txt
  en 200. Los 131 enlaces/assets internos únicos de home,
  /empleos/, /plataformas/ y /areas/ responden 200/308, sin
  ninguno roto. La home anuncia 52 vacantes abiertas, consistente
  con roles.json (52 open). Cabeceras de seguridad presentes
  (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP). JSON-LD presente en home.
- Sync de hoy (sync-log-2026-12-16.md): 158 roles revisados,
  0 nuevos para el sitio por esa vía, sin ingest/build/deploy.
  El pipeline diario de hoy (commit b720976) ya publicó 1 rol
  nuevo (Terac Video Annotators, $32/hora) y reverificó 26;
  27 roles con last_verified 2026-12-16. Ese rol nuevo ya quedó
  registrado hoy en memoria y en el panel de Notion, así que no
  amerita aviso duplicado.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas en días anteriores por la
  regla durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva que valga agregar.
- Frescura: 52 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (21 días, 3 roles).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 16 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH Cloudflare + `curl --resolve` a
  104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor) y categoría
  /categorias/evaluacion-en-espanol, todos en 200 con título y
  canonical correctos. Sitemap.xml (285 locs, lastmod 2026-12-16)
  y robots.txt en 200; 404 real verificado. Los 142 enlaces/assets
  internos únicos de las 5 páginas clave responden 200/308, sin
  ninguno roto. La home anuncia 52 vacantes abiertas, consistente
  con roles.json (52 open). Cabeceras de seguridad presentes
  (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP). JSON-LD presente (home 7 bloques,
  /empleos/ 50, Mercor 18, categoría 8).
- Sync de hoy (sync-log-2026-12-16.md), sin cambio desde la
  mañana: 158 roles revisados, 0 nuevos para el sitio por esa vía,
  sin ingest/build/deploy. El pipeline diario de hoy (commit
  b720976, sin commits nuevos desde el monitoreo de la mañana) ya
  publicó 1 rol nuevo (Terac Video Annotators, $32/hora) y
  reverificó 26; 27 roles con last_verified 2026-12-16. Ese rol
  nuevo ya quedó registrado hoy, así que no amerita aviso duplicado.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas en días anteriores por la
  regla durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva que valga agregar.
- Frescura: 52 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (21 días, 3 roles).
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 17 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH Cloudflare + `curl --resolve` a
  104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con
  título, meta description, canonical y og:title correctos en
  home. Sitemap.xml (285 locs, lastmod más reciente 2026-12-17)
  y robots.txt en 200; 404 real verificado. Sin assets rotos:
  /main.css, /favicon.svg, feed.xml y llms.txt en 200. Los 142
  enlaces/assets internos únicos de las 5 páginas clave
  responden 200/308; un timeout transitorio en
  /logos/dataannotation.png se resolvió en el reintento (200 en
  ambas IPs de Cloudflare). La home anuncia 52 vacantes abiertas,
  consistente con roles.json (52 open). Cabeceras de seguridad
  presentes (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP). JSON-LD presente en home (7 bloques).
- Sync de hoy (sync-log-2026-12-17.md): 161 roles revisados,
  0 nuevos para el sitio por esa vía, sin ingest/build/deploy.
  El pipeline diario de hoy (commit e6a4084) tampoco publicó
  roles nuevos: 0 nuevos, 27 re-verificados, 339 en cuarentena.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas en días anteriores por la
  regla durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva que valga agregar.
- Frescura: 52 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (22 días, 3 roles) y 27
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 17 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos)

- Sitio en vivo sin errores (DoH Cloudflare + `curl --resolve` a
  104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor
  (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con
  título y canonical correctos. Sitemap.xml (287 locs, lastmod más
  reciente 2026-12-17) y robots.txt en 200; 404 real verificado.
  Sin assets rotos: /main.css, /favicon.svg, feed.xml, llms.txt y
  /manifest.webmanifest en 200. Los 143 enlaces/assets internos
  únicos de las 5 páginas clave responden 200/308, ninguno roto.
  La home anuncia 52 vacantes abiertas, consistente con roles.json
  (52 open). Cabeceras de seguridad presentes (nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP).
  JSON-LD presente (home 8 bloques, /empleos/ 50, Mercor 18,
  categoría 8).
- Desde la mañana el loop de mejora desplegó y se verificó en vivo:
  manifest PWA instalable, llms.txt con vacantes, WebSite
  SearchAction/búsqueda ?q= y la guía «Cuánto pagan los trabajos
  de IA en español desde México (diciembre 2026)» (200; sitemap
  pasó de 285 a 287 locs). Sin errores derivados.
- Sync de hoy (sync-log-2026-12-17.md), sin cambio desde la
  mañana: 161 roles revisados, 0 nuevos para el sitio por esa vía,
  sin ingest/build/deploy. El pipeline diario de hoy (commit
  e6a4084) tampoco publicó roles nuevos: 0 nuevos, 27
  re-verificados, 339 en cuarentena.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas en días anteriores por la
  regla durable (sin programa de referidos / paga bajo el piso).
  Sin plataforma nueva que valga agregar.
- Frescura: 52 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (22 días, 3 roles) y 27
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 18 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin hallazgos nuevos que avisar)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con título
  y canonical correctos; home con meta description y og:title.
  Sitemap.xml (306 locs, lastmod más reciente 2026-12-18; creció
  desde 287 por las guías ES+EN del loop de mejora) y robots.txt en
  200; 404 real verificado. Sin assets rotos: /main.css,
  /favicon.svg, feed.xml, llms.txt y /manifest.webmanifest en 200.
  Los 144 enlaces/assets internos únicos de las 5 páginas clave
  responden 200/308, ninguno roto. La home anuncia 52 vacantes
  abiertas, consistente con roles.json (52 open). Cabeceras de
  seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP). JSON-LD presente
  (home 8 bloques, /empleos/ 50, Mercor 18, categoría 8;
  /plataformas/ sigue sin JSON-LD, hallazgo bajo ya registrado el
  14 dic). hreflang es/en/x-default presente en home, /empleos/ y
  /plataformas/.
- Sync de hoy (sync-log-2026-12-18.md): 167 roles revisados,
  0 nuevos para el sitio por esa vía, sin ingest/build/deploy.
  El pipeline diario de hoy (commit 8201a73) tampoco publicó roles
  nuevos: 0 nuevas, 25 re-verificadas.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano y Grayder,
  las mismas ya evaluadas y excluidas por la regla durable (sin
  programa de referidos / paga bajo el piso), más una nueva hoy:
  uTest (Localization Specialists for Subtitles, México). Ese rol
  ya fue alertado a Cassiel hoy en la revisión diaria de vacantes
  ($450/lote de 30 clips, ~$18/hora efectivos), así que no amerita
  aviso duplicado; para el sitio no conviene agregarla sin
  verificar antes programa de referidos (búsqueda rápida sin
  evidencia de uno) y encaje con la regla de referidos, pues es
  testing/localización, no entrenamiento de IA.
- Frescura: 52 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (23 días, 3 roles) y 25
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 18 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos que avisar)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con título
  y canonical correctos; home con meta description, og:title y
  hreflang es/en/x-default. Sitemap.xml (323 locs, lastmod más
  reciente 2026-12-18; creció desde 306 en la mañana por las guías
  y comparativas ES+EN del loop de mejora) y robots.txt en 200; 404
  real verificado. Sin assets rotos: /main.css, /favicon.svg,
  feed.xml, llms.txt y /manifest.webmanifest en 200. Los enlaces/
  assets internos únicos de las 5 páginas clave responden 200/308
  (150 detectados; 6 son plantillas JS `esc(...)`, no enlaces
  reales, así que 144 reales, ninguno roto). La home anuncia 52
  vacantes abiertas, consistente con roles.json (52 open).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP). JSON-LD presente
  (home 9 bloques, /empleos/ 50, /plataformas/ 2 —el hallazgo bajo
  del 14 dic de /plataformas/ sin JSON-LD ya quedó resuelto—,
  Mercor 18, categoría 8).
- Sync de hoy (sync-log-2026-12-18.md), sin cambio desde la
  mañana: 167 roles revisados, 0 nuevos para el sitio por esa vía,
  sin ingest/build/deploy. El pipeline diario de hoy (commit
  8201a73) tampoco publicó roles nuevos: 0 nuevas, 25
  re-verificadas.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano, Grayder y
  uTest, las mismas ya evaluadas en la mañana y excluidas por la
  regla durable (sin programa de referidos / paga bajo el piso;
  uTest ya alertado a Cassiel hoy por la revisión diaria y sin
  evidencia de referidos). Sin plataforma nueva que valga agregar.
- Frescura: 52 roles abiertos, ninguno con last_verified mayor
  a 30 días; el más viejo es 2026-11-25 (23 días, 3 roles) y 25
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 19 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 4 roles nuevos ya alertados)

- Sitio en vivo sin errores (DoH Cloudflare: 172.67.175.31 y
  104.21.56.5; `curl --resolve` a 172.67.175.31): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con título
  correcto; home con canonical, hreflang es/en/x-default y 9 bloques
  JSON-LD. Sitemap.xml (382 locs, lastmod más reciente 2026-12-19;
  creció desde 323 ayer por las guías ES+EN del loop de mejora) y
  robots.txt en 200; 404 real verificado. Sin assets rotos:
  /main.css, /favicon.svg, feed.xml, llms.txt y
  /manifest.webmanifest en 200. De los 148 enlaces/assets internos
  únicos de las 5 páginas clave, todos responden 200/308 salvo
  /cdn-cgi/l/email-protection sin fragmento (ofuscación de correo de
  Cloudflare; con su #hash es el enlace mailto normal, no está roto).
  La home anuncia 56 vacantes abiertas, consistente con roles.json
  (56 open). Cabeceras de seguridad presentes (nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP).
  JSON-LD presente (home 9 bloques, /empleos/ 54, /plataformas/ 2,
  Mercor 21, categoría 9).
- Sync de hoy (sync-log-2026-12-19.md): 175 roles revisados,
  4 nuevos publicados con ingest/build/deploy OK y commit+push
  (e6c949f): Mercor Reviewer: AI Agent Evaluation ($70/hora),
  Auditor: AI Agent Evaluation ($80/hora) y Quality Lead: AI Agent
  Evaluation ($80/hora, listón alto), más Alignerr Voice Talent -
  Spanish (Mexico). Los 4 están en roles.json como open y ya fueron
  alertados a Cassiel hoy en la revisión diaria de vacantes
  (run-log-2026-12-19.md), así que no amerita aviso duplicado.
  Alignerr AI Voice Trainer - Spanish quedó fuera por URL http
  (no https), ya anotado en el sync.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano, Grayder y
  uTest, las mismas ya evaluadas y excluidas por la regla durable
  (sin programa de referidos / paga bajo el piso; uTest ya alertado
  ayer por la revisión diaria y sin evidencia de referidos). Sin
  plataforma nueva que valga agregar.
- Frescura: 56 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (24 días, 3 roles) y 29
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados
  en la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel (los roles
  nuevos ya se alertaron por la revisión diaria). No se modificó
  el sitio ni los datos en este monitoreo; solo se registró esta
  entrada.

## 19 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin hallazgos nuevos que avisar)

- Sitio en vivo sin errores (DoH Cloudflare y Google: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con título
  correcto; home con canonical, meta description, og:title,
  hreflang es/en/x-default y 9 bloques JSON-LD (/empleos/ 54,
  /plataformas/ 2, Mercor 21, categoría 9). Sitemap.xml (389 locs,
  lastmod más reciente 2026-12-19; creció desde 382 en la mañana por
  las piezas de distribución del loop de mejora) y robots.txt en
  200; 404 real verificado. Sin assets rotos: /main.css,
  /favicon.svg, feed.xml, llms.txt y /manifest.webmanifest en 200.
  De los 149 enlaces/assets internos únicos de las 5 páginas clave,
  todos responden 200/308 salvo /cdn-cgi/l/email-protection sin
  fragmento (ofuscación de correo de Cloudflare; con su #hash es el
  enlace mailto normal, no está roto). La home anuncia 56 vacantes
  abiertas, consistente con roles.json (56 open). Cabeceras de
  seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP). Escaneo local de las
  394 páginas HTML: ninguna sin title, meta description, canonical
  ni h1.
- Sync de hoy (sync-log-2026-12-19.md), sin cambio desde la mañana:
  175 roles revisados, 4 nuevos publicados (Mercor Reviewer
  $70/hora, Auditor $80/hora y Quality Lead $80/hora de AI Agent
  Evaluation, más Alignerr Voice Talent - Spanish (Mexico)
  $40–$80/hora), los 4 open en roles.json y ya alertados a Cassiel
  hoy en la revisión diaria de vacantes, así que no amerita aviso
  duplicado.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano, Grayder y
  uTest, las mismas ya evaluadas y excluidas por la regla durable
  (sin programa de referidos / paga bajo el piso; uTest ya alertado
  por la revisión diaria y sin evidencia de referidos). Sin
  plataforma nueva que valga agregar.
- Frescura: 56 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (24 días, 3 roles) y 29
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta tarde. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados en
  la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel (los roles
  nuevos ya se alertaron por la revisión diaria). No se modificó el
  sitio ni los datos en este monitoreo; solo se registró esta
  entrada.

## 20 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin novedad que avisar)

- Sitio en vivo sin errores (DoH Cloudflare y Google: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y /en/, todos en 200 con título
  correcto; canonical, meta description, og:title y JSON-LD presentes
  (home 9 bloques, /empleos/ 75, /plataformas/ 2, Mercor 21,
  categoría 9; hreflang es/en/x-default en home, /empleos/,
  /plataformas/ y Mercor). Sitemap.xml (497 locs, lastmod más
  reciente 2026-12-20; creció desde 389 ayer por el desbloqueo de
  AnyoneAI y las piezas del loop) y robots.txt en 200; 404 real
  verificado. Sin assets rotos: /main.css, /favicon.svg, feed.xml,
  llms.txt y /manifest.webmanifest en 200. De los 172 enlaces/assets
  internos únicos de las 5 páginas clave, todos responden 200/308
  salvo /cdn-cgi/l/email-protection sin fragmento (ofuscación de
  correo de Cloudflare; con su #hash es el enlace mailto normal, no
  está roto). La home anuncia 77 vacantes abiertas, consistente con
  roles.json (77 open) más 55 de Empleos LATAM. Cabeceras de
  seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP). Escaneo local de las
  500 páginas HTML: ninguna sin title, meta description, canonical
  ni h1.
- Sync de hoy (sync-log-2026-12-20.md): 178 roles revisados, 0
  nuevos para el sitio; sin ingest, build ni deploy por el sync
  (tasas ya con fecha 2026-12-20).
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano, Grayder y
  uTest, las mismas ya evaluadas y excluidas por la regla durable
  (sin programa de referidos / paga bajo el piso), más una nueva:
  Your Personal AI | Spanish Linguist: AI Training Contributor
  (Mexico), $15–43/hora, México elegible, publicado 19 dic. Ya fue
  alertado a Cassiel hoy en la revisión diaria de vacantes
  (seen_vacancies.json: "ALERTADO 20 Dic 2026"), así que no amerita
  aviso duplicado; para el sitio no se agrega sin evidencia de
  programa de referidos, por la regla durable.
- Frescura: 77 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (25 días, 3 roles) y 46
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos esta mañana. Sin idea concreta nueva que
  amerite aviso aparte; persisten los hallazgos ya registrados en
  la auditoría semanal del 14 dic.
- Sin errores en vivo y sin novedad que avisar a Cassiel (el rol
  nuevo de Your Personal AI ya se alertó por la revisión diaria).
  No se modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 20 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedad que avisar)

- Sitio en vivo sin errores (DoH Cloudflare y Google: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol, /en/ y la nueva
  /detector-estafas/, todos en 200 con título correcto; canonical,
  meta description y og:title presentes en las páginas clave,
  hreflang es/en/x-default donde hay equivalente EN. JSON-LD más
  ligero que en la mañana (home 3 bloques, /empleos/ 1, Mercor 2)
  tras el ajuste del loop de hoy (JobPosting solo en ficha, ItemList
  en listado). Sitemap.xml en 200 con 502 locs (497 en la mañana) y
  lastmod más reciente 2026-12-20; robots.txt en 200; 404 real
  verificado. Sin assets rotos: /main.css, /favicon.svg, feed.xml,
  llms.txt y /manifest.webmanifest en 200. De los 201 enlaces/assets
  internos únicos de las páginas clave, todos responden 200/308
  salvo /cdn-cgi/l/email-protection sin fragmento (ofuscación de
  correo de Cloudflare, no está roto). La home anuncia 77 vacantes,
  consistente con roles.json (77 open). Cabeceras de seguridad
  presentes (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP). Escaneo local de las 507 páginas HTML:
  ninguna sin title, meta description, canonical ni h1.
- Sync de hoy (sync-log-2026-12-20.md): 178 roles revisados, 0
  nuevos para el sitio; sin ingest, build ni deploy por el sync.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2 roles), Lilt, Rise Data Labs, Sovrano, Grayder,
  uTest y Your Personal AI (Spanish Linguist, México, $15–43/hora),
  las mismas ya evaluadas esta mañana: excluidas por la regla
  durable (sin programa de referidos evidenciado / paga bajo el
  piso) y el rol de Your Personal AI ya alertado a Cassiel en la
  revisión diaria. Ninguna nueva que valga agregar esta tarde.
- Frescura: 77 roles abiertos, ninguno con last_verified mayor a
  30 días; el más viejo es 2026-11-25 (25 días, 3 roles) y 46
  fueron verificados hoy.
- Mejoras: sin enlaces rotos, sin roles desactualizados y sin
  huecos de SEO nuevos. Idea menor para el loop, sin aviso aparte:
  las 10 páginas de /categorias/ no llevan JSON-LD (ItemList como
  en /empleos/ les daría paridad; hreflang no aplica, no hay
  equivalente EN de categorías).
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 21 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin novedad que avisar)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5, 172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/, /plataformas/, plataforma Mercor, categoría /categorias/evaluacion-en-espanol, /en/, /contratando/ y /descubre/ en 200; títulos, canonical, meta description, og:title y h1 presentes; JSON-LD en home (3), /empleos/ (1), /plataformas/ (2), Mercor (2), /en/ (2), /contratando/ (1), /descubre/ (1); hreflang es/en/x-default en páginas con equivalente EN.
- Enlaces internos: 234 únicos verificados 200/308, sin rotos salvo /cdn-cgi/* (skip email protection). Assets /main.css, /favicon.svg, /feed.xml, /llms.txt, /manifest.webmanifest en 200. Sitemap 530 locs lastmod 2026-12-21; robots en 200; 404 real verificado.
- Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP).
- Frescura: 79 roles abiertos en roles.json, 47 verificados hoy 2026-12-21, el más antiguo 2026-11-25 (dentro de 30 días). Home anuncia 79 vacantes, consistente.
- Sync de hoy: 2 roles nuevos Mercor (Small-Business Marketer $80/h y Bookkeeper $105/h) agregados, ya alertados a Cassiel hoy (seen_vacancies.json: ALERTADO 21 Dic 2026); sin despliegue adicional requerido.
- Plataformas marcadas como no en platforms.json: RWS TrainAI, Lilt, Rise Data Labs (excluidas por regla durable sin programa de referidos), Sovrano, Grayder, uTest y Your Personal AI (ya alertadas hoy las variantes Social Media Marketer $48-100/h y Spanish Linguist $15-43/h). Sin plataforma nueva que valga agregar.
- SEO/Mejoras: no se detectan enlaces rotos ni roles desactualizados; categorías sin JSON-LD (paridad con /empleos/) sin equivalente EN; sin idea concreta nueva que amerite aviso aparte.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se modificó el sitio ni los datos en este monitoreo; solo se registró esta entrada.

## 21 dic 2026 — Auditoría semanal (trabajaia.com; empleos.cassielrom.com 301 → canónico)

### 1. Visual (navegador cloud, escritorio 1920×959, tema oscuro, 17 vistas)
- Bien: jerarquía clara, tarjetas legibles sin encimados ni desborde
  horizontal, logos reales o mosaico de iniciales sin imágenes rotas en
  home, /empleos/, /plataformas/, /plataformas/mercor/,
  /categorias/evaluacion-en-espanol/, /en/, /en/jobs/, /en/platforms/ y
  ficha EN. Categoría es la mejor primera pantalla (primera vacante sin
  scroll en escritorio).
- **Crítica:** /empleos/ anuncia «79 roles abiertos y elegibles desde
  México» pero 12 tarjetas dicen «Remoto · Perú/Ecuador/Colombia/
  Argentina» (3 por país, verificado también por curl): la promesa de
  elegibilidad contradice las propias tarjetas. O el titular pasa a
  México/LATAM con país por tarjeta, o esos 12 salen del conteo MX.
- **Media:** ninguna vacante visible sin scroll en home ni en
  /empleos/ (ES y EN): hero de pantalla completa con mitad derecha
  vacía + filtros expandidos ocupan más de una pantalla; barra
  sticky de búsqueda/filtros persiste hasta FAQ/footer.
- **Media:** frescura contradictoria en home («Tablero revisado el 21
  de diciembre» junto a tarjetas verificadas 25/30 nov); /plataformas/
  dice «Todas las plataformas activas» con 15 de 22 en «0 roles» y
  botón «Aplicar» activo sin roles; hero de /plataformas/mercor/
  desbalanceado y su paga se contradice en la misma página
  (encabezado $20–200/hora, FAQ/meta $40–150/hora).
- Baja: «Destacadas: Página 1 de 14» = todo el tablero (79) diluye el
  concepto; errata «Mechnical Engineering» en tarjeta y ficha; títulos
  duplicados por país; iconos guardar/comparar y enlaces de
  compartir/footer ~20–32 px, justos para dedo.
- Consola: no accesible en la herramienta; no se afirma consola limpia.

### 2. Técnico (curl)
- Sin bloqueantes: home, /empleos/, /plataformas/, plataforma Mercor,
  categoría, /en/, /en/jobs/, /en/platforms/, /contratando/ y
  /descubre/ en 200; empleos.cassielrom.com, http:// y www. redirigen
  al canónico; 404 real verificado. Sitemap válido: 530 locs (157 en
  /en/), sin URLs `.html`, los 530 en 200, lastmod 2026-11-25 a
  2026-12-21 (18 valores, ya no uniforme). robots.txt correcto
  (Allow: / + Sitemap). Assets en 200: main.css, main.js, hero.webp,
  favicon.svg, og-image.jpg, feed.xml, llms.txt, manifest y los 20
  logos referenciados. De 304 enlaces/assets internos únicos de las
  páginas clave, sin rotos reales (solo plantillas JS `esc(...)` y
  /cdn-cgi/l/email-protection, ofuscación de Cloudflare).
- Baja: home y /empleos/ pesan ~271 KB de HTML cada una; conviene
  vigilar peso al crecer el tablero.

### 3. Seguridad
- HTTPS correcto. Cabeceras presentes (mejora desde el 14 dic):
  `x-content-type-options: nosniff`, `X-Frame-Options: DENY`,
  `referrer-policy: strict-origin-when-cross-origin`,
  `Permissions-Policy` restrictiva y `Cross-Origin-Opener-Policy:
  same-origin`.
- **Media-baja (persiste):** sin HSTS ni CSP;
  `Access-Control-Allow-Origin: *` innecesario en el HTML. Arreglo de
  minutos vía `_headers` de Pages.
- Sin secretos expuestos (patrones de claves/tokens/passwords en HTML
  clave y main.js: 0). Enlaces externos `target="_blank"` todos con
  `rel="noopener"` (0 faltantes en las 10 páginas clave).

### 4. SEO y descubrimiento
- Título, meta description, canonical, Open Graph, lang (es-MX/en) y
  hreflang es/en/x-default correctos donde hay equivalente EN;
  escaneo local de 535 HTML: ninguno sin title, description,
  canonical ni h1. JSON-LD parsea (home 3, /empleos/ 1 CollectionPage,
  /plataformas/ 2, Mercor 2, /en/ 2).
- **Media-baja (persiste):** JobPosting de la ficha muestreada sin
  `validThrough` ni `employmentType` (sí baseSalary, datePosted y
  applicantLocationRequirements MX): debilita Google for Jobs.
  Categorías sin JSON-LD ni hreflang (sin equivalente EN, consistente).
- Indexación (mejora vs 14 dic): `site:trabajaia.com` ya devuelve
  guías y fichas rastreadas hace horas/días en el buscador usado.
  Sigue sin probarse posición en Google; verificar en Search Console
  el lunes contra la semana anterior.

### 5. UX móvil vs escritorio
- **No verificado en móvil otra vez:** la ventana cloud no permite
  viewport ~390 px; no se afirma nada de móvil (primera vacante,
  desbordes, filtros colapsados). En escritorio los filtros vienen
  expandidos y empujan la primera vacante bajo el fold, lo que en
  móvil pesaría más si se repite. La pasada móvil sigue pendiente y
  es el hueco de verificación más viejo de esta auditoría.

### 6. Tracción y retención (vs. competencia)
- Humans Wanted (21 dic): 11,672 proyectos de 124 plataformas,
  matching por entrevista de 3 min, un correo semanal con matches,
  alertas Telegram por palabra clave/profesión/país y páginas por
  país («710 proyectos nombran México», cómo paga cada plataforma en
  México). Su motor es alerta + matching, no el listado.
- Propuestas concretas (Pareto): (1) arreglar la contradicción de
  elegibilidad/conteo (§1/§7), que resta confianza justo donde se
  decide aplicar; (2) alertas de roles nuevos (correo ya capturado
  vía Buttondown, digest #1 pendiente de prueba; Telegram sigue sin
  integrar) enganchadas al sync diario; (3) página «cómo te pagan
  desde México» por plataforma, adaptando el formato país de la
  competencia con datos propios verificados; (4) completar
  JobPosting (validThrough/employmentType) para Google for Jobs.

### 7. Versión en inglés (/en/)
- /en/, /en/jobs/, /en/platforms/ y fichas EN en 200, lang="en",
  hreflang es/en/x-default correcto (x-default → ES) y el botón de
  aplicar EN lleva el mismo link de referido que su equivalente ES
  (verificado en ficha Mercor: misma URL con referralCode).
- **Crítica (persiste, creció):** ES publica 79 roles y EN 49 con la
  misma promesa «eligible from Mexico» (AnyoneAI 36→15, Mercor
  21→13); la ficha EN además filtra «76 of 79 AI roles with a
  referral link», contradiciendo el 49 de /en/jobs/. /en/ no muestra
  total ni barra de estadísticas (la ES sí) y sus destacadas son
  6 frente a 79 en ES.
- **Media:** español mezclado en ficha EN («More roles for you in
  México», «$350/hora», «Evaluación generalista» junto a «$350/hr» en
  la misma página; verificado también por curl en ficha Mercor EN);
  rango Mercor cambia por idioma ($20–200 ES, $25–200 EN). Baja:
  filtros duplicados por capitalización («Generalist Evaluation» /
  «Generalist evaluation»), «Privacy (ES)» en footer EN.

### Veredicto
Técnicamente sano (530/530 URLs en 200, sin enlaces rotos, sin
secretos, cabeceras mejoradas, indexación ya visible), pero con tres
contradicciones visibles que sí ameritan aviso a Cassiel: (1) 12
tarjetas de Perú/Ecuador/Colombia/Argentina dentro de «79 elegibles
desde México» [crítica], (2) paridad EN 49 vs 79 y fuga del «76 of
79» en fichas EN [crítica], (3) español mezclado y rangos Mercor
inconsistentes por página/idioma [media]. Persisten sin cambio:
primera vacante bajo el fold en home/empleos, HSTS/CSP ausentes,
JobPosting incompleto y pasada móvil ~390 px sin verificar. No se
modificó el sitio ni los datos; solo auditoría.

## 21 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedad que avisar)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor, 308 desde
  la URL con barra final → 200), categoría
  /categorias/evaluacion-en-espanol (308 → 200), /en/, /en/jobs/,
  /contratando/ y /descubre/ en 200 con título correcto; canonical,
  meta description y hreflang es/en/x-default presentes en
  /empleos/. Sitemap.xml en 200 con 531 locs y lastmod más reciente
  2026-12-21; robots.txt en 200; 404 real verificado. Sin assets
  rotos: /main.css, /favicon.svg, /feed.xml, /llms.txt y
  /manifest.webmanifest en 200. De los 169 enlaces/assets internos
  únicos de las páginas clave, ninguno roto (todos 200/308,
  excluidos /cdn-cgi/* y plantillas JS). Cabeceras de seguridad
  presentes (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP); persisten sin HSTS/CSP y con
  `Access-Control-Allow-Origin: *`, ya registrados en la auditoría
  semanal de hoy.
- Conteo consistente tras los cambios de la tarde: 78 roles abiertos
  en roles.json y en vivo (home y /empleos/ anuncian 78; 1 cerrado
  hoy: Terac «Video Annotators», ficha histórica). La contradicción
  de elegibilidad señalada en la auditoría semanal ya está aclarada
  en vivo: «66 de 78 vacantes abiertas en este listado figuran como
  elegibles desde México» (las 12 restantes son Perú/Ecuador/
  Colombia/Argentina, 3 por país); /en/jobs/ anuncia 48 de 48
  elegibles desde México. La brecha de paridad EN (48 frente a 66
  elegibles en ES) persiste y ya quedó registrada hoy; no es
  novedad de esta tarde.
- Sync de hoy (sync-log-2026-12-21.md): 184 roles revisados, 2
  nuevos Mercor agregados y desplegados (Small-Business Marketer y
  Small-Business Bookkeeper), ya alertados a Cassiel hoy; sin roles
  nuevos sin avisar.
- Plataformas que el sync marcó "no está en platforms.json":
  RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano, Grayder, uTest y
  Your Personal AI (2), las mismas ya evaluadas esta mañana:
  RWS/Lilt/Rise excluidas por la regla durable (sin programa de
  referidos) y los roles de Your Personal AI ya alertados hoy.
  Ninguna nueva que valga agregar esta tarde.
- Frescura: 48 de los 78 roles abiertos verificados hoy
  2026-12-21; el más antiguo, 2026-11-25 (26 días, dentro de 30).
  Sin roles desactualizados ni enlaces rotos; huecos de SEO ya
  conocidos (categorías sin JSON-LD, JobPosting sin
  validThrough/employmentType) sin cambio desde la auditoría
  semanal de hoy.
- Sin errores en vivo y sin novedad que avisar a Cassiel. No se
  modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 22 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 1 plataforma a evaluar)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor y categoría
  /categorias/evaluacion-en-espanol (308 desde barra final → 200),
  /en/ y /en/jobs/ en 200 con título correcto; sitemap.xml 200 con
  531 locs y lastmod más reciente 2026-12-22; robots.txt, /main.css,
  /favicon.svg, /feed.xml, /llms.txt y /manifest.webmanifest en 200;
  404 real verificado. De 245 enlaces/assets internos únicos de las
  páginas clave, ninguno roto (todos 200/308). Cabeceras de seguridad
  presentes (nosniff, X-Frame-Options DENY, Referrer-Policy,
  Permissions-Policy, COOP); persisten sin HSTS/CSP, ya registrado.
- Conteo consistente: 78 roles abiertos en roles.json y en vivo
  (home: «66 de 78 vacantes abiertas… elegibles desde México» y
  «75 de 78 vacantes IA con enlace de referido», tablero revisado
  22 dic; /en/jobs/ 48 de 48 elegibles desde México; brecha de
  paridad EN ya registrada, sin cambio).
- Sync de hoy (sync-log-2026-12-22.md): 192 roles revisados, 0
  nuevos publicables, sin ingest/build/deploy. Frescura: 46 de 78
  abiertos verificados hoy 2026-12-22; el más antiguo 2026-11-25
  (27 días, dentro de 30). Sin roles desactualizados.
- Plataformas que el sync marcó "no está en platforms.json":
  Your Personal AI (7 roles), RWS TrainAI (2), Lilt, Rise Data Labs,
  Sovrano, Grayder y uTest (1 c/u). RWS/Lilt/Rise siguen excluidas
  por la regla durable (sin programa de referidos). **Novedad:**
  Your Personal AI pasó de 2 roles bloqueados ayer a 7 hoy
  (Spanish Linguist México, Social Media Marketer, Advertising
  Professional, SEO Specialist, Marketing Manager, Marketing
  Analyst, Accountant) bloqueados solo por no estar la plataforma
  en platforms.json; si su cuenta YPAI tiene link de referido,
  agregarla desbloquearía hasta 7 vacantes de una vez. Sovrano,
  Grayder y uTest: 1 rol c/u, sin referido verificado, no ameritan
  alta por ahora.
- Huecos de SEO ya conocidos sin cambio (categorías sin JSON-LD,
  JobPosting sin validThrough/employmentType). No se modificó el
  sitio ni los datos en este monitoreo; solo se registró esta
  entrada.

## 22 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedad vs. mañana)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol, /en/ y /en/jobs/ en 200 con
  título correcto; sitemap.xml 200 con 531 locs y lastmod más
  reciente 2026-12-22; robots.txt, /main.css, /favicon.svg,
  /feed.xml, /llms.txt y /manifest.webmanifest en 200; 404 real
  verificado. De 184 enlaces/assets internos únicos de las páginas
  clave, ninguno roto (todos 200/308, excluidos /cdn-cgi/* y
  plantillas JS). Cabeceras de seguridad presentes (nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP);
  persisten sin HSTS/CSP y con `Access-Control-Allow-Origin: *`,
  ya registrados.
- Conteo consistente con la mañana: 78 roles abiertos en
  roles.json y en vivo (home: «66 de 78 vacantes abiertas… elegibles
  desde México», «75 de 78 vacantes IA con enlace de referido»,
  tablero revisado el 22 de diciembre de 2026; /en/jobs/ 48 de 48
  elegibles desde México; brecha de paridad EN ya registrada, sin
  cambio). Los 3 sin referido siguen siendo TELUS×2 y Outlier×1,
  ya conocidos.
- Sync de hoy (sync-log-2026-12-22.md, mismo de la mañana): 192
  roles revisados, 0 nuevos publicables. Frescura: 46 de 78
  abiertos verificados hoy 2026-12-22; el más antiguo 2026-11-25
  (27 días, dentro de 30). Sin roles desactualizados.
- Plataformas que el sync marcó "no está en platforms.json" (14):
  Your Personal AI (7), RWS TrainAI (2), Lilt, Rise Data Labs,
  Sovrano, Grayder y uTest (1 c/u) — mismas de la mañana.
  RWS/Lilt/Rise siguen excluidas por la regla durable (sin programa
  de referidos); la oportunidad de agregar Your Personal AI (7
  roles bloqueados solo por el alta de la plataforma, si hay link
  de referido) ya quedó señalada en el monitoreo de hoy ~09:30, sin
  novedad esta tarde. Sovrano/Grayder/uTest sin referido
  verificado, no ameritan alta por ahora.
- Verificado de paso: la caja «En corto» (key-points) ya es
  visible en vivo en guías ES (Mercor y comparativa de pagas, 200),
  no solo CSS.
- Huecos de SEO ya conocidos sin cambio (categorías sin JSON-LD,
  JobPosting sin validThrough/employmentType). Sin errores en vivo
  y sin novedad que avisar a Cassiel. No se modificó el sitio ni
  los datos en este monitoreo; solo se registró esta entrada.

## 23 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 2 novedades a evaluar)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-en-espanol en 200 con título correcto
  (308 desde barra final en plataforma/categoría); /en/ y /en/jobs/
  en 200; sitemap.xml 200 con 568 locs y lastmod más reciente
  2026-12-23 (ayer 531); robots.txt, /main.css, /favicon.svg,
  /feed.xml, /llms.txt y /manifest.webmanifest en 200; 404 real
  verificado. De 222 enlaces/assets internos únicos de las páginas
  clave, ninguno roto (todos 200/308, excluidos /cdn-cgi/* y
  plantillas JS). Cabeceras de seguridad presentes (nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP);
  persisten sin HSTS/CSP y con `Access-Control-Allow-Origin: *`,
  ya registrados.
- Conteo consistente y creció: 115 roles abiertos en roles.json y
  en vivo (home: «103 de 115 vacantes abiertas… elegibles desde
  México», «112 de 115 vacantes IA con enlace de referido», tablero
  revisado el 23 de diciembre de 2026), tras el pipeline diario de
  hoy (+37 Alignerr con referido, commit b89f9e1); ayer eran 78.
  Frescura: 81 de 115 abiertos verificados hoy 2026-12-23; el más
  antiguo, 2026-11-25 (28 días, dentro de 30 pero a 2 días del
  límite: 3 roles en esa fecha — TELUS QA Rater, micro1 Spanish
  Bilingual Expert y Mercor Mexican Spanish Linguistic Expert —
  conviene re-verificarlos esta semana).
- Sync de hoy (sync-log-2026-12-23.md): 199 roles revisados, 0
  nuevos publicables para el sitio, sin ingest/build/deploy por
  esa vía (el crecimiento vino del pipeline Alignerr).
- Plataformas que el sync marcó "no está en platforms.json" (16):
  Your Personal AI (9), RWS TrainAI (2), Lilt, Rise Data Labs,
  Sovrano, Grayder y uTest (1 c/u). RWS/Lilt/Rise siguen excluidas
  por la regla durable (sin programa de referidos). **Novedad:**
  Your Personal AI subió de 7 roles bloqueados ayer a 9 hoy
  (se sumaron Linux Desktop User y Brand Strategist; los otros 7:
  Spanish Linguist México, Social Media Marketer, Advertising
  Professional, SEO Specialist, Marketing Manager, Marketing
  Analyst, Accountant), bloqueados solo por no estar la plataforma
  en platforms.json; si su cuenta YPAI tiene link de referido,
  agregarla desbloquearía hasta 9 vacantes de una vez.
  Sovrano/Grayder/uTest sin referido verificado, no ameritan alta
  por ahora.
- **Brecha de paridad EN se ensanchó:** /en/jobs/ sigue anunciando
  48 de 48 elegibles desde México frente a 103 elegibles en ES
  (ayer 48 vs 66); el lote Alignerr de hoy no entró a EN. Ya estaba
  registrada, pero la diferencia casi se duplicó en un día.
- Huecos de SEO ya conocidos sin cambio (categorías sin JSON-LD,
  JobPosting sin validThrough/employmentType; 3 de 116 fichas sin
  JobPosting). No se modificó el sitio ni los datos en este
  monitoreo; solo se registró esta entrada.

## 23 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; YPAI ya entró)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-en-espanol en 200 con título correcto; /en/
  y /en/jobs/ en 200; sitemap.xml 200 con 584 locs y lastmod más
  reciente 2026-12-23 (esta mañana 568); robots.txt, /main.css,
  /favicon.svg, /feed.xml, /llms.txt y /manifest.webmanifest en 200;
  404 real verificado. De 246 enlaces/assets internos únicos de las
  páginas clave, ninguno roto (todos 200/308, excluidos /cdn-cgi/* y
  plantillas JS). Cabeceras de seguridad presentes (nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP);
  persisten sin HSTS/CSP y con `Access-Control-Allow-Origin: *`, ya
  registrados.
- Conteo consistente y creció vs. la mañana: 124 roles abiertos en
  roles.json y en vivo (home: «112 de 124 vacantes abiertas…
  elegibles desde México», «121 de 124 vacantes IA con enlace de
  referido», tablero revisado el 23 de diciembre de 2026); esta
  mañana eran 115. Frescura: 83 de 124 abiertos verificados hoy
  2026-12-23; el más antiguo sigue 2026-11-25 (28 días, dentro de 30
  pero a 2 días del límite: TELUS QA Rater, micro1 Spanish Bilingual
  Expert y Mercor Mexican Spanish Linguistic Expert — conviene
  re-verificarlos esta semana, ya señalado esta mañana).
- Sync de hoy (sync-log-2026-12-23.md, versión final del día): 199
  roles revisados, **7 nuevos publicados** (todos Your Personal AI:
  Spanish Linguist México, Social Media Marketer, Advertising
  Professional, SEO Specialist, Marketing Manager, Marketing Analyst
  y Accountant), con ingest y deploy OK según el log. Con los 2 que
  ya entraron antes hoy (Linux Desktop User y Brand Strategist),
  YPAI suma 9 vacantes abiertas y ya está en platforms.json: la
  novedad de esta mañana (9 roles bloqueados por falta de alta de
  plataforma) quedó resuelta hoy mismo.
- Plataformas que el sync aún marcó "no está en platforms.json"
  (7): RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano, Grayder y
  uTest (1 c/u). RWS/Lilt/Rise siguen excluidas por la regla durable
  (sin programa de referidos); Sovrano/Grayder/uTest sin referido
  verificado, no ameritan alta por ahora. Sin plataformas nuevas que
  convenga agregar esta tarde.
- Brecha de paridad EN sin cambio desde la mañana y ya señalada:
  /en/jobs/ anuncia 48 de 48 elegibles desde México frente a 112
  elegibles en ES; ni el lote Alignerr ni los 9 de YPAI entraron a EN.
- Huecos de SEO ya conocidos sin cambio (categorías sin JSON-LD,
  JobPosting sin validThrough/employmentType). Sin errores en vivo y
  sin novedad nueva que avisar a Cassiel (lo de YPAI ya se cargó hoy
  con su referido). No se modificó el sitio ni los datos en este
  monitoreo; solo se registró esta entrada.

## 24 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 1 rol nuevo)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y la ficha nueva de Alignerr en
  200 con título correcto; /en/ y /en/jobs/ en 200; sitemap.xml 200
  con 595 locs y lastmod más reciente 2026-12-24 (ayer 584);
  robots.txt, /main.css, /favicon.svg, /feed.xml, /llms.txt y
  /manifest.webmanifest en 200; 404 real verificado. De 237
  enlaces/assets internos únicos de las páginas clave, ninguno roto
  (todos 200/3xx, excluidos /cdn-cgi/* y plantillas JS). Cabeceras
  de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin
  HSTS/CSP y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo consistente y creció vs. ayer: 125 roles abiertos en
  roles.json y en vivo (home: «113 de 125 vacantes abiertas…
  elegibles desde México», «122 de 125 vacantes IA con enlace de
  referido», tablero revisado el 24 de diciembre de 2026); ayer
  eran 124. Frescura: 81 de 125 abiertos verificados hoy
  2026-12-24; el más antiguo sigue 2026-11-25, ahora a 29 días —
  a 1 día del límite de 30 (3 roles: TELUS QA Rater, micro1
  Spanish Bilingual Expert y Mercor Mexican Spanish Linguistic
  Expert). Re-verificarlos hoy/mañana antes de que cumplan 30 días.
- Sync de hoy (sync-log-2026-12-24.md): 210 roles revisados, **1
  nuevo publicado**: Alignerr | Finance Analyst (Spanish Fluency
  Required), $25–$80/hora, dificultad alta, elegible desde México,
  ficha viva en /empleos/finance-analyst-spanish-fluency-required-alignerr/;
  ingest y deploy OK según el log.
- Plataformas que el sync marcó "no está en platforms.json" (7,
  mismas que ayer por la tarde): RWS TrainAI (2), Lilt, Rise Data
  Labs, Sovrano, Grayder y uTest (1 c/u). RWS/Lilt/Rise siguen
  excluidas por la regla durable (sin programa de referidos);
  Sovrano/Grayder/uTest sin referido verificado. Sin plataformas
  nuevas que convenga agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 113 elegibles en ES; el rol
  nuevo de Alignerr tampoco entró a EN.
- Huecos de SEO ya conocidos sin cambio (categoría sin JSON-LD;
  JobPosting de la ficha nueva sin validThrough/employmentType).
  No se modificó el sitio ni los datos en este monitoreo; solo se
  registró esta entrada.

## 24 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedad nueva)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y la ficha de Alignerr en 200 con
  título correcto; /en/ y /en/jobs/ en 200; sitemap.xml 200 con 598
  locs y lastmod más reciente 2026-12-24 (esta mañana 595);
  robots.txt, /main.css, /favicon.svg, /feed.xml, /llms.txt y
  /manifest.webmanifest en 200; 404 real verificado. De 236
  enlaces/assets internos únicos de las páginas clave, ninguno roto
  (todos 2xx/3xx, excluidos /cdn-cgi/* y plantillas JS). Cabeceras
  de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin
  HSTS/CSP y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo consistente y sin cambio vs. la mañana: 125 roles abiertos
  en roles.json y en vivo (home: «113 de 125 vacantes abiertas…
  elegibles desde México», «122 de 125 vacantes IA con enlace de
  referido», tablero revisado el 24 de diciembre de 2026).
  Frescura: 81 de 125 abiertos verificados hoy 2026-12-24; el más
  antiguo sigue 2026-11-25 (29 días — 3 roles: TELUS QA Rater,
  micro1 Spanish Bilingual Expert y Mercor Mexican Spanish
  Linguistic Expert), mañana cumplen 30 días: re-verificarlos
  mañana a más tardar, ya señalado esta mañana.
- Sync de hoy (sync-log-2026-12-24.md, sin cambios desde la
  mañana): 210 roles revisados, 1 nuevo publicado (Alignerr |
  Finance Analyst (Spanish Fluency Required), $25–$80/hora, ficha
  viva); ingest y deploy OK según el log.
- Plataformas que el sync marcó "no está en platforms.json" (7,
  mismas que ayer): RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano,
  Grayder y uTest (1 c/u). RWS/Lilt/Rise siguen excluidas por la
  regla durable (sin programa de referidos); Sovrano/Grayder/uTest
  sin referido verificado. Sin plataformas nuevas que convenga
  agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 113 elegibles en ES.
- Huecos de SEO ya conocidos sin cambio (categorías sin JSON-LD,
  JobPosting sin validThrough/employmentType). Sin errores en vivo
  y sin novedad nueva que avisar a Cassiel. No se modificó el sitio
  ni los datos en este monitoreo; solo se registró esta entrada.

## 25 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 3 roles nuevos; 3 roles cumplen 30 días)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor), categoría
  /categorias/evaluacion-en-espanol y las 3 fichas nuevas de YPAI en
  200 con título correcto; /en/ y /en/jobs/ en 200; sitemap.xml 200
  con 810 locs y lastmod más reciente 2026-12-25 (ayer por la tarde
  598); robots.txt, /main.css, /favicon.svg, /feed.xml, /llms.txt y
  /manifest.webmanifest en 200; 404 real verificado. De 256
  enlaces/assets internos únicos de las páginas clave, ninguno roto
  (todos 2xx/3xx, excluidos /cdn-cgi/* y plantillas JS). Cabeceras
  de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin
  HSTS/CSP y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo consistente y creció vs. ayer: 128 roles abiertos en
  roles.json y en vivo (home: «116 de 128 vacantes abiertas…
  elegibles desde México», «125 de 128 vacantes IA con enlace de
  referido», tablero revisado el 25 de diciembre de 2026); ayer
  eran 125. Frescura: 83 de 128 abiertos verificados hoy
  2026-12-25; **los 3 roles más antiguos (verificados 2026-11-25)
  cumplen hoy 30 días: TELUS QA Rater, micro1 Spanish Bilingual
  Expert y Mercor Mexican Spanish Linguistic Expert — re-verificarlos
  hoy, ya señalado ayer**.
- Sync de hoy (sync-log-2026-12-25.md): 216 roles revisados, **3
  nuevos publicados**, todos Your Personal AI (YPAI): E-commerce
  Catalog Specialist ($38–$48/hora), E-commerce Operations
  Specialist ($38–$48/hora) y Retail Sales Advisor ($15–$42/hora),
  elegibles desde México, fichas vivas en /empleos/…-ypai/; ingest
  y deploy OK según el log.
- Plataformas que el sync marcó "no está en platforms.json" (7,
  mismas que ayer): RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano,
  Grayder y uTest (1 c/u). RWS/Lilt/Rise siguen excluidas por la
  regla durable (sin programa de referidos); Sovrano/Grayder/uTest
  sin referido verificado. Sin plataformas nuevas que convenga
  agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 116 elegibles en ES; los 3 roles
  nuevos de YPAI tampoco entraron a EN.
- Huecos de SEO ya conocidos sin cambio (categorías sin JSON-LD,
  JobPosting sin validThrough/employmentType). No se modificó el
  sitio ni los datos en este monitoreo; solo se registró esta
  entrada.

## 25 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedad nueva)

- Sitio en vivo sin errores (DoH Cloudflare: 172.67.175.31 y
  104.21.56.5; `curl --resolve` a 172.67.175.31): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-en-espanol en 200 con título correcto;
  /en/ y /en/jobs/ en 200; sitemap.xml 200 con 824 locs y lastmod
  más reciente 2026-12-25 (esta mañana 810); robots.txt, /main.css,
  /favicon.svg, /feed.xml, /llms.txt y /manifest.webmanifest en 200;
  404 real verificado. De 256 enlaces/assets internos únicos de las
  páginas clave, ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/* y
  plantillas JS). Cabeceras de seguridad presentes (nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP);
  persisten sin HSTS/CSP y con `Access-Control-Allow-Origin: *`, ya
  registrados.
- Conteo consistente y sin cambio vs. la mañana: 128 roles abiertos
  en roles.json y en vivo (home: «116 de 128 vacantes abiertas…
  elegibles desde México», «125 de 128 vacantes IA con enlace de
  referido», tablero revisado el 25 de diciembre de 2026).
  Frescura: 83 de 128 abiertos verificados hoy 2026-12-25; los 3 más
  antiguos (verificados 2026-11-25) cumplen hoy 30 días y siguen sin
  re-verificar: TELUS QA Rater, micro1 Spanish Bilingual Expert y
  Mercor Mexican Spanish Linguistic Expert — ya señalado esta
  mañana, sigue siendo la acción concreta pendiente.
- Sync de hoy (sync-log-2026-12-25.md, sin cambios desde la
  mañana): 216 roles revisados, 3 nuevos publicados, todos Your
  Personal AI (YPAI): E-commerce Catalog Specialist ($38–$48/hora),
  E-commerce Operations Specialist ($38–$48/hora) y Retail Sales
  Advisor ($15–$42/hora), elegibles desde México; ingest y deploy OK
  según el log.
- Plataformas que el sync marcó "no está en platforms.json" (7,
  mismas que ayer): RWS TrainAI (2), Lilt, Rise Data Labs, Sovrano,
  Grayder y uTest (1 c/u). RWS/Lilt/Rise siguen excluidas por la
  regla durable (sin programa de referidos); Sovrano/Grayder/uTest
  sin referido verificado. Sin plataformas nuevas que convenga
  agregar.
- Brecha de paridad EN y huecos de SEO ya conocidos sin cambio
  (categorías sin JSON-LD, JobPosting sin validThrough/
  employmentType). Sin errores en vivo y sin novedad nueva que
  avisar a Cassiel. No se modificó el sitio ni los datos en este
  monitoreo; solo se registró esta entrada.

## 26 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; +1 rol YPAI)

- Sitio en vivo sin errores (DoH Cloudflare: 172.67.175.31 y
  104.21.56.5; `curl --resolve` a 172.67.175.31): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor; con slash
  final redirige 308) y categoría /categorias/evaluacion-generalista
  en 200 con título correcto; /en/ y /en/jobs/ en 200; sitemap.xml
  200 con 826 locs y lastmod 2026-12-26 (ayer tarde 824); robots.txt,
  /main.css, /comunidad.css, /comunidad.js, /favicon.svg, /feed.xml,
  /llms.txt y /manifest.webmanifest en 200; 404 real verificado.
  De 213 enlaces internos únicos de home/empleos/plataformas/
  categoría, ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/*).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin HSTS/CSP
  y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo: 129 roles abiertos en roles.json y en vivo (home: «117 de
  129 vacantes abiertas… elegibles desde México», «126 de 129
  vacantes IA con enlace de referido», tablero revisado el 26 de
  diciembre de 2026); +1 vs. ayer (128). Frescura: 79 de 129
  verificados hoy 2026-12-26; 11 abiertos con última verificación en
  noviembre, los 3 más antiguos (2026-11-25, 31 días: TELUS QA Rater,
  micro1 Spanish Bilingual Expert, Mercor Mexican Spanish Linguistic
  Expert) siguen sin re-verificar — acción concreta pendiente ya
  señalada.
- Sync de hoy (sync-log-2026-12-26.md): 221 roles revisados, 1 nuevo
  publicado: Your Personal AI (YPAI) Financial Analyst: AI Training
  Contributor ($29–$81/hora, ficha viva en
  /empleos/financial-analyst-ai-training-contributor-ypai/); ingest
  y deploy OK según el log.
- Plataformas que el sync marcó "no está en platforms.json" (8
  menciones, 7 plataformas): RWS TrainAI (2), Lilt, Rise Data Labs,
  Sovrano, Grayder, uTest y Welo Data (1 c/u; Welo Data es mención
  nueva vs. ayer). RWS/Lilt/Rise siguen excluidas por la regla
  durable (sin programa de referidos); Sovrano/Grayder/uTest/Welo
  Data sin referido verificado. Sin plataformas nuevas que convenga
  agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 117 elegibles en ES. Huecos de
  SEO ya conocidos sin cambio (categorías sin JSON-LD, JobPosting sin
  validThrough/employmentType). No se modificó el sitio ni los datos
  en este monitoreo; solo se registró esta entrada.

## 26 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin novedad vs. la mañana)

- Sitio en vivo sin errores (DoH Cloudflare: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-generalista en 200 con título correcto;
  /en/ y /en/jobs/ en 200; sitemap.xml 200 con 828 locs y lastmod
  2026-12-26 (esta mañana 826); robots.txt, /main.css, /favicon.svg,
  /feed.xml, /llms.txt y /manifest.webmanifest en 200; 404 real
  verificado. De 238 enlaces/assets internos únicos de las páginas
  clave, ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/*).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin HSTS/CSP
  y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo sin cambio vs. la mañana: 129 roles abiertos en roles.json
  y en vivo (home: «117 de 129 vacantes abiertas… elegibles desde
  México», «126 de 129 vacantes IA con enlace de referido», tablero
  revisado el 26 de diciembre de 2026). Frescura: 79 de 129
  verificados hoy 2026-12-26; 11 abiertos con última verificación en
  noviembre, los 3 más antiguos (2026-11-25, 31 días: TELUS QA Rater,
  micro1 Spanish Bilingual Expert, Mercor Mexican Spanish Linguistic
  Expert) siguen sin re-verificar — acción concreta ya señalada esta
  mañana, sin cambio.
- Sync de hoy (sync-log-2026-12-26.md, sin cambios desde la mañana):
  221 roles revisados, 1 nuevo publicado: Your Personal AI (YPAI)
  Financial Analyst: AI Training Contributor ($29–$81/hora, ficha
  viva en /empleos/financial-analyst-ai-training-contributor-ypai/
  en 200); ingest y deploy OK según el log.
- Plataformas que el sync marcó "no está en platforms.json" (8
  menciones, 7 plataformas, mismas que esta mañana): RWS TrainAI
  (2), Lilt, Rise Data Labs, Sovrano, Grayder, uTest y Welo Data
  (1 c/u). RWS/Lilt/Rise siguen excluidas por la regla durable (sin
  programa de referidos); Sovrano/Grayder/uTest/Welo Data sin
  referido verificado. Sin plataformas nuevas que convenga agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 117 elegibles en ES. Huecos de
  SEO ya conocidos sin cambio (categorías sin JSON-LD, JobPosting sin
  validThrough/employmentType). Sin errores en vivo y sin novedad
  nueva que avisar a Cassiel. No se modificó el sitio ni los datos
  en este monitoreo; solo se registró esta entrada.

## 27 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; sin novedad)

- Sitio en vivo sin errores (DoH Cloudflare/Google: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-generalista en 200 con título correcto;
  /en/ y /en/jobs/ en 200; sitemap.xml 200 con 830 locs y lastmod
  2026-12-27 (ayer por la tarde 828); robots.txt, /main.css,
  /favicon.svg, /feed.xml, /llms.txt y /manifest.webmanifest en 200;
  404 real verificado. De 245 enlaces/assets internos únicos de las
  páginas clave, ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/*).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin HSTS/CSP
  y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo sin cambio vs. ayer: 129 roles abiertos en roles.json y en
  vivo (home: «117 de 129 vacantes abiertas… elegibles desde
  México», «126 de 129 vacantes IA con enlace de referido», tablero
  revisado el 27 de diciembre de 2026). Frescura: 78 de 129
  verificados hoy 2026-12-27; 11 abiertos con última verificación en
  noviembre, los 3 más antiguos (2026-11-25, 32 días: TELUS QA Rater,
  micro1 Spanish Bilingual Expert, Mercor Mexican Spanish Linguistic
  Expert) siguen sin re-verificar — acción concreta ya señalada,
  sin cambio.
- Sync de hoy (sync-log-2026-12-27.md): 225 roles revisados, 0
  nuevos para el sitio; sin ingest, build ni deploy.
- Plataformas que el sync marcó "no está en platforms.json" (8
  menciones, 7 plataformas, mismas que ayer): RWS TrainAI (2), Lilt,
  Rise Data Labs, Sovrano, Grayder, uTest y Welo Data (1 c/u).
  RWS/Lilt/Rise siguen excluidas por la regla durable (sin programa
  de referidos); Sovrano/Grayder/uTest/Welo Data sin referido
  verificado. Sin plataformas nuevas que convenga agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 117 elegibles en ES. Sin errores
  en vivo y sin novedad nueva que avisar a Cassiel. No se modificó
  el sitio ni los datos en este monitoreo; solo se registró esta
  entrada.

## 27 dic 2026 ~17:00 — Monitoreo de la tarde (sin errores; sin novedad vs. la mañana)

- Sitio en vivo sin errores (DoH Cloudflare/Google: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-generalista en 200 con título correcto;
  /en/ y /en/jobs/ en 200; sitemap.xml 200 con 830 locs y lastmod
  2026-12-27 (igual que esta mañana); robots.txt, /main.css,
  /favicon.svg, /feed.xml, /llms.txt y /manifest.webmanifest en 200;
  404 real verificado. De 248 enlaces/assets internos únicos de las
  páginas clave, ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/*).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin HSTS/CSP
  y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo sin cambio vs. la mañana: 129 roles abiertos en roles.json
  y en vivo (home: «117 de 129 vacantes abiertas… elegibles desde
  México», «126 de 129 vacantes IA con enlace de referido», tablero
  revisado el 27 de diciembre de 2026). Frescura: 78 de 129
  verificados hoy 2026-12-27; 11 abiertos con última verificación en
  noviembre, los 3 más antiguos (2026-11-25, 32 días: TELUS QA Rater,
  micro1 Spanish Bilingual Expert, Mercor Mexican Spanish Linguistic
  Expert) siguen sin re-verificar — acción concreta ya señalada,
  sin cambio.
- Sync de hoy (sync-log-2026-12-27.md, sin cambios desde la mañana):
  225 roles revisados, 0 nuevos para el sitio; sin ingest, build ni
  deploy.
- Plataformas que el sync marcó "no está en platforms.json" (8
  menciones, 7 plataformas, mismas que esta mañana): RWS TrainAI
  (2), Lilt, Rise Data Labs, Sovrano, Grayder, uTest y Welo Data
  (1 c/u). RWS/Lilt/Rise siguen excluidas por la regla durable (sin
  programa de referidos); Sovrano/Grayder/uTest/Welo Data sin
  referido verificado. Sin plataformas nuevas que convenga agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 117 elegibles en ES. Sin errores
  en vivo y sin novedad nueva que avisar a Cassiel. No se modificó
  el sitio ni los datos en este monitoreo; solo se registró esta
  entrada.

## 28 dic 2026 ~09:30 — Monitoreo de la mañana (sin errores; 2 roles nuevos ya publicados)

- Sitio en vivo sin errores (DoH Cloudflare/Google: 104.21.56.5 y
  172.67.175.31; `curl --resolve` a 104.21.56.5): home, /empleos/,
  /plataformas/, plataforma Mercor (/plataformas/mercor) y categoría
  /categorias/evaluacion-generalista en 200 con título correcto;
  /en/ y /en/jobs/ en 200; sitemap.xml 200 con 832 locs y lastmod
  2026-12-28 (ayer 830); robots.txt, /main.css, /favicon.svg,
  /feed.xml, /llms.txt y /manifest.webmanifest en 200; 404 real
  verificado. De 329 enlaces/assets internos únicos de las páginas
  clave, ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/*).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin HSTS/CSP
  y con `Access-Control-Allow-Origin: *`, ya registrados.
- Conteo: 131 roles abiertos en roles.json y en vivo (home: «119 de
  131 vacantes abiertas… elegibles desde México», «128 de 131
  vacantes IA con enlace de referido», tablero revisado el 28 de
  diciembre de 2026). Frescura: 80 de 131 verificados hoy
  2026-12-28; 11 abiertos con última verificación en noviembre, los
  3 más antiguos (2026-11-25, 33 días: TELUS QA Rater, micro1
  Spanish Bilingual Expert, Mercor Mexican Spanish Linguistic
  Expert) siguen sin re-verificar — acción concreta ya señalada,
  sin cambio.
- Sync de hoy (sync-log-2026-12-28.md): 232 roles revisados, 2
  nuevos publicados, ambos Your Personal AI (YPAI) y ya en vivo en
  200: Personal Shopper: AI Training Contributor ($19–$42/hora,
  /empleos/personal-shopper-ai-training-contributor-ypai/) y
  Category Manager or Buyer: AI Training Contributor
  ($15–$42/hora,
  /empleos/category-manager-or-buyer-ai-training-contributor-ypai/);
  ingest y deploy OK según el log (commit fedfc1f).
- Plataformas que el sync marcó "no está en platforms.json" (8
  menciones, 7 plataformas, mismas que ayer): RWS TrainAI (2), Lilt,
  Rise Data Labs, Sovrano, Grayder, uTest y Welo Data (1 c/u).
  RWS/Lilt/Rise siguen excluidas por la regla durable (sin programa
  de referidos); Sovrano/Grayder/uTest/Welo Data sin referido
  verificado. Sin plataformas nuevas que convenga agregar.
- Brecha de paridad EN sin resolver: /en/jobs/ anuncia 48 de 48
  elegibles desde México frente a 119 elegibles en ES. Sin errores
  en vivo; los 2 roles nuevos ya fueron alertados en la revisión
  diaria, sin aviso adicional a Cassiel. No se modificó el sitio ni
  los datos en este monitoreo; solo se registró esta entrada.

## 28 dic 2026 — Auditoría semanal (sin errores que rompan; 1 hallazgo alta de UX)

Alcance: empleos.cassielrom.com redirige 301 a trabajaia.com, así que
la auditoría es sobre trabajaia.com en vivo. Visual en navegador cloud
solo en escritorio (1920×959); el ancho móvil ~390 px y los errores de
consola NO se pudieron verificar con la herramienta (sin cambio de
viewport ni consola visible) — pendiente, no se afirma nada sobre
móvil. Técnico/seguridad/SEO/EN por curl el mismo día.

### Visual / UX escritorio
- [alta] /empleos/ y /en/jobs/: el panel de filtros viene expandido
  por defecto y ocupa más de una pantalla completa antes de la
  primera vacante; el contenido principal queda enterrado. Mejora
  concreta: filtros colapsados por defecto (o barra compacta) para
  que la primera vacante entre en la primera pantalla, como ya pasa
  en /categorias/evaluacion-en-espanol (la página mejor resuelta:
  breadcrumb, stats de paga y primera vacante visible sin scroll).
- [media] Home / y /en/: el hero (titular ~3 líneas + buscador +
  estadísticas) ocupa toda la primera pantalla; ninguna vacante se
  ve sin scroll. Bien: buscador grande, tarjetas en 2 columnas sin
  desbordes, barra de búsqueda fija al bajar.
- [media] /plataformas/mercor: ninguna vacante sin scroll y quedan
  lejos tras un bloque grande de comunidad (Discord/Telegram) con
  mucho espacio vacío, más ficha y FAQ. [baja] Paga inconsistente en
  la misma página: encabezado US$20–200/hora vs. FAQ «$40–$150
  USD/hora».
- [media] Botón «Filtros»/«Filters» con carácter tofu (□) antes del
  texto, como glifo de icono faltante, en ES y EN.
- [media] Menú hamburguesa en escritorio redundante con la navegación
  visible; al abrirlo despliega un panel de ancho completo que empuja
  el contenido, con filas muy altas y el selector de idioma pegado al
  extremo derecho. Funciona, pero se ve desproporcionado.
- [baja] /plataformas/: primera plataforma visible sin scroll (bien);
  flecha «→» huérfana en línea propia en varios «Ver roles abiertos»;
  Your Personal AI (YPAI) sin logo, solo texto. Dos logos (Mercor,
  Alignerr) tardaron en cargar (cuadros blancos en la primera
  captura) pero cargaron; ninguna imagen rota confirmada.
- [baja] Chips casi duplicados («Generalista/evaluación general»;
  EN «Generalist Evaluation» + «Generalist evaluation»). Encabezado
  inconsistente entre plantillas: en home el tema es solo icono y
  «Mi cuenta» lleva texto; en internas aparece «Tema» pegado al icono
  y «Mi cuenta» solo como icono. Tema claro/oscuro funciona, persiste
  y ambos se leen bien; sin desbordes horizontales ni texto cortado
  salvo lo señalado.

### Técnico
- [ok] 200 en home, /empleos/, /plataformas/, /plataformas/mercor,
  /categorias/evaluacion-generalista, /en/, /en/jobs/, /en/platforms/,
  /noticias/ y /mejor-pagadas/; 404 real en URL inexistente.
  sitemap.xml 200 con 832 locs, 0 URLs .html, lastmod máx.
  2026-12-28; robots.txt 200 (Allow: / + Sitemap). Assets 200:
  /main.css (92 KB), /main.js (78 KB), /hero.webp (145 KB),
  /favicon.svg, /feed.xml, /llms.txt, /manifest.webmanifest.
- [ok] 344 enlaces/assets internos únicos de las páginas clave,
  ninguno roto (todos 2xx/3xx, excluidos /cdn-cgi/*); 0 enlaces
  internos .html.
- [media] Peso HTML alto: home 349 KB y /empleos/ 449 KB sin
  comprimir (todas las tarjetas en el HTML inicial). En móvil con
  datos lentos eso retrasa la primera vacante; valorar paginación o
  render diferido de tarjetas fuera de pantalla.

### Seguridad
- [ok] HTTPS en todo; cabeceras presentes: nosniff,
  X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, COOP
  same-origin. Sin patrones de secreto (API keys, tokens, claves
  privadas) en el HTML de las páginas clave ni en /main.js.
- [baja, ya registrado] Sin HSTS ni CSP; `Access-Control-Allow-
  Origin: *` en HTML. Enlaces externos con rel="noopener" salvo el
  enlace a Telegram (t.me/trabajaia, sin target, riesgo mínimo).

### SEO y descubrimiento
- [ok] Título, meta description (86–120 caracteres), Open Graph
  completo, canonical y hreflang es/en/x-default correctos en home,
  /empleos/, /plataformas/, plataforma Mercor y equivalentes EN.
  JSON-LD válido: Organization/FAQPage/WebSite/ItemList en home,
  CollectionPage en listados, ItemList+BreadcrumbList en plataformas.
- [media, ya registrado] Categorías sin JSON-LD ni hreflang
  (/categorias/evaluacion-generalista: ninguno de los dos).
  JobPosting de rol válido pero sin validThrough ni employmentType
  (claves presentes: title, description, datePosted, baseSalary,
  hiringOrganization, jobLocationType, applicantLocationRequirements,
  directApply, url) — Google puede degradar esos resultados.

### Versión en inglés /en/
- [ok] /en/, /en/jobs/, /en/platforms/ y rol de muestra
  (/en/jobs/accountant-anyoneai/) en 200 con contenido en inglés,
  lang="en", hreflang es/en/x-default correcto y recíproco con su
  equivalente ES. El botón de aplicar en inglés lleva el mismo link
  de referido que en español (AnyoneAI: jobs.anyoneai.com/?via=
  jesus-cassiel en ambas). Sin texto de interfaz en español mezclado
  (solo «Privacy (ES)», el correo de contacto y títulos con
  «Spanish», intencionales); sin frases truncadas evidentes.
- [media, ya registrado] Brecha de paridad: /en/jobs/ anuncia 48 de
  48 elegibles desde México frente a 119 de 131 en ES; la versión
  inglesa cubre ~40% del catálogo elegible. [baja] Pie EN con
  «Privacy» y «Privacy (ES)» sin explicar la diferencia.

### Tracción y retención (competencia)
- Humans Wanted (humanswanted.io, 200 hoy) lidera con gancho de paga
  («$50–$120+/hora»), volumen (12,040 proyectos / 90,571 roles,
  actualizado cada pocas horas), «Just listed» con antigüedad
  («listed 1 hour ago»), matches ordenados por paga tras un chat de
  3 minutos, prep sheet + quiz por rol y alertas por correo/SMS 2
  veces por semana, con prueba social (10,000+ personas, 25,000+
  aplicaciones). TrabajaIA no compite en volumen global; su ventaja
  es elegibilidad LATAM/México verificada y español.
- Mejoras concretas propuestas (por impacto/esfuerzo): 1) franja
  «Recién publicadas» con antigüedad («hace 2 h») en home y
  /empleos/ — la frescura ya se mide (80 de 131 verificados hoy) y
  hoy no se luce; 2) captura de alerta (Telegram/correo) visible en
  la primera pantalla de /empleos/, no tras los filtros; 3) guía de
  preparación enlazada desde cada ficha de rol (qué piden, errores
  comunes) reutilizando /noticias/; 4) colapsar filtros por defecto
  (hallazgo alta de arriba) para que postularse sea lo primero que
  se ve. Nada de esto se implementó: solo auditoría, sin tocar
  data/, sin redesplegar ni modificar el sitio.

## 28 dic 2026 ~19:00 — Monitoreo de la tarde (sin errores; sin cambios desde la mañana)

- Sitio en vivo sin errores (DoH Cloudflare: 172.67.175.31 y
  104.21.56.5; `curl --resolve` a 172.67.175.31): home, /empleos/,
  /plataformas/, plataforma /plataformas/mercor y categoría
  /categorias/evaluacion-en-espanol en 200 con título correcto y
  contenido actual (home: 131 vacantes, 80 de 131 revisadas hoy);
  sitemap.xml 200 con 832 locs y lastmod máx. 2026-12-28,
  robots.txt 200 y 404 real en URL inexistente. Assets en 200:
  /main.css, /main.js, /comunidad.css, /comunidad.js, /favicon.svg,
  /feed.xml, /llms.txt y /manifest.webmanifest. De 262 enlaces/
  assets internos únicos de las 5 páginas clave, ninguno roto
  (todos 2xx tras redirecciones, excluidos /cdn-cgi/*).
  Cabeceras de seguridad presentes (nosniff, X-Frame-Options DENY,
  Referrer-Policy, Permissions-Policy, COOP); persisten sin HSTS/CSP
  y con `Access-Control-Allow-Origin: *`, ya registrados.
- Sync de hoy (sync-log-2026-12-28.md): 232 roles revisados, 2
  nuevos publicados y verificados en vivo en 200 esta tarde:
  Your Personal AI (YPAI) Personal Shopper: AI Training Contributor
  ($19–$42/hora) y Category Manager or Buyer: AI Training
  Contributor ($15–$42/hora); ingest y deploy OK según el log.
  Ya fueron alertados en la revisión diaria; sin aviso adicional.
- Plataformas que el sync marcó "no está en platforms.json" (8
  menciones, 7 plataformas, mismas que en la mañana): RWS TrainAI
  (2), Lilt, Rise Data Labs, Sovrano, Grayder, uTest y Welo Data
  (1 c/u). RWS/Lilt/Rise siguen excluidas por la regla durable
  (sin programa de referidos); Sovrano/Grayder/uTest/Welo Data sin
  referido verificado. Sin plataformas nuevas que convenga agregar.
- Roles desactualizados sin cambio: 80 de 131 abiertos verificados
  hoy 2026-12-28; 11 con última verificación en noviembre, los 3
  más antiguos del 2026-11-25 (33 días: TELUS QA Rater Spanish MX,
  micro1 Spanish Bilingual Expert (Mexico), Mercor Mexican Spanish
  Linguistic Expert) siguen sin re-verificar — ya señalado en el
  monitoreo de la mañana, sin novedad esta tarde.
- Mejoras/SEO: sin hallazgos nuevos; siguen vigentes los ya
  registrados hoy en la auditoría semanal (filtros de /empleos/ y
  /en/jobs/ expandidos por defecto, brecha de paridad EN 48 vs.
  119 elegibles, categorías sin JSON-LD/hreflang, JobPosting sin
  validThrough/employmentType, peso HTML alto). Nada nuevo que
  valga un aviso a Cassiel. No se modificó el sitio ni los datos
  en este monitoreo; solo se registró esta entrada.
