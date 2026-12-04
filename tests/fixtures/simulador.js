// Harness node para el simulador (Top 9, 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura (window.__trabajaiaSimulador) con los mismos casos que
// los tests Python test_simulador_contar_palabras y
// test_simulador_evaluar_rubrica.
// Uso: node simulador.js <ruta-a-main.js>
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

const S = global.window.__trabajaiaSimulador;
if (!S) { console.error("main.js no expone __trabajaiaSimulador"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}

// 1) Conteo de palabras (brevedad < 100): como en Python.
check("contar: texto vacío = 0", S.simuladorContarPalabras("") === 0);
check("contar: dos palabras con espacios = 2",
  S.simuladorContarPalabras("  dos   palabras\n") === 2);
check("contar: respuesta buena ES = 53",
  S.simuladorContarPalabras("Entrenar IA es escribir respuestas de referencia, evaluar las respuestas de un modelo y crear rúbricas. El trabajo es por internet, desde casa, y se cobra por hora o por tarea. Para entrar hay que pasar una entrevista o una evaluación, y las plataformas revisan el trabajo con criterios escritos antes de pagarlo.") === 53);
check("contar: respuesta mala ES = 41",
  S.simuladorContarPalabras("Entrenar IA es escribir respuestas y evaluar modelos. Se trabaja desde casa y se cobra por hora. Desde el primer día se ganan 200 dólares por hora, sin entrevista y sin que nadie revise nada: el dinero llega solo por registrarse.") === 41);

// 2) Evaluación de la rúbrica: coincide con lo esperado por criterio.
const buena = { fidelidad: true, cobertura: true, brevedad: true };
const malaBien = { fidelidad: false, cobertura: false, brevedad: true };
const malaMal = { fidelidad: true, cobertura: true, brevedad: true };
check("buena: todo coincide",
  JSON.stringify(S.simuladorEvaluarRubrica("respuesta-buena", buena)) ===
  JSON.stringify({ fidelidad: true, cobertura: true, brevedad: true }));
check("mala bien puntuada: todo coincide",
  JSON.stringify(S.simuladorEvaluarRubrica("respuesta-mala", malaBien)) ===
  JSON.stringify({ fidelidad: true, cobertura: true, brevedad: true }));
check("mala mal puntuada: fidelidad y cobertura no coinciden, brevedad sí",
  JSON.stringify(S.simuladorEvaluarRubrica("respuesta-mala", malaMal)) ===
  JSON.stringify({ fidelidad: false, cobertura: false, brevedad: true }));
check("sin elegir: nada coincide",
  JSON.stringify(S.simuladorEvaluarRubrica("respuesta-buena", {})) ===
  JSON.stringify({ fidelidad: false, cobertura: false, brevedad: false }));

// 3) Lo esperado es lo documentado: la buena cumple los 3, la mala
// falla fidelidad y cobertura pero cumple brevedad.
check("esperado buena = los 3 en true",
  JSON.stringify(S.SIMULADOR_RUBRICA_ESPERADA["respuesta-buena"]) ===
  JSON.stringify({ fidelidad: true, cobertura: true, brevedad: true }));
check("esperado mala = brevedad en true, resto en false",
  JSON.stringify(S.SIMULADOR_RUBRICA_ESPERADA["respuesta-mala"]) ===
  JSON.stringify({ fidelidad: false, cobertura: false, brevedad: true }));

if (failures.length) {
  console.error("Simulador FAIL: " + failures.join("; "));
  process.exit(1);
}
console.log("Simulador OK");
