# Versión en inglés `/en/` — alcance y plan (P2-4)

**Estado: FASE 1 DESPLEGADA 2 dic 2026 (deploy 88670f54; verificación
en vivo OK: /en/ 200, 12 roles, 22 plataformas, calculadora y
glosario en inglés, hreflang es/en/x-default, referidos en los
botones de aplicar). Fase 2 (guías) pendiente.**
Documento de decisión para Cassiel. Cuando él apruebe, se ejecuta
por fases, con preview en staging antes de tocar producción.

## Por qué hacerlo

- Los roles son trabajo en inglés en su mayoría; mucha gente busca
  "AI training jobs" en inglés aunque viva en LATAM.
- El directorio ya es el activo más completo en español; la versión
  en inglés reutiliza los mismos datos (una sola fuente de verdad).
- Riesgo principal: el mantenimiento se duplica — cada cambio en
  español necesita su espejo en inglés. Por eso la Fase 1 se diseña
  para que los datos cambien una sola vez.

## Alcance por fases

### Fase 1 — Directorio y roles (lo que más tráfico trae)

- `/en/` (home), `/en/jobs/` (equivalente a `/empleos/`), páginas de
  rol `/en/jobs/<slug>/`, `/en/platforms/` y fichas
  `/en/platforms/<id>/`, `/en/calculator/`, `/en/glossary/`.
- Todo sale de los mismos `data/platforms.json` y `data/roles.json`:
  los campos de texto en español (`focus`, `notes`, `pay_range`)
  ganan su par en inglés (`focus_en`, `notes_en`, `pay_range_en`).
  La paga es casi neutra al idioma (`$30–60 USD/hora` → `$30–60 USD/hr`).
- `hreflang` en cada página (es/en + `x-default` en español),
  `lang="en"` en las plantillas, sitemap con las URLs `/en/`.
- "Mis postulaciones" (localStorage) funciona igual en ambos idiomas.

### Fase 2 — Guías principales (5)

- Las 5 guías con más tráfico: qué es el entrenamiento de IA,
  comparativa de pagas, cómo postular a Mercor, entrevista de micro1,
  entrevista de Alignerr. Traducción + revisión de Cassiel (su inglés
  escrito es B2; la traducción base puede ser automática y él la
  corrige, como hace con los textos en español).

### Fase 3 — Resto de guías (15) + novedades

- Solo si la Fase 1 y 2 muestran tráfico. Las guías nuevas se
  publican primero en español y se traducen después.

### Fuera de alcance

- No se traduce el blog entero de golpe; no se crean cuentas ni
  newsletter en inglés (eso es P3); no se cambia ninguna URL en
  español; no se toca Gangaka.

## Decisiones que faltan (de Cassiel)

1. ¿Se hace `/en/`? **Sí — aprobado 2 dic ~14:06** ("ya lanza la versión
   en inglés... ya puedes desplegarla").
2. ¿Fase 1 sola, o Fase 1 + 2 juntas? **Fase 1 sola** (confirmado 2 dic
   14:10); las guías después.
3. ¿Quién revisa el inglés? **Manolo** lo revisa después del deploy
   (decisión 2 dic 14:10) y lo monitorea periódicamente (auditoría
   semanal).

## Trabajo técnico estimado

- Fase 1: ~1–2 días de trabajo de agente — plantillas `en/` en
  `scripts/build.py` (cadenas i18n, no duplicar la lógica), campos
  `_en` en los esquemas JSON + validación, tests (conteos por idioma,
  hreflang, sitemap), preview en `empleos-ia-latam-staging`,
  verificación en vivo, y solo entonces deploy a producción.
- **Realidad 2 dic 2026:** Fase 1 hecha en 2 commits (42dc669 build +
  plantillas, 6c50426 main.js bilingüe) sobre los datos limpios
  (22 plataformas, 12 roles, 15 términos de glosario, todos con `_en`);
  198 tests en verde (11 nuevos EN), 118 páginas (79 ES + 39 EN),
  sitemap 113 URLs, feed sigue en español. Deploy directo a
  producción por aprobación expresa de Cassiel (88670f54).
- Fase 2: ~30–45 min por guía (traducción + revisión + imagen, que
  se reutiliza).
- Mantenimiento: cada plataforma/rol nuevo lleva su texto `_en`
  desde el alta (regla: sin `_en` no se publica la ficha en inglés,
  pero la ficha en español no se bloquea).

## Regla de despliegue

- Primero staging (`empleos-ia-latam-staging`, sin dominio), verificar
  en el navegador, y solo con su visto bueno desplegar a producción.
- Nunca desplegar `/en/` a producción sin que Cassiel haya visto la
  preview.
- **Excepción 2 dic 2026:** la Fase 1 se desplegó directo a producción
  por aprobación expresa de Cassiel ("ya puedes desplegarla"); la
  regla de staging sigue vigente para la Fase 2 y cambios mayores.
