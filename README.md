# Empleos IA LATAM

Agregador de trabajos de entrenamiento y evaluación de IA para Latinoamérica:
roles remotos, verificados como elegibles desde México y Latinoamérica, con
paga transparente. En español, para gente que quiere entrar a este mundo sin
adivinar qué plataforma acepta su país ni cuánto paga.

**Sitio en vivo:** https://trabajaia.com (antes en
empleos.cassielrom.com, que redirige 301 al dominio nuevo).

## Cómo funciona

Los datos viven en JSON, el sitio se genera a partir de ellos y se publica
como archivos estáticos. Nada de base de datos ni backend para el MVP.

```
datos (data/*.json) → scripts/build.py → site/ (HTML estático) → Cloudflare Pages
```

La revisión diaria de vacantes (la misma que ya corre cada mañana) alimenta
`data/roles.json`; el build regenera el sitio y lo despliega.

## Estructura

```
empleos-ia-latam/
├── README.md                  Este archivo
├── docs/
│   ├── ARCHITECTURE.md        Decisiones de arquitectura y por qué
│   ├── DATA_SCHEMA.md         Formato exacto de cada archivo de datos
│   ├── RUNBOOK.md             Operación diaria: actualizar, construir, desplegar
│   ├── EQUIPO.md              Roles del equipo y flujo de trabajo
│   ├── PLAN_PROYECCION_3_6_MESES.md  Plan dic 2026 – may 2027, semana a semana
│   ├── AUDITORIA.md           Hallazgos, fixes y revisiones, con fecha
│   ├── PORTAFOLIO_DATA_ENGINEER.md  El proyecto como portafolio de Data Engineer
│   ├── VISION_FUTURA.md       Cuentas, feed, newsletter, personalización
│   ├── REFERIDOS.md           Investigación de programas de referidos
│   ├── POSICIONAMIENTO_MARCA_PERSONAL.md  H1, historia y post de lanzamiento
│   ├── PLAN_CRECIMIENTO.md    Canales, comunidad y marca
│   └── BRIEF_*.md             Briefs para Gemini / ChatGPT
├── data/
│   ├── site.json              Nombre, H1, subtítulo, dominio
│   ├── platforms.json         Plataformas: paga, elegibilidad, links
│   ├── roles.json             Roles vigentes, verificados en la revisión diaria
│   ├── rates.json             Tasas de cambio USD (actualizadas a diario)
│   └── schemas/               Esquemas JSON Schema de roles y plataformas
├── src/
│   ├── templates/             Plantillas HTML (base, inicio, tarjetas, parciales)
│   ├── styles/main.css        Estilos (un solo archivo, sin framework)
│   └── assets/                Imágenes y favicon
├── scripts/
│   ├── build.py               Genera el sitio estático desde data/
│   ├── ingest.py              Convierte la salida de la revisión diaria a roles.json
│   └── sync_vacancies.py      Sync diario: decide qué se publica, tasas, deploy
├── tests/                     Suite pytest (build, ingest, sync)
└── site/                      Salida generada (no se edita a mano, no va a git)
```

## Cómo cambiar las cosas comunes

| Quiero cambiar… | Archivo | Después ejecuta |
|---|---|---|
| El H1 o el subtítulo | `data/site.json` | `python3 scripts/build.py` y despliega |
| El texto de una sección | `src/templates/partials/*.html` | igual |
| Los colores / estilos | `src/styles/main.css` | igual |
| Agregar una plataforma | `data/platforms.json` | igual |
| Agregar o quitar un rol | `data/roles.json` | igual |
| Un link de referido | `data/platforms.json` → campo `referral_url` | igual |

Regla de oro: **los datos nunca van dentro del HTML**. Si un dato está
duplicado en dos lugares, está mal: vive en `data/` y las plantillas lo leen.

## Links de referido

Cada plataforma tiene un campo `referral_url` en `data/platforms.json`.
Mientras esté en `null`, el botón de aplicar usa el link normal de la
plataforma. Cuando Cassiel tenga su link de referido de esa plataforma, se
pega ahí y el sitio lo usa automáticamente. Los links de referido son por
cuenta: no se pueden generar automáticamente, se configuran una vez por
plataforma. **Nunca inventar un link de referido.**

## Reglas de datos

- Nunca inventar links, pagas ni fechas: solo lo verificado en la publicación
  original o en la revisión diaria. Lo no verificado se marca como tal.
- Un rol se publica solo si es remoto y elegible desde México/LATAM.
- Piso de paga: $10 USD/hora; roles sencillos (sin experiencia, tareas simples) desde $6 USD/hora, con dificultad marcada.
- Cada rol lleva `first_seen` (cuándo se verificó por primera vez) y `status`.

## Despliegue

Ver `docs/RUNBOOK.md`. Resumen: `python3 scripts/build.py` y desplegar
`site/` a Cloudflare Pages (proyecto por crear: `empleos-ia-latam`,
dominio `empleos.cassielrom.com`).

## Estado

MVP en construcción. Generación del código pesado: Gemini (modelo Neon).
Orquestación, revisión, verificación y despliegue: Manolo.
