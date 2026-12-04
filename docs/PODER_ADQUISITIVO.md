# Calculadora de Poder Adquisitivo Local (TrabajaIA × Gangaka)

Implementada el 4 dic 2026. Es la idea conjunta «Calculadora de Poder
Adquisitivo Local» de la auditoría Gemini a máximo esfuerzo
(`~/workspace/gangaka/docs/AUDITORIA_GEMINI_MAX_2026-12-03.md`, sección
«Ideas nuevas — la siguiente ola», Conjuntas): horas de trabajo en
TrabajaIA → compras en Gangaka. Responde «¿qué me compra mi trabajo?».

## Dónde vive

- ES: `/poder-adquisitivo/` — EN: `/en/purchasing-power/`
- Enlaces: menú hamburguesa + pie (ES+EN) y cruce desde la calculadora
  de sueldo (`/calculadora/`, `/en/calculator/`).

## Qué hace

El visitante elige un rol (13 con paga por hora) y unas horas por semana
(5–40, 20 por defecto) y ve:

1. **Bruto mensual (hasta)** = tope de paga × horas × 4,33 (misma
   fórmula que `compute_monthly_potential`).
2. **Neto mensual** con las comisiones documentadas de la guía de pagos
   (ver `docs/INGRESO_NETO.md` — la lógica se REUTILIZA, no se duplica:
   `compute_net`, `pay_method_options`, `PAYMENTS_PER_MONTH`).
3. **Neto mensual en pesos** = neto USD × tasa MXN de `data/rates.json`
   (con fecha y fuente a la vista; hoy 19,5716 del 3 dic 2026,
   ExchangeRate-API).
4. **Qué productos le alcanzan**: tabla con los 173 productos del
   snapshot, cada uno con su precio, los meses de ingreso neto que cuesta
   y la insignia «Te alcanza en 1 mes» si cabe en un mes. Filtros: solo
   los que alcanzan en 1 mes + por categoría.

## Matemática

- **Meses** = `ceil(precio_mxn / neto_mxn)`. Un producto que cuesta lo
  mismo o menos que un mes neto = 1 mes.
- **Wise da un rango** (conversión 0,4%–1%): para decidir qué alcanza se
  usa el **mínimo** del rango (cifra conservadora); la página muestra el
  rango completo.
- **PayPal**: 4,45% + US$0,30 por pago + IVA 16% sobre la comisión +
  conversión 3,5% + IVA (~9% total). La parte fija solo se resta si la
  frecuencia de pago está documentada.
- **Stripe**: sin tarifa documentada → neto = bruto.
- **Sin medio de cobro documentado** (TELUS, micro1, AnyoneAI): no hay
  neto, no hay meses y no hay resumen; se dice «no publicado». Nunca se
  inventa un medio ni una tarifa.

## Rol por defecto

El rol de MENOR paga entre los roles con medio de cobro documentado
que permite estimar el neto. Antes era el rol mediano (Data Analysis
Expert – Evaluator, Mercor, $80/hora plano, Stripe → $6,928 USD/mes
≈ MX$135,592): con ese neto los 173 productos cabían en un mes y la
tabla era plana en la primera impresión. El cambio (4 dic 2026) lo
decidió Manolo por dos razones: el rol más bajo es el punto de entrada
realista del público de la página — quien empieza en entrenamiento de
IA entra por los roles de menor paga — y es el único default que
produce algún gradiente con los datos reales. No se bajó la carga a
5 h/semana (sería fabricar el gradiente con una carga irreal) y las
20 h/semana se mantienen. Desempate determinista: menor tope, luego
menor piso y luego menor id.

Hoy: Android AI Evaluator - Spanish (Mexico) (Outlier, $8–$10/hora,
PayPal, semanal) → bruto $866 USD/mes, neto ≈ MX$15,393/mes. Con ese
neto, 169 productos caben en 1 mes y 4 necesitan 2 meses (ROG Xbox
Ally X20 2026 MX$26,999, Galaxy S26 Ultra MX$25,690.24, MSI Claw 8
AI+ nueva MX$18,904 y Galaxy S25 Ultra MX$15,499). El visitante
cambia de rol y el JS recalcula en vivo con las mismas constantes
(`main.js`: `initPoderAdquisitivo`,
`window.__trabajaiaPoderAdquisitivo`).

## Precios de Gangaka: foto fechada, nunca precio actual

- `data/gangaka_snapshot.json`: 173 productos verificados en MXN,
  generada con `scripts/snapshot_gangaka.py` (lee SOLO
  `~/workspace/gangaka/data/products.json`; nunca escribe en Gangaka).
  Cada producto conserva su `source_date` de Gangaka; `snapshot_date`
  (4 dic 2026) es el día en que se copió la foto.
- La página dice «Foto de precios del 4 de diciembre de 2026» y cada
  producto enlaza a su ficha en `https://gangaka.com/producto/<id>/`
  para el precio vivo.
- **Refrescar la foto**: `python3 scripts/snapshot_gangaka.py`
  (acepta `--date YYYY-MM-DD`), revisar el diff y commitear el JSON.
  El build falla si el snapshot falta, está vacío o trae un producto
  inválido. El build NO lee el repo de Gangaka: solo el snapshot
  commiteado en este repo.
- Excluido del snapshot: Miyoo Mini Plus (pendiente de stock, sin precio
  verificado en MXN).

## Qué NO hace

- Sin promesas de contratación ni de precios futuros. Sin cifras de paga
  fuera de `roles.json` / `platforms.json`.
- El ingreso es una estimación «hasta», antes de impuestos (nota general
  RESICO 1%–2,5%, con enlace a `/mexico/`; nunca una deducción
  calculada).
- «Te alcanza en 1 mes» significa que el precio cabe en un mes de
  ingreso neto, no una recomendación de compra ni de gasto.

## Archivos

- `scripts/build.py`: `poder_adquisitivo_*` (meses, alcanza, neto MXN,
  rol por defecto, resumen, filas, contexto) + secciones 7e (ES) y 9f5
  (EN) + nav/pie.
- `src/templates/poder_adquisitivo.html`,
  `src/templates/en/purchasing_power.html`.
- `src/templates/main.js`: `initPoderAdquisitivo` + cadenas `pap*` +
  hook `window.__trabajaiaPoderAdquisitivo`.
- `src/styles/main.css`: clases con prefijo `.pap-`.
- `tests/fixtures/poder_adquisitivo.js`: harness Node con los mismos
  casos que los tests Python.
- Tests en `tests/test_build.py`: `test_poder_adquisitivo_*` (meses,
  alcanza, neto MXN, rol por defecto, resumen, filas, snapshot, páginas
  ES+EN, harness Node) y conteos actualizados (208 páginas, 203 URLs
  de sitemap).
