# Brief v2 — Rediseño Empleos IA LATAM (para Gemini Neon)

> Rediseño mayor del sitio existente. Modifica el código v1 adjunto, no lo
> reescribas desde cero: conserva su lógica (validación, build atómico,
> JSON-LD, sitemap, filtros que funcionan sin JS) y amplíala a varias
> páginas con el diseño y el contenido de este brief.

## 1. Referencia: humanswanted.io (estudiar su estructura, no copiar su texto)

- Home: héroe con H1 motivador + sub con rango de paga + CTA; sección de
  ejemplos ("From 5,000 open paid projects..."); sección "Having a hard
  time finding work? We help you get it." con 4 pasos numerados.
- Página de empleos (/jobs): "Paid projects", línea de conteo ("5,000 open
  AI training jobs from 77 platforms"), chips de categorías ("No
  experience", "Data annotation", "Spanish speakers"...), sección "By kind
  of work", sección "By platform" ("Pay, requirements and how to get in:"),
  listado agrupado por plataforma con la paga en cada rol, y FAQ final
  ("What are AI training jobs?", "How much do they pay?", "Can I get one
  with no experience?", "Are they remote?", "How do I apply?") + nota de
  monetización ("We may earn a referral fee if you are accepted, which
  never changes your pay").
- Nuestro sitio es la versión en español, solo para Latinoamérica
  (elegible desde México), con paga transparente y dificultad visible.

## 2. Qué cambió en los datos (ya está hecho, solo léelo)

- Dificultad ahora es `sencilla` / `media` / `alta` (ver
  `docs/DATA_SCHEMA.md`): sencilla = sin experiencia, tareas simples;
  media = requiere experiencia/formación o entrevista/prueba; alta =
  listón alto. **A más dificultad, más paga.**
- Campo nuevo opcional `hours_per_week` (número o null): horas por semana
  si la publicación las indica. Solo con este dato se muestra el
  potencial mensual.
- 14 roles, 24 plataformas. Hay roles sencillos de paga baja ($6–9/hora)
  publicados a propósito: son la puerta de entrada sin experiencia.
- Logos en `src/assets/logos/<platform_id>.png` (20 de 24; `handshake` es
  `.jpg`). Falta logo: `rise-data-labs` (sin homepage verificada) y
  cualquier plataforma nueva: el build debe mostrar iniciales en ese caso.
- Imagen del héroe: `src/assets/hero.webp` (2240×1120, azul marino, sin
  texto, espacio libre a la izquierda para el titular).

## 3. Páginas a generar (todas estáticas, en español)

| Página | Contenido |
|---|---|
| `index.html` (home) | Héroe (imagen + H1 + sub + 2 CTA + stats), "Empieza sin experiencia", 4 pasos, roles destacados (los 6 de mayor paga), chips de categorías, directorio de plataformas (resumen), FAQ, nota de monetización, footer |
| `empleos/index.html` | Todos los roles agrupados por plataforma, con filtros (plataforma, dificultad, paga, tipo, texto) y línea de conteo |
| `plataformas/index.html` | Directorio de las 24 plataformas: logo, nombre, rango de paga, enfoque, nº de roles, enlace |
| `plataformas/<id>.html` | Una por plataforma: logo, nombre, paga, enfoque, notas, cómo entrar, sus roles |
| `categorias/<slug>.html` | Una por `type` (p. ej. `evaluacion-en-espanol`): los roles de esa categoría |

- Navegación común en todas: header con logo/nombre + enlaces Inicio /
  Empleos / Plataformas, y footer con la nota de monetización y contacto.
- Rutas relativas: el sitio se sirve desde la raíz del dominio; usa rutas
  absolutas desde raíz (`/empleos/`, `/plataformas/mercor.html`).

## 4. Diseño

- Paleta del héroe: azul marino profundo de fondo, blanco, acento ámbar.
  Limpio, profesional, minimalista. Sin frameworks, sin recursos externos
  (nada de Google Fonts ni CDNs), sin trackers. Tipografía del sistema.
- Responsive (móvil primero): tarjetas en 1 columna en móvil, 2–3 en
  escritorio. Héroe con la imagen de fondo a la derecha y el texto a la
  izquierda en escritorio; apilado en móvil.
- Tarjeta de rol: logo de la plataforma (40 px, con fallback de iniciales
  si no existe el archivo), título, plataforma, **paga como "hasta
  $X/hora"** (el tope del rango; si `pay` es null, "Paga no publicada" +
  `pay_note`), badge de dificultad con color (Sencilla = verde, Media =
  ámbar, Alta = rojo/violeta), tag "Sin experiencia" cuando es sencilla,
  tag del tipo, potencial mensual (solo si `hours_per_week` existe:
  tope × horas × 4.33, redondeado, con la etiqueta "aprox." y "N
  h/semana"), resumen, botón "Aplicar" (enlace externo, `target="_blank"`,
  `rel="noopener"`).
- La página debe motivar: la paga y el potencial mensual van en grande;
  la dificultad sencilla se presenta como oportunidad ("ideal para
  empezar"), no como defecto. El copy empuja a postularse a varios roles.

## 5. Copy exacto (español, usar tal cual salvo ajustes mínimos)

- H1: "Gana enseñándole a la IA lo que ya sabes"
- Sub: "Proyectos remotos y flexibles, desde $6/hora en roles sencillos
  hasta más de $100/hora en revisión especializada. Gratis. Roles
  abiertos de Mercor, Outlier, DataAnnotation y 21 plataformas más,
  todos elegibles desde México."
- CTA 1: "Ver cuánto paga tu área" → `/empleos/`
- CTA 2: "Sin experiencia? Empieza aquí" → `/empleos/` con el filtro de
  dificultad en "Sencilla"
- Stats (calculados del build, nunca escritos a mano): roles abiertos,
  plataformas activas, paga máxima del sitio.
- Sección "Empieza sin experiencia": "Hay roles sencillos desde $6/hora
  que no piden experiencia ni título: calificar respuestas, anotar datos,
  evaluar en español. Son la puerta de entrada: empiezas, aprendes y
  subes a roles de $40, $80 o $120/hora."
- 4 pasos ("¿Te cuesta encontrar trabajo? Así se empieza"):
  1. "Hoy — Regístrate gratis en las plataformas que te interesen."
  2. "Después — Postúlate a varios roles: mientras más, más chances."
  3. "Antes de aplicar — Lee los requisitos y prepara tu perfil."
  4. "Después — La plataforma te paga directamente a ti."
- Cierre motivador antes del footer: "Mientras más te postules, más
  chances tienes. Empieza hoy con un rol sencillo y sube de nivel."
- FAQ (5 preguntas, respuestas de 1–3 líneas):
  - "¿Qué son los trabajos de entrenamiento de IA?" — Pagan por enseñar y
    probar modelos de IA: calificar y reescribir respuestas, anotar texto,
    imágenes y audio, escribir prompts y revisión de expertos.
  - "¿Cuánto pagan?" — Desde $6/hora en roles sencillos hasta $150/hora
    en revisión especializada. La paga es la que publica cada plataforma
    y no está garantizada; a más dificultad, más paga.
  - "¿Puedo conseguir uno sin experiencia?" — Sí: varios roles solo piden
    leer con cuidado y escribir claro. Casi todas las plataformas ponen
    una evaluación antes del trabajo pagado.
  - "¿Son remotos?" — Casi todos son remotos y en tu propio horario.
    Todos los roles de este sitio son elegibles desde México.
  - "¿Cómo aplico?" — Cada rol enlaza a la página de su plataforma,
    donde te postulas y donde te pagan. Postularse es gratis.
- Nota de monetización (footer y FAQ): "Cómo ganamos dinero: si te
  aceptan por un enlace de referido, la plataforma puede pagarnos una
  comisión. Eso nunca cambia lo que te pagan a ti."

## 6. Generador (`scripts/build.py`, modificar el v1)

- Seguir Python 3.11 stdlib, sin dependencias. Conservar: `--check`
  (ahora valida también que `difficulty` sea sencilla/media/alta y que
  `hours_per_week` sea número o null), escritura atómica (temp + swap),
  `build.py` sin argumentos genera todo.
- Generar todas las páginas de la sección 3 + `sitemap.xml` (todas las
  URLs) + `robots.txt`. Copiar a `site/`: `main.css`, `main.js`,
  `favicon.svg`, `hero.webp`, `logos/` (solo los archivos que existen).
- Parsear el tope de la paga: `pay` viene como `"$35/hora"` o
  `"$85–110/hora"` (guion largo). El tope es el segundo número si hay
  rango, si no el único. Potencial mensual = tope × horas × 4.33,
  redondeado a entero, solo si `hours_per_week` no es null.
- Logo: si existe `src/assets/logos/<platform_id>.png` (o `.jpg` para
  handshake), renderizar `<img>`; si no, un círculo con las iniciales
  del nombre de la plataforma.
- JSON-LD `JobPosting` en cada página que liste roles (mismo criterio
  v1: solo roles con paga no nula; `baseSalary` solo para tarifas
  simples de un solo valor).
- Filtros (como v1): los controles empiezan `hidden` y `main.js` los
  revela; la página funciona sin JS. En `empleos/index.html` añadir
  filtro por dificultad y búsqueda por texto.
- No inventar datos: todo sale de `data/*.json`. Si falta un dato, el
  elemento no se muestra (nunca un placeholder con texto inventado).

## 7. Archivos a devolver (completos, sin truncar, sin placeholders)

- `scripts/build.py` (v2, modificado)
- `src/templates/base.html`
- `src/templates/index.html` (home)
- `src/templates/empleos.html`
- `src/templates/plataformas.html` (directorio)
- `src/templates/plataforma.html` (detalle por plataforma)
- `src/templates/categoria.html`
- `src/templates/partials/header.html`
- `src/templates/partials/footer.html`
- `src/templates/partials/role_card.html`
- `src/templates/partials/platform_card.html`
- `src/styles/main.css`
- `src/templates/main.js` (se copia a `site/main.js` como en v1)
- `src/assets/favicon.svg` (si cambia; si no, decir que se conserva)

No modificar: `data/`, `docs/`, `scripts/ingest.py`,
`scripts/sync_vacancies.py`. Solo leerlos.

## 8. Archivos base que se te entregan

- Este brief, `README.md`, `docs/ARCHITECTURE.md`,
  `docs/DATA_SCHEMA.md`, `docs/RUNBOOK.md`
- `data/site.json`, `data/platforms.json`, `data/roles.json`
- v1: `scripts/build.py`, `src/templates/base.html`,
  `src/templates/index.html`, `src/templates/partials/role_card.html`,
  `src/templates/partials/platform_card.html`,
  `src/templates/partials/header.html`, `src/templates/partials/footer.html`,
  `src/styles/main.css`, `src/templates/main.js`,
  `src/assets/favicon.svg`, `src/assets/hero.webp`,
  `src/assets/logos/` (20 archivos; la lista está en el repo)
