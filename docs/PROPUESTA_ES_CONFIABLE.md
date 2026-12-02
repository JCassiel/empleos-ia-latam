# Propuesta: sección "¿Es confiable?" en cada página de plataforma

> **Fecha:** 1 de diciembre de 2026
> **Estado:** propuesta para revisión de Cassiel — NO implementada, no hay cambios
> de código ni de datos en esta rama salvo este documento.
> **Origen:** acción 1 de `docs/PROPUESTA_SEO_2026-12-01.md` ("¿Es confiable?" por
> plataforma) y acción 1 de `docs/MEJORA_CONTINUA_2026-12-01.md`.
> **Relacionado:** la guía general ya está publicada —
> `/guias/como-saber-si-una-plataforma-de-ia-es-confiable` (post del 1 dic 2026,
> con las señales de legitimidad y las banderas rojas). Esta sección NO repite
> la guía: es el bloque corto y concreto por plataforma que enlaza a ella.

## El problema

La pregunta que más gente teclea antes de registrarse es "¿Mercor / Outlier /
Alignerr es confiable o es estafa?", y hoy las páginas `/plataformas/` no la
responden: muestran paga, enfoque y notas del proceso, pero nada que diga si
la plataforma es real, cómo paga ni qué verificar antes de dar datos. Los dos
competidores españoles más fuertes (aprendidelavida.com, aitrainerguide.com)
ya monetizan esa pregunta. TrabajaIA puede responderla mejor porque Cassiel
aplica de verdad — pero solo si cada dato del bloque está verificado.

## Dónde va (cambio exacto en la plantilla)

- **Plantilla:** `src/templates/plataforma.html`, bloque nuevo
  `{{{ trust_html }}}` entre el bloque de notas ("Qué conviene saber antes de
  aplicar") y la lista de roles abiertos. El visitante decide si confía
  **antes** de ver los roles y del botón de aplicar.
- **Generación:** `scripts/build.py`, función nueva `render_trust_block(platform,
  role_count)` (mismo patrón que `render_platform_card`): construye el bloque
  desde `platforms.json` + los campos nuevos de abajo. Sin campos nuevos, el
  bloque muestra "no verificado aún" en vez de inventar.
- **Orden de lanzamiento:** primero Mercor, Outlier y DataAnnotation (las 3
  búsquedas "¿es confiable?" con más competencia, según la propuesta SEO);
  luego el resto, una plataforma por sesión de verificación.
- **Sin cambios en el resto del sitio:** ni home, ni `/empleos/`, ni el
  directorio `/plataformas/` (las tarjetas no llevan el bloque).

## Copy exacto del bloque (español neutro, igual para las 24 plataformas)

```html
<section class="detail-trust" aria-labelledby="titulo-confiable">
  <h2 id="titulo-confiable">¿Es confiable {nombre}?</h2>
  <ul class="trust-list">
    <li><strong>Es una plataforma real.</strong> {nombre} es {frase_empresa}.
      Su sitio oficial es <a href="{website}">{website}</a>.</li>
    <li><strong>Acepta personas de México.</strong> {frase_elegibilidad}</li>
    <li><strong>La paga publicada es {pay_range}.</strong> {frase_paga_roles}</li>
    <li><strong>Cómo te pagan:</strong> {frase_cobro}</li>
    <li><strong>Qué piden para entrar:</strong> {notes}</li>
  </ul>
  {alerta_html}
  <p>Antes de dar tus datos, lee
    <a href="/guias/como-saber-si-una-plataforma-de-ia-es-confiable">cómo
    saber si una plataforma es confiable y cómo detectar estafas</a>.
    Ninguna plataforma legítima te cobra por postular.</p>
</section>
```

### Textos dinámicos (reglas, no texto a mano por plataforma)

| Pieza | Origen del dato | Texto que se genera |
|---|---|---|
| `{frase_empresa}` | Verificación manual por plataforma (ver § "Qué falta verificar") | P. ej. Mercor: "una empresa de San Francisco fundada en 2023, con bolsa pública de vacantes". Sin verificación, el bloque NO se publica para esa plataforma. |
| `{frase_elegibilidad}` | `platforms.json` → `mexico_eligible` | `true`: "Verificamos que acepta postulantes de México." / `"unverified"`: "Aún no hemos confirmado que acepte postulantes de México: verifica la elegibilidad en su sitio antes de aplicar." / `false`: la plataforma no aparece en el sitio. |
| `{frase_paga_roles}` | `roles.json` (roles abiertos de esa plataforma) | Con roles: "En este sitio tenemos {n} rol(es) abierto(s) verificado(s) de {nombre}; la paga de cada rol está en su tarjeta." Sin roles: "Hoy no tenemos roles individuales verificados de {nombre} en el sitio; la paga de cada proyecto está en su bolsa oficial." |
| `{frase_cobro}` | Campos nuevos `payout_method` / `payout_frequency` / `payout_verified` (ver abajo) | Verificado: "Paga por {método}, {frecuencia} (verificado el {fecha})." Sin verificar: "Método y frecuencia de cobro aún no verificados: revísalos en su sitio oficial antes de aplicar." |
| `{notes}` | `platforms.json` → `notes` (ya existe) | El texto actual de `notes`, tal cual (proceso de entrada, particularidades). |
| `{alerta_html}` | `platforms.json` → `trust_alert` (campo nuevo, opcional) | Solo si hay un hecho verificado que advertir. Si no hay, no se renderiza nada. Ver la tabla de alertas. |

### Regla dura del bloque

**Si `{frase_empresa}` o `{frase_cobro}` no están verificados, el bloque se
publica igual pero con la frase honesta de "aún no verificado"** — nunca se
inventa un método de pago, una frecuencia ni una historia de empresa. La
frase de "no verificado" es mejor que un dato falso: un visitante que lee
"no verificado" confía más que uno que luego descubre que el dato era falso.

## Datos por plataforma (verificado 1 dic 2026, de `platforms.json` y `roles.json`)

La paga y la elegibilidad salen de los datos; el resto está pendiente de
verificación (ver siguiente sección). Referido = la plataforma tiene
`referral_url` cargado (5 de 24: Mercor, Alignerr, micro1, Terac, AnyoneAI).

| Plataforma | Paga publicada (`pay_range`) | México | Roles abiertos | Referido |
|---|---|---|---|---|
| Mercor | $40–150 USD/hora | sí | 7 | sí |
| Outlier | $6–8 USD/hora (roles sencillos) | sí | 1 | no |
| DataAnnotation | Hasta $40 USD/hora | sin confirmar | 0 | no |
| Alignerr | $15–35 USD/hora | sí | 0 | sí |
| micro1 | $16–45 USD/hora | sí | 1 | sí |
| Handshake | Hasta $25 USD/hora | sí | 0 | no |
| Turing | Varía por rol | sí | 0 | no |
| Mindrift | Hasta $20 USD/hora (voz); especialistas hasta $110 USD/hora | sí | 0 | no |
| Lilt | No publicada (varía por proyecto) | sí | 1 | no |
| Meridial (Invisible) | $8–65 USD/hora | sí | 0 | no |
| Surge AI | Varía por proyecto | sí | 0 | no |
| Terac | $40 USD/hora (anotación); $1,400 por problema aceptado (finanzas) | sí | 0 | sí |
| Begun (Ethos) | $70–150 USD/hora (finanzas) | sin confirmar | 0 | no |
| Aligned Labs | $55–125 USD/hora (típico) | sin confirmar | 0 | no |
| Claru | $35–55 USD/hora | sí | 0 | no |
| RemoExperts (REX) | $30–70 USD/hora (generalista) | sí | 0 | no |
| AnyoneAI | $30–60 USD/hora (finanzas) | sí | 1 | sí |
| Appen | Por proyecto (verificar cada uno) | sí | 0 | no |
| DataForce (TransPerfect) | $54/tarea (SME) | sí | 0 | no |
| OneForma | Mediana ~$10 USD/hora | sí | 0 | no |
| Lionbridge | $10 USD/hora (audio en español) | sí | 0 | no |
| Rise Data Labs | $15–45 USD/hora | sí | 1 | no |
| TELUS Digital AI Community | $9 USD/hora | sí | 0 | no |
| RWS TrainAI | $6–7 USD/hora (roles sencillos) | sí | 0 | no |

**Ojo — discrepancia ya conocida (no es un error):** `platforms.json` dice
Mercor "$40–150 USD/hora" pero ningún rol publicado del sitio pasa de
$120/hora. El bloque muestra el rango de la plataforma como lo publica la
plataforma, y `{frase_paga_roles}` aclara que los roles verificados del sitio
son el subconjunto con paga confirmada. No citar $150 como paga de un rol.

## Qué falta verificar antes de publicar cada bloque

Nada de lo de abajo está en `platforms.json` hoy (salvo menciones sueltas en
`notes`: Claru "paga por Trolley"; Mercor no tiene método en `notes`). Por
eso la propuesta incluye **campos nuevos** en `platforms.json` (opcionales,
`null` hasta verificar) y su validación en `build.py` + esquema:

```json
{
  "payout_method": "Stripe / Wise",
  "payout_frequency": "semanal",
  "payout_verified": "2026-12-01",
  "trust_note": "Empresa real con sede y bolsa pública verificadas.",
  "trust_alert": null
}
```

| Campo nuevo | Tipo | Regla |
|---|---|---|
| `payout_method` | string o null | Método de cobro verificado en el sitio oficial de la plataforma (p. ej. "PayPal", "Stripe / Wise", "Trolley"). `null` = no verificado. |
| `payout_frequency` | string o null | "semanal", "mensual", "por proyecto" — solo si está publicado por la plataforma. `null` = no verificado. |
| `payout_verified` | fecha AAAA-MM-DD o null | Fecha en que se verificó el método en la fuente oficial. Obligatorio si hay método. |
| `trust_note` | string o null | Una frase con el hecho verificable de la empresa (sede, año, matriz). Es `{frase_empresa}`. `null` = bloque no publicable aún para esa plataforma. |
| `trust_alert` | string o null | Advertencia solo con hecho verificado y con fuente. `null` = sin alerta. |

**Procedimiento de verificación por plataforma (2–3 h por plataforma, 1 por
sesión, en la cadencia de 1 guía/semana):** (1) sitio oficial de la plataforma
→ método y frecuencia de pago; (2) LinkedIn / Crunchbase / noticias →
empresa real (nombre, sede, historia); (3) Reddit y Trustpilot → quejas
recurrentes (solo se publican como alerta si hay un patrón, no un comentario
aislado); (4) anotar fuente y fecha en el commit. Si un dato no se encuentra,
queda en `null` y el bloque lo dice.

## Alertas que ya se pueden redactar (con fuente, de `docs/REFERIDOS.md`)

Estas alertas son sobre **programas de referido y fiabilidad de pagos de
bonos**, no sobre la legitimidad de la plataforma como empleador — el bloque
las distingue con su propio texto. Solo se publican las verificadas en el
documento de referidos (1 dic 2026):

| Plataforma | Alerta propuesta (copy exacto) | Fuente |
|---|---|---|
| RemoExperts | "Ojo: hay reportes de trabajadores de bonos de referido desaparecidos desde enero de 2026 y pagos atrasados. La plataforma en sí opera, pero verifica las condiciones de pago antes de contar con un bono." | `docs/REFERIDOS.md` (reportes de trabajadores) |
| Claru | "Ojo: hay reportes de que las ganancias por referido se pusieron en cero tras los cambios de pago de septiembre de 2026. Verifica las condiciones actuales en tu cuenta." | `docs/REFERIDOS.md` (reportes) |
| Handshake | "El programa de referidos exige que quien refiere sea Fellow activo en EE. UU., India o Canadá; desde México podrías no calificar para el bono de referido, aunque sí puedes trabajar en la plataforma." | `docs/REFERIDOS.md` |
| DataAnnotation | "No hay un programa público de referidos claro: hay información contradictoria sobre si existe y cuánto paga. No cuentes con un bono de referido aquí." | `docs/REFERIDOS.md` (fuentes contradictorias) |

**Lo que NO se publica como alerta:** opiniones sueltas sin patrón,
promesas de foros sin fuente, ni nada sobre métodos de pago no verificados.
Si no hay alerta verificada, el bloque no lleva alerta.

## Cómo se verifica que el cambio quedó bien

1. `python3 scripts/build.py --check` — valida los campos nuevos y que
   `trust_note`/`payout_*` tengan formato válido.
2. Tests nuevos en `tests/test_build.py` (o `tests/test_glossary.py` como
   referencia de patrón): que el bloque se genera para las 24 plataformas,
   que una plataforma sin `trust_note` muestra "aún no verificado" y no
   inventa empresa, que una plataforma sin método de pago muestra "aún no
   verificado", y que cada `trust_alert` tiene su fuente en el doc.
3. Revisión visual de Cassiel en `/plataformas/mercor`, `/plataformas/outlier`
   y `/plataformas/dataannotation` antes de publicar el resto.
4. Revisión de Cassiel del texto exacto — es contenido visible, como siempre.

## Lo que decide Cassiel

1. **El copy exacto del bloque** (arriba) — ¿aprobado tal cual o con cambios?
2. **¿Se publican bloques con "aún no verificado"** o solo se publican los
   bloques 100% verificados (y el resto de plataformas queda sin bloque hasta
   verificar)?
3. **Orden:** ¿Mercor, Outlier y DataAnnotation primero, como propone el SEO,
   o otro orden?
4. **Las 4 alertas** — ¿aprobadas con ese texto?

## Fuera de alcance (no en esta propuesta)

- Cambiar `pay_range` de ninguna plataforma (la discrepancia Mercor
  $150/$120 se documenta, no se "corrige" inventando).
- Una guía nueva: la guía anti-estafa ya existe y está publicada; el bloque
  enlaza a ella.
- Métodos de pago de la guía "Cómo te pagan desde México": es otra acción
  (acción 2 de la propuesta SEO) y comparte la verificación de `payout_*`,
  pero se redacta aparte.
