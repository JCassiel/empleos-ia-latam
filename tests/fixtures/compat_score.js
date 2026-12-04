// Harness node para el mapa de compatibilidad (Top 8, 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// puntuación pura (window.__trabajaiaCompat) con los mismos casos que
// el test Python test_compat_score_puro.
// Uso: node compat_score.js <ruta-a-main.js>
// Sale 0 si todo pasa, 1 con el detalle si algo falla.
"use strict";
const fs = require("fs");

const mainJs = process.argv[2];
if (!mainJs) { console.error("falta la ruta a main.js"); process.exit(2); }

// DOM mínimo: todos los init hacen no-op (sin elementos en la página).
global.window = { addEventListener: () => {} };
global.document = {
  readyState: "complete",
  addEventListener: () => {},
  querySelectorAll: () => [],
  querySelector: () => null,
  getElementById: () => null,
  createElement: () => ({
    style: {}, setAttribute() {}, appendChild() {}, addEventListener() {},
  }),
  body: { appendChild() {}, removeChild() {} },
  documentElement: {
    lang: "es",
    dataset: {},
    getAttribute: () => null,
    setAttribute() {},
    removeAttribute() {},
  },
};
// navigator es solo-getter en Node 24: se define, no se asigna.
Object.defineProperty(global, "navigator",
  { value: { language: "es-MX", languages: ["es-MX"] } });
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };

const src = fs.readFileSync(mainJs, "utf-8");
eval(src); // eslint-disable-line no-eval

const C = global.window.__trabajaiaCompat;
if (!C) { console.error("main.js no expone __trabajaiaCompat"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}

// Roles de juguete con la forma de los data-* del DOM (strings).
const espanolSinExp = { type: "Evaluación en español", difficulty: "sencilla", sinExperiencia: "true", payTop: 40, title: "A" };
const finanzasMedia = { type: "Finanzas / contabilidad", difficulty: "media", sinExperiencia: "false", payTop: 60, title: "B" };
const rubricasAlta = { type: "Rúbricas / evaluación", difficulty: "alta", sinExperiencia: "false", payTop: 120, title: "C" };
const respuestas = { experiencia: "sin", area: "Evaluación en español", dificultadMax: "alta" };

// 1) Área + sin experiencia: 30 + 20 = 50.
check("área + sin experiencia = 50",
  C.compatScore(espanolSinExp, respuestas) === 50);
// 2) Solo sin experiencia no suma si el rol no trae el flag (y no se
// excluye: la ausencia del flag no significa que exija experiencia).
check("sin flag + sin experiencia = 0 (no excluido)",
  C.compatScore(finanzasMedia, respuestas) === 0);
// 3) Dificultad mayor que la máxima elegida excluye (null).
check("alta + tope sencilla = null",
  C.compatScore(rubricasAlta, { experiencia: "", area: "", dificultadMax: "sencilla" }) === null);
// 4) Sin respuestas (área cualquiera, sin experiencia sin declarar):
// ningún punto, pero el rol sigue visible.
check("sin respuestas = 0",
  C.compatScore(espanolSinExp, { experiencia: "", area: "", dificultadMax: "alta" }) === 0);
// 5) Etiquetas por puntos: 50 alta, 30 media, 0 baja.
check("etiqueta 50 = alta", C.compatLabelFor(50) === "alta");
check("etiqueta 30 = media", C.compatLabelFor(30) === "media");
check("etiqueta 20 = media", C.compatLabelFor(20) === "media");
check("etiqueta 0 = baja", C.compatLabelFor(0) === "baja");
// 6) Orden: a igualdad de puntos manda el tope de paga.
const lista = [finanzasMedia, espanolSinExp, rubricasAlta];
const ordenada = lista
  .map(r => ({ r, s: C.compatScore(r, respuestas) }))
  .filter(x => x.s !== null)
  .sort((a, b) => (b.s - a.s) || (b.r.payTop - a.r.payTop));
check("orden: español (50) > rúbricas (0, $120) > finanzas (0, $60)",
  ordenada.map(x => x.r.title).join(",") === "A,C,B");

if (failures.length) {
  console.error("Compatibilidad FAIL: " + failures.join("; "));
  process.exit(1);
}
console.log("Compatibilidad OK");
