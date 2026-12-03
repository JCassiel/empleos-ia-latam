# Post 2: comparativa de pagas — reconciliación con las 22 plataformas

> Preparado 3 dic 2026 (madrugada). **No publicado: el plan semanal exige
> la aprobación de Cassiel antes de publicar esta actualización.**
> Cuando apruebe, se pega la tabla propuesta en
> `data/posts/comparativa-pagas-plataformas-ia-2026.md` (y se actualiza la
> fecha con `updated: <fecha de publicación>`).

## Estado actual (verificado contra `data/platforms.json`)

La tabla del post cubre **19 de 22 plataformas**. Las 19 cifras coinciden
con `pay_range` de `platforms.json` (revisado 3 dic 2026, sin discrepancias).
Faltan las 3 plataformas que entraron en el lote P2-1 (dic 2026):

| Plataforma | Paga por hora (`pay_range`) | Acepta México | Referido |
|---|---|---|---|
| AfterQuery | $45–150 USD/hora (típico; mediana $80) | Sí | No (pendiente de sesión) |
| Prolific | Desde $8 USD/hora por estudio (mínimo por hora estimada; recomendado $12) | Sí | No (pendiente de sesión) |
| Babel Audio | $17.50–150 USD por hora de audio (según proyecto) | Sí | No (pendiente de sesión) |

## Filas propuestas (para pegar en la tabla, en orden de paga)

> `Entrada` e `Ideal para` son **propuestas editoriales** a partir del
> campo `focus` de `platforms.json` — confirmar con Cassiel antes de
> publicar, porque no salen de un dato estructurado.

| Plataforma | Paga por hora | Entrada | Ideal para |
|---|---|---|---|
| AfterQuery | $45–150 USD/hora (típico; mediana $80) | Media–alta | Evaluación experta (finanzas, legal, ciencia); paga alta con mediana de $80 |
| Prolific | Desde $8 USD/hora por estudio | Sencilla | Estudios de investigación; entrada fácil, paga por estudio |
| Babel Audio | $17.50–150 USD por hora de audio | Media | Voz para IA: conversación, doblaje y transcripción |

## Otros ajustes al publicar

- **Sección "¿Cuál me conviene?":** añadir AfterQuery en "Quieres lo máximo
  y tienes el nivel" ($45–150) y Prolific en "Sin experiencia y sin inglés
  avanzado" (entrada fácil, paga por estudio). Babel Audio va con las de
  voz/audio (junto a Lionbridge y Mindrift voz).
- **Piso personal ($10/hora):** Prolific arranca en $8/hora por estudio,
  por debajo del piso de Cassiel — igual que Outlier ($6–8) y TELUS ($9),
  que el post ya enmarca como "puerta de entrada, no para vivir". No cambia
  el texto de esa sección.
- **Aviso "Ojo: la elegibilidad desde México de DataAnnotation y Begun aún
  no está confirmada":** sigue vigente (`mexico_eligible: unverified` en
  ambas, verificado 3 dic 2026). No tocar.
- **Fecha:** al publicar, añadir `updated: 2026-12-0X` en el frontmatter
  (la guía ya muestra "Actualizado el" y `dateModified` en el JSON-LD).

## Qué NO cambia

- Las 19 filas actuales: cifras ya verificadas, no se tocan.
- La descripción del post y el resto de secciones: no mencionan un número
  de plataformas, así que no hay nada que corregir ahí.
