// Harness node para el poder adquisitivo (conjunta TrabajaIA × Gangaka,
// «la siguiente ola», 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura (window.__trabajaiaPoderAdquisitivo) con los mismos casos
// que los tests Python test_poder_adquisitivo_meses y
// test_poder_adquisitivo_alcanza.
// Uso: node poder_adquisitivo.js <ruta-a-main.js>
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

const P = global.window.__trabajaiaPoderAdquisitivo;
if (!P) { console.error("main.js no expone __trabajaiaPoderAdquisitivo"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}

// 1) Meses: ceil(precio / neto); 1 mes si cabe en un mes; null sin neto.
check("meses: 279 / 203388 = 1", P.poderAdquisitivoMeses(279, 203388) === 1);
check("meses: 26999 / 203388 = 1", P.poderAdquisitivoMeses(26999, 203388) === 1);
check("meses: 26999 / 15000 = 2", P.poderAdquisitivoMeses(26999, 15000) === 2);
check("meses: 27000 / 9000 = 3 exacto", P.poderAdquisitivoMeses(27000, 9000) === 3);
check("meses: 27001 / 9000 = 4 (redondea arriba)",
  P.poderAdquisitivoMeses(27001, 9000) === 4);
check("meses: precio igual al neto = 1",
  P.poderAdquisitivoMeses(15000, 15000) === 1);
check("meses: sin neto = null", P.poderAdquisitivoMeses(100, null) === null);
check("meses: neto cero = null", P.poderAdquisitivoMeses(100, 0) === null);
check("meses: neto negativo = null", P.poderAdquisitivoMeses(100, -5) === null);
check("meses: precio cero = null", P.poderAdquisitivoMeses(0, 100) === null);

// 2) Alcanza: precio <= neto; null sin neto.
check("alcanza: 279 <= 203388", P.poderAdquisitivoAlcanza(279, 203388) === true);
check("alcanza: 26999 > 15000 es false",
  P.poderAdquisitivoAlcanza(26999, 15000) === false);
check("alcanza: precio igual al neto es true",
  P.poderAdquisitivoAlcanza(15000, 15000) === true);
check("alcanza: sin neto = null", P.poderAdquisitivoAlcanza(100, null) === null);

if (failures.length) {
  console.error("Poder adquisitivo FAIL: " + failures.join("; "));
  process.exit(1);
}
console.log("Poder adquisitivo OK");
