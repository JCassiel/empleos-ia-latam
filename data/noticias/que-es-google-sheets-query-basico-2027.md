---
title: "Cómo usar QUERY en Google Sheets en 2027 (sin saber SQL avanzado)"
slug: "que-es-google-sheets-query-basico-2027"
description: "Aprende a filtrar, ordenar y resumir tablas en Google Sheets con la función QUERY en 5 minutos usando ejemplos reales de oficina."
category: "educacion"
date: "2026-12-25"
updated: "2026-12-25"
status: "published"
drafted_by: "Gemini"
approved_by: "Equipo Editorial TrabajaIA"
approved_at: "2026-12-25"
cover_image: "/assets/noticias/que-es-google-sheets-query-basico-2027.webp"
cover_alt: "Escritorio minimalista con cuaderno abierto, pluma y laptop"
cover_caption: "La función QUERY te permite traer solo las filas y columnas que necesitas sin copiar y pegar cada lunes."
cover_credit: "Foto real vía Pexels (ID 8092410, Licencia Pexels — uso libre)"
referral_id: ""
en_corto:
  - "`QUERY` en Google Sheets funciona como un **mini-SQL** dentro de tu hoja de cálculo."
  - "Sirve para **filtrar filas, elegir columnas y ordenar resultados** de forma automática cuando cambian los datos base."
  - "Dominar `SELECT`, `WHERE` y `ORDER BY` ya te ahorra horas de reportes manuales cada semana."
sources:
  - title: "Google Docs Editors Help — QUERY function"
    url: "https://support.google.com/docs/answer/3093343"
    date: "2026-10-01"
  - title: "Stack Overflow — Developer Survey 2026"
    url: "https://survey.stackoverflow.co/2026/"
    date: "2026-06-20"
---

Si cada semana filtras la misma hoja de cálculo, copias veinte filas a otra pestaña y las ordenas a mano, **`QUERY` te va a ahorrar mucho tiempo y errores humanos.**

## Ejemplo práctico en una línea

```text
=QUERY(A1:D100, "SELECT A, B, D WHERE C = 'Pagado' ORDER BY D DESC", 1)
```

| Parte de la fórmula | Qué hace |
| --- | --- |
| `A1:D100` | Rango de datos originales. |
| `SELECT A, B, D` | Elige solo las columnas que quieres mostrar. |
| `WHERE C = 'Pagado'` | Filtra únicamente las filas que cumplen la condición. |
| `ORDER BY D DESC` | Ordena de mayor a menor. |
| `1` | Indica que la primera fila son encabezados. |

## Veredicto editorial

**Nuestra recomendación:** si trabajas en administración, operaciones, ventas o análisis junior, prueba `QUERY` en una copia de tu próximo reporte semanal. Además, es un puente perfecto antes de aprender [SQL JOIN explicado fácil](/noticias/que-es-sql-join-explicado-facil-ejemplos-2027/). Revisa también [las 6 funciones esenciales de Excel y Sheets](/noticias/excel-funciones-esenciales-entrevistas-2027/).

## Preguntas frecuentes

### ¿`QUERY` existe también en Excel?
No con ese mismo nombre directo; en Excel se logra algo parecido combinando `FILTER`/`FILTRAR` o Power Query.

### ¿Qué error es el más común al usar `QUERY`?
Mezclar texto y números en la misma columna o usar comillas dobles donde van comillas simples para textos dentro de la consulta.
