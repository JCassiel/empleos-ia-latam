# Simulador de pruebas/entrevistas (auditoría Gemini Top 9)

Fecha: 3 dic 2026. Idea 9 del Top 10 de la auditoría Gemini a esfuerzo máximo
(«Simulador de pruebas/entrevistas con IA», Alto/L). URLs: `/simulador/` (ES)
y `/en/simulator/` (EN).

## Qué es

Una página-herramienta, no un artículo: tres secciones para practicar antes de
postularse. Dos ejercicios interactivos (JS) con el contenido estático visible
sin JS, y tarjetas estáticas con el proceso de entrevista documentado por
plataforma. Es el paso siguiente a la Academia: ahí se lee cómo se hace; aquí
se practica.

## Fuentes de cada dato (cero cifras inventadas)

- **Ejercicio A (rúbrica):** guía de Academia
  `data/academia/como-leer-una-rubrica-de-evaluacion.md`. De ella salen los 3
  criterios (fidelidad: no inventar nada; cobertura: todos los puntos clave;
  brevedad: menos de 100 palabras), la regla de que «los criterios no se
  compensan entre sí» y el ejemplo del resumen que se puntúa. El texto a
  resumir y las dos respuestas de ejemplo son creados para entrenar (no son
  preguntas reales de ninguna plataforma) y llevan la marca «Ejemplo de
  práctica».
- **Ejercicio B (golden response):** guía de Academia
  `data/academia/que-es-un-golden-response-y-como-escribirlo.md`. De ella
  salen la instrucción («Explica en dos frases cómo hacer un presupuesto
  mensual»), los 5 puntos de la anatomía (responde lo pedido, datos
  correctos, completa, clara y directa, tono y formato pedidos) y el ejemplo
  mala vs. buena, reproducido como referencia.
- **Sección C (entrevistas):** solo `data/platforms.json`, campos `test_prep`
  / `test_prep_en` / `test_prep_guide` y `apply_steps` / `apply_steps_en`.
  Plataformas con `test_prep`: mercor, alignerr, micro1, terac, anyoneai.
  Plataformas solo con `apply_steps`: outlier, dataannotation, remoexperts
  (esta última no la nombra el brief, pero su `apply_steps` documenta un
  examen de entrada de 15–20 minutos y tiene guía; dejarla fuera y ponerla
  en «proceso no documentado» sería falso, así que entra como octava
  tarjeta). Cada tarjeta enlaza a la guía de `test_prep_guide` (o, para las
  de `apply_steps`, a su guía en `data/posts`): mercor →
  `como-postular-a-mercor-desde-mexico`; alignerr →
  `como-es-la-entrevista-de-alignerr`; micro1 →
  `como-es-la-entrevista-de-micro1-con-zara`; terac →
  `guia-terac-anotacion-finanzas`; anyoneai →
  `guia-anyoneai-finanzas-contabilidad`; outlier →
  `comparativa-roles-sencillos-outlier-dataannotation-telus`; dataannotation →
  `guia-dataannotation-starter-assessment`; remoexperts →
  `guia-remoexperts-examen-entrada`. Los 8 slugs existen en `data/posts` y
  en `data/posts_en` (los tests lo comprueban).
- **Paga, duraciones y pasos:** solo si están en `platforms.json` o en las
  guías citadas. La única paga que aparece es el rango $30–60 USD/hora de
  AnyoneAI, que viene de su propio `test_prep`.

## Las 3 secciones

### (A) Practica leer una rúbrica

Tarea: resumir en menos de 100 palabras un texto corto (61 palabras) sobre
qué es entrenar IA. Rúbrica con los 3 criterios de la guía. Dos respuestas
de ejemplo, cada una con su conteo de palabras calculado por el build:

- **Respuesta buena (53 palabras):** fiel, cubre los tres puntos clave
  (qué es entrenar IA; trabajo remoto, cobro por hora o por tarea; entrada
  con entrevista/evaluación y revisión con criterios escritos) y breve.
  Esperado: cumple en los 3 criterios.
- **Respuesta mala (41 palabras):** inventa que «desde el primer día se
  ganan 200 dólares por hora, sin entrevista y sin que nadie revise nada»,
  omite las rúbricas, el cobro por tarea y la revisión con criterios
  escritos. Esperado: no cumple en fidelidad ni en cobertura, cumple en
  brevedad — para enseñar que los criterios no se compensan.

El visitante puntúa cada respuesta por criterio (Cumple / No cumple) y el JS
revela la retroalimentación, que explica por qué citando la guía. Lógica pura
en `simulador_evaluar_rubrica` (build.py) espejada en JS
(`window.__trabajaiaSimulador`), con harness Node como el de compatibilidad.

### (B) Escribe tu golden response

La instrucción de la guía, un textarea y la lista de auto-revisión con los 5
puntos, que marca el visitante. El JS solo cuenta cuántos marcó («Marcaste
X de 5»): **no hay calificación automática fingida**, no hay «IA que
corrige». Al final, el ejemplo mala vs. buena de la guía como referencia.
Sin JS el textarea y las casillas siguen funcionando (las casillas se marcan
de forma nativa) y el ejemplo sigue visible; solo no se actualiza el conteo.

### (C) Simula la entrevista

Una tarjeta por plataforma (8). Cada tarjeta:

- **Qué pasa:** los pasos, en orden, de `test_prep` (5 plataformas) o de
  `apply_steps` (outlier, dataannotation, remoexperts), en el idioma de la
  página.
- **Qué evalúan:** solo lo documentado. Para las 5 de `test_prep` se cita el
  ítem que lo dice (alignerr: experiencia del CV, inglés general, explicar y
  resumir, acento no evaluado; micro1: español, claridad, razonar en voz
  alta, no es examen de gramática; terac: por rol, screening o caso de
  30 minutos + entrevista pagada; anyoneai: entrevista técnica en inglés de
  finanzas y contabilidad). Donde no está documentado (mercor, outlier,
  dataannotation, remoexperts) se dice así, sin inventar: se nombra lo que
  sí describen los pasos (screenings, Starter Assessment, examen de
  entrada) y se aclara que no está documentado qué miden exactamente.
- **Consejos:** los ítems de `test_prep` que son consejo (mercor: completar
  el perfil; alignerr: narrar en voz alta, retakes limitados; micro1:
  entrevista de práctica gratuita de 18 minutos, pedirla en español,
  entrar como único intento; terac: revisar elegibilidad por rol, trabajo
  como contratista; anyoneai: pedir tarifa dentro del rango publicado).
  Para las de `apply_steps` no hay consejos documentados y se dice así.
- **Enlace a la guía** indicada arriba (ES `/guias/<slug>/`, EN
  `/en/guides/<slug>/`).

El reparto proceso / evalúan / consejos por plataforma vive en
`SIMULADOR_TARJETAS` (build.py) como índices sobre los ítems de
`platforms.json`: no se duplica el texto, solo se clasifica. Los tests
comprueban que cada índice existe y que cada tarjeta cita su fuente.

**Plataformas sin proceso documentado:** no se inventa escenario. Una nota
al pie de la sección dice que TELUS, Handshake, Meridial, Lionbridge,
Prolific y Babel Audio (entre otras) no tienen proceso documentado en el
sitio y por eso no aparecen como simulación.

## Reglas de honestidad (en la página, visibles)

- Cada ejercicio lleva «Ejemplo de práctica» y la aclaración de que NO es
  el examen real ni una pregunta real de la plataforma: los ejemplos se
  crearon para entrenar.
- Disclaimer visible en la cabecera: «Practicar no garantiza que te
  seleccionen».
- Sin promesas de contratación ni probabilidades inventadas: nunca
  «garantizado», «seguro que te contratan» ni «probabilidad de pasar».
- Sin JS la página muestra todo el contenido estático (texto a resumir,
  rúbrica, respuestas, ejemplo mala vs. buena, tarjetas) y los ejercicios
  en estado inicial: los botones de (A) no revelan retroalimentación, pero
  el contenido y las respuestas correctas siguen legibles en la propia
  retroalimentación pre-renderizada; en (B) textarea y casillas funcionan.

## Implementación (patrón Top 8)

- Helpers puros en `scripts/build.py`: `simulador_contar_palabras`,
  `simulador_evaluar_rubrica`, `SIMULADOR_RUBRICA_ESPERADA`,
  `SIMULADOR_TARJETAS`, `simulador_tarjeta_plataforma_html`.
- Plantillas `src/templates/simulador.html` +
  `src/templates/en/simulator.html`; CSS `.sim-*` en `src/styles/main.css`;
  JS `initSimulador` en `src/templates/main.js` con hook
  `window.__trabajaiaSimulador` (como `__trabajaiaCompat`).
- Enlaces: menú hamburguesa + pie ES+EN (como Compatibilidad), cruce desde
  la Academia (`src/templates/academia.html`) y desde la calculadora ES+EN
  (`calc-link`, como el cruce a compatibilidad).
- Conteos: 202 → 204 páginas, sitemap 197 → 199 URLs.

## Verificación

- Suite completa en verde (`TMPDIR=~/workspace/.tmp-pytest python3 -m pytest -q`).
- Tests nuevos: puntuación pura (Python + harness Node), conteo de
  palabras ES/EN, páginas ES+EN con las 3 secciones y el disclaimer, 8
  tarjetas con sus guías existentes, sitemap/hreflang/menú/pie/cruces,
  y ausencia de promesas.
- Deploy a producción + verificación en vivo con curl (ES 200 con los
  marcadores de las 3 secciones y el disclaimer; EN 200; sitemap con ambas
  URLs; homes 200 con título correcto).
