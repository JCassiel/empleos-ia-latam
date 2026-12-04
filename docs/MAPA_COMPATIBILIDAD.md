# Mapa de Compatibilidad de Perfil (auditoría Gemini Top 8)

Fecha: 3 dic 2026. Idea 8 del Top 10 de la auditoría Gemini a esfuerzo máximo
(«Mapa de Compatibilidad de Perfil: habilidades previas → roles de mayor
tarifa»). URLs: `/compatibilidad/` (ES) y `/en/compatibility/` (EN).

## Qué es

Una página-herramienta, no un artículo: el visitante responde 3 preguntas
sobre su perfil y la página ordena los roles abiertos según cuánto encajan
con él, con el «por qué» de cada rol visible. Es el paso siguiente al
recomendador de la home (que solo enlaza a /empleos/ con filtros): aquí el
orden y las razones viven en la propia página.

## Las 3 preguntas

1. **Experiencia:** «Sin experiencia previa» / «Con experiencia». Sin
   respuesta por defecto: no suma ni resta nada.
2. **Área:** los 8 tipos documentados de `roles.json` (Evaluación en
   español, Rúbricas / evaluación, Finanzas / contabilidad, Grabación de
   voz, Investigación de mercado, Evaluación de datos, Evaluación
   generalista, Entrenamiento de IA) + «Cualquiera». En inglés los valores
   siguen en español (misma convención que los filtros de /en/jobs/) y las
   etiquetas usan `type_en`.
3. **Dificultad máxima:** sencilla / media / alta. Por defecto «alta»
   (sin tope).

## Puntuación (transparente, visible en la página)

- **+30** si el tipo del rol es el área elegida.
- **+20** si el visitante eligió «sin experiencia» y el rol trae
  `sin_experiencia: true` en `roles.json` (los 5 roles marcados en T-NOEXP).
- **Filtro duro de dificultad:** los roles con dificultad mayor que la
  máxima elegida se ocultan; la página dice cuántos ocultó.
- Desempate: tope de paga (`parse_pay_top`) descendente, luego título.
- Etiquetas por puntos: ≥50 «Encaja con tu perfil», 20–49 «Te puede
  encajar», 0–19 «Fuera de tu área» (EN: «Strong match» / «Possible match»
  / «Outside your area»).
- Las etiquetas solo aparecen cuando el visitante respondió al menos el
  área o la experiencia. Antes de responder, la página muestra los roles
  ordenados por tope de paga con el aviso de que el cuestionario necesita
  JavaScript para ordenarlos según el perfil.

## Reglas duras (honestidad)

- **Solo datos de `roles.json` / `platforms.json`.** Nada de requisitos,
  cifras de paga ni probabilidades de contratación inventadas.
- **La ausencia del flag `sin_experiencia` NO significa que el rol exija
  experiencia.** Un rol sin el flag, para un visitante sin experiencia,
  muestra «No documentado si exige experiencia: revisa la ficha del rol»,
  no se excluye ni se penaliza.
- **No hay predicción de contratación.** Aviso visible: «Esto ordena los
  roles abiertos según lo documentado en esta página. No predice que te
  contraten: cada plataforma decide con su propio proceso.»
- **La paga mostrada es la publicada** (`pay` del rol); sin paga, el rol
  muestra «Paga no publicada», nunca un estimado.
- **Reutilización, no duplicación:** el semáforo por rol reutiliza
  `semaforo_badge_html` (mismo nivel y etiqueta que en las fichas); la
  tarjeta de rol reutiliza `render_role_card`; la puntuación vive en
  `main.js` como función pura con hook `window.__trabajaiaCompat` (mismo
  patrón que `window.__trabajaiaMinPay`).
- **Sin JS la página sigue siendo útil:** lista completa de roles abiertos
  ordenada por tope de paga, con semáforo y paga documentada.

## Razones por rol (solo hechos documentados)

- «De tu área: {type}» (si coincide con el área elegida).
- «Marcado como apto sin experiencia» (si el rol trae el flag y el
  visitante no tiene experiencia).
- «No documentado si exige experiencia: revisa la ficha del rol» (si el
  visitante no tiene experiencia y el rol no trae el flag).
- «No coincide con tu área ni con tu experiencia» (cuando el rol puntúa 0
  con las etiquetas activas).

## Estado vacío

Si el tope de dificultad excluye todos los roles: «Ningún rol abierto
encaja con esos filtros» + sugerencia de subir la dificultad máxima +
enlace a /empleos/.

## Enlaces

Menú hamburguesa (después de Calculadora), pie de página (ES+EN) y
cruce desde la calculadora («¿No sabes por dónde empezar?»). No entra al
nav principal (se mantiene en 5 elementos por la decisión de header
compacto del 3 dic 2026).

## Archivos

- `scripts/build.py`: constantes `COMPAT_*`, `compat_score()` /
  `compat_role_reasons()` (puras), `compat_role_card_html()`, sección de
  build ES+EN, sitemap, menú y pie.
- `src/templates/compatibilidad.html`, `src/templates/en/compatibilidad.html`.
- `src/templates/main.js`: `initCompat()` + `window.__trabajaiaCompat`.
- `src/styles/main.css`: bloque `.compat-*`.
- `tests/test_build.py` + `tests/fixtures/compat_score.js` (harness Node).
- `docs/MAPA_COMPATIBILIDAD.md` (este archivo).

## Verificación

Tests en verde (202 páginas, sitemap 197 URLs), build completo, deploy y
curl en vivo de la página nueva (ES+EN), del sitemap y de ambas homes.
