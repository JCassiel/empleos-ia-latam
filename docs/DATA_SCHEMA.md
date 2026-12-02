# Esquema de datos — Empleos IA LATAM

Todos los archivos de `data/` son JSON con codificación UTF-8. Los campos
marcados **requerido** no pueden faltar ni ir vacíos. Lo no verificado se
marca explícitamente, nunca se inventa.

## `data/site.json` — configuración del sitio

```json
{
  "site_name": "TrabajaIA",
  "tagline": "Trabajos de entrenamiento de IA para Latinoamérica",
  "h1": "Trabajos de entrenamiento de IA para Latinoamérica",
  "subtitle": "Roles remotos de entrenamiento y evaluación de IA, verificados como elegibles desde México y Latinoamérica, con paga transparente.",
  "domain": "trabajaia.com",
  "language": "es-MX",
  "contact_email": "cassiel.rom@gmail.com",
  "updated_note": "Revisado a diario. La paga y la elegibilidad se verifican contra la publicación original."
}
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `site_name` | string | sí | Nombre corto, aparece en la cabecera y el título |
| `tagline` | string | sí | Frase corta bajo el nombre |
| `h1` | string | sí | **Aquí se cambia el H1 de la página principal** |
| `subtitle` | string | sí | Párrafo bajo el H1 |
| `domain` | string | sí | Dominio público, sin `https://` |
| `language` | string | sí | `es-MX` |
| `contact_email` | string | no | Contacto público del sitio |
| `updated_note` | string | no | Nota de frescura que se muestra en la página |

## `data/platforms.json` — plataformas

Array de objetos. Un objeto por plataforma.

```json
{
  "id": "mercor",
  "name": "Mercor",
  "website": "https://mercor.com",
  "apply_url": "https://work.mercor.com/jobs",
  "referral_url": null,
  "pay_range": "$40–150/hora",
  "mexico_eligible": true,
  "focus": "Evaluación generalista, lingüística y rúbricas",
  "notes": "Bolsa grande y activa; las postulaciones son por rol, con entrevista o prueba según el puesto.",
  "status": "active"
}
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `id` | string | sí | Identificador único, minúsculas, sin espacios |
| `name` | string | sí | Nombre público de la plataforma |
| `website` | string | sí | URL oficial, verificada |
| `apply_url` | string | sí | Dónde se postula (bolsa o registro). Si es igual al website, se repite |
| `referral_url` | string o null | sí | **Link de referido de Cassiel; `null` hasta tenerlo**. Nunca inventar |
| `pay_range` | string | sí | Rango **típico publicado por la plataforma** (no el mínimo/máximo de los roles del sitio). P. ej. `"$15–45/hora"`. Si varía mucho, `"$10–150/hora (según rol)"`. Los roles de `roles.json` son solo el subconjunto verificado y elegible desde México, así que su tope puede ser menor que el de la plataforma: p. ej. Mercor publica hasta $150/hora (roles de especialista) mientras los 7 roles del sitio llegan a $120/hora — verificado 1 dic 2026, no es un error. |
| `mexico_eligible` | true / false / "unverified" | sí | Elegibilidad desde México. `"unverified"` si no se ha confirmado |
| `focus` | string | sí | Qué tipo de roles ofrece, en una línea |
| `notes` | string | no | Advertencias reales: exámenes de un intento, verificación de identidad, etc. |
| `status` | string | sí | `active` o `paused` (pausada: no se muestra) |

## `data/roles.json` — roles vigentes

Array de objetos. Un objeto por rol abierto y verificado.

```json
{
  "id": "spanish-language-evaluator-rise-data-labs",
  "title": "Spanish Language Evaluator",
  "platform": "Rise Data Labs",
  "platform_id": "rise-data-labs",
  "pay": null,
  "pay_note": "No publicada. Otros roles de español de la plataforma: $15–45/hora.",
  "url": "https://humanswanted.io/jobs/spanish-language-evaluator-at-rise-data-labs-3189a0d98472",
  "location": "Remoto",
  "mexico_eligible": true,
  "published": "2026-11-30",
  "closes": "2027-01-29",
  "type": "Evaluación en español",
  "difficulty": "sencilla",
  "hours_per_week": null,
  "summary": "Evaluar contenido generado por IA en español, detectar desviaciones y alucinaciones, dar feedback estructurado.",
  "first_seen": "2026-12-01",
  "last_verified": "2026-12-01",
  "closed_on": null,
  "closed_reason": null,
  "source": "Revisión diaria de vacantes 2026-12-01",
  "status": "open"
}
```

### Frescura (P2-6)

- `last_verified` (AAAA-MM-DD, requerido): última fecha en la que se
  confirmó que el rol sigue abierto. El sitio muestra "Verificado hace
  X días" en la tarjeta y en la página del rol, calculado en el build
  contra la fecha del día. Un rol nuevo nace con
  `last_verified = first_seen`. La re-verificación la hace el flujo de
  P2-2 (lectura semiautomatizada + verificación humana); la revisión
  diaria no re-verifica los roles viejos, así que su `last_verified` no
  se toca en el sync.
- **Cierre de roles: un rol NUNCA se cierra solo porque no apareció en
  una revisión.** Solo se cierra con evidencia verificada: el tablero
  lo dice o la página del rol da 404. El cierre se registra con
  `status: "closed"` + `closed_reason` (obligatorio, con la evidencia)
  y `closed_on` (fecha del cierre; si no se da, la fecha de la ingesta).
  `scripts/ingest.py` rechaza un cierre sin motivo y nunca cierra por
  ausencia. Al reabrirse un rol se limpian `closed_on` y
  `closed_reason`. El build no muestra roles cerrados (ni tarjeta, ni
  página de detalle, ni sitemap); los datos se conservan como historial.
- Un rol sin re-verificar en más de 30 días sigue listado, pero su
  página de detalle advierte que conviene confirmar que sigue abierto
  antes de aplicar.

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `id` | string | sí | Único, `slug` con la plataforma al final |
| `title` | string | sí | Título tal como lo publica la plataforma |
| `platform` | string | sí | Nombre público de la plataforma |
| `platform_id` | string | sí | Debe existir en `platforms.json` |
| `pay` | string o null | sí | P. ej. `"$35/hora"`, `"$30–60/hora"`. `null` si no está publicada |
| `pay_note` | string | no | Aclaración cuando `pay` es `null` (referencia de otros roles) |
| `url` | string | sí | Link verificado a la publicación original o al agregador que la lista |
| `referral_url` | string o null | no | **Link de referido propio del rol; `null` si no lo hay**. El botón "Aplicar" de la tarjeta usa, en este orden: `referral_url` del rol → `referral_url` de la plataforma → `url` original del rol (la vacante específica) → `apply_url` de la plataforma. Nunca inventar |
| `location` | string | sí | Casi siempre `"Remoto"` |
| `mexico_eligible` | boolean | sí | Solo se publican roles con `true` |
| `published` | string (AAAA-MM-DD) o null | no | Fecha de publicación, si se conoce |
| `closes` | string (AAAA-MM-DD) o null | no | Fecha de cierre, si se conoce |
| `type` | string | sí | Categoría corta: evaluación, rúbricas, finanzas, etc. |
| `difficulty` | string | sí | `"sencilla"`, `"media"` o `"alta"`. Sencilla: sin experiencia previa, tareas simples (p. ej. calificar o anotar). Media: requiere experiencia o formación en el área, o una entrevista/prueba. Alta: listón alto, experiencia profesional profunda o tareas diseñadas para que los modelos fallen. A más dificultad, más paga. |
| `hours_per_week` | número o null | no | Horas por semana si la publicación las indica (p. ej. 40, 20, 10). Solo con este dato se muestra el potencial mensual estimado. |
| `summary` | string | sí | Una o dos líneas: qué se hace en el rol |
| `first_seen` | string (AAAA-MM-DD) | sí | Cuándo se verificó por primera vez |
| `last_verified` | string (AAAA-MM-DD) | sí | Última fecha en la que se confirmó que el rol sigue abierto (P2-6). Un rol nuevo nace con `last_verified = first_seen` |
| `closed_on` | string (AAAA-MM-DD) o null | no | Fecha en la que se verificó el cierre (solo roles cerrados) |
| `closed_reason` | string o null | no | Evidencia del cierre, obligatoria si `status` es `"closed"` (P2-6) |
| `source` | string | sí | De dónde salió (p. ej. `"Revisión diaria 2026-12-01"`) |
| `status` | string | sí | `"open"`; al cerrar se cambia a `"closed"` (el build no muestra cerrados). Nunca se cierra por ausencia en una revisión (P2-6) |

## `data/rates.json` — tasas de cambio diarias

Objeto JSON con las tasas de cambio respecto al dólar estadounidense
(USD), usadas en el cliente (`main.js`) para mostrar el equivalente en
moneda local junto a las cifras en USD. Se actualiza una vez al día desde
`scripts/sync_vacancies.py` usando la API pública sin llave
https://open.er-api.com/v6/latest/USD.

```json
{
  "base": "USD",
  "date": "2026-12-01",
  "source": "ExchangeRate-API (open.er-api.com)",
  "rates": {
    "MXN": 19.66,
    "BRL": 6.02,
    "COP": 4420.0,
    "ARS": 1012.5,
    "CLP": 977.0,
    "PEN": 3.76,
    "EUR": 0.95,
    "INR": 84.55
  }
}
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `base` | string | sí | Siempre `"USD"` |
| `date` | string (AAAA-MM-DD) | sí | Fecha real de publicación de las tasas (nunca se inventa si falla la descarga) |
| `source` | string | sí | Nombre de la API o fuente de las tasas |
| `rates` | objeto | sí | Mapa código ISO-4217 (3 letras mayúsculas) → número positivo. Monedas obligatorias: MXN, BRL, COP, ARS, CLP, PEN, EUR, INR. |

## `data/glossary.json` — glosario de términos (`/glosario/`)

Array de objetos. Un objeto por término. Contenido editorial redactado
en palabras propias, en español neutro y llano: definiciones de 1–3
frases (si un término necesita más, merece una guía en `/guias/`, no una
entrada de glosario). Nada de cifras de paga inventadas: la paga que
aparece en un ejemplo sale de `data/roles.json`.

```json
{
  "id": "rlhf",
  "term": "RLHF",
  "term_es": "Aprendizaje por refuerzo con retroalimentación humana",
  "definition": "Método para mejorar un modelo de IA con opiniones de personas: varios evaluadores ordenan o corrigen respuestas del modelo y esas preferencias se usan para entrenarlo.",
  "example": "En el rol Generalist for Queries Testing Vision (Mercor, hasta $35 USD/hora), evalúas respuestas del modelo: ese juicio humano es la materia prima del RLHF.",
  "related_roles": ["generalist-for-queries-testing-vision-mercor"],
  "related_posts": ["que-es-el-entrenamiento-de-ia-y-cuanto-se-gana"]
}
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `id` | string (slug) | sí | Identificador único, minúsculas, sin espacios; es el ancla `/glosario/#<id>` |
| `term` | string | sí | Término como aparece en las vacantes (normalmente en inglés) |
| `term_es` | string o null | sí | Equivalente en español si lo hay; `null` si no hay uno establecido |
| `definition` | string | sí | 1–3 frases, lenguaje llano, redactada en palabras propias (no copiada) |
| `example` | string | sí | Ejemplo con un rol real del sitio; la paga, si se cita, es la de `roles.json` |
| `related_roles` | lista de slugs | sí | Roles abiertos de `roles.json` donde aparece el término; puede ser vacía |
| `related_posts` | lista de slugs | sí | Guías **publicadas** de `/guias/` relacionadas; puede ser vacía (un borrador no vale) |

Reglas: cada término tiene al menos un rol abierto o una guía publicada
relacionada (si no aparece en ningún rol ni guía, no entra al glosario).
El build ordena los términos alfabéticamente, genera `/glosario/`,
lo añade al sitemap y valida los enlaces (un rol cerrado o una guía en
borrador hacen fallar el build).

## Reglas generales

- Fechas en formato `AAAA-MM-DD`. Sin horas.
- URLs completas, con `https://`, copiadas de la fuente. Sin acortadores.
- La paga se escribe tal como la publica la fuente. Si es por tarea
  (`$54/tarea`), se escribe así, no se convierte a por hora.
- La paga por hora debe seguir un formato parseable por
  `parse_pay_range()` (`$35/hora`, `$85–110/hora`, `Hasta $40 USD/hora`):
  el build falla si una paga con `/hora` no se puede parsear. La
  calculadora (`/calculadora/`) deriva de ahí el rango (mín–máx) y el
  mensual estimado (tope × horas × 4,33); los roles sin paga y la paga
  por tarea quedan fuera de las cifras, nunca se les inventa una.
- Un rol con `mexico_eligible: false` no entra en `roles.json`.

## Validación automática

Además de los validadores propios de `build.py`, los datos se validan
contra esquemas JSON Schema en `data/schemas/` (`roles.schema.json`,
`platforms.schema.json`): campos requeridos, enums, URLs https, fechas
AAAA-MM-DD y `additionalProperties: false`. El build (`--check`) los
aplica; si el paquete `jsonschema` no está instalado, se omite esa capa
con una advertencia. Los tests en `tests/test_build.py` cubren ambos.

## `data/posts/*.md` — posts del blog (`/guias/`)

Cada post es un archivo Markdown con frontmatter YAML mínimo y cuerpo
en Markdown. El nombre del archivo debe coincidir con el slug.

```yaml
---
title: "Cómo postular a Mercor desde México: guía con lo que yo hice"
slug: "como-postular-a-mercor-desde-mexico"
description: "Guía práctica para postular a Mercor desde México: cuánto paga, requisitos, pasos para aplicar y qué esperar después."
date: 2026-12-02
author: Cassiel
platform: mercor
tags: ["mercor", "guía", "postular"]
image: "como-postular-a-mercor-desde-mexico.jpg"
image_alt: "Hombre con audífonos trabajando en su laptop desde casa"
image_credit: "SHVETS production / Pexels"
---
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `title` | string | sí | Título del post (se renderiza como H1) |
| `slug` | string | sí | Solo minúsculas, números y guiones; debe coincidir con el nombre del archivo |
| `description` | string | sí | Meta description + texto de la tarjeta en `/guias/` |
| `date` | string (AAAA-MM-DD) | sí | Fecha de publicación |
| `author` | string | sí | Autor (Cassiel) |
| `platform` | string o `null` | sí | Id de `platforms.json` o `null` si es general |
| `tags` | lista de strings | no | Etiquetas que se muestran en la tarjeta |
| `image` | string | no | Solo el nombre del archivo en `src/assets/blog/`; el build exige que exista |
| `image_alt` | string | sí, si hay `image` | Texto alternativo (accesibilidad + SEO); obligatorio con imagen |
| `image_credit` | string | no | Fotógrafo y fuente; se muestra como pie de foto |
| `draft` | texto `true` | no | Si vale `true`, el post es borrador: se excluye del build sin validar |

Reglas:

- **Imágenes:** solo fotos de licencia libre (Pexels; ver
  `src/assets/blog/FUENTES.md` con la fuente de cada foto). Se
  descargan al repo, nunca se enlazan desde el sitio de origen. Antes
  de usar una imagen hay que mirarla (contenido acorde al post, sin
  texto, logos ni marcas de agua). JPEG ≤1260 px de ancho, sin EXIF.
  La imagen se muestra como figura destacada en el post, como miniatura
  en la tarjeta de `/guias/` y como `og:image` de su página (con sus
  dimensiones reales, leídas del JPEG por el build).

- El cuerpo no lleva H1 propio (el título del frontmatter ya lo es);
  las secciones usan `##` y `###`.
- Las tablas se escriben en Markdown estándar (el build usa la
  extensión de tablas del paquete `markdown`).
- Las cifras de paga y los datos de plataforma salen de
  `data/platforms.json` y `data/roles.json`; lo no verificado se marca
  o se omite, nunca se inventa.
- Un post con `<!-- REVISAR: -->` en el cuerpo hace fallar el build:
  hay que resolver los puntos antes de publicar.
- El build valida frontmatter, slug, fecha, plataforma y cuerpo, y
  genera `/guias/`, `/guias/<slug>` y las entradas del sitemap, con
  JSON-LD `BlogPosting` en cada post.
