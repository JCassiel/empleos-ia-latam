# Plan del newsletter — TrabajaIA

> **Borrador, 1 dic 2026.** Preparación por escrito de la fase 2.
> **El newsletter por correo NO existe todavía**: no hay lista de
> suscriptores, no hay backend y **no hay ningún formulario en el
> sitio** (poner un formulario falso que no funcione está prohibido).
> Lo único que existe hoy como retención es el newsletter de LinkedIn
> (semanal, desde el perfil de Cassiel) y el canal de WhatsApp, ambos
> previstos en `docs/PLAN_CRECIMIENTO.md` sec. 6.
>
> Metas del plan general: 100 suscriptores el primer mes, **500
> suscriptores a 6 meses** (may 2027), newsletter real con backend en
> **febrero 2027** (`docs/PLAN_PROYECCION_3_6_MESES.md`).
>
> Todas las cifras de paga y todos los roles de este documento salen
> de `data/roles.json` y `data/platforms.json`. Las guías enlazadas
> existen en `trabajaia.com/guias/` o se marcan como borrador.
> No se inventó ningún suscriptor, apertura ni métrica: hoy son cero.

## 1. Texto de registro

Texto exacto propuesto para la sección de registro del sitio
(cuando exista el backend) y para la página de la newsletter.
El nombre de la sección en pantalla es **"Alertas de empleo"**
(`docs/PLAN_CRECIMIENTO.md` sec. 7: "Newsletter" es jerga; "alertas"
dice lo que el usuario gana).

**Titular:**

> Recibe los roles nuevos de la semana, antes de que se llenen

**Subtítulo:**

> TrabajaIA revisa cada día las plataformas de entrenamiento de IA
> que aceptan desde México y Latinoamérica. Cada semana te mandamos
> los roles nuevos, con su paga real y su dificultad, y una guía
> para postular mejor.

**Promesa concreta (lista, en la misma caja de registro):**

- 1 correo por semana, nada más.
- Solo roles verificados: remotos, elegibles desde tu país, con paga
  real y enlace directo para aplicar.
- Cada rol lleva su dificultad (sencilla / media / alta) para que
  sepas por dónde empezar.
- Cuando un rol encaje con tu perfil, te avisamos (a partir de la
  fase de cuentas; ver `docs/VISION_FUTURA.md` sec. 4).

**Frecuencia (visible junto al botón):**

> Un correo por semana, los viernes a las 10:00 (hora de Ciudad de
> México). Tardas 3 minutos en leerlo.

**Qué NO hace (visible junto al botón, no escondido en letra chica):**

> Sin spam. Sin vender ni compartir tu correo con nadie. Sin
> promesas de ingresos: te mostramos la paga real publicada por cada
> plataforma, no lo que "podrías ganar". Puedes darte de baja con un
> clic en cualquier correo.

**Campos del formulario (cuando exista):** solo correo electrónico.
El perfil (experiencia, área, paga mínima) se pide después, cuando
existan las cuentas de usuario (fase 2, `docs/VISION_FUTURA.md`
sec. 3): pedirlo ahora, sin backend que lo use, es pedir datos
que no sirven para nada.

**Remitente:** `TrabajaIA — Alertas de empleo`.
La dirección de envío queda pendiente de la decisión del correo
propio `@trabajaia.com` (ver sec. 7, decisión 2).

## 2. Correo de bienvenida (texto exacto)

Asunto: `Bienvenido a TrabajaIA: tu primer rol para empezar`

```
Hola,

Gracias por suscribirte a las Alertas de empleo de TrabajaIA.

Qué es TrabajaIA
TrabajaIA (trabajaia.com) es un sitio en español que reúne trabajos
remotos de entrenamiento y evaluación de IA para Latinoamérica.
Cada rol se verifica antes de publicarse: que sea remoto, que se
pueda hacer desde México o tu país, y que la paga sea la real
publicada por la plataforma. Nada de "gana miles desde casa": la
paga que ves es la paga que publica quien contrata.

Qué vas a recibir
Un correo por semana, los viernes a las 10:00 (hora de Ciudad de
México), con:
- Los roles nuevos de la semana, con paga y dificultad.
- Un rol destacado, explicado: qué pide y cómo aplicar.
- Una guía corta para postular mejor.
Nada más. Sin spam, sin vender tu correo, y puedes darte de baja
con un clic en cualquier correo.

Tu primer rol recomendado
Si es tu primera vez, empieza por este: es sencillo y no pide
experiencia previa.

Mexican Spanish Linguistic Expert — Mercor
Paga: $40 USD/hora. Dificultad: sencilla. Remoto, elegible desde
México. Trabajo de evaluación lingüística en español para entrenar
modelos de IA.
Ver el rol en TrabajaIA: https://trabajaia.com/empleos/
Aplicar (con el enlace de referido de TrabajaIA):
https://work.mercor.com?referralCode=6b1f8df6-9521-4b9c-a742-4ca42c8847c1&utm_campaign=platform&utm_medium=direct&utm_source=referral

Por qué este rol: es de los mejor pagados entre los sencillos
($40 USD/hora) y Mercor es la plataforma con más roles activos
del sitio. Si te interesa, aplica cuanto antes: los roles se
llenan y se cierran sin aviso.

Empieza hoy: https://trabajaia.com/empleos/

— Cassiel, TrabajaIA
¿Dudas? Responde a este correo.
Para darte de baja, usa el enlace al final de este correo.
```

**Notas sobre este texto (no forman parte del correo):**

- La paga ($40 USD/hora), la dificultad (sencilla) y la elegibilidad
  desde México son de `data/roles.json`
  (`mexican-spanish-linguistic-expert-mercor`).
- El enlace de referido es el `referral_url` de Mercor en
  `data/platforms.json`. Regla de `docs/VISION_FUTURA.md` sec. 4:
  todas las vacantes del newsletter llevan el link de referidos de
  Cassiel. Cuando una plataforma no tenga `referral_url`, el correo
  enlaza a la URL del rol en `data/roles.json`, sin inventar nada.
- "Los roles se llenan y se cierran sin aviso" es una afirmación
  general sobre bolsas de empleo, no un dato de este rol (su campo
  `closes` es `null` en `roles.json`).

## 3. Primeras 4 ediciones

**Frecuencia:** 1 por semana, viernes 10:00 (hora de Ciudad de
México). El viernes concentra los roles nuevos de la revisión diaria
de la semana y deja el fin de semana para aplicar.

**Secciones fijas (las 4, en todas las ediciones):**

1. **Roles nuevos de la semana** — 2 a 4 roles que entraron por la
   revisión diaria, con paga, plataforma y dificultad.
2. **Rol destacado** — 1 rol explicado: qué se hace, qué pide,
   por qué destaca, enlace para aplicar.
3. **Guía de la semana** — 1 guía de `trabajaia.com/guias/`.
4. **Consejo corto** — 1 consejo aplicable, sacado de una guía
   existente o de la experiencia real de Cassiel aplicando.

**Pie fijo de cada edición:** por qué recibes este correo, enlace
para darte de baja, enlace a `https://trabajaia.com/empleos/` y
nota "La paga y la elegibilidad se verifican contra la publicación
original; un rol puede haber cerrado desde que se envió este correo".

### Edición 1 — Lanzamiento: "TrabajaIA ya tiene correo"

- **Roles nuevos:** Mexican Spanish Linguistic Expert (Mercor,
  $40 USD/hora, sencilla) y Spanish Linguistic Expert (Mercor,
  $40 USD/hora, sencilla).
- **Rol destacado:** Mexican Spanish Linguistic Expert (el mismo del
  correo de bienvenida): por qué es buen primer rol.
- **Guía de la semana:** "Qué es el entrenamiento de IA y cuánto se
  gana de verdad"
  (`https://trabajaia.com/guias/que-es-el-entrenamiento-de-ia-y-cuanto-se-gana`).
- **Consejo corto:** antes de aplicar, lee "Errores comunes al
  postular a trabajos de IA" y revisa el checklist final
  (`https://trabajaia.com/guias/errores-comunes-al-postular-a-trabajos-de-ia`).

### Edición 2 — "Empieza sin experiencia"

- **Roles nuevos:** Spanish Language Evaluator (Rise Data Labs,
  paga no publicada; otros roles de español de la plataforma:
  $15–45 USD/hora; cierra el 29 ene 2027) y Generalist for Queries
  Testing Vision (Mercor, $35 USD/hora, sencilla, 40 horas/semana).
- **Rol destacado:** Generalist for Queries Testing Vision: escribir
  preguntas visuales cortas para evaluar modelos de visión; no pide
  experiencia previa en el área.
- **Guía de la semana:** "Errores comunes al postular a trabajos de
  IA (y cómo evitarlos)"
  (`https://trabajaia.com/guias/errores-comunes-al-postular-a-trabajos-de-ia`).
- **Consejo corto:** si aplicas a DataAnnotation, prepara la Starter
  Assessment ANTES de empezarla: es de un solo intento
  (`data/platforms.json`, nota de DataAnnotation; la guía específica
  está propuesta en `docs/PLAN_CRECIMIENTO.md` sec. 2 y aún no está
  escrita: no enlazarla hasta que exista).

### Edición 3 — "La entrevista la hace una IA"

- **Roles nuevos:** Spanish Bilingual Expert (Mexico) (micro1,
  $30 USD/hora, media) y Spanish Linguistic Expert (Mercor,
  $40 USD/hora, sencilla).
- **Rol destacado:** Spanish Bilingual Expert (micro1): la entrevista
  es en video con Zara, su reclutadora de IA.
- **Guía de la semana:** "Cómo es la entrevista de micro1 con Zara,
  su reclutadora de IA"
  (`https://trabajaia.com/guias/como-es-la-entrevista-de-micro1-con-zara`)
  y "Cómo es la entrevista de Alignerr (y cómo prepararte)"
  (`https://trabajaia.com/guias/como-es-la-entrevista-de-alignerr`).
- **Consejo corto:** en Alignerr la entrevista es en español y dura
  unos 15 minutos, con verificación de identidad (Persona) y
  reintentos muy limitados: entra preparado, no a probar suerte.

### Edición 4 — "Los roles que mejor pagan (y qué piden)"

- **Roles nuevos:** Market Research Expert - Insights - AI Trainer
  (Mercor, $120 USD/hora, dificultad alta), Rubrics Expert –
  Generalist (Mercor, $85–110 USD/hora, dificultad alta, 25
  horas/semana) y Financial Analysis & Accounting Expert (AnyoneAI,
  $30–60 USD/hora, media, 20 horas/semana, proyecto de 2 meses).
- **Rol destacado:** Market Research Expert ($120 USD/hora): la paga
  más alta del sitio, con el listón también más alto (dificultad
  alta, experiencia en investigación).
- **Guía de la semana:** "Cuánto pagan las plataformas de
  entrenamiento de IA (comparativa 2026)"
  (`https://trabajaia.com/guias/comparativa-pagas-plataformas-ia-2026`).
- **Consejo corto:** Mercor responde en unas 4 semanas; aplica y
  sigue con otras plataformas mientras esperas ("Cuánto tarda cada
  plataforma en responder",
  `https://trabajaia.com/guias/cuanto-tarda-cada-plataforma-en-responder`).

**Regla para las ediciones 5 en adelante:** cada edición se arma
con los roles nuevos reales de esa semana (revisión diaria) + 1 guía
existente. Nunca se rellena con un rol inventado ni con una guía
que no exista. Si una semana no hay roles nuevos, la edición lleva
más guías y consejos, y lo dice así.

## 4. Backend: comparativa de opciones

Precios consultados el 1–2 dic 2026. "Verificado en página oficial"
significa leído directamente en la página de precios del proveedor;
"vía comparativas" significa leído en comparativas de nov 2026 que
citan la página oficial (el precio puede haber cambiado: reconfirmar
el día de la contratación).

| Opción | Coste (USD) | ¿Links de referidos propios? | ¿Exporta suscriptores? | ¿RGPD / privacidad? | Esfuerzo de integración |
|---|---|---|---|---|---|
| **Cloudflare Workers + D1/KV** (+ servicio de envío aparte) | $0 en free tier: 100.000 peticiones/día; D1 5M filas leídas/día, 100.000 escritas/día, 5 GB. Pago: $5/mes (10M peticiones/mes). Vía comparativas que citan developers.cloudflare.com, nov 2026 | Sí, control total: el correo lo generas tú | Sí, los datos son tuyos en D1 | Hay que implementarlo: doble opt-in, baja, borrado; Cloudflare publica DPA (por verificar al contratar) | **Alto:** días–semanas. Worker de registro, doble opt-in, plantillas, envío programado, bajas |
| **Formspree** | Gratis: 50 envíos/mes. Personal $10/mes (200/mes, facturación anual). Professional $20/mes (2.000/mes, API + autorespuestas). Business $60/mes (20.000/mes). **Verificado en formspree.io/plans, 2 dic 2026** | No aplica: **no envía newsletters**, solo recibe formularios y avisa por correo | Sí, desde Personal (exportar y buscar) | Filtro antispam + reCAPTCHA; declara cumplir RGPD con DPA (por verificar en su página legal) | **Bajo para capturar** (un form HTML), pero **no resuelve el envío**: haría falta otro servicio para mandar los correos |
| **Buttondown** | Gratis: primeros 100 suscriptores activos. ~$9/mes hasta 1.000; ~$29/mes hasta 5.000. Vía comparativas 24–30 nov 2026 que citan buttondown.com/pricing (la página oficial usa un deslizador y no expone cifras en texto) | Sí, enlaces libres en el correo | Sí, CSV + API | Declara cumplimiento total de RGPD + DPA actualizado mar 2026 (vía comparativa; verificar) | **Bajo–medio:** embed o API, dominio de envío propio, importar/exportar CSV |
| **Substack** | $0 siempre para newsletter gratis, sin límite de suscriptores ni envíos. Si algún día se cobra: 10% de los ingresos por suscripción + Stripe (~2,9% + $0,30 por cobro). Vía comparativas ago–oct 2026 que citan su página de precios | Sí, enlaces libres en el correo | Sí, CSV de suscriptores | Sí, DPA | **Bajo**, pero la marca vive en Substack: sin segmentación por perfil automática ni API de envío programado desde el repo |
| **Mailchimp** | Gratis: 500 contactos, 1.000 envíos/mes, con marca de Mailchimp, sin automatización ni programación. Essentials desde $13/mes (500 contactos). Standard desde $20/mes. Vía comparativas 2026 que citan su página de precios | Sí, enlaces libres en el correo | Sí | Sí, herramientas GDPR | **Medio:** form embed + segmentación |
| beehiiv (alternativa, no evaluada a fondo) | Gratis hasta 2.500 suscriptores según comparativas oct 2026 (no verificado en su página oficial) | Sí | Sí | Sí (por verificar) | Bajo–medio; vale una segunda mirada si Buttondown sube de precio |

### Por qué Formspree NO es un backend de newsletter

`docs/PLAN_CRECIMIENTO.md` sec. 6 lo recomendaba como primera
opción ("Formspree primero, días"). Esa recomendación era para
**capturar** correos, no para enviar: Formspree recibe el formulario
y te avisa por correo, pero no manda correos masivos, no gestiona
una lista ni programa ediciones. Usarlo solo dejaría el newsletter
a medias: habría que añadir un servicio de envío aparte. Se corrige
aquí: Formspree sirve como captura temporal, no como backend del
newsletter.

### Por qué Mailchimp no encaja

Con la meta de 500 suscriptores y 1 envío por semana, el plan gratis
se queda corto: 500 suscriptores × 4 ediciones al mes = 2.000 envíos
al mes, el doble del límite gratuito (1.000). Habría que pagar desde
$13/mes casi desde el principio, con la marca de Mailchimp en los
correos gratis y un precio que escala rápido con la lista. Además,
una comparativa de nov 2026 recoge que Mailchimp fue vendido a
Bending Spoons ese mes (no verificado en fuente oficial): hay
incertidumbre sobre subidas de precio futuras. No se recomienda.

### Por qué Substack no encaja

Es gratis a cualquier tamaño, pero el proyecto viviría en la
plataforma de otro: la marca es TrabajaIA, no una publicación de
Substack; no hay segmentación por perfil ni envío programado desde
el repo de datos; y si algún día se cobra una suscripción de pago,
Substack se queda el 10% para siempre. Su red de descubrimiento
tampoco es el público de empleo de LATAM. No se recomienda como
backend principal (como canal extra de descubrimiento, en todo caso,
se puede valorar aparte).

### Recomendación: Buttondown ahora; Workers + D1 después, para lo demás

**Usar Buttondown como backend real del newsletter (fase 2).**

Motivos, en orden:

1. **Cuesta $0 hasta la meta del primer mes:** gratis para los
   primeros 100 suscriptores activos, que es justo el objetivo del
   primer mes. A 500 suscriptores (meta a 6 meses) cuesta ~$9/mes,
   que cubre hasta 1.000. El coste crece con el éxito, no antes.
2. **Los links de referidos funcionan:** el correo es HTML/Markdown
   libre; cada rol lleva su enlace de referido de `platforms.json`
   sin intermediarios ni recortes. Es el modelo de ingresos del
   sitio (`docs/VISION_FUTURA.md` sec. 5).
3. **Sin lock-in:** exporta la lista en CSV y tiene API. Si un día
   hay que irse a Workers + D1, la lista se va entera.
4. **Dominio propio:** se puede enviar desde `@trabajaia.com`
   (cuando se configure el correo propio), así el remitente es la
   marca y no un subdominio de terceros.
5. **Privacidad razonable:** declara cumplimiento de RGPD y DPA, y
   cobra solo por suscriptores activos (las bajas no se pagan).
6. **La API permite automatizar después:** un script puede generar
   el borrador de cada edición desde `data/roles.json` y crearlo en
   Buttondown vía API, sin reescribir el pipeline actual.

**Cloudflare Workers + D1 queda para lo que el plan ya le asigna:**
cuentas de usuario, seguimiento de postulaciones y personalización
por perfil (febrero 2027, `docs/PLAN_PROYECCION_3_6_MESES.md` mes 3).
Reinventar el envío de correo en un Worker —con doble opt-in,
reputación de envío, bajas, rebotes y plantillas— es trabajo de
semanas para llegar al mismo sitio que Buttondown da gratis.
Cuando exista el perfil del usuario en D1, el Worker elegirá qué
roles van en cada correo y Buttondown lo enviará: cada uno hace lo
que hace bien.

### Pasos para implementar Buttondown (cuando Cassiel lo apruebe)

1. **Crear la cuenta** con el correo de TrabajaIA (ver decisión 2).
   No usar un correo personal que luego no se pueda transferir.
2. **Configurar el dominio de envío propio** (`@trabajaia.com`,
   registros DNS en Cloudflare): sin esto los correos llegan con
   remitente de Buttondown y peor entregabilidad.
3. **Ajustes de privacidad:** activar doble opt-in (el suscriptor
   confirma su correo antes de entrar en la lista), página de baja
   con un clic, y aviso de privacidad con lo que se guarda (solo
   correo + fecha de registro, al inicio).
4. **Importar la lista inicial, solo con consentimiento:** los
   correos que lleguen del newsletter de LinkedIn o del canal de
   WhatsApp NO se importan automáticamente: cada persona debe
   apuntarse ella misma al formulario. Importar correos sin permiso
   es spam y daña la entregabilidad.
5. **Crear la plantilla** con las 4 secciones fijas (sec. 3) y el pie
   fijo (baja + por qué lo recibes).
6. **Enviar la edición 1 como piloto** a la lista inicial y medir
   (sec. 5). No prometer cadencia hasta ver la primera medición.
7. **Automatizar después (no el día 1):** script que cada viernes
   genera el borrador desde `data/roles.json` (roles nuevos de la
   semana) y lo crea en Buttondown vía API para revisión manual
   antes de enviar. El envío lo aprueba siempre una persona.
8. **Plan de salida escrito:** exportar la lista en CSV una vez al
   mes y guardarla fuera de Buttondown (copia local, nunca en git).

## 5. Métricas mínimas desde el día 1 (sin backend propio)

El envío lo hace Buttondown, así que sus paneles son la fuente.
Nada de esto necesita un backend propio; lo que sí necesita es
disciplina: revisar 1 vez por semana, no a diario.

| Métrica | Cómo se mide | Umbral / lectura |
|---|---|---|
| Suscriptores totales | Panel de Buttondown (total, nuevos por semana) | Meta: 100 el primer mes, 500 a 6 meses. Si 4 semanas seguidas no crece, revisar el texto de registro y dónde se anuncia |
| Bajas por edición | Panel de Buttondown (bajas tras cada envío) | Alerta si >1% de la lista en una edición: revisar tema y tono de esa edición |
| Aperturas por edición | Panel de Buttondown (tasa de apertura) | Solo orientativa: Apple Mail Privacy Protection infla las aperturas (abre los correos en remoto). **Nunca tomar decisiones solo con aperturas** |
| Clics por rol | Panel de Buttondown (clics por enlace) + parámetros UTM en cada enlace: `?utm_source=newsletter&utm_medium=email&utm_campaign=trabajaia-edicion-01` | **La métrica que importa.** El rol más clicado dice qué busca la lista; el menos clicado, qué sobra |
| Visitas al sitio desde el correo | Cloudflare Web Analytics (ya activo): referidos y páginas vistas el día del envío | Confirma que los clics llegan al sitio y no se pierden |
| Conversión a postulación | **No medible directamente:** las plataformas no devuelven si alguien aplicó. Proxy: clics en "Aplicar" (sec. anterior). No inventar una tasa de aplicación | Se reporta como "clics en Aplicar", nunca como "postulaciones conseguidas" |
| Quejas de spam | Panel de Buttondown + bandeja del remitente | Cualquier queja es alerta: revisar cómo se captó ese correo |

**Reglas:**

- Cada edición lleva su propio `utm_campaign`
  (`trabajaia-edicion-01`, `-02`, …) para comparar ediciones entre
  sí en Web Analytics.
- Los enlaces de referido NO se tocan: el UTM va en el enlace a
  TrabajaIA (`trabajaia.com/empleos/?utm_…`); al enlace de referido
  de la plataforma no se le añaden parámetros, para no romperlo.
- Las métricas se reportan con honestidad en el reporte mensual
  (aunque sean $0 o 0 suscriptores, como ya hace el plan de
  proyección con los ingresos por referidos).

## 6. Lo que NO se hace (recordatorio)

- No se pone ningún formulario en el sitio hasta que el backend
  exista y funcione de verdad.
- No se afirma que el newsletter existe, ni se inventan
  suscriptores, aperturas ni métricas.
- No se importa ningún correo sin su consentimiento explícito.
- No se promete "te consigo trabajo": la promesa es "aquí están
  los roles reales, con paga real, elegibles desde tu país"
  (`docs/PLAN_CRECIMIENTO.md` sec. 6).

## 7. Decisiones que necesita Cassiel

1. **¿Buttondown como backend del newsletter?** Recomendación: sí
   (sec. 4). Alternativa si dice que no: Cloudflare Workers + D1
   con servicio de envío aparte (más trabajo, mismo resultado al
   inicio).
2. **¿Con qué correo se crea la cuenta?** Opciones: Gmail
   (cassiel.rom@gmail.com, el de contacto del sitio) o el correo
   propio `@trabajaia.com` (pendiente de configurar, según
   `docs/PLAN_PROYECCION_3_6_MESES.md` semana 1). Recomendación:
   esperar a tener el `@trabajaia.com` para que el remitente sea la
   marca desde el día 1.
3. **¿Día y hora de envío?** Propuesta: viernes 10:00 (hora de
   Ciudad de México). Si prefiere otro día, se cambia en un sitio
   (sec. 1, 2 y 3 usan la misma frase).
4. **¿Se aprueba el texto exacto de registro (sec. 1) y del correo
   de bienvenida (sec. 2)?** Nada se publica sin su visto bueno al
   texto exacto, como todo lo demás del sitio.
5. **¿Se lanza el newsletter de correo ya como piloto, o se espera
   a febrero 2027 como dice el plan de proyección?** El newsletter
   de LinkedIn sigue siendo el canal de retención mientras tanto;
   el de correo puede empezar en cuanto estén las decisiones 1–4,
   sin esperar a las cuentas de usuario.

## Fuentes y verificación (1–2 dic 2026)

- Roles, pagas, dificultades, enlaces y referidos:
  `data/roles.json`, `data/platforms.json` (14 roles, 24 plataformas).
- Guías: `data/posts/` (8 publicadas en `trabajaia.com/guias/`,
  1 borrador programado: "Cómo armar tu perfil para que te
  seleccionen", 2 dic 2026 ~10:00).
- Planes: `docs/PLAN_CRECIMIENTO.md` (secs. 1, 6, 7, 8),
  `docs/VISION_FUTURA.md` (secs. 3–5),
  `docs/PLAN_PROYECCION_3_6_MESES.md` (metas y calendario feb 2027).
- Precios Formspree: leído en `formspree.io/plans`, 2 dic 2026
  (gratis 50/mes; Personal $10/mes; Professional $20/mes; Business
  $60/mes).
- Precios Buttondown, Substack, Mailchimp, Cloudflare Workers/D1 y
  beehiiv: comparativas de oct–nov 2026 que citan las páginas
  oficiales de cada proveedor; la página oficial de Buttondown usa
  un deslizador y no expone cifras en texto. Reconfirmar cada precio
  el día de la contratación.
- No se inventó ningún link de referido, cifra, suscriptor ni dato:
  lo no verificado está marcado como tal en este documento.
