# Brief v3 — Rediseño de Empleos IA LATAM (ChatGPT)

> Lee este archivo primero. Es la especificación completa. Los demás archivos
> adjuntos son el contexto: el código v2 actual (que debes MODIFICAR, no
> reescribir desde cero), los datos y la documentación del proyecto.

## 1. Contexto

Empleos IA LATAM (https://empleos.cassielrom.com) es un agregador de trabajos
remotos de entrenamiento de IA, en español, solo con roles verificados como
elegibles desde México/Latinoamérica. El usuario (Cassiel, el dueño) revisó
la v2 en vivo y pidió este rediseño. Su frase: "quiero que sea la mejor
página para este rubro".

Referencia de diseño principal: **humanswanted.io** (estructura: héroe con
estadísticas, 4 pasos, chips de categorías, directorio de plataformas, FAQ).
Copia tanto como puedas de los patrones visuales de los agregadores de empleo
que funcionan (hero compacto, filtros por botones, tarjetas claras, FAQ en
tarjetas), adaptados a este sitio. El diferenciador propio es LATAM: la página
debe decirle a cada visitante **qué roles ya puede hacer hoy según su
experiencia** y cuáles le convienen para subir de nivel.

## 2. Lo que está mal en la v2 (feedback literal del dueño)

1. **La imagen del héroe es gigantesca**: ocupa toda la pantalla; al entrar,
   parece que la página no está cargando. Debe ser MUCHÍSIMO más pequeña.
2. **Falta un botón de acción claro**: quiere un CTA "Empezar hoy" (o similar)
   que lleve directo a ver las vacantes a las que ya se puede postular en ese
   mismo momento.
3. **El texto no tiene formato**: unas cosas amontonadas, otras muy separadas.
   Falta ritmo tipográfico y jerarquía clara. Todo debe ser más legible y más
   bonito.
4. **La sección "¿Te cuesta encontrar trabajo? Así se empieza" se ve vacía**:
   solo aparecen "Hoy", "Antes de aplicar" y "Después", sin imágenes, sin
   transiciones, nada intuitivo.
5. **"Roles destacados" sí le gusta**: se queda como está; solo pulido menor.
6. **"Preguntas frecuentes" no le convence**: cambiar el diseño.
7. **Los filtros de /empleos/ ("Todos los roles abiertos") no le gustan**:
   los desplegables no son intuitivos. Quiere pulsar un botón que ya esté en
   la página y que el filtro cambie automáticamente.
8. **En general**: más intuitivo, más fácil de leer, más fácil de entender.

## 3. Cambios requeridos (en orden de prioridad)

### 3.1 Héroe compacto (lo más urgente)

- La imagen (`hero.webp`, 2240×1120, ya existe en `src/assets/`) debe verse
  MUCHO más pequeña: en escritorio, como visual lateral de **máximo 320–380 px
  de ancho** junto al texto (no como fondo a pantalla completa); en móvil,
  como una franja pequeña de **máximo 140–160 px de alto** encima del texto.
  No regeneres la imagen; solo cambia el CSS para mostrarla pequeña.
- El héroe completo (título + subtítulo + botones + estadísticas) debe caber
  **por encima del pliegue en escritorio** (altura total del héroe ≤ ~480 px).
  Reduce el padding vertical del héroe y el tamaño del subtítulo si hace falta.
- Al entrar a la página debe verse de inmediato el título, los botones y las
  estadísticas, sin tener que hacer scroll y sin una imagen gigante.

### 3.2 CTA "Empezar hoy"

- Botón primario (ámbar, el más visible del héroe): **"Empezar hoy"** →
  `/empleos/?dificultad=sencilla` (los roles que ya se pueden hacer sin
  experiencia).
- Botón secundario: **"Ver cuánto paga tu área"** → `/empleos/`.
- El banner final de la página mantiene su CTA ("Ver todos los roles").

### 3.3 Ritmo tipográfico y espaciado (todo el sitio)

- Unifica el ritmo vertical: mismo padding de sección en todo el sitio,
  jerarquía clara (H1 grande, H2 de sección con su subtítulo/meta siempre en
  el mismo lugar), y separación consistente entre bloques.
- Nada amontonado ni con huecos enormes: revisa cada sección (héroe, "Empieza
  sin experiencia", pasos, destacados, categorías, plataformas, FAQ, banner
  final, pie) y deja un espaciado parejo y respirable.
- Mejora la legibilidad: interlineado cómodo, ancho de línea controlado en
  párrafos (máx. ~68 caracteres), y contraste suficiente en todos los textos.

### 3.4 Sección de pasos: de vacía a visual

- Rediseña "¿Te cuesta encontrar trabajo? Así se empieza" como una **línea de
  tiempo visual**: círculos numerados unidos por una línea conectora, un icono
  SVG inline distinto por paso (persona, lista, documento, dinero), y el texto
  de cada paso debajo. En móvil, la línea de tiempo es vertical.
- Enriquece el copy de cada paso (mismo significado, mejor redactado):
  1. **Hoy** — "Crea tu cuenta gratis en las plataformas que te interesen."
  2. **Después** — "Postúlate a varios roles: mientras más, más chances."
  3. **Antes de aplicar** — "Lee los requisitos y prepara tu perfil."
  4. **Después** — "La plataforma te paga directamente a ti."
- La sección debe sentirse llena e intuitiva: iconos, línea, números y texto
  trabajando juntos, no cuatro tarjetas planas.

### 3.5 FAQ con diseño nuevo

- Cambia el diseño de "Preguntas frecuentes": pasa de la lista simple de
  `<details>` a una **rejilla de tarjetas en dos columnas** (escritorio) con
  cada pregunta como título de tarjeta y su respuesta dentro, o a un acordeón
  estilizado con borde izquierdo de color y un indicador claro de abrir/cerrar.
  Elige el que se vea mejor; lo importante es que ya no se vea como una lista
  plana.
- Mantén las 5 preguntas y respuestas actuales (puedes pulir la redacción sin
  cambiar el significado).

### 3.6 Filtros de /empleos/ por botones (no desplegables)

- Sustituye los 4 `<select>` por **grupos de botones/chips clicables** que
  filtran al instante:
  - **Plataforma**: un chip por cada plataforma que tiene roles abiertos.
  - **Dificultad**: chips "Sencilla", "Media", "Alta" (+ "Todas").
  - **Tipo**: un chip por cada tipo de trabajo.
  - **Paga**: chips "Con paga publicada" / "Sin paga publicada" (+ "Todas").
- Mantén el campo de búsqueda por texto.
- Al pulsar un chip se activa (estado visual claro: fondo ámbar) y el listado
  se filtra automáticamente, sin botón de aplicar. El contador ("Mostrando X
  de Y roles") se actualiza. Botón "Limpiar filtros" para resetear.
- Mantén el soporte de parámetros de URL (`?dificultad=sencilla`,
  `?plataforma=...`, `?tipo=...`, `?paga=...`, `?q=...`) para que los enlaces
  desde la home y el recomendador sigan funcionando.
- Los controles siguen empezando ocultos y `main.js` los revela (el sitio debe
  seguir funcionando sin JS: sin JS se ven todos los roles).

### 3.7 Recomendador "¿Qué rol te conviene?" (nuevo, el diferenciador LATAM)

- Nueva sección en la home, después de "Roles destacados": **"¿Qué rol te
  conviene?"**.
- Tres preguntas rápidas, cada una con botones (no desplegables):
  1. **¿Qué experiencia tienes?** — "Sin experiencia" / "Algo de experiencia" / "Soy experto"
  2. **¿En qué eres bueno?** — "Español" / "Finanzas y contabilidad" / "Datos y evaluación" / "De todo un poco"
  3. **¿Qué paga buscas?** — "Cualquiera" / "Desde $15/hora" / "Desde $40/hora"
- Al responder, la sección muestra en vivo: **"Te recomendamos N roles"** con
  una frase según el perfil ("Estos ya los puedes hacer hoy" para dificultad
  sencilla; "Estos son para subir de nivel" para media/alta) y un botón
  **"Ver mis roles recomendados"** que lleva a `/empleos/` con los filtros
  correspondientes ya aplicados (vía parámetros de URL).
- Reglas de recomendación (solo con los datos que ya existen, sin inventar
  nada):
  - "Sin experiencia" → solo dificultad `sencilla`.
  - "Algo de experiencia" → `sencilla` + `media`.
  - "Soy experto" → todas.
  - "Español" → tipos que contengan "español" o roles de evaluación en español.
  - "Finanzas y contabilidad" → tipo "Finanzas / contabilidad".
  - "Datos y evaluación" → tipos de evaluación, rúbricas y datos.
  - "De todo un poco" → sin filtro de tipo.
  - Paga mínima → filtra por el tope de la paga del rol (roles sin paga
    publicada cuentan como "cualquiera").
- Todo en cliente (`main.js`), sin cuentas, sin enviar datos a ningún lado.
  El conteo debe calcularse desde los roles reales de la página (usa los
  atributos `data-*` de las tarjetas de rol de la home, o un pequeño JSON
  embebido generado por `build.py` con id, dificultad, tipo y tope de paga).

### 3.8 Newsletter (nuevo, solo interfaz por ahora)

- Nueva sección antes del pie: **"Avísame cuando haya un rol para mí"**.
- Un campo de correo + botón "Avísame" + nota: "Gratis. Solo te escribimos
  cuando se abre una vacante que encaje con tu perfil. Sin spam."
- El formulario apunta a `"#"` por ahora y lleva un comentario visible en el
  código (`<!-- TODO: conectar el backend del newsletter (Formspree o Worker) -->`).
  NO inventes un endpoint que no existe. El backend se conectará después.

### 3.9 "Roles destacados": solo pulido menor

- Se queda como está. Solo ajusta espaciado y hover si hace falta para que
  encaje con el nuevo ritmo visual. No cambies su contenido ni su orden.

## 4. Qué se mantiene (no lo rompas)

- **Datos**: todo sigue saliendo de `data/*.json`. No inventes roles,
  plataformas, pagas, fechas ni enlaces. Lo que falta, no se muestra.
- **Generador**: `scripts/build.py` sigue siendo stdlib-only, con `--check`
  (valida dificultad, `hours_per_week`, `platform_id`, URLs https, etc.) y
  escritura atómica en `site/`. Puedes modificarlo para las nuevas secciones
  (recomendador, newsletter, chips de filtros), pero no cambies su
  arquitectura ni su CLI.
- **URLs limpias**: los enlaces, canonicals y sitemap usan rutas limpias
  (`/`, `/empleos/`, `/plataformas/`, `/plataformas/<id>`,
  `/categorias/<slug>`), SIN `.html` — Cloudflare Pages redirige 308
  cualquier URL `.html` a su versión limpia.
- **SEO**: JSON-LD `JobPosting` en roles con paga publicada (mismo criterio
  v2: solo paga no nula; `baseSalary` solo para tarifa fija por hora),
  meta/OG por página con su canonical propio, `lang="es-MX"`.
- **Paga y potencial mensual**: en las tarjetas, la paga se muestra como
  "hasta $X/hora" (tope del rango); el potencial mensual solo cuando se
  conocen las horas/semana (tope × horas × 4,33, etiquetado "aprox.").
- **Dificultad**: badges Sencilla (verde) / Media (ámbar) / Alta (violeta).
- **Logo con fallback**: si no existe el logo de la plataforma, iniciales.
- **Sin recursos externos**: sin frameworks, sin trackers, fuentes del
  sistema. Mobile-first. El sitio funciona sin JS (filtros y recomendador
  son mejora progresiva).
- **Idioma**: todo el contenido visible en español (es-MX).

## 5. Fuera de alcance en esta v3 (no lo construyas)

- **Login / cuentas de usuario, subida de CV y lectura automática del CV**:
  eso es una fase 2 con backend (autenticación, base de datos, parseo de CV).
  En esta v3 el recomendador es el sustituto sin login. No crees páginas de
  login ni formularios de subida de CV.
- **Backend del newsletter**: solo la interfaz (ver 3.8).
- **Nuevos roles o plataformas**: los datos no cambian en esta v3.

## 6. Archivos que debes devolver (13 + favicon solo si cambia)

- `scripts/build.py`
- `src/templates/base.html`
- `src/templates/index.html`
- `src/templates/empleos.html`
- `src/templates/plataformas.html`
- `src/templates/plataforma.html`
- `src/templates/categoria.html`
- `src/templates/partials/header.html`
- `src/templates/partials/footer.html`
- `src/templates/partials/role_card.html`
- `src/templates/partials/platform_card.html`
- `src/styles/main.css`
- `src/templates/main.js`

Devuelve el código COMPLETO de cada archivo, sin recortar, en bloques
separados y bien marcados. Si no cabe en un mensaje, divídelo en varios
mensajes, un archivo (o dos) por mensaje. No resumas el código ni lo
describas: devuélvelo entero y listo para guardar tal cual.

## 7. Autocontrol antes de devolver el código

1. `python3 scripts/build.py --check` debe pasar (14 roles abiertos, 24 plataformas activas).
2. El build debe generar las 34 páginas (home, /empleos/, /plataformas/, 24 de plataforma, 7 de categoría) + sitemap + robots.
3. Cero tokens `{{` sin reemplazar en el HTML generado.
4. La imagen del héroe se ve pequeña (CSS con ancho/alto máximo, nunca a pantalla completa).
5. Los filtros de /empleos/ son botones y filtran al instante; los parámetros de URL funcionan.
6. El recomendador calcula el conteo desde los datos reales y el botón lleva a /empleos/ con los filtros aplicados.
7. Ningún enlace interno, canonical ni entrada del sitemap lleva `.html`.
8. El formulario del newsletter apunta a `"#"` y lleva el comentario TODO.
