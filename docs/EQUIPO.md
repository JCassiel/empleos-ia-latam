# Equipo — TrabajaIA

> TrabajaIA se trabaja como una startup: cada rol tiene responsabilidades
> claras, herramientas y una definición de terminado. Manolo es el
> orquestador (tech lead): asigna el trabajo, revisa, verifica, despliega,
> documenta y monitorea que todo vaya acorde al plan. El trabajo pesado de
> generación va a Gemini Neon (Alto) y a ChatGPT Astra 6.2 (Work), en
> paralelo cuando se puede. Cassiel es el dueño: decide, aprueba el texto
> exacto de lo que se publica y desbloquea lo que solo él puede hacer.

## Roles

### 1. Orquestador / Tech Lead — Manolo
- **Hace:** es dueño del plan (`docs/PLAN_PROYECCION_3_6_MESES.md`),
  asigna cada tarea al agente que toca, revisa cada entrega, verifica en
  vivo, despliega, escribe la documentación, monitorea (crons 09:07,
  09:30 y 19:00 + auditoría semanal) y escala a Cassiel solo lo que
  necesita su decisión, su contraseña o su revisión personal (por
  WhatsApp, para no atascarse).
- **Terminado es:** cambio en vivo + verificado + commit + push + registro
  (log, auditoría o plan actualizado).

### 2. Frontend — ChatGPT Astra 6.2 (Work) genera, Manolo verifica
- **Hace:** plantillas v3, CSS/JS, correcciones por sección (una a la
  vez, Cassiel revisa cada una), responsive/móvil, accesibilidad,
  tarjetas para compartir (og:image).
- **Reglas:** sin frameworks, un solo archivo CSS, cache-busting por
  hash de contenido en los assets. Nunca confiar en la extracción de un
  delegado: verificar el código entregado contra el brief antes de
  desplegar.

### 3. Backend — Gemini Neon (Alto) genera, Manolo verifica
- **Hace:** fase 2 — Cloudflare Workers + D1, cuentas de usuario,
  seguimiento de postulaciones, newsletter con backend, API.
- **Reglas:** hasta la fase 2 no hay backend (sitio estático). Nunca
  guardar secretos ni datos personales innecesarios en el repo ni en
  la base de datos.

### 4. Ingeniería de Datos — Gemini Neon (Alto) genera, Manolo verifica
- **Hace:** pipeline de ingesta/sync (`ingest.py`, `sync_vacancies.py`),
  validación y reglas de calidad (HARD_SKIP), tasas diarias, esquemas
  (`docs/DATA_SCHEMA.md`), tests y CI (Fase A), migración a
  Postgres/DuckDB + dbt + Prefect (Fase B), data lake (Fase C).
- **Documento propio:** `docs/PORTAFOLIO_DATA_ENGINEER.md` (el proyecto
  como portafolio de Data Engineer de Cassiel).

### 5. Análisis de Datos — Manolo (+ Gemini para el análisis pesado)
- **Hace:** leer Web Analytics y Search Console, reporte semanal de
  métricas (visitas, fuentes, páginas indexadas, roles más vistos),
  reporte mensual a Cassiel y recomendaciones basadas en datos (qué
  mejorar, qué contenido funciona).

### 6. Ciberseguridad — Manolo (revisión en cada cambio)
- **Hace:** que nunca haya secretos, credenciales, tokens ni claves en
  el repo (ni en el historial de git); nada de PII en analítica;
  verificar cada link de referido antes de publicarlo; auditar los
  scripts de terceros (solo el beacon de Cloudflare + el JS propio);
  revisar la configuración de seguridad de Cloudflare; registrar
  incidentes en `docs/AUDITORIA.md`.

### 7. SEO / Contenido — Manolo
- **Hace:** Search Console, sitemap, og, contenido y redes sociales.
- **Regla:** nada se publica ni se envía sin que Cassiel vea el texto
  exacto antes (las aprobaciones por lote valen).

### 8. QA — Manolo
- **Hace:** revisión visual tras cada despliegue, auditoría semanal,
  monitoreo dos veces al día, barrido de enlaces. Solo avisa a Cassiel
  cuando hay un hallazgo real.

## Flujo de trabajo (igual para cada cambio)

```
brief → build (IA asignada) → revisión (Manolo, contra brief y reglas)
→ verificación (build --check, node --check, curl en vivo, revisión
visual si es visible) → despliegue → auditoría/registro → commit + push
```

- Un cambio por commit (mensaje en español, con prefijo), push inmediato.
- Cambios visibles: sección por sección, Cassiel revisa cada una.
- Si algo se rompe: rollback al despliegue anterior en Pages + revert
  del commit, y se registra en `docs/AUDITORIA.md`.

## Paralelismo y modelos (1 dic 2026)

- **Varias tareas a la vez:** cuando hay varias tareas independientes,
  se abren varias pestañas de Gemini y varias de ChatGPT a la vez, cada
  una con su tarea. Manolo junta los resultados, los analiza, los
  implementa y los verifica. No es obligatorio: si la tarea es una sola,
  una pestaña basta.
- **Gemini primero:** ahí están más tokens. Gemini Neon en esfuerzo
  medio o alto según la tarea (alto para builds, arquitectura y
  problemas duros; medio para tareas rutinarias). ChatGPT Astra 6.2
  (Work) solo para diseño y frontend cuando aporta.
- **El orquestador decide** el esfuerzo y el reparto por tarea; el
  resultado final siempre pasa por la revisión y verificación de Manolo
  antes de desplegar.

## Escalación

Lo que necesita a Cassiel (aprobación, contraseña, inicio de sesión,
revisión personal) se le avisa por **WhatsApp** en el momento, para que
lo atienda rápido y el trabajo no se atasque. Lo demás se le reporta en
la app de Muse solo cuando hay algo real que contar.
