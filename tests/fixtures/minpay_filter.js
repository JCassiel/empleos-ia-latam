// Harness node para el filtro de paga mínima (T-FILT, 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita el
// predicado puro del filtro (window.__trabajaiaMinPay).
// Uso: node minpay_filter.js <ruta-a-main.js> <payTops-json>
// Sale 0 si todo pasa, 1 con el detalle si algo falla.
"use strict";
const fs = require("fs");

const mainJs = process.argv[2];
const payTops = JSON.parse(process.argv[3] || "[]");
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

const M = global.window.__trabajaiaMinPay;
if (!M) { console.error("main.js no expone __trabajaiaMinPay"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}

// 1) Opciones del filtro: las visibles (10/15/20/30) + la del
// recomendador (40), que ya existía antes del filtro.
check("opciones 10/15/20/30/40",
  JSON.stringify(M.MINPAY_OPTIONS) === JSON.stringify(["10", "15", "20", "30", "40"]));

// 2) Semántica: el rol califica si su paga puede llegar al menos al
// mínimo (tope del rango >= mínimo). Sin paga nunca cumple un mínimo.
check("sin paga + mínimo 15 no cumple", M.meetsMinPay("", 15) === false);
check("sin paga + sin filtro sí pasa", M.meetsMinPay("", 0) === true);
check("tope 10 + mínimo 10 cumple", M.meetsMinPay("10", 10) === true);
check("tope 10 + mínimo 15 no cumple", M.meetsMinPay("10", 15) === false);
check("tope 20 + mínimo 15 cumple (el rol $10–20 puede llegar a $15)",
  M.meetsMinPay("20", 15) === true);
check("tope 35 + mínimo 40 no cumple", M.meetsMinPay("35", 40) === false);
check("tope 120 + mínimo 30 cumple", M.meetsMinPay("120", 30) === true);
check("sin filtro todo pasa", M.meetsMinPay("10", 0) === true);

// 3) Conteos con los topes reales del catálogo (los pasa el test).
const counts = {};
for (const m of [10, 15, 20, 30, 40]) {
  counts[m] = payTops.filter(t => M.meetsMinPay(String(t), m)).length;
}
console.log("Counts: " + Object.entries(counts).map(([k, v]) => k + "=" + v).join(" "));

if (failures.length) {
  console.error("FALLOS: " + failures.join("; "));
  process.exit(1);
}
console.log("Paga mínima OK");
