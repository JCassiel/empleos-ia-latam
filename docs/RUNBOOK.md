# Runbook — Empleos IA LATAM

Operación del día a día. Si un paso no funciona, se anota aquí qué cambió.

## Reconstruir y desplegar a mano

```bash
cd ~/workspace/empleos-ia-latam
python3 scripts/build.py          # genera site/ desde data/ + src/
python3 scripts/build.py --check  # solo valida datos y plantillas, no escribe
# desplegar site/ a Cloudflare Pages (ver "Despliegue" abajo)
```

El build falla si falta un campo requerido, si un `platform_id` de un rol
no existe en `platforms.json` o si `data/rates.json` es inválido (falta la
fecha, alguna tasa no es positiva o falta alguna moneda obligatoria como
MXN). Eso es intencional: mejor fallar que publicar datos rotos.

**Dependencias del build:** el generador es stdlib salvo el blog, que
usa el paquete `markdown` (tablas incluidas). Si falta, el build falla
con un mensaje claro. Instalarlo (y reinstalarlo si la VM se reemplaza,
igual que `blake3`):

```bash
pip install --break-system-packages markdown
```

Los tests usan además `pytest` y `jsonschema` (`pip install pytest jsonschema`).

La configuración y operación de la comunidad está en [Comunidad TrabajaIA](COMUNIDAD.md).

## Actualización diaria (automática, conectada 1 dic 2026)

1. Corre la revisión diaria de vacantes (cron `ai-training-vacancies-daily-check`,
   ~09:07 CST) y actualiza `seen_vacancies.json` en el workspace de la meta
   de búsqueda de empleo.
2. Al final de esa misma revisión, el cron ejecuta
   `python3 scripts/sync_vacancies.py`, que hace todo solo:
   - **Tasas de cambio:** descarga las tasas diarias desde
     `https://open.er-api.com/v6/latest/USD` (API pública sin llave) y
     actualiza `data/rates.json` una vez al día con la fecha real que
     devuelve la API. Si la descarga falla (error de red, timeout o
     respuesta inválida), conserva `data/rates.json` del día anterior con
     su fecha original y lo anota en el log sin detener la sincronización.
   - Lee `seen_vacancies.json` y aplica las reglas de publicación
     (solo ALERTADO / applied / lista base; nunca EXCLUDED, below floor,
     URLs índice, plataformas que no están en `platforms.json`).
   - Agrega los roles nuevos a `data/roles.json` con
     `ingest.py --add-only` (nunca cierra roles: la ausencia en la revisión
     no significa que el rol cerró).
   - Reconstruye el sitio, lo despliega a Cloudflare Pages y hace
     commit+push a GitHub — solo si hubo roles nuevos o tasas actualizadas
     (si el build falla, revierte los archivos modificados en `data/`).
   - Escribe su log en `hidden_files/sync-log-YYYY-MM-DD.md` (workspace de
     la meta). Si no hay nada nuevo, no toca nada.
3. Si el script falla, se anota en el run-log y se le avisa a Cassiel solo
   si el sitio quedó desactualizado por el fallo.
4. Cerrar un rol que ya no existe sigue siendo manual: cambiar su `status`
   a `"closed"` en `data/roles.json` y redesplegar.

## Despliegue (Cloudflare Pages)

- Proyecto Pages: `empleos-ia-latam` (creado 1 dic 2026, id
  `39292e41-4fa2-4e8a-9026-52143927450b`, subdominio
  `empleos-ia-latam.pages.dev`).
- Dominio: `trabajaia.com` (registrado 1 dic 2026, adjuntado al proyecto
  el mismo día; CNAME en el ápice de su propia zona →
  `empleos-ia-latam.pages.dev`, proxied). Dominio viejo
  `empleos.cassielrom.com` (CNAME `empleos` →
  `empleos-ia-latam.pages.dev`, proxied; id de registro
  `5ce36c66190b2903b4fe7db1ada25752`) — ya no sirve contenido propio:
  redirige 301 a `trabajaia.com` con una Redirect Rule de zona (ver
  ARCHITECTURE.md, "Decisiones tomadas"). **El archivo `_redirects` de
  Pages NO redirige entre dominios** (se ignora en silencio); no volver a
  intentarlo.
- Script de despliegue genérico:
  `~/workspace/custom-connectors/custom.cloudflare/bin/deploy_site.py`
  (mismo flujo de subida directa que el portafolio, parametrizado):
  ```bash
  python3 ~/workspace/custom-connectors/custom.cloudflare/bin/deploy_site.py \
    empleos-ia-latam ~/workspace/empleos-ia-latam/site trabajaia.com
  ```
  El script crea el proyecto si no existe, sube los archivos, despliega y
  adjunta el dominio. El CNAME solo se crea cuando el dominio es
  subdominio de cassielrom.com (arreglo 1 dic 2026: antes creaba un
  registro huérfano `trabajaia.cassielrom.com`). Primer despliegue:
  `f2953c75` (1 dic 2026); despliegue con el dominio nuevo: `aefa7cdb`
  (1 dic 2026).
- **Lección (1 dic 2026):** al adjuntar el dominio, el cuerpo JSON debe ser
  `{"name": "empleos.cassielrom.com"}`. Con `{"domain": ...}` la API responde
  400, código 8000015 ("invalid TLD") porque el campo `name` llega vacío.
- Verificación en vivo: el DNS del sandbox devuelve IPs sintéticas, así que
  se verifica con DoH + `curl --resolve host:443:<IP real>`. Nunca afirmar
  que está en vivo sin esta comprobación. Lista de comprobación (v3):
  home 200 con 6 roles destacados, el H1, "Empezar hoy" y "¿Qué rol te
  conviene?"; `/empleos/` 200 con los 14 roles y 0 `<select>`;
  `/plataformas/` 200 con las 24 tarjetas; una página de
  plataforma 200 con sus roles; una página de categoría 200 con sus roles;
  `/hero.webp` 200 (image/webp, 144 KB); un logo 200; `/sitemap.xml` 200 con
  34 `<loc>` y 0 `.html`; `/main.css?v=<hash>` y `/main.js?v=<hash>` 200
  (cache-busting desde el 1 dic 2026: la URL lleva los primeros 8 hex del
  sha256 del archivo, así cada despliegue con CSS/JS distinto usa una URL
  distinta y el navegador no sirve la versión cacheada; el hash se lee en
  el HTML servido); bloque `<script type="application/json"
  id="rates-data">` presente en el HTML con la fecha y tasas vigentes.
  **Usar las URLs limpias
  (`/plataformas/mercor`, `/categorias/<slug>`): Pages responde 308 a
  cualquier URL `.html` y la redirige a la limpia.** La URL del despliegue
  (`https://<id>.empleos-ia-latam.pages.dev`) es la referencia autoritativa:
  el dominio propio puede tardar unos minutos en propagar el despliegue
  nuevo y servir archivos cacheados del anterior.
- Rollback: en el panel de Cloudflare Pages, reactivar el despliegue
  anterior. Cada despliegue queda guardado.

## Control de versiones

- Cada cambio en el repo es **un commit** (mensaje en español, prefijo en
  minúsculas: `datos:`, `sitio:`, `scripts:`, `docs:`, `fix:`, `chore:`) y
  se sube a GitHub **inmediatamente** (`git push` a `master`). Nada queda
  solo en local.
- **Nunca incluir `.github/workflows/` en un `git add` ni en un push
  hasta resolver el scope `workflow` del token:** GitHub rechaza el
  push ENTERO (no solo el workflow) cuando el archivo va incluido
  (pasó el 1 dic 2026, dos veces). El archivo de CI vive en local sin
  versionar hasta que Cassiel lo suba en la web o se re-autorice el
  token con ese scope.
- Cada despliegue a Cloudflare Pages tiene un **id** (p. ej. `aefa7cdb`,
  `25c1b87f`): queda en el panel de Pages y se anota en el commit o en el
  log del día. Si un despliegue sale mal, se reactiva el anterior en el
  panel y se revierte el commit (`git revert <hash>`).
- Qué cambió un día concreto: `git log --since="2026-12-01"
  --until="2026-12-02" --oneline` y `git show <commit>` para el detalle.
  El sync diario además escribe su propio log
  (`hidden_files/sync-log-AAAA-MM-DD.md` y `.json` estructurado):
  roles revisados, nuevos, tasas y despliegue. El `.json` se consulta
  con `jq` o Python (p. ej. filtrar los SKIP por motivo).
- El build valida antes de escribir: si falla, `site/` queda intacto y el
  sync revierte los archivos modificados en `data/`. Si algo se ve mal en
  vivo, la revisión visual tras cada despliegue y los monitoreos de las
  09:30 y 19:00 lo detectan; solo se avisa a Cassiel cuando hay un
  hallazgo real.

## SEO (Search Console)

- **Google Search Console, propiedad de dominio `trabajaia.com`,
  verificada 1 dic 2026** (cuenta jcasielromanmartinez@gmail.com).
  Verificación por DNS: registro TXT en el ápice de la zona trabajaia.com
  (`google-site-verification=nat2nqkRm_J0xwZdBM_GSnwu6KIwTbZK_MCZEzj2iUo`,
  DNS only, TTL Auto). **No borrar ese TXT**: es lo que mantiene la
  propiedad verificada. Los CNAME de trabajaia.com y www no se tocaron.
- **Sitemap:** `https://trabajaia.com/sitemap.xml` (34 URLs, generado por
  `build.py`; también enlazado desde `robots.txt`). Enviado en Search
  Console el 1 dic 2026 (estado Correcto, 34 páginas descubiertas).
- **og:image:** `src/assets/og-image.jpg` (1200×630), servido en
  `/og-image.jpg`; meta tags Open Graph + Twitter (`summary_large_image`)
  en `src/templates/base.html` (despliegue c01f26dd, 1 dic 2026).
- **Cloudflare Web Analytics, activo 1 dic 2026** para trabajaia.com
  (Automatic setup, inyección automática del beacon — sin snippet ni
  cambio de código). Los datos aparecen conforme lleguen visitantes;
  revisarlos en el monitoreo y la auditoría semanal.

## GitHub (puente para Antigravity Carbon)

- Repo: https://github.com/JCassiel/empleos-ia-latam (público, rama `master`).
- Cuenta: `JCassiel` (autorizada 1 dic 2026 con `gh auth login` por código
  de dispositivo; el token queda en `~/.config/gh/hosts.yml`).
- Clonar en la Mac: `git clone https://github.com/JCassiel/empleos-ia-latam.git`
- Flujo normal: editar → `python3 scripts/build.py --check` → build →
  desplegar → `git add -A && git commit -m "prefijo: ..."` →
  `git push` (el remoto `origin` ya apunta al repo).
- Antigravity Carbon abre la carpeta clonada en la Mac y trabaja directo
  sobre los archivos, con el mismo git y las mismas reglas de commits.

## Tareas comunes

### Cambiar el H1 o el subtítulo

1. Edita `data/site.json` (`h1` o `subtitle`).
2. `python3 scripts/build.py` y despliega.
3. Commit: `sitio: cambia H1 a "..."`.

### Agregar una plataforma

1. Agrega el objeto en `data/platforms.json` (ver `docs/DATA_SCHEMA.md`).
2. `referral_url` queda en `null` hasta tener el link real.
3. Build, despliegue, commit: `datos: agrega plataforma X`.

### Agregar un link de referido

1. En `data/platforms.json`, pon tu link en `referral_url` de esa plataforma.
2. Build, despliegue, commit: `datos: agrega referido de X`.
3. Verificar en el sitio que el botón "Aplicar" apunta a tu link.

### Agregar o cerrar un rol

1. Agrega el objeto en `data/roles.json` (o cambia `status` a `closed`).
2. Build, despliegue, commit: `datos: agrega rol X` / `datos: cierra rol X`.

### Cambiar estilos

1. Edita `src/styles/main.css` (un solo archivo).
2. Build, despliegue, commit: `sitio: ...`.

## Convención de commits

Mensajes en español, prefijo en minúsculas:

- `datos:` cambios en `data/` (roles, plataformas, textos del sitio)
- `sitio:` cambios en plantillas, estilos o el generador
- `scripts:` cambios en `scripts/`
- `docs:` solo documentación
- `fix:` corrección de un error
- `chore:` mantenimiento (gitignore, estructura)

Un cambio = un commit. Nunca mezclar datos con rediseño en el mismo commit.

## Si algo se rompe

- El build valida antes de escribir: si falla, `site/` queda intacto.
- Si el sitio publicado se ve mal, redesplegar la versión anterior desde
  Cloudflare Pages y luego corregir en el repo.
- Si se pierde el contexto de una conversación con un modelo, no pasa nada:
  todo lo necesario está en este repo (README, `docs/`, `data/`,
  historial de git). Cualquier modelo o persona retoma desde aquí.
