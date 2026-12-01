# TrabajaIA como portafolio de Data Engineer

> **Propósito:** que Cassiel pueda presentar TrabajaIA como proyecto propio
> en entrevistas de Data Engineer, explicando con honestidad qué hizo, por
> qué lo hizo así y cómo lo haría mejor un ingeniero de datos senior.
> **Regla de oro:** nada de lo que se dice aquí exagera. La IA (Gemini,
> ChatGPT) generó código; Cassiel definió la arquitectura, las reglas de
> negocio, aprobó cada cambio, verificó en vivo y desplegó. Su papel real es
> **orquestador y supervisor del sistema**, y eso es exactamente lo que un
> data engineer hace con sus pipelines: diseñar, validar, monitorear.

## 1. Qué es TrabajaIA, en términos de datos

TrabajaIA es un **pipeline de datos real, en producción, con usuarios
reales**, no un ejercicio. Flujo completo:

```
Fuentes → Ingesta → Transformación → Validación → Publicación → Monitoreo
```

### Fuentes (extract)
- **Vacantes de entrenamiento de IA**: investigación diaria (cron 09:07)
  en Mercor, micro1, DataAnnotation, Alignerr, TELUS, Mindrift, Outlier,
  Handshake, Turing y más. Cada rol nuevo se registra con link, paga y
  condiciones.
- **Tipos de cambio**: ExchangeRate-API (open.er-api.com), consultada a
  diario para convertir USD a la moneda local de cada visitante.
- **GitHub** como fuente de verdad versionada del código y los datos.

### Ingesta
- `scripts/ingest.py`: añade roles nuevos (`--add-only`, idempotente:
  nunca borra ni cierra roles viejos solo porque no aparecieron hoy).
- `scripts/sync_vacancies.py`: corre al final del cron diario; lee
  `seen_vacancies.json` (el **watermark/estado** del pipeline: qué roles ya
  se vieron), decide qué se publica y qué se salta, actualiza `rates.json`,
  reconstruye, despliega y escribe un log del día
  (`sync-log-AAAA-MM-DD.md`).
- **Reglas de calidad en la ingesta (HARD_SKIP)**: nunca se publican roles
  no elegibles para México, solo para EE. UU./España, con requisitos
  imposibles (máster, CFA, JD, MD, MBA), rechazados o declinados por
  Cassiel. Piso de paga: $10/hora (o $6/hora si la dificultad es
  "sencilla"). Paga no horaria → se guarda como nota, no se inventa cifra.

### Transformación
- `scripts/build.py`: generador estático (Python 3.11, solo stdlib).
  - Parsea la paga (`"$85–110/hora"` → min/máx numéricos).
  - Calcula el **potencial mensual** = tope de paga × horas/semana × 4.33,
    solo cuando las horas son conocidas.
  - Clasifica dificultad (sencilla / media / alta).
  - Genera JSON-LD `JobPosting` (solo roles con paga; `baseSalary` solo con
    valor único) y JSON-LD `FAQPage` en la home con las mismas 5 preguntas
    visibles (la respuesta de paga es dinámica, igual que en la plantilla;
    1 dic 2026, 3 tests).
  - Inyecta las tasas del día para la conversión a moneda local en el
    navegador (detección por zona horaria + idioma, sin backend ni IP).

### Almacenamiento (capas, estilo bronze / silver / gold)
- **Bronze (crudo):** notas de investigación, `seen_vacancies.json`
  (73 roles vistos), respuestas crudas de la API de tipos de cambio.
- **Silver (curado):** `data/roles.json`, `data/platforms.json`,
  `data/rates.json` — esquemas documentados en `docs/DATA_SCHEMA.md`.
- **Gold (servido):** 43 páginas HTML generadas (14 roles, 24 plataformas,
  8 guías publicadas) + sitemap + JSON-LD, servidas por Cloudflare Pages
  con CDN.

### Orquestación y CI/CD
- **Crons**: sync diario 09:07, monitoreo del sitio 09:30 y 19:00,
  auditoría semanal los lunes 09:30.
- **Control de versiones**: un commit por cambio (mensaje en español, con
  prefijo), push inmediato a GitHub, cada despliegue con id en Cloudflare
  Pages, rollback reactivando el despliegue anterior. Ver
  `docs/RUNBOOK.md` ("Control de versiones").
- **Validación antes de escribir**: `build.py --check` valida datos y
  tasas; si falla, `site/` queda intacto y el sync revierte `data/`.

### Observabilidad
- Log diario del sync (roles revisados, nuevos, tasas, despliegue).
- `docs/AUDITORIA.md`: hallazgos de las revisiones visuales y auditorías.
- Monitoreo dos veces al día: el sitio está vivo, el sync corrió, y solo
  se avisa a Cassiel cuando hay un hallazgo real.
- Search Console (1 dic 2026): dominio trabajaia.com verificado, sitemap
  enviado, indexación manual pedida para home, /empleos/, /plataformas/
  y /guias/ (ninguna estaba indexada aún) y cambio de dirección
  configurado desde empleos.cassielrom.com (propiedad vieja verificada
  por DNS; el registro TXT debe quedarse).
- Lecciones reales documentadas (caché de 4 h que hizo ver el sitio
  "roto", specs copiadas en un listing falso, `$` sin moneda que se leía
  como pesos): un ingeniero documenta sus incidentes, no los esconde.

## 2. Cómo presentarlo en una entrevista (2 minutos)

> "Construí TrabajaIA, un agregador de vacantes remotas de entrenamiento
> de IA para Latinoamérica, en trabajaia.com. Es un pipeline de datos en
> producción: cada mañana ingesta vacantes nuevas de 9 plataformas,
> valida elegibilidad y paga, las cura en JSON versionado en GitHub y
> publica un sitio estático en Cloudflare Pages. También ingesta tipos de
> cambio diarios para mostrar cada paga en la moneda local del visitante.
> Usé IA (Gemini y ChatGPT) para generar código, pero yo definí la
> arquitectura, las reglas de calidad y cada despliegue: actué como
> supervisor del sistema, verificando cada cambio en vivo antes de
> publicarlo. El sitio corre a costo cero y lo mantengo con monitoreo
> automatizado dos veces al día."

**Decisiones clave y su porqué (esto es lo que más valora un reclutador):**
- **Sitio estático + JSON en vez de base de datos:** 14 roles y 24
  plataformas no justifican un backend; JSON es versionable en git, el
  build es reproducible y el costo es $0. Sé exactamente cuándo migrar
  (fase B) y por qué.
- **Ingesta idempotente (`--add-only`):** un rol nunca se cierra solo
  porque no apareció en la revisión del día; el historial es sagrado.
- **HARD_SKIP como reglas de calidad:** la calidad de los datos se
  defiende con reglas explícitas, no con revisiones manuales.
- **USD etiquetado + moneda local:** un `$` sin moneda se lee como pesos
  en México; la etiqueta de moneda es un problema de calidad de datos,
  no de diseño.
- **Un commit por cambio + despliegue con id:** trazabilidad completa de
  qué cambió, cuándo y qué despliegue lo llevó a producción.

## 3. Qué le falta para ser de nivel profesional (gaps honestos)

Decirlo en la entrevista suma puntos; esconderlo los resta:

- No hay base de datos: el almacén son archivos JSON.
- No hay orquestador real (Airflow / Prefect): la orquestación son crons.
- Hay 91 tests con pytest en verde, pero la CI (GitHub Actions) está
  escrita y aún no subida a GitHub (al token le falta el scope `workflow`).
- No hay data warehouse ni modelos dbt; no hay particionado por fecha.
- No hay alertas automáticas ante fallos de calidad (solo logs y revisión).
- No hay API ni backend (por eso cuentas, newsletter y feed son fase 2).
- Los scripts corren en una sola máquina y son de un solo hilo.

## 4. Hoja de ruta para hacerlo de nivel portafolio senior

### Fase A — rápido, sin cambiar la arquitectura
- ✅ Tests con pytest para `build.py`, `ingest.py` y `sync_vacancies.py`
  (parseo de paga, cálculo mensual, reglas HARD_SKIP, validación de tasas)
  — **HECHO 1 dic 2026: 91 tests en `tests/`, todos en verde** (51 al
  inicio de Fase A; +19 del blog; +3 del JSON-LD FAQPage). Al
  escribirlos salió un bug real: `parse_pay` recortaba los rangos con un
  solo signo de dólar ("$85-110/hr", la forma real de los datos) a solo
  el mínimo ("$85/hora") y dejaba el rango en `pay_note`. Corregido en
  el mismo cambio (`fix: parse_pay conserva el rango completo`).
- ✅ Validación de esquema con `jsonschema` para `roles.json` y
  `platforms.json` en el build — **HECHO 1 dic 2026**
  (`data/schemas/*.schema.json`, aplicado en `build.py --check`; si el
  paquete no está instalado, el build lo omite con advertencia y sigue
  siendo solo-stdlib).
- ✅ GitHub Actions: en cada push, corre `--check` + tests; si falla, no
  despliega — **escrito 1 dic 2026 (`.github/workflows/ci.yml`), pero
  pendiente de subir a GitHub: el push fue rechazado porque al token le
  falta el scope `workflow`.**
- ✅ Logs estructurados (JSON) en el sync, para poder consultarlos —
  **HECHO 1 dic 2026:** cada sync escribe `sync-log-AAAA-MM-DD.md`
  (legible, formato sin cambios) y `.json` (decisiones estructuradas
  ADD/SKIP con motivo, consultable con jq/Python). **Fase A completa.**
- ✅ Blog como segunda vía de ingesta — **HECHO 1 dic 2026:** los posts
  de `/guias/` se ingieren desde Markdown con frontmatter validado
  (slug, fecha, plataforma) y un candado de calidad: un post con
  `<!-- REVISAR: -->` hace fallar el build. 19 tests del blog
  (91 en total en `tests/`, todos en verde). **Imágenes (1 dic 2026):**
  cada post lleva foto de portada de Pexels (licencia libre) con
  verificación visual antes de usarla, guardada en el repo y servida
  como `og:image` con sus dimensiones reales leídas del JPEG —
  un mini-pipeline de contenido con control de licencia y de calidad.
  **Publicado 1 dic 2026 (despliegue `0a43ed64`):** 5 posts en vivo
  en `/guias/` (40 páginas en total), revisión visual sin hallazgos
  y sitemap reenviado en Search Console. **Post 6 (Alignerr) publicado
  el mismo día (despliegue `68b791c6`, 41 páginas); post 8 (tiempos de
  respuesta) también el mismo día (despliegue `92ad0095`, 42 páginas);
  post 9 (cómo saber si una plataforma es confiable) igual
  (despliegue `3f09c1b4`, 43 páginas, sitemap reenviado con 43
  descubiertas); post 7 programado para el 2 dic ~10:00 por cron.**
  **Borradores:** un post con `draft: true` se excluye del build sin
  validar. **Calculadora de sueldo (rama `draft/calculadora`, 104 tests):
  nueva transformación `parse_pay_range()` + página `/calculadora/`
  con estimaciones mensuales — pendiente de aprobación para fusionar.**

### Fase B — el salto a ingeniero de datos de verdad

> Diseño detallado (propuesta) en `docs/FASE_B_DISENO.md`.

- **PostgreSQL (o DuckDB primero) como almacén:** `roles`,
  `platforms`, `rates` como tablas; el JSON pasa a ser exportación.
- **Modelos dbt (bronze → silver → gold en SQL):** la transformación
  actual de `build.py`, reescrita como modelos versionados y testeables.
- **Prefect (o Airflow) para orquestar el sync diario:** el DAG hace
  extract → validate → load → build → deploy, con reintentos y alertas.
- **Calidad de datos con aserciones** (estilo Great Expectations):
  paga > 0, link válido, moneda conocida, sin duplicados por id.
- **API real** (Cloudflare Workers + D1) para cuentas, seguimiento de
  aplicaciones y newsletter — la fase 2 del proyecto.

### Fase C — escala
- Data lake con particionado por fecha (`dt=2026-12-01`), backfills
  (reprocesar un día completo sin tocar producción).
- Linaje documentado: de qué fuente viene cada dato de cada página.
- Dashboard de métricas del pipeline (roles nuevos/día, tasa de rechazo
  por regla, latencia del sync).

## 5. Mapa con lo que Cassiel está estudiando

Cada tema de su ruta de Data Engineer tiene su equivalente en TrabajaIA:

| Lo que estudia | Dónde ya lo practica en TrabajaIA | Siguiente paso |
|---|---|---|
| SQL | `roles.json` es una tabla; las consultas que hace mentalmente (roles por plataforma, paga por dificultad) son SQL | Migrar a PostgreSQL (Fase B) |
| Python | `build.py`, `ingest.py`, `sync_vacancies.py` son scripts ETL reales | Refactorizar en funciones + tests |
| Git / GitHub | Un commit por cambio, repo público, push inmediato | GitHub Actions (Fase A) |
| Linux / cron | Crons 09:07, 09:30, 19:00; servidor cassielserver | Orquestador (Fase B) |
| Docker | Aún no | Contenerizar el build y el sync |
| PostgreSQL | Aún no | Esquema de `roles`/`platforms`/`rates` |
| ETL / ELT | El sync diario es ETL completo | dbt + Prefect (Fase B) |
| Data quality | HARD_SKIP, `--check`, validación de tasas | Aserciones + alertas |

**Este documento se actualiza cada vez que el proyecto cambia de fase.**
La versión en GitHub es la que vale; si un reclutador pregunta por el
código, el repo público es https://github.com/JCassiel/empleos-ia-latam
y el sitio en vivo es https://trabajaia.com.
