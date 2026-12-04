# Ingreso neto real + semáforo de veracidad (auditoría Gemini Top 2)

Implementado el 3 dic 2026 (commits b481b58, e714cce, bdbdea2, 7c109df,
0bf7017). Es el ítem #2 priorizado por la auditoría Gemini a máximo
esfuerzo (`~/workspace/gangaka/docs/AUDITORIA_GEMINI_MAX_2026-12-03.md`);
el #1 (alertas reales) sigue bloqueado por las decisiones de Buttondown.

## 1. Calculadora de ingreso neto real

**Dónde:** estimador dentro del panel de `/calculadora/` y
`/en/calculator/` (medio de cobro + frecuencia de pago, desglose en vivo)
y bloque «Bruto vs neto» en cada ficha de rol ES/EN con paga publicada.

**Matemática (solo comisiones documentadas en la guía de pagos
`data/posts/como-te-pagan-desde-mexico-paypal-wise-stripe-impuestos.md`):**

| Medio | Deducción | Fuente en la guía |
|---|---|---|
| PayPal | Recepción 4,45% + US$0,30 por pago (3,95% + 0,50% internacional), más IVA 16% sobre la comisión; conversión a pesos 3,5% más IVA. Total ~9%. | Cuerpo + Fuentes de la guía |
| Wise | Solo conversión USD→MXN 0,4%–1% (rango, no cifra única); recibir por ACH es gratis. | Guía |
| Stripe | Sin comisión de cobro documentada: neto = bruto. El pago llega en pesos al banco. | Guía |

**Reglas duras:**

- Bruto mensual = tope de paga × horas × 4,33 (misma fórmula que
  `compute_monthly_potential`); horas del rol o 25 h estimadas, marcado
  como estimado.
- La parte fija (US$0,30 por pago) se resta solo si la frecuencia de pago
  está documentada en `platforms.json` (semanal 4,33 pagos/mes, quincenal
  2, mensual 1). Sin frecuencia, no se resta y se avisa.
- Sin medio de cobro documentado, no hay cifra de neto: se dice
  «no publicado». Un medio sin comisión conocida (Airtm, ACH, Dots,
  Venmo) tampoco genera cifra.
- Onboarding sin paga: solo se avisa (Outlier, 30–90 min por proyecto,
  campo `unpaid_onboarding` en `platforms.json`); no entra en el cálculo
  mensual.
- Impuestos: solo una nota general (RESICO 1%–2,5% sobre lo cobrado,
  información general, no asesoría fiscal) con enlace a `/mexico/`.
  Nunca una deducción calculada.
- Validación: US$100 por PayPal en un pago dan US$94,49 tras la recepción
  y ~US$90,65 de neto — el ejemplo exacto de la guía
  (`test_compute_net_paypal_coincide_con_ejemplo_de_la_guia`).

## 2. Semáforo de veracidad y estabilidad del rol

**Dónde:** bloque en cada ficha de rol ES/EN + insignia compacta en las
tarjetas de rol de los listados.

**Cálculo (solo hechos de `roles.json` / `platforms.json`):**

| Dato | Fuente |
|---|---|
| Paga publicada | `role.pay` |
| Elegibilidad desde México documentada | `role.mexico_eligible is True` |
| Proceso de postulación documentado | `platform.apply_steps` no vacío |
| Duración del proyecto documentada | `role.project_duration` (campo nuevo) |

**Colores:** 4/4 verde («Información completa»), 3/4 ámbar
(«Información parcial»), 2 o menos rojo («Información incompleta»).
Etiquetado como «según lo documentado en esta página» — nunca como
garantía de contratación, paga ni estabilidad.

**Distribución actual (13 roles):** 1 verde (AnyoneAI, único con duración
documentada: proyecto de 2 meses, antes en su `pay_note`), 10 ámbar,
2 rojo (los 2 de TELUS, sin proceso documentado ni duración).

## Campos de datos nuevos (opcionales, `null` por defecto)

- `roles.json`: `project_duration` / `project_duration_en` (string o null).
- `platforms.json`: `unpaid_onboarding` / `unpaid_onboarding_en`
  (string o null).
- Esquemas `data/schemas/*.schema.json` actualizados en consecuencia.

Para que un rol suba a verde, basta documentar su duración en
`project_duration`; para que aparezca el aviso de onboarding sin paga,
basta rellenar `unpaid_onboarding` en su plataforma. Nada de esto se
inventa: el valor tiene que estar en la publicación o en la FAQ oficial.
