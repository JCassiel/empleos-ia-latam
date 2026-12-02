# Alta de trabajaia.com en Bing Webmaster Tools

> **Fecha:** 1 de diciembre de 2026
> **Estado:** pasos verificados contra la documentación y guías actuales de Bing
> (fuentes abajo). **NO ejecutado**: hace falta entrar con la cuenta de
> Cassiel en el navegador y, según el método, tocar el DNS de Cloudflare o
> desplegar un cambio. Lo hace el agente principal.
> **Origen:** acción 3 de `docs/PROPUESTA_SEO_2026-12-01.md` (indexación manual
> en Search Console + Bing Webmaster) y `docs/MEJORA_CONTINUA_2026-12-01.md`.

## Por qué

`site:trabajaia.com` = 0 resultados en Google (verificado 1 dic 2026) y el
sitio tampoco está en el índice de Bing. Bing alimenta además a DuckDuckGo,
Microsoft Copilot y la búsqueda de ChatGPT, así que el alta cubre más que
Bing. Sin esto, el resto del trabajo SEO no se ve: el sitio no existe para
los buscadores.

## Datos del sitio (para copiar tal cual)

| Dato | Valor |
|---|---|
| URL canónica | `https://trabajaia.com` |
| Sitemap | `https://trabajaia.com/sitemap.xml` (generado por `scripts/build.py`; hoy 42 URLs con `/glosario/` en esta rama, 41 en master) |
| `robots.txt` | Ya publica el sitemap (`Sitemap: https://trabajaia.com/sitemap.xml`) |
| DNS / hosting | Cloudflare (Pages + DNS). El dominio ya está verificado en Google Search Console como propiedad `trabajaia.com` (ver propuesta SEO) |
| Cuenta para entrar | Cuenta Microsoft, Google o Facebook de Cassiel (Bing acepta las tres) |

## Ruta A (recomendada): importar desde Google Search Console — ~2 minutos, sin tocar DNS

Es la ruta más rápida y la que recomiendan todas las guías actuales, porque
la propiedad `trabajaia.com` ya está verificada en Search Console. Bing
verifica la propiedad automáticamente y trae el sitemap ya enviado en
Google.

1. Ir a `https://www.bing.com/webmasters` e iniciar sesión con la cuenta
   (Microsoft, Google o Facebook). Si se va a importar desde Search Console,
   conviene entrar con la misma cuenta de Google que verifica la propiedad
   en Search Console.
2. En la pantalla inicial, elegir **Import your sites from Google Search
   Console** (importar sitios desde Google Search Console).
3. Dar permiso a Bing para leer la cuenta de Search Console (OAuth).
4. Bing muestra la lista de sitios verificados en Search Console, con sus
   sitemaps. Seleccionar `trabajaia.com`.
5. Pulsar **Import**. Bing:
   - verifica la propiedad automáticamente (sin pedir archivo, meta tag ni
     DNS);
   - importa el sitemap ya enviado en Search Console;
   - inicia su propio rastreo.
6. Comprobar en el panel que el sitio aparece como verificado y que el
   sitemap está en la lista (menú izquierdo → **Sitemaps**). Si el sitemap
   no aparece, enviarlo a mano (ver "Enviar el sitemap" abajo).
7. **No quitar nada después:** Bing revisa la propiedad periódicamente; si
   se desconecta la cuenta de Google en Perfil, puede perder la verificación.

Límite: se pueden importar hasta 100 sitios a la vez, dentro de un máximo
de 1.000 sitios por cuenta. No aplica aquí (un solo sitio).

## Ruta B (si la importación falla): añadir a mano y verificar

Solo si la ruta A no está disponible o no funciona.

1. En `https://www.bing.com/webmasters`, elegir **Add a site** (añadir un
   sitio) y escribir la URL canónica completa, con protocolo:
   `https://trabajaia.com`. Pulsar **Add**.
2. Bing muestra los métodos de verificación. Elegir **uno solo**:

### B1. Meta tag (el más sencillo para este sitio estático)

1. Elegir **HTML Meta Tag**. Bing muestra una etiqueta como:
   `<meta name="msvalidate.01" content="CÓDIGO ÚNICO">`.
2. Añadir esa etiqueta al `<head>` de la página principal: en este repo, en
   `src/templates/base.html`, junto a las demás metaetiquetas, con un
   comentario que diga que no se debe borrar (Bing vuelve a comprobarla;
   si se quita, el sitio queda sin verificar).
3. Reconstruir y desplegar (`python3 scripts/build.py` + despliegue normal
   en Cloudflare Pages). Ojo con la caché: el CSS/JS llevan hash, pero hay
   que comprobar que la home servida ya incluye la etiqueta (ver "Cómo
   comprobar que funcionó").
4. Volver a Bing Webmaster Tools y pulsar **Verify**.

### B2. Archivo XML (sin tocar plantillas, pero con un paso en el build)

1. Elegir **XML File**. Bing ofrece descargar `BingSiteAuth.xml`.
2. El archivo debe quedar servido en la raíz: `https://trabajaia.com/BingSiteAuth.xml`.
   En este repo el directorio `site/` se regenera entero en cada build, así
   que **no basta con dejar el archivo en `site/`** (el siguiente build lo
   borraría): hay que guardarlo en `src/assets/` y añadir su copia en
   `scripts/build.py` (mismo patrón que `favicon.svg`), o subirlo a mano
   tras cada despliegue. Preferir B1 o B3 antes que este método.
3. Volver a Bing y pulsar **Verify**.

### B3. Registro CNAME en DNS (recomendado si se quiere verificar todo el dominio sin desplegar)

1. Elegir **Add CNAME record to DNS**. Bing muestra un nombre (un código
   único por sitio) y un valor, normalmente `verify.bing.com`.
2. En Cloudflare (DNS del dominio): DNS → Add record → **CNAME**, con el
   nombre y el valor que dio Bing.
3. **Imprescindible en Cloudflare: Proxy status en "DNS only" (nube gris).**
   Con la nube naranja (proxied), Cloudflare responde con sus propias
   direcciones en vez del CNAME, Bing nunca ve `verify.bing.com` y la
   verificación falla sin un error útil.
4. Esperar a que el registro propague (de minutos a unas horas) y pulsar
   **Verify** en Bing.
5. Dejar el registro CNAME en su sitio: Bing lo vuelve a comprobar; si se
   borra, el sitio queda sin verificar.

### B4. Verificación automática por DNS (Domain Connect)

Solo aparece si el proveedor DNS lo soporta: Bing pide iniciar sesión en el
proveedor y añade el registro por ti. Si Cloudflare no ofrece esa opción en
el flujo, usar B1 o B3.

### Nota sobre el registro TXT

Algunas guías describen un registro TXT con el formato
`msvalidate.01=CÓDIGO...` en el nombre `@`. Es el mismo código de
verificación en otro formato de registro. La documentación de Bing y las
guías más recientes listan como métodos el archivo XML, el meta tag, el
CNAME y la verificación automática por DNS; seguir lo que Bing muestre en
pantalla en el momento de hacerlo y no mezclar métodos.

## Enviar el sitemap (si no vino con la importación)

1. En Bing Webmaster Tools, menú izquierdo → **Sitemaps**.
2. Escribir la URL del sitemap: `https://trabajaia.com/sitemap.xml`
   (o solo `sitemap.xml`: Bing añade el dominio).
3. Pulsar **Submit**.
4. El informe de Sitemaps lista todos los sitemaps que Bing conoce del
   sitio: los enviados, los importados de Search Console y los que Bing
   encontró solo (por `robots.txt`, que ya lo publica).

## Después del alta: qué hacer y qué esperar

- **Datos en ~48 horas:** Bing suele tardar unas 48 horas en mostrar datos
  de un sitio recién añadido (rastreo, indexación, impresiones). No hay
  nada que arreglar si el panel está vacío el primer día.
- **Pedir indexación de las páginas clave:** en el panel, herramienta
  **URL Inspection** (o **Submit URLs**) para pedir el rastreo de la home,
  `/empleos/`, `/plataformas/` y las guías. También existe el protocolo
  **IndexNow** (avisa a Bing de páginas nuevas o cambiadas al momento):
  opcional, no necesario para el alta; si se quiere, es trabajo aparte
  (el sitio es estático y se regenera a diario, así que el sitemap ya
  avisa de los cambios).
- **Repetir tras cada guía nueva:** el sitemap se regenera en cada build,
  pero pedir el rastreo de la URL nueva acelera su aparición.
- **Comprobación semanal (1 minuto):** `site:trabajaia.com` en Bing y el
  informe de cobertura de Bing Webmaster Tools. Objetivo realista (3 meses,
  en línea con la propuesta SEO): home + `/empleos/` + `/plataformas/` +
  guías indexadas.

## Cómo comprobar que funcionó

- Bing Webmaster Tools muestra `trabajaia.com` como verificado y el
  sitemap en estado correcto (sin errores).
- `curl -s https://trabajaia.com/sitemap.xml | head` devuelve el sitemap
  (si se usó B1, `curl -s https://trabajaia.com/ | grep msvalidate.01`
  muestra la etiqueta; si se usó B2, `curl -s
  https://trabajaia.com/BingSiteAuth.xml` devuelve el archivo; si se usó
  B3, `dig CNAME <código>.trabajaia.com` resuelve a `verify.bing.com`).
- A los pocos días, `site:trabajaia.com` en Bing empieza a devolver páginas.

## Si algo falla

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| La importación de Search Console no lista `trabajaia.com` | La cuenta de Google con la que se entró a Bing no es la que verifica la propiedad en Search Console | Entrar a Bing con esa cuenta de Google, o usar la ruta B |
| Bing no encuentra el meta tag | La home servida es una versión cacheada anterior al despliegue, o la etiqueta no está en `base.html` | Hard refresh / comprobar con `curl` que la etiqueta está en la home en vivo; esperar a que expire la caché de Cloudflare |
| Bing no encuentra el CNAME | Proxy naranja en Cloudflare, o el registro aún no propagó | Poner el registro en "DNS only" (nube gris) y esperar; comprobar con `dig` |
| Bing no encuentra `BingSiteAuth.xml` | El archivo no sobrevivió al build (se regeneró `site/`) | Guardarlo en `src/assets/` y copiarlo en `build.py`, o cambiar a B1/B3 |

## Fuentes (consultadas 1 dic 2026)

- Guías actualizadas (nov 2026) que siguen la página de alta y verificación
  de Bing: creahive.com — "Bing Webmaster Tools: Setup, Verification and URL
  Submission" (revisada 13 nov 2026); hypergl.com — "Bing Webmaster Tools:
  How to Set It Up (2026 Guide)" (15 nov 2026); wplegible.com — "Set Up Bing
  Webmaster Tools for WordPress" (21 nov 2026).
- Métodos de verificación (XML, meta tag, CNAME, auto DNS) y nota de
  Cloudflare (CNAME sin proxy): jalcocertech.com — "Bing Webmaster Tools
  Verification: CNAME, Meta Tag or XML" (1 nov 2026); stackharbor.com —
  "Yoast SEO and Bing Webmaster Tools".
- Importación desde Search Console (hasta 100 sitios a la vez, 1.000 por
  cuenta; verificación automática y sitemaps importados) y espera de ~48 h
  para los datos: geohandbook.io — "Verifying your domain in Bing Webmaster
  Tools and Google Search Console" (20 sep 2026).
- Datos del sitio: `data/site.json` (dominio `trabajaia.com`),
  `site/sitemap.xml` generado por `scripts/build.py`,
  `docs/PROPUESTA_SEO_2026-12-01.md` (propiedad de Search Console ya
  verificada; `site:trabajaia.com` = 0 resultados, 1 dic 2026).
