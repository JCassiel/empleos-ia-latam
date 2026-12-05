# Diseño de Arquitectura ETL: TrabajaIA (empleos-ia-latam) + Gangaka (gangaka)

> Diseño generado con Gemini 4 Hydrogen (esfuerzo Alto) el 5 dic 2026, verificado por Manolo antes de guardarlo. Correcciones aplicadas sobre el borrador: el id de plataforma es `outlier` (no `outlier-ai`); build.py genera `site/` (no `dist/` ni `public/`); en TrabajaIA no existe un `update_rates.py` separado — la lógica equivalente es la función `update_rates()` dentro de `scripts/sync_vacancies.py`.

Este documento define la arquitectura ETL unificada para automatizar la extracción, validación, actualización y despliegue de TrabajaIA y Gangaka sobre su infraestructura actual (JSON versionado en GitHub + scripts Python + pytest + Cloudflare Pages), respetando explícitamente los bloqueos técnicos de las fuentes y manteniendo una frontera clara entre lo que ejecuta el sistema ([PIPELINE]) y lo que requiere intervención humana en navegador ([PERSONA]).

## 1. Arquitectura por Capas

### Diagrama de Arquitectura (Flujo Unificado)

```
+-----------------------------------------------------------------------------------+
| CAPA 1: EXTRACTORES POR FUENTE                                                    |
|                                                                                   |
|  [A] Fuentes Automatizables [PIPELINE]       [B] Fuentes Bloqueadas / JS / Login  |
|  - TrabajaIA: páginas públicas estáticas,        - Mercado Libre (403 en VM)      |
|    feeds/ATS públicos sin login, rates.json      - Amazon (anti-bot / CAPTCHA)    |
|  - Gangaka: itad.py, update_rates.py,            - Plataformas IA tras login/SPA  |
|    fuentes públicas sin bloqueo                  - Precios finales en checkout    |
|                 |                                                |                |
|                 v                                                v                |
|  scripts/ingest.py / itad.py / update_rates.py    scripts/maintenance_queue.py    |
|                 |                                 (genera cola priorizada por tier)|
+-----------------|------------------------------------------------|----------------+
                  |                                                |
                  |                                                v
                  |                                 +-------------------------------+
                  |                                 | CARRIL HUMANO [PERSONA]       |
                  |                                 | Abre URLs de la cola en       |
                  |                                 | navegador con sesión activa y |
                  |                                 | registra resultado en archivo |
                  |                                 | de revisión humana            |
                  |                                 +-------------------------------+
                  |                                                |
                  +-----------------------+------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 2: STAGING (Datos crudos estandarizados, aislados de producción) [PIPELINE]  |
|  - TrabajaIA: staging/roles_candidates.json + staging/human_review_roles.json     |
|  - Gangaka:   staging/prices_candidates.json + staging/human_review_prices.json   |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 3: NORMALIZACIÓN AL ESQUEMA JSON [PIPELINE]                                  |
|  - scripts/normalize_dedupe.py                                                    |
|  - Limpieza de strings, monedas a formato estándar, fechas ISO-8601 UTC,          |
|    resolución de claves naturales y mapeo al contrato de data/*.json              |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 4: DEDUPE Y DETECCIÓN DE CAMBIOS (CDC sobre JSON) [PIPELINE]                 |
|  - Compara staging normalizado vs. snapshot actual en data/*.json                 |
|  - Clasifica cada registro: NO_OP | INSERT | UPDATED | CLOSED / UNAVAILABLE       |
|  - Garantiza idempotencia: si no hay cambios efectivos, detiene el flujo sin commit|
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 5: VALIDACIÓN Y QUALITY GATE (Bloqueante antes de escribir/desplegar)        |
|  - scripts/validate_gate.py + pytest (320+ tests, incluyendo tests/test_sync.py)  |
|  - Valida esquemas, integridad referencial, rangos de precios/tarifas y no-regresión|
|  - SI FALLA -> ABORTA (no toca producción, no hace commit, no despliega)          |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 6: CARGA ATÓMICA Y CONTROL DE VERSIONES [PIPELINE]                           |
|  - Escritura atómica (.tmp -> rename) en data/roles.json, data/platforms.json,    |
|    data/rates.json (TrabajaIA) y products.json, price_history.json (Gangaka)      |
|  - git diff --exit-code -> si hay cambios válidos: git commit con resumen de diff |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 7: BUILD + DEPLOY + VERIFICACIÓN EN VIVO [PIPELINE]                          |
|  1. scripts/build.py (genera site/ estático)                                      |
|  2. Deploy a Cloudflare Pages (empleos-ia-latam / gangaka)                        |
|  3. scripts/deploy_verify.py (HTTP 200, JSON/HTML actualizado, assets clave)       |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| CAPA 8: LOGS, AUDITORÍA Y ALERTAS [PIPELINE]                                      |
|  - logs/runs/YYYY-MM-DDTHH-MM-SSZ.jsonl (métricas por capa, diffs, errores)       |
|  - Resumen accionable para [PERSONA]: qué cambió, qué falló, qué quedó en cola   |
+-----------------------------------------------------------------------------------+
```

### Descripción Detallada de las 8 Capas y Responsables

| Capa | Archivo(s) Principal(es) | Responsable | Qué hace y por qué existe |
|---|---|---|---|
| 1. Extractores por fuente | scripts/ingest.py, scripts/reverify_roles.py, scripts/itad.py, scripts/update_rates.py, scripts/maintenance_queue.py | [PIPELINE] (extracción viable + generación de cola) + [PERSONA] (navegador con sesión) | Separa la recolección de datos de la lógica de negocio. Cada conector sabe hablar con una sola fuente o preparar una tarea de verificación humana. |
| 2. Staging | staging/*.json (en cada repo) | [PIPELINE] + [PERSONA] | Zona de aterrizaje intermedia. Ningún extractor escribe directo en data/roles.json ni products.json. Permite inspeccionar, reintentar y combinar datos automáticos con verificaciones humanas sin corromper producción. |
| 3. Normalización | scripts/normalize_dedupe.py | [PIPELINE] | Convierte entradas heterogéneas (HTML raspado, salida de itad.py, captura manual del navegador) a tipos de datos estrictos: precios numéricos limpios, monedas ISO, fechas UTC ISO-8601 y slugs canónicos. |
| 4. Dedupe y detección de cambios | scripts/normalize_dedupe.py | [PIPELINE] | Compara el lote normalizado contra el estado vigente en el repo. Detecta registros sin cambio (NO_OP), altas (INSERT), modificaciones reales (UPDATED) y bajas (CLOSED/UNAVAILABLE), asegurando idempotencia. |
| 5. Validación (Quality Gate) | scripts/validate_gate.py, pytest, tests/test_sync.py | [PIPELINE] | Corrige la brecha crítica actual. Ejecuta validaciones de contrato de datos e integridad referencial seguidas de toda la suite pytest antes de confirmar cambios o desplegar. |
| 6. Carga y Git | scripts/run_pipeline.py | [PIPELINE] | Escribe los JSON finales de forma atómica (archivo temporal + reemplazo) y ejecuta git commit únicamente cuando existen cambios validados. |
| 7. Build, Deploy y Verificación en vivo | scripts/build.py, Cloudflare Pages CLI/Git deploy, scripts/deploy_verify.py | [PIPELINE] | Compila los archivos estáticos, publica en Cloudflare Pages y ejecuta una sonda HTTP contra la URL pública para confirmar que la versión desplegada refleja el nuevo estado. |
| 8. Logs y Alertas | logs/runs/*.jsonl, logs/latest_summary.md | [PIPELINE] (genera) + [PERSONA] (revisa alertas/colas) | Registra métricas deterministas por corrida (extraídos, normalizados, descartados, diffs, duración, estado de pytest y deploy) y emite alerta inmediata si un extractor o test falla. |

### Orden de Ejecución Operativo

Corrida programada diaria de TrabajaIA (~09:07 CST) — [PIPELINE]: update_rates -> ingest.py + reverify_roles.py -> staging/roles_candidates.json + actualización de staging/human_review_roles.json -> normalize_dedupe.py -> validate_gate.py + pytest -> carga en data/*.json -> git commit -> build.py -> deploy a Cloudflare Pages (empleos-ia-latam) -> deploy_verify.py -> escritura de log y reporte de pendientes humanos.

Revisión humana de TrabajaIA (asíncrona, cuando haya ítems en cola) — [PERSONA] -> [PIPELINE]: [PERSONA] revisa en navegador las plataformas marcadas en staging/human_review_roles.json (solo las vencidas o señaladas con cambio) y marca estado/tarifa -> dispara scripts/run_pipeline.py --from-staging ([PIPELINE]), que normaliza, corre pytest, commitea, construye y despliega.

Corrida programada de Gangaka por tiers — [PIPELINE] -> [PERSONA] -> [PIPELINE]:

Paso A ([PIPELINE]): update_rates.py + itad.py + poll_prices.py (solo fuentes públicas accesibles sin bloqueo) -> staging/prices_candidates.json -> maintenance_queue.py genera staging/human_review_prices.json ordenado por prioridad de tier (Tier 1 diario/alta rotación, Tier 2/3 menor frecuencia).

Paso B ([PERSONA]): Abre las URLs priorizadas de Mercado Libre y Amazon en su navegador con sesión, verifica precio final en checkout/disponibilidad y actualiza staging/human_review_prices.json.

Paso C ([PIPELINE]): Ejecuta scripts/run_pipeline.py --from-staging -> normalize_dedupe.py -> validate_gate.py + pytest -> actualiza products.json y price_history.json -> git commit -> build.py -> deploy a Cloudflare Pages (gangaka) -> deploy_verify.py.

## 2. Estrategia por Fuente: Qué se Automatiza Hoy, Qué No y Por Qué

### Tabla Maestra de Fuentes

| Proyecto | Fuente / Conector | Clasificación | Bloqueador Técnico Real | Ruta Concreta de Operación | Frecuencia | Responsable |
|---|---|---|---|---|---|---|
| TrabajaIA | Páginas públicas estáticas / sitemaps / ATS públicos sin login de plataformas de IA | AUTOMATIZABLE | Ninguno mientras mantengan HTML/JSON público sin desafío anti-bot ni sesión | ingest.py + reverify_roles.py descargan HTML/JSON, extraen títulos/tarifas/URLs y comparan hash/contenido hacia staging/ | Diaria (~09:07) | [PIPELINE] |
| TrabajaIA | Plataformas de IA con SPA pesada en JS o listados detrás de login / portal de postulantes | SEMI-AUTOMATIZABLE CON COMPROBACIÓN HUMANA | Sin API pública; requieren sesión autenticada o ejecución de navegador real para ver vacantes disponibles en LATAM | reverify_roles.py calcula qué plataformas vencieron su ventana de frescura (last_verified_at), las encola en staging/human_review_roles.json; [PERSONA] verifica en navegador con sesión | Según vencimiento de cada plataforma | [PIPELINE] (cola) + [PERSONA] (verificación) |
| TrabajaIA | Plataformas con onboarding cerrado, lista de espera privada o KYC previo a ver proyectos | NO AUTOMATIZABLE POR AHORA | Acceso restringido a cuentas aprobadas manualmente; imposibilidad de inspección sin cuenta verificada | Se registra en data/platforms.json como plataforma verificada manual; solo se actualiza cuando [PERSONA] detecta apertura | Bajo demanda | [PERSONA] |
| TrabajaIA & Gangaka | Fuente de tipos de cambio (data/rates.json / rates.json) | AUTOMATIZABLE | Ninguno (endpoint público estable de tasas FX) | update_rates.py consulta tasas, valida variación razonable vs. tasa previa y escribe rates.json vía staging/validación | Diaria antes del build | [PIPELINE] |
| Gangaka | Fuente conectada por scripts/itad.py | AUTOMATIZABLE | Ninguno dentro de los límites de tasa de la fuente | itad.py consulta precios/mínimos históricos y deposita candidatos en staging/prices_candidates.json | Diaria / por tier | [PIPELINE] |
| Gangaka | Mercado Libre (fichas de producto y precios finales) | SEMI-AUTOMATIZABLE CON COMPROBACIÓN HUMANA (NO AUTOMATIZABLE directo desde VM) | La API pública devuelve HTTP 403 desde la IP de la VM; el scraping directo dispara bloqueos | maintenance_queue.py selecciona los productos de Mercado Libre que tocan por tier y genera lote ordenado en staging/human_review_prices.json; [PERSONA] confirma precio vigente en navegador con sesión | Por tiers (Tier 1 -> Tier N) | [PIPELINE] (prioriza/ingesta) + [PERSONA] (navegador) |
| Gangaka | Amazon (fichas de producto, cupones y precio en carrito/checkout) | SEMI-AUTOMATIZABLE CON COMPROBACIÓN HUMANA (NO AUTOMATIZABLE directo desde VM) | Bloqueo activo a navegación automatizada (CAPTCHA, detección de headless/datacenter) y precios condicionados a sesión/cupones | maintenance_queue.py agrupa URLs de Amazon vencidas por tier; [PERSONA] verifica precio real en navegador con sesión y captura el valor confirmado en staging | Por tiers (Tier 1 -> Tier N) | [PIPELINE] (prioriza/ingesta) + [PERSONA] (navegador) |
| Gangaka | Tiendas con precio final visible solo en checkout tras aplicar cupón o código promocional | NO AUTOMATIZABLE POR AHORA | Requiere sesión de usuario, selección de dirección de envío y simulación de pago/cupón | Marcado con requires_checkout_check: true en products.json; [PERSONA] lo verifica manualmente antes de publicar oferta destacada | Antes de publicar / Tier 1 | [PERSONA] |
| TrabajaIA & Gangaka | URLs de producción en Cloudflare Pages (empleos-ia-latam y gangaka) | AUTOMATIZABLE | Ninguno | deploy_verify.py realiza peticiones HTTP GET post-deploy verificando código 200, presencia de roles/productos clave y fecha de actualización | En cada deploy | [PIPELINE] |

### Desglose Operativo por Tipo de Bloqueador

**Mercado Libre (403 en VM):** Por qué no se automatiza desde la VM: Los rangos IP de proveedores cloud/VM están bloqueados a nivel WAF/API (403 Forbidden). Insistir con retries agresivos o headless browsers en la VM solo consume tiempo y genera fallos ruidosos. Ruta concreta: El pipeline nunca intenta golpear Mercado Libre desde la VM. En su lugar, maintenance_queue.py calcula exactamente qué productos de Mercado Libre vencieron según su tier y exporta un archivo ligero (staging/human_review_prices.json) con URL, último precio registrado y mínimo histórico. [PERSONA] abre el lote en su navegador local con sesión, anota únicamente los precios que cambiaron o confirma ok: true, y corre el comando de ingesta.

**Amazon (bloqueo de navegación automatizada):** Por qué no se automatiza desde la VM: Detección de automatización (CAPTCHAs, respuestas degradadas sin buy-box) y descuentos aplicables solo en sesión (cupones de casilla). Ruta concreta: Mismo patrón que Mercado Libre: cero scraping desde la VM; priorización automática por tiers desde maintenance_queue.py y captura humana asistida en staging/human_review_prices.json antes de publicar.

**Plataformas de IA sin API pública (22 plataformas en TrabajaIA):** Por qué se divide en dos carriles: Algunas plataformas publican vacantes en páginas HTML estáticas o tableros públicos accesibles sin login (AUTOMATIZABLE), mientras que otras ocultan los proyectos activos detrás de inicio de sesión o renderizado JS complejo (SEMI-AUTOMATIZABLE / NO AUTOMATIZABLE POR AHORA). Ruta concreta: Cada plataforma en data/platforms.json declara su ingestion_mode (auto_html, human_session, manual_only) y su reverify_interval_hours. ingest.py y reverify_roles.py procesan automáticamente las auto_html y generan la lista exacta de plataformas human_session cuyo intervalo venció.

**Páginas tras login / JS / checkout:** Por qué no se automatiza por ahora: Automatizar sesiones autenticadas con cookies exportadas o navegadores instrumentados en servidor rompe términos de servicio, caduca constantemente por 2FA/expiración de tokens y requiere mantenimiento superior al ahorro de tiempo. Ruta concreta: Permanecen explícitamente bajo responsabilidad de [PERSONA], pero el pipeline elimina la carga mental de recordar qué revisar y cuándo, entregando una cola ordenada y validando automáticamente los datos una vez capturados.

## 3. Esquema de Staging y Reglas de Normalización / Dedupe

### Estructura de Archivos en Ambos Repositorios

```
repo/
├── data/                         # FUENTE DE VERDAD DE PRODUCCIÓN (solo escrita por Capa 6)
│   ├── roles.json                # (TrabajaIA)
│   ├── platforms.json            # (TrabajaIA)
│   ├── rates.json                # (TrabajaIA / Gangaka)
│   ├── products.json             # (Gangaka)
│   └── price_history.json        # (Gangaka)
├── staging/                      # ZONA INTERMEDIA (aislada, inspeccionable, reejecutable)
│   ├── roles_candidates.json     # (TrabajaIA - salida de extractores automáticos)
│   ├── human_review_roles.json   # (TrabajaIA - cola ida/vuelta con navegador)
│   ├── prices_candidates.json    # (Gangaka - salida de itad.py / poll_prices.py)
│   └── human_review_prices.json  # (Gangaka - cola ida/vuelta por tiers)
├── logs/
│   ├── runs/                     # Logs estructurados JSONL por ejecución
│   └── latest_summary.md         # Reporte legible del último ciclo
├── scripts/
└── tests/
```

### Contrato de Staging: TrabajaIA (staging/roles_candidates.json)

```json
{
  "run_id": "2026-12-06T09:07:00Z",
  "source_type": "auto_extractor",
  "records": [
    {
      "natural_key": "outlier::generalist-ai-trainer-es",
      "platform_id": "outlier",
      "source_url": "https://...",
      "title_raw": "Generalist AI Trainer (Spanish - LATAM)",
      "pay_min_raw": "15",
      "pay_max_raw": "25",
      "pay_currency": "USD",
      "pay_unit": "hour",
      "status_observed": "open",
      "verification_method": "auto_http",
      "observed_at": "2026-12-06T09:07:14Z",
      "content_hash": "sha256:9f86d081..."
    }
  ]
}
```

### Contrato de Staging: Gangaka (staging/prices_candidates.json y staging/human_review_prices.json)

```json
{
  "run_id": "2026-12-06T14:00:00Z",
  "tier": 1,
  "records": [
    {
      "product_id": "ugreen-nexode-130w",
      "store_id": "mercado-libre",
      "source_url": "https://...",
      "tier": 1,
      "price_observed": 1282.56,
      "original_price_observed": 1899.00,
      "currency": "MXN",
      "in_stock": true,
      "is_checkout_verified": true,
      "verification_method": "human_browser",
      "observed_at": "2026-12-06T14:18:00Z",
      "notes": "Cupón aplicado en carrito"
    }
  ]
}
```

### Claves Naturales y Reglas de Identidad

TrabajaIA (data/roles.json): Clave natural primaria: role_id determinista construido como &lt;platform_id&gt;::&lt;normalized_role_slug&gt; (ej. mercor::bilingual-data-annotator). Clave secundaria de respaldo (para detectar renombrados leves): (platform_id, canonical_apply_url) sin parámetros UTM/tracking.

Gangaka (products.json y price_history.json): Clave natural de producto: product_id (slug inmutable del producto en products.json). Clave natural de punto histórico: (product_id, date_yyyy_mm_dd) en price_history.json (máximo un punto consolidado por día para evitar inflación del historial si se corre varias veces el mismo día).

### Reglas Deterministas de Clasificación (Dedupe, Cambio y Baja)

| Evento | Condición Exacta en scripts/normalize_dedupe.py | Acción sobre Producción (data/*.json) |
|---|---|---|
| Duplicado (NO_OP) | La natural_key ya existe en producción y ninguno de los campos materiales cambió (title, pay_min, pay_max, status en TrabajaIA; current_price, original_price, in_stock en Gangaka). | No crea registro nuevo. Actualiza únicamente metadatos internos de control (last_checked_at) si el policy de commit lo permite, o se ignora por completo si no hubo ningún cambio material en todo el lote (evita commits vacíos). |
| Alta (INSERT) | La natural_key no existe en producción (ni coincide por canonical_apply_url), pasa validación de esquema y platform_id/store_id existe en el catálogo maestro. | Inserta nuevo objeto en data/roles.json o products.json con created_at = observed_at y last_verified_at = observed_at. |
| Cambio (UPDATED) | La natural_key existe y difiere al menos un campo material: TrabajaIA: cambio en pay_min, pay_max, pay_unit, apply_url o reapertura (closed -> open). Gangaka: diferencia absoluta en current_price mayor a $0.01, cambio en in_stock, o nuevo mínimo histórico (current_price &lt; historical_low). | Actualiza el registro existente, conserva created_at, actualiza updated_at = observed_at y, en Gangaka, inserta o actualiza el punto del día en price_history.json recalculando el mínimo histórico. |
| Baja / Cierre (CLOSED / UNAVAILABLE) | TrabajaIA: una vacante auto_html desaparece de su fuente o devuelve 404/410 durante 2 corridas consecutivas (missing_streak &gt;= 2), o [PERSONA] la marca closed en human_review_roles.json (missing_streak = 1 inmediato). Gangaka: producto marcado in_stock: false tras verificación humana o fuera de inventario confirmado. | Nunca borra el registro del JSON (evita enlaces rotos y conserva trazabilidad). Cambia status a "closed" (TrabajaIA) o in_stock: false (Gangaka) y registra closed_at = observed_at. |

Nota sobre la regla missing_streak &gt;= 2 en TrabajaIA: Previene que un fallo temporal de red o mantenimiento breve de una página marque falsamente como cerradas vacantes activas.

### Manejo Estricto de Precios, Tarifas, Fechas e Idempotencia

Precios y Tarifas: Se almacenan siempre como float redondeado a 2 decimales (round(val, 2)), nunca como strings formateados ("$1,282.56" solo se genera en plantilla/frontend o campo de presentación). En TrabajaIA, si una plataforma publica tarifa fija ($20/hr), se normaliza a pay_min: 20.0, pay_max: 20.0. Si publica "up to $40/hr", se normaliza a pay_min: null, pay_max: 40.0 (nunca se inventa un mínimo). En Gangaka, la conversión a moneda local en cliente usa exclusivamente rates.json validado; products.json conserva la moneda base nativa (MXN o USD) explícita en el campo currency.

Fechas: Todos los timestamps internos usan ISO-8601 en UTC (YYYY-MM-DDTHH:MM:SSZ). Los puntos diarios de price_history.json y rates.json usan fecha calendario explícita (YYYY-MM-DD) junto con updated_at en UTC.

Idempotencia: Ejecutar normalize_dedupe.py + validate_gate.py + build.py dos o diez veces seguidas sobre el mismo contenido de staging/ produce exactamente byte por byte los mismos archivos en data/ y site/. Antes de hacer git commit, run_pipeline.py ejecuta git status --porcelain data/ products.json price_history.json rates.json. Si la salida está vacía, el pipeline termina en estado SUCCESS_NO_CHANGES sin crear commits innecesarios ni disparar deploys redundantes.

## 4. Cómo Encajan los Scripts Actuales (Inventario y Refactorización)

### Tabla de Disposición de Scripts

| Script / Archivo Actual | Proyecto | Acción | Rol en la Nueva Arquitectura |
|---|---|---|---|
| scripts/sync_vacancies.py | TrabajaIA | REESCRIBIR / DIVIDIR | Deja de hacer todo en monolito (extraer + escribir JSON + commitear + desplegar sin tests). Pasa a ser el entrypoint orquestador de TrabajaIA que invoca capas desacopladas y exige pytest en verde antes de tocar Git o Cloudflare. |
| scripts/ingest.py | TrabajaIA | REESCRIBIR PARCIALMENTE | Se mantiene como extractor de fuentes públicas automatizables, pero cambia su destino: escribe únicamente en staging/roles_candidates.json en lugar de mutar data/roles.json. |
| scripts/reverify_roles.py | TrabajaIA | REESCRIBIR PARCIALMENTE | Verifica vigencia HTTP de vacantes abiertas (auto_html), actualiza contadores missing_streak en staging y genera la lista de plataformas human_session vencidas para staging/human_review_roles.json. |
| scripts/build.py | TrabajaIA y Gangaka | REUTILIZAR TAL CUAL | Compilador estático puro: lee data/*.json (ya validados por Capa 5) y genera HTML/assets. Solo se asegura que falle con exit code != 0 si falta algún archivo JSON requerido. |
| scripts/poll_prices.py | Gangaka | REESCRIBIR PARCIALMENTE | Separa el polling automático (fuentes sin bloqueo) de la preparación de lotes por tier. Alimenta staging/prices_candidates.json y delega productos de Mercado Libre / Amazon a maintenance_queue.py. |
| scripts/update_rates.py | Gangaka | REUTILIZAR CON WRAPPER DE VALIDACIÓN | Mantiene su lógica de obtención de tipos de cambio, pero pasa por validación de rango (ej. variación diaria no absurda y fecha fresca) antes de sobrescribir rates.json. En TrabajaIA la lógica equivalente es la función update_rates() dentro de scripts/sync_vacancies.py (no existe un update_rates.py separado ahí). |
| scripts/itad.py | Gangaka | REUTILIZAR COMO EXTRACTOR PURO | Se encapsula para devolver registros estandarizados hacia staging/prices_candidates.json con manejo de timeouts y códigos de salida limpios. |
| scripts/maintenance_queue.py | Gangaka | EXPANDIR / REESCRIBIR | Se convierte en el motor central de cola Human-in-the-Loop: calcula qué productos vencieron por tier (Tier 1, Tier 2, Tier 3), exporta staging/human_review_prices.json para el navegador y reingesta las confirmaciones humanas. |
| tests/test_sync.py (y suite pytest de 320 tests) | TrabajaIA (y equivalente en Gangaka) | REUTILIZAR + AMPLIAR | Se ejecuta de forma obligatoria en Capa 5. Se conservan los 320 tests actuales y se añaden tests de contrato de staging, idempotencia, missing_streak y validación pre-deploy. |

### Scripts Nuevos a Crear (Mínimos y Específicos)

- scripts/normalize_dedupe.py (en ambos repos): Implementa Capa 3 y Capa 4: lee staging/*.json, normaliza precios/tarifas/fechas/slugs, aplica las reglas de NO_OP / INSERT / UPDATED / CLOSED contra data/*.json y escribe candidatos listos para validación.
- scripts/validate_gate.py (en ambos repos): Implementa Capa 5: valida estructura JSON, tipos de datos, ausencia de claves duplicadas, integridad referencial (role.platform_id in platforms, product.store_id in stores, consistencia entre products.json y price_history.json) y ejecuta pytest -q. Si cualquiera falla, devuelve exit code 1 y aborta.
- scripts/deploy_verify.py (en ambos repos): Implementa la verificación en vivo de Capa 7: tras el deploy en Cloudflare Pages, consulta la URL pública de producción y valida HTTP 200, presencia del marcador de versión/fecha del build y renderizado correcto de una muestra de roles/productos.
- scripts/run_pipeline.py (en ambos repos): Orquestador ligero en Python estándar (sin dependencias pesadas) que encadena las capas en orden estricto, soporta banderas --mode auto (corrida programada) y --mode from-staging (tras revisión humana en navegador), ejecuta el commit atómico y genera el log estructurado en logs/runs/.

## 5. Plan Piloto Gradual

El piloto inicia por TrabajaIA (menor fricción externa, 320 tests ya existentes y necesidad urgente de cerrar la brecha de deploy sin pytest) y continúa con Gangaka (donde el bloqueo de Mercado Libre/Amazon exige afinar primero el flujo de colas por tiers).

Nota metodológica: Dado que no se dispone de métricas históricas previas de tiempo invertido ni tasa de fallos por corrida, la Fase 0 establece la línea base real antes de fijar metas numéricas absolutas.

### Fases, Hitos, Dependencias y Criterios de Éxito

| Hito | Proyecto | Alcance Técnico | Dependencia | Criterios de Éxito Medibles |
|---|---|---|---|---|
| Hito 0: Calibración y Línea Base | TrabajaIA + Gangaka | Medir durante 5 días de operación normal: (a) minutos manuales diarios en TrabajaIA, (b) minutos manuales por lote de tiers en Gangaka, (c) número real de cambios por corrida y (d) falsos positivos de cierre. | Ninguna | Tabla de línea base documentada en logs/baseline.md con tiempos y volúmenes reales. Umbrales relativos de alerta y cadencia de tiers definidos con datos reales (A DEFINIR EN HITO 0). |
| Hito 1: Quality Gate Bloqueante + Logs | TrabajaIA | Separar sync_vacancies.py para insertar validate_gate.py + pytest (320 tests) antes de git commit y deploy a Cloudflare Pages; activar logs/runs/*.jsonl. | Hito 0 | 0 deploys ejecutados cuando pytest o validate_gate.py fallan (verificado mediante test intencional con JSON inválido). 100% de corridas generan su archivo .jsonl en logs/runs/. |
| Hito 2: Staging + Dedupe Idempotente + Cola Humana de Plataformas | TrabajaIA | Activar staging/roles_candidates.json, normalize_dedupe.py (con regla missing_streak &gt;= 2), clasificación de las 22 plataformas (auto_html vs human_session) y deploy_verify.py. | Hito 1 | 100% de idempotencia: ejecutar el pipeline 3 veces seguidas sin cambios externos produce 0 commits nuevos. 0 falsos cierres por caídas HTTP puntuales de 1 solo día. Reducción medible en minutos manuales diarios respecto a la línea base del Hito 0 (A DEFINIR EN HITO 0). |
| Hito 3: Contrato de Staging + Validación Automática de Tasas e ITAD | Gangaka | Incorporar staging/prices_candidates.json, normalize_dedupe.py, validate_gate.py y suite pytest mínima de integridad (products.json &lt;-&gt; price_history.json &lt;-&gt; rates.json) antes de build.py. | Hito 1 (patrón validado en TrabajaIA) | 0 despliegues con precios &lt;= 0, monedas faltantes o desincronización entre products.json y price_history.json. update_rates.py e itad.py operan 100% desatendidos escribiendo en staging. |
| Hito 4: Flujo Human-in-the-Loop por Tiers (Mercado Libre + Amazon) | Gangaka | Activar maintenance_queue.py con exportación de staging/human_review_prices.json ordenado por tier + ingesta rápida tras verificación en navegador + deploy_verify.py. | Hito 3 | [PERSONA] solo abre en navegador los productos vencidos del tier correspondiente (cero revisión duplicada de productos vigentes). Tiempo de ciclo desde cierre de revisión en navegador hasta sitio actualizado en Cloudflare Pages validado por deploy_verify.py (A DEFINIR EN HITO 0). |

## 6. Decisiones de Arquitectura, Riesgos, Qué NO Hacer y Portafolio Data Engineer

### Tabla de Decisiones de Arquitectura (ADRs)

| ID | Decisión Tomada | Alternativa Descartada | Justificación Técnica | Trade-off Asumido |
|---|---|---|---|---|
| ADR-01 | Mantener JSON versionado en GitHub como capa de almacenamiento | Migrar a PostgreSQL / SQLite / Supabase | Ambos sitios son estáticos en Cloudflare Pages; Git ofrece auditoría línea por línea (git diff), rollback instantáneo y cero costo de infraestructura. | No soporta escrituras concurrentes masivas; se mitiga con corridas secuenciales y escritura atómica .tmp -> rename. |
| ADR-02 | Separar staging/ de data/ (producción) | Escribir directamente desde los extractores a data/*.json | Permite combinar extracción automática con verificación humana y ejecutar validaciones antes de tocar los archivos que lee build.py. | Añade un paso intermedio y archivos temporales en el repo (ignorables o controlados por corrida). |
| ADR-03 | Human-in-the-Loop explícito para Mercado Libre, Amazon y portales con login | Proxies residenciales, evasión de CAPTCHAs o scraping con sesión en VM | Mercado Libre bloquea la VM (403) y Amazon bloquea navegación automatizada; forzar scraping violaría términos y crearía fragilidad constante. | Mantiene una tarea manual acotada en navegador, pero el pipeline elimina la selección, el cálculo de diff, los tests, el build y el deploy. |
| ADR-04 | Quality Gate obligatorio con pytest antes de commit y deploy | Ejecutar tests solo manualmente o después del deploy | Cierra la brecha conocida de sync_vacancies.py: impide publicar JSON corrupto o romper reglas de negocio en producción. | Aumenta unos segundos el tiempo total de ejecución de cada corrida. |
| ADR-05 | Orquestador ligero en Python estándar (run_pipeline.py) + cron/scheduler existente | Apache Airflow, Prefect o Dagster | Un orquestador pesado consume RAM/CPU innecesarios en la VM para dos pipelines batch diarios de decenas/cientos de registros. | Menos UI visual de monitoreo; se compensa con logs .jsonl estructurados y logs/latest_summary.md. (Migración a orquestador externo queda reservada solo como fase futura opcional si escalan a decenas de fuentes). |
| ADR-06 | Baja lógica (status: "closed" / in_stock: false) con regla missing_streak &gt;= 2 | Borrado físico inmediato (DELETE) de registros ausentes | Preserva URLs históricas, evita falsos positivos por errores HTTP momentáneos y alimenta métricas de duración de vacantes/ofertas. | Los archivos JSON crecen gradualmente con histórico; se controla archivando registros cerrados antiguos solo si superan el umbral de rendimiento del build. |

### Riesgos Operativos y Mitigaciones

- Riesgo: Bloqueo silencioso o cambio de HTML en plataformas auto_html de TrabajaIA. Señal: Un extractor devuelve 0 registros cuando el día anterior devolvió &gt; 0. Mitigación: Regla de seguridad en validate_gate.py: si una fuente auto_html cae a 0 registros de golpe, el pipeline no incrementa missing_streak ni cierra vacantes; marca la fuente como EXTRACTOR_DEGRADED en el log y alerta a [PERSONA].
- Riesgo: Desfase entre datos revisados en navegador (human_review_*.json) y cambios concurrentes en Git. Mitigación: run_pipeline.py --from-staging verifica git status limpio en data/ antes de aplicar la fusión y valida timestamps observed_at para no pisar datos más recientes.
- Riesgo: Expiración silenciosa de tipos de cambio (rates.json). Mitigación: validate_gate.py verifica que rate_date tenga una antigüedad máxima configurable; si update_rates.py falla, conserva el último rates.json válido con alerta de STALE_RATES en lugar de escribir valores nulos o vacíos.
- Riesgo: Falsos positivos en deploy_verify.py por caché de CDN en Cloudflare Pages. Mitigación: Consultar con query param cache-buster (?v=&lt;run_id&gt;) o verificar cabeceras de respuesta / hash del contenido servido tras breve espera post-deploy.

### Qué NO Hacer (Anti-patrones Prohibidos)

- NO intentar eludir el 403 de Mercado Libre ni los bloqueos de Amazon desde la VM mediante rotación de User-Agents, headless browsers agresivos o almacenamiento de cookies de sesión personal en el servidor.
- NO permitir que ningún script extractor (ingest.py, itad.py, poll_prices.py, reverify_roles.py) escriba directamente en data/roles.json, products.json o price_history.json.
- NO ejecutar git commit ni desplegar a Cloudflare Pages si validate_gate.py o pytest devuelven un código distinto de 0.
- NO hacer git commit cuando el diff efectivo sobre data/*.json sea vacío (rompe la idempotencia y contamina el historial).
- NO borrar físicamente registros históricos de roles.json o price_history.json cuando una oferta o vacante termina.
- NO introducir bases de datos externas, colas distribuidas ni servicios de pago en esta etapa; toda la arquitectura debe operar de punta a punta con Python + JSON en Git + pytest + Cloudflare Pages.

### Documentación como Proyecto de Portafolio de Data Engineer

Para presentar TrabajaIA y Gangaka como ingeniería de datos real (y no solo como "sitios estáticos con scripts"), organiza la documentación pública de ambos repositorios con los siguientes artefactos:

**1. Estructura Visible Recomendada en el Repositorio**

```
├── docs/
│   ├── ARCHITECTURE.md           # Diagrama ASCII, flujo por capas y frontera Human-in-the-Loop
│   ├── DATA_CONTRACTS.md         # Esquemas JSON de staging y producción + reglas de dedupe/CDC
│   └── ADR.md                    # Registro de decisiones de arquitectura y trade-offs
├── scripts/
│   ├── run_pipeline.py           # Orquestador determinista por capas
│   ├── ingest.py / itad.py       # Extractores desacoplados
│   ├── maintenance_queue.py      # Motor de colas por tiers (Human-in-the-Loop)
│   ├── normalize_dedupe.py       # Normalización, claves naturales, CDC e idempotencia
│   ├── validate_gate.py          # Quality gate pre-carga y pre-deploy
│   ├── build.py                  # Generación estática
│   └── deploy_verify.py          # Smoke-check post-deploy en producción
├── tests/
│   ├── test_sync.py              # Tests de sincronización y contratos
│   └── test_idempotency.py       # Pruebas de reejecución, dedupe y bloqueo por fallo
└── examples/
    ├── sample_run_log.jsonl      # Log real anonimizado de una corrida exitosa y una bloqueada
    └── sample_staging_diff.json  # Ejemplo de detección de cambios (INSERT / UPDATED / CLOSED)
```

**2. Qué Destacar en el README.md y en Entrevistas Técnicas**

- Enfoque de Ingeniería sobre Herramientas: Explica que elegiste Git + JSON + Python + pytest como almacén transaccional versionado porque el volumen de datos y el destino estático (Cloudflare Pages) hacen que una base de datos relacional sea sobre-ingeniería innecesaria, obteniendo auditoría nativa (git diff), rollback atómico y costo operativo cero.
- Diseño Resiliente ante Bloqueos Reales (Human-in-the-Loop): Destaca cómo resolviste el bloqueo 403 de Mercado Libre, las protecciones anti-bot de Amazon y las plataformas sin API sin romper el pipeline: diseñando una arquitectura híbrida donde el pipeline automatiza la priorización por tiers, el staging, la normalización, el dedupe, los tests y el deploy, acotando la intervención humana estrictamente a la verificación en navegador.
- Calidad de Datos y Contratos (Data Quality Gates): Muestra la corrección del antipatrón de desplegar sin validar: separación staging -> production, escritura atómica, idempotencia verificada y ejecución obligatoria de 320+ tests en pytest como compuerta bloqueante antes de cada commit y despliegue.
- CDC (Change Data Capture) e Idempotencia en Archivos Planos: Explica el uso de claves naturales compuestas, la regla de missing_streak &gt;= 2 para evitar falsos cierres por errores transitorios de red, y la deduplicación diaria en series de tiempo (price_history.json).

**3. Evidencias Concretas a Incluir en el Repo**

- Diagrama ASCII de flujo completo (Capa 1 a Capa 8, mostrando dónde entra y sale la revisión humana).
- Salida real de pytest ejecutándose dentro de validate_gate.py (incluyendo un caso de prueba donde un dato corrupto en staging bloquea correctamente el deploy).
- Muestra de logs/runs/*.jsonl comparando una corrida con cambios (INSERT/UPDATED), una corrida idempotente (SUCCESS_NO_CHANGES) y una corrida abortada por calidad (GATE_FAILED).
- Ejemplo de git diff limpio sobre data/*.json, demostrando que una actualización diaria modifica únicamente los campos exactos que cambiaron sin reordenar ni reescribir ruido en el archivo.
