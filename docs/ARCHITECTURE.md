# Arquitectura — Empleos IA LATAM

Decisiones tomadas y por qué. Si una decisión cambia, se actualiza este
archivo en el mismo commit que la implementa.

## 1. Sitio estático generado, sin backend (MVP)

El contenido cambia una vez al día (revisión de vacantes), no cada segundo.
Un sitio estático es más rápido, más barato (Cloudflare Pages, gratis),
más seguro (sin servidor que atacar) y mejor para SEO. No hay cuentas de
usuario, ni formularios, ni base de datos en el MVP.

Si más adelante hacen falta alertas por correo o cuentas, se agregan como
un servicio aparte, sin reescribir el sitio.

## 2. Datos en JSON, separados del HTML

Toda la información vive en `data/*.json` y las plantillas solo la muestran.
Esto es lo que hace el proyecto modificable: cambiar el H1 es editar
`data/site.json`; agregar un rol es agregar un objeto en `data/roles.json`.

Nunca se escribe un dato (paga, link, fecha) directamente en una plantilla.

## 3. Generador propio en Python (stdlib, sin dependencias)

`scripts/build.py` usa solo la biblioteca estándar de Python. Sin
frameworks, sin Node, sin instalación de nada: cualquiera con Python 3.11+
puede reconstruir el sitio con un comando. El generador es pequeño y
legible a propósito; si crece, se divide en módulos, no se cambia de stack.

## 4. Plantillas en archivos separados

Una plantilla por página y parciales por componente (tarjeta de rol,
tarjeta de plataforma, cabecera, pie). Ningún archivo HTML pasa de lo
necesario para su parte. El CSS vive en un solo archivo (`main.css`)
sin framework: el sitio es contenido, no una app.

## 5. Alojamiento: Cloudflare Pages

Mismo patrón que el portafolio (portfolio.cassielrom.com): despliegue por
API con el token existente, dominio `empleos.cassielrom.com` (subdominio,
sin comprar dominio nuevo para el MVP). Cada despliegue es una versión
completa; volver atrás es redesplegar la versión anterior.

## 6. Git como memoria del proyecto

El repositorio es la memoria, no la conversación con ningún modelo.
Commits pequeños, mensajes en español con prefijo (`datos:`, `sitio:`,
`docs:`, `scripts:`, `fix:`). Cada cambio de datos o de estructura queda
registrado con fecha y motivo. Ver `docs/RUNBOOK.md`.

## 7. Ingesta diaria determinista

La revisión diaria de vacantes ya existe como cron. Su salida alimenta
`scripts/ingest.py`, que actualiza `data/roles.json` (agrega nuevos,
marca cerrados los que ya no aparecen). El build y el despliegue son
pasos del mismo pipeline. Ningún paso depende de la memoria de un modelo.

## 8. SEO en español desde el día uno

Meta en español, Open Graph, `lang="es-MX"`, JSON-LD `JobPosting` en los
roles con paga conocida, URLs limpias (`/roles/...` o anclas, según lo
que genere el build). El público busca en español: el sitio habla español.

## 9. Links de referido: configuración, no magia

No existe una API de códigos de referido. Cada plataforma da su link al
titular de la cuenta. El sitio lee `referral_url` de `platforms.json` y
usa el link normal si está vacío. Agregar un referido es editar un campo.

## Decisiones pendientes

- Dominio propio (p. ej. `empleosia.lat`): solo si el sitio tracciona.
  El subdominio alcanza para el MVP y para medir interés real.
- Alertas por correo / WhatsApp: fuera del MVP.
- Inglés: fuera del MVP; el público es LATAM hispanohablante.
