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

El rol mediano entre los roles con medio de cobro documentado que
permite estimar el neto; la mediana se calcula sobre los topes de paga
y, si ningún rol coincide con ella (n par), se elige el tope más
cercano, con desempate por mayor piso de paga y luego menor id
(determinista). Hoy (8 candidatos, topes 10, 35, 40, 40, 80, 110, 120,
120): mediana 60; empatan a distancia 20 el de $40/hora y el de
$80/hora; gana Data Analysis Expert – Evaluator (Mercor, $80/hora
plano, Stripe) por mayor piso → $6,928 USD/mes ≈ MX$135,592.

OJO: ese neto sigue por encima del producto más caro del snapshot
(MX$26,999), así que con el rol mediano los 173 productos siguen
cabiendo en un mes; el gradiente (qué cuesta 2, 3 o más meses) aparece
al bajar de rol o de horas. Ni siquiera el rol más bajo con neto
documentado (Outlier, $10/hora, ≈ MX$16,949/mes) lo parte más que en
3 productos: el snapshot entero vive por debajo de MX$27,000. Si se
quiere que la primera impresión ya enseñe el gradiente, habría que
cambiar el valor inicial de horas o el criterio del rol por defecto,
no solo la mediana. El visitante cambia de rol y el JS recalcula en
vivo con las mismas constantes (`main.js`: `initPoderAdquisitivo`,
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
