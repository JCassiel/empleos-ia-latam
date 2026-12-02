# Plan de proyección — TrabajaIA (dic 2026 – may 2027)

> **Documento vivo.** Manolo lo ejecuta semana a semana y lo modifica
> cuando la realidad cambia: acortar o alargar metas, mover semanas,
> registrar lo que se logró y lo que se atascó. Cada cambio a este plan
> queda en git (un commit, como todo lo demás). Las semanas marcadas
> **(C)** dependen de Cassiel: sin su respuesta, esa semana se mueve y
> se anota aquí.
>
> **Meta general a 6 meses:** que TrabajaIA sea el referente en español
> para encontrar trabajo entrenando IA en Latinoamérica — con cuentas,
> newsletter y datos propios — y que al mismo tiempo sea el portafolio
> de Data Engineer de Cassiel.

## Ritmo que ya corre solo (todos los días)

- **09:07** — revisión de vacantes + sync al sitio (nuevos roles, tasas).
- **09:30 y 19:00** — monitoreo del sitio (vivo, sync, mejoras).
- **Lunes ~09:30** — auditoría semanal (errores, seguridad, tracción).
- **LinkedIn** — 2–3 posts por semana, 2–3 comentarios al día,
  5 solicitudes de conexión por semana.
- **Avances** — Manolo avisa brevemente en cada hito.

## Mes 1 — Diciembre 2026: estabilizar

- **Semana 1 (1–7 dic)** — SEO base: HECHO (og:image, Search Console
  verificado, sitemap Correcto con 34 páginas, Web Analytics). Links de
  referidos Nivel 1 **(C)**. Aprobación de posicionamiento **(C)**.
  **Blog adelantado a diciembre (1 dic, petición de Cassiel) y
  PUBLICADO 1 dic 2026:** 5 posts en vivo en `/guias/` (despliegue
  `0a43ed64`, 40 páginas, sitemap reenviado con 40 entradas, revisión
  visual sin hallazgos); el post 6 (Alignerr) se publicó el mismo día
  (despliegue `68b791c6`, 41 páginas) y el post 7 quedó programado para
  el 2 dic ~10:00 por cron. Cadencia objetivo: **3 posts por semana**
  (4 solo cuando el flujo esté aceitado; calidad antes que cantidad).
  **Tarde del 1 dic:** JSON-LD FAQPage en home (despliegue `d1d07ea6`,
  91 tests en verde), indexación manual pedida en Search Console para
  home, /empleos/, /plataformas/ y /guias/ (ninguna indexada aún) y
  cambio de dirección configurado desde empleos.cassielrom.com.
  Post de lanzamiento en LinkedIn aprobado por Cassiel (texto exacto) y
  programado para el vie 4 dic 11:00. Primer consolidado de mejora
  continua entregado (SEO, secciones, difusión) con decisiones
  pendientes de Cassiel: calculadora, páginas por país, Product Hunt,
  Novedades v1. Búsqueda semanal de becas e incentivos programada
  (sábados ~09:00); hallazgo principal: Santander Skills for Work 2026,

  fecha límite 9 dic. **Noche del 1 dic:** post 8 (tiempos de respuesta,
  `92ad0095`, 42 páginas) y post 9 (cómo saber si una plataforma es
  confiable, `3f09c1b4`, 43 páginas, sitemap reenviado con 43
  descubiertas) publicados el mismo día; cron del post 7 corregido
  (8 guías/1 borrador, 43 páginas, sitemap 9 /guias/); discrepancia
  Mercor $150 verificada y documentada (rango típico de plataforma,
  no tope de los roles del sitio); handles verificados libres
  (TikTok @trabajaia.lat, Instagram @trabajaia); correo decidido:
  Gmail para fuera de Meta, Hotmail para Meta, y correo propio
  @trabajaia.com pendiente de configurar; portafolio empresarial
  recomendalia eliminado (permanente en 24 h); Kisses And Tea y Loabi
  plushies no se pudieron borrar (bloqueos de Meta; Loabi borraría
  también la página Loabimx) — decisión pendiente de Cassiel. Regla:
  las páginas de TrabajaIA van solo bajo su perfil personal, nunca
  bajo el Business Suite de Tiendas Platino.

- **Semana 2 (8–14 dic)** — Handles: TikTok @trabajaia.lat,
  Instagram/Facebook @trabajaia, página de LinkedIn **(C: con qué correo
  se crean)**. Post de lanzamiento en LinkedIn **adelantado al vie 4 dic
  (semana 1, texto exacto aprobado)**. Fase A de datos: tests (pytest) +
  validación de esquema (jsonschema) + GitHub Actions (build + tests en
  cada push). **Adelantado: tests (91) y CI hechos el 1 dic (semana 1);
  el workflow de CI está escrito en local pero GitHub rechazó subirlo
  (al token le falta el scope `workflow`) — pendiente de resolver;
  jsonschema y logs estructurados hechos el 1 dic; **Fase A de datos
  completa**.**
- **Semana 3 (15–21 dic)** — Revisión de las demás secciones una por
  una **(C)**. Primera revisión de datos de Search Console. Preparar la
  regla de solo-referidos (se activa cuando haya links).
- **Semana 4 (22–31 dic)** — Reporte mensual #1 (métricas, qué se logró,
  qué falta). Ajuste del plan para enero. Ritmo navideño: solo lo
  automático + lo urgente.

## Mes 2 — Enero 2027: crecer

- **Semana 1** — Versión en inglés `/en/` (primero estabilizar el
  español; si algo se rompe, se pospone una semana). Canal de WhatsApp +
  newsletter de LinkedIn en vivo.
- **Semana 2** — Meta: 25 roles y 30 plataformas. Diseño Fase B
  (esquema Postgres/DuckDB para `roles`, `platforms`, `rates`).
  Blog `/guias/` ya en vivo desde diciembre: sigue la cadencia de
  3 posts por semana (cada post enlaza a los roles y lleva el link de
  referido de la plataforma).
- **Semana 3** — Contenido: calendario de tips y noticias; empuje para
  los primeros 100 suscriptores del newsletter.
- **Semana 4** — Reporte mensual #2. Primera revisión de ingresos por
  referidos (aunque sea $0, se reporta con honestidad).

## Mes 3 — Febrero 2027: backend (fase 2)

- **Semanas 1–2** — Backend real: Cloudflare Workers + D1. Cuentas de
  usuario + seguimiento de postulaciones.
- **Semana 3** — Newsletter con backend real (envío por perfil).
  Activar la regla de solo-referidos si ya hay links cargados.
- **Semana 4** — Aserciones de calidad de datos. Reporte mensual #3.

## Mes 4 — Marzo 2027: contenido y personalización

- **Semana 1–2** — Sección de feed (noticias, recomendaciones, tips).
  Personalización por país en vivo (misma detección que la moneda).
- **Semana 3** — Meta: 40+ roles. Modelos dbt (bronze → silver → gold
  en SQL). Evaluación de versión en portugués.
- **Semana 4** — Reporte mensual #4. Revisión de la comunidad (¿grupo
  de WhatsApp/LinkedIn? Se abre a los 500 suscriptores).

## Mes 5 — Abril 2027: producto

- **Semanas 1–2** — Subida de CV con recomendaciones automáticas.
  Recomendador v2 (con perfil del usuario, no solo filtros).
- **Semana 3** — Grupo de comunidad si se llegó a 500 suscriptores.
  Revisión del portafolio de Data Engineer con el backend como evidencia.
- **Semana 4** — Reporte mensual #5. Auditoría de seguridad completa
  (revisión del rol de Ciberseguridad).

## Mes 6 — Mayo 2027: consolidar

- **Semanas 1–2** — Revisión de 6 meses contra las metas (tráfico,
  roles, ingresos, comunidad). Lo que no se logró se mueve o se
  descarta con su motivo escrito aquí.
- **Semana 3** — Portafolio de Data Engineer listo para entrevistas
  (el sitio + el backend + el pipeline como evidencia).
- **Semana 4** — Plan v2 para los siguientes 6 meses. Reporte mensual #6.

## Metas medibles (se ajustan con datos reales)

| Meta | Hoy (1 dic 2026) | Meta a 6 meses |
|---|---|---|
| Roles publicados | 14 | 40+ |
| Plataformas | 24 | 30+ |
| Páginas indexadas (Search Console) | 0 (recién verificado) | 60+ |
| Suscriptores newsletter | 0 | 500 |
| Posts del blog | 0 | 20+ |
| Visitas/mes (Web Analytics) | sin datos aún | medir desde enero |
| Ingresos por referidos | $0 | > $0 |
| Seguidores LinkedIn (perfil de Cassiel) | en crecimiento | primer mensaje inbound |

## Reglas de ejecución

- Cada lunes: auditoría + revisión del plan (¿qué se hizo, qué sigue,
  qué se mueve?). Los hitos de la semana entran a la lista de trabajo.
- Los cambios visibles necesitan la revisión de Cassiel, sección por
  sección. Nada se publica sin su visto bueno al texto exacto.
- Si una semana se atrasa, el plan se mueve y se documenta el motivo
  aquí mismo — el plan se adapta, no se abandona.
