# Mejora continua — consolidado (1 dic 2026)

Coordinación de 3 líneas en paralelo. Solo investigación, propuestas y
borradores: nada desplegado, nada modificado en el sitio, ningún commit.

Archivos de trabajo de cada línea:
- SEO: `docs/PROPUESTA_SEO_2026-12-01.md`
- Secciones: `docs/PROPUESTA_SECCIONES_2026-12-01.md`
- Difusión: `docs/PLAN_DIFUSION_SEMANA_2026-12-01.md`

## Estado verificado del sitio (coordinador)

- 14 roles (12 con paga, 4 con `hours_per_week`), 24 plataformas
  (19 con rango numérico por hora; DataForce es por tarea, $54/tarea),
  41 URLs en sitemap, 6 guías publicadas + 1 borrador (post 7,
  `como-armar-tu-perfil…`, fecha 2026-12-07; el post de Alignerr SÍ
  está publicado).
- Home: 6 bloques JSON-LD JobPosting, **0 bloques FAQPage**, FAQ con
  5 preguntas.
- `site:trabajaia.com` = **0 resultados** (verificado por búsqueda
  propia, 1 dic 2026): el dominio nuevo aún no está indexado.
- **Discrepancia:** `platforms.json` dice Mercor "$40–150/hora" pero
  ningún rol del sitio pasa de $120/hora — no citar $150 en contenido
  hasta que un rol lo verifique.
- Referral URLs cargadas: 4 plataformas (mercor, micro1, terac,
  anyoneai).

## Línea 1 — SEO y descubrimiento (prioridad)

1. **[NUEVO]** Sección "¿Es confiable?" en cada `/plataformas/` +
   guía anti-estafa — esfuerzo medio, impacto alto, solo revisión
   de Cassiel.
2. **[NUEVO]** Guía "Cómo te pagan desde México (PayPal/Wise/Stripe)
   e impuestos" — medio, alto, solo revisión.
3. **[YA EN PLAN — acelerar]** Indexación manual en Search Console +
   cambio de dirección + Bing Webmaster — bajo, alto, no depende
   de Cassiel.
4. **[NUEVO]** Página "Cuánto se gana entrenando IA en México" +
   calculadora mensual — medio, alto, **depende de Cassiel**
   (aprobar estimaciones mensuales).
5. **[YA EN PLAN]** JSON-LD FAQPage en home — bajo, medio, no
   depende de Cassiel.
6. **[NUEVO]** Backlinks gratuitos: PRs a listas awesome de GitHub,
   Product Hunt, cross-post Medium/Dev.to con canonical, 1 respuesta
   útil/semana en Reddit/Quora — bajo-medio, medio, **depende de
   Cassiel** (Product Hunt y respuestas públicas como él).
7. **[NUEVO]** Bloque "Qué esperar en la prueba" por rol (mini
   prep-sheet estilo Humans Wanted) — medio, medio, solo revisión.
8. **[NUEVO]** Páginas por país LATAM (Colombia, Argentina, Chile,
   Perú) — alto, medio-alto, **depende de Cassiel** (ampliar la
   promesa verificada más allá de México).
9. **[YA EN PLAN]** Cola de guías ordenada por demanda observada
   (estafa → cobro → DataAnnotation → sin inglés/celular → sin
   tareas).

Competencia: en español ya rankean aprendidelavida.com y
aitrainerguide.com por "¿Mercor/Outlier/Alignerr es confiable?",
"cómo te pagan", "me registré y no me contestan". Humans Wanted
diferencia con prep-sheet + quiz por rol; aitrainer.work con
navegación por país/idioma/campo. Imposible competir por volumen:
la ventaja es curación en español + elegibilidad verificada +
dificultad visible. No verificado: volúmenes de búsqueda, datos de
Search Console/analítica, perfiles de backlinks de competidores.

## Línea 2 — Nuevas secciones (prioridad)

1. **Calculadora de sueldo — `/calculadora/` — P1, medio, 100%
   estática.** Reutiliza paga de 12/14 roles, rangos de 19/24
   plataformas, `rates.json` diario y la detección de moneda de
   `main.js`. Deslizadores (USD/hora, h/semana, moneda) → mensual
   estimado en USD + equivalente local; tablas generadas en el build
   comparando roles y plataformas reales, cada fila enlaza a aplicar.
   Riesgos: nunca presentar el mensual como sueldo garantizado,
   nunca convertir paga por tarea a por hora, los 2 roles sin paga
   quedan fuera.
2. **Glosario de términos de IA — `/glosario/` — P2, bajo, 100%
   estática.** 12–15 términos (`data/glossary.json`, definiciones
   aprobadas por Cassiel), buscador en vivo, enlaces a roles/guías.
   Quick win de SEO long-tail.
3. **Novedades (feed estático v1) — `/novedades/` + `/rss.xml` —
   P3, medio, estática en v1.** Adelanto parcial del feed planeado
   para marzo 2027: lista cronológica curada (`data/news.json`,
   1–3/semana) + secciones automáticas (roles nuevos últimos 7 días
   por `first_seen`, últimas guías) + RSS. NO se adelanta:
   personalización por país (marzo), newsletter por correo y cuentas
   (febrero, fase 2). La página debe decir que el newsletter llega
   en febrero 2027 y no incluir ningún formulario falso. Exige
   compromiso editorial semanal.

Descartado: guías por país (chocaría con la personalización por
país de marzo 2027; hoy no existe el dato, solo `mexico_eligible`).

## Línea 3 — Crecimiento y redes (semana 2–8 dic 2026)

- **Post de lanzamiento LinkedIn (perfil personal, vie 4 dic
  ~11:00, 791 caracteres)** — borrador completo en
  `docs/PLAN_DIFUSION_SEMANA_2026-12-01.md`, cifras verificadas
  contra `roles.json`/`platforms.json`. Es el único post del sitio
  en el perfil esa semana.
- **Calendario (3 publicaciones):** vie 4 dic LinkedIn lanzamiento;
  sáb 6 dic Reel 1 en Instagram + Facebook + TikTok ("3 roles en
  español que pagan $40 USD/hora o más", grabación de pantalla, sin
  cámara); lun 8 dic LinkedIn marca personal ("Cómo elijo a qué
  postularme", 553 caracteres, menciona TrabajaIA en una línea
  opcional, sin enlace ni CTA).
- **2 ideas más de Reel con guion plano por plano:** "Aplicar a
  ciegas vs. aplicar sabiendo la paga" y "¿Cuánto pagan por entrenar
  IA desde México?" (Mercor $40–150, micro1 $16–45, Alignerr
  $15–35 USD/hora).
- **No verificado:** TikTok @trabajaia.lat, Instagram/Facebook
  @trabajaia, página de LinkedIn "TrabajaIA" — confirmar al crear
  las cuentas. Si IG/FB no existen el sábado, el Reel sale solo en
  TikTok.
- Checklist previo a publicar en el archivo (aprobar texto exacto,
  revisión visual de la home el viernes por la mañana, confirmar
  que los roles citados sigan abiertos ese día).

## Orden sugerido (síntesis del coordinador)

- **P0 esta semana, sin decisión:** indexación manual (GSC + Bing)
  y JSON-LD FAQPage en home.
- **P1, con su aprobación de texto:** post de lanzamiento vie 4 dic;
  sección "¿Es confiable?"; guía de cobro e impuestos.
- **P2, con sus decisiones:** calculadora (aprobar estimaciones
  mensuales), páginas por país (ampliar promesa más allá de
  México), backlinks (Product Hunt + respuestas públicas como él).
- **P3:** glosario, Novedades v1, bloques "Qué esperar en la
  prueba".

## Preguntas abiertas para Cassiel

1. ¿Apruebas el texto exacto del post de lanzamiento (vie 4 dic)?
2. ¿Apruebas la calculadora con estimaciones mensuales (con aviso
   de "estimado, no garantizado")?
3. ¿Ampliar la promesa verificada más allá de México (páginas por
   país: Colombia, Argentina, Chile, Perú)?
4. ¿Product Hunt + respuestas públicas en Reddit/Quora como él?
5. ¿Adelantar Novedades v1 (compromiso editorial 1–3/semana) o
   esperar a marzo como está planeado?
6. ¿Con qué correo se crean TikTok @trabajaia.lat, IG/FB @trabajaia
   y la página de LinkedIn? (pendiente del plan)
7. Los borradores de posicionamiento (H1, "Por qué hice TrabajaIA")
   siguen sin aprobarse; el nuevo borrador de lanzamiento los
   reemplaza en la práctica — aprobar el nuevo.
