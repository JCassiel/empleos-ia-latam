# Índice de Saturación y Ritmo de Proyectos por plataforma (auditoría Gemini, idea 8 de «la siguiente ola»)

Fecha: 4 dic 2026. Idea 8 del Top 10 de la auditoría Gemini a esfuerzo máximo
(«Índice de Saturación y Ritmo de Proyectos por plataforma»). URLs:
`/saturacion/` (ES) y `/en/saturation/` (EN).

## Qué es

Una página-tabla, no un artículo: por cada plataforma activa, cuántos roles
abiertos tiene publicados en TrabajaIA, cuántos son nuevos en los últimos
30 días y cuándo se publicó el más reciente. Es la vista «¿dónde hay
movimiento reciente?» del inventario de roles, sin salir de los datos del
sitio.

## Columnas y cálculo

| Columna | Fuente | Cálculo |
|---|---|---|
| Roles abiertos | `roles.json` | Roles con `status == "open"`, elegibles desde México y de plataforma activa (el mismo `open_roles` del build). |
| Nuevos (últimos 30 días) | `roles.json` (`first_seen`) | Roles abiertos cuyo `first_seen` cae dentro de los últimos 30 días (el día del corte incluido). |
| Rol más reciente | `roles.json` (`first_seen`) | El `first_seen` más nuevo de esa plataforma, en formato «30 de noviembre de 2026» / «November 30, 2026». |
| Días desde el último rol nuevo | fecha del build | Días desde hoy hasta el `first_seen` más reciente: «Hoy», «Hace 1 día», «Hace N días». |

- **Orden:** roles abiertos desc; en empate manda el rol más reciente;
  las plataformas sin roles van al final, por nombre.
- **Ventana de observación:** desde el `first_seen` más antiguo real de
  los roles abiertos (25 de noviembre de 2026) hasta hoy. La página la
  declara con fechas y días, y dice que el ritmo de 30 días es lo visto en
  esa ventana, no una tasa estable ni una predicción.
- **Plataformas sin roles:** 17 de 22 a 4 dic 2026. Muestran «Sin roles
  publicados» / «No roles published» en la fecha, `0` en los conteos y `—`
  en días. No se estima su ritmo.

## Reglas duras (honestidad)

- **Solo datos de `roles.json` / `platforms.json`.** Nada de volumen de
  proyectos de la plataforma, demanda, postulantes ni probabilidades de
  contratación: la página dice explícitamente que el índice mide solo lo
  publicado en TrabajaIA.
- **La ventana es corta y se declara.** El sitio rastrea desde el 25 nov
  2026; el ritmo de 30 días no se presenta como tasa estable.
- **No hay promesas de contratación ni de paga.** La paga de cada rol es
  la publicada en su ficha; el índice no la repite ni la resume.
- **Sin cifras fuera de las documentadas.** Los únicos números de la
  página son conteos y fechas derivados de `first_seen` y `status`.

## Implementación (patrón Top 8/9)

- **Helpers puros en `scripts/build.py`:** `saturacion_por_plataforma`
  (filas + orden), `saturacion_dias_label` (etiqueta relativa) y
  `saturacion_filas_html` (filas `<tr>`). `SATURACION_VENTANA_DIAS = 30`.
- **Plantillas** `src/templates/saturacion.html` y
  `src/templates/en/saturation.html`; la tabla reutiliza
  `.table-scroll` + `.calc-table` (mismo patrón que la tabla de cobro de
  `/plataformas/`). Sin JavaScript: tabla estática renderizada en el
  build, sin hook en `main.js` (no hay interactividad que necesite).
- **Enlaces:** cada plataforma enlaza a su ficha (`/plataformas/<id>` /
  `/en/platforms/<id>`) y el número de roles abiertos a `/empleos/` /
  `/en/jobs/` filtrado por esa plataforma (`?platform=<id>`, el filtro
  que ya existe en `main.js`).
- **Navegación:** menú hamburguesa + pie ES y EN, `hreflang` ES↔EN,
  entrada en el sitemap. `active_nav="saturacion"`.
- **Conteos:** 206 páginas HTML y 201 URLs de sitemap (204/199 antes;
  +2 por ES+EN).

## Decisiones

- **ES y EN comparten el mismo dataset (`open_roles`).** Es un solo
  índice, traducido: las cifras no cambian al cambiar de idioma. Hoy los
  13 roles abiertos tienen sus campos `_en`, así que coincide con el
  inventario publicado en `/en/jobs/`; si un rol futuro no tuviera `_en`,
  el índice EN seguiría contándolo (el índice mide lo publicado en
  TrabajaIA, no lo publicado en inglés).
- **«Rol más reciente» usa `first_seen`, no `published`.** `published`
  está vacío en 9 de 13 roles; `first_seen` es la fecha en que TrabajaIA
  vio el rol por primera vez y es el dato que define «nuevo» en todo el
  sitio (también lo usa el semáforo de frescura).
- **Sin «ritmo por día» ni promedios.** Con una ventana de 10 días, un
  promedio (roles/día) fingiría una tasa estable que no existe; la página
  muestra solo conteos y la fecha más reciente.

## Verificación

- Tests: `test_saturacion_por_plataforma_puro` (orden, corte de 30 días
  inclusivo, plataformas con 0), `test_saturacion_dias_label`,
  `test_indice_saturacion_paginas` (22 filas, orden, enlaces, ventana,
  honestidad, sitemap/hreflang/menú/pie).
- En vivo: `https://trabajaia.com/saturacion/` y
  `https://trabajaia.com/en/saturation/` (200, tabla con 22 filas,
  Mercor primera con 7 roles abiertos).
