---
title: "Revisión de código: qué miran los evaluadores"
slug: "revision-de-codigo-que-miran-los-evaluadores"
description: "Las cinco dimensiones de una buena revisión de código: corrección, casos borde, claridad, eficiencia y seguridad, con ejemplos de cada una."
date: 2026-12-03
author: Cassiel
platform: null
tags: ["código", "revisión", "academia"]
dificultad: alta
tiempo_min: 8
orden: 5
---

Revisar código no es decir si "se ve bien". Es verificar, dimensión por dimensión, si el código hace lo que la tarea pedía y si lo hace de forma que otros puedan confiar en él. Los evaluadores miran cinco cosas, en este orden de importancia.

En Mercor Studio me tocó verificar documentación y flujos de trabajo, y aprendí lo mismo que aplica aquí: el que revisa no opina, verifica. No se trata de si el código te gusta, sino de si cumple lo que pedía la tarea y si alguien más puede confiar en él después.

## Las cinco dimensiones

**1. Corrección.** ¿Hace lo que pedía la tarea? Es la primera y la que más pesa: un código que corre pero responde mal está mal, aunque sea elegante. Compara siempre el resultado con lo pedido, no con lo que el código parece hacer.

**2. Casos borde.** ¿Qué pasa con la entrada vacía, el cero, el número negativo, el texto inesperado? El código que solo funciona con el ejemplo feliz es el que más falla en producción. Prueba mentalmente al menos un caso borde por función: lista vacía, valor cero, entrada con el formato contrario al esperado.

**3. Claridad.** ¿Se entiende leyendo una vez? Nombres que dicen lo que guardan, funciones cortas que hacen una sola cosa, sin trucos innecesarios. El código confuso no es código inteligente: es código que nadie podrá mantener.

**4. Eficiencia.** ¿Hace el trabajo sin desperdiciar recursos de forma absurda? No se trata de micro-optimizar: se trata de detectar lo obvio, como buscar un elemento recorriendo toda la lista dentro de otro bucle que también recorre toda la lista.

**5. Seguridad básica.** ¿Confía en datos que no debería? Un programa que ejecuta lo que el usuario escribe sin revisarlo, o que guarda una contraseña en texto plano, tiene un problema aunque todo lo demás esté bien.

## La trampa del código que corre pero está mal

Mira este ejemplo: la tarea pide contar cuántos números pares hay en una lista.

```python
def contar_pares(numeros):
    total = 0
    for n in numeros:
        if n % 2 == 1:
            total += 1
    return total
```

El programa corre sin errores y devuelve un número. Pero cuenta los impares: `n % 2 == 1` es verdadero para los impares. Si el evaluador solo mira que "corre y devuelve algo", aprueba un código incorrecto. Por eso la corrección se verifica contra la tarea, no contra el programa mismo: lee la tarea, calcula a mano el resultado esperado con un ejemplo pequeño y compáralo con lo que el código devuelve.

## Cómo estructurar una revisión

1. **Resumen en una frase:** qué hace el código y si cumple la tarea.
2. **Hallazgos por gravedad:** primero lo que rompe la corrección, luego los casos borde, al final estilo y claridad. Un hallazgo de estilo nunca va antes que un error de lógica.
3. **Sugerencia concreta por hallazgo:** qué cambiar y por qué, con el fragmento corregido si cabe en una línea.

## Errores del revisor

- **Puntuar el estilo como si fuera corrección.** Un nombre de variable feo no es un error de lógica: no lo trates como tal.
- **Pasar por alto el caso borde.** Si no probaste la lista vacía, no verificaste el código: lo hojeaste.
- **Aceptar código que no probó.** Si no puedes decir qué devuelve con un ejemplo concreto, no lo apruebes.
- **Escribir "está mal" sin decir dónde.** Igual que en el módulo de [Python básico para evaluar código](https://trabajaia.com/academia/python-basico-para-evaluar-codigo): qué, dónde, por qué y cómo se arregla.

## Dónde se usa esto

Es la habilidad que piden el [Data Analysis Expert de Mercor ($80 USD/hora)](https://trabajaia.com/empleos/data-analysis-expert-evaluator-mercor/) y el [Rubrics Expert Technology & Software de Mercor ($80–120 USD/hora)](https://trabajaia.com/empleos/rubrics-expert-technology-software-mercor/). Practica con el módulo anterior y con este: toma un fragmento corto, revísalo con las cinco dimensiones y escribe la revisión completa. Si tu revisión señala el error exacto y dice cómo arreglarlo, ya sabes revisar código.
