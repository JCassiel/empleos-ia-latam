---
title: "Python básico para evaluar código"
slug: "python-basico-para-evaluar-codigo"
description: "No necesitas programar de cero: necesitas leer código Python, detectar qué está mal y explicar por qué, como lo piden los roles de evaluación."
date: 2026-12-03
author: Cassiel
platform: null
tags: ["python", "código", "academia"]
dificultad: media
tiempo_min: 10
orden: 4
---

Varios de los roles mejor pagados piden evaluar código, no escribirlo desde cero. La habilidad es otra: leer un programa, entender qué se supone que hace y decir qué está mal, dónde y por qué. No necesitas ser programador profesional: necesitas lo básico de Python y criterio para revisar.

Yo no soy programador: estudié Administración de Empresas y estoy aprendiendo Python porque es lo que piden estos roles. Hice el Data Analyst en Python de DataCamp y me sirvió justo para esto: leer código y decir qué está mal, no para construir aplicaciones. Si yo pude entrarle así, tú también: empieza por leer código, no por escribirlo.

## Lo mínimo para leer Python

- **Variables y tipos:** un nombre guarda un valor (`total = 0`, `nombre = "Ana"`, `precios = [10, 20, 30]`).
- **Funciones:** `def suma(a, b):` define un bloque que recibe datos y devuelve un resultado con `return`.
- **Condicionales:** `if`, `elif`, `else` deciden qué se ejecuta según una condición.
- **Bucles:** `for x in lista:` repite algo por cada elemento; `while` repite mientras se cumpla una condición.
- **Listas y diccionarios:** `lista[0]` es el primer elemento; `datos["nombre"]` busca por clave.

Con eso lees la mayoría del código que aparece en las evaluaciones. Lo demás se busca en el momento: nadie memoriza toda la librería estándar.

## 4 errores típicos (y cómo detectarlos)

**1. Se salta un elemento (off-by-one).** El código suma todos los precios menos el primero:

```python
def total(precios):
    suma = 0
    for i in range(1, len(precios)):
        suma += precios[i]
    return suma
```

`range(1, ...)` empieza en el segundo elemento. Si la lista tiene un solo precio, devuelve 0. El arreglo: `range(len(precios))`.

**2. Promedio de una lista vacía.** El código divide entre la cantidad sin revisar si hay datos:

```python
def promedio(numeros):
    return sum(numeros) / len(numeros)
```

Con `numeros = []`, esto falla con división por cero. El arreglo: revisar primero `if not numeros: return 0` (o el valor que pida la tarea).

**3. Ordena al revés de lo pedido.** El código corre sin errores, pero responde mal:

```python
def ordenar_menor_a_mayor(numeros):
    return sorted(numeros, reverse=True)
```

`reverse=True` ordena de mayor a menor: el nombre de la función dice una cosa y el código hace la contraria. Este es el error más tramposo, porque el programa no falla: solo está mal. Siempre compara lo que el código hace con lo que la tarea pedía.

**4. Compara con `is` en vez de `==`.** `is` pregunta si dos cosas son el mismo objeto, no si valen lo mismo:

```python
if estado is "listo":
    print("ya está")
```

Con textos cortos a veces funciona por casualidad; con textos construidos en el programa, falla. El arreglo: `if estado == "listo":`.

## Cómo escribir el comentario de evaluación

Un buen comentario tiene cuatro partes, en este orden:

1. **Qué está mal:** "la función se salta el primer precio".
2. **Dónde:** "en el `range(1, ...)` de la línea del bucle".
3. **Por qué importa:** "con un solo precio devuelve 0 en vez del precio".
4. **Cómo se arregla:** "cambiar a `range(len(precios))`".

Sin el "por qué", el comentario no enseña nada. Sin el "cómo se arregla", obliga a adivinar. Y nunca escribas "está mal" sin señalar dónde: eso no es evaluar, es opinar.

## Qué estudiar si puedes

Mi ruta, por si te sirve de referencia: primero SQL y Python a nivel analista — yo completé el Associate Data Analyst en SQL y el Data Analyst en Python de DataCamp. El Associate Data Engineer en SQL lo tengo en curso, no terminado: nunca lo listes como terminado en tu CV, ni este ni ningún certificado en curso. Para evaluar código no necesitas ser ingeniero: con leer Python, detectar errores y explicarlos ya tienes lo que piden los roles. Si quieres ir más allá, el siguiente paso es practicar con código real, no otro curso.

## Dónde se usa esto

Evaluar código es lo que piden el [Data Analysis Expert de Mercor ($80 USD/hora)](https://trabajaia.com/empleos/data-analysis-expert-evaluator-mercor/) y el [Rubrics Expert Technology & Software de Mercor ($80–120 USD/hora)](https://trabajaia.com/empleos/rubrics-expert-technology-software-mercor/), y es parte del trabajo de anotación y revisión en [Terac](https://trabajaia.com/plataformas/terac) (anotación a $40 USD/hora; $1,400 por problema aceptado en finanzas). Practica con código real: abre cualquier ejemplo corto, busca el error a propósito y escribe el comentario con las cuatro partes. Si puedes explicar el error sin ejecutar el código, ya sabes evaluarlo. El módulo siguiente, [Revisión de código: qué miran los evaluadores](https://trabajaia.com/academia/revision-de-codigo-que-miran-los-evaluadores), sigue desde aquí.
