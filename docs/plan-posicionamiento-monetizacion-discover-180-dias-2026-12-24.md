# Plan maestro a largo plazo: Gangaka + TrabajaIA (estilo Xataka, monetización rápida y Google Discover)

- **Fecha:** 2026-12-24
- **Alcance:** `JCassiel/gangaka` (`gangaka.com`) y `JCassiel/empleos-ia-latam` (`trabajaia.com`)
- **Horizonte:** 0–30 días, 31–90 días, 91–180 días y visión >180 días
- **Fuente única de verdad:** Este documento en `JCassiel/empleos-ia-latam/docs/` (se elige este repositorio porque ya aloja el puente inter-marca `scripts/snapshot_gangaka.py` + `data/gangaka_snapshot.json` y el pipeline automatizado `.github/workflows/daily-pipeline.yml`). En `JCassiel/gangaka` se mantiene únicamente un resumen breve con enlace directo a este documento para evitar duplicación divergente.

---

## 1. Diagnóstico actual verificado (evidencia vs. supuestos)

> **Nota explícita sobre datos externos:** No se cuenta con acceso a Google Search Console (GSC), reporte de Google Discover, GA4/Cloudflare Analytics ni paneles de afiliados o ingresos. **No se inventa ninguna métrica** de tráfico, CTR, impresiones, RPM, EPC, conversiones ni rankings. Todos los valores sin acceso figuran como `[Por capturar]` y las metas se formulan como hipótesis relativas/condicionales a validar contra baseline.

### 1.1 Gangaka (`JCassiel/gangaka`, `gangaka.com`, `es-MX`, v3.4.5)

- **Último commit verificado en `master`:** `a76c8f5b3e4dced8c77a887a7da081fb1c7db3b5` (`fix(header): evitar desborde horizontal a 390px`, 2026-12-24).
- **Stack técnico:** Sitio estático generado en Python (`scripts/build.py`) + Cloudflare Pages/Workers (`src/worker/_worker.js`). No existe `.github/workflows/` en el repo actualmente.
- **Inventario real de contenido (contado en repo):**
  - `196` productos en `data/products.json` repartidos en `16` categorías (`audio: 69`, `pc-hardware: 32`, `wearables: 27`, `equipo: 10`, `juegos: 10`, `cocina: 8`, `celulares: 8`, `handhelds: 7`, `suplementos: 7`, `hogar-inteligente: 6`, `robot-aspirador: 4`, `tablets: 3`, `tv: 2`, `consolas: 1`, `localizadores: 1`, `hogar: 1`).
  - `520` registros en `data/price_history.json`.
  - `6` juegos en `data/games.json`, `4` cupones en `data/coupons.json`, `6` eventos + `5` MSI en `data/events.json`.
  - `278` posts en `data/posts/` (`type: product: 163`, `type: listicle: 98`, `type: news: 17`).
  - `120` imágenes de blog (`src/assets/blog/`) y `194` imágenes de producto (`src/assets/productos/`).
- **SEO técnico y Discover (verificado en código):**
  - Presentes: `meta name="robots" content="max-image-preview:large"`, `<link rel="canonical">`, `og:image` con fallback `1200x630`, `sitemap.xml` con `xmlns:image`, `robots.txt`, `feed.xml`, `llms.txt`.
  - Datos estructurados: JSON-LD `Product` solo cuando el precio está verificado; `BlogPosting` / `NewsArticle` en posts; `WebSite`.
  - Brecha E-E-A-T detectada: en `scripts/build.py`, el `author` del artículo está declarado como `@type: Organization` (`"Gangaka"`), a diferencia de TrabajaIA que usa `@type: Person`.
- **Analítica, comunidad y Worker:**
  - Endpoints en `src/worker/_worker.js`: `/api/clicks` (POST/GET), `/api/vitals` (POST para Core Web Vitals reales), `/api/votes`, `/api/comunidad`, `/api/cuenta/*`.
- **Monetización actual (`data/stores.json`):**
  - `amazon-mx` (`active`, tag `gangaka-20`): requisito **3 ventas calificadas en los primeros 180 días** para mantener la cuenta activa.
  - `mercadolibre-mx` (`active`, enlace social `cassielrom`).
  - `aliexpress` (`active`, enlace Portals).
  - `amazon-us` (`pending-link`): pendiente de activar desde el panel de Associates US (W-8BEN).
  - `eneba` (`pending-link`): diferido hasta contar con tráfico suficiente.
- **Scripts existentes:** `poll_prices.py`, `auditoria_referidos.py`, `digest_telegram.py`, `maintenance_queue.py`, `itad.py`, `update_rates.py`, `standardize_product_image.py`, `build.py`.

### 1.2 TrabajaIA (`JCassiel/empleos-ia-latam`, `trabajaia.com`, `es-MX` + `/en/`)

- **Último commit verificado en `master`:** `e262ddf7232f0e93fcac6ced7bfb98d5552cd1ee` (`feat(worker): redirigir 301 /blog y /blog/ hacia /guias/`, 2026-12-24).
- **Stack técnico:** Sitio estático en Python (`scripts/build.py`) + Cloudflare Pages/Workers (`src/worker/_worker.js`) + GitHub Actions (`.github/workflows/daily-pipeline.yml`).
- **Inventario real de contenido (contado en repo):**
  - `126` roles en `data/roles.json` (`125` abiertos, `113` elegibles en México).
  - `23` plataformas en `data/platforms.json` (`7` con `referral_url` activo: `mercor`, `alignerr`, `micro1`, `terac`, `begun`, `anyoneai`, `ypai`).
  - `55` empleos en `data/empleos_latam.json`.
  - `58` posts ES (`data/posts/`) y `58` posts EN (`data/posts_en/`).
  - `14` comparativas (`data/comparativas/`), `2` páginas de alternativas (`data/alternativas/`), `6` módulos de Academia (`data/academia/`), `25` términos de glosario (`data/glossary.json`), `23` perfiles de legitimidad (`data/legitimacy.json`).
  - `57` imágenes en `src/assets/blog/`.
  - Puente inter-marca: `173` productos de Gangaka reflejados en `data/gangaka_snapshot.json` (actualizado mediante `scripts/snapshot_gangaka.py`).
- **SEO técnico y Discover (verificado en código):**
  - Presentes: `max-image-preview:large`, `<link rel="canonical">`, `og:image` con dimensiones, `sitemap.xml`, `robots.txt`, autodiscovery RSS, `llms.txt`, IndexNow (`scripts/pipeline/indexnow.py`), `scripts/pipeline/seo_gates.py`.
  - Datos estructurados: `JobPosting` solo en fichas individuales con paga publicada; `Article` + `FAQPage` en comparativas/alternativas; `BlogPosting` con `@type: Person` en guías y módulos de Academia; `Dataset` en datos abiertos.
- **Analítica, distribución y Worker:**
  - Endpoints en `src/worker/_worker.js`: `/api/clicks` (POST/GET persistido en `COMUNIDAD_KV`), `/api/cuenta/*`.
  - Distribución: CTAs de Telegram ya integrados en páginas clave (`/descubre/`, `/acepta-mexico/`, `/contratando/`, `/mejor-pagadas/`) y soporte de newsletter Buttondown (`tests/test_newsletter_buttondown.py`).
  - Automatización: `daily_pipeline.py`, `digest_semanal.py`, `reverify_roles.py`, `sync_vacancies.py`.

### 1.3 Datos faltantes (baseline a capturar en días 1–7)

| Fuente | Dato requerido | Estado | Cómo obtenerlo |
| --- | --- | --- | --- |
| Google Search Console (`gangaka.com` y `trabajaia.com`) | Impresiones, clics, CTR, posición media, páginas indexadas, cobertura | `[Por capturar]` | Propiedad verificada en GSC → *Rendimiento* (últimos 28 días) e *Indexación → Páginas* |
| GSC → Google Discover | Impresiones, clics, CTR por URL y por fecha | `[Por capturar]` | Menú *Rendimiento → Discover* (solo aparece cuando hay volumen mínimo) |
| Cloudflare Web Analytics / GA4 | Sesiones, usuarios, origen, dispositivo móvil vs desktop, CWV reales | `[Por capturar]` | Panel de Cloudflare Pages / GA4 y consulta de `/api/vitals` (Gangaka) |
| Worker KV (`/api/clicks`) | Clics salientes por página y por tienda/plataforma | `[Por capturar]` | Exportación/consulta periódica de `COMUNIDAD_KV` / endpoint GET `/api/clicks` |
| Paneles de afiliados/referidos | Ventas calificadas, registros, estado de cuenta, ingresos reales | `[Por capturar]` | Amazon Associates MX, Mercado Libre Afiliados, AliExpress Portals y paneles de las 7 plataformas de TrabajaIA |
| Buttondown / Telegram | Suscriptores activos, tasa de apertura, clics a sitio | `[Por capturar]` | Panel de Buttondown y estadísticas del canal/grupo de Telegram |

---

## 2. Plan estratégico por marca y conjunto (estilo Xataka)

### 2.1 Posicionamiento y propuesta de valor

- **Gangaka (`gangaka.com`):** *"El radar editorial de compras inteligentes en México."* No solo publica enlaces: explica **si un precio es realmente bueno o una falsa caída**, con historial verificado (`price_history.json`), alternativas por presupuesto y veredicto claro ("sí vale la pena" / "espera" / "evítalo").
- **TrabajaIA (`trabajaia.com`):** *"El medio de referencia en español para trabajar entrenando y evaluando IA desde Latinoamérica."* Transparencia sobre paga real, países elegibles (especialmente México), legitimidad de plataformas, guías prácticas para pasar pruebas y herramientas para maximizar ingresos remotos.
- **Sinergia conjunta:** TrabajaIA atrae a personas que buscan ingresos remotos; Gangaka resuelve el equipamiento óptimo (audio, webcam, periféricos, PC, ergonomía) con precios verificados en México. El puente ya existe técnicamente (`data/gangaka_snapshot.json` y `/setup-remoto/`).

### 2.2 Pilares editoriales y clústeres temáticos

**Gangaka:**
1. **Audio y oficina remota** (`audio: 69`, mayor inventario actual) — audífonos, micrófonos, webcams, DACs.
2. **Hardware, PC y productividad** (`pc-hardware: 32`) — cargadores GaN, power banks, hubs, docks, almacenamiento.
3. **Wearables y fitness en casa** (`wearables: 27`, `equipo: 10`, `suplementos: 7`).
4. **Hogar inteligente, TV y movilidad** (`hogar-inteligente`, `robot-aspirador`, `celulares`, `tv`, `localizadores`).
5. **Gaming y handhelds** (`handhelds: 7`, `juegos: 10`, `consolas: 1`).

**TrabajaIA:**
1. **Vacantes verificadas y elegibilidad por país** (`roles.json`, `empleos_latam.json`, `/acepta-mexico/`).
2. **Comparativas, alternativas y legitimidad** (`comparativas: 14`, `alternativas: 2`, `legitimacy.json`).
3. **Academia y guías prácticas para aprobar evaluaciones** (`academia: 6`, guías de inglés/anotación/justificación).
4. **Pulso del mercado y datos abiertos** (`pulso`, `indice-ia`, `saturacion`, `poder_adquisitivo`).
5. **Setup y equipo para trabajo remoto** (clúster puente hacia Gangaka).

### 2.3 Formatos estilo Xataka

1. **Noticia / Pulso rápido:** hechos verificados del día (bajada histórica real, cambio de tarifa, nueva plataforma o cierre de vacantes). Titular informativo sin clickbait.
2. **Guía evergreen:** resuelve una duda de búsqueda duradera ("Cómo pasar la prueba de...", "Cómo elegir audífonos ANC por menos de MX$1,500").
3. **Comparativa cara a cara:** tabla de decisión + veredicto por perfil de usuario (máxima intención comercial/monetización).
4. **Análisis / Veredicto honesto:** qué ofrece, qué falla, para quién sí y para quién no, con evidencia verificable.
5. **Lista útil / Radar:** selección curada con filtros claros (presupuesto, elegibilidad, método de pago).
6. **Ficha viva actualizable:** páginas de producto/rol/plataforma con fecha visible de última verificación.

### 2.4 Cadencia editorial realista (equipo pequeño / fundador + automatización asistida)

| Marca | Tipo de pieza | Fase 0–30 días | Fase 31–90 días | Fase 91–180 días |
| --- | --- | --- | --- | --- |
| **Gangaka** | Noticia / bajada verificada | 2 / semana | 3 / semana | 3–4 / semana |
| **Gangaka** | Comparativa o lista útil (money page) | 1 / semana | 1–2 / semana | 2 / semana |
| **Gangaka** | Actualización de ficha/evergreen existente | 3 / semana | 4 / semana | 5 / semana |
| **TrabajaIA** | Pulso / actualización de vacantes y tarifas | 2 / semana | 2–3 / semana | 3 / semana |
| **TrabajaIA** | Guía evergreen o comparativa (ES + paridad EN selectiva) | 1 / semana | 2 / semana | 2 / semana |
| **TrabajaIA** | Actualización de plataforma/comparativa existente | 2 / semana | 3 / semana | 4 / semana |

**Calendario tipo semanal:**
- **Lunes:** Revisión de métricas GSC/Discover/clics + publicación de 1 Pulso TrabajaIA + 1 Radar/bajada Gangaka.
- **Martes:** 1 comparativa o guía evergreen TrabajaIA + actualización de 2 fichas Gangaka.
- **Miércoles:** 1 comparativa/lista útil Gangaka + 1 noticia de oportunidad verificada.
- **Jueves:** Actualización de plataformas/comparativas TrabajaIA + envío de digest Telegram/newsletter.
- **Viernes:** Revisión de enlaces/afiliados rotos + mantenimiento de cola evergreen (`maintenance_queue.py`).

### 2.5 Política de actualización, enlazado interno y distribución

- **Actualización evergreen:** cambiar `dateModified` **únicamente** cuando exista un cambio real de precio, tarifa, elegibilidad, enlace o recomendación.
- **Enlazado interno obligatorio:** cada noticia enlaza a 1 guía pilar y 1 ficha/comparativa; cada comparativa enlaza a sus alternativas y fichas individuales; las guías de equipo en TrabajaIA enlazan de forma contextual a fichas verificadas de Gangaka.
- **Distribución:**
  - *Google Search:* intención transaccional e informativa duradera.
  - *Google Discover:* noticias, análisis, comparativas con imagen panorámica >=1200px y titular claro.
  - *Telegram y Newsletter (Buttondown):* audiencia propia para no depender 100% de algoritmos.

### 2.6 Roles y dedicación semanal estimada (fase inicial)

- **Editor/Fundador (8–10 h/semana):** verificación final, veredicto editorial, decisiones de monetización y revisión de métricas.
- **Automatización + IA asistida:** recolección de datos (`daily_pipeline.py`, `poll_prices.py`), borradores estructurados, alertas de enlaces rotos y borradores de digests.

### 2.7 Hoja de ruta por fases

- **0–30 días (Cimientos, baseline y primeras conversiones):** capturar baselines en GSC/Discover/Analytics/KV; asegurar autoría humana visible (`Person`) en Gangaka; auditar imágenes `>=1200px` en los 20 posts/guías de mayor potencial; priorizar las **3 ventas calificadas en Amazon MX** (mantener `gangaka-20`) y optimizar CTAs en las **7 plataformas con referido activo** de TrabajaIA.
- **31–90 días (Clústeres editoriales y aceleración Discover):** escalar cadencia de comparativas y guías evergreen; activar newsletter Buttondown con frecuencia fija; ejecutar experimentos A/B de CTAs; ampliar puente TrabajaIA → Gangaka (guías de setup remoto); evaluar activación de `amazon-us` si hay tráfico US/LATAM.
- **91–180 días (Autoridad y diversificación de ingresos):** consolidar páginas pilar en top de cada clúster; activar `eneba` si el tráfico gaming lo justifica; explorar afiliados complementarios en TrabajaIA (verificados en programas oficiales); publicar informes propios trimestrales (datos abiertos) para enlaces naturales y prensa/menciones.
- **>180 días (Marca medio consolidada):** comunidad activa, patrocinios puntuales transparentes (solo con inventario medido y afinidad), expansión selectiva de `/en/` en TrabajaIA y ampliación de categorías ganadoras en Gangaka.

---

## 3. SEO + Google Discover: checklist técnico y editorial priorizado

| Prioridad | Área | Acción concreta | Gangaka | TrabajaIA |
| --- | --- | --- | --- | --- |
| **P0** | Imagen Discover | Garantizar `max-image-preview:large` (ya presente) e imagen real `>=1200px` de ancho (16:9 / 4:3) en `og:image` y portada de cada artículo nuevo | Auditar 120 imágenes en `src/assets/blog/` | Auditar 57 imágenes en `src/assets/blog/` |
| **P0** | Autoría y E-E-A-T | Mostrar autor humano/editor real, bio y enlace a metodología (`/como-verificamos/`) | **Pendiente:** pasar de `@type: Organization` a `@type: Person` en `build.py` | Ya usa `@type: Person`; reforzar bio visible |
| **P0** | Fechas honestas | `datePublished` y `dateModified` visibles y coherentes con JSON-LD | Verificar en plantillas `blog_post.html` | Verificar en `guia.html` |
| **P0** | Titulares Discover | Claros, específicos, con entidad + beneficio real; cero clickbait o exageración | Aplicar checklist en cada `news` y `listicle` | Aplicar checklist en cada guía y pulso |
| **P1** | Indexación y Sitemaps | Revisar exclusiones/duplicados en GSC; mantener `sitemap.xml` limpio. *News Sitemap:* solo crearlo si se sostiene ritmo real de noticias diarias y elegibilidad editorial | Revisar `sitemap.xml` (`xmlns:image`) | Verificar 301 `/blog` → `/guias/` (`e262ddf`) |
| **P1** | Datos estructurados | Validar con *Rich Results Test* (`Product`, `JobPosting`, `Article`, `FAQPage`, `BlogPosting`) | Sin errores de oferta caducada | Mantener `JobPosting` solo en ficha individual |
| **P1** | Core Web Vitals / Móvil | Monitorear LCP/INP/CLS reales en móvil; evitar desbordes (`a76c8f5` ya corrigió header 390px) | Revisar `/api/vitals` | Medir con PageSpeed Insights / GSC CWV |
| **P1** | Políticas anti-spam | Prohibido contenido automatizado masivo sin valor ni edición humana (*scaled content abuse*) | Mantener verificación de precio | Mantener verificación de vacante y país |

**Qué revisar en GSC → Discover (cadencia semanal, lunes):**
1. Impresiones, clics y CTR por URL (identificar qué tema/imagen/titular despierta tracción).
2. Ciclo de vida típico del pico (24–72 h) para decidir cuándo actualizar o producir seguimiento.
3. Páginas con muchas impresiones y CTR bajo → revisar titular e imagen (sin caer en clickbait).

---

## 4. Monetización lo antes posible (secuencia 30 / 90 / 180)

### 4.1 Por marca e intención de búsqueda

- **Gangaka (inmediato):**
  - `amazon-mx` (`tag=gangaka-20`, activo): **prioridad #1 en 0–30 días** para lograr **3 ventas calificadas en 180 días** (requisito verificado en `data/stores.json`).
  - `mercadolibre-mx` (activo): alternativa local para productos sin stock o mejor precio en ML (comisión y condiciones registradas en `data/stores.json`).
  - `aliexpress` (activo): gadgets/audio económico con envío a LATAM (tarifa por producto consultada en panel Portals).
  - `amazon-us` (`pending-link`, requiere cuenta + W-8BEN) y `eneba` (`pending-link`, diferido hasta tener tráfico): activar en 31–180 días según demanda real.
- **TrabajaIA (inmediato):**
  - 7 plataformas con `referral_url` activo en `data/platforms.json`: `mercor`, `alignerr`, `micro1`, `terac`, `begun`, `anyoneai`, `ypai`.
  - **Monetización cruzada:** enlazar guías de equipo/setup remoto (`/requisitos-equipo-entrenamiento-ia/`) a fichas verificadas de Gangaka.
  - **Opciones futuras (solo 91–180 días y con condiciones verificadas):** cursos/preparación de inglés, herramientas IA/productividad, VPN o fintech para cobros internacionales (Payoneer, Wise, Airtm) — **comisiones y requisitos: `[Por verificar en programa oficial]`**.

### 4.2 Criterios de selección, transparencia y UX

- **Divulgación clara:** mantener aviso visible de enlaces de afiliados/referidos en fichas, comparativas y footer.
- **Dónde colocar CTAs sin dañar UX/SEO:** bloque resumen arriba del pliegue en comparativas (sin tapar el contenido en móvil), caja contextual "Dónde comprar" / "Postular" tras explicar pros/contras, y tabla comparativa con CTA limpio (nunca pop-ups intrusivos).
- **Lead magnets / Newsletter:** guía PDF/checklist gratuita ("Checklist para aprobar tu primera prueba de IA" / "Radar semanal de bajadas reales") → captura en Buttondown + canal de Telegram.
- **Patrocinios:** solo >90–180 días con audiencia verificada, afinidad editorial total y etiqueta explícita de contenido patrocinado.

### 4.3 Experimentos A/B prioritarios (medidos con `/api/clicks`)

1. Copy de botón CTA ("Ver precio en Amazon MX" vs "Comprobar oferta verificada hoy").
2. Posición del bloque CTA (solo al final vs caja resumen arriba + cierre).
3. Orden de tabla comparativa (por precio/paga vs por "Mejor opción calidad/precio").

---

## 5. Automatización Pareto (20% que da 80% del valor)

**Automatizar (alto impacto, bajo esfuerzo):**
1. **Radar de oportunidades:** `poll_prices.py` (Gangaka) y `daily_pipeline.py` (TrabajaIA).
2. **Briefs editoriales automáticos:** detectar productos con bajada real o plataformas con vacantes nuevas/alta demanda.
3. **Estandarización de imágenes:** `standardize_product_image.py` + verificación de ancho `>=1200px` para OG/Discover.
4. **Cola de frescura evergreen:** `maintenance_queue.py` (Gangaka) y `reverify_roles.py` (TrabajaIA).
5. **Publicación e indexación rápida:** `build.py` + `indexnow.py` + `seo_gates.py`.
6. **Alertas de enlaces/afiliados rotos:** `auditoria_referidos.py` y validación de `referral_url`.
7. **Resúmenes semanales de KPIs y distribución:** `digest_telegram.py` y `digest_semanal.py`.

**NO automatizar (guardarraíles editoriales y de cumplimiento):**
- Veredicto final ("vale la pena" / "evítalo") y comparativas sin criterio humano.
- Afirmaciones de precio, disponibilidad, paga o elegibilidad sin verificación contra fuente viva.
- Titulares orientados a Discover (requieren revisión humana anti-clickbait).
- Publicación automática sin QA editorial/técnico.
- Reseñas simuladas o experiencias ficticias.

---

## 6. KPIs, tablero y reglas de decisión

| Marca / Ámbito | KPI | Definición / Fuente | Frecuencia | Baseline | Meta (hipótesis condicional) |
| --- | --- | --- | --- | --- | --- |
| **Gangaka (Norte)** | Clics salientes afiliados calificados | `/api/clicks` + paneles afiliados | Semanal | `[Por capturar]` | 3+ ventas calificadas en Amazon MX (≤180 d); crecer tendencia mensual vs baseline |
| **TrabajaIA (Norte)** | Clics salientes a plataformas con referido | `/api/clicks` (`COMUNIDAD_KV`) | Semanal | `[Por capturar]` | Incremento sostenido mensual sobre baseline en las 7 plataformas activas |
| **Ambas** | Piezas publicadas y actualizadas | Conteo en repo (`git log`) | Semanal | Verificado (sección 1) | Cumplir cadencia de la tabla 2.4 |
| **Ambas** | Páginas indexadas | GSC → *Indexación* | Semanal | `[Por capturar]` | ≥85% de URLs del sitemap indexadas sin errores críticos |
| **Ambas** | Impresiones, clics y CTR Search | GSC → *Rendimiento* | Semanal | `[Por capturar]` | Tendencia creciente a 30/90/180 d frente a baseline |
| **Ambas** | Impresiones, clics y CTR Discover | GSC → *Discover* | Semanal | `[Por capturar]` | Validar elegibilidad y detectar primeros picos sostenibles |
| **Ambas** | Sesiones y CWV móvil | Cloudflare/GA4 + `/api/vitals` | Semanal | `[Por capturar]` | Mantener LCP/INP/CLS en rango saludable |
| **Ambas** | Suscriptores newsletter / Telegram | Buttondown + Telegram | Quincenal | `[Por capturar]` | Crecimiento neto positivo cada mes |
| **Ambas** | Ingresos reales, conversiones, RPM/EPC | Paneles oficiales de afiliados | Mensual | `[Por capturar]` | Solo reportar con datos reales verificados |

**Reglas de decisión:**
- **Seguir / escalar:** línea editorial o comparativa con impresiones crecientes en GSC/Discover **y** CTR de clics salientes por encima del promedio del sitio.
- **Pivotar:** impresiones altas pero bajo CTR → iterar titular, meta e imagen; clics altos al sitio pero pocos clics salientes → revisar intención de búsqueda y ubicación/copy de CTAs.
- **Detener:** temas que tras 90 días no generan impresiones ni clics salientes, o programas de afiliado que incumplen pagos/políticas o no convierten con tráfico relevante.

---

## 7. Riesgos, mitigación, backlog priorizado y próximos 10 pasos

### 7.1 Matriz de riesgos

| Riesgo | Impacto | Mitigación concreta |
| --- | --- | --- |
| Dependencia de Google Discover / cambios de algoritmo | Alto | Construir búsqueda evergreen + audiencia propia (Telegram + Buttondown) |
| Contenido IA percibido como baja calidad | Alto | Edición humana obligatoria, verificación viva de datos, autoría `Person` y valor original |
| Afiliados que no convierten o cierran cuenta | Alto | Priorizar 3 ventas calificadas en Amazon MX; diversificar entre ML, AliExpress y 7 plataformas |
| Canibalización entre guías/comparativas | Medio | Mapa claro de intención por URL + consolidar y redirigir 301 duplicados |
| Capacidad editorial limitada | Medio | Cadencia realista (sección 2.4) + automatización Pareto |
| Derechos de imagen | Medio | Solo fotos propias, con permiso/prensa o generadas/gráficos editoriales sin marca ajena |
| Privacidad y consentimiento | Bajo/Medio | Mantener `/privacidad/`, cookies mínimas y no recopilar datos innecesarios |
| Daño reputacional por oferta falsa o plataforma dudosa | Alto | Detector de caídas falsas + perfiles de legitimidad + política de correcciones |

### 7.2 Backlog priorizado (Impacto / Esfuerzo)

1. **Alto impacto / Bajo esfuerzo (hacer ya):** capturar baselines GSC/Discover/Analytics/KV; cambiar `author` a `@type: Person` en Gangaka; auditar imágenes `>=1200px` en top 20 URLs; enlazar guías de equipo de TrabajaIA a fichas Gangaka.
2. **Alto impacto / Esfuerzo medio (31–90 d):** ejecutar experimentos A/B de CTAs; activar newsletter Buttondown con ritmo fijo; crear `.github/workflows/` equivalente en Gangaka si aplica; escalar comparativas.
3. **Impacto medio / Esfuerzo medio (91–180 d):** activar `amazon-us` (W-8BEN) y `eneba` (si hay tráfico); ampliar `/en/` selectivo en TrabajaIA; explorar afiliados fintech/cursos verificados.

### 7.3 Próximos 10 pasos inmediatos

1. Capturar baseline real (28 días) en Google Search Console (Search + Discover) para `gangaka.com` y `trabajaia.com`.
2. Exportar el baseline actual de `/api/clicks` (`COMUNIDAD_KV`) y `/api/vitals` en ambas marcas.
3. Revisar en Amazon Associates MX el contador y fecha límite de las **3 ventas calificadas** (`gangaka-20`).
4. Actualizar `author` en `scripts/build.py` de Gangaka de `@type: Organization` a `@type: Person` (editor real + bio).
5. Auditar que los 10 artículos/comparativas con más potencial en cada sitio tengan imagen `>=1200px` y titular estilo Xataka sin clickbait.
6. Verificar el funcionamiento del redirect 301 `/blog` → `/guias/` en producción (`trabajaia.com`).
7. Enlazar las guías de equipo remoto de TrabajaIA hacia las fichas verificadas de Gangaka (`data/gangaka_snapshot.json`).
8. Definir el primer experimento A/B de copy/ubicación de CTA en las 3 comparativas principales de cada marca.
9. Activar o confirmar la cadencia semanal del digest de Telegram y newsletter Buttondown.
10. Programar una revisión semanal fija (lunes, 20 min) usando la tabla de KPIs y reglas de decisión de la sección 6.

---

## 8. Seguimiento de ejecución — Fase 0–30 días (2026-12-24)

### 8.1 Rondas completadas (commit + push a `master`, sin deploy)

| Ronda | Repo | Cambio | Commit | Verificación |
| --- | --- | --- | --- | --- |
| **1** | `JCassiel/gangaka` | E-E-A-T: `author` en JSON-LD (`BlogPosting`/`NewsArticle`) cambiado de `@type: Organization` a `@type: Person` (`Cassiel`, URL `/como-verificamos/`) + bloque visible `.author-bio` con divulgación de afiliados en `src/templates/blog_post.html` y `src/styles/main.css` + `tests/test_eeat_discover.py`. | `53d0366` | `python3 scripts/build.py` (579 páginas), `pytest tests/test_eeat_discover.py` (2 passed) |
| **2** | `JCassiel/empleos-ia-latam` | E-E-A-T: bloque visible `.author-bio` con enlace a `/como-verificamos/` y divulgación de referidos en `src/templates/guia.html` (ES) y `src/templates/en/guia.html` (EN) + `src/styles/main.css` + `tests/test_eeat_discover.py` (incluye verificación de enlace `https://gangaka.com/setup-remoto/` en `setup-remoto-para-entrenar-ia.html`). | `6a1c918` | `python3 scripts/build.py` (604 páginas), `pytest tests/test_eeat_discover.py` (3 passed), `tests/test_blog.py` (25 passed) |
| **3** | `JCassiel/gangaka` | Contenido Discover: nueva guía `data/posts/guia-audifonos-anc-trabajo-remoto-mexico-2026.md` (`/blog/guia-audifonos-anc-trabajo-remoto-mexico-2026/`) con precios verificados de `data/products.json` (Baseus EP10 Pro ANC, Anker Soundcore Space One, Baseus Bowie MH1, Sony WH-1000XM5) e imagen `>=1200px`. | `2b48922` | `python3 scripts/build.py` (580 páginas, 262 posts), `pytest tests/test_eeat_discover.py` (2 passed) |
| **4** | `JCassiel/empleos-ia-latam` | Contenido Discover (paridad ES/EN): nueva guía `data/posts/plataformas-entrenamiento-ia-referido-activo-2026.md` y `data/posts_en/plataformas-entrenamiento-ia-referido-activo-2026.md` (`/guias/plataformas-entrenamiento-ia-referido-activo-2026.html` y `/en/guides/plataformas-entrenamiento-ia-referido-activo-2026.html`) con conteo real de vacantes abiertas de las 7 plataformas con referido activo (`alignerr: 42`, `anyoneai: 36`, `mercor: 21`, `terac: 12`, `ypai: 9`, `micro1: 2`, `begun: 0`) e imagen `>=1200px`. | `ff8042e` | Build + tests en curso (`task-115`) |

### 8.2 Auditoría real de imágenes (`src/assets/blog/`)

| Repo | Total imágenes | `>= 1200px` ancho | `< 1200px` ancho | Acción recomendada |
| --- | ---: | ---: | ---: | --- |
| `JCassiel/gangaka` | 119 | 119 | 0 | Cumple requisito de ancho Discover en `src/assets/blog/`. |
| `JCassiel/empleos-ia-latam` | 56 | 23 | 33 | Regenerar/reescalar en fase 0–30 o 31–90 las 33 portadas `<1200px` (priorizando las de mayor tráfico en GSC). |

### 8.3 Pendientes bloqueados (requieren credenciales, paneles externos o acción de Manolo)

1. **Baselines de GSC (Search + Discover):** acceso a Google Search Console de `gangaka.com` y `trabajaia.com` → exportar últimos 28 días.
2. **Baselines de analítica / Worker KV (`/api/clicks`, `/api/vitals`):** exportación desde Cloudflare/GA4/KV en producción.
3. **Amazon Associates MX (`gangaka-20`):** revisar en el panel oficial el contador y fecha límite de las **3 ventas calificadas**.
4. **Verificación en vivo del redirect 301 `/blog` → `/guias/`** en `trabajaia.com` tras deploy.
5. **Envíos de Telegram / newsletter Buttondown y despliegue a producción:** no se ejecutan desde este entorno; Manolo despliega.

### 8.4 Qué queda para fases 31–90 y 91–180

- **31–90 días:** escalar cadencia de comparativas/guías evergreen, reescalar las 33 imágenes `<1200px` en TrabajaIA, ejecutar experimentos A/B de CTAs (`/api/clicks`), activar ritmo fijo de Buttondown, evaluar `amazon-us` (W-8BEN).
- **91–180 días:** activar `eneba` si el tráfico gaming lo justifica, ampliar `/en/` selectivo, explorar afiliados complementarios verificados y publicar informes propios trimestrales.

