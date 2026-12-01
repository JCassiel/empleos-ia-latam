# Esquema de datos — Empleos IA LATAM

Todos los archivos de `data/` son JSON con codificación UTF-8. Los campos
marcados **requerido** no pueden faltar ni ir vacíos. Lo no verificado se
marca explícitamente, nunca se inventa.

## `data/site.json` — configuración del sitio

```json
{
  "site_name": "Empleos IA LATAM",
  "tagline": "Trabajos de entrenamiento de IA para Latinoamérica",
  "h1": "Trabajos de entrenamiento de IA para Latinoamérica",
  "subtitle": "Roles remotos de entrenamiento y evaluación de IA, verificados como elegibles desde México y Latinoamérica, con paga transparente.",
  "domain": "empleos.cassielrom.com",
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
| `pay_range` | string | sí | Rango verificado, p. ej. `"$15–45/hora"`. Si varía mucho, `"$10–150/hora (según rol)"` |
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
  "difficulty": "directo",
  "summary": "Evaluar contenido generado por IA en español, detectar desviaciones y alucinaciones, dar feedback estructurado.",
  "first_seen": "2026-12-01",
  "source": "Revisión diaria de vacantes 2026-12-01",
  "status": "open"
}
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `id` | string | sí | Único, `slug` con la plataforma al final |
| `title` | string | sí | Título tal como lo publica la plataforma |
| `platform` | string | sí | Nombre público de la plataforma |
| `platform_id` | string | sí | Debe existir en `platforms.json` |
| `pay` | string o null | sí | P. ej. `"$35/hora"`, `"$30–60/hora"`. `null` si no está publicada |
| `pay_note` | string | no | Aclaración cuando `pay` es `null` (referencia de otros roles) |
| `url` | string | sí | Link verificado a la publicación original o al agregador que la lista |
| `location` | string | sí | Casi siempre `"Remoto"` |
| `mexico_eligible` | boolean | sí | Solo se publican roles con `true` |
| `published` | string (AAAA-MM-DD) o null | no | Fecha de publicación, si se conoce |
| `closes` | string (AAAA-MM-DD) o null | no | Fecha de cierre, si se conoce |
| `type` | string | sí | Categoría corta: evaluación, rúbricas, finanzas, etc. |
| `difficulty` | string | sí | `"sencilla"`, `"media"` o `"alta"`. Sencilla: sin experiencia previa, tareas simples (p. ej. calificar o anotar). Media: requiere experiencia o formación en el área, o una entrevista/prueba. Alta: listón alto, experiencia profesional profunda o tareas diseñadas para que los modelos fallen. A más dificultad, más paga. |
| `hours_per_week` | número o null | no | Horas por semana si la publicación las indica (p. ej. 40, 20, 10). Solo con este dato se muestra el potencial mensual estimado. |
| `summary` | string | sí | Una o dos líneas: qué se hace en el rol |
| `first_seen` | string (AAAA-MM-DD) | sí | Cuándo se verificó por primera vez |
| `source` | string | sí | De dónde salió (p. ej. `"Revisión diaria 2026-12-01"`) |
| `status` | string | sí | `"open"`; al cerrar se cambia a `"closed"` (el build no muestra cerrados) |

## Reglas generales

- Fechas en formato `AAAA-MM-DD`. Sin horas.
- URLs completas, con `https://`, copiadas de la fuente. Sin acortadores.
- La paga se escribe tal como la publica la fuente. Si es por tarea
  (`$54/tarea`), se escribe así, no se convierte a por hora.
- Un rol con `mexico_eligible: false` no entra en `roles.json`.
