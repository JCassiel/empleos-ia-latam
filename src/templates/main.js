// src/templates/main.js
(() => {
  "use strict";

  const areaLabels = {
    espanol: "Español",
    finanzas: "Finanzas y contabilidad",
    datos: "Datos y evaluación"
  };
  const filterFields = {
    plataforma: "platform",
    dificultad: "difficulty",
    tipo: "type",
    paga: "hasPay"
  };
  const fold = text => (text || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  function matchesArea(role, area) {
    const type = fold(role.type);
    if (area === "espanol") {
      return type.includes("espanol") ||
        (/evalua|rater/i.test(type + " " + fold(role.description)) &&
         /\b(espanol|spanish)\b/.test(fold(role.description)));
    }
    if (area === "finanzas") return type === "finanzas / contabilidad";
    if (area === "datos") return /evalua|rubrica|datos/.test(type);
    return true;
  }

  // Los dos documentos ejecutan la misma consulta sobre los mismos roles.
  function matchesRole(role, params) {
    for (const [key, field] of Object.entries(filterFields)) {
      const values = params.getAll(key);
      if (values.length && !values.includes(role[field])) return false;
    }
    const minimum = Number(params.get("minimo"));
    if (minimum > 0 && (role.payTop === "" || Number(role.payTop) < minimum)) return false;
    return matchesArea(role, params.get("area")) &&
      fold(role.search).includes(fold(params.get("q")).trim());
  }

  function initCatalog(form) {
    const list = document.querySelector("#roles-list");
    const cards = Array.from(list.querySelectorAll(".role-card"));
    const groups = list.querySelectorAll("[data-platform-group]");
    const search = form.querySelector("#filter-search");
    const counter = document.querySelector("#roles-counter");
    const empty = document.querySelector("#roles-empty");
    const profile = form.querySelector("#profile-filters");
    const profileChips = form.querySelector("#profile-chips");
    const controls = Array.from(form.querySelectorAll("[data-filter]"));

    function readParams() {
      const params = new URLSearchParams(location.search);
      for (const group of controls) {
        const key = group.dataset.filter;
        const available = new Set(Array.from(group.querySelectorAll("button"), b => b.value));
        const selected = [...new Set(params.getAll(key).filter(v => v && available.has(v)))];
        params.delete(key);
        selected.forEach(value => params.append(key, value));
      }
      if (!Object.hasOwn(areaLabels, params.get("area"))) params.delete("area");
      if (!["15", "40"].includes(params.get("minimo"))) params.delete("minimo");
      return params;
    }

    let params = readParams();

    function render() {
      let count = 0;
      for (const card of cards) {
        card.hidden = !matchesRole(card.dataset, params);
        if (!card.hidden) count++;
      }
      for (const group of groups) group.hidden = !group.querySelector(".role-card:not([hidden])");
      counter.textContent = "Mostrando " + count + " de " + cards.length + " roles";
      empty.hidden = count > 0;
      for (const group of controls) {
        const selected = params.getAll(group.dataset.filter);
        for (const button of group.querySelectorAll("button")) {
          const pressed = button.value ? selected.includes(button.value) : selected.length === 0;
          button.setAttribute("aria-pressed", String(pressed));
        }
      }
      // Conservar el foco de teclado cuando se edita otra preferencia.
      const focusedKey = document.activeElement?.dataset.remove;
      profileChips.replaceChildren();
      for (const key of ["area", "minimo"]) {
        const value = params.get(key);
        if (!value) continue;
        const label = key === "area" ? areaLabels[value] : "Desde $" + value + "/hora";
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "chip chip--active";
        chip.dataset.remove = key;
        chip.textContent = label + " ×";
        chip.setAttribute("aria-label", "Quitar filtro: " + label);
        profileChips.append(chip);
      }
      profile.hidden = !profileChips.childElementCount;
      if (focusedKey) (profileChips.firstElementChild || search).focus();
    }

    function update() {
      const url = new URL(location.href);
      url.search = params.toString();
      history.replaceState(history.state, "", url);
      render();
    }

    form.addEventListener("submit", event => event.preventDefault());
    form.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      if (button.id === "filter-reset") {
        for (const key of [...Object.keys(filterFields), "area", "minimo", "q"]) params.delete(key);
        search.value = "";
      } else if (button.dataset.remove) {
        params.delete(button.dataset.remove);
      } else {
        const key = button.closest("[data-filter]").dataset.filter;
        // Un toque elige el chip o desactiva la opción actual. Un enlace
        // del recomendador puede empezar con dos dificultades seleccionadas.
        const selected = params.getAll(key);
        params.delete(key);
        if (button.value && !(selected.length === 1 && selected[0] === button.value)) {
          params.set(key, button.value);
        }
      }
      update();
    });
    search.addEventListener("input", () => {
      if (search.value.trim()) params.set("q", search.value);
      else params.delete("q");
      update();
    });
    function restore() {
      params = readParams();
      search.value = params.get("q") || "";
      render();
    }
    window.addEventListener("pageshow", restore);
    window.addEventListener("popstate", restore);
    restore();
    form.hidden = false;
  }

  function initRecommender(panel) {
    const roles = JSON.parse(document.querySelector("#roles-data").textContent);
    const selected = {};
    const count = panel.querySelector("#recommend-count");
    const note = panel.querySelector("#recommend-note");
    const link = panel.querySelector("#recommend-link");
    panel.addEventListener("click", event => {
      const button = event.target.closest("[data-question] button");
      if (!button) return;
      const group = button.closest("[data-question]");
      selected[group.dataset.question] = button.value;
      for (const option of group.querySelectorAll("button")) {
        option.setAttribute("aria-pressed", String(option === button));
      }
      const { experiencia, area, minimo } = selected;
      if (!experiencia || !area || !minimo) {
        const remaining = 3 - Object.keys(selected).length;
        count.textContent = remaining === 1 ? "Falta una respuesta" : "Faltan dos respuestas";
        return;
      }
      const params = new URLSearchParams();
      if (experiencia !== "experta") params.append("dificultad", "sencilla");
      if (experiencia === "intermedia") params.append("dificultad", "media");
      if (area !== "todo") params.set("area", area);
      if (minimo !== "0") params.set("minimo", minimo);
      const matches = roles.filter(role => matchesRole(role, params));
      count.textContent = "Te recomendamos " + matches.length + (matches.length === 1 ? " rol" : " roles");
      if (matches.length === 0) {
        note.textContent = "Prueba otra área o elige «Cualquiera» en la paga para ampliar tu búsqueda.";
      } else {
        const advanced = matches.some(role => role.difficulty !== "sencilla");
        note.textContent = advanced ? "Estos son para subir de nivel." : "Estos ya los puedes hacer hoy.";
      }
      link.href = params.size ? "/empleos/?" + params : "/empleos/";
      link.hidden = false;
    });
    panel.hidden = false;
  }

  const catalog = document.querySelector("#roles-filters");
  if (catalog) initCatalog(catalog);
  const recommender = document.querySelector("#recommender");
  if (recommender) initRecommender(recommender);
  const newsletter = document.querySelector("#newsletter-form");
  if (newsletter) {
    newsletter.addEventListener("submit", event => {
      event.preventDefault();
      document.querySelector("#newsletter-status").textContent =
        "Las alertas aún no están disponibles. Tu correo no se guardó.";
    });
    newsletter.querySelector("button").disabled = false;
  }
})();
