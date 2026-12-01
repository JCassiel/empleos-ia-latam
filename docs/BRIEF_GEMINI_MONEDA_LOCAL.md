# Brief — Moneda local por país (Gemini Neon, esfuerzo MEDIO o ALTO)

**Contexto.** El sitio Empleos IA LATAM publica todas las pagas en USD, y
desde el 1 dic 2026 cada cifra lleva la etiqueta "USD" (despliegue
92a7c6d9). Pero un visitante mexicano lee "$11,908/mes" y piensa en pesos:
la cifra es correcta en USD (110 USD/h × 25 h/sem × 4.33 sem/mes =
11,907.5 USD/mes) y en MXN serían ~$234,000/mes (tipo de cambio ~19.66
al 1 dic 2026). El dueño quiere que cada visitante vea la paga en **su
moneda local**, según el país desde el que entra.

**Objetivo.** Que cada tarjeta de rol muestre, además del USD, el
equivalente en la moneda local del visitante. Ejemplo para México:

- Pago: "Hasta $110 USD/hora (≈ $2,163 MXN/hora)"
- Mensual: "Hasta $11,908 USD/mes aprox. · 25 h/semana
  (≈ $234,101 MXN/mes aprox.)"

Y una nota visible con la fecha y la fuente del tipo de cambio, p. ej.:
"Tipo de cambio del 1 dic 2026: 1 USD = 19.66 MXN".

**Archivos que se te entregan (léelos todos antes de modificar nada):**
`scripts/build.py`, `src/templates/main.js`,
`src/templates/partials/role_card.html`, `src/templates/base.html`,
`scripts/sync_vacancies.py`, `docs/DATA_SCHEMA.md`, `docs/RUNBOOK.md`,
`docs/ARCHITECTURE.md`.

## Requisitos

1. **Tasas de cambio (nuevo archivo `data/rates.json`).** Esquema:
   `{"base": "USD", "date": "YYYY-MM-DD", "source": "<nombre de la API>",
   "rates": {"MXN": 19.66, "BRL": ..., "COP": ..., "ARS": ..., "CLP": ...,
   "PEN": ..., "EUR": ..., "INR": ..., ...}}`. Monedas obligatorias:
   MXN, BRL, COP, ARS, CLP, PEN, EUR, INR (India: el dueño la mencionó
   explícitamente). La fuente debe ser una API pública **sin llave** si es
   posible (p. ej. exchangerate-api.com v4 o Frankfurter); si la API
   elegida exige llave, dilo claramente en tu respuesta y no la inventes.
2. **Actualización diaria.** `scripts/sync_vacancies.py` gana un paso que
   descarga las tasas una vez al día y escribe `data/rates.json` (con la
   fecha). Si la descarga falla, se conservan las tasas del día anterior
   y se mantiene su fecha (nunca se muestra una fecha falsa). `build.py
   --check` valida `rates.json` (fecha presente, tasas números positivos,
   MXN presente).
3. **Detección del país (cliente, `main.js`, sin backend ni IP).**
   Usa `Intl.DateTimeFormat().resolvedOptions().timeZone` (p. ej.
   `America/Mexico_City` → MX) con fallback a `navigator.language`
   (p. ej. `es-MX` → MX). Mapa zona horaria/idioma → moneda. Sin
   geolocalización por IP: no hay backend y no se quiere rastrear al
   visitante.
4. **Visualización.** En cada tarjeta de rol (home, /empleos/, páginas de
   plataforma y de categoría): se mantiene el texto en USD tal como lo
   genera el servidor y se **añade** el equivalente local en una línea o
   paréntesis, formateado con `Intl.NumberFormat` según el locale del
   visitante (0 decimales en el mensual, 0–2 en la hora). La nota del tipo
   de cambio (fecha + fuente) aparece una vez por página, cerca de la
   primera conversión o en el pie. Si la moneda del visitante es USD o no
   hay tasa para su país, se muestra solo USD (comportamiento actual).
   Sin JS, la página sigue mostrando USD como hoy (mejora progresiva).
5. **Rangos de plataforma** (`pay_range`, cadenas como "$40–150 USD/hora"):
   convierte el tope del rango si se puede parsear con seguridad; si una
   cadena no se puede parsear, se deja en USD y no se muestra conversión
   (nunca inventar ni mostrar un número incorrecto).
6. **Filtros del recomendador** (botones "Desde $15 USD/hora",
   "Desde $40 USD/hora"): siguen en USD (son valores de filtro, no
   montos a mostrar). Las tarjetas resultado sí llevan la conversión.
7. **Sin regresiones.** No toques `data/roles.json`, `data/platforms.json`,
   `data/site.json`, los demás templates ni los briefs. No cambies las
   etiquetas "USD" recién añadidas, ni las URLs limpias, ni el JSON-LD,
   ni el cache-busting (`?v=<hash>`). Sin recursos externos ni trackers.
   El sitio debe seguir funcionando sin JS.
8. **Documentación.** Actualiza `docs/DATA_SCHEMA.md` (nuevo
   `data/rates.json`) y `docs/RUNBOOK.md` (paso de tasas en el sync
   diario) con lo que implementes.

## Qué devolver

Los archivos completos modificados (no diffs): `scripts/build.py`,
`scripts/sync_vacancies.py`, `src/templates/main.js`,
`src/templates/partials/role_card.html`, `src/templates/base.html` (solo
si hace falta), `data/rates.json` (de ejemplo, con la fecha de hoy y la
tasa MXN real), y los docs actualizados. Di explícitamente qué API de
tasas elegiste y por qué, y qué pasa si la descarga diaria falla.
