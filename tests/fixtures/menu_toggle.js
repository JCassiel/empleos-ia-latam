// Harness node para el menú móvil del header (3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// máquina de estados pura del menú (window.__trabajaiaMenu).
// Uso: node menu_toggle.js <ruta-a-main.js>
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

const M = global.window.__trabajaiaMenu;
if (!M) { console.error("main.js no expone __trabajaiaMenu"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}

// 1) Toggle invierte el estado.
check("cerrado + toggle = abierto", M.menuNextState(false, "toggle") === true);
check("abierto + toggle = cerrado", M.menuNextState(true, "toggle") === false);

// 2) Escape, fuera y enlace cierran (desde abierto y desde cerrado).
check("abierto + escape = cerrado", M.menuNextState(true, "escape") === false);
check("abierto + fuera = cerrado", M.menuNextState(true, "outside") === false);
check("abierto + enlace = cerrado", M.menuNextState(true, "link") === false);
check("cerrado + escape sigue cerrado", M.menuNextState(false, "escape") === false);
check("cerrado + fuera sigue cerrado", M.menuNextState(false, "outside") === false);
check("cerrado + enlace sigue cerrado", M.menuNextState(false, "link") === false);

// 3) Un evento desconocido no cambia el estado.
check("abierto + evento raro sigue abierto", M.menuNextState(true, "scroll") === true);
check("cerrado + evento raro sigue cerrado", M.menuNextState(false, "resize") === false);

if (failures.length) {
  console.error("FALLOS: " + failures.join("; "));
  process.exit(1);
}
console.log("Menú OK");
