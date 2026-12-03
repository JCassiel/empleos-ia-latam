---
title: "Qué es un \"golden response\" y cómo escribirlo"
slug: "que-es-un-golden-response-y-como-escribirlo"
description: "La respuesta ideal de referencia que entrena y evalúa a los modelos: qué tiene que tener, cómo se escribe y qué errores evitar."
date: 2026-12-03
author: Cassiel
platform: null
tags: ["golden response", "escritura", "academia"]
dificultad: media
tiempo_min: 7
orden: 3
---

Un "golden response" es la respuesta ideal de referencia: el ejemplo de lo que una buena respuesta debe ser para una pregunta o instrucción dada. Los modelos aprenden de estos ejemplos (es parte de [RLHF](https://trabajaia.com/glosario/)) y los evaluadores los usan para comparar: una respuesta generada se mide contra la golden. Escribir buenas golden responses es uno de los trabajos más comunes del entrenamiento de IA.

Yo me postulé a los roles de español donde esto es el trabajo diario, y es lo primero que tienes que dominar: si no sabes escribir una buena respuesta de referencia, no hay forma de evaluar las demás. No es redacción creativa, es precisión: responder lo pedido, con datos correctos, completo y sin rodeos.

## Anatomía de un buen golden response

1. **Responde lo preguntado.** Ni más ni menos: si la instrucción pide tres puntos, da tres puntos. Si pide un resumen, resume; no agregues una introducción que nadie pidió.
2. **Datos correctos.** Todo lo que afirma tiene que ser verdad y comprobable. Un dato inventado convierte una respuesta por lo demás perfecta en una mala respuesta: es una [alucinación](https://trabajaia.com/glosario/) y es lo primero que miran los evaluadores.
3. **Completa.** Cubre todos los puntos de la instrucción. Una respuesta a medias, aunque sea correcta, no es golden.
4. **Clara y directa.** Frases cortas, orden lógico, sin rodeos. La claridad es un criterio en casi todas las [rúbricas](https://trabajaia.com/glosario/): si el lector tiene que releer, la respuesta falla.
5. **Con el tono y formato pedidos.** Si la instrucción pide un tono formal, no escribas coloquial. Si pide una lista, entrega una lista, no un párrafo.

## Ejemplo: mala vs. buena

Instrucción: "Explica en dos frases cómo hacer un presupuesto mensual."

**Mala respuesta:** "Hacer un presupuesto es muy importante para tus finanzas y te ayuda a organizarte mejor en la vida. Mucha gente no lo hace y luego se pregunta en qué se le fue el dinero, por eso es bueno empezar cuanto antes con esta práctica tan útil."

Falla en todo: no explica cómo se hace, repite lo obvio y gasta las dos frases sin decir nada.

**Buena respuesta:** "Primero anota todo lo que ganas en el mes y luego lista todos tus gastos, del más grande al más pequeño. Aparta un porcentaje fijo para ahorro antes de gastar en lo demás, y lo que queda es lo que puedes gastar sin pasarte."

Responde lo pedido, en dos frases, con pasos concretos y sin inventar nada.

## Errores típicos

- **Responder de más.** Agregar párrafos que nadie pidió no suma: diluye la respuesta y puede meter datos de más que luego hay que verificar.
- **Inventar datos.** Si no sabes el dato, no lo inventes: reformula sin él o di que depende. Un número inventado es peor que una respuesta más corta.
- **Copiar el estilo del prompt sin responder.** Repetir la pregunta con otras palabras no es responderla.
- **Dejar cabos sueltos.** Si empiezas una lista de tres pasos, termina los tres. Un paso faltante es una respuesta incompleta.

## Dónde se usa esto

Escribir y evaluar respuestas es el centro de los roles de evaluación en español: [Mexican Spanish Linguistic Expert de Mercor ($40 USD/hora)](https://trabajaia.com/empleos/mexican-spanish-linguistic-expert-mercor/), [Spanish Linguistic Expert de Mercor ($40 USD/hora)](https://trabajaia.com/empleos/spanish-linguistic-expert-mercor/), [Generalist for Queries Testing Vision de Mercor ($35 USD/hora)](https://trabajaia.com/empleos/generalist-for-queries-testing-vision-mercor/) y [Spanish Bilingual Expert de micro1 ($30 USD/hora)](https://trabajaia.com/empleos/spanish-bilingual-expert-mexico-micro1/). Antes de postular, practica: toma una pregunta cualquiera, escribe la golden en menos de 150 palabras y revísala contra los cinco puntos de arriba. Si cumple los cinco, ya sabes escribir una.
