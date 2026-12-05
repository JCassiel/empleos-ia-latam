# Implementación #2 — Comparativas 1 vs 1 y "Alternativas a [Plataforma]" (plan Humans Wanted)

**Fecha:** 5 dic 2026, 15:10–15:29 CST (tarea Gemini, navegador del Mac; tiempo medido por el runtime).
**Estado:** 3 comparativas + 2 páginas de alternativas redactadas completas + estructura + backlog priorizado. NO editó el sitio (sin acceso al repo): el integrador (Manolo) aplica los cambios.
**Nota de modelo (importante):** Gemini 4 Neon (Alto) se negó 3 veces — incluso a una pregunta trivial de prueba — con negativas prefabricadas. El agente cambió al único modelo que funcionaba en la misma cuenta, Hydrogen Alto, que produjo los 5 borradores. Después verificó cada cifra contra las páginas en vivo de TrabajaIA, las corrigió y eliminó todas las fuentes externas que Gemini había añadido (Medium, YouTube, Reddit, etc.). El texto final usa SOLO datos de TrabajaIA. Donde el sitio no publica una cifra, dice "No publicado" / "Sin confirmar".
**Tipo de cambio del sitio el 5 dic 2026:** 1 USD = 19.76 MXN. Todos los ejemplos mensuales usan 20 h/semana × 4 semanas = 80 h/mes.

## Discrepancias en el sitio (para el integrador, NO resolver en silencio)

- Outlier: el directorio lista $6–8 USD/h, pero su ficha lista mediana $9 y rango $8–10 USD/h. Este entregable usa la ficha ($8–10, mediana $9).
- micro1: el directorio lista $16–45 USD/h, pero su ficha lista mediana $22.50 y rango $10–30 USD/h entre sus 2 tarifas. Este entregable usa el rango del directorio para el titular y la mediana/rango de la ficha donde se etiqueta.
- El conteo de roles abiertos en vivo suma 16 (Mercor 10, micro1 2, TELUS 1, Alignerr 1, AnyoneAI 1, Outlier 1; el resto 0), no los 17 del brief — verificar en el JSON antes de publicar. (El ítem 1 listó 2 roles de TELUS: Global AI Expert & Evaluator + Quality Assurance Rater. La diferencia está en TELUS: 1 vs 2.)

## 1) Las 22 plataformas (en vivo, 5 dic 2026)

1. Mercor — Expertos (ingeniería, datos, finanzas, matemáticas). $40–150 USD/h, mediana $60. 10 roles. Acepta México. Stripe, semanal. Proceso: solicitud, evaluación, entrevista, onboarding.
2. micro1 — Experto en español (México). $16–45 USD/h, mediana $22.50. 2 roles. Acepta México. Pago: No publicado. Entrevista en video con Zara, reclutadora de IA.
3. TELUS — Generalista. $9 USD/h. 1 rol. Acepta México.
4. Alignerr — Solo para expertos. $15–35 USD/h. 1 rol. Acepta México. Stripe/PayPal, semanal, viernes.
5. AnyoneAI — Finanzas. $30–60 USD/h. 1 rol.
6. Outlier — Generalista en español. $8–10 USD/h (directorio: $6–8), mediana $9. 1 rol en español, hasta $10. Acepta México. PayPal/Airtm/ACH, semanal, martes.
7. AfterQuery — $45–150 USD/h, mediana $80. 0 roles.
8. Appen — Por proyecto (ejemplo: $2.75 USD). 0 roles.
9. Babel Audio — $17.50–150 USD por hora de audio. 0 roles.
10. Begun (Ethos) — Finanzas. $70–150 USD/h. Elegibilidad desde México: Sin confirmar. 0 roles.
11. Claru — $35–55 USD/h. 0 roles.
12. DataAnnotation — Hasta $40 USD/h. Elegibilidad: Sin confirmar. Método, frecuencia y día de pago: No publicados. 0 roles.
13. DataForce — $54 USD/tarea (SME). 0 roles.
14. Handshake — Hasta $25 USD/h. 0 roles.
15. Lionbridge — $10 USD/h, audio en español. 0 roles.
16. Meridial — $8–65 USD/h. 0 roles.
17. Mindrift — Hasta $20 USD/h voz; especialistas hasta $110 USD/h. 0 roles.
18. OneForma — Mediana ~$10 USD/h. 0 roles.
19. Prolific — Desde $8 USD/h, recomendado $12 USD/h. 0 roles. Elegibilidad desde México no especificada en los datos consultados.
20. RemoExperts — Generalista. $30–70 USD/h. Elegibilidad: Sin confirmar. Pago: No publicado. Proceso: solicitud, evaluación, contrato, onboarding. 0 roles.
21. Terac — $40 USD/h anotación; $1,400 USD por problema aceptado (finanzas). 0 roles.
22. Turing — Varía por rol. 0 roles.
Roles de Mercor verificados (10): Ingeniero de Software $50–60; Especialista en Ingeniería Química $40–60; Especialista en Seguros $40–60; Especialista en Ciencia de Datos $40–60; Científico de Datos $40–60; Experto en Matemáticas $45–60; Desarrollador de Software $50–60; Escritor Creativo $50–60; Experto en Análisis Financiero $60–120; Analista de Mercado de Capitales $60–120. micro1: Spanish Bilingual Expert (Mexico) hasta $30; Spanish Audio Recording Expert (Mexico) hasta $20. Outlier: 1 rol en español, hasta $10.

## 2) Estructura de página (plantilla para el integrador — sitio estático, datos en JSON, build.py)

A. COMPARATIVA 1 vs 1 — slug propuesto: /comparativas/[a]-vs-[b]/
Frontmatter: title "A vs B: [pregunta de intención]", description (≤155 caracteres, con paga y México), slug, keywords, date: 2026-12-05, last_verified, platforms: [a, b], type: comparativa, faq (4 Q&A para esquema FAQ).
Secciones, en este orden: (1) H1 + veredicto en 2 líneas + caja "En resumen"; (2) Tabla comparativa (filas fijas: paga por hora USD/MXN, mediana, roles abiertos hoy, elegibilidad desde México, dificultad, tipo de trabajo, proceso de aplicación, método de pago, frecuencia, día de pago); (3) Paga; (4) Dificultad; (5) Elegibilidad desde México; (6) Tipo de trabajo; (7) Proceso de aplicación (paso a paso, solo si está publicado); (8) Ejemplo de ingreso mensual a 20 h/semana (80 h/mes, USD y MXN, tipo de cambio citado); (9) Para quién es cada una / veredicto por perfil; (10) Preguntas frecuentes (4); (11) Enlaces internos: /plataformas/[a], /plataformas/[b], /empleos/, y a la comparativa relacionada. Reglas: nunca presentar un tope ("hasta $X") como mediana; "No publicado"/"Sin confirmar" donde el sitio no lo publica; actualizar roles, medianas y tipo de cambio en cada build.
B. "ALTERNATIVAS A [PLATAFORMA]" — slug propuesto: /alternativas/[plataforma]/
Frontmatter: mismos campos, type: alternativas, target_platform.
Secciones: (1) H1 + para quién es la plataforma original y por qué buscar alternativas (rechazo, lista de espera, paga baja, 0 roles); (2) Tabla resumen de 6 alternativas (paga, mediana, roles hoy, elegibilidad desde México, método/frecuencia de pago); (3) Ficha corta por alternativa (paga, elegibilidad, por qué conviene, enlace a /plataformas/[x]); (4) Cómo elegir según perfil (experto / generalista / español / finanzas); (5) Preguntas frecuentes (4); (6) Enlaces internos a la plataforma original, a cada alternativa y a /empleos/.

## 3) Tres comparativas completas (listas para publicar)

### Página 1 — /comparativas/mercor-vs-outlier/
Title: Mercor vs Outlier: cuál paga más y cuál conviene desde México | Description: Mercor paga $40–150 USD/h (mediana $60) y Outlier $8–10 USD/h (mediana $9). Ambas aceptan México. Comparamos paga, dificultad, elegibilidad, trabajo y proceso. | Keywords: mercor vs outlier, mercor o outlier, cuánto paga mercor, cuánto paga outlier, trabajar en mercor desde méxico
# Mercor vs Outlier: cuál paga más y cuál conviene desde México
## Veredicto
Mercor paga mucho más: mediana $60 USD/h ($1,185.60 MXN/h) frente a $9 USD/h ($177.84 MXN/h) de Outlier. Pero son para perfiles distintos: Mercor es para expertos que superan solicitud, evaluación, entrevista y onboarding; Outlier es la puerta de entrada generalista en español. Si tienes el perfil experto, aplica primero a Mercor; si buscas empezar hoy sin especialidad, Outlier es el camino inmediato.
## Tabla comparativa: Mercor vs Outlier
| Criterio | Mercor | Outlier |
| Paga por hora | $40–150 USD ($790.40–$2,964.00 MXN) | $8–10 USD ($158.08–$197.60 MXN) |
| Mediana | $60 USD/h ($1,185.60 MXN) | $9 USD/h ($177.84 MXN) |
| Roles abiertos hoy | 10 | 1 (en español) |
| Elegibilidad desde México | Acepta México | Acepta México |
| Dificultad | Alta en la mayoría de roles (ver abajo) | Sencilla (rol en español) |
| Tipo de trabajo | Proyectos remotos para expertos: ingeniería, datos, finanzas, matemáticas | Trabajo generalista en español |
| Proceso de aplicación | Solicitud → evaluación → entrevista → onboarding | No publicado en detalle en TrabajaIA |
| Método de pago | Stripe | PayPal, Airtm o ACH |
| Frecuencia / día | Semanal | Semanal, martes |
Nota: equivalencias a 1 USD = 19.76 MXN (5 dic 2026).
## Paga
Mercor paga $51 USD más por hora en mediana que Outlier ($1,007.76 MXN/h más). El piso de Mercor ($40) ya es 4 veces el techo de Outlier ($10). Ambas pagan semanalmente: Mercor por Stripe; Outlier por PayPal, Airtm o ACH los martes.
## Dificultad
Mercor es exigente: 8 de sus 10 roles son de dificultad Alta (ingeniería, datos, seguros, finanzas), 1 Media (Matemáticas) y 1 Sencilla (Escritor Creativo). Outlier, con su rol en español, es de dificultad Sencilla y no exige esas especialidades.
## Elegibilidad desde México
Ambas aceptan México. La diferencia es la oferta: Mercor tiene 10 roles abiertos; Outlier, 1 rol en español.
## Tipo de trabajo
Mercor: proyectos de entrenamiento de IA para expertos (software, química, seguros, ciencia de datos, matemáticas, escritura creativa, finanzas, mercados de capitales). Outlier: tareas generalistas en español.
## Proceso de aplicación
Mercor: solicitud, evaluación, entrevista y onboarding. Outlier: el proceso detallado no está publicado en TrabajaIA; consulta la publicación original antes de aplicar. Regla del sitio: ninguna plataforma legítima te pide dinero para trabajar.
## Ejemplo de ingreso mensual a 20 horas por semana (80 h/mes)
Mercor (mediana $60): $4,800 USD/mes ($94,848 MXN/mes); rango $3,200–$12,000 USD/mes ($63,232–$237,120 MXN/mes). Outlier (mediana $9): $720 USD/mes ($14,227.20 MXN/mes); rango $640–$800 USD/mes ($12,646.40–$15,808 MXN/mes). Diferencia en medianas: $4,080 USD/mes ($80,620.80 MXN/mes) a favor de Mercor. Son estimaciones a tarifa por hora, no un salario garantizado: dependen de las horas y proyectos asignados.
## Para quién es cada una
Elige Mercor si eres experto en ingeniería, datos, finanzas o matemáticas y puedes superar una evaluación exigente. Elige Outlier si quieres empezar hoy desde México con trabajo generalista en español y un pago semanal claro. Muchos candidatos hacen ambas: Outlier para empezar y Mercor como objetivo de mayor paga. Ver fichas: /plataformas/mercor y /plataformas/outlier. Ver vacantes: /empleos/.
## Preguntas frecuentes
1. ¿Cuál paga más desde México, Mercor o Outlier? Mercor: $40–150 USD/h, mediana $60. Outlier: $8–10 USD/h, mediana $9.
2. ¿Mercor y Outlier aceptan trabajadores de México? Sí, ambas. Mercor tiene 10 roles abiertos; Outlier, 1 rol en español.
3. ¿Cómo y cuándo pagan? Mercor: semanal por Stripe. Outlier: semanal los martes por PayPal, Airtm o ACH.
4. ¿Qué perfil se necesita? Mercor busca expertos en ingeniería, datos, finanzas o matemáticas; Outlier es trabajo generalista en español.

### Página 2 — /comparativas/dataannotation-vs-outlier/
Title: DataAnnotation vs Outlier: cuál conviene para empezar desde México | Description: DataAnnotation paga hasta $40 USD/h, pero su elegibilidad desde México está sin confirmar y tiene 0 roles hoy. Outlier paga $8–10 USD/h, acepta México y tiene 1 rol. | Keywords: dataannotation vs outlier, dataannotation méxico, outlier vs dataannotation, dataannotation paga
Justificación de intención: DataAnnotation es una de las plataformas de entrenamiento de IA más buscadas del mundo y Outlier es la entrada generalista más conocida; la búsqueda "DataAnnotation vs Outlier" la hacen quienes comparan el techo alto de una con la accesibilidad confirmada de la otra.
# DataAnnotation vs Outlier: cuál conviene para empezar desde México
## Veredicto
Outlier conviene más para empezar hoy desde México: acepta México de forma confirmada, tiene 1 rol en español y paga cada semana los martes por PayPal, Airtm o ACH. DataAnnotation muestra un tope más alto (hasta $40 USD/h), pero su elegibilidad desde México está sin confirmar, tiene 0 roles listados hoy y su método, frecuencia y día de pago son No publicados. Elige DataAnnotation solo como segunda opción a vigilar; empieza por Outlier.
## Tabla comparativa: DataAnnotation vs Outlier
| Criterio | DataAnnotation | Outlier |
| Paga por hora | Hasta $40 USD (hasta $790.40 MXN) | $8–10 USD ($158.08–$197.60 MXN) |
| Mediana | No publicada | $9 USD/h ($177.84 MXN) |
| Roles abiertos hoy | 0 | 1 (en español) |
| Elegibilidad desde México | Sin confirmar | Acepta México |
| Dificultad | No publicada | Sencilla |
| Tipo de trabajo | Entrenamiento de IA (detalle no publicado en TrabajaIA) | Trabajo generalista en español |
| Proceso de aplicación | No publicado | No publicado en detalle en TrabajaIA |
| Método / frecuencia / día de pago | No publicados | PayPal, Airtm o ACH / semanal / martes |
## Paga
El tope de DataAnnotation ($40/h) es 4 veces el techo de Outlier ($10/h), pero es un máximo, no una mediana ni una tarifa garantizada: no hay mediana publicada para DataAnnotation. Outlier paga menos, pero con cifras verificadas y pago semanal confirmado.
## Dificultad
Outlier es de dificultad Sencilla en su rol en español. Para DataAnnotation no hay dificultad publicada en TrabajaIA, así que no se puede comparar este criterio con datos del sitio.
## Elegibilidad desde México
Outlier acepta México. DataAnnotation: elegibilidad sin confirmar y 0 roles hoy. No apliques a DataAnnotation esperando acceso inmediato desde México sin verificar primero la publicación original.
## Tipo de trabajo y proceso de aplicación
Outlier: trabajo generalista en español. DataAnnotation: entrenamiento de IA; su proceso no está publicado en TrabajaIA. En ambos casos, consulta la publicación original y no pagues por trabajar: ninguna plataforma legítima te pide dinero.
## Ejemplo de ingreso mensual a 20 horas por semana (80 h/mes)
Outlier (mediana $9): $720 USD/mes ($14,227.20 MXN/mes); rango $640–$800 USD/mes. DataAnnotation (escenario máximo teórico, solo con el tope de $40): hasta $3,200 USD/mes (hasta $63,232 MXN/mes). Ese máximo no es un ingreso esperado: no hay mediana publicada y hoy no hay roles listados.
## Para quién es cada una
Elige Outlier si quieres empezar hoy desde México. Vigila DataAnnotation si tu objetivo es una tarifa por hora más alta y puedes esperar a que publique roles y confirme elegibilidad desde México. Ver fichas: /plataformas/dataannotation y /plataformas/outlier. Ver vacantes: /empleos/.
## Preguntas frecuentes
1. ¿Cuál conviene más para empezar hoy desde México? Outlier: acepta México, tiene 1 rol en español y pago semanal confirmado. DataAnnotation tiene 0 roles hoy y elegibilidad sin confirmar.
2. ¿Cuánto pagan en pesos? A 1 USD = 19.76 MXN: Outlier $158.08–$197.60 MXN/h (mediana $177.84); DataAnnotation hasta $790.40 MXN/h (tope, no mediana).
3. ¿DataAnnotation acepta postulantes desde México? Sin confirmar en TrabajaIA, y hoy registra 0 roles listados.
4. ¿Cómo y cuándo pagan? Outlier: semanal los martes por PayPal, Airtm o ACH. DataAnnotation: método, frecuencia y día No publicados.

### Página 3 — /comparativas/mercor-vs-dataannotation/
Title: Mercor vs DataAnnotation: cuál paga más desde México | Description: Mercor paga $40–150 USD/h (mediana $60), acepta México y tiene 10 roles. DataAnnotation paga hasta $40 USD/h, con elegibilidad sin confirmar y 0 roles hoy. | Keywords: mercor vs dataannotation, dataannotation vs mercor, mercor o dataannotation, cuánto paga dataannotation
Justificación de intención: es la comparativa de "paga alta contra paga alta": las dos plataformas con mayor reconocimiento de marca en entrenamiento de IA; quien busca el mejor pago compara el piso de Mercor con el techo de DataAnnotation.
# Mercor vs DataAnnotation: cuál paga más desde México
## Veredicto
Mercor paga más y ofrece condiciones confirmadas para trabajar desde México. Su tarifa base de $40 USD/h ($790.40 MXN/h) ya iguala el tope máximo anunciado por DataAnnotation, y su mediana de $60 USD/h ($1,185.60 MXN/h) lo supera en $20 USD/h. Además, Mercor acepta México, tiene 10 roles abiertos y paga semanalmente por Stripe, mientras que DataAnnotation tiene 0 roles hoy, elegibilidad sin confirmar y pago No publicado.
## Tabla comparativa: Mercor vs DataAnnotation
| Criterio | Mercor | DataAnnotation |
| Paga por hora | $40–150 USD ($790.40–$2,964.00 MXN) | Hasta $40 USD (hasta $790.40 MXN) |
| Mediana | $60 USD/h ($1,185.60 MXN) | No publicada |
| Roles abiertos hoy | 10 | 0 |
| Elegibilidad desde México | Acepta México | Sin confirmar |
| Dificultad | Alta en 8 de 10 roles; 1 Media, 1 Sencilla | No publicada |
| Tipo de trabajo | Proyectos para expertos: ingeniería, datos, finanzas, matemáticas | Entrenamiento de IA (detalle no publicado) |
| Proceso de aplicación | Solicitud → evaluación → entrevista → onboarding | No publicado |
| Método / frecuencia de pago | Stripe / semanal | No publicados |
## Paga
Incluso comparando solo la mediana de Mercor ($60) con el tope de DataAnnotation ($40), Mercor paga $20 USD/h más ($395.20 MXN/h). El techo de Mercor ($150) es casi 4 veces el de DataAnnotation.
## Dificultad
Mercor es exigente (8 roles de dificultad Alta). Para DataAnnotation no hay dificultad publicada en TrabajaIA: su barrera real hoy no es la dificultad, es la falta de roles y la elegibilidad sin confirmar.
## Elegibilidad desde México
Mercor acepta México con 10 roles. DataAnnotation: sin confirmar y 0 roles hoy. Desde México, Mercor es hoy la única de las dos con acceso concreto.
## Tipo de trabajo y proceso de aplicación
Mercor: proyectos remotos para expertos, con proceso en cuatro pasos (solicitud, evaluación, entrevista, onboarding). DataAnnotation: proceso no publicado en TrabajaIA.
## Ejemplo de ingreso mensual a 20 horas por semana (80 h/mes)
Mercor (mediana $60): $4,800 USD/mes ($94,848 MXN/mes); rango $3,200–$12,000 USD/mes. DataAnnotation (máximo teórico, tope $40): hasta $3,200 USD/mes (hasta $63,232 MXN/mes), sin mediana publicada y sin roles hoy. La mediana de Mercor supera en $1,600 USD/mes ($31,616 MXN/mes) ese máximo teórico.
## Para quién es cada una
Elige Mercor si eres experto y quieres la mayor paga con acceso confirmado desde México. Considera DataAnnotation solo como opción a vigilar si no cumples el perfil experto de Mercor y prefieres esperar a que publique roles y confirme elegibilidad. Ver fichas: /plataformas/mercor y /plataformas/dataannotation. Ver vacantes: /empleos/.
## Preguntas frecuentes
1. ¿Cuál paga más, Mercor o DataAnnotation? Mercor: $40–150 USD/h, mediana $60. DataAnnotation: hasta $40 USD/h, sin mediana publicada.
2. ¿Ambas aceptan postulantes desde México? Mercor sí, con 10 roles. DataAnnotation: elegibilidad sin confirmar y 0 roles hoy.
3. ¿Cómo y cuándo pagan? Mercor: semanal por Stripe. DataAnnotation: método, frecuencia y día No publicados.
4. ¿Qué perfil pide Mercor? Expertos en ingeniería, datos, finanzas y matemáticas, con solicitud, evaluación, entrevista y onboarding.

## 4) Dos páginas "Alternativas" completas (listas para publicar)

### Página 4 — /alternativas/outlier/
Title: Alternativas a Outlier: 6 plataformas que pagan más desde México | Description: Outlier paga $8–10 USD/h. Mercor ($40–150), micro1 ($16–45), RemoExperts ($30–70), Alignerr ($15–35) y DataAnnotation (hasta $40) pagan más. Compara elegibilidad desde México. | Keywords: alternativas a outlier, plataformas como outlier, outlier alternativas, qué plataforma paga más que outlier
Justificación: Outlier es la plataforma de entrada más buscada y también la de paga más baja verificada; sus usuarios buscan activamente "alternativas a Outlier" cuando quieren ganar más.
# Alternativas a Outlier: 6 plataformas que pagan más desde México
## Para quién es Outlier y por qué buscar alternativas
Outlier es para empezar desde México con condiciones claras: acepta México, tiene 1 rol en español y paga cada semana los martes por PayPal, Airtm o ACH. Sus límites: paga $8–10 USD/h (mediana $9) y solo 1 rol abierto. Si quieres ganar más por hora o tener más vacantes, estas 6 alternativas pagan más.
## Tabla resumen de las 6 alternativas a Outlier
| Plataforma | Paga/h (USD) | Mediana | Roles hoy | Elegibilidad México | Pago |
| Mercor | $40–150 ($790.40–$2,964.00 MXN) | $60 ($1,185.60 MXN) | 10 | Acepta México | Stripe, semanal |
| micro1 | $16–45 ($316.16–$889.20 MXN) | $22.50 ($444.60 MXN) | 2 | Acepta México | No publicado |
| Alignerr | $15–35 ($296.40–$691.60 MXN) | No publicada | 1 | Acepta México | Stripe/PayPal, semanal, viernes |
| RemoExperts | $30–70 ($592.80–$1,383.20 MXN) | No publicada | 0 | Sin confirmar | No publicado |
| DataAnnotation | Hasta $40 (hasta $790.40 MXN) | No publicada | 0 | Sin confirmar | No publicado |
| Prolific | Desde $8 (desde $158.08 MXN); recomendado $12 ($237.12 MXN) | No publicada | 0 | No especificada | No publicado |
## Ficha de cada alternativa
1. Mercor — $40–150 USD/h, mediana $60. Acepta México, 10 roles, Stripe semanal. La que más paga y la que más vacantes tiene. Para expertos en ingeniería, datos, finanzas y matemáticas. /plataformas/mercor
2. micro1 — $16–45 USD/h, mediana $22.50 (2.5 veces la mediana de Outlier). Acepta México, 2 roles: Spanish Bilingual Expert (Mexico) hasta $30 y Spanish Audio Recording Expert (Mexico) hasta $20. Pago No publicado; entrevista en video con Zara, reclutadora de IA. /plataformas/micro1
3. Alignerr — $15–35 USD/h. Acepta México, 1 rol, solo para expertos. Paga semanal los viernes por Stripe o PayPal: la alternativa con pago más claro después de Mercor. /plataformas/alignerr
4. RemoExperts — $30–70 USD/h, generalista. Elegibilidad Sin confirmar, 0 roles hoy, pago No publicado. Conviene vigilarla por su rango, pero hoy no ofrece acceso inmediato. Proceso publicado: solicitud, evaluación, contrato, onboarding. /plataformas/remoexperts
5. DataAnnotation — Hasta $40 USD/h (4 veces el techo de Outlier). Elegibilidad Sin confirmar, 0 roles hoy, pago No publicado. Solo como opción a vigilar. /plataformas/dataannotation
6. Prolific — Desde $8 USD/h, recomendado $12. Comparte el piso de Outlier, pero su tarifa recomendada es mayor. 0 roles hoy; elegibilidad desde México no especificada en los datos consultados. /plataformas/prolific
## Preguntas frecuentes
1. ¿Qué alternativas a Outlier aceptan México y tienen roles hoy? Mercor (10 roles), micro1 (2) y Alignerr (1).
2. ¿Cuál alternativa paga más? Mercor: $40–150 USD/h, mediana $60.
3. ¿Qué plataformas tienen pago semanal confirmado? Mercor (Stripe, semanal) y Alignerr (Stripe/PayPal, semanal, viernes). Outlier paga semanal los martes. En micro1, RemoExperts, DataAnnotation y Prolific el pago es No publicado.
4. ¿Conviene esperar a RemoExperts, DataAnnotation o Prolific? Hoy no: las tres tienen 0 roles y, en RemoExperts y DataAnnotation, elegibilidad sin confirmar. Para aplicar hoy desde México, prioriza Mercor, micro1 o Alignerr.

### Página 5 — /alternativas/mercor/
Title: Alternativas a Mercor: 6 plataformas para expertos desde México | Description: Si te rechazaron en Mercor o estás en lista de espera, AfterQuery ($45–150, mediana $80), Begun ($70–150) y Alignerr ($15–35) son alternativas para expertos. | Keywords: alternativas a mercor, plataformas como mercor, mercor alternativas, me rechazaron en mercor
Justificación: Mercor es la plataforma mejor pagada y más buscada del directorio; sus rechazos y listas de espera generan la búsqueda "alternativas a Mercor" con alta intención.
# Alternativas a Mercor: 6 plataformas para expertos desde México
## Para quién es Mercor y por qué buscar alternativas
Mercor es para expertos en ingeniería, datos, finanzas y matemáticas: acepta México, tiene 10 roles, paga $40–150 USD/h (mediana $60) semanalmente por Stripe. Tres motivos para buscar alternativas: rechazo en su proceso de cuatro pasos (solicitud, evaluación, entrevista, onboarding); lista de espera o falta de cupo; o un perfil (por ejemplo, finanzas) que encaja mejor en otra plataforma.
## Tabla resumen de las 6 alternativas a Mercor
| Plataforma | Paga/h (USD) | Mediana / enfoque | Roles hoy | Elegibilidad México | Pago |
| AfterQuery | $45–150 ($889.20–$2,964.00 MXN) | Mediana $80 ($1,580.80 MXN) | 0 | No especificada | No especificado |
| Begun (Ethos) | $70–150 ($1,383.20–$2,964.00 MXN) | Finanzas | 0 | Sin confirmar | No especificado |
| RemoExperts | $30–70 ($592.80–$1,383.20 MXN) | Generalista | 0 | Sin confirmar | No publicado |
| micro1 | $16–45 ($316.16–$889.20 MXN) | Mediana $22.50 ($444.60 MXN) | 2 | Acepta México | No publicado |
| Alignerr | $15–35 ($296.40–$691.60 MXN) | Solo para expertos | 1 | Acepta México | Stripe/PayPal, semanal, viernes |
| AnyoneAI | $30–60 ($592.80–$1,185.60 MXN) | Finanzas | 1 | No especificada | No especificado |
## Ficha de cada alternativa
1. AfterQuery — $45–150 USD/h, mediana $80: supera el piso ($45 vs $40) y la mediana ($80 vs $60) de Mercor. 0 roles hoy; elegibilidad desde México no especificada. Vigílala si buscas el mayor pago para expertos. /plataformas/afterquery
2. Begun (Ethos) — $70–150 USD/h, finanzas. Tiene la tarifa mínima más alta de esta lista ($70). Elegibilidad Sin confirmar, 0 roles hoy. Solo para perfiles de finanzas que puedan esperar. /plataformas/begun
3. RemoExperts — $30–70 USD/h, generalista. Elegibilidad Sin confirmar, 0 roles hoy, pago No publicado. Rango competitivo, sin acceso inmediato. /plataformas/remoexperts
4. micro1 — $16–45 USD/h, mediana $22.50. Acepta México y tiene 2 roles hoy (la alternativa con más vacantes activas de esta lista). Pago No publicado; entrevista en video con Zara. /plataformas/micro1
5. Alignerr — $15–35 USD/h, solo para expertos. Acepta México, 1 rol, pago semanal los viernes por Stripe o PayPal. La alternativa experta con acceso y pago confirmados. /plataformas/alignerr
6. AnyoneAI — $30–60 USD/h, finanzas, 1 rol hoy. Elegibilidad desde México no especificada en los datos consultados. Opción en finanzas con vacante activa. /plataformas/anyoneai
## Preguntas frecuentes
1. ¿Qué alternativas a Mercor aceptan México y tienen roles hoy? micro1 (2 roles) y Alignerr (1 rol).
2. ¿Cuál alternativa supera la mediana de Mercor? AfterQuery: mediana $80 USD/h ($1,580.80 MXN/h), frente a $60 de Mercor. Tiene 0 roles hoy.
3. ¿Qué opciones hay en finanzas fuera de Mercor? AnyoneAI ($30–60, 1 rol) y Begun ($70–150, 0 roles, elegibilidad sin confirmar).
4. ¿Qué alternativa tiene pago confirmado como Mercor? Alignerr: semanal los viernes por Stripe o PayPal. Mercor paga semanal por Stripe.

## 5) Backlog priorizado (para generar después; no redactado aquí)

Comparativas, en orden de prioridad — P1 (misma audiencia / mayor brecha de paga / roles abiertos): Mercor vs micro1; Outlier vs micro1; Mercor vs RemoExperts; Outlier vs Alignerr; DataAnnotation vs micro1; Mercor vs AfterQuery. P2: Mercor vs Alignerr; Outlier vs RemoExperts; DataAnnotation vs RemoExperts; Mercor vs AnyoneAI; Outlier vs TELUS; Outlier vs Prolific. P3 (nicho / poca oferta actual, generar cuando aparezcan roles): Mercor vs Begun; Mercor vs Turing; DataAnnotation vs Appen; Outlier vs Appen; Mercor vs Claru; DataAnnotation vs Turing; Outlier vs Mindrift; Mercor vs Terac. Regla: no publicar una comparativa cuyas dos plataformas tengan 0 roles y sin elegibilidad confirmada desde México — publicarla como página "vigilar" en su lugar.
Páginas de alternativas, en orden de prioridad: Alternativas a DataAnnotation (P1 — mayor volumen de búsqueda externa, 0 roles hoy); Alternativas a micro1 (P1 — 2 roles, específica de México); Alternativas a RemoExperts (P1); Alternativas a Appen (P2); Alternativas a Turing (P2); Alternativas a Alignerr (P2); Alternativas a AfterQuery (P2); Alternativas a TELUS (P3); Alternativas a AnyoneAI (P3); Alternativas a Begun (P3); Alternativas a Claru (P3); Alternativas a DataForce (P3); Alternativas a Handshake (P3); Alternativas a Lionbridge (P3); Alternativas a Meridial (P3); Alternativas a Mindrift (P3); Alternativas a OneForma (P3); Alternativas a Prolific (P3); Alternativas a Terac (P3); Alternativas a Babel Audio (P3).
Notas de integración: añadir las 5 páginas al JSON/build.py con los slugs, frontmatter y enlaces internos dados; re-verificar roles, medianas y el tipo de cambio USD/MXN al construir (las cifras son del 5 dic 2026); resolver las dos discrepancias del sitio anotadas arriba (Outlier $6–8 vs $8–10; micro1 $16–45 vs $10–30 / mediana $22.50; total de roles en vivo 16 vs 17) antes de publicar; no trasladar las citas externas de Gemini a las páginas. El chat completo de Gemini con los cinco borradores queda en la pestaña de Gemini; las páginas fuente en vivo quedan en la pestaña de TrabajaIA.
