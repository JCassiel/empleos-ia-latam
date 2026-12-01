# Propuesta SEO — TrabajaIA (trabajaia.com)

**Fecha:** 1 dic 2026
**Autor:** especialista SEO (investigación y propuesta — NO se tocó el sitio, no hay commits ni despliegues)
**Alcance:** complementar `docs/PLAN_CRECIMIENTO.md`, no repetirlo. Cada acción marca si ya estaba en ese plan o es nueva.

## Limitaciones (léeme primero)

- **Sin acceso a Google Search Console ni a Cloudflare Web Analytics.** No hay datos de impresiones, clics, consultas ni visitas. Todo lo de keywords se basa en búsquedas web públicas y en lo que los competidores ya rankean.
- **Volúmenes de búsqueda NO verificados.** No tengo acceso a Google Keyword Planner, Ahrefs, SEMrush ni herramienta similar. Ninguna cifra de volumen aparece en este documento: donde digo "búsqueda frecuente" me baso en que varios competidores independientes publican contenido para esa misma pregunta, no en un número.
- **Toda paga citada sale de `data/roles.json` o `data/platforms.json`.** Nada inventado. Donde cito cifras de terceros (Deel, Infobae, Bloomberg Línea) lo indico con fuente y fecha.
- **Estado de indexación verificado 1 dic 2026:** `site:trabajaia.com` = 0 resultados. El dominio cambió hace días (antes empleos.cassielrom.com, con 301); Google aún no muestra ninguna página del dominio nuevo.

## 1. Inventario real (leído de los datos, 1 dic 2026)

- **14 roles** en `roles.json`, **24 plataformas** en `platforms.json`, **41 URLs** en el sitemap.
- Paga de roles (verificada en `roles.json`): **$6–$120 USD/hora**. Máximo real: Market Research Expert – Insights (Mercor), $120/hora. Mínimos: Search Engine Evaluator (RWS), $6/hora; Android AI Evaluator (Outlier), $8–10/hora; QA Rater (TELUS), $9–10/hora. Dos roles sin paga publicada: Spanish Language Evaluator (Rise Data Labs) y AI Training Contributor – Spanish (Lilt).
- Tipos: Evaluación en español 7, Rúbricas/evaluación 2, Evaluación generalista 1, Evaluación de datos 1, Entrenamiento en español 1, Investigación de mercado 1, Finanzas/contabilidad 1.
- **Ojo — discrepancia a corregir en datos (no en este documento):** `platforms.json` dice Mercor "$40–150 USD/hora", pero ningún rol publicado supera $120/hora. No citar $150 como paga de un rol.
- Guías publicadas (6): qué es el entrenamiento de IA y cuánto se gana, errores comunes al postular, comparativa de pagas 2026, cómo postular a Mercor desde México, entrevista de micro1 con Zara, entrevista de Alignerr. Post 7 programado 2 dic 2026: "Cómo armar tu perfil para que te seleccionen".
- FAQ de la home (5 preguntas): qué son los trabajos, cuánto pagan, sin experiencia, son remotos, cómo aplico. **No cubre:** si es confiable/estafa, cómo te pagan, si necesitas inglés, si se puede desde el celular, impuestos, qué pasa si te rechazan o te quedas sin tareas.
- JSON-LD verificado en `site/index.html`: 6 bloques `JobPosting`. **`FAQPage`: 0 coincidencias — no existe** (el plan ya lo propone; sigue pendiente).

## 2. Qué busca la gente (investigación web, 1 dic 2026)

Preguntas y temas que aparecen una y otra vez en resultados de Google en español, con competidores distintos respondiéndolas (señal de demanda real, sin volumen verificado):

| Búsqueda / pregunta | Quién ya rankea | ¿TrabajaIA lo cubre? |
|---|---|---|
| Cómo trabajar entrenando IA desde México / sin experiencia | aprendidelavida.com, jobtark.com, trabajarporelmundo.org | Parcial: guía "qué es…" + sección "Empieza sin experiencia". No hay guía "desde México paso a paso" |
| Cuánto gana / cuánto paga un entrenador de IA (al mes) | blog.paulbreit.com, jivaro.net, infoeducacion.es, Deel, Infobae, Bloomberg Línea | Parcial: comparativa de pagas 2026. No hay página "cuánto se gana al mes en México" ni calculadora |
| ¿Mercor / Outlier / Alignerr / DataAnnotation es confiable o estafa? | aitrainerguide.com (Mercor, Alignerr), aprendidelavida.com (Outlier, Handshake) | **No.** Las páginas /plataformas/ no tienen sección "¿es confiable?" |
| Cómo te pagan: PayPal, Wise, Stripe; impuestos | jivaro.net (tabla de pagos), aprendidelavida.com (cobros e impuestos) | **No.** Nada en el sitio sobre métodos de cobro ni SAT/impuestos |
| ¿Se puede sin inglés? ¿Desde el celular? | aprendidelavida.com | **No** |
| ¿Qué es RLHF? ¿Qué hace un entrenador de IA? | trabajarporelmundo.org, blog.paulbreit.com, infoeducacion.es | Sí (guía "qué es…") |
| Entrenador de IA por profesión (finanzas, medicina, derecho, programación) | aitrainer.work, Humans Wanted, infoeducacion.es | Parcial: 1 rol de finanzas ($30–60/hora, AnyoneAI). Sin páginas por profesión |
| Cuánto pagan en México vs. otros países LATAM | Deel / Infobae / Bloomberg Línea (mar 2026): México ~$15/h, Argentina ~$20/h, Colombia ~$10/h, Chile ~$14,5/h; crecimiento México +408% en 2025 | **No.** El sitio no tiene páginas por país |
| Me registré y no me contestan / mi panel está vacío / me suspendieron | aprendidelavida.com | **No** |
| Entrevista con IA / prueba de entrada (qué esperar) | TrabajaIA ya tiene micro1 y Alignerr | Parcial: faltan DataAnnotation (Starter Assessment de un solo intento — ya propuesta en el plan), Outlier, Mercor |

**Dato de contexto (fuente externa, marzo 2026):** el Reporte de Contratación Global 2025 de Deel, citado por Infobae y Bloomberg Línea, dice que los roles de entrenamiento de IA crecieron 283% en LATAM y 408% en México en 2025, con promedio de entrada en México ~$15/hora. Es el gancho de prensa/datos más fuerte del nicho y nadie en español lo ha convertido en una página de datos propia. Citarlo con fuente y fecha, no como dato propio.

## 3. Competidores: qué tienen que TrabajaIA no tiene

| Competidor | Escala | Qué hace que TrabajaIA no hace |
|---|---|---|
| **humanswanted.io** (referente de la v3) | 5,181 proyectos abiertos, 61,811 roles remotos, actualizado cada pocas horas | Hoja de preparación + quiz de práctica **por cada rol**; alertas por SMS y correo 2×/semana; "See what your field pays" (paga por campo) |
| **aitrainer.work** | 5,896 roles, 24 plataformas | Navegación por país (82), idioma (83) y campo; paga típica por categoría (p. ej. español: 97 roles, típ. $37/hora); categorías por tipo de tarea (RLHF, red teaming, voz, transcripción…) y por profesión |
| **AITraining.jobs** | 1,697 roles México, 39 plataformas (según PLAN_CRECIMIENTO) | Volumen puro por país; es fuente del pipeline diario, no competidor directo en español |
| **aprendidelavida.com** (ESPAÑOL, el rival de contenido más fuerte) | Blog personal, artículos largos actualizados hace ~42 días | Guías "¿es confiable?" por plataforma (Outlier, Handshake), "me registré y no me contestan", cobros e impuestos, trabajo desde el celular, trampas/estafas. **Es exactamente el hueco de TrabajaIA** |
| **aitrainerguide.com** (es-mx) | Reseñas por plataforma | Reseñas con fecha, Trustpilot, métodos de pago y proceso de entrevista por plataforma; monetiza con referidos de micro1 (divulgación visible) |
| **jazzer.nl/es** (español) | Directorio por idioma/país | Página "plataformas de entrenamiento de IA en español" con variantes del español y formas de pago por país; SEO programático multilingüe |
| **jobtark.com, trabajarporelmundo.org, blog.paulbreit.com, jivaro.net, infoeducacion.es** | Guías 2026 | Tablas comparativas con fecha de verificación, rangos por nivel (entrada/medio/experto), selector por perfil |
| **Deel / Infobae / Bloomberg Línea** | Prensa | Datos de mercado (crecimiento, promedios por país). No son competidores de afiliación: son fuentes citables y objetivo de PR |

**De dónde sacan enlaces los competidores (observado, no verificado con herramienta de backlinks):**
- Contenido "¿es confiable?" + comparativas con fecha de verificación → enlazado por foros, Reddit y otros blogs.
- aitrainerguide.com: red de reseñas inter-enlazadas + referidos.
- Humans Wanted / aitrainer.work: volumen + herramienta (paga por campo) → enlaces naturales de prensa y directorios.
- Ninguno de ellos tiene el ángulo de TrabajaIA: **español primero + elegibilidad verificada por país + dificultad visible**. Esa es la ventaja a explotar, no el volumen (14 roles contra 5,896: imposible competir por cantidad).

## 4. Huecos de contenido (resumen)

1. **"¿Es confiable?" por plataforma** — la pregunta con más competencia directa y cero cobertura propia.
2. **Cobro e impuestos** — cómo te pagan cada plataforma (PayPal/Wise/Stripe), cuándo, y qué hacer con el SAT en México.
3. **"Cuánto se gana al mes" en México** — la pregunta que hace la gente, con calculadora o ejemplos con roles reales del sitio.
4. **Páginas por país LATAM** — Colombia, Argentina, Chile, Perú (con sus promedios Deel como gancho, citando fuente).
5. **"Me registré y no pasa nada"** — qué hacer cuando no llegan tareas, rechazos, suspensiones.
6. **Sin inglés / desde el celular** — dos filtros de acceso que deciden si alguien aplica o no.
7. **Por profesión** — finanzas ya existe (1 rol); faltan medicina, derecho, programación, STEM (el plan ya los lista como rubros futuros).

## 5. Oportunidades de backlinks (realistas, gratuitas, sin comprar ni spam)

- **Listas "awesome" en GitHub:** PR para añadir trabajaia.com a listas de job boards remotos / recursos de IA (p. ej. awesome-remote-job y similares). Gratis, aceptan PRs de proyectos reales, enlace dofollow desde GitHub (dominio con autoridad). Esfuerzo bajo.
- **Product Hunt:** lanzamiento gratuito del sitio como producto. Da enlace + tráfico el día del lanzamiento. Requiere preparar la ficha y que Cassiel lo apruebe (es su marca).
- **Cross-post de guías en Medium / Dev.to (en español):** republicar con enlace canónico a trabajaia.com o con resumen + "lee la guía completa aquí". Medium permite canonical; Dev.to también. Gratis, sin duplicar contenido si se usa canonical.
- **Respuestas genuinas en Reddit (r/Mexico, r/remotework, r/workfromhome), Quora en español y foros:** responder preguntas reales ("¿Outlier paga en México?") con la guía del sitio como fuente. Solo donde aporte; un enlace por respuesta útil, nunca en masa.
- **Directorio de newsletters / job boards:** BetaList, AlternativeTo (ficha de Humans Wanted / AITraining.jobs — crear la de TrabajaIA como alternativa en español), y directorios de trabajo remoto que aceptan envíos gratuitos.
- **Cita de datos Deel + nota de prensa:** un post de datos propio ("Entrenar IA en México creció 408% en 2025") citando a Deel/Infobae y con cifras propias del sitio (roles, pagas reales) es el único contenido con probabilidad real de que un medio lo enlace. Probabilidad baja, costo bajo.
- **Lo que NO hacer:** comprar enlaces, granjas de directorios, comentarios spam en blogs, intercambios de enlaces con sitios irrelevantes. El plan ya lo prohíbe; lo reitero.
- **Ya cubierto por el plan (no duplicar):** portafolio de Cassiel → sitio, README de GitHub → sitio, posts de LinkedIn → sitio.

## 6. Lista priorizada de acciones

### 1. [NUEVO] Sección "¿Es confiable?" en cada página de plataforma + 2 guías nuevas
- **Qué:** añadir a cada /plataformas/X un bloque fijo: ¿es real?, ¿cómo paga y cuándo?, ¿qué piden para entrar?, ¿qué quejas hay (con fuente y fecha)? Empezar por Mercor, Outlier y DataAnnotation (las 3 búsquedas "¿es confiable?" con más competencia). Además, 1 guía "¿Entrenar IA es estafa? Cómo distinguir plataformas reales" para la home/FAQ.
- **Por qué:** es la pregunta que más gente teclea antes de registrarse y la que los dos competidores españoles más fuertes ya monetizan en tráfico. TrabajaIA tiene la credibilidad (Cassiel aplica de verdad) para responderla mejor que un blog genérico.
- **Esfuerzo:** medio (2–3 h por plataforma: verificar pago, proceso y quejas con fuentes; 1 sesión por semana, encaja en la cadencia de 1 guía/semana).
- **Impacto:** alto.
- **Depende de Cassiel:** revisión del texto antes de publicar (práctica habitual); no decide nada nuevo.

### 2. [NUEVO] Guía "Cómo te pagan entrenando IA desde México (PayPal, Wise, Stripe) e impuestos"
- **Qué:** una guía /guias/como-te-pagan-entrenar-ia-mexico con tabla por plataforma (método de cobro, frecuencia, moneda) + apartado SAT: eres contratista independiente, declara ingresos. Solo con datos verificados en la web oficial de cada plataforma o en `platforms.json` (Mercor: Stripe/Wise semanal; Outlier: PayPal/Airtm semanal — verificar antes de publicar, no copiar de competidores sin comprobar).
- **Por qué:** hueco total en el sitio; jivaro.net y aprendidelavida.com ya rankean por "pago y cobros". Es la segunda duda después de "¿es confiable?".
- **Esfuerzo:** medio (3–4 h; la verificación de métodos de pago por plataforma es lo que más tarda).
- **Impacto:** alto.
- **Depende de Cassiel:** no (contenido); revisión habitual antes de publicar.

### 3. [YA EN PLAN — acelerar] Indexación: pedir indexación manual + cambio de dirección en Search Console + Bing Webmaster
- **Qué:** en GSC (propiedad trabajaia.com, ya verificada): usar la herramienta de cambio de dirección desde empleos.cassielrom.com, pedir indexación de home, /empleos/, /plataformas/ y las 6 guías; repetir tras cada guía nueva. Dar de alta Bing Webmaster Tools con el mismo sitemap (30 min, ya en el plan).
- **Por qué:** `site:trabajaia.com` = 0 resultados (1 dic 2026). Sin esto, ninguna otra acción SEO funciona: el sitio no existe para Google. Es el cuello de botella absoluto.
- **Esfuerzo:** bajo (1 tarde).
- **Impacto:** alto.
- **Depende de Cassiel:** no.

### 4. [NUEVO] Página "Cuánto se gana entrenando IA en México" + calculadora de ingreso mensual
- **Qué:** una página /guias/cuanto-se-gana-entrenando-ia-en-mexico (o sección en home) con: promedio de entrada en México ~$15/hora (Deel vía Infobae, mar 2026, citado), ejemplos con roles REALES del sitio (Generalist for Queries Testing Vision, $35/hora × 40 h/semana; Rubrics Expert – Generalist, $85–110/hora × 25 h/semana; Search Engine Evaluator, $6/hora como piso), y una calculadora simple (horas/semana × paga = mensual en USD y MXN). Sin prometer ingresos: advertir que depende de que haya proyectos.
- **Por qué:** "cuánto gana al mes" es la pregunta que más se teclea; la calculadora es un activo enlazable (lo que Humans Wanted hace con "paga por campo"). Ningún competidor español tiene calculadora propia.
- **Esfuerzo:** medio (1 sesión de contenido + 1 de build para la calculadora).
- **Impacto:** alto.
- **Depende de Cassiel:** sí, en una cosa: aprobar que el sitio publique estimaciones mensuales calculadas (ya lo hace en las tarjetas de rol, así que es coherente; solo confirmarlo).

### 5. [YA EN PLAN — concretar] JSON-LD `FAQPage` en la home
- **Qué:** marcar el FAQ existente (5 preguntas) con `FAQPage`, mismo patrón que el `JobPosting` actual. Verificado: hoy hay 0 bloques `FAQPage`.
- **Por qué:** resultados enriquecidos en Google para las preguntas que ya responde el sitio; es el cambio técnico más barato con retorno visible.
- **Esfuerzo:** bajo (1 cambio en el build, <1 h).
- **Impacto:** medio.
- **Depende de Cassiel:** no.

### 6. [NUEVO] Backlinks gratuitos: GitHub awesome-lists + Product Hunt + cross-post con canonical
- **Qué:** (a) 2–3 PRs a listas awesome de job boards remotos; (b) ficha en Product Hunt (lanzamiento, 1 día); (c) republicar las 2 guías con más tráfico en Medium/Dev.to con canonical a trabajaia.com; (d) 1 respuesta útil por semana en Reddit/Quora en español enlazando la guía que responde.
- **Por qué:** el sitio tiene 0 enlaces externos conocidos (salvo portafolio, README y LinkedIn, ya en el plan). Sin enlaces, el contenido nuevo tarda meses en rankear. Todo esto es gratis y no es spam si se hace con contenido útil.
- **Esfuerzo:** bajo-medio (2–3 h repartidas en 2 semanas).
- **Impacto:** medio (los enlaces de Reddit/Medium son nofollow en su mayoría; el valor es tráfico + señales + el enlace de GitHub/Product Hunt).
- **Depende de Cassiel:** sí (Product Hunt es su marca; y cualquier respuesta pública en Reddit/Quora como él debe llevar su visto bueno).

### 7. [NUEVO] Bloque "Qué esperar en la prueba" en cada rol (mini prep-sheet estilo Humans Wanted)
- **Qué:** en cada tarjeta/página de rol, 3–4 líneas verificadas: qué evalúa la prueba/entrevista, cuánto dura, si es de un solo intento, qué documentos pide. Ya existe el material para Mercor, micro1 y Alignerr (guías publicadas); extender a DataAnnotation (Starter Assessment, un solo intento — dato ya verificado en `platforms.json`), Outlier, TELUS y RWS.
- **Por qué:** es EL diferenciador de Humans Wanted (prep sheet + quiz por rol) y es justo lo que Cassiel sabe por experiencia propia. Convierte al sitio de "lista de enlaces" a "te preparo para entrar".
- **Esfuerzo:** medio (1–2 h por rol; empezar por los 5 roles con más paga: $120, $85–110, $80–120, $80 y $40/hora).
- **Impacto:** medio (retención y conversión más que tráfico directo).
- **Depende de Cassiel:** no (contenido con su experiencia); revisión habitual.

### 8. [NUEVO] Páginas por país LATAM (Colombia, Argentina, Chile, Perú) — solo tras decidir la promesa
- **Qué:** /paises/colombia, /argentina, etc., con roles elegibles verificados para ese país + promedio local (Deel: Argentina ~$20/h, Colombia ~$10/h, Chile ~$14,5/h, México ~$15/h — citar fuente) + guía "entrenar IA desde [país]". Requiere primero el campo `eligible_countries` que el plan ya propone en la sección 5.
- **Por qué:** "entrenar IA desde Colombia/Argentina" son búsquedas reales con menos competencia que "desde México", y el sitio ya dice LATAM en el H1 sin tener ni una página que lo respalde por país.
- **Esfuerzo:** alto (verificación de elegibilidad por país y por rol; 1 sesión por país).
- **Impacto:** medio-alto.
- **Depende de Cassiel:** **sí — decisión**: ampliar la promesa verificada más allá de México. Sin su sí, no se hace.

### 9. [YA EN PLAN — no duplicar, solo priorizar] Guías 1/semana con el orden correcto
- **Qué:** el plan ya propone 6 guías; el orden sugerido por esta investigación: (1) "¿Entrenar IA es estafa?" (acción 1), (2) "Cómo te pagan desde México" (acción 2), (3) "DataAnnotation Starter Assessment: cómo prepararte" (ya en el plan; hueco confirmado: nadie en español lo cubre a fondo salvo menciones), (4) "Entrenar IA sin inglés / desde el celular", (5) "Me registré y no me llegan tareas: qué hacer".
- **Por qué:** el plan ya existe; esto solo ordena la cola por demanda observada.
- **Esfuerzo:** medio (2–3 h/semana, ya previsto).
- **Impacto:** alto (acumulativo).
- **Depende de Cassiel:** revisión de textos (práctica habitual).

## 7. Qué NO hacer (reiterado de la investigación)

- No competir por volumen con aitrainer.work / Humans Wanted (5,896 / 5,181 roles contra 14): la ventaja es curación en español + verificación por país + dificultad.
- No publicar pagas de plataformas sin verificar en la fuente oficial (el caso Mercor $150/hora en `platforms.json` vs. $120/hora máximo real en roles es el ejemplo: corregir el dato, no citarlo).
- No comprar enlaces ni registrarse en granjas de directorios.
- No abrir la versión en inglés antes de que el SEO en español tenga tracción (el plan ya lo dice; la investigación lo confirma: el hueco grande está en español).

## 8. Medición (para cuando haya datos)

- Semana 1 tras la acción 3: comprobar `site:trabajaia.com` > 0 y qué páginas indexó Google (GSC → Cobertura).
- Semana 2–4: en GSC, pestaña Rendimiento → consultas que ya dan impresiones (serán las primeras keywords reales; sin esto, todo volumen es suposición).
- Cloudflare Web Analytics: revisar referidos 1×/semana (¿LinkedIn, Google, directo?).
- Objetivo realista (3 meses, en línea con el plan): home + /empleos/ + /plataformas/ + guías indexadas; primeras impresiones por "trabajos entrenamiento IA México" y "Mercor es confiable"; 25 roles y 28 plataformas (meta ya del plan).

## Fuentes (consultadas 1 dic 2026)

- Repo local: `data/site.json`, `data/roles.json`, `data/platforms.json`, `docs/PLAN_CRECIMIENTO.md`, `site/sitemap.xml` (41 URLs), `site/index.html` (6× JobPosting, 0× FAQPage).
- Búsquedas web: humanswanted.io, aitrainer.work/jobs?country=mexico, aprendidelavida.com (entrenar-ia-desde-casa, outlier-ai-opiniones, handshake-ai-trabajo), aitrainerguide.com/es-mx/resena-mercor, aitrainerguide.com (Alignerr), blog.paulbreit.com/es/entrenador-de-ia, jivaro.net/es/resources/best-ai-training-platforms-remote-work, infoeducacion.es/como-ser-ai-trainer-y-data-labeler, jobtark.com/trabajar-entrenando-ia, trabajarporelmundo.org/ai-trainer-evaluador-agentes, jazzer.nl/es/plataformas-entrenamiento-ia, deel.com/es/blog/profesiones-del-futuro-entrenador-ia, infobae.com/tecno/2026/03/12 (Deel), bloomberglinea.com (Deel), radioformula.com.mx.
- Verificación de indexación: `site:trabajaia.com` = 0 resultados (1 dic 2026).
- **No verificado:** volúmenes de búsqueda (sin acceso a Keyword Planner/Ahrefs/SEMrush); datos de Search Console y de analítica (sin acceso al panel); perfiles de backlinks de competidores (sin herramienta de enlaces).
