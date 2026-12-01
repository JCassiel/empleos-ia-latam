# Brief para Gemini (modelo Neon) — Generación del código de Empleos IA LATAM

Eres un desarrollador senior con 20 años de experiencia construyendo
productos web mantenibles. Tu trabajo es generar el código completo del
sitio descrito abajo, siguiendo los archivos adjuntos al pie de la letra.
No improvises datos, links ni textos: todo el contenido real está en
`data/`. Lee primero `README.md`, `docs/ARCHITECTURE.md`,
`docs/DATA_SCHEMA.md` y `docs/RUNBOOK.md`, y luego los tres archivos de
`data/`.

## Producto

Agregador en español de trabajos de entrenamiento y evaluación de IA para
Latinoamérica. Público: gente hispanohablante en México/LATAM que quiere
entrar a trabajar entrenando IA. El sitio muestra roles remotos verificados
como elegibles desde México, con paga transparente, y un directorio de
plataformas. Dominio: empleos.cassielrom.com. Todo el texto visible en
español (es-MX).

## Entregables (archivos exactos, rutas relativas al repo)

Genera TODOS estos archivos, completos, sin abreviar:

1. `scripts/build.py` — generador del sitio (Python 3.11, SOLO biblioteca
   estándar, sin dependencias externas).
2. `scripts/ingest.py` — convierte roles nuevos (mismo esquema de
   `data/roles.json`) en actualizaciones de `data/roles.json`: agrega
   nuevos por `id`, marca `closed` los que ya no vengan en la entrada.
   CLI simple, con `--help`. No necesita conectarse a internet en el MVP.
3. `src/templates/base.html` — plantilla base: doctype, `lang="es-MX"`,
   head con SEO (title, description, Open Graph, canonical con el dominio
   de `data/site.json`), CSS y JS referenciados, header, footer, y un
   bloque de contenido.
4. `src/templates/index.html` — página principal: usa `base.html`. H1 y
   subtítulo desde `data/site.json`. Sección de roles vigentes (tarjetas),
   sección de plataformas (tarjetas), nota de frescura
   (`updated_note`), y filtros en el cliente (por plataforma, por tipo y
   por paga: con/sin paga publicada).
5. `src/templates/partials/role_card.html` — tarjeta de un rol: título,
   plataforma, paga (o "Paga no publicada" + `pay_note` si existe),
   tipo, etiqueta de dificultad, resumen, fecha de publicación, botón
   "Aplicar" (link `url` del rol, abre en pestaña nueva, `rel="noopener"`).
6. `src/templates/partials/platform_card.html` — tarjeta de una
   plataforma: nombre, `pay_range`, `focus`, nota de elegibilidad México
   (visible: "Acepta México", "Elegibilidad sin confirmar" o no se
   muestra si es false), `notes` si existen, botón "Ver plataforma"
   (usa `referral_url` si no es null; si es null, usa `apply_url`).
7. `src/templates/partials/header.html` y `src/templates/partials/footer.html`
   — cabecera (nombre del sitio + navegación mínima: Roles, Plataformas)
   y pie (nota de frescura, contacto, aviso de que la paga y la
   elegibilidad se verifican contra la publicación original).
8. `src/styles/main.css` — un solo archivo CSS, sin frameworks. Diseño
   limpio y profesional, minimalista, azul marino y blanco (como un
   portafolio serio), responsive (móvil primero), tarjetas legibles,
   buen contraste, sin emojis en la interfaz.
9. `src/assets/favicon.svg` — favicon simple (letra o marca mínima,
   azul marino sobre blanco).
10. `src/templates/main.js` — JavaScript vanilla, sin dependencias, solo
    para los filtros de la página principal. Debe funcionar con el HTML
    generado y no romperse si JavaScript está desactivado (el contenido
    se ve igual sin filtros).

## Reglas del generador (`scripts/build.py`)

- Lee `data/site.json`, `data/platforms.json`, `data/roles.json`.
- Valida los datos según `docs/DATA_SCHEMA.md`: campos requeridos,
  `platform_id` de cada rol debe existir en plataformas, fechas en
  `AAAA-MM-DD`. Si algo falla, error claro y salida sin escribir nada
  (nunca dejar un `site/` a medias).
- Solo publica roles con `status == "open"` y plataformas con
  `status == "active"`. Ordena roles por `first_seen` descendente.
- Renderiza las plantillas sustituyendo variables (usa el motor de
  plantillas mínimo que implementes dentro del propio script; no
  agregues dependencias).
- Genera `site/index.html`, copia `main.css`, `main.js` y `favicon.svg`,
  y genera `site/sitemap.xml` y `site/robots.txt`.
- Agrega JSON-LD `JobPosting` en cada tarjeta de rol con paga conocida
  (title, hiringOrganization, jobLocationType TELECOMMUTE, baseSalary
  solo si la paga es un número por hora; si es rango o texto, omitir
  baseSalary, nunca inventar un número).
- CLI: `python3 scripts/build.py` genera; `--check` solo valida sin
  escribir; `--out DIR` permite cambiar la salida (default `site/`).
- El código debe ser legible, con funciones pequeñas y comentarios en
  español donde la decisión no sea obvia. Sin código muerto.

## Reglas de contenido (obligatorias)

- NUNCA inventes links, pagas, fechas, plataformas ni textos. Usa solo
  los datos de `data/`. Si un campo es null, muéstralo como "No
  publicada" o no lo muestres, según el diseño.
- Todo el texto visible en español. Nada de lorem ipsum ni texto de
  relleno.
- Sin recursos externos: nada de Google Fonts, CDNs ni scripts de
  terceros. El sitio debe funcionar 100% autocontenido.
- Sin emojis en la interfaz. Sin rastreadores ni analytics en el MVP.

## Formato de entrega

Devuelve CADA archivo en su propio bloque de código con cerco, con la
ruta exacta del repo como primera línea del bloque, así:

```html
<!-- src/templates/base.html -->
...contenido completo...
```

```python
# scripts/build.py
...contenido completo...
```

No abrevies con "..." ni con comentarios del tipo `# resto del archivo`.
El código debe estar completo y listo para guardarse tal cual. Si un
archivo es muy largo, divídelo en varios bloques con la misma ruta
indicada en cada uno, en orden.

Al final, en texto normal y en español, resume en 10 líneas máximo: qué
generaste, qué decisiones tomaste donde el brief dejaba margen, y qué
debería revisar un humano antes de desplegar. No despliegues nada, no
crees cuentas, no toques credenciales.
