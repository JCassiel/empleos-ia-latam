# Runbook — Empleos IA LATAM

Operación del día a día. Si un paso no funciona, se anota aquí qué cambió.

## Reconstruir y desplegar a mano

```bash
cd ~/workspace/empleos-ia-latam
python3 scripts/build.py          # genera site/ desde data/ + src/
python3 scripts/build.py --check  # solo valida datos y plantillas, no escribe
# desplegar site/ a Cloudflare Pages (ver "Despliegue" abajo)
```

El build falla si falta un campo requerido o si un `platform_id` de un rol
no existe en `platforms.json`. Eso es intencional: mejor fallar que publicar
datos rotos.

## Actualización diaria (automática)

1. Corre la revisión diaria de vacantes (cron existente, ~09:07 CST).
2. `scripts/ingest.py` toma los roles nuevos verificados y los agrega a
   `data/roles.json`; marca `closed` los que ya no aparecen en las fuentes.
3. `scripts/build.py` regenera el sitio.
4. Despliegue a Cloudflare Pages.
5. El log de la revisión queda en el workspace de la meta de búsqueda de
   empleo, como siempre.

Mientras el paso 2 no esté automatizado del todo, la actualización de
`roles.json` se hace a mano con los datos del log diario y se commitea
como `datos: ...`.

## Despliegue (Cloudflare Pages)

- Proyecto Pages: `empleos-ia-latam` (creado 1 dic 2026, id
  `39292e41-4fa2-4e8a-9026-52143927450b`, subdominio
  `empleos-ia-latam.pages.dev`).
- Dominio: `empleos.cassielrom.com` (adjuntado 1 dic 2026, CNAME `empleos` →
  `empleos-ia-latam.pages.dev`, proxied; id de registro
  `5ce36c66190b2903b4fe7db1ada25752`).
- Script de despliegue genérico:
  `~/workspace/custom-connectors/custom.cloudflare/bin/deploy_site.py`
  (mismo flujo de subida directa que el portafolio, parametrizado):
  ```bash
  python3 ~/workspace/custom-connectors/custom.cloudflare/bin/deploy_site.py \
    empleos-ia-latam ~/workspace/empleos-ia-latam/site empleos.cassielrom.com
  ```
  El script crea el proyecto si no existe, sube los archivos, despliega y
  adjunta el dominio + CNAME. Primer despliegue: `f2953c75` (1 dic 2026).
- **Lección (1 dic 2026):** al adjuntar el dominio, el cuerpo JSON debe ser
  `{"name": "empleos.cassielrom.com"}`. Con `{"domain": ...}` la API responde
  400, código 8000015 ("invalid TLD") porque el campo `name` llega vacío.
- Verificación en vivo: el DNS del sandbox devuelve IPs sintéticas, así que
  se verifica con DoH + `curl --resolve host:443:<IP real>`. La página debe
  devolver HTTP 200 con los 7 roles, las 21 plataformas y los bloques
  JSON-LD. Nunca afirmar que está en vivo sin esta comprobación.
- Rollback: en el panel de Cloudflare Pages, reactivar el despliegue
  anterior. Cada despliegue queda guardado.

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
