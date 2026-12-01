# Propuesta: 2–3 secciones nuevas para TrabajaIA

> **Fecha:** 1 de diciembre de 2026
> **Autor:** especialista de producto (propuesta y especificación — NO es código, NO modifica el sitio)
> **Estado:** pendiente de revisión de Cassiel, sección por sección, como el resto de cambios visibles.

## Contexto verificado (1 dic 2026)

- **Inventario real:** 14 roles en `data/roles.json` (todos `open`), 24 plataformas en `data/platforms.json`, 41 páginas generadas. Blog `/guias/`: 6 posts publicados + 1 borrador (`como-armar-tu-perfil-para-que-te-seleccionen.md`, `draft: true`, fecha 2026-12-07). El post de Alignerr **sí está publicado** (está en `site/guias/`); el pendiente es el borrador del perfil.
- **Datos de paga disponibles hoy:** 12 de 14 roles tienen `pay` publicado; 2 no (`Spanish Language Evaluator` de Rise Data Labs y `AI Training Contributor – Spanish` de Lilt, ambos con `pay_note`). Solo 4 de 14 roles tienen `hours_per_week`. En plataformas, 19 de 24 tienen un rango numérico en USD/hora en `pay_range`; el resto dice "No publicada", "Varía por proyecto" o "Por proyecto (verificar cada uno)". Solo 4 de 24 plataformas tienen `referral_url` cargado.
- **Infraestructura reutilizable:** `build.py` ya tiene `parse_pay_top()` (extrae el tope de `"$85–110/hora"`), `compute_monthly_potential()` (tope × horas × 4.33) e inyecta `rates.json` en cada página; `main.js` ya detecta la moneda local por zona horaria + idioma del navegador (sin IP ni backend) y ya existe un recomendador por 3 preguntas en la portada. Todo eso se reutiliza, no se reinventa.
- **Hoja de ruta vigente (`docs/PLAN_PROYECCION_3_6_MESES.md`):** inglés `/en/` en enero 2027; backend (Workers + D1, cuentas, newsletter por perfil) en febrero 2027; **feed + personalización por país en marzo 2027**; subida de CV con recomendaciones en abril 2027.
- **Visión (`docs/VISION_FUTURA.md`):** personalización por país, feed, cuentas, newsletter por perfil, regla de solo-referidos (hoy inaplicable: 20 de 24 `referral_url` en `null`).

## Resumen y prioridad recomendada

| # | Sección | URL | Backend | Esfuerzo | Fase | Prioridad |
|---|---|---|---|---|---|---|
| 1 | Calculadora de sueldo (comparador de paga) | `/calculadora/` | No (estático + JS) | Medio | Ahora (dic 2026–ene 2027), fuera del plan pero sin choque | **1 — hacer primero** |
| 2 | Glosario de términos de IA | `/glosario/` | No (estático, generado) | Bajo | Ahora (dic 2026), encaja con la cadencia del blog | **2 — quick win** |
| 3 | Novedades (feed estático, versión reducida) | `/novedades/` | No en v1; sí en v2 (fase 2) | Medio (v1) | **Adelanta parcialmente** lo planeado para marzo 2027 | **3 — después de 1 y 2** |

**Descartado por ahora (no propuesto): guías por país.** Chocaría con la personalización por país planeada para marzo 2027 y hoy no existe el dato que la sostendría: `roles.json` y `platforms.json` solo tienen `mexico_eligible` (booleano / `"unverified"`), sin elegibilidad por país. Hacer guías por país ahora obligaría a inventar o investigar elegibilidad país por país para 24 plataformas, y duplicaría el trabajo de marzo. Se retoma cuando exista el campo de elegibilidad por país (ver §5).

---

## 1. Calculadora de sueldo — comparador de paga real

### Qué problema resuelve y para quién

Es la pregunta que todo visitante se hace antes de postular y que hoy el sitio solo responde a medias: **"¿cuánto ganaría yo, en mi moneda, con estas horas?"** Hoy la paga aparece como texto en cada tarjeta (`"$35/hora"`, `"Hasta 110 USD/hora"`) y el potencial mensual solo cuando el rol trae `hours_per_week` (4 de 14). El visitante tiene que hacer la multiplicación mental y convertir USD a MXN/COP/ARS por su cuenta — y el 1 dic 2026 Cassiel ya detectó que una cifra con `$` sin moneda se lee como pesos.

- **Para quién:** (a) el recién llegado que compara "¿me conviene un rol sencillo de $8/hora a 40 h o uno medio de $30/hora a 10 h?"; (b) el visitante de fuera de México que quiere ver la cifra en su moneda; (c) el que llega desde Google buscando "cuánto se gana entrenando IA" — es la búsqueda con más intención del nicho y hoy la atiende un solo post del blog.
- **Por qué es la prioridad 1:** es el mayor diferenciador frente a agregadores como Humans Wanted (que listan vacantes pero no dejan jugar con las cifras), usa datos que **ya existen**, no necesita backend, y cada resultado enlaza a roles reales con referido — es decir, convierte curiosidad en clics de aplicación, que es como el sitio gana dinero.

### Qué datos necesita y de dónde saldrían

| Dato | ¿Existe hoy? | Fuente / trabajo necesario |
|---|---|---|
| Paga por hora por rol (mín–máx) | **Sí, parcial.** 12/14 roles con `pay`; 2 con `pay: null` | `roles.json` (`pay`, `pay_note`). Reutilizar `parse_pay_top()` y añadir un `parse_pay_range()` que extraiga mínimo y máximo (hoy solo se extrae el tope). Los 2 roles sin paga **no entran** en la calculadora: se muestran como "paga no publicada" con enlace al rol, nunca con cifra inventada. |
| Horas por semana por rol | **Sí, escasa.** Solo 4/14 roles | `roles.json` (`hours_per_week`). La calculadora NO depende de este campo: las horas las elige el visitante con un deslizador (5–40 h/semana). El dato del rol solo sirve como valor sugerido cuando exista. |
| Rango de paga por plataforma | **Sí, parcial.** 19/24 con rango numérico USD/hora | `platforms.json` (`pay_range`). Solo entran los rangos parseables como números; los 5 restantes ("Varía por proyecto", etc.) se excluyen del comparador y se listan aparte como "paga por proyecto, verificar". |
| Tasas de cambio | **Sí, diaria** | `rates.json` (actualizado a diario por `sync_vacancies.py` desde open.er-api.com; hoy 1 dic 2026, MXN 19.66). La calculadora reutiliza el `rates_json` que `build.py` ya inyecta en cada página y la detección de moneda de `main.js` (zona horaria + idioma, sin IP). |
| Método de pago / frecuencia de cobro por plataforma | **No existe** | **No verificado.** No inventarlo. Si se quiere añadir ("te pagan semanal/mensual, por PayPal/Payoneer…"), hay que investigarlo plataforma por plataforma y añadir un campo opcional a `platforms.json`. Fuera del alcance de la v1. |
| Impuestos / retenciones por país | **No existe** | **No incluir.** Cada país retiene distinto y el sitio no es asesor fiscal. La calculadora muestra bruto en USD + equivalente local, con la advertencia explícita de que es bruto y estimado. |

**Verificación diaria:** ninguna nueva. La calculadora consume los mismos JSON que el sync diario ya actualiza; si un rol cierra o cambia de paga, la calculadora se actualiza sola en el siguiente build. Único requisito: el build debe fallar si un `pay` deja de ser parseable (test, ver §1.4).

### Boceto de estructura

- **URL:** `/calculadora/` — página propia, no un widget escondido en la portada (merece posicionar por sí sola en Google: "calculadora sueldo entrenamiento IA").
- **Qué muestra la página:**
  1. **Calculadora principal (arriba):** tres controles — (a) paga por hora (deslizador $6–150 USD/hora, con atajos: "rol sencillo ~$8", "medio ~$30", "experto ~$80"), (b) horas por semana (deslizador 5–40 h), (c) moneda (autodetectada por zona horaria/idioma, cambiable a mano entre las 18 monedas de `rates.json`). Resultado grande: **USD/mes estimado + equivalente en moneda local**, con la fecha de la tasa ("Tasa del 1 dic 2026, fuente ExchangeRate-API") y la advertencia "estimación bruta; la paga real depende del rol y de la plataforma".
  2. **Comparador de roles reales (abajo):** tabla generada desde `roles.json` con los roles que tienen paga: rol, plataforma, dificultad, paga/hora (rango), y mensual estimado a 10 / 20 / 40 h por semana (tres columnas, calculadas en el build con `compute_monthly_potential()`). Cada fila enlaza a `/empleos/#<id>` y al botón de aplicar (con referido cuando exista). Los 2 roles sin paga aparecen al final de la tabla como "paga no publicada".
  3. **Comparador de plataformas:** mini-tabla desde `platforms.json` con los 19 rangos numéricos (mín–máx USD/hora) ordenados por tope, con enlace a `/plataformas/<id>`.
  4. **Aclaración honesta (caja fija):** "Estos números salen de las vacantes publicadas que verificamos a diario. No son un salario garantizado: la mayoría de plataformas pagan por hora trabajada o por tarea, no hay sueldo fijo, y la disponibilidad de tareas varía."
- **Navegación:** enlace en el header junto a Guías ("Calculadora"), tarjeta destacada en la portada bajo el recomendador ("¿Cuánto ganarías? Calcúlalo"), enlace desde el post `/guias/comparativa-pagas-plataformas-ia-2026` y desde cada tarjeta de rol ("ver en la calculadora"). La calculadora, a su vez, enlaza de vuelta a `/empleos/` con los filtros ya puestos (reutiliza el sistema de `params` de `main.js`: p. ej. `/empleos/?minimo=30`).

### Qué habría que construir y esfuerzo estimado

**Esfuerzo: medio** (1–2 días de trabajo concentrado, sin contar revisión de Cassiel).

- **Nuevos datos:** ninguno obligatorio. Opcional: campo `pay_min`/`pay_max` derivado en build (no en el JSON a mano) para no duplicar la fuente de verdad.
- **Plantillas:** `src/templates/calculadora.html` nueva + `src/templates/partials/calculator_table.html` (o generar las tablas dentro de la misma plantilla). Reutilizar `base.html`, header y footer.
- **`build.py`:** (a) función `parse_pay_range()` (mín/máx) y validación de que todo `pay` con `/hora` sea parseable — si no, el build falla con mensaje claro; (b) generar `/calculadora/index.html` con las dos tablas precalculadas (los números mensuales se calculan en el build, no en el cliente, para que el HTML ya lleve las cifras correctas); (c) añadir `/calculadora/` al sitemap; (d) añadir el enlace en `header.html` y en `render_page()` (nueva entrada de nav `calculadora`).
- **JS:** ampliar `src/templates/main.js` con `initCalculator()` (deslizadores → cálculo en vivo → conversión con `rates_json` ya inyectado). Reutilizar `detectVisitorCurrency()` y `formatLocalAmount()` existentes. Sin librerías nuevas.
- **CSS:** estilos para deslizadores, cifra grande de resultado y tablas comparativas (reutilizar `.cards-grid`, `.badge`, `.stat-*` donde se pueda).
- **Tests:** en `tests/test_build.py`: que todo `pay` de rol con `/hora` sea parseable; que la tabla de la calculadora incluya exactamente los roles con paga; que ningún rol sin paga aparezca con cifra; que el mensual estimado coincida con `compute_monthly_potential()`. En `tests/test_sync.py` si hiciera falta: nada nuevo.
- **Docs:** actualizar `docs/DATA_SCHEMA.md` (regla: el `pay` debe seguir el formato parseable) y `docs/PLAN_PROYECCION_3_6_MESES.md` (anotar la sección como añadido de diciembre, fuera del plan original).

### Backend y fase

- **Funciona 100% en estático.** Los cálculos mensuales de la tabla se hacen en el build; la parte interactiva es JS en el navegador con datos ya inyectados. **No necesita backend ni fase 2.**
- **Encaje en el plan:** no estaba planeada; es un añadido de diciembre 2026 que **no desplaza nada** (no toca el feed de marzo, ni las cuentas de febrero, ni el inglés de enero). Se puede construir en la semana 2–3 de diciembre, en el hueco de "revisión de las demás secciones una por una". Si el tiempo aprieta, se pospone a enero sin romper el plan, porque no es prerrequisito de ninguna fase.

### Riesgos / qué NO hacer

- **NO presentar el mensual como sueldo garantizado.** Son estimaciones brutas a horas elegidas por el visitante; la mayoría de plataformas no garantizan horas. La advertencia debe estar junto al resultado, no escondida en el footer.
- **NO convertir paga por tarea a por hora.** DataForce paga `$54/tarea`; eso no es `$54/hora` y no entra en la calculadora. Si una plataforma solo paga por tarea/proyecto, queda fuera del comparador con su etiqueta honesta.
- **NO usar el mínimo del rango como "típico" ni el máximo como "lo normal".** Mostrar siempre el rango completo (mín–máx) y etiquetar el mensual como "hasta …" cuando use el tope, igual que ya hacen las tarjetas de rol.
- **NO inventar tasas ni redondear la moneda local a cifras que parezcan exactas.** Mostrar la fecha de la tasa y usar "≈" en el equivalente local, como ya hace `main.js`.
- **NO meter métodos de pago, impuestos ni "cuánto ganarías neto" sin datos verificados.** Eso es v2 y exige investigación por plataforma y por país.
- **Riesgo de frescura:** si un rol con paga alta cierra y el sync tarda en marcarlo `closed`, la tabla lo seguirá mostrando. Mitigación: la tabla solo incluye roles `open` (el build ya filtra) y la auditoría semanal ya revisa roles de más de 60 días.

---

## 2. Glosario de términos de IA

### Qué problema resuelve y para quién

El visitante nuevo no entiende la mitad de las vacantes: **¿qué es RLHF, una rúbrica, un red team, un SME, un "prompt", "alucinación", "anotación"?** Hoy esas palabras aparecen en los roles y en las guías sin explicación, o explicadas de pasada dentro de un post largo. El que no sabe qué significa "RLHF" no postula, o postula a ciegas a un rol que no entiende.

- **Para quién:** (a) el principiante absoluto que llega por primera vez y necesita orientarse en 5 minutos; (b) el que lee una vacante en inglés y no conoce el término en español; (c) Google: cada término es una búsqueda long-tail ("qué es RLHF", "qué es un SME en IA") que hoy no captura nadie en español para este nicho.
- **Por qué segundo:** es el esfuerzo más bajo de las tres, refuerza el posicionamiento de "sitio que te explica, no solo que te lista vacantes", y alimenta al resto del sitio: cada término enlaza a los roles y guías donde aparece.

### Qué datos necesita y de dónde saldrían

| Dato | ¿Existe hoy? | Fuente / trabajo necesario |
|---|---|---|
| Términos y definiciones | **No existe** | **Hay que crearlo:** nuevo `data/glossary.json`. Contenido redactado por Cassiel/Manolo (no generado a ciegas): término en inglés, término en español si lo hay, definición de 1–3 líneas en lenguaje llano, ejemplo de uso en un rol real, y enlaces a roles/guías relacionados. Lista inicial propuesta (12–15 términos, verificables contra las vacantes reales): RLHF, rúbrica, red teaming / evaluación adversarial, SME (experto en la materia), anotación / etiquetado, alucinación, prompt, evaluación de modelos, QA rater, fine-tuning, datos sintéticos, sesgo, consenso / acuerdo entre anotadores, benchmark. **No verificado:** la lista final y las definiciones exactas las aprueba Cassiel; ningún término se publica sin su visto bueno. |
| Relación término → roles | **Derivable** | En el build: buscar el término (o su `id`) en `title`/`summary`/`type` de `roles.json` y enlazar los roles donde aparece. No requiere campo nuevo en `roles.json`. Si un término no aparece en ningún rol vigente, se enlaza a la guía relacionada o se marca "sin roles abiertos ahora mismo". |
| Relación término → guías | **Derivable** | Igual, contra `data/posts/*.md` (título, tags, cuerpo). |

**Verificación diaria:** ninguna. El glosario es contenido editorial estable; solo se revisa cuando cambia un rol (p. ej. si aparece un término nuevo en las vacantes) o en la auditoría semanal. No depende de tasas ni de vacantes.

### Boceto de estructura

- **URL:** `/glosario/` (índice) + anclas `/glosario/#rlhf` por término (una sola página larga, no una página por término: con 12–15 términos no justifica 15 páginas y una sola página posiciona mejor como "glosario completo").
- **Qué muestra la página:**
  1. Índice alfabético arriba (A–Z, solo letras con términos) + buscador en vivo por JS (filtra términos mientras escribes; reutiliza el patrón de filtros de `/empleos/`).
  2. Cada término: nombre en inglés + equivalente en español, definición corta, "Ejemplo:" con una frase de una vacante real, y enlaces ("Ver roles de rúbricas →", "Guía: qué es el entrenamiento de IA →").
  3. Caja al final: "¿Falta un término? Escríbenos a cassiel.rom@gmail.com" (el `contact_email` ya existe en `site.json`; no es un formulario, es un mailto — sin backend).
- **Navegación:** enlace en el header (o en el footer si el header se satura — decisión de diseño con Cassiel) y, sobre todo, **enlaces contextuales**: cada vez que un término del glosario aparezca en una tarjeta de rol o en un post, enlaza a su ancla en `/glosario/`. En v1, al menos: enlace desde `/guias/que-es-el-entrenamiento-de-ia-y-cuanto-se-gana` y desde la portada ("¿No entiendes un término? Glosario →"). En v2 (opcional, esfuerzo bajo): auto-enlazado en el build — el renderizador de posts sustituye la primera aparición de cada término por un enlace al glosario.

### Qué habría que construir y esfuerzo estimado

**Esfuerzo: bajo** (medio día de código + el tiempo de redactar y aprobar 12–15 definiciones, que es el trabajo real).

- **Nuevos datos:** `data/glossary.json` (array: `id` slug, `term`, `term_es`, `definition`, `example`, `related_roles` derivado, `related_posts` derivado) + `data/schemas/glossary.schema.json` + validación en `build.py` (campos requeridos, `id` único, sin `<!-- REVISAR: -->`).
- **Plantillas:** `src/templates/glosario.html` nueva (una sola plantilla, sin parcial por término).
- **`build.py`:** cargar y validar el glosario; generar `/glosario/index.html`; añadir al sitemap; añadir enlace de navegación. Opcional v2: auto-enlazado de términos en posts y resúmenes de roles.
- **JS:** filtro/buscador en vivo (20 líneas, mismo patrón que los filtros existentes).
- **CSS:** estilos de índice alfabético y tarjetas de término (reutilizar `.cards-grid` / `.tag`).
- **Tests:** en `tests/test_build.py`: glosario válido, sin términos duplicados, toda definición no vacía, todo enlace relacionado apunta a un rol/post que existe.
- **Docs:** `docs/DATA_SCHEMA.md` (nueva sección del glosario) y anotar en el plan.

### Backend y fase

- **Funciona 100% en estático.** Es contenido generado como las guías. **No necesita backend ni fase 2.**
- **Encaje en el plan:** no estaba planeado, pero encaja en la cadencia de contenido de diciembre (3 posts/semana) y no desplaza nada: es una página de referencia, no una funcionalidad. Se puede publicar en diciembre junto con la calculadora, o en enero como contenido de la semana 3 ("calendario de tips y noticias").

### Riesgos / qué NO hacer

- **NO copiar definiciones de Wikipedia o de otro sitio.** Redactar en palabras propias y cortas, con el ejemplo sacado de una vacante real del sitio. Copiar es un problema de calidad y de SEO (contenido duplicado).
- **NO hacer definiciones largas ni académicas.** Si una definición necesita más de 3 líneas, ese término merece un post en `/guias/`, no una entrada de glosario. El glosario orienta; la guía profundiza.
- **NO publicar términos que no aparecen en ningún rol ni guía.** Un glosario de 40 términos genéricos de IA diluye el enfoque del sitio (entrenamiento de IA como trabajo). Cada término debe tener al menos un rol o una guía que lo use.
- **NO prometer que el glosario es exhaustivo.** Titularlo como lo que es: "los términos que vas a ver en las vacantes".
- **Riesgo de desactualización:** bajo; pero si un término cambia de significado en la industria (p. ej. qué cubre "red teaming"), la definición queda vieja. Mitigación: revisión en la auditoría mensual, no diaria.

---

## 3. Novedades — feed estático (adelanto parcial del feed de marzo 2027)

### Qué problema resuelve y para quién

Hoy el sitio no tiene forma de decir **"esto pasó esta semana"** salvo publicando un post largo en `/guias/` o esperando a la revisión diaria de vacantes. Un visitante que vuelve no ve qué cambió desde su última visita; un suscriptor potencial no tiene nada que seguir entre post y post. La visión futura (§2 de `VISION_FUTURA.md`) ya prevé una parte de feed con noticias, recomendaciones y tips, y el plan lo pone en **marzo 2027, semanas 1–2**, junto a la personalización por país.

- **Para quién:** (a) el visitante recurrente que quiere ver en 30 segundos qué hay de nuevo (roles nuevos, una plataforma que abrió referidos, un cambio de paga); (b) el que aún no está listo para postular y necesita una razón para volver; (c) el futuro suscriptor del newsletter: el feed es el contenido que luego se enviará por correo (febrero 2027, fase 2).
- **Por qué tercero y por qué adelantar solo una parte:** el feed completo y personalizado ("noticias para tu perfil") necesita cuentas + backend, y eso es febrero–marzo 2027 sin discusión. Pero la mitad del valor —**una lista cronológica curada de novedades cortas**— no necesita backend en absoluto y ya existe el material: la revisión diaria de vacantes (09:07) genera novedades reales cada día, y el blog ya lleva cadencia de 3 posts/semana. Adelantar la versión estática a diciembre/enero da retención y SEO ahora, y deja la personalización para su fecha.

### Qué datos necesita y de dónde saldrían

| Dato | ¿Existe hoy? | Fuente / trabajo necesario |
|---|---|---|
| Novedades (titular, fecha, texto corto, enlace) | **No existe como dato** | **Hay que crearlo:** nuevo `data/news.json` (array: `id`, `date`, `title`, `body` 1–3 líneas, `kind`: `nuevo-rol` / `plataforma` / `paga` / `tip` / `aviso`, `link` opcional a un rol, plataforma o guía). Lo redacta Manolo/Cassiel a partir de la revisión diaria; **no se genera automático desde `roles.json`** en v1 (una novedad es una frase editorial, no un volcado de datos). Regla: máximo 2–3 novedades por semana; si una semana no hay nada relevante, no se publica nada. |
| Roles nuevos de la semana | **Sí, derivable** | `roles.json` (`first_seen` de los últimos 7 días) — la página de novedades puede incluir automáticamente una sección "Roles nuevos esta semana" generada en el build, sin redactar nada. Esto ya es contenido real y fresco sin esfuerzo editorial. |
| Posts nuevos | **Sí** | `data/posts/*.md` (fecha) — sección automática "Últimas guías". |
| RSS | **No existe** | Generado en el build desde `news.json` + posts (`/rss.xml`), como ya sugiere `docs/PLAN_CRECIMIENTO.md` §Fase 1. Es retención gratis: lectores RSS y agregadores. Esfuerzo bajo, mismo build. |
| Noticias externas (cambios en plataformas, noticias del sector) | **No existe y no se propone verificarlo a diario** | **No verificado / fuera de alcance.** En v1 las novedades son solo hechos propios del sitio (roles, referidos, guías, avisos). Citar noticias externas exigiría verificar cada fuente y añade trabajo diario que hoy no existe. Si en el futuro se quiere, será una decisión editorial con su propio proceso, no un campo más del JSON. |

**Verificación diaria:** la novedad en sí no se "verifica" a diario; se redacta cuando ocurre algo real (nuevo rol, referido cargado, cambio de paga verificado en la revisión diaria). Lo automático (roles nuevos, guías nuevas) se deriva del sync diario que ya existe.

### Boceto de estructura

- **URL:** `/novedades/` (índice cronológico) + `/rss.xml` (feed RSS generado).
- **Qué muestra la página:**
  1. Lista cronológica inversa de novedades (fecha, etiqueta de tipo, titular, 1–3 líneas, enlace cuando lo haya). Filtro por tipo con los chips ya existentes (`chip`).
  2. Sección automática "Roles nuevos esta semana" (tarjetas compactas, reutilizando `role_card.html` o una versión reducida).
  3. Sección automática "Últimas guías" (3 post_cards).
  4. Caja de suscripción **honesta y sin backend**: "¿Quieres que te avisemos? De momento no hay newsletter por correo (llega en febrero 2027). Síguenos en LinkedIn / añade el RSS" + enlace al RSS y a LinkedIn. **No se pone un formulario que no guarda nada** — eso sería engañar al visitante.
- **Navegación:** enlace en el header ("Novedades") — o, si el header se satura, enlace destacado en la portada ("Esta semana en TrabajaIA →") + footer. Enlace RSS con el icono estándar en el footer y en la propia página. Cada novedad enlaza a su rol/plataforma/guía; las guías y los roles no necesitan enlazar de vuelta en v1.

### Qué habría que construir y esfuerzo estimado

**Esfuerzo: medio** (v1 estática; la v2 personalizada es trabajo de fase 2 y no se estima aquí).

- **Nuevos datos:** `data/news.json` + `data/schemas/news.schema.json` + validación en `build.py` (fecha válida, `kind` en enum, `link` https si existe, sin `<!-- REVISAR: -->`).
- **Plantillas:** `src/templates/novedades.html` nueva.
- **`build.py`:** cargar/validar `news.json`; generar `/novedades/index.html` (novedades + roles de los últimos 7 días por `first_seen` + últimos 3 posts); generar `/rss.xml` (novedades + posts, con fechas RFC 2822); añadir ambas rutas al sitemap (el RSS no va al sitemap); añadir enlace de navegación.
- **JS:** filtro por tipo (reutilizar patrón de chips). Nada más.
- **CSS:** estilos de lista cronológica y etiquetas de tipo (reutilizar `.badge`).
- **Tests:** en `tests/test_build.py`: novedades válidas, fechas no futuras, enlaces existentes (rol/plataforma/guía), RSS bien formado (XML parseable, fechas válidas), la sección "roles nuevos" coincide con `first_seen` ≤ 7 días.
- **Docs:** `docs/DATA_SCHEMA.md` (sección news) y actualizar `docs/PLAN_PROYECCION_3_6_MESES.md`: el feed de marzo 2027 se marca como "v1 estática adelantada a diciembre/enero; en marzo se hace la v2 personalizada con backend".

### Backend y fase — qué se adelanta y qué NO

- **v1: funciona 100% en estático. No necesita backend.** Es una lista generada en el build + RSS.
- **Qué se adelanta:** la parte editorial del feed planeado para marzo 2027 (semanas 1–2). **Justificación del adelanto:** el material ya existe (revisión diaria + cadencia del blog), el coste es medio-bajo, y da retención/SEO durante diciembre–febrero, los meses en que el sitio más necesita volver visitantes mientras llegan los referidos.
- **Qué NO se adelanta y sigue en su fecha:** (a) la personalización por país (marzo 2027, con su detección de moneda/país y el campo de elegibilidad por país que hoy no existe); (b) el feed personalizado por perfil y el newsletter por correo (febrero 2027, fase 2, necesitan Workers + D1); (c) las cuentas y el seguimiento de postulaciones (febrero 2027). La v1 no crea ninguna expectativa de esas funciones: la caja de suscripción dice explícitamente que el newsletter por correo llega en febrero 2027.
- **Riesgo de choque con el plan:** bajo si se documenta el adelanto como "v1 estática" y se deja la v2 en marzo. Si no se documenta, en marzo alguien puede creer que el feed "ya está hecho" y saltarse la personalización. Por eso el cambio al plan es parte obligatoria de esta tarea.

### Riesgos / qué NO hacer

- **NO publicar novedades sin nada que decir.** Un feed con 2 entradas en un mes es peor que no tener feed: parece abandonado. Compromiso editorial mínimo: si no hay 1 novedad real por semana, la sección "Roles nuevos esta semana" (automática) sostiene la página sola. Si ni siquiera hay roles nuevos, la página sigue siendo útil por las guías — pero si pasan 3 semanas sin novedad editorial, hay que decidir si la sección sigue o se pausa, no dejarla morir en silencio.
- **NO llamar "noticias en tiempo real" a una lista que se actualiza con el build diario.** Decir "actualizado a diario con la revisión de vacantes" (verdad) y no "en vivo" (mentira).
- **NO poner un formulario de suscripción que no funcione.** Sin backend no hay newsletter por correo; un formulario falso es la forma más rápida de perder confianza. Mailto + RSS + LinkedIn hasta febrero 2027.
- **NO mezclar opiniones con hechos en las novedades.** Una novedad dice qué pasó y enlaza a la fuente (el rol, la plataforma, la guía). La opinión ("esta plataforma nos gusta porque…") va en las guías, no en el feed.
- **NO inventar noticias del sector.** En v1 solo hechos propios y verificables del sitio. Si una plataforma cambia sus condiciones, la novedad cita la publicación original o no se publica.
- **Riesgo de carga editorial:** es la única de las tres secciones que exige trabajo recurrente (redactar 1–3 novedades/semana). Mitigación: la mitad de la página es automática (roles + guías); la parte editorial se alimenta de la revisión diaria que ya se hace a las 09:07, no de un proceso nuevo.

---

## 4. Comparativa rápida y recomendación

| Criterio | 1. Calculadora | 2. Glosario | 3. Novedades (v1) |
|---|---|---|---|
| Problema que resuelve | "¿Cuánto ganaría yo?" | "¿Qué significa esto?" | "¿Qué hay de nuevo?" |
| Datos nuevos a crear | Ninguno obligatorio | `glossary.json` (12–15 términos) | `news.json` (1–3/semana) |
| Datos que reutiliza | `roles.json`, `platforms.json`, `rates.json` | `roles.json`, posts | `roles.json`, posts |
| Backend | No | No | No (v1) |
| Esfuerzo | Medio | Bajo | Medio |
| Trabajo recurrente | Ninguno (sync diario existente) | Casi ninguno | Sí (1–3 novedades/semana) |
| Valor SEO | Alto ("cuánto se gana…") | Medio (long-tail por término) | Medio (frescura, RSS) |
| Valor de conversión | Alto (enlaza a aplicar) | Medio (reduce abandono) | Medio (retención, futuro newsletter) |
| Choque con el plan | Ninguno | Ninguno | Adelanta parte de marzo 2027 (documentar) |

**Orden recomendado:** calculadora → glosario → novedades (v1). Las dos primeras se pueden construir en diciembre sin compromiso recurrente; la tercera solo si Cassiel acepta el compromiso editorial de 1–3 novedades por semana (o acepta que la página viva de sus secciones automáticas).

## 5. Notas para la ejecución (cuando Cassiel apruebe)

1. **Revisión por sección, como siempre:** texto exacto (definiciones del glosario, advertencias de la calculadora, primeras novedades) aprobado por Cassiel antes de publicar. Nada se publica sin su visto bueno.
2. **Regla de solo-referidos:** cuando se active (hoy inaplicable, 20/24 `referral_url` en `null`), las tres secciones la heredan gratis: la calculadora y las novedades solo muestran roles cuya plataforma tenga referido, porque se generan desde los mismos `roles.json`/`platforms.json` filtrados por el build. Anotarlo en `docs/REFERIDOS.md` cuando toque.
3. **Guías por país (pospuesto, no descartado):** retomar en marzo 2027 junto a la personalización por país, cuando exista elegibilidad por país en los datos. Prerrequisito: añadir a `platforms.json` un campo de elegibilidad por país (p. ej. `eligible_countries` o `latam_eligible`) investigado plataforma por plataforma — trabajo de investigación, no de código.
4. **Inglés `/en/` (enero 2027):** las tres secciones nuevas deben nacer con su estructura lista para traducir (textos de interfaz en un solo lugar, no hardcodeados en cada plantilla). La calculadora es la más sensible: las cifras son universales, pero los textos ("estimación bruta", advertencias) necesitan su versión en inglés.
5. **Medición:** cuando cada sección se publique, anotar en el reporte mensual: visitas a la página (Web Analytics), clics salientes a aplicar desde la calculadora/novedades, y términos del glosario más visitados (por ancla, si Analytics lo permite). Sin medición, en el reporte de enero no se sabrá si valieron la pena.

## 6. Qué no se pudo verificar

- **No verificado:** las definiciones exactas del glosario (las redacta y aprueba Cassiel; la lista inicial de 12–15 términos es una propuesta, no un dato).
- **No verificado:** métodos y frecuencia de pago por plataforma (semanal/mensual, PayPal/Payoneer/Trolley) — no constan en `platforms.json` salvo menciones sueltas en `notes` (p. ej. Claru "paga por Trolley"). Por eso quedan fuera de la v1 de la calculadora.
- **No verificado:** si el header admite un quinto enlace sin romper el diseño móvil (hay 4 enlaces hoy: Inicio, Empleos, Plataformas, Guías). Con 3 secciones nuevas el header tendría 7 enlaces; es decisión de diseño (quizá Guías+Glosario+Novedades van en un segundo nivel o en el footer). No se propone una solución cerrada sin ver el CSS móvil.
- **No verificado:** el esfuerzo exacto en horas (las estimaciones "bajo/medio" son relativas al tamaño actual de `build.py` y a las plantillas existentes, no una medición).
- **Verificado parcialmente:** el conteo de posts — el encargo decía "6 posts publicados + 1 programado"; en el repo hay 7 archivos en `data/posts/`, 6 publicados en `site/guias/` y 1 con `draft: true` y fecha 2026-12-07 (`como-armar-tu-perfil-para-que-te-seleccionen.md`). El post de Alignerr está publicado, no es el pendiente.
