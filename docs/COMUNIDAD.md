# Comunidad TrabajaIA

La ronda de Tino aparece en la portada en español, en `/empleos/` y en las
fichas abiertas de ese catálogo. El build genera `/data/comunidad-vacantes.json`
con los IDs y títulos de esas fichas. Las vacantes cerradas salen de las
vistas y dejan de aceptar actividad.

## Habilitar el almacenamiento en Cloudflare Pages

El repositorio usa Cloudflare Pages en modo avanzado. El build copia
`src/worker/_worker.js` a `site/_worker.js`. El repositorio carece de
configuración de Wrangler y de un binding KV declarado. El estado del panel
de Cloudflare queda sin verificar. Sin `COMUNIDAD_KV` el Worker responde 503
en las rutas de comunidad y el catálogo de empleos sigue funcionando.

El propietario puede preparar un entorno de vista previa así:

1. En el panel de la cuenta de Cloudflare, abre **Storage & databases →
   Workers KV → Create a namespace** y crea un namespace dedicado, por
   ejemplo `trabajaia-comunidad-preview`.
2. En **Workers & Pages → proyecto Pages de TrabajaIA → Settings →
   Bindings**, selecciona **Preview**, añade un binding de tipo **KV
   namespace**, escribe `COMUNIDAD_KV` como nombre de variable y elige
   el namespace creado.
3. En **Settings → Variables and Secrets**, en **Preview**, añade un secreto
   `COMUNIDAD_IDENTIDAD` de alta entropía y al menos 32 caracteres. Por
   ejemplo, genera 32 bytes aleatorios con `openssl rand -hex 32` y pega
   su salida directamente como valor secreto. Mantenlo estable para
   conservar las identidades y los límites durante el período de retención.
4. Cuando corresponda, publica una nueva revisión de vista previa para que
   Pages aplique los bindings y comprueba que el feed devuelve 200. Para una
   futura activación en producción, el propietario debe repetir los pasos
   en **Production** con otro namespace y otro secreto.

## API

Todas las rutas llevan el prefijo `/api/comunidad/`, devuelven JSON, usan
`Cache-Control: no-store` y no habilitan CORS. Las escrituras aceptan
`application/json` en UTF-8 y un objeto plano de cadenas con los campos
indicados. Los errores devuelven `{ "error": "mensaje en español" }`.

| Método y ruta | Campos admitidos | Respuesta |
| --- | --- | --- |
| GET `feed` | `limit` opcional (5, 10 o 20, por defecto 10), `cursor` de la respuesta anterior y `jobId` opcionales | Alias, comentarios recientes visibles, siguiente cursor o `null`, y vacantes del catálogo o la vacante seleccionada |
| GET `populares` | Ninguno | Hasta 10 vacantes y 10 comentarios visibles, ordenados por actividad |
| GET `podio` | Ninguno | Hasta 3 vacantes del mismo ranking |
| POST `comentario` | `jobId`, `texto` | 201 con el comentario de 3 a 180 puntos de código después de normalizar a NFKC y recortar espacios |
| POST `voto` | `tipo` (`vacante` o `comentario`), `id` | 200 con `votado: true`, un voto por visitante y destino |
| POST `reporte` | `id` del comentario | 200 con `reportado` y `oculto` según los reportes visibles para el Worker |

Los votos tienen una vida media de 7 días en el ranking y los comentarios
una de 3 días. El puntaje de una vacante suma sus votos y la actividad de
sus comentarios visibles. Cada comentario aporta su recencia y sus propios
votos decaídos. Los conteos de votos muestran votos registrados durante la
retención. Se excluyen los comentarios con tres reportantes distintos y
sus contribuciones al ranking, incluidos sus votos.

## Datos en KV

Todas las claves se prefijan con `comunidad:v1:`.

| Clave | Valor y caducidad |
| --- | --- |
| `comentario:<id>` | ID de la vacante y fecha para validar el destino. Los metadatos incluyen ID, texto, alias, fecha y vacante. El ID es SHA-256 de la huella del visitante, vacante y texto normalizado, para deduplicar. Caduca a los 30 días. |
| `voto:<tipo>:<id>:<huella>` | Valor vacío y fecha en metadatos. La clave idempotente impide contar dos veces al mismo visitante. Caduca a los 30 días o con el comentario. |
| `reporte:<id>:<huella>` | Valor vacío. Clave idempotente por reportante y comentario. Caduca con el comentario. |
| `limite:<acción>:<huella>:<minuto>:<uuid>` | Valor vacío con TTL de 120 segundos. El número de claves por ventana funciona como contador de intentos (4 comentarios, 15 votos o 5 reportes por minuto). |

El Worker calcula la huella con HMAC-SHA-256 sobre `CF-Connecting-IP` y
`User-Agent`. Guarda únicamente derivados de esa huella. La API expone
el alias y los datos públicos del comentario, sin publicar la huella
del visitante. Los alias pueden coincidir y no autentican a la persona.

## Límites operativos y moderación

- KV es eventualmente consistente. Los votos, comentarios y reportes
  pueden tardar en aparecer entre ubicaciones, incluso después de una
  escritura exitosa. El ocultamiento se calcula en lectura a partir de
  los reportes visibles, así que converge sin depender de un contador
  compartido. Los intentos simultáneos pueden superar el límite por minuto
  o recibir un error temporal de KV. El mismo voto, reporte o comentario
  exacto sigue ocupando una sola clave.
- Cada lectura recorre hasta ocho páginas KV de 1.000 claves por colección
  activa. Ante un volumen mayor devuelve 503 para evitar rankings o
  decisiones de moderación incompletos. El modelo es para tráfico inicial.
  La retención y la capacidad de lectura deben revisarse si crece el uso.
- Una IP compartida con el mismo agente de usuario puede agrupar personas.
  Un visitante puede cambiar red, usar otra IP o modificar el agente de
  usuario para obtener otra identidad. Los límites frenan el spam casual.
- El filtro de lenguaje puede rechazar palabras legítimas y dejar pasar
  variantes. Los reportes coordinados también pueden ocultar comentarios
  válidos. La versión inicial carece de una vista de moderación para
  administradores. Para solicitudes de retiro, el propietario puede buscar
  el comentario en KV por el identificador público y eliminar su clave.
- El texto y alias son públicos mientras la entrada sea visible. La huella
  es seudónima y la plataforma de alojamiento puede procesar datos de red.
  El texto y la huella siguen en KV tras un ocultamiento hasta que venza su
  TTL o se elimine la entrada. El sitio pide evitar datos personales.

## Verificación local

```bash
python3 -m pytest -q
node --test tests/comunidad.test.mjs
python3 scripts/build.py --check
python3 scripts/build.py
```

La prueba Node llama al mismo Worker que usa Pages con un KV en memoria.
