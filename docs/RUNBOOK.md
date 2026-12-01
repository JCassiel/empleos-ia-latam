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

- Proyecto Pages: `empleos-ia-latam` (por crear).
- Dominio: `empleos.cassielrom.com` → CNAME a `<proyecto>.pages.dev`.
- Método: el mismo flujo de subida directa que el portafolio (token
  Cloudflare existente, script en
  `~/workspace/custom-connectors/custom.cloudflare/bin/deploy_pages.py`
  adaptado a este proyecto, o su equivalente en `scripts/`).
- Rollback: en el panel de Cloudflare Pages, reactivar el despliegue
  anterior. Cada despliegue queda guardado.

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
