import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

const scriptSource = await readFile(new URL("../src/templates/comunidad.js", import.meta.url), "utf8");

function makeClassList() {
  const classes = new Set();
  return {
    add: (...names) => names.forEach(n => classes.add(n)),
    remove: (...names) => names.forEach(n => classes.delete(n)),
    contains: name => classes.has(name),
  };
}

function makeElement(tag, attrs = {}) {
  const el = {
    tagName: tag.toUpperCase(),
    children: [],
    parentNode: null,
    dataset: {},
    attributes: new Map(Object.entries(attrs)),
    listeners: new Map(),
    classList: makeClassList(),
    className: "",
    textContent: "",
    value: "",
    hidden: false,
    disabled: false,
    isConnected: true,
    offsetWidth: 1,
    append(...nodes) {
      for (const node of nodes) {
        const child = typeof node === "string" ? { tagName: "#TEXT", textContent: node, parentNode: el } : node;
        child.parentNode = el;
        el.children.push(child);
      }
    },
    replaceChildren(...nodes) {
      el.children.forEach(c => { if (c && typeof c === "object") c.parentNode = null; });
      el.children = [];
      el.append(...nodes);
      if (el.tagName === "SELECT") {
        const hasCurrent = el.children.some(c => c.value === el.value);
        if (!hasCurrent) el.value = el.children[0]?.value ?? "";
      }
    },
    remove() {
      if (!el.parentNode) return;
      el.parentNode.children = el.parentNode.children.filter(c => c !== el);
      el.parentNode = null;
      el.isConnected = false;
    },
    setAttribute(name, val) {
      el.attributes.set(name, String(val));
      if (name === "class") el.className = String(val);
    },
    getAttribute(name) {
      return el.attributes.get(name) ?? null;
    },
    removeAttribute(name) {
      el.attributes.delete(name);
    },
    addEventListener(type, fn) {
      const list = el.listeners.get(type) ?? [];
      list.push(fn);
      el.listeners.set(type, list);
    },
    async click() {
      if (el.disabled) return;
      const fns = el.listeners.get("click") ?? [];
      for (const fn of fns) await fn({ preventDefault() {} });
    },
    contains(target) {
      if (el === target) return true;
      return el.children.some(c => c && typeof c.contains === "function" && c.contains(target));
    },
    setCustomValidity() {},
    reportValidity() {},
    querySelector(selector) {
      return el.querySelectorAll(selector)[0] ?? null;
    },
    querySelectorAll(selector) {
      const out = [];
      const walk = node => {
        if (!node || !node.children) return;
        for (const child of node.children) {
          if (child.tagName && matches(child, selector)) out.push(child);
          walk(child);
        }
      };
      walk(el);
      return out;
    },
  };
  return el;
}

function matches(el, selector) {
  if (selector.startsWith("#")) return el.getAttribute("id") === selector.slice(1);
  if (selector.startsWith(".")) return el.className.split(/\s+/).includes(selector.slice(1));
  const dataAttr = selector.match(/^\[([a-z0-9-]+)(?:="([^"]*)")?\]$/i);
  if (dataAttr) {
    const [, name, val] = dataAttr;
    const actual = name.startsWith("data-")
      ? (el.dataset[name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase())] ?? el.getAttribute(name))
      : el.getAttribute(name);
    return val === undefined ? actual !== null && actual !== undefined : actual === val;
  }
  return el.tagName.toLowerCase() === selector.toLowerCase();
}

function setupUI(fetchImpl, jobId = "editor-ia") {
  const root = makeElement("section", { "data-comunidad": "" });
  root.dataset.jobId = jobId;
  const status = makeElement("p", { id: "comunidad-estado" });
  const alias = makeElement("p", { id: "comunidad-alias" });
  const form = makeElement("form");
  const jobWrap = makeElement("div", { "data-comunidad-job": "" });
  const choice = makeElement("select", { id: "comunidad-vacante" });
  const input = makeElement("input", { id: "comunidad-texto" });
  const submit = makeElement("button", { type: "submit" });
  const voteSlot = makeElement("div", { "data-comunidad-vote": "" });
  const results = makeElement("div", { "data-comunidad-results": "" });
  const controls = makeElement("div", { "data-comunidad-controls": "" });
  const more = makeElement("button", { "data-comunidad-more": "" });
  const retry = makeElement("button", { "data-comunidad-retry": "" });
  const viewFeed = makeElement("button", { "data-view": "feed", "aria-pressed": "true" });
  viewFeed.dataset.view = "feed";
  jobWrap.append(choice);
  form.append(jobWrap, voteSlot, input, submit);
  controls.append(form, viewFeed, results, more);
  root.append(alias, status, retry, controls);

  const document = {
    createElement: tag => makeElement(tag),
    querySelector: sel => (sel === "[data-comunidad]" ? root : null),
  };
  const context = vm.createContext({
    document,
    fetch: fetchImpl,
    Intl,
    URLSearchParams,
    Date,
    console,
    Map,
    Set,
    Number,
    String,
    Math,
    Promise,
  });
  vm.runInContext(scriptSource, context);
  return { root, status, voteSlot, results };
}

const flush = () => new Promise(resolve => setTimeout(resolve, 10));

test("UI renderiza voto persistido, permite votar vale, cambiar a no_vale, volver y deseleccionar", async () => {
  const state = { votos: 2, votosNo: 1, miVoto: "vale" };
  const calls = [];
  const fetchMock = async (url, options) => {
    if (!options || !options.method) {
      return {
        ok: true,
        async json() {
          return {
            alias: "Ágil Ajolote 123",
            cursor: null,
            vacantes: [{ id: "editor-ia", titulo: "Editor de IA", ...state, votado: state.miVoto === "vale" }],
            comentarios: [],
          };
        },
      };
    }
    const body = JSON.parse(options.body);
    calls.push(body);
    if (body.valor === "ninguno") {
      if (state.miVoto === "vale") state.votos--;
      if (state.miVoto === "no_vale") state.votosNo--;
      state.miVoto = null;
    } else {
      if (state.miVoto === "vale") state.votos--;
      if (state.miVoto === "no_vale") state.votosNo--;
      if (body.valor === "vale") state.votos++;
      else state.votosNo++;
      state.miVoto = body.valor;
    }
    return {
      ok: true,
      async json() {
        return { ...state, votado: state.miVoto === "vale" };
      },
    };
  };

  const { voteSlot, status } = setupUI(fetchMock);
  await flush();

  const valeBtn = voteSlot.querySelector('[data-vote="vale"]');
  const noValeBtn = voteSlot.querySelector('[data-vote="no_vale"]');
  assert.equal(valeBtn.getAttribute("aria-pressed"), "true");
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(valeBtn.children[1].textContent, "2");
  assert.equal(noValeBtn.children[1].textContent, "1");
  assert.match(valeBtn.getAttribute("aria-label"), /Vale la pena para Editor de IA · 2 votos/);

  // Switch vale -> no_vale
  await noValeBtn.click();
  await flush();
  assert.equal(calls.at(-1).valor, "no_vale");
  assert.equal(valeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "true");
  assert.equal(valeBtn.children[1].textContent, "1");
  assert.equal(noValeBtn.children[1].textContent, "2");
  assert.equal(status.textContent, "¡Voto registrado!");

  // Switch no_vale -> vale
  await valeBtn.click();
  await flush();
  assert.equal(calls.at(-1).valor, "vale");
  assert.equal(valeBtn.getAttribute("aria-pressed"), "true");
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(valeBtn.children[1].textContent, "2");
  assert.equal(noValeBtn.children[1].textContent, "1");

  // Deselect vale
  await valeBtn.click();
  await flush();
  assert.equal(calls.at(-1).valor, "ninguno");
  assert.equal(valeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(valeBtn.children[1].textContent, "1");
  assert.equal(noValeBtn.children[1].textContent, "1");
  assert.equal(status.textContent, "Voto retirado.");

  // Vote no_vale, then deselect no_vale
  await noValeBtn.click();
  await flush();
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "true");
  assert.equal(noValeBtn.children[1].textContent, "2");
  await noValeBtn.click();
  await flush();
  assert.equal(calls.at(-1).valor, "ninguno");
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(noValeBtn.children[1].textContent, "1");
});

test("UI hace rollback optimista cuando falla la solicitud de voto", async () => {
  const fetchMock = async (_url, options) => {
    if (!options || !options.method) {
      return {
        ok: true,
        async json() {
          return {
            alias: "Tenaz Jaguar 456",
            cursor: null,
            vacantes: [{ id: "editor-ia", titulo: "Editor de IA", votos: 3, votosNo: 0, miVoto: null, votado: false }],
            comentarios: [],
          };
        },
      };
    }
    return {
      ok: false,
      async json() {
        return { error: "Error temporal al guardar." };
      },
    };
  };

  const { voteSlot, status } = setupUI(fetchMock);
  await flush();

  const valeBtn = voteSlot.querySelector('[data-vote="vale"]');
  const noValeBtn = voteSlot.querySelector('[data-vote="no_vale"]');
  await valeBtn.click();
  await flush();

  assert.equal(valeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(noValeBtn.getAttribute("aria-pressed"), "false");
  assert.equal(valeBtn.children[1].textContent, "3");
  assert.equal(noValeBtn.children[1].textContent, "0");
  assert.equal(status.textContent, "Error temporal al guardar.");
});
