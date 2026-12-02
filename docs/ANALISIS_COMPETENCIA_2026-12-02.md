# Análisis de competencia — TrabajaIA (2 dic 2026)

> Investigación, no ejecución. Nada de lo propuesto aquí está construido,
> commiteado ni desplegado. Fecha de los datos: **2 de diciembre de 2026**.
> Método: lectura del repo (`README`, `docs/`, `data/`), revisión del sitio
> en vivo (home y `/empleos/`), y lectura de los sitios de la competencia
> en su versión pública (sin sesión, sin compras, sin formularios).

## Estado verificado de TrabajaIA (punto de partida)

| Dato | Valor (2 dic 2026) |
|---|---|
| Roles abiertos publicados | 15 |
| Plataformas en el directorio | 24 |
| Guías publicadas (`/guias/`) | 20 |
| Páginas generadas / sitemap | 56 |
| Links de referido cargados | 6 de 24 plataformas |
| Tests pytest | 106 en verde |
| Search Console | Verificado 1 dic; sitemap "Correcto", 56 descubiertas; indexación manual pedida para home, `/empleos/`, `/plataformas/`, `/guias/` (a 1 dic, 0 indexadas) |
| Stack | Estático (JSON → `build.py` → Cloudflare Pages), sin backend |
| Cadencia de datos | Revisión diaria de vacantes (~09:07) + sync al sitio |

**Lo que ya tiene y es diferencial:** español nativo en todo el sitio;
elegibilidad México/LATAM verificada rol por rol; dificultad visible
(sencilla / media / alta); paga transparente en USD con estimado mensual;
recomendador "¿Qué rol te conviene?" (3 preguntas, sin login); filtros
por plataforma, dificultad, tipo y paga + búsqueda; 20 guías en español;
JSON-LD `JobPosting` en los roles destacados de la home y `FAQPage`;
sitemap, robots, og:image; moneda local por país en construcción.

**Brechas conocidas ya registradas en `docs/AUDITORIA.md`:** soft 404
(cualquier URL inexistente devuelve 200 con la home; no existe
`404.html`); Rise Data Labs sin logo; newsletter con botón desactivado
(placeholder, sin backend); 2 roles sin paga publicada; la mayoría de
roles sin `hours_per_week` ni fecha de cierre.

---

## 1. Comparativa con la competencia

### 1.1 Tabla resumen

| | **TrabajaIA** | **Humans Wanted** | **TrainerGigs** | **aitrainer.work** | **aitraining.jobs** |
|---|---|---|---|---|---|
| URL | trabajaia.com | humanswanted.io | trainergigs.com | aitrainer.work | aitraining.jobs |
| Idioma | Español (nativo) | Inglés | Inglés + páginas de datos en español | Inglés | Inglés |
| Roles abiertos listados | 15 | 5.192 proyectos + 61.606 roles remotos | 3.222 | 6.048 | 4.901 |
| Plataformas leídas | 24 | 29 | ~12–20 visibles | 28 | 60 (88 seguidas) |
| Frecuencia de actualización | Diaria (manual) | Cada pocas horas | Diaria aprox. | Diaria | Cada hora |
| Elegibilidad por país | Verificada rol por rol (México/LATAM) | Filtro por país | Etiqueta por rol (países, "US only") | Ordena primero lo abierto en tu país | Páginas por país |
| Paga | Publicada por rol + mensual estimado | Mediana por profesión/campo | Mediana $36,50/h en 1.963 roles | Estimado propio marcado "our estimate" | Mediana $50/h en 3.226 tasas; metodología publicada |
| Matching / recomendación | Recomendador de 3 preguntas (sin login) | Entrevista de 3 min por voz/chat + ranking por paga | Por profesión, campo, país, plataforma | Por campo, plataforma, país | Por tipo de trabajo (12), plataforma, país |
| Preparación por rol | Guías generales (20) | Prep-sheet + quiz de práctica por rol | "AI Training School" (9 lecciones gratis) | Guía paso a paso | Práctica de entrevista con IA |
| Seguimiento de postulaciones | No | No (matches por email/SMS) | Sí: estrella / aplicado / más tarde (atajos de teclado) | Talent Pool (3.201 trainers) | No |
| Alertas | No (placeholder) | Email + SMS 2×/semana | Email de roles nuevos | Notificación diaria del navegador (sin cuenta) + Telegram | Email semanal |
| Cuentas de usuario | No (fase 2) | Sí (perfil por entrevista) | No (estado local en el navegador) | Talent Pool | No |
| Contenido / datos propios | 20 guías en español | "¿La IA va a quitarme el trabajo?" (paga por profesión) | Páginas por profesión y por variante de español | FAQ con datos (velocidad de pago por plataforma, % tiempo parcial) | "AI Training Jobs Index" (informe diario de mercado), calculadora de ingresos, detector de estafas |
| Monetización | Referidos (6/24 cargados; cobro solo si contratan y trabajan) | Pro $10–20/mes (sin comisión sobre lo que ganas) | Referidos (declarados: "Some Apply links are referral links") | Referidos + certificación de pago | Referidos (declarados) |
| SEO / Discover | GSC verificado, sitemap, JSON-LD | Blog + herramientas interactivas | Páginas por profesión/país/idioma | Páginas por campo/plataforma/país | 88 páginas de plataforma + índice de mercado |

### 1.2 Humans Wanted (humanswanted.io) — el modelo a batir

**Qué hacen mejor:**
- **Escala y frescura:** 5.192 proyectos pagos leídos cada pocas horas.
  TrabajaIA tiene 15 roles revisados a diario. La diferencia es de dos
  órdenes de magnitud y viene de leer los tableros de empleo de forma
  automatizada, no de curación manual.
- **Matching sin fricción:** una entrevista de 3 minutos (voz o chat)
  escribe tu perfil; los matches se ordenan por paga. El recomendador
  de TrabajaIA (3 preguntas) es el equivalente estático, pero no guarda
  perfil ni aprende.
- **Preparación por rol:** prep-sheet y quiz de práctica para cada
  vacante antes de aplicar. Es su gran diferenciador de conversión:
  el usuario llega preparado y aplica con más probabilidad de pasar.
- **Alertas que retienen:** email + SMS dos veces por semana con
  matches nuevos. TrabajaIA hoy no tiene ninguna forma de que el
  visitante vuelva.
- **Herramientas que atraen tráfico:** "¿La IA va a quitarme el
  trabajo?" (6 preguntas, paga por profesión con medianas reales) y
  un servidor MCP público con 34 herramientas (rangos de paga por
  campo/idioma/plataforma, verificación de plataformas, kits de
  aplicación, práctica de entrevista, revisión de mensajes de
  reclutadores contra estafas). Es contenido interactivo que genera
  enlaces y búsquedas.
- **Monetización sin conflicto:** Pro de $10–20/mes y "nunca tomamos
  un porcentaje de lo que ganas". No dependen de que te contraten.

**Qué les falta (hueco para TrabajaIA):**
- **Nada en español.** Todo el producto, las guías y el matching son
  en inglés. Un hispanohablante de México que no domina el inglés
  no puede usarlo bien.
- **Sin contexto latinoamericano:** no hay páginas de "cómo te pagan
  en México", impuestos, PayPal/Wise/Stripe desde LATAM, ni
  verificación de elegibilidad específica por país latinoamericano.
- **Sin curación humana visible:** es un lector de tableros; no hay
  una persona que haya aplicado, pasado la entrevista y cuente cómo
  es (Cassiel sí: calificó en Alignerr, aplicó en Mercor, etc.).

### 1.3 TrainerGigs (trainergigs.com) — el más parecido en mecánica

**Qué hacen mejor:**
- **Volumen con orden:** 3.222 listados navegables por profesión
  (abogados, médicos, finanzas, software, científicos, enfermería,
  escritores, estudiantes…), campo, plataforma y país (220 países
  nombrados). La navegación por profesión es el descubrimiento que
  a TrabajaIA le falta: hoy solo hay 8 categorías en la home.
- **Seguimiento sin cuentas:** estrella / aplicado / más tarde /
  "no es para mí" con atajos de teclado, guardado en el navegador.
  Es exactamente la fase 2 de TrabajaIA (cuentas + seguimiento)
  pero sin backend. Copiable en estático con `localStorage`.
- **Páginas en español con datos:** `/es-entrenar-ia-en-espanol`
  reúne 111 trabajos que piden español (mediana US$36/h), con
  desglose por variante (español de México: 15 trabajos, US$8–80/h;
  de Latinoamérica: 12; de Argentina, Perú, Chile, Colombia…).
  **Ya existe una versión en español de la competencia**, aunque sea
  una página de datos y el resto del sitio sea inglés. La ventana
  de ser "el primero en español" se está cerrando.
- **Transparencia de referidos:** "Some Apply links are referral
  links. How referrals work" — lo declaran en la home, como
  TrabajaIA hace en su FAQ.
- **Escuela gratuita:** 9 lecciones gratis ("AI Training School"),
  equivalente a las guías de TrabajaIA pero con formato curso.

**Qué les falta:**
- **Sin elegibilidad verificada por país latinoamericano** más allá
  de la etiqueta del rol; sin guías de cobro/impuestos por país.
- **Sin dificultad visible** por rol; sin "qué esperar en la
  prueba" por plataforma.
- **El listado es ruidoso:** muchos roles viejos (se ven entradas
  de hace 3–12 meses) y la home prioriza roles de EE. UU.

### 1.4 aitrainer.work — el tablero con comunidad

**Qué hacen mejor:**
- **Volumen + orden por país:** 6.048 empleos de 28 plataformas,
  con el orden destacado mostrando primero los roles abiertos en
  tu país.
- **Alertas sin fricción:** una notificación diaria del navegador,
  sin email ni cuenta; canal de Telegram (@aitrainerwork).
- **Talent Pool:** 3.201 trainers registrados; "te presentamos
  cuando un rol encaje con tu perfil". Es captación de oferta, no
  solo de demanda.
- **FAQ basada en datos:** cuánto pagan las tareas generales
  ($23/h) vs. expertos ($80/h), qué plataformas pagan semanal
  (Outlier, Alignerr, Mercor) vs. mensual (Turing, RemoExperts),
  92% de los contratos por debajo de 30 h/semana, 58% sin límite
  de país. Es contenido que responde preguntas reales con cifras
  del propio tablero.
- **Páginas de plataforma con reseñas de trabajadores y términos
  de pago.** TrabajaIA tiene fichas de plataforma, pero sin
  reseñas ni condiciones de cobro comparadas.

**Qué les falta:**
- **Paga estimada sin marcar con claridad en el listado** ("our
  estimate" aparece en la tarjeta, pero es fácil leerlo como paga
  real). TrabajaIA es más honesta aquí: solo publica lo verificado
  y marca "no publicada" cuando no hay dato.
- **Sin español, sin foco LATAM, sin guías de aplicación por
  plataforma en profundidad.**

### 1.5 aitraining.jobs — el de los datos

**Qué hacen mejor:**
- **Escala y método:** 4.901 roles de 60 plataformas leídos cada
  hora; 88 plataformas seguidas; metodología de medición publicada
  (deduplicación, exclusión de "hasta $X/h", tamaños de muestra).
  Esa transparencia metodológica genera confianza y enlaces.
- **"AI Training Jobs Index":** informe de mercado reconstruido a
  diario (roles −9,6%, roles nuevos/semana +110,9%, mediana
  $50→$40/h, clics por rol 0,18→7,46/semana). Es el tipo de
  contenido propio que ningún agregador pequeño tiene y que
  periodistas y blogs citan.
- **Herramientas:** calculadora de ingresos, detector de estafas
  ("Is this offer real?"), práctica de entrevista con IA,
  comparador de plataformas lado a lado, páginas por país.
- **Navegación por tipo de trabajo** (12 categorías con conteos:
  expertos de dominio 2.046, multilingüe 815, transcripción 605…).

**Qué les falta:**
- **Sin español, sin foco LATAM, sin curación humana** (es un
  lector automatizado; no hay experiencia propia de aplicación).
- **Sin alertas personalizadas por perfil** (solo email semanal
  genérico).

### 1.6 Tableros generales (Indeed MX, Glassdoor, RemotosLatam)

- Publican los mismos roles (p. ej. los de Invisible/Meridial en
  español en Indeed MX) con escala masiva, pero **sin especialización**:
  no distinguen entrenamiento de IA de cualquier empleo remoto, no
  verifican elegibilidad, no explican el proceso de aplicación ni
  la paga real. No son competencia directa; son el lugar donde el
  usuario se pierde. TrabajaIA gana ahí por enfoque, no por volumen.

### 1.7 One6 (one6.ai)

- Sitio en español que recluta colaboradores para **una sola
  plataforma** (anotación, evaluación, voz, revisión experta), con
  formulario de solicitud y FAQ anti-estafa. No es agregador, pero
  demuestra que hay demanda de contenido en español y que el
  formato "cómo funciona en 4 pasos + qué puedes esperar + FAQ"
  funciona en este público. No compite con TrabajaIA; es un ejemplo
  de tono y estructura en español.

---

## 2. Dónde gana y dónde pierde TrabajaIA

**Ventaja defendible (el foso):**
1. **Español nativo + contexto mexicano/latinoamericano.** Nadie
   más lo hace con esta profundidad: elegibilidad verificada,
   guías de cobro e impuestos, dificultad, proceso de aplicación
   contado por alguien que lo vivió.
2. **Curación humana verificada.** 15 roles, todos revisados contra
   la publicación original, con fecha de verificación visible. Los
   competidores leen tableros; TrabajaIA certifica.
3. **Confianza por transparencia.** Paga con moneda explícita
   (USD), "no publicada" cuando no hay dato, política de referidos
   declarada, sin promesas de sueldo garantizado.

**Dónde pierde hoy (por orden de daño):**
1. **Volumen:** 15 roles frente a 3.000–6.000. Un visitante que
   busca "trabajos de entrenamiento de IA" y no encuentra su
   perfil se va. La curación no compensa si la cobertura es
   demasiado estrecha.
2. **Retención cero:** sin alertas, sin cuentas, sin seguimiento
   de postulaciones, el visitante es de una sola visita. Los
   competidores lo retienen con email/SMS/notificaciones.
3. **Descubrimiento:** sin páginas de detalle por rol, sin páginas
   por país ni por profesión, el sitio tiene 56 URLs frente a los
   miles de los competidores. El SEO long-tail es casi inexistente.
4. **Fuga de tráfico:** varios botones "Aplicar" enlazan a
   **agregadores competidores** (aitrainer.work, aitrainerhq.com,
   remotive.com, talent.com) en vez de a la página de aplicación
   de la propia plataforma. TrabajaIA envía a sus visitantes a
   Humans Wanted / TrainerGigs / aitrainer.work.
5. **Cobertura de plataformas:** 24 frente a 60–88 seguidas por
   los competidores. Faltan plataformas ya investigadas
   (Welo Data, Prolific, SuperAnnotate, AfterQuery, Braintrust,
   OpenTrain, Perle Labs, IXO, Snorkel AI, Vals AI, Innodata) y
   otras por descubrir.
6. **Monetización:** 6/24 referidos cargados; el modelo cobra solo
   cuando alguien es contratado y trabaja (lag de 1–2 meses).
   Sin volumen ni retención, el primer ingreso tarda meses.

**Regla estratégica que se deduce:** no se puede competir por
volumen contra lectores automatizados con curación manual. La
estrategia es **profundidad sobre amplitud**: menos roles, pero
cada uno con página propia, preparación, seguimiento y contexto
que el lector automatizado no tiene. Y crecer la cobertura con
automatización parcial (lectura de tableros + verificación humana),
no solo a mano.

---

## 3. Backlog priorizado

Impacto: A = alto, M = medio, B = bajo. Esfuerzo: S = horas,
M = días, L = semanas (L* = necesita backend o decisión de Cassiel).
Estado: ✦ = ya propuesto en `docs/` (MEJORA_CONTINUA / PROPUESTA_* /
VISION_FUTURA / PLAN_PROYECCION), ○ = nuevo de este análisis.

### P0 — Higiene y fugas (esta semana)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| P0-1 | `404.html` real (Cloudflare Pages lo sirve con 404) ✦ | A (SEO) | S | Propuesto 1 dic, pendiente. Corta el soft 404 y el gasto de presupuesto de rastreo |
| P0-2 | Dejar de enlazar "Aplicar" a agregadores competidores ○ | A (conversión) | S–M | Cada rol debe enlazar a la página de aplicación de su plataforma; si no existe link directo, la página de detalle del rol explica cómo aplicar. Hoy varios roles fugan a aitrainer.work / remotive / talent.com |
| P0-3 | Alinear la regla de paga: README dice piso $10/h pero el sitio publica roles de $6–$9/h y la FAQ dice "de $6 a $160" ○ | M (confianza) | S | Decidir y documentar: o se aplica el piso, o se cambia la regla a "roles sencillos desde $6 con aviso". La contradicción actual es un riesgo de credibilidad |
| P0-4 | Logo de Rise Data Labs (asset faltante) ✦ | B | S | Registrado desde la auditoría v3 |
| P0-5 | Marcar el mensual estimado como estimado cuando `hours_per_week` es nulo (hoy asume 25 h/semana sin decirlo) ○ | M (confianza) | S | "Hasta $X USD/mes aprox. · 25 h/semana" se lee como dato cuando las horas no se conocen; añadir "si trabajaras 25 h/semana" o no mostrar mensual sin horas |

### P1 — Producto y descubrimiento (diciembre–enero, estático)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| P1-1 | **Páginas de detalle por rol** `/empleos/<slug>/` ○ | A (SEO + conversión) | M | Cada rol con página propia: resumen, paga, dificultad, horas, cierre, "qué esperar en la prueba", cómo aplicar (link con referido), roles y guías relacionadas, JSON-LD `JobPosting` completo. Es el mayor multiplicador de URLs indexables y de long-tail ("Spanish Language Evaluator Rise Data Labs") |
| P1-2 | **Seguimiento de postulaciones sin cuentas** (`localStorage`): guardar rol, "me postulé", notas ○ | A (retención) | M | Paridad con TrainerGigs sin backend. Página "Mis postulaciones" local; el estado viaja con el navegador, sin datos personales. Puente natural hacia las cuentas de fase 2 |
| P1-3 | **Alertas por correo v1** (Buttondown, gratis) + RSS ✦ | A (retención) | M | Newsletter semanal con roles nuevos (del sync log) + `/rss.xml`. El plan de newsletter ya existe (`docs/NEWSLETTER_PLAN.md`); la v1 no necesita backend, solo el envío |
| P1-4 | **Calculadora de sueldo** `/calculadora/` ✦ | A (tráfico + conversión) | M | Rama `draft/calculadora` existente, pendiente de aprobación de Cassiel. Es la herramienta interactiva que los competidores ya tienen (aitraining.jobs) y que genera enlaces y búsquedas |
| P1-5 | **Páginas por país LATAM** (`/mexico/`, `/colombia/`, `/argentina/`, `/chile/`, `/peru/`) ✦ | A (SEO) | M–L | Requiere ampliar el modelo de datos más allá de `mexico_eligible` (elegibilidad por país). Es el long-tail geográfico que los competidores ingleses no cubren en español |
| P1-6 | **Páginas por profesión/área** (`/areas/finanzas/`, `/areas/salud/`…) ○ | A (SEO) | M | Paridad con TrainerGigs/Humans Wanted. Reutiliza el campo `type` de roles; cada página con roles, paga típica y guías |
| P1-7 | **"¿Es confiable?" por plataforma + guía anti-estafa** ✦ | A (SEO + confianza) | M | La guía anti-estafa ya está publicada (post 9). Falta la sección por plataforma; es la búsqueda con más intención en español según la investigación del 1 dic |
| P1-8 | **Glosario** `/glosario/` ✦ | M (SEO) | S–M | Rama `draft/glosario` existente (15 definiciones). Quick win de long-tail |
| P1-9 | **Página "Cuánto se gana" con estadísticas propias** ○ | A (tráfico + enlaces) | M | Mediana y rangos por plataforma/campo/idioma calculados desde `roles.json` + `platforms.json`, con metodología y tamaño de muestra visibles (como aitraining.jobs). **Caveat:** con 15 roles la muestra es delgada; publicar solo cuando haya ≥30 roles o marcar la muestra |
| P1-10 | **Bloque "Qué esperar en la prueba" por rol/plataforma** ✦ | M (conversión) | M | Prep-sheet estilo Humans Wanted, en español, desde la experiencia real (Alignerr/Zara, micro1, Mercor). Empieza con las 6 plataformas con referido |
| P1-11 | **Ordenar `/empleos/`** (paga, más recientes, más fáciles) + contar resultados ○ | M (UX) | S | Los filtros existen; falta el orden. Es lo primero que un visitante compara |
| P1-12 | **Novedades v1** `/novedades/` (feed estático + RSS) ✦ | M (retención + SEO) | M | Propuesta en MEJORA_CONTINUA (P3). Roles nuevos de los últimos 7 días + últimas guías; compromiso editorial 1–3/semana |
| P1-13 | **Compartir por WhatsApp** en roles y guías ○ | M (difusión) | S | En LATAM el descubrimiento es por WhatsApp más que por email; un botón de compartir es distribución gratis |

### P2 — Crecimiento de cobertura y datos (enero–febrero)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| P2-1 | **Ampliar plataformas 24 → 30+** (Welo Data, Prolific, SuperAnnotate, AfterQuery, Braintrust, OpenTrain, Innodata, Perle Labs, IXO…) ○ | A (volumen) | M | Varias ya investigadas el 1 dic. Cada plataforma nueva es una página indexable + roles nuevos |
| P2-2 | **Lectura semiautomatizada de tableros** (feeds de Mercor, Alignerr, micro1…) + verificación humana ○ | A (volumen) | L | Es como los competidores consiguen escala. Sin esto, la curación manual no pasa de ~40 roles. Mantener la verificación humana como filtro de calidad |
| P2-3 | **Completar referidos 6/24 → 24/24** (y por rol donde aplique: micro1, Alignerr) ✦ | A (ingresos) | L* | Depende de las sesiones de Cassiel. Es el cuello de botella de monetización; sin esto la regla "solo con referido" no puede activarse |
| P2-4 | **Versión en inglés `/en/`** ✦ | M (tráfico) | M | En el plan para enero. Duplica el público, pero divide el esfuerzo; solo después de estabilizar el español |
| P2-5 | **Guías comparativas** ("Mercor vs DataAnnotation", "mejores plataformas para empezar sin experiencia") ○ | M (SEO) | M | Contenido de comparación con alta intención; enlaza a roles y referidos |
| P2-6 | **Datos de frescura:** "verificado hace X días", re-verificación y cierre automático de roles no vistos en N días ○ | M (confianza) | M | Los competidores muestran "hace X días"; TrabajaIA muestra fecha de verificación pero no caduca roles viejos |
| P2-7 | **Canal de WhatsApp + comunidad** ✦ | M (retención) | M | En el plan para enero; el canal es el equivalente latinoamericano al email de los competidores |

### P3 — Fase 2 con backend (febrero en adelante, ya en VISION_FUTURA)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| P3-1 | Cuentas + seguimiento de postulaciones en servidor + recomendaciones por perfil ✦ | A | L* | Cloudflare Workers + D1 (opción ya evaluada). La v1 en `localStorage` (P1-2) es el prototipo |
| P3-2 | Newsletter personalizado por perfil ✦ | A | L* | Con los datos del perfil; cada vacante con referido |
| P3-3 | Subida de CV con recomendaciones automáticas ✦ | A | L* | En el plan para abril |
| P3-4 | Personalización por país (contenido y plataformas por país/idioma/experiencia) ✦ | M | L* | En el plan para marzo |
| P3-5 | Feed de noticias/recomendaciones ✦ | M | L* | Novedades v1 (P1-12) es el adelanto estático |

### SEO / Google Discover (transversal)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| S-1 | Indexación: vigilar que las 56 URLs se indexen; pedir indexación de cada guía nueva al publicar ✦ | A | S | A 1 dic, 0 indexadas. Sin indexación, el resto del SEO no existe |
| S-2 | Bing Webmaster (importar desde Search Console) ✦ | M | S | Propuesto 1 dic, pendiente de visto bueno |
| S-3 | `JobPosting` en todas las páginas de rol (hoy solo 6 en home) + `BreadcrumbList` ○ | A | S–M | Va con P1-1; es el marcado que Google usa para empleos |
| S-4 | Imágenes grandes en guías + `BlogPosting` con autor y fecha de actualización ○ | M | S–M | Las guías ya tienen `BlogPosting`; añadir autor visible y "actualizado el" refuerza Discover |
| S-5 | Backlinks gratuitos: PRs a listas awesome, Product Hunt, cross-post con canonical, respuestas útiles en Reddit/Quora ✦ | M | M | Propuesto 1 dic; depende de Cassiel para lo público |
| S-6 | Velocidad: el sitio ya es ligero (CSS ~20 KB, estático en Cloudflare). Mantener: `loading="lazy"` en imágenes bajo el fold, preconnect a fuentes si se usan ○ | B | S | No es el cuello de botella; no invertir aquí antes que en contenido y retención |
| S-7 | Datos estructurados de preguntas frecuentes en páginas de plataforma ○ | M | S | Reutilizar el patrón FAQPage de la home |

---

## 4. Las 3 mejoras para empezar

### 1. Páginas de detalle por rol — `/empleos/<slug>/` (P1-1)

**Por qué primero:** es el mayor multiplicador. Hoy un rol solo existe
como tarjeta en un listado; con página propia, cada rol es una URL
indexable con long-tail ("Spanish Language Evaluator Rise Data Labs",
"Rubrics Expert Mercor"), con `JobPosting` completo, con su
prep-sheet y con el botón de aplicar con referido. Es también lo que
corta la fuga de tráfico (P0-2): la página explica cómo aplicar y
enlaza a la plataforma, no a otro agregador. Y es el inventario que
las alertas, el newsletter y el recomendador van a enlazar después.

**Definición de hecho:** plantilla nueva en el build; 15 páginas
generadas; cada una con resumen, paga, dificultad, horas, cierre,
"qué esperar", aplicar (referido si existe), roles y guías
relacionadas, `JobPosting` + `BreadcrumbList`; sitemap actualizado;
tests en verde; despliegue y verificación en vivo.

**Esfuerzo:** días (M). 100% estático, sin decisiones de Cassiel
salvo la revisión del texto de la plantilla.

### 2. Seguimiento de postulaciones sin cuentas — "Mis postulaciones" (P1-2)

**Por qué segundo:** es la retención que hoy no existe, sin esperar
al backend de febrero. TrainerGigs demuestra que funciona sin
cuentas: guardar, "me postulé", "más tarde", con `localStorage`.
Convierte una visita única en visitas de vuelta (el usuario vuelve
a ver el estado de sus aplicaciones) y es el prototipo exacto de la
fase 2: cuando lleguen las cuentas, el modelo de datos ya existe.

**Definición de hecho:** botones Guardar / Me postulé en cada tarjeta
de rol y en la página de detalle; página "Mis postulaciones" con el
listado local, filtros por estado y enlace para quitar; sin enviar
ningún dato a ningún servidor; tests en verde; verificación en vivo
en escritorio y móvil.

**Esfuerzo:** días (M). 100% estático, sin backend, sin privacidad
que gestionar.

### 3. Alertas por correo v1 + RSS (P1-3)

**Por qué tercero:** cierra el círculo retención → tráfico →
ingresos. Hoy el visitante que no aplica en su primera visita se
pierde para siempre. Un correo semanal con los roles nuevos (salido
del sync log que ya existe) + un `/rss.xml` convierte el flujo
diario de vacantes en audiencia recurrente, y esa audiencia es la
que luego recibe el newsletter personalizado de fase 2 y hace clic
en referidos. Buttondown es gratis y el plan ya está escrito
(`docs/NEWSLETTER_PLAN.md`).

**Definición de hecho:** cuenta Buttondown creada; formulario real
en la home (sustituye al botón desactivado); primer envío con los
roles nuevos de la semana; `/rss.xml` generado en el build y
verificado; textos aprobados por Cassiel.

**Esfuerzo:** días (M). Requiere una decisión de Cassiel (el correo
y el texto del primer envío), pero no backend.

**Acompañando a las 3 (sin discusión):** P0-1 (`404.html`), P0-2
(links de aplicar a la plataforma, no a competidores) y P0-3
(alinear la regla de paga) salen con el siguiente despliegue: son
horas de trabajo y cortan daño activo de SEO, conversión y
confianza.

---

## 5. Riesgos y notas

- **La muestra es pequeña para estadísticas.** Con 15 roles, una
  página "Cuánto se gana" (P1-9) o un índice de mercado (estilo
  aitraining.jobs) sería engañosa si no muestra el tamaño de muestra.
  Publicar estadísticas solo con metodología y N visible, o esperar
  a ≥30 roles.
- **La regla "solo con referido" (VISION_FUTURA §5) choca con el
  crecimiento.** Hoy 18/24 plataformas no tienen referido; activar
  el filtro vaciaría el sitio. Secuencia correcta: primero crecer
  cobertura y cargar referidos (P2-3), después activar el filtro.
- **El modelo de ingresos tiene un lag estructural.** Los referidos
  pagan cuando la persona es contratada y trabaja (1–2 meses). El
  primer ingreso no llegará por publicar más roles, sino por
  retener visitantes (P1-2, P1-3) y convertirlos en aplicantes.
- **Los competidores ya tienen páginas en español.** TrainerGigs
  tiene la página de español con 111 trabajos; Humans Wanted y
  aitraining.jobs tienen páginas por país. La ventaja de "primero
  en español" es temporal: cada mes que pasa sin páginas por país
  y por profesión, la brecha se cierra.
- **Dependencia de Cassiel.** Varias mejoras P1 necesitan su texto
  o sus sesiones (calculadora, referidos, Product Hunt). El
  backlog está ordenado para que lo que no depende de él (P0,
  P1-1, P1-2, P1-5, P1-6, P1-8) avance sin bloquearse.

## Anexo — fuentes consultadas (2 dic 2026)

- https://trabajaia.com y https://trabajaia.com/empleos/ (en vivo)
- https://humanswanted.io y https://humanswanted.io/how-it-works
- https://trainergigs.com y https://trainergigs.com/es-entrenar-ia-en-espanol
- https://aitrainer.work
- https://aitraining.jobs
- https://www.one6.ai/es/contributors
- Repo: `README.md`, `docs/AUDITORIA.md`, `docs/MEJORA_CONTINUA_2026-12-01.md`,
  `docs/VISION_FUTURA.md`, `docs/PLAN_PROYECCION_3_6_MESES.md`,
  `docs/NEWSLETTER_PLAN.md`, `data/site.json`, `data/platforms.json`,
  `data/roles.json`
