# Plan de Largo Plazo — UX, Diseño Editorial y Comunidad (TrabajaIA)

Fecha: 2026-12-24  
Repositorio: `JCassiel/empleos-ia-latam` (rama `master`)  
Alcance: Únicamente **TrabajaIA**. Sin cambios en `gangaka`, sin despliegues a producción, sin nuevos secretos ni servicios externos.

---

## 1. Auditoría inicial del estado actual

### Arquitectura
- Sitio estático generado por `scripts/build.py` (Python 3.12 + `markdown` + `jsonschema` + `pytest`).
- Dos sistemas de plantillas coexistiendo:
  1. `src/templates/base.html` + `src/styles/main.css` (3,310 líneas) + `src/templates/partials/header.html` + `src/templates/partials/footer.html` para páginas internas (`/empleos/`, `/plataformas/`, `/comunidad/`, guías, herramientas).
  2. `src/templates/index.html` (2,922 líneas, estilos inline) y `src/templates/en/index.html` para la home v5 ("La Mesa de Criterio").
- Componente de comunidad aislado en `src/templates/comunidad.html`, `src/styles/comunidad.css` y `src/templates/comunidad.js`, con pruebas en `tests/comunidad.test.mjs`.
- Barra de navegación móvil inferior en `src/templates/partials/home-bottom-nav.html` y `src/styles/home-bottom-nav.css`.

### Navegación y menús
- Header limpio (`header.html`): marca con ícono SVG de Tino, enlace `Empleos`, `Plataformas` (solo escritorio), panel `#menu-panel` tipo hamburguesa en todos los anchos, botón de tema claro/oscuro con SVG limpio (`theme-toggle-icon`), enlace de cuenta con **emoji inline (`👤`) y `style` inline**, y botón hamburguesa.
- Inconsistencia menor: el enlace de cuenta usa emoji en vez de un ícono SVG monocromo coherente con `theme-toggle-icon` y el resto de la barra.

### Temas claro/oscuro y sistema visual
- Paleta cálida Editorial Mineral ("La Mesa de Criterio"):
  - Claro: papel mineral `#F6F3EC`, superficie `#FFFFFF`, sutil `#ECE6DA`, borde `#DBD3C4`, texto `#161B22`, cobre `#B53D20`, azul tinta `#16425B`, ocre `#C88A2B`.
  - Oscuro: carbón `#0E1216`, superficie `#151B21`, sutil `#1D252E`, borde `#2A3440`, texto `#F2EFE9`, cobre `#F07B5B`, azul tinta `#7AC0DE`, ocre `#E8B85C`.
- Tipografía: `Georgia` / serif editorial en titulares (`h1`, `h2`), `Space Grotesk` en interfaz y `IBM Plex Mono` en cifras/eyebrows.
- Hallazgo en `src/styles/comunidad.css`:
  - `.comunidad-alias` usa `background: #f3e9d2` hardcodeado (rompe contraste en modo oscuro).
  - Hay reglas duplicadas/solapadas entre la primera mitad (líneas 1–90) y el bloque "Comunidad pulida" (líneas 92–105), con bordes hardcodeados `rgba(120,115,95,.22)`.
  - En `src/templates/comunidad.html`, la pista de inicio de sesión usa `style="font-size:.95rem;opacity:.85"` inline.
  - Falta `@media (prefers-reduced-motion: reduce)` en `.comunidad-btn`.

### Experiencia móvil (390 px) y accesibilidad
- Buen punto de partida en `main.css` y `index.html`: `overflow-x: clip`, `:focus-visible`, `skip-link`, `prefers-reduced-motion` en base y tamaños táctiles verificados por tests (`test_tactiles_header.py`, `test_menu_tactil_sin_solape.py`, `test_contraste_aa_claro.py`).
- Oportunidades seguras: consistencia de estilos sin inline, contraste de `.comunidad-alias` en oscuro, transiciones respetuosas de `prefers-reduced-motion`, y revisión visual en 390 px + PC claro/oscuro.

### Comunidad y conversión honesta
- No se inventarán métricas, testimonios ni funciones de backend nuevas.
- Se conserva intacto el contrato de `comunidad.js` (`id`, `data-comunidad*`, `data-idea-*`, `aria-*`, `role`).

---

## 2. Visión y principios de diseño

- **Minimalismo cálido y humano** (estética limpia con aire, jerarquía tipográfica clara, pocos elementos compitiendo y microinteracciones sutiles), conservando la identidad propia **Editorial Mineral + Tino** (sin copiar marcas ni activos de Apple).
- **Claridad antes que adorno**: cada botón, etiqueta e ícono debe tener un propósito evidente y contraste AA en claro y oscuro.
- **Móvil primero (390 px)**: objetivos táctiles de al menos 44×44 px, cero desborde horizontal y lectura cómoda.
- **Respeto al movimiento**: todas las microinteracciones se desactivan bajo `prefers-reduced-motion: reduce`.
- **Conservación total**: cero regresiones en rutas, SEO, formularios, enlaces, datos ni suite de tests.

---

## 3. Fases por horizonte

### Corto plazo (ejecutable hoy en loop por rondas, sin backend nuevo)
- **Ronda 0**: Este documento de auditoría y plan de largo plazo.
- **Ronda 1**: Navegación y header — reemplazar emoji `👤` y `style` inline por ícono SVG limpio y clase `.account-link`, pulir alineación y estados hover/focus-visible de `.header-actions` y `#menu-panel`.
- **Ronda 2**: Comunidad — unificar reglas duplicadas en `comunidad.css`, corregir `.comunidad-alias` y bordes hardcodeados para modo oscuro/claro AA, eliminar `style` inline en `comunidad.html` y añadir `prefers-reduced-motion`.
- **Ronda 3**: Ritmo visual, barra inferior móvil (`home-bottom-nav.css`) y verificación en 390 px + PC claro/oscuro.
- **Ronda 4**: Accesibilidad final (`:focus-visible`, táctiles >=44px, `prefers-reduced-motion`), actualización de bitácora con hashes y verificación completa.

### Mediano plazo (requiere coordinación gradual de plantillas)
- Unificar progresivamente los tokens CSS entre `src/templates/index.html` (standalone) y `src/styles/main.css` para evitar divergencia de colores, radios y sombras.
- Extraer estilos inline restantes de `header.html`, `comunidad.html` y páginas internas a clases semánticas en CSS.
- Consolidar una guía corta de componentes (botón primario/ghost, tarjeta, chip, aviso) con ejemplos de estados hover/focus/active/disabled.

### Largo plazo (requiere decisiones de producto / backend)
- Personalización y guardado sincronizado por cuenta con estados vacíos cálidos y claros.
- Herramientas de moderación y descubrimiento en la comunidad (requiere backend y reglas editoriales).
- Auditoría periódica de LCP/CLS en campo con datos reales.

---

## 4. Backlog priorizado

| Prioridad | Ítem | Impacto | Riesgo | Esfuerzo | Ronda |
| --- | --- | --- | --- | --- | --- |
| P0 | Plan de largo plazo y línea base de tests/build | Alto | Bajo | Bajo | Ronda 0 |
| P1 | Ícono SVG limpio de cuenta en header + clase `.account-link` sin `style` inline | Alto | Bajo | Bajo | Ronda 1 |
| P1 | Contraste oscuro/claro AA en `comunidad.css` (`.comunidad-alias`, bordes) y limpieza de reglas duplicadas | Alto | Bajo | Bajo | Ronda 2 |
| P2 | Ritmo visual, contraste y `prefers-reduced-motion` en `home-bottom-nav.css` y `main.css` | Medio | Bajo | Bajo | Ronda 3 |
| P2 | Verificación visual 390 px + PC (claro/oscuro) y cierre de bitácora | Alto | Bajo | Bajo | Ronda 4 |
| P3 | Unificación progresiva de tokens entre `index.html` y `main.css` | Alto | Medio | Medio | Mediano plazo |

---

## 5. Criterios de aceptación

- Sin desborde horizontal a **390 px** ni en escritorio.
- Contraste AA legible en **modo claro** (`?tema=claro`) y **modo oscuro** (`?tema=oscuro`).
- Foco visible (`:focus-visible`) en enlaces, botones e inputs interactivos.
- Objetivos táctiles `>= 44px` en navegación móvil, header y comunidad.
- Respeto a `prefers-reduced-motion: reduce`.
- Suite `python3 -m pytest -q`, `node --test tests/comunidad.test.mjs` y `python3 scripts/build.py` sin regresiones introducidas.
- Cada ronda commiteada y pusheada a `master` (si permisos lo permiten), sin tocar `gangaka`.

---

## 6. Fuera de alcance

- Despliegues a producción, cambios de DNS, Cloudflare, variables de entorno, secretos o bases de datos.
- Modificaciones en el repositorio `gangaka`.
- Nuevas dependencias de runtime o reescrituras completas de `scripts/build.py` / `index.html`.
- Creación de métricas, testimonios, alianzas o contenido ficticio.

---

## 7. Bitácora de ejecución

| Ronda | Objetivo | Commit | Estado |
| --- | --- | --- | --- |
| Ronda 0 | Plan de largo plazo y línea base | `53b8649` | Completada y pusheada a `master` |
| Ronda 1 | Header limpio: ícono SVG de cuenta y clase `.account-link` sin `style` inline | `3ce5827` | Completada y pusheada a `master` |
| Ronda 2 | Comunidad: unificación de `comunidad.css`, tokens claro/oscuro AA y `prefers-reduced-motion` | `700deb3` | Completada y pusheada a `master` |
| Ronda 3 | Barra inferior móvil (`home-bottom-nav.css`): superficie translúcida, microinteracción y `prefers-reduced-motion` | `a8287c8` | Completada y pusheada a `master` |
| Ronda 4 | Cierre documental y verificación final (lote inicial) | `07d18c8` | Completada y pusheada a `master` |
| Ronda 5 | Verificación visual real 390 px / PC claro-oscuro + fix `hero-match`/`.mini-card` en 390 px, contraste `.comunidad-login-hint` oscuro y enlace `/#comunidad` | `0bdfd8a` | Completada |
| Ronda 6 | Fallos preexistentes `pytest`: conteo `58→59`, `/como-verificamos` permitido en guías EN y `deck` en guía referido | `333e777` | Completada |
| Ronda 7 | Extracción de estilos inline de formularios Buttondown (8 plantillas) y botón copiar en `cambios.html` | `c0c6997` | Completada |
| Ronda 8 | Accesibilidad: tokens claro/oscuro en `.author-bio`, clase `.q-hint` y `prefers-reduced-motion` en `.btn.account-link` | `bbbdd76` | Completada |
| Ronda 9 | Bitácora final y sincronización/push a `origin/master` | Este commit | Completada |
