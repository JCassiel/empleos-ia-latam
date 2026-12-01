# Plan de crecimiento, comunidad y branding — Empleos IA LATAM

Borrador, 1 dic 2026. No es un compromiso de gasto: todo lo de las fases
0–1 es gratis; lo que cuesta dinero está marcado con **(PAGO)**.

## Decisiones tomadas

- **1 dic 2026, 12:43: marca TrabajaIA, dominio trabajaia.com.**
  Cassiel eligió el nombre y el dominio (decisiones 6 y 7 de la sección
  10). El dominio estaba libre (RDAP 404 + who.is, 1 dic 2026) y se
  re-verificó sin registro ese mismo día. Registro pendiente de su visto
  bueno (~$12 USD/año, **(PAGO)**). En TikTok el handle es @trabajaia.lat
  (@trabajaia ocupado por "TrabajarIA").

## Estado actual (verificado 1 dic 2026)

- Sitio en vivo: https://empleos.cassielrom.com — **14 roles, 24 plataformas,
  34 páginas**. Estático, Cloudflare Pages (gratis), datos en JSON,
  despliegue por API, repo público en GitHub.
- La v3 está en corrección por secciones (1 dic 2026): héroe, pasos,
  filtros de /empleos/, recomendador y categorías se están arreglando una
  por una con revisión de Cassiel. **Las acciones de este plan que tocan el
  sitio (og:image, /guias/, versión en inglés) van DESPUÉS de que la v3
  quede estable**, salvo Search Console y analítica, que son independientes.
- SEO base ya existe y está verificado en el HTML generado: título, meta
  description distinta por tipo de página, canonicals, Open Graph
  (es_MX), Twitter card, JSON-LD `JobPosting` (6 bloques en home), sitemap
  con 34 URLs limpias, robots.txt que permite todo y declara el sitemap.
- Lo que falta (verificado): **el sitio NO está indexado en Google**
  (búsqueda `site:empleos.cassielrom.com` = 0 resultados, 1 dic 2026);
  **no hay `og:image` ni `twitter:image` en ninguna página** (las vistas
  previas al compartir en WhatsApp/LinkedIn/Facebook salen sin imagen);
  **no hay analítica** (por diseño no hay trackers); no hay sección de
  guías; el newsletter es solo interfaz (fase 2); todos los
  `referral_url` están en `null`.
- Contenido: los 14 roles cubren 7 tipos (Evaluación en español 7,
  Rúbricas/evaluación 2, Evaluación generalista 1, Evaluación de datos 1,
  Entrenamiento en español 1, Investigación de mercado 1,
  Finanzas/contabilidad 1). Todo es elegible desde México, en español.
- Motor de contenido: revisión diaria de vacantes (cron ~09:07) →
  `seen_vacancies.json` → `scripts/sync_vacancies.py` (filtra por status,
  paga y dificultad; la plataforma debe existir en `platforms.json`) →
  `ingest.py --add-only` → build → despliegue → commit. Reglas de
  publicación: piso $10/hora; roles sencillos desde $6/hora.
- LinkedIn personal de Cassiel (linkedin.com/in/cassielroman) ya tiene un
  plan de contenido de 1 año en marcha (posts 3–4 por semana, outreach,
  networking). **NADA se publica sin que él apruebe el texto exacto
  antes.** El plan del sitio debe encajar dentro de ese plan, no
  competir con él.
- Regla de trabajo con modelos (1 dic 2026): lo complicado se hace con
  Gemini Neon o ChatGPT Astra 6.2 con esfuerzo **MEDIO o ALTO, no al
  máximo**, para no gastar los tokens tan rápido.

## Resumen: orden de prioridades

| # | Acción | Esfuerzo | Costo | Por qué primero |
|---|--------|----------|-------|-----------------|
| P0 | Decidir nombre + dominio (sección 7) | 1 decisión | ~$12/año el dominio **(PAGO)** | Cambiar de dominio DESPUÉS de invertir en SEO cuesta posicionamiento; la marca se decide antes |
| P0 | Search Console + Bing Webmaster + pedir indexación | 1 tarde | $0 | El sitio no existe para Google hoy |
| P0 | Post de lanzamiento en LinkedIn personal | 1 post | $0 | Primera fuente de visitas reales |
| P1 | `og:image` + analítica gratuita (Cloudflare Web Analytics) | 1 sesión | $0 | Medir y que los enlaces se vean bien al compartir |
| P1 | Newsletter de LinkedIn (semanal) + canal de WhatsApp | 1 hora/semana | $0 | Retención sin backend |
| P1 | Sección /guias/ (1 guía/semana) | 2–3 h/semana | $0 | El motor orgánico a largo plazo |
| P2 | Páginas de Facebook + Instagram (3 posts/semana, programados) | 1 h/semana | $0 | Alcance en LATAM donde está la gente |
| P2 | Versión en inglés /en/ | 1–2 sesiones de build | $0 | Abre India, Filipinas y todo el mundo angloparlante |
| P3 | Más plataformas, rubros y países (sección 5) | continuo | $0 | Más inventario = más razones para volver |
| P3 | Grupo de comunidad (WhatsApp/Telegram) | cuando haya 500+ suscriptores | $0 | Sin masa crítica, un grupo vacío daña más que ayuda |

---

## 1. LinkedIn

### Perfil personal vs. página del sitio: recomendación

**Canal principal: el perfil personal de Cassiel. Página del sitio: sí,
créala, pero como presencia oficial secundaria.**

| | Perfil personal | Página de empresa del sitio |
|---|---|---|
| Alcance orgánico | Alto: LinkedIn muestra mucho más los posts personales que los de páginas | Bajo: los posts de página llegan a una fracción pequeña de los seguidores salvo que se pague |
| Confianza | Él es la cara: aplica a diario, fue rechazado de un rol, conoce las plataformas por dentro | Da credibilidad ("esto es un proyecto serio, no un link suelto") y un lugar a donde seguir al proyecto |
| Acciones posibles | Posts, newsletter personal, comentarios, mensajes, outreach | Posts, seguir/ser seguida, etiquetado, empleos (de pago), anuncios (de pago) |
| Costo | $0 | $0 crearla; $0 publicar |
| Esfuerzo | Ya existe el plan de 1 año: encajar 1 post del sitio por semana como máximo | 1–2 posts/semana (re-publicar lo del perfil + alertas de roles) |

**Por qué así:** el sitio vende confianza ("roles verificados, paga
transparente") y la confianza la pone una persona, no un logo. Además
Cassiel ya tiene el plan de contenido y la sesión activa; lanzar el
sitio desde su perfil aprovecha ese trabajo. La página existe para que
el proyecto tenga casa propia: se etiqueta en los posts, aparece en el
pie del sitio y acumula seguidores del proyecto (no de Cassiel).

### Qué hacer, en orden

1. **Crear la página de LinkedIn del sitio** (gratis, 30 min): nombre =
   el nombre de marca elegido (sección 7), logo = favicon/hero adaptado,
   descripción = el subtítulo del sitio, URL = el dominio elegido,
   botón = "Visitar sitio web". Verificar al crear los requisitos de
   LinkedIn (perfil personal con antigüedad y conexiones mínimas).
2. **Post de lanzamiento desde el perfil personal** (primera semana):
   historia real, no anuncio: "Llevo meses postulándome a trabajos de
   entrenamiento de IA y siempre me topaba lo mismo: no sabía qué
   plataformas aceptan México ni cuánto pagan. Así que construí el
   agregador que me hubiera gustado encontrar…" + qué tiene el sitio +
   invitación a probarlo + etiqueta a la página. **Texto exacto a
   aprobación de Cassiel, como siempre.**
3. **Rutina semanal (dentro de su plan actual, 1 post del sitio por
   semana como máximo para no diluir su marca de AI trainer):**
   - **Rol de la semana:** un rol destacado, paga, dificultad, qué pide
     y enlace. Rotar sencillo → media → alta.
   - **Plataforma explicada:** cómo funciona una plataforma (Mercor,
     Outlier, micro1…), con sus trampas honestas (examen de un intento,
     verificación de identidad, paga por proyecto). Esto es contenido
     que nadie más hace en español.
   - **Guía corta:** un aprendizaje real aplicando (p. ej. qué es RLHF
     en 5 líneas, cómo prepararse para la Starter Assessment, cuánto se
     gana de verdad con roles sencillos). Enlaza a la guía del sitio
     cuando exista (/guias/).
   - **Encuesta:** "¿Qué te frena para aplicar a trabajos de IA?" —
     interacción + investigación de mercado gratis.
4. **Newsletter de LinkedIn (gratis, desde el perfil personal):** una
   edición semanal, "Nuevos roles de la semana", con los roles nuevos
   que entraron por la revisión diaria + 1 consejo corto. LinkedIn
   avisa a los suscriptores por correo y notificación: es el canal de
   retención que el sitio aún no tiene por correo (fase 2). Lanzarla
   con el post de lanzamiento. Cadencia: 1 por semana, mismo día.
5. **En el perfil personal:** agregar el sitio a la sección Destacados
   (como ya está el portafolio) y un enlace en "Acerca de" cuando la
   página esté estable. No tocar el titular: su marca es AI trainer,
   el sitio es un proyecto, no su empleo.

### Qué NO hacer

- No publicar 3 posts del sitio por semana desde el perfil: saturaría
  su marca personal y LinkedIn penaliza la repetición.
- No comprar anuncios de LinkedIn ahora: son de los más caros por clic
  y el sitio aún no tiene qué medir (sin analítica). **(PAGO, no
  recomendado en esta fase.)**
- No automatizar comentarios ni mensajes masivos: LinkedIn los detecta
  y daña la cuenta.

---

## 2. SEO en Google

### Lo que falta hoy (verificado 1 dic 2026)

1. **El sitio no está indexado.** Búsqueda `site:empleos.cassielrom.com`
   devuelve 0 resultados. El sitio tiene 1 día de vida: es esperable,
   pero mientras no se pida la indexación, Google puede tardar semanas
   en encontrarlo solo.
2. **Sin `og:image` / `twitter:image`.** Al compartir un enlace en
   WhatsApp, LinkedIn o Facebook no aparece imagen. Es el quick win
   más barato: usar `hero.webp` con URL absoluta en `base.html`.
3. **Sin medición.** Sin analítica no se sabe si el SEO funciona.
4. **Sin contenido que responda búsquedas.** Hoy solo hay páginas de
   roles, plataformas y categorías. La gente busca preguntas
   ("cómo trabajar entrenando IA desde México", "cuánto paga Mercor"),
   no nombres de agregadores que aún no conocen.
5. **Sin `hreflang`.** Correcto hoy (un solo idioma); será obligatorio
   al lanzar la versión en inglés.

### Quick wins, en orden

1. **Google Search Console (gratis, 1 tarde):** crear la propiedad
   `empleos.cassielrom.com`, verificar por DNS (TXT en Cloudflare, ya
   tiene acceso), enviar el sitemap
   `https://empleos.cassielrom.com/sitemap.xml` y pedir la indexación
   de la home, `/empleos/` y `/plataformas/`. Repetir el pedido para
   las páginas nuevas importantes (guías, cuando existan).
2. **Bing Webmaster Tools (gratis, 30 min):** mismo trámite. Bing
   alimenta también a DuckDuckGo y parte de ChatGPT; es el segundo
   buscador con menos esfuerzo.
3. **`og:image` + `twitter:image` (1 cambio en `base.html`):** imagen
   `https://empleos.cassielrom.com/hero.webp` (1200×630 recomendado
   para compartir; el hero actual es 2240×1120 — recortar una versión
   1200×630 o usar la actual y aceptar el recorte automático).
   Verificar con el validador de LinkedIn y con WhatsApp después del
   despliegue.
4. **Cloudflare Web Analytics (gratis, sin cookies, 15 min):** se
   activa en el panel de Cloudflare Pages. Mide visitas, páginas y
   referidos sin instalar nada en el sitio y sin aviso de cookies.
   Es la forma correcta de medir sin romper la filosofía "sin
   trackers" del proyecto. Revisar 1 vez por semana, no a diario.
5. **Sección /guias/ (el motor orgánico, 1 guía por semana):** páginas
   estáticas en español que responden búsquedas reales, escritas con
   Gemini/ChatGPT + la experiencia real de Cassiel aplicando, y
   enlazadas con roles y plataformas. Primeras 6 guías propuestas:
   - Cómo trabajar entrenando IA desde México (sin experiencia)
   - Qué es el entrenamiento de IA / RLHF, explicado simple
   - Cómo postularse a Mercor desde México paso a paso
   - Cuánto pagan Outlier, DataAnnotation y TELUS (roles sencillos)
   - Cómo prepararse para la Starter Assessment de DataAnnotation
     (un solo intento: qué hacer antes)
   - Español de México vs. español neutro: qué piden las plataformas
   Cada guía: 600–1.000 palabras, H1 con la pregunta, enlaces
   internos a roles/plataformas, fecha de revisión. No prometer
   ingresos ni inventar cifras: solo lo verificado.
6. **JSON-LD `FAQPage` en la home (1 cambio):** el FAQ ya existe
   como contenido; marcarlo con datos estructurados ayuda a los
   resultados enriquecidos. Bajo esfuerzo, mismo patrón que el
   `JobPosting` actual.
7. **Frescura:** el sitemap ya actualiza `lastmod` a diario. Mantener
   el cierre de roles viejos (hoy manual): la auditoría semanal
   revisa roles con más de 60 días sin verificar.
8. **Enlaces (gratis, sin spam):** el portafolio de Cassiel enlaza al
   sitio; el README de GitHub enlaza al sitio; los posts de LinkedIn
   enlazan al sitio. No comprar enlaces ni registrarse en granjas de
   directorios. **(PAGO, no recomendado.)**

### Qué esperar (honesto)

- Indexación: días a 2 semanas tras pedirla. Primeras visitas de
  Google: semanas. Posicionar por "trabajos entrenamiento IA México":
  meses, y solo con guías + roles frescos. El tráfico inicial vendrá
  de LinkedIn y WhatsApp, no de Google. Eso es normal: el SEO es el
  canal de fondo, no el de lanzamiento.

---

## 3. Facebook e Instagram

### ¿Vale la pena? Sí, pero en fase 2 y con el mismo contenido

Facebook e Instagram son donde está la gente de LATAM que busca trabajo
desde el celular. Pero abrir dos redes vacías ahora, con el sitio en
corrección, dispersa. Orden: LinkedIn primero (semana 1), Facebook +
Instagram cuando la v3 esté estable (semana 2–3).

### Plan

- **Cuentas:** página de Facebook + cuenta de Instagram (empresa o
  creador, gratis) con el MISMO nombre y handle del sitio (sección 7).
  Vincularlas en Meta Business Suite: ahí se programa todo gratis
  (posts, carruseles y Reels) sin apps de pago.
- **Contenido (3 posts por semana, mismo material en ambas redes):**
  - **Lunes — Rol de la semana:** carrusel o imagen con rol, paga,
    dificultad y "aplica aquí" (enlace en bio/stories, porque
    Instagram no permite enlaces en el texto).
  - **Miércoles — Plataforma explicada:** imagen + texto corto
    (qué es, cuánto paga, qué pide, qué trampa tiene).
  - **Viernes — Guía o consejo:** un tip aplicable (p. ej. "3 errores
    al postularte a Mercor"), que enlace a la guía del sitio.
  - **Reel (1 por semana, opcional):** 30–60 s, grabación de pantalla
    del sitio + texto en pantalla (sin necesidad de salir en cámara).
    Los Reels son lo que más alcance orgánico tiene hoy en Instagram.
- **Producción (1 hora por semana, en lote):** las imágenes se hacen
  con las plantillas del sitio (colores navy/ámbar, tipografía del
  sistema) en Canva gratis o directamente con Gemini/ChatGPT; los
  textos se escriben una vez y se adaptan por red (Instagram corto y
  visual; Facebook admite texto más largo + enlace clicable).
- **Enlace en bio:** el enlace va a la home del sitio; en Facebook
  cada post lleva su enlace directo.
- **Grupo de Facebook:** NO ahora. Un grupo vacío daña. Se abre en
  fase 3, cuando haya 500+ suscriptores del newsletter, como casa de
  la comunidad (sección 6).

### TikTok y X

- **TikTok: sí, en fase 2.** El mismo Reel de Instagram se republica
  en TikTok gratis. LATAM usa mucho TikTok y el formato corto
  ("mira este trabajo que paga $40/hora") encaja. No requiere
  contenido nuevo, solo republicar. Handle: el mismo nombre; si está
  ocupado, variante con `.lat` u `oficial` (ver sección 7).
- **X (Twitter): solo reservar el handle.** Para este público (gente
  buscando trabajo en LATAM, en español) X aporta poco: su alcance
  orgánico en español para empleo es bajo y exige publicar mucho.
  Reservar el nombre para que nadie lo tome; no invertir tiempo ahí.

---

## 4. Traducción automática / internacionalización

### Lo que NO funciona: el widget de Google Translate

El widget web de Google Translate (el desplegable "Seleccionar idioma"
que se incrustaba con un script) **está descontinuado para sitios
comerciales desde 2019 y sin soporte desde el 1 de octubre de 2026**
(verificado por web, 1 dic 2026). No se puede instalar en un sitio
nuevo y no sirve para SEO (traducía en el navegador, sin URLs
indexables). **No construir nada sobre él.**

### Opciones, por esfuerzo

| Nivel | Qué es | Esfuerzo | Costo | Qué consigue |
|---|---|---|---|---|
| 0 — Hoy | No hacer nada: el navegador traduce solo | 0 | $0 | Un visitante de India ya puede leer el sitio traducido: Chrome, Edge, Safari y Firefox ofrecen traducir cualquier página extranjera. El `lang="es-MX"` actual dispara ese aviso. Solo falta avisarle a la gente: una línea en el pie/FAQ ("¿Lees en otro idioma? Tu navegador puede traducir esta página"). |
| 1 — Aviso | Pequeño banner/enlace para visitantes en inglés ("Looking for AI training jobs?") que explique que el sitio está en español y que el navegador lo traduce | 1 cambio en la plantilla | $0 | Reduce el rebote de visitantes que no hablan español, sin traducir nada. Valor bajo por sí solo. |
| 2 — Versión real en inglés (RECOMENDADO) | `/en/` con la interfaz traducida, mismos roles y plataformas, URLs propias y `hreflang` es/en | 1–2 sesiones de build con Gemini/ChatGPT (esfuerzo medio/alto, no máximo) + revisión | $0 | Ser encontrado en inglés: India, Filipinas, Nigeria, Kenia, Pakistán. Los títulos de los roles YA están en inglés; los resúmenes generados por el sync son plantillas, así que la versión en inglés se puede generar desde la misma plantilla. El trabajo real es traducir las cadenas fijas (H1, secciones, FAQ, notas de plataforma) y las plantillas. |
| 3 — Portugués | `/pt/` igual que el inglés | 1 sesión más (mismo patrón) | $0 | Brasil: el mercado más grande de LATAM. Hay roles en portugués en OpenTrain y Mercor. |

### Recomendación: inglés primero, después portugués

1. **Nivel 0 ya mismo** (una línea en el FAQ/pie): $0 y evita que un
   visitante que no habla español se vaya sin entender que el
   navegador traduce.
2. **Inglés como siguiente gran paso del sitio**, después de
   estabilizar la v3 y el SEO base (Search Console + og:image +
   primeras guías). No antes: una versión en inglés a medias (mitad
   traducida, mitad no) daña más que ayuda.
3. **Portugués después del inglés**, con el mismo patrón. No
   simultáneo: cada idioma duplica el mantenimiento de textos.
4. **Traducción automática como herramienta, no como producto:**
   para generar la versión en inglés se puede usar la API de Google
   Cloud Translation ($20 por millón de caracteres tras 500.000
   gratis al mes, según su página de precios) o el propio Gemini/
   ChatGPT, **siempre con revisión humana de Cassiel/Manolo antes de
   publicar**. Nunca publicar traducción sin revisar: un error en
   "paga" o "requisitos" es un dato falso.
5. **Qué se traduce y qué no:** se traduce la interfaz (H1, secciones,
   FAQ, botones, notas). Los títulos de los roles quedan en su idioma
   original (casi siempre inglés). Los links de aplicar no cambian.
   Cada página en inglés lleva su `canonical` y su `hreflang`
   correspondiente, y viceversa.
6. **Países que se abren con el inglés:** India (mercado gigante de
   entrenamiento de IA: DataAnnotation, Outlier, Appen y Perle
   contratan allí), Filipinas, Nigeria, Kenia, Pakistán, Sudáfrica.
   Ojo: la promesa del sitio cambia — de "elegible desde México" a
   "elegible desde tu país". Eso exige registrar la elegibilidad por
   país en los datos (ver sección 5), no solo "México: sí/no".

---

## 5. Más vacantes: plataformas, rubros y países

### Regla de oro (no cambia)

Solo se publica lo verificado: rol remoto, elegible desde el país del
lector, con link específico del rol (no índices) y paga real. Nada de
inventar. Las plataformas de abajo están marcadas con su estado de
verificación; las marcadas "por verificar" NO entran al sitio hasta
confirmar homepage, elegibilidad y paga.

### Plataformas candidatas (verificadas 30 nov – 1 dic 2026)

| Plataforma | Qué aporta | Paga publicada | México elegible | Estado | Entrada al sitio |
|---|---|---|---|---|---|
| **OpenTrain** (opentrain.ai) | Roles en español para México: Language Expert $16–45/h, AI Evaluation Specialist $25/h, Team Lead QA español $25–40/h, AI Quality Analyst $15/h | $15–45/h | **Sí, verificado en vivo 1 dic 2026** (página de español con roles para México) | Lista para agregar | Agregar a `platforms.json` + a las fuentes de la revisión diaria |
| **AuraOne** (auraone.ai) | Spanish AI Evaluation Specialist (México) | $25/h | **Sí** (Cassiel llenó el formulario; la plataforma lo confirma) | Lista para agregar | Igual que arriba |
| **Braintrust** (use-braintrust.com) | AI Data Collection Contributor (español, México) $13/h; evaluadores $25–70/h | $13–70/h | **Sí para data collection** (rol "Spanish Mexico" $13/h verificado 1 dic 2026) | Lista con cautela | Verificar antes de publicar cada rol: el proyecto de data collection tenía fecha límite 30 oct 2026 (puede haber cerrado o renovado) |
| **Perle** (perle.ai) | Expertos (medicina, derecho, ingeniería) + video/moción facial (México incluido) | Varía por región, no publicada antes de aplicar; $10 garantizados en la primera entrega de video | **Sí** (rol de face-motion lista India, Indonesia, Brasil, México) | Lista con advertencia | **Advertir en la nota de la plataforma:** parte del pago en su app es en token cripto (PRL), no en efectivo. Solo publicar roles con paga en efectivo verificada |
| **EliteBrain** | Finance & Accounting Expert (diseñar tareas + rúbricas) | $40–90/h | **Sí** ("candidates from all countries are welcome", verificado 30 nov 2026) | Lista | Es rubro finanzas de paga alta; exige 5+ años (el sitio lo marca dificultad alta) |
| **Fleet AI** | Finance/Management Consultant | $150/h | No verificado para México | Trayectoria, no inmediata | Solo como aspiracional; exige 5+ años en IB/PE o consultoría top |
| **Babel Audio** (babel.audio) | Conversación en español por audio | ~$20/h | **Por verificar** | No entra hasta verificar | Verificar un rol con México antes de agregarla |
| **Workbolt** (workbolt.ai) | Conversación en español por voz | $10–40/h | **Por verificar** | No entra hasta verificar | Igual que arriba |
| **DATAmundi** | Anotación, transcripción, traducción | $10–12/h | **Por verificar** (por proyecto) | No entra hasta verificar | Igual que arriba |

**Descartadas (no proponer):** Snorkel AI e Innodata (solo EE. UU.),
Xperteez (México no elegible), Welo Data ($4.80/h, bajo el piso),
Remotasks (Scale AI, excluida), SME Careers/SuperAnnotate (excluidas).

### Nuevos rubros (categorías)

Hoy hay 7 tipos. Los siguientes existen de verdad en las plataformas
y tienen demanda; cada uno crea una página de categoría nueva
automáticamente al aparecer el primer rol de ese tipo:

| Rubro nuevo | Dónde hay roles | Qué hay que cambiar |
|---|---|---|
| Voz / audio | Mindrift, Lionbridge, Babel, Workbolt, OpenTrain (ya existe en el código: `derive_type` mapea "voice" → "Voz / audio") | Nada: ya funciona; solo faltan roles |
| Software / ingeniería | AnyoneAI ($45–80/h), Claru (revisión de código Python $35–55/h), Mercor (software experts), Braintrust (code review $75–200/h) | Extender `derive_type` en `sync_vacancies.py` ("software", "code", "engineer", "developer") |
| Ciencia / STEM | AnyoneAI Physics Expert (México) $40/h, Mercor STEM | Extender `derive_type` ("physics", "math", "science", "chemistry", "biology") |
| Salud | Mercor (rubrics healthcare), DataAnnotation (roles médicos), Appen (expertos clínicos), Perle (medicina) | Extender `derive_type` ("health", "medical", "nurse", "clinical"); ojo: los roles que exigen título de médico (MD) los salta el sync por regla dura — solo entran los que no lo exigen |
| Derecho | Mercor (legal experts), Appen (expertos legales), Perle (litigation, corporate law) | Extender `derive_type` ("legal", "law", "lawyer") |
| Educación / docencia | Tutores y creadores de contenido educativo (ya existe "Tutoría" para títulos con "tutor") | Nada para tutor; extender para "teacher", "education" |
| Creatividad / escritura | Escritura creativa, redacción (Outlier, DataAnnotation) | Extender `derive_type` ("writing", "creative") |
| Traducción / localización | OpenTrain (traducción y localización), Lilt, OneForma | Extender `derive_type` ("translation", "localization") |

### Más países

1. **Primero: registrar la elegibilidad por país en los datos.**
   Hoy `mexico_eligible` es sí/no/sin verificar. Muchos roles listan
   varios países (Colombia, Argentina, Chile, Perú, Brasil). Añadir
   un campo `eligible_countries` (lista) en `roles.json` y mostrarlo
   en la tarjeta del rol. Sin esto, "más países" es solo una frase.
2. **Brasil / portugués:** el mercado más grande de LATAM después de
   México. Hay roles en portugués en OpenTrain y Mercor. Entra con la
   versión en portugués (sección 4), no antes.
3. **Filtro "abierto en todo el mundo":** plataformas como RemoExperts
   (casi todos sus roles) y Outlier publican roles sin restricción de
   país. Un filtro así en /empleos/ hace visible el inventario
   mundial sin cambiar la promesa LATAM.
4. **Inglés = India y Filipinas** (sección 4). No se promete nada de
   esos países hasta que la versión en inglés exista y los roles
   lleven su elegibilidad por país.

### Cómo entra una plataforma nueva al pipeline (sin reescribir nada)

1. Verificar homepage, elegibilidad desde México y paga (con enlace).
2. Agregar el objeto en `data/platforms.json` (`referral_url: null`).
3. Agregar la plataforma a las fuentes de la revisión diaria
   (cron 09:07): sus roles empiezan a aparecer en
   `seen_vacancies.json`.
4. El sync los publica solo si cumplen las reglas (status ALERTADO /
   applied, paga sobre el piso, URL específica del rol). Si es un
   rubro nuevo, extender `derive_type` en el mismo cambio.
5. Logo: bajar el favicon/logo (servicio de favicons de Google) a
   `src/assets/logos/` y verificarlo visualmente.
6. Build → deploy → commit `datos: agrega plataforma X`.
7. Fuentes de descubrimiento para la revisión diaria (ya verificadas
   30 nov 2026): AITraining.jobs México (1.697 roles, 39 plataformas),
   aitrainer.work México (930 roles), AIPayList (48 plataformas).
   Para el futuro (fase 3, sección 8): las bolsas Greenhouse, Lever y
   Ashby tienen APIs públicas de empleo para jalar roles sin scraping.

---

## 6. Comunidad

### Principio

La comunidad no se compra ni se abre vacía: se construye sobre algo
que la gente ya usa (el sitio + las alertas) y se abre cuando hay masa
crítica. Un grupo con 5 personas y cero mensajes daña la confianza.

### Fases

**Fase 1 — ahora, $0, sin backend (retención mínima viable):**

1. **Newsletter de LinkedIn (personal, semanal):** "Nuevos roles de
   la semana" — los roles nuevos de la revisión diaria + 1 consejo.
   Es el canal de retención hasta que exista el correo (fase 2).
   Objetivo: 100 suscriptores en el primer mes.
2. **Canal de WhatsApp (difusión, no grupo):** un canal con el nombre
   del sitio donde solo publica Cassiel/Manolo: rol nuevo destacado,
   2–3 veces por semana como máximo. El canal no exige moderación
   (nadie responde ahí) y WhatsApp es la app que más se usa en
   México/LATAM. Enlace al canal en el pie del sitio y en la bio de
   Instagram/Facebook.
3. **Historias de éxito (desde el día 1):** cuando alguien consiga
   trabajo por un rol del sitio (aunque sea 1 persona), pedirle
   permiso para publicar su historia (nombre o anónimo, paga
   aproximada, plataforma). Es la prueba social que hace crecer todo
   lo demás. Sin historias reales no hay comunidad, solo audiencia.

**Fase 2 — con backend (ya prevista como fase 2 del sitio):**

4. **Newsletter por correo con alertas por perfil:** el usuario deja
   su correo y su perfil (experiencia, área, paga mínima) y recibe
   aviso solo cuando se abre una vacante que encaje. Es la retención
   de verdad: el usuario vuelve porque el sitio le avisa, no porque
   se acuerde. Opciones: Formspree (gratis, rápido de conectar) o
   Cloudflare Workers + KV/D1 (gratis en free tier, todo en
   Cloudflare). Recomendación: Formspree primero (días), Workers si
   el volumen crece.
5. **Login + seguimiento de postulaciones (ya previsto):** el usuario
   ve a qué se postuló y qué sigue. Esto convierte visitantes en
   usuarios registrados: la base de la comunidad.

**Fase 3 — grupo, solo con masa crítica (500+ suscriptores de
newsletter o 5.000 visitas/mes):**

6. **Grupo de comunidad (elegir UNO):** WhatsApp Community (lo usa
   todo LATAM, moderación sencilla) o grupo de Telegram (mejor para
   canales + grupos grandes, menos spam de familiares). **No los dos
   a la vez**: dividir a 500 personas en dos grupos mata a los dos.
   Reglas claras desde el día 1: solo temas de trabajo de IA, sin
   spam, sin ofertas falsas; Manolo/Cassiel moderan.
   Discord NO se recomienda para este público: su audiencia es más
   de videojuegos/desarrollo y exige moderación activa constante.
7. **Grupo de Facebook (alternativa):** si la página de Facebook
   despega, el grupo vive ahí. Solo si la página ya tiene tracción;
   no abrir grupo y página a la vez desde cero.

### Qué NO hacer en comunidad

- No abrir comentarios en el sitio ahora: es estático, no hay backend
  ni moderación, y un muro de comentarios vacío o con spam daña.
- No crear el grupo de WhatsApp/Telegram esta semana: sin masa
  crítica se muere en 3 días y hay que cerrarlo.
- No prometer "te consigo trabajo": el sitio verifica roles y paga,
  no coloca gente. La promesa es "aquí están los roles reales, con
  paga real, elegibles desde tu país".

---

## 7. Branding: nombre, dominio, secciones y redes

### El problema

`empleos.cassielrom.com` es un subdominio genérico: describe el
contenido pero no es una marca. No se recuerda, no se dice en voz
alta, no cabe en un handle y, si el proyecto crece, el subdominio
personal lo ata a Cassiel en vez de al proyecto. Cassiel planea
cambiarlo en unos días cuando la página esté hecha: **la marca se
decide ANTES de invertir en SEO** (cambiar de dominio después cuesta
posicionamiento; se hace con redirecciones 301, pero siempre se pierde
algo).

### Posicionamiento (una frase)

**"Trabajos reales de entrenamiento de IA, con paga transparente,
para Latinoamérica — y luego para todo el mundo."**

Diferenciadores frente a agregadores en inglés (Humans Wanted,
AITraining.jobs): español primero, elegibilidad por país verificada
(no "remoto" en abstracto) y dificultad visible (sencilla/media/alta).
El tono del sitio ya lo tiene: directo, motivador, sin prometer
millones ("Gana enseñándole a la IA lo que ya sabes").

### Nombre: 3 opciones (con dominio verificado libre)

Verificación de dominios: RDAP de Verisign (registro .com) + who.is,
1 dic 2026. "Libre" = sin registro en el momento de la consulta;
**hay que reconfirmar al comprar** (cualquiera puede registrarlo
mientras tanto) y registrarlo pronto una vez decidido. Costo típico
de un .com: ~$12/año **(PAGO)**.

| # | Nombre | Dominio .com | Estado del dominio | Por qué sí | Por qué no |
|---|---|---|---|---|---|
| 1 | **TrabajaIA** | trabajaia.com | **LIBRE** (RDAP 404 + who.is "Available", 1 dic 2026) | Corto (9 letras), imperativo, memorable, se dice en voz alta ("trabaja-ia"), eslogan natural: "Trabaja entrenando IA". El nombre es acción, igual que el CTA "Empezar hoy". | **TikTok @trabajaia está ocupado** por una cuenta pequeña llamada "TrabajarIA" (10 seguidores, 15 videos, tema: crear/vender un producto de IA — verificado 1 dic 2026). En TikTok haría falta variante (@trabajaia.lat / @trabajaia.oficial). El nombre se parece a esa cuenta: riesgo de confusión bajo, pero existe. |
| 2 | **Empleos con IA** | empleosconia.com | **LIBRE** (RDAP 404, doble verificación, 1 dic 2026) | Descriptivo al 100%: nadie duda de qué es. Contiene "empleos", bueno para SEO en español. Cero colisión de marca: el nombre es genérico y los handles largos suelen estar libres. | Largo (13 letras): peor para decirlo, recordarlo y escribirlo. Suena a portal genérico, menos marca. El handle @empleosconia es largo para Instagram/TikTok. |
| 3 | **Tu Empleo IA** | tuempleoia.com | **LIBRE** (RDAP 404, doble verificación, 1 dic 2026) | Personal y cercano ("tu empleo"): encaja con comunidad y con el tono motivador del sitio. Fácil de recordar. | Un poco largo (11 letras). "Tu empleo" suena a bolsa de empleo general, no solo IA; habría que reforzarlo con el eslogan. |
| — | (extra) **IA Trabajos** | iatrabajos.com | **LIBRE** según RDAP directo (una sola verificación, 1 dic 2026 — reconfirmar al comprar) | Corto. | El orden de las palabras es menos natural en español ("trabajos IA" suena a calco del inglés). Solo como reserva si las 3 de arriba fallan. |

**Nombres descartados porque el .com está ocupado (verificado 1 dic
2026):** EntrenaIA (entrenaia.com), IAmpleo (iampleo.com), LaboraIA
(laboraia.com), GanaIA (ganaia.com), FormaIA (formaia.com), EmpleosIA
(empleosia.com), Talentia (talentia.com), EmpleaIA (empleaia.com),
IAEmpleo (iaempleo.com), EntrenaIALATAM (entrenalia.com), ChambaIA
(chambaia.com), EmpleosLATAM (empleoslatam.com), IATrabajo
(iatrabajo.com), TrabajoIA (trabajoia.com), AILATAM (ailatam.com),
TrabajosIA (trabajosia.com), EntrenarConIA (entrenarconia.com).
No se recomienda intentar comprarlos: negociar un dominio ocupado
suele costar mucho más que registrar uno libre.

**Recomendación: TrabajaIA / trabajaia.com.** Es el nombre más corto,
más memorable y más coherente con el tono del sitio. La colisión en
TikTok es real pero menor (cuenta de 10 seguidores, inactiva en la
práctica): se resuelve con una variante de handle en TikTok y con el
dominio + resto de redes en el nombre exacto. Segunda opción:
Empleos con IA, si Cassiel prefiere descripción total antes que marca.

### Nombres de las secciones (cómo debe llamarse cada una)

Nombres claros, orientados a la acción y buenos para SEO. Cambiar los
textos en las plantillas/`site.json` (no es un rediseño, solo texto).

| Sección actual | Nombre propuesto | Por qué |
|---|---|---|
| Home / héroe | **TrabajaIA — Trabajos de entrenamiento de IA para Latinoamérica** (H1) | H1 con la palabra clave + marca. El H1 actual ya dice casi esto; solo se le suma la marca |
| "Empieza sin experiencia" | **Empieza sin experiencia** (se queda) | Ya es claro y es el mejor gancho de entrada |
| "¿Te cuesta encontrar trabajo? Así se empieza" | **Cómo empezar en 4 pasos** | Más corto, más claro; el original es una pregunta larga |
| "Roles destacados" | **Roles destacados** (se queda) | Correcto; opcional: "Mejor pagados esta semana" si se ordena por paga y fecha |
| "¿Qué rol te conviene?" | **¿Qué rol te conviene?** (se queda) | Es el recomendador: el nombre ya es la pregunta del usuario |
| "Explorar por tipo de trabajo" | **Busca por área** | Más directo; "tipo de trabajo" es jerga interna |
| "Directorio de plataformas" | **Plataformas para aplicar** | "Directorio" suena a lista fría; "para aplicar" es acción |
| FAQ | **Preguntas frecuentes** (se queda) | Estándar, bueno para SEO |
| Newsletter | **Alertas de empleo** | "Newsletter" es jerga; "alertas" dice lo que el usuario gana |
| /empleos/ | **Empleos** (se queda) | Correcto |
| /plataformas/ | **Plataformas** (se queda) | Correcto |
| /categorias/ | **Áreas** (URL se mantiene /categorias/ por SEO) | En pantalla se lee mejor "Áreas"; la URL no se cambia para no romper enlaces |
| Nueva sección | **Guías** | La sección de contenido SEO (sección 2): "Guías para conseguir trabajo entrenando IA" |

### Redes sociales: nombres y handles (coherentes con el dominio)

Regla: **el mismo handle en todas las redes que se abran**. Si un
handle está ocupado en una red, variante mínima y documentada
(`.lat` u `oficial`), nunca un nombre distinto por red.

| Red | Nombre de la cuenta | Handle propuesto | Estado / nota |
|---|---|---|---|
| LinkedIn (página) | TrabajaIA (o el nombre elegido) | URL: linkedin.com/company/trabajaia | Verificar al crear; LinkedIn asigna la URL por disponibilidad |
| Facebook (página) | TrabajaIA | @trabajaia | Verificar al crear |
| Instagram | TrabajaIA | @trabajaia | **No se pudo verificar desde aquí** (Instagram no deja consultar perfiles sin sesión; no es prueba de disponibilidad ni de ocupación). Verificar al crear |
| TikTok | TrabajaIA | @trabajaia **OCUPADO** (cuenta "TrabajarIA", 10 seguidores, verificado 1 dic 2026) | Variante: @trabajaia.lat o @trabajaia.oficial |
| X | TrabajaIA | @trabajaia | Solo reservar; no se invierte tiempo ahí (sección 3) |

Si el nombre elegido es **Empleos con IA**: handles @empleosconia en
todas (largo pero probablemente libre en todas, incluido TikTok — por
verificar al crear). Si es **Tu Empleo IA**: @tuempleoia en todas.

### Cambio de dominio (cuando se decida la marca)

1. Registrar el .com elegido (Cloudflare Registrar o el registrador
   que ya usa; ~$12/año **(PAGO)**).
2. En Cloudflare Pages: adjuntar el dominio nuevo al proyecto
   `empleos-ia-latam` (mismo flujo que `empleos.cassielrom.com`).
3. **Redirección 301** del subdominio viejo al nuevo (o al revés, si
   el subdominio queda como respaldo): sin 301 se pierde el poco SEO
   acumulado y se rompen los enlaces compartidos.
4. Actualizar `data/site.json` (domain), sitemap, canonicals,
   `README.md` y GitHub (descripción del repo). Rebuild + deploy +
   commit `docs:`/`sitio:`.
5. Avisar en Search Console del cambio de dirección (herramienta de
   cambio de dirección de Google) y volver a pedir indexación.
6. No borrar el subdominio viejo de inmediato: mantenerlo
   redirigiendo al menos 6 meses.

---

## 8. Profesionalización: de proyecto a empresa (por fases)

Visión: que el sitio funcione como una empresa pequeña aunque hoy lo
lleven Cassiel + Manolo + modelos. No se reescribe nada de golpe: cada
fase da valor antes de pasar a la siguiente.

### Fase 0 — Hoy (stack actual: Python stdlib + Cloudflare Pages + git)

Lo que ya es profesional: datos versionados en JSON, build que valida
antes de escribir, despliegues atómicos con rollback (Pages guarda
cada despliegue), repo público como memoria, runbook, auditoría
semanal. Lo que falta: medición, pruebas automáticas y cierre de
roles viejos.

### Fase 1 — Endurecer lo que hay (semanas, $0)

- **Pruebas del generador:** `build.py --check` ya valida datos;
  agregar un script de pruebas que verifique en cada build: 0 tokens
  sin reemplazar, 0 URLs `.html`, conteos (roles/plataformas/
  páginas), JSON-LD válido, `og:image` presente. Si algo falla, el
  build no despliega.
- **CI en GitHub Actions (gratis):** en cada push, correr
  `build.py --check` y las pruebas. Si el check falla, el push se
  marca en rojo antes de desplegar.
- **Analítica (Cloudflare Web Analytics, gratis)** y `og:image`
  (sección 2).
- **RSS `/rss.xml` (estático, gratis):** el build genera un feed con
  los roles nuevos. Es retención y distribución gratis: cualquiera lo
  puede seguir en su lector, y los agregadores lo pueden consumir.
- **API estática `/api/roles.json`:** publicar el mismo `roles.json`
  (limpio) como archivo. Otros pueden consumirlo; el sitio se vuelve
  fuente, no solo destino.
- **Cierre de roles viejos:** la auditoría semanal revisa roles con
  más de 60 días y los marca `closed` si la publicación original ya
  no existe.
- **Guías /guias/** (sección 2).

### Fase 2 — Backend ligero (cuando el newsletter y el login lo pidan, $0 en free tiers)

Ya está previsto como fase 2 del sitio: login con seguimiento de
postulaciones, subida de CV con recomendación automática, newsletter
con aviso por correo cuando se abra una vacante de su perfil.

- **Newsletter por correo:** Formspree (gratis, se conecta en un
  formulario en días) o Cloudflare Workers + KV/D1 (gratis hasta
  100.000 peticiones/día en el free tier; todo queda en Cloudflare).
  Recomendación: Formspree primero, Workers si el volumen crece.
- **Login:** Cloudflare Access (gratis hasta 50 usuarios) o
  Clerk/Auth0 (free tier). No construir login propio: es el error
  clásico y el mayor riesgo de seguridad.
- **CV + recomendación:** subida de PDF, lectura del texto, cruce
  con los roles por palabras clave de área/experiencia/paga
  (reglas, no magia: el recomendador actual ya hace esto con 3
  preguntas; el CV solo rellena las respuestas).
- **Datos:** los datos de usuarios viven separados del repo (nunca
  en git): KV/D1 o la base del proveedor elegido. El repo sigue
  llevando solo el contenido público.

### Fase 3 — Backend real y pipeline de pulls (cuando haya tracción: p. ej. 1.000+ suscriptores o 5.000 visitas/mes)

- **API propia:** FastAPI o Cloudflare Workers + D1/Postgres con
  endpoints de roles, plataformas y alertas; panel de administración
  para que Cassiel cure roles (aprobar/rechazar/editar) sin tocar
  JSON a mano.
- **Pipeline de pulls (jalar empleos, no solo curar a mano):**
  las bolsas de empleo grandes tienen APIs públicas para consultar
  sus vacantes sin scraping: **Greenhouse Job Board API**
  (Meridial publica ahí), **Lever Postings API** (RWS, Lionbridge,
  Appen publican ahí) y **Ashby Posting API** (AnyoneAI publica
  ahí). Cada una necesita el token del tablón, visible en la URL de
  la bolsa de la plataforma. El pipeline diario consultaría esas
  APIs, normalizaría los roles y los pasaría por las mismas reglas
  de publicación del sync actual (elegibilidad, paga, dificultad).
  Para las plataformas sin API pública se mantiene la curación
  diaria: **el scraping es frágil y muchas bolsas exigen login; no
  se promete scraping total.**
- **Ingeniería de datos:** almacén ligero (SQLite → Postgres) con
  historial de roles (cuándo apareció, cuándo cerró, paga), dedup
  por URL, métricas (roles por plataforma, paga mediana por rubro,
  vida media de un rol) y monitoreo (si una fuente deja de responder,
  alerta en la auditoría semanal).
- **Equipo (roles, aunque hoy sean 2 personas + modelos):**
  producto/contenido (Cassiel: decide qué se publica, escribe
  guías, es la cara en LinkedIn), ingeniería (Manolo + Gemini/ChatGPT:
  código, despliegues, pipelines), datos (pipeline diario + calidad),
  crecimiento/comunidad (este plan). Más adelante: editor de guías y
  moderador de comunidad.
- **Costos fase 3 (avisar antes de gastar):** dominio ~$12/año
  **(PAGO)**; Workers de pago solo si se supera el free tier ($5/mes
  **(PAGO)**); base de datos según uso (D1 tiene free tier; Postgres
  gestionado es de pago **(PAGO)**). Nada de esto se contrata sin que
  el tráfico lo justifique.

---

## 9. Métricas: qué medir (con herramientas gratuitas)

Sin analítica no hay crecimiento, solo sensaciones. Medir 1 vez por
semana, no a diario.

| Métrica | Herramienta (gratis) | Objetivo inicial (primeros 3 meses) |
|---|---|---|
| Visitas y páginas vistas | Cloudflare Web Analytics | Tendencia creciente semana a semana; no hay número mágico el mes 1 |
| Origen de las visitas | Cloudflare Web Analytics (referidos) | Saber si viene de LinkedIn, Google o directo |
| Clics en "Aplicar" | Contar clics salientes (evento simple en el build o en el Worker, fase 2) | Es la métrica que importa: visitas que se convierten en postulaciones |
| Indexación | Google Search Console | Home + /empleos/ + /plataformas/ indexadas en 2 semanas; guías en 1 mes |
| Suscriptores del newsletter de LinkedIn | LinkedIn (panel de la newsletter) | 100 en el primer mes |
| Seguidores de la página de LinkedIn | LinkedIn | 100 en los primeros 2 meses |
| Seguidores Instagram/Facebook | Meta Business Suite | 100 en cada una en los primeros 2 meses |
| Roles y plataformas en el sitio | El propio repo (`roles.json`, `platforms.json`) | 25 roles y 28 plataformas en 3 meses |
| Errores | Auditoría semanal (`docs/AUDITORIA.md`) | 0 errores graves abiertos más de 1 semana |

---

## 10. Decisiones que debe tomar Cassiel

### De crecimiento (5)

1. **LinkedIn — ¿perfil personal como canal principal + página del
   sitio como presencia oficial?** Recomendación: sí (sección 1).
2. **¿Primera red nueva: Instagram + Facebook a la vez, o solo una?**
   Recomendación: las dos con el mismo contenido en Meta Business
   Suite, cuando la v3 esté estable.
3. **¿Newsletter de LinkedIn ahora como canal de alertas, mientras
   llega el backend de correo?** Recomendación: sí, 1 edición semanal.
4. **¿Versión en inglés antes o después de ampliar plataformas y
   rubros?** Recomendación: después de estabilizar la v3 y el SEO
   base; antes que el portugués.
5. **¿Grupo de comunidad ahora o al llegar a 500 suscriptores?**
   Recomendación: esperar; primero el canal de WhatsApp (difusión).

### De branding (5)

6. **Nombre: ¿TrabajaIA, Empleos con IA o Tu Empleo IA?**
   Recomendación: **TrabajaIA** (corto, memorable, acción pura).
7. **Dominio: ¿trabajaia.com, empleosconia.com o tuempleoia.com?**
   Recomendación: **trabajaia.com** (libre, verificado 1 dic 2026);
   registrar pronto, antes de invertir en SEO.
8. **Handles: ¿el mismo nombre en todas las redes?** Recomendación:
   sí; en TikTok usar @trabajaia.lat (el @trabajaia está ocupado por
   "TrabajarIA").
9. **¿TikTok ahora o en fase 2?** Recomendación: fase 2, republicando
   los Reels de Instagram.
10. **¿Se decide la marca antes de invertir en SEO?** Recomendación:
    sí: cambiar de dominio después cuesta posicionamiento.

---

## Fuentes y verificación (1 dic 2026)

- Estado del sitio y del pipeline: repo `~/workspace/empleos-ia-latam/`
  (`README.md`, `docs/ARCHITECTURE.md`, `docs/RUNBOOK.md`,
  `data/site.json`, `data/platforms.json`, `data/roles.json`,
  `scripts/sync_vacancies.py`); HTML generado en `site/`.
- Sitio en vivo verificado por web: home (14 roles, 24 plataformas,
  $120/hora máx.), sitemap (34 URLs limpias), robots.txt (permite
  todo, declara el sitemap). `site:empleos.cassielrom.com` = 0
  resultados (sin indexar).
- Plataformas candidatas: investigación 30 nov 2026
  (`~/workspace/research_notes/plataformas-trabajo-remoto-ia-datos-20261130-0020/report.md`,
  verificar sus cifras antes de publicar) + verificación en vivo
  1 dic 2026 de OpenTrain, Braintrust y Perle por búsqueda web.
- Widget de Google Translate: descontinuado para sitios comerciales
  (soporte terminado 1 oct 2026), verificado por web 1 dic 2026.
- Dominios: RDAP de Verisign + who.is, 1 dic 2026 (ver sección 7).
- TikTok @trabajaia ocupado por "TrabajarIA" (10 seguidores),
  verificado por web 1 dic 2026. Instagram no se pudo verificar sin
  sesión: los handles de Instagram/Facebook/LinkedIn/X hay que
  confirmarlos al crear las cuentas.
- No se inventó ningún link de referido, cifra ni dato: lo no
  verificado está marcado "por verificar" en este documento.
