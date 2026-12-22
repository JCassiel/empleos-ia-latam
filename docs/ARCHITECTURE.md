# Arquitectura — Empleos IA LATAM

Decisiones tomadas y por qué. Si una decisión cambia, se actualiza este
archivo en el mismo commit que la implementa.

## 0. Principios — construir para escalar, no para el MVP

El proyecto se construye como si fuera a durar años y a crecer 10× en
contenido y tráfico: estructura clara, documentación al día, decisiones
escritas y nada de atajos que solo funcionan una vez. No es un proyecto
"vibeado" que se cae al escalar; es un sistema mantenible.

- **Separación de responsabilidades:** datos (`data/`), plantillas
  (`src/templates/`), generación (`scripts/`), salida (`site/`). Un
  cambio toca una sola capa.
- **Un cambio, un commit, su doc actualizada** en el mismo commit.
  La deuda técnica se registra en `docs/AUDITORIA.md` con su motivo;
  no se esconde ni se deja para "después".
- **Todo lo que se puede romper tiene test** (Fase A: 57 tests) y el
  build valida antes de escribir nada. Si el build falla, `site/`
  queda intacto.
- **Sin dependencias sin justificar:** stdlib primero; cada dependencia
  nueva (pytest, jsonschema) se anota con su motivo y es opcional en
  ejecución cuando se puede.
- **Sin secretos en el repo** (ni en el historial), sin PII innecesaria,
  sin trackers de terceros salvo el beacon de Cloudflare.
- **Si un archivo pasa de ~1.500 líneas o un módulo hace más de una
  cosa, se divide** en vez de seguir creciendo. Candidato actual:
  `build.py` (~1.200 líneas) cuando llegue el blog.
- **Escalado por fases, no reescrituras:** JSON → base de datos →
  data lake (Fases A/B/C en `docs/PORTAFOLIO_DATA_ENGINEER.md`);
  estático → Workers + D1 para cuentas y newsletter.
- **Rendimiento:** estático servido por CDN, assets con hash de
  contenido, nada de JS pesado.

**Límites conocidos hoy:** `build.py` es un solo archivo grande
(dividir al llegar el blog); un solo archivo CSS; JSON como base de
datos hasta la Fase B; el workflow de CI está escrito pero pendiente
de subir a GitHub (falta el scope `workflow` en el token).

## 1. Sitio estático generado, sin backend (MVP)

El contenido cambia una vez al día (revisión de vacantes), no cada segundo.
Un sitio estático es más rápido, más barato (Cloudflare Pages, gratis),
más seguro (sin servidor que atacar) y mejor para SEO. No hay cuentas de
usuario, ni formularios, ni base de datos en el MVP.

Si más adelante hacen falta alertas por correo o cuentas, se agregan como
un servicio aparte, sin reescribir el sitio.

## 2. Datos en JSON, separados del HTML

Toda la información vive en `data/*.json` y las plantillas solo la muestran.
Esto es lo que hace el proyecto modificable: cambiar el H1 es editar
`data/site.json`; agregar un rol es agregar un objeto en `data/roles.json`.

Nunca se escribe un dato (paga, link, fecha) directamente en una plantilla.

## 3. Generador propio en Python (stdlib, sin dependencias)

`scripts/build.py` usa solo la biblioteca estándar de Python. Sin
frameworks, sin Node, sin instalación de nada: cualquiera con Python 3.11+
puede reconstruir el sitio con un comando. El generador es pequeño y
legible a propósito; si crece, se divide en módulos, no se cambia de stack.

## 4. Plantillas en archivos separados

Una plantilla por página y parciales por componente (tarjeta de rol,
tarjeta de plataforma, cabecera, pie). Ningún archivo HTML pasa de lo
necesario para su parte. El CSS vive en un solo archivo (`main.css`)
sin framework: el sitio es contenido, no una app.

Desde la v2 (1 dic 2026) el sitio es multipágina: `index.html` (home
motivadora), `empleos.html` (todos los roles agrupados por plataforma,
con filtros), `plataformas.html` (directorio), `plataforma.html` (una
página por plataforma) y `categoria.html` (una página por tipo de
trabajo). Con 12 roles y 22 plataformas (dic 2026, tras la limpieza de plataformas sin programa de referidos), el build genera 75 páginas.
Las tarjetas de rol llevan logo de la plataforma (archivo en
`src/assets/logos/<id>.png`, o iniciales como fallback cuando no hay
logo) y badge de dificultad (`sencilla` / `media` / `alta`).

### Catálogo bilingüe y guías por país

El catálogo muestra primero la tarifa, la elegibilidad y el idioma declarado
en el título o tipo del rol. Las vacantes con el mismo título, plataforma y
tarifa equivalente se agrupan con `details`. Cada variante conserva su
identificador y sus enlaces. El filtro `piso` compara el límite inferior
publicado en USD por hora. Los enlaces existentes con `minimo` siguen usando
el límite superior publicado.

El contenido de las guías vive en `data/countries/<slug>.md` para español y
`data/countries/<slug>.en.md` para inglés. Si existe la versión en inglés,
el build genera `/en/<slug>/` y enlaza ambas páginas con el selector de idioma.
Las tarjetas en inglés siguen requiriendo los campos traducidos del catálogo.

## 5. Alojamiento: Cloudflare Pages

Mismo patrón que el portafolio (portfolio.cassielrom.com): despliegue por
API con el token existente, dominio `trabajaia.com` (antes
`empleos.cassielrom.com`, que redirige 301). Cada despliegue es una versión
completa; volver atrás es redesplegar la versión anterior.

## 6. Git como memoria del proyecto

El repositorio es la memoria, no la conversación con ningún modelo.
Commits pequeños, mensajes en español con prefijo (`datos:`, `sitio:`,
`docs:`, `scripts:`, `fix:`). Cada cambio de datos o de estructura queda
registrado con fecha y motivo. Ver `docs/RUNBOOK.md`.

## 7. Ingesta diaria determinista

La revisión diaria de vacantes ya existe como cron. Su salida alimenta
`scripts/ingest.py`, que actualiza `data/roles.json` (agrega nuevos,
marca cerrados los que ya no aparecen). El build y el despliegue son
pasos del mismo pipeline. Ningún paso depende de la memoria de un modelo.

## 8. SEO en español desde el día uno

Meta en español, Open Graph, `lang="es-MX"`, JSON-LD `JobPosting` en los
roles con paga conocida, URLs limpias. El público busca en español: el
sitio habla español.

Las URLs generadas son limpias (`/`, `/empleos/`, `/plataformas/`,
`/plataformas/<id>`, `/categorias/<slug>`, `/guias/`,
`/guias/<slug>`), sin `.html`: Cloudflare
Pages redirige permanentemente (308) cualquier URL `.html` a su versión
limpia, así que enlazar con `.html` costaría una redirección en cada
clic y dejaría los canonicals y el sitemap apuntando a URLs que
redirigen. Los archivos en disco siguen siendo `.html`; Pages los sirve
en la ruta limpia. El sitemap lista solo las URLs limpias.

## 10. Diseño v2: home motivadora y dificultad visible (1 dic 2026)

La v2 imita la estructura de humanswanted.io sin copiar su contenido:
héroe con imagen y estadísticas calculadas, sección "Empieza sin
experiencia", 4 pasos, 6 roles destacados por paga, chips de categorías,
directorio de plataformas, FAQ y nota de monetización por referidos.
Cada rol muestra su paga como "hasta $X/hora" (tope del rango) y, solo
cuando se conocen las horas/semana, su potencial mensual aproximado
(tope × horas × 4,33, etiquetado "aprox."). La dificultad es parte del
contenido: a más dificultad, más paga, y los roles sencillos son la
puerta de entrada para quien no tiene experiencia.

## 11. Diseño v3: héroe compacto, filtros por botones y recomendador (1 dic 2026)

La v3 la generó ChatGPT con el modelo GPT-6.2 Astra en modo Work
(potencia "Extra High"); una primera pasada con el modelo por defecto
"Instant" se descartó sin desplegar. Cambios: héroe compacto (la imagen
se muestra con CSS a máx. 360px de ancho / 150px de alto en móvil, 190px
en escritorio; el archivo sigue siendo 2240×1120), CTA principal
"Empezar hoy" a `/empleos/?dificultad=sencilla`, pasos como línea de
tiempo con iconos SVG, FAQ en tarjetas, filtros de `/empleos/` como
botones que filtran al instante (sin desplegables, con URL params
`?dificultad=`, `?plataforma=`, `?tipo=`, `?paga=`, `?q=`), recomendador
"¿Qué rol te conviene?" (3 preguntas por botones; cuenta roles reales
desde el JSON embebido en la página y enlaza a `/empleos/` con filtros:
sin experiencia → solo sencilla; algo → sencilla+media; experto →
todas; la paga filtra por el tope del rango y los roles sin paga cuentan
como "cualquiera"), y sección de newsletter solo como interfaz (form
action="#" con TODO: backend Formspree o Worker — fase 2, junto con
login y lectura de CV). Todo sigue siendo cliente: el sitio funciona sin
JS (los filtros quedan ocultos hasta que main.js los revela).

Cache-busting (1 dic 2026): desde el despliegue 8865c63d, `main.css` y
`main.js` se enlazan con versión por hash de contenido
(`/main.css?v=<hash>`, `/main.js?v=<hash>`, primeros 8 hex del sha256 del
archivo, calculado por `build.py`). Sin esto, la v3 se vio rota en un
navegador que servía el CSS/JS de la v2 desde su caché (el dominio cachea
assets 4 h); con URLs versionadas cada despliegue usa archivos nuevos.

## 12. Blog (`/guias/`): posts en Markdown (dic 2026)

Los posts viven en `data/posts/<slug>.md` con frontmatter (título, slug,
descripción, fecha, autor, plataforma o `null`, tags) y cuerpo en
Markdown. El build los convierte a HTML, genera `/guias/` (índice),
`/guias/<slug>` (cada post, con JSON-LD `BlogPosting`) y los suma al
sitemap. Reglas:

- **Calidad antes que cantidad:** cadencia objetivo 3 posts por semana
  (se puede subir a 4 cuando el flujo esté aceitado); si una semana no
  da para 3 posts buenos, se publican 2, no 4 mediocres.
- **Nada se publica sin la aprobación de Cassiel al texto exacto.**
- **Cifras verificadas:** las pagas y los datos de plataforma salen de
  `data/platforms.json` y `data/roles.json`; lo no verificado se marca
  o se omite, nunca se inventa.
- **Candado en el build:** un post con `<!-- REVISAR: -->` hace fallar
  el build — no se publica contenido con preguntas abiertas.
- **Borradores:** un post con `draft: true` en el frontmatter se
  excluye del build sin validarse. Sirve para escribir la siguiente
  tanda sin bloquear los despliegues; al quitarle el `draft` se valida
  y se publica como cualquier post.
- **Imágenes (dic 2026):** cada post lleva una foto de portada de
  Pexels (licencia libre, sin atribución obligatoria; el crédito se
  muestra igual en el pie de foto). Las fotos viven en
  `src/assets/blog/`, se copian a `/blog/` en el build y se usan como
  figura del post, miniatura de la tarjeta y `og:image` (con dimensiones
  reales leídas del JPEG). Fuentes registradas en
  `src/assets/blog/FUENTES.md`. Regla: descargar, mirar la imagen
  antes de usarla y nunca enlazarla desde el origen.
- **Dependencia justificada:** el paquete `markdown` (con la extensión
  de tablas) es la única dependencia no-stdlib del generador; escribir
  un renderizador propio rompería las tablas de comparativa de paga.
  Ver `docs/RUNBOOK.md` para instalarlo.

## 9. Links de referido: configuración, no magia

No existe una API de códigos de referido. Cada plataforma da su link al
titular de la cuenta. El sitio lee `referral_url` de `platforms.json` y
usa el link normal si está vacío. Agregar un referido es editar un campo.
Un rol puede tener además su propio `referral_url` en `roles.json`: el
botón "Aplicar" de su tarjeta usa primero el del rol, luego el de la
plataforma, luego la `url` original del rol (la vacante específica) y
por último el `apply_url` de la plataforma. La URL original va antes
que el apply genérico: sin referido, el lector llega a la vacante
exacta en vez de a un tablero general.

## Decisiones tomadas

- **Marca (1 dic 2026): TrabajaIA, dominio trabajaia.com.** Cassiel eligió
  el nombre y el dominio; el dominio estaba libre (verificado por RDAP +
  who.is el 1 dic 2026 y re-verificado sin registro ese mismo día).
  **Registrado 1 dic 2026 por Cassiel en Cloudflare Registrar: $11.17
  USD/año, vigencia al 1 dic 2027, renovación automática; registrador
  Cloudflare, Inc., nameservers de Cloudflare; orderId
  6ec83d7e-a522-4a0b-92d5-49c49259a852.** Migración 1 dic 2026:
  `data/site.json` con `domain: trabajaia.com` y `site_name: TrabajaIA`
  (despliegue `aefa7cdb`); el dominio viejo `empleos.cassielrom.com`
  redirige 301 al nuevo con una **Redirect Rule de zona** (Rules →
  Redirect Rules en la zona cassielrom.com: `http.host eq
  "empleos.cassielrom.com"` → `concat("https://trabajaia.com",
  http.request.uri.path)`, 301, preserve query string).
  **Lección: el archivo `_redirects` de Pages NO sirve para redirigir
  entre dominios** — la fuente se compara solo contra el path y una regla
  con protocolo/host se ignora en silencio (verificado 1 dic 2026: el
  dominio viejo servía 200 con el `_redirects` desplegado). Tampoco sirve
  `/* https://trabajaia.com/:splat` porque el mismo proyecto sirve ambos
  dominios y se redirigiría a sí mismo. La redirección entre dominios va
  en la Redirect Rule de zona, no en el repo.

## Decisiones pendientes

- Alertas por correo / WhatsApp: fuera del MVP.
- Inglés: fuera del MVP; el público es LATAM hispanohablante.
