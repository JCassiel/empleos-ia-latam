# Implementación #1 — Rigor en tarifas (plan Humans Wanted)

**Fecha:** 5 dic 2026, 15:10–15:14 CST (tarea Gemini Neon Alto, navegador del Mac; tiempo medido por el runtime).
**Estado:** textos + especificación entregados por Gemini. NO editó el sitio (sin acceso al repo): el integrador (Manolo) aplica los cambios.
**Chat Gemini:** (ver conversación de la tarea 65f077bf)

## Verificación en vivo (trabajaia.com, 17 roles, 6 plataformas con roles abiertos)

El agente abrió cada ficha de rol y la calculadora. Hallazgo clave: las fichas y la tabla "Compara roles reales" de la calculadora ya publican rangos completos, pero las tarjetas esconden el mínimo detrás de un solo "Hasta $…" máximo y luego lo multiplican por 25 h/semana en una cifra mensual. La calculadora ya lo dice con honestidad: "Estimado, no garantizado. Es una estimación bruta: la paga real depende del rol y de la plataforma. La mayoría de plataformas pagan por hora trabajada o por tarea, no hay sueldo fijo, y la disponibilidad de tareas varía." Los textos nuevos reutilizan la redacción del propio sitio.

Datos de paga verificados (USD/hora; fuente: cada ficha + tabla de la calculadora):
- Mercor — Business Strategy & Decision-Making Expert $200 (única); Finance Expert $60–$180; Rubrics Expert – Technology & Software $80–$120; Market Research Expert $120 (única); Rubrics Expert – Generalist $85–$110 (la plataforma indica 25 h/semana); Senior Product Evaluation Panelist $75–$100; Data Analysis Expert – Evaluator $80 (única); Spanish Linguistic Expert $40 (única); Mexican Spanish Linguistic Expert $40 (única); Generalist for Queries Testing Vision $35 (única; la plataforma indica 40 h/semana).
- micro1 — Spanish Bilingual Expert (Mexico) $30 (única); Spanish Audio Recording Expert (Mexico) $10–$20.
- TELUS Digital AI Community — Global AI Expert & Evaluator $45–$160; Quality Assurance Rater $9–$10.
- Alignerr — AI Trainer Specialist: paga no publicada.
- AnyoneAI — Financial Analysis & Accounting Expert $30–$60 (la plataforma indica 20 h/semana).
- Outlier — Android AI Evaluator $8–$10.
- Tipo de cambio del sitio el 5 dic 2026: 1 USD = 19.76 MXN (ExchangeRate-API).
- Fechas de verificación en las fichas: la mayoría 4 dic 2026; AnyoneAI 30 nov 2026; TELUS Global y Outlier 29 nov 2026; TELUS QA Rater 25 nov 2026.

## Parte 1 — Texto exacto de cada tarjeta (portada y /empleos/)

Plantilla (3 líneas): 1) tarifa por hora publicada — rango completo si existe, tarifa única si es un solo valor, "Paga no publicada" si no hay dato; sin "Hasta" delante de un rango o de una tarifa única. 2) Nota honesta, igual para todos los roles sin horas publicadas. 3) Fecha de verificación de esa ficha. El equivalente en MXN se mantiene solo para el tope, con la tasa del día, como ya hace el sitio: "(hasta ≈ $X MXN/hora)".

Nota estándar (roles sin horas publicadas):
"Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas."

Nota para los 3 roles con horas publicadas (no es una garantía; no se multiplica por nada):
"La plataforma indica [N] h/semana para este rol; no es una garantía de horas ni de sueldo fijo."

1. Business Strategy & Decision-Making Expert — Mercor
"$200 USD/hora (hasta ≈ $3,953 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

2. Finance Expert — Mercor
"$60–$180 USD/hora (hasta ≈ $3,557 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

3. Rubrics Expert – Technology & Software — Mercor
"$80–$120 USD/hora (hasta ≈ $2,372 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

4. Market Research Expert - Insights - AI Trainer — Mercor
"$120 USD/hora (hasta ≈ $2,372 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

5. Rubrics Expert – Generalist — Mercor
"$85–$110 USD/hora (hasta ≈ $2,174 MXN/hora)
La plataforma indica 25 h/semana para este rol; no es una garantía de horas ni de sueldo fijo.
Verificado el 4 de diciembre de 2026."

6. Senior Product Evaluation Panelist – Enterprise/B2B Software (Pilot) — Mercor
"$75–$100 USD/hora (hasta ≈ $1,976 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

7. Data Analysis Expert - Evaluator — Mercor
"$80 USD/hora (hasta ≈ $1,581 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

8. Spanish Linguistic Expert — Mercor
"$40 USD/hora (hasta ≈ $790 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

9. Mexican Spanish Linguistic Expert — Mercor
"$40 USD/hora (hasta ≈ $790 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

10. Generalist for Queries Testing Vision — Mercor
"$35 USD/hora (hasta ≈ $692 MXN/hora)
La plataforma indica 40 h/semana para este rol; no es una garantía de horas ni de sueldo fijo.
Verificado el 4 de diciembre de 2026."

11. Spanish Bilingual Expert (Mexico) — micro1
"$30 USD/hora (hasta ≈ $593 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

12. Spanish Audio Recording Expert (Mexico) — micro1
"$10–$20 USD/hora (hasta ≈ $395 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

13. Global AI Expert & Evaluator — TELUS Digital AI Community
"$45–$160 USD/hora (hasta ≈ $3,162 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 29 de noviembre de 2026."

14. Quality Assurance Rater, Spanish speakers in Mexico — TELUS Digital AI Community
"$9–$10 USD/hora (hasta ≈ $198 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 25 de noviembre de 2026."

15. AI Trainer Specialist — Alignerr
"Paga no publicada
La plataforma no publica la tarifa para este rol. Pregunta la tarifa antes de aceptar; las horas no están garantizadas.
Verificado el 4 de diciembre de 2026."

16. Financial Analysis & Accounting Expert — AnyoneAI
"$30–$60 USD/hora (hasta ≈ $1,186 MXN/hora)
La plataforma indica 20 h/semana para este rol; no es una garantía de horas ni de sueldo fijo.
Verificado el 30 de noviembre de 2026."

17. Android AI Evaluator - Spanish (Mexico) — Outlier
"$8–$10 USD/hora (hasta ≈ $198 MXN/hora)
Sin sueldo fijo: se paga solo por hora trabajada y las horas no están garantizadas.
Verificado el 29 de noviembre de 2026."

Regla para el futuro (para el integrador, no texto visible): si la plataforma publica un rango, la tarjeta muestra el rango completo, nunca solo el tope. Si publica una sola tarifa, se muestra sin "Hasta". Si no publica nada, "Paga no publicada" y nunca una cifra de otra fuente.

## Parte 2 — Sección/página nueva, lista para pegar

Título de la página: "Cómo verificamos cada vacante"
URL propuesta: trabajaia.com/como-verificamos/
Texto completo:

"Cómo verificamos cada vacante

TrabajaIA es un agregador: reunimos vacantes de entrenamiento de IA publicadas por otras plataformas y las explicamos en español. No somos la empresa que contrata. Por eso verificamos cada dato contra la publicación original antes de mostrarlo, y te decimos qué verificamos, cuándo y qué no podemos prometerte.

Qué verificamos en cada rol

Cada ficha pasa por cuatro comprobaciones, que son las que ves en el semáforo de la ficha:
1. Paga publicada. Que la plataforma publique una tarifa por hora y cuál es: una tarifa única o un rango.
2. Elegibilidad desde México. Que la publicación diga que puedes postularte desde México.
3. Proceso de postulación. Que los pasos para postularte estén documentados.
4. Duración del proyecto. Si la plataforma dice cuánto dura el proyecto o si es por tareas.
Cada comprobación se marca como "Documentado" o "No documentado". "No documentado" no significa que no exista: significa que no lo encontramos en la publicación original y que no vamos a inventarlo.

Fecha de última revisión

Cada ficha muestra su fecha de verificación, por ejemplo: "Verificado el 4 de diciembre de 2026". Esa es la fecha en que contrastamos por última vez la paga y la elegibilidad con la publicación original. Revisamos las fichas a diario, pero una vacante puede cambiar o cerrarse entre una revisión y la siguiente: antes de postularte, confirma la paga, la disponibilidad y los países elegibles en la publicación original. Si una ficha lleva más de 7 días sin verificar, lo decimos en la propia ficha.

Qué significa cada campo de paga

— Tarifa por hora. Lo que la plataforma dice que paga por cada hora de trabajo aprobada. Es el único dato de paga que mostramos como hecho.
— Rango ($60–$180 USD/hora). La plataforma publica un mínimo y un máximo. El mínimo es lo que puede pagarte al empezar o en las tareas peor pagadas; el máximo es el tope del rango, no lo que gana todo el mundo. Tu tarifa real depende de tu perfil, de la especialidad y del proyecto.
— Tarifa única ($200 USD/hora). La plataforma publica una sola tarifa para ese rol, sin rango.
— Hasta ($X USD/hora). Solo lo usamos cuando la plataforma publica un tope sin mínimo. "Hasta" significa tope, no promesa.
— Paga no publicada. La plataforma no publica la tarifa de ese rol. No mostramos ninguna cifra en su lugar: pregunta la tarifa en el proceso antes de aceptar.
— Bruto. Antes de comisiones de cobro y antes de impuestos. Lo que te descuentan depende del medio de cobro y de tu situación fiscal; lo explicamos en cada ficha y en la calculadora.
— Equivalente en MXN (≈ $X MXN/hora). Una conversión aproximada de la tarifa en dólares con el tipo de cambio del día, para orientarte. No es lo que recibirás: el tipo de cambio cambia y el medio de cobro aplica sus propias comisiones y su propio tipo de cambio.
— Sin sueldo mensual. No publicamos un sueldo mensual por rol. Las plataformas pagan por hora trabajada o por tarea, no hay sueldo fijo y las horas no están garantizadas, así que multiplicar la tarifa máxima por 25, 30 o 40 horas sería inventar un ingreso. Si quieres hacer tus cuentas, usa la calculadora: ahí tú eliges la tarifa y las horas, y el resultado dice siempre "Hasta" y "Estimado, no garantizado".

Por qué no mostramos un sueldo mensual

Porque sería falso. Un rol puede pagar $200 USD/hora y darte 0 horas esa semana: los proyectos se asignan por disponibilidad, las tareas se acaban y un proyecto puede cerrarse sin aviso. La tarifa máxima tampoco es la tarifa típica: dentro de un rango como $60–$180 USD/hora, lo que te paguen depende de tu experiencia y del proyecto. Mostrar "Hasta $21,650 USD/mes" a partir de $200 × 25 horas es multiplicar el mejor caso por unas horas que nadie te garantiza. Preferimos que veas la tarifa real por hora y decidas con esa cifra.

Assessments y onboarding no se pagan

El proceso de selección no es trabajo pagado. Las pruebas de habilidad, los assessments, las entrevistas y el onboarding (la formación inicial de cada proyecto) no se pagan, salvo que la ficha del rol diga expresamente lo contrario. Por ejemplo, en Outlier el onboarding de cada proyecto toma de 30 a 90 minutos y no se paga. No cuentes ese tiempo como horas trabajadas ni como ingreso.

Cómo gana dinero TrabajaIA

La postulación es gratis para ti. Cómo ganamos dinero: si te aceptan por un enlace de referido, la plataforma puede pagarnos una comisión. Eso nunca cambia lo que te pagan a ti: la comisión la paga la plataforma, no sale de tu tarifa. No cobramos por postularte, no vendemos tus datos y no te pedimos ningún pago para aplicar. Los enlaces de "Aplicar" son enlaces de referido y así lo decimos en cada ficha.

Qué no podemos garantizarte

No es una garantía de contratación, paga ni estabilidad: las condiciones las pone la plataforma y pueden cambiar. No podemos asegurar que te acepten, cuántas horas te darán, cuánto durará el proyecto ni que la vacante siga abierta. Lo que sí garantizamos es el método: mostrarte solo lo que está publicado, decirte cuándo lo verificamos y decirte cuando algo no está documentado.

¿Ves un dato desactualizado? Escríbenos a contacto@trabajaia.com y lo revisamos.

Última revisión de esta página: 5 de diciembre de 2026."

Ubicación: página propia en /como-verificamos/ (enlazada en el pie, junto a "Cómo ganamos dinero"), más un bloque resumen en la portada después de los roles destacados con el título "Cómo verificamos cada vacante" y el enlace "Leer cómo verificamos cada vacante →", más un enlace "¿Cómo verificamos esta tarifa?" en cada tarjeta y en el encabezado de /empleos/, y un enlace desde "Una aclaración honesta" en /calculadora/. El FAQ de la portada ("¿Cuánto pagan?") se conserva como está —ya es honesto: "Las tarifas publicadas van de $8 USD a $200 USD por hora. La tarifa depende del proyecto y de la plataforma. El máximo publicado no garantiza ingresos"— y se le añade el enlace a la nueva página.

## Parte 3 — Especificación de cambios (para build.py / JSON)

A. QUITAR (tarjetas de portada y /empleos/, y fichas de rol):
1. Toda cifra mensual por rol: "Hasta $X USD/mes aprox.", su equivalente "≈ $X MXN/mes" y la coletilla "estimado a 25 h/semana" (o 20/40 h). En la portada, las 6 tarjetas destacadas muestran hoy, por ejemplo, "Hasta $21,650 USD/mes (hasta ≈ $427,860 MXN/mes) · estimado a 25 h/semana" (Business Strategy) y "Hasta $17,320 USD/mes" (TELUS Global): se elimina esa línea completa.
2. El encabezado de /empleos/ "Hasta $200 USD/hora · Hasta $21,650 USD/mes aprox. · estimado a 25 h/semana" y el selector de horas en la medida en que recalcule un mensual por rol. Nuevo encabezado: "Hasta $200 USD/hora · La tarifa máxima publicada entre los roles. Sin sueldo fijo: las horas no están garantizadas."
3. En cada ficha: la línea "Hasta $X USD/mes aprox. · estimado a N h/semana" y el encabezado "Bruto de hasta $X USD/mes (tope $Y/hora · N h/semana, estimado)". Sustituir por "Bruto por hora: hasta $Y USD/hora. El ingreso mensual depende de las horas que la plataforma realmente te pague."
4. La tabla de comisiones de "Bruto vs neto" basada en el mensual ($1,082 en Outlier, etc.): no puede quedarse con base mensual. Opción recomendada: eliminar la tabla mensual y dejar la frase "El neto depende de las horas que realmente te paguen y del medio de cobro; calcúlalo en la calculadora" con enlace a /calculadora/. Si se conserva un ejemplo, debe recalcularse desde la guía de pagos con una base explícita (por ejemplo, "por cada $100 USD brutos") y decirlo; no reutilizar las cifras del mensual eliminado. Los textos de impuestos (RESICO 1%–2,5%) se conservan.
5. La barra de rango "$0 – $60 – $120" de las fichas: su escala es fija y falsa para casi todos los roles (marca $120 como tope en un rol de $200 y en uno de $10). Quitarla, o reescalarla por rol a [0, tope del rol]. Recomendado: quitarla; el rango numérico ya dice lo mismo.

B. MOSTRAR (tarjetas y fichas):
1. Tarjeta: tarifa por hora (rango completo, tarifa única o "Paga no publicada"), nota de horas (Parte 1) y "Verificado el [fecha]" con la fecha que ya tiene cada ficha.
2. Ficha: el rango completo en el encabezado (hoy solo dice "Hasta $X"; el rango solo existe en el alt de la imagen y en la calculadora). Añadir junto a la tarifa la nota de horas y un enlace "¿Cómo verificamos esta tarifa? → /como-verificamos/".
3. Ficha: si la plataforma publica horas (hoy solo 3 roles: Rubrics Generalist 25 h, Generalist Queries 40 h, AnyoneAI 20 h), mostrarlas como dato ("La plataforma indica N h/semana") sin convertirlas en mensual.
4. Conservar sin cambios: dificultad, plataforma, modalidad remota, semáforo de 4 datos, fecha de verificación, pasos de postulación, advertencias, roles relacionados (ya muestran "$45–$160/hora", formato correcto) y el aviso de referidos ("Cómo ganamos dinero: si te aceptan por un enlace de referido, la plataforma puede pagarnos una comisión. Eso nunca cambia lo que te pagan a ti.").

C. DATOS (JSON/build.py):
1. Campos por rol: pay_min_usd (null si tarifa única o no publicada), pay_max_usd, pay_published (bool), hours_published (null salvo los 3 roles citados), verified_date (fecha ISO que ya existe). Eliminar del render de tarjetas/fichas: monthly_usd, monthly_mxn, estimated_hours_per_week.
2. El MXN por hora se sigue generando con la tasa del día (hoy 19.76 MXN/USD, fuente ExchangeRate-API) y no se escribe a mano en el JSON.
3. La calculadora NO se toca en su lógica (es el único sitio donde el usuario introduce sus propias horas y el resultado dice "Hasta" + "Estimado, no garantizado"), pero su tabla "Compara roles reales" debe seguir mostrando el rango completo y su nota "El mensual es una estimación ('hasta') con el tope de la paga". Añadirle un enlace a /como-verificamos/.

D. INCONSISTENCIAS ENCONTRADAS AL VERIFICAR (corregir en la misma pasada; la eliminación del mensual las resuelve en su mayoría):
1. Mensual de lista vs. mensual de ficha: Generalist Queries $3,789/mes en lista (25 h) frente a $6,062/mes en su ficha (40 h); AnyoneAI $6,495/mes en lista (25 h) frente a $5,196/mes en su ficha (20 h); Outlier y TELUS QA $1,083/mes en lista frente a $1,082/mes en sus fichas (redondeo de 10 × 25 × 4,33 = 1.082,5). Causa: la lista aplica un selector global de 25 h y la ficha las horas del rol.
2. Rangos de plataforma vs. roles: el directorio dice Mercor $40–$150/hora pero sus roles van de $35 a $200; TELUS $9/hora pero su rol Global paga $45–$160; Outlier $6–$8/hora pero su rol paga $8–$10; micro1 $16–$45/hora pero sus roles pagan $10–$30; Alignerr $15–$35/hora pero su rol dice "Paga no publicada". Corregir derivando el rango de plataforma de los roles verificados, o etiquetarlo como orientativo de la plataforma, nunca como dato de un rol.
3. Conversión MXN de $200: el sitio muestra ≈ $3,953 MXN/hora, pero 200 × 19,76 = $3,952. Unificar redondeo y fuente de la tasa en build.py.
4. "Verificado hoy" en la portada no debe usarse como fecha de verificación de un rol: cada tarjeta muestra su propia fecha (la más antigua es TELUS QA Rater, 25 de noviembre de 2026).

E. ACEPTACIÓN (checklist para el integrador): ninguna tarjeta ni ficha contiene "USD/mes" ni "MXN/mes" (excepto la calculadora); las 17 tarjetas muestran rango completo, tarifa única o "Paga no publicada"; la nota de horas aparece en las 17; cada tarjeta muestra su fecha de verificación; /como-verificamos/ existe y está enlazada desde portada, /empleos/, cada ficha y el pie; la calculadora sigue funcionando sin cambios de lógica.

Fuentes verificadas en vivo el 5 de diciembre de 2026: https://trabajaia.com/ , https://trabajaia.com/empleos/ , https://trabajaia.com/calculadora/ y las 17 fichas en https://trabajaia.com/empleos/<rol>-<plataforma>/.
