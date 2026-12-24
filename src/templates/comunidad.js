(() => {
  const root = document.querySelector("[data-comunidad]");
  if (!root) return;

  const api = "/api/comunidad/";
  const jobId = root.dataset.jobId;
  const status = root.querySelector("#comunidad-estado");
  const alias = root.querySelector("#comunidad-alias");
  const form = root.querySelector("form");
  const choice = root.querySelector("select");
  const input = root.querySelector("#comunidad-texto");
  const voteSlot = root.querySelector("[data-comunidad-vote]");
  const results = root.querySelector("[data-comunidad-results]");
  const controls = root.querySelector("[data-comunidad-controls]");
  const more = root.querySelector("[data-comunidad-more]");
  const retry = root.querySelector("[data-comunidad-retry]");
  const views = [...root.querySelectorAll("[data-view]")];
  const dateFormat = new Intl.DateTimeFormat("es", { dateStyle: "medium" });
  const reported = new Set();
  const hiddenComments = new Set();
  const voteState = new Map();
  const voteGroups = new Map();
  const pendingVotes = new Set();
  let jobs = [];
  let view = "feed";
  let cursor = null;
  let readVersion = 0;
  let writing = false;

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function makeButton(text, handler, className = "comunidad-btn") {
    const button = element("button", text, className);
    button.type = "button";
    button.addEventListener("click", handler);
    return button;
  }

  function normalizeVoteState(item) {
    const miVoto = item.miVoto === "vale" || item.miVoto === "no_vale"
      ? item.miVoto
      : (item.votado ? "vale" : null);
    return {
      votos: Number(item.votos ?? 0),
      votosNo: Number(item.votosNo ?? 0),
      miVoto,
    };
  }

  function getVoteState(key, item) {
    if (!voteState.has(key) && item) {
      voteState.set(key, normalizeVoteState(item));
    }
    return voteState.get(key) ?? { votos: 0, votosNo: 0, miVoto: null };
  }

  function applyOptimisticVote(prev, targetValor) {
    const next = { ...prev };
    if (prev.miVoto === targetValor) {
      if (targetValor === "vale") next.votos = Math.max(0, next.votos - 1);
      else next.votosNo = Math.max(0, next.votosNo - 1);
      next.miVoto = null;
    } else {
      if (prev.miVoto === "vale") next.votos = Math.max(0, next.votos - 1);
      if (prev.miVoto === "no_vale") next.votosNo = Math.max(0, next.votosNo - 1);
      if (targetValor === "vale") next.votos += 1;
      else next.votosNo += 1;
      next.miVoto = targetValor;
    }
    return next;
  }

  function registerVoteGroup(key, groupApi) {
    let set = voteGroups.get(key);
    if (!set) {
      set = new Set();
      voteGroups.set(key, set);
    }
    set.add(groupApi);
  }

  function syncVoteGroups(key, poppedValor = null) {
    const set = voteGroups.get(key);
    if (!set) return;
    for (const groupApi of set) {
      if (groupApi.node.isConnected === false) {
        set.delete(groupApi);
        continue;
      }
      groupApi.update(poppedValor);
    }
  }

  async function request(path, body) {
    const options = body ? {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    } : {};
    let response;
    let data;
    try {
      response = await fetch(api + path, options);
      data = await response.json();
    } catch {
      throw new Error("No pudimos conectar con la comunidad. Intenta de nuevo.");
    }
    if (!response.ok) throw new Error(data.error || "La comunidad no está disponible.");
    return data;
  }

  async function write(button, action, body, onSuccess) {
    if (writing) return;
    writing = true;
    button.disabled = true;
    retry.hidden = true;
    status.textContent = "Enviando…";
    try {
      const data = await request(action, body);
      onSuccess(data);
    } catch (error) {
      button.disabled = false;
      status.textContent = error.message || "No pudimos guardar tu actividad.";
    } finally {
      writing = false;
    }
  }

  function voteGroup(type, item) {
    const key = type + ":" + item.id;
    const labelTarget = item.titulo || "este comentario";
    if (!pendingVotes.has(key)) {
      voteState.set(key, normalizeVoteState(item));
    }

    const group = element("div", undefined, "comunidad-vote-group");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", "Votar para " + labelTarget);

    const valeCount = element("span", "0", "comunidad-vote-count");
    const noValeCount = element("span", "0", "comunidad-vote-count");

    const valeBtn = makeButton("", () => handleVote("vale"), "comunidad-btn comunidad-vote-btn");
    valeBtn.dataset.vote = "vale";
    valeBtn.append(element("span", "👍 Vale la pena", "comunidad-vote-text"), valeCount);

    const noValeBtn = makeButton("", () => handleVote("no_vale"), "comunidad-btn comunidad-vote-btn");
    noValeBtn.dataset.vote = "no_vale";
    noValeBtn.append(element("span", "👎 No vale la pena", "comunidad-vote-text"), noValeCount);

    function triggerPop(span) {
      span.classList.remove("is-popping");
      void span.offsetWidth;
      span.classList.add("is-popping");
    }

    function update(poppedValor = null) {
      const state = getVoteState(key, item);
      const isPending = pendingVotes.has(key);
      const valePressed = state.miVoto === "vale";
      const noValePressed = state.miVoto === "no_vale";

      valeCount.textContent = String(state.votos);
      noValeCount.textContent = String(state.votosNo);

      valeBtn.setAttribute("aria-pressed", String(valePressed));
      valeBtn.setAttribute("aria-label", "Vale la pena para " + labelTarget + " · " + state.votos + (state.votos === 1 ? " voto" : " votos"));
      valeBtn.disabled = isPending;

      noValeBtn.setAttribute("aria-pressed", String(noValePressed));
      noValeBtn.setAttribute("aria-label", "No vale la pena para " + labelTarget + " · " + state.votosNo + (state.votosNo === 1 ? " voto" : " votos"));
      noValeBtn.disabled = isPending;

      if (poppedValor === "vale") triggerPop(valeCount);
      if (poppedValor === "no_vale") triggerPop(noValeCount);
    }

    async function handleVote(targetValor) {
      if (pendingVotes.has(key)) return;
      const prev = { ...getVoteState(key, item) };
      const nextValor = prev.miVoto === targetValor ? "ninguno" : targetValor;
      const optimistic = applyOptimisticVote(prev, targetValor);

      pendingVotes.add(key);
      voteState.set(key, optimistic);
      retry.hidden = true;
      status.textContent = "Guardando voto…";
      syncVoteGroups(key, targetValor);

      try {
        const data = await request("voto", { tipo: type, id: item.id, valor: nextValor });
        voteState.set(key, normalizeVoteState(data));
        status.textContent = data.miVoto === null ? "Voto retirado." : "¡Voto registrado!";
      } catch (error) {
        voteState.set(key, prev);
        status.textContent = error.message || "No pudimos guardar tu voto.";
      } finally {
        pendingVotes.delete(key);
        syncVoteGroups(key);
      }
    }

    group.append(valeBtn, noValeBtn);
    const groupApi = { node: group, update };
    registerVoteGroup(key, groupApi);
    update();
    return group;
  }

  function jobLink(id, title) {
    const link = element("a", title);
    link.href = "/empleos/" + encodeURIComponent(id) + "/";
    return link;
  }

  function commentItem(item) {
    const row = element("li");
    const date = new Date(item.fecha);
    const time = element("time", dateFormat.format(date));
    time.dateTime = date.toISOString();
    const author = element("p");
    author.append(element("strong", item.alias), " · ", time);
    const actions = element("div", undefined, "comunidad-actions");
    const report = makeButton("Reportar", () => {
      void write(report, "reporte", { id: item.id }, data => {
        reported.add(item.id);
        if (data.oculto) {
          hiddenComments.add(item.id);
          row.remove();
          void load({ message: "Gracias. El comentario se ocultó tras tres reportes." });
          return;
        }
        report.textContent = "Reportado";
        status.textContent = "Gracias. Recibimos tu reporte.";
      });
    });
    report.setAttribute("aria-label", "Reportar el comentario de " + item.alias);
    if (reported.has(item.id)) {
      report.disabled = true;
      report.textContent = "Reportado";
    }
    actions.append(voteGroup("comentario", item), report);
    row.append(author, jobLink(item.jobId, item.titulo), element("p", item.texto), actions);
    return row;
  }

  const AVISOS = [["me_aceptaron", "🎉 Me aceptaron"], ["cerro", "Cerró"], ["cambio_paga", "Cambió la paga"], ["enlace_roto", "Enlace roto"]];
  function jobItem(item) {
    const row = element("li");
    const actions = element("div", undefined, "comunidad-actions");
    actions.append(voteGroup("vacante", item));
    const est = item.estrellas || { promedio: 0, total: 0, mia: 0 };
    const starRow = element("p", undefined, "comunidad-estrellas");
    starRow.append(element("span", est.total ? "★ " + est.promedio + " (" + est.total + (est.total === 1 ? " voto" : " votos") + ") · ¿Vale la pena? " : "¿Vale la pena? Sé el primero: "));
    for (let v = 1; v <= 5; v++) {
      const sb = makeButton(v <= est.mia ? "★" : "☆", () => {
        void write(sb, "estrellas", { jobId: item.id, valor: v }, () => { sb.textContent = "★"; });
      });
      sb.setAttribute("aria-label", v + " estrellas");
      starRow.append(sb);
    }
    row.append(starRow);
    const avisos = item.avisos || {};
    const resumen = AVISOS.filter(([tipo]) => avisos[tipo]).map(([tipo, label]) => label + " ×" + avisos[tipo]).join(" · ");
    if (resumen) row.append(element("p", resumen, "comunidad-avisos"));
    for (const [tipo, label] of AVISOS) {
      const b = makeButton(label, () => {
        void write(b, "aviso", { jobId: item.id, tipo }, () => { b.textContent = label + " ✓"; b.disabled = true; });
      });
      actions.append(b);
    }
    row.append(jobLink(item.id, item.titulo), actions);
    return row;
  }

  function appendList(label, items, makeItem, empty, ordered = false) {
    const list = element(ordered ? "ol" : "ul", undefined, "comunidad-list");
    list.append(...items.map(makeItem));
    results.append(element("h3", label), list);
    if (items.length === 0) {
      list.hidden = true;
      results.append(element("p", empty, "comunidad-empty"));
    }
  }

  function updateJobs(nextJobs) {
    const selected = choice.value;
    jobs = [...nextJobs].sort((a, b) => String(a.titulo || a.id).localeCompare(String(b.titulo || b.id), "es"));
    choice.replaceChildren(...jobs.map(job => {
      const option = element("option", job.titulo);
      option.value = job.id;
      return option;
    }));
    if (jobs.some(job => job.id === selected)) choice.value = selected;
    form.hidden = jobs.length === 0;
    root.querySelector("[data-comunidad-job]").hidden = Boolean(jobId);
    updateJobVote();
  }

  function updateJobVote() {
    const current = jobs.find(job => job.id === choice.value);
    voteSlot.replaceChildren(...(current ? [voteGroup("vacante", current)] : []));
  }

  async function load({ append = false, message = "" } = {}) {
    const version = ++readVersion;
    status.textContent = append ? "Cargando más comentarios…" : "Cargando comunidad…";
    retry.hidden = true;
    more.disabled = true;
    results.setAttribute("aria-busy", "true");
    const query = new URLSearchParams();
    if (view === "feed" && jobId) query.set("jobId", jobId);
    if (append && cursor) query.set("cursor", cursor);
    const params = query.toString();
    try {
      const data = await request(view + (params ? "?" + params : ""));
      if (version !== readVersion) return;
      status.textContent = message;
      alias.textContent = "Tu alias · " + data.alias;
      alias.hidden = false;
      controls.hidden = false;
      cursor = data.cursor ?? null;
      more.hidden = !cursor;
      const comments = data.comentarios?.filter(comment => !hiddenComments.has(comment.id)) ?? [];
      if (append) {
        if (comments.length) {
          const list = results.querySelector("ul");
          list.append(...comments.map(commentItem));
          list.hidden = false;
          results.querySelector(".comunidad-empty")?.remove();
        }
        status.textContent = comments.length
          ? "Comentarios anteriores cargados." : "No quedan más comentarios.";
        return;
      }
      results.replaceChildren();
      if (view === "feed") {
        updateJobs(data.vacantes);
        appendList("Comentarios recientes", comments, commentItem, "Todavía nadie opina. ¿Te animas a romper el hielo? 🧊");
      } else {
        const podium = view === "podio";
        appendList(podium ? "Las tres vacantes del podio" : "Vacantes populares",
          data.vacantes, jobItem, "Todavía no hay vacantes con actividad.", podium);
        if (!podium) appendList("Comentarios populares", comments, commentItem, "Todavía no hay comentarios.");
      }
    } catch (error) {
      if (version !== readVersion) return;
      status.textContent = error.message || "No pudimos cargar la comunidad.";
      retry.hidden = false;
      more.hidden = true;
    } finally {
      if (version === readVersion) {
        results.removeAttribute("aria-busy");
        more.disabled = false;
      }
    }
  }

  views.forEach(button => button.addEventListener("click", () => {
    if (writing) return;
    view = button.dataset.view;
    views.forEach(tab => tab.setAttribute("aria-pressed", String(tab === button)));
    void load();
  }));
  retry.addEventListener("click", () => void load());
  more.addEventListener("click", () => void load({ append: true }));
  choice.addEventListener("change", updateJobVote);
  input.addEventListener("input", () => input.setCustomValidity(""));
  form.addEventListener("submit", event => {
    event.preventDefault();
    const length = [...input.value.normalize("NFKC").trim()].length;
    if (length < 3 || length > 180) {
      input.setCustomValidity("Escribe entre 3 y 180 caracteres.");
      input.reportValidity();
      return;
    }
    const submit = form.querySelector('[type="submit"]');
    void write(submit, "comentario", { jobId: choice.value, texto: input.value }, () => {
      submit.disabled = false;
      input.value = "";
      view = "feed";
      views.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.view === view)));
      void load({ message: "¡Comentario publicado! Puede tardar un momento en aparecer." });
    });
  });
  void load();
  const ideaForm = root.querySelector("[data-idea-form]");
  if (ideaForm) ideaForm.addEventListener("submit", async event => {
    event.preventDefault();
    const texto = ideaForm.querySelector("[data-idea-texto]").value.trim();
    const tipo = ideaForm.querySelector("[data-idea-tipo]").value;
    const estado = ideaForm.querySelector("[data-idea-estado]");
    if (texto.length < 3) { estado.textContent = "Escribe un poco más, por favor."; return; }
    try {
      await request("idea", { texto, tipo });
      estado.textContent = "¡Gracias! +25 puntos para ti. Lo revisamos en la próxima ronda.";
      ideaForm.querySelector("[data-idea-texto]").value = "";
    } catch { estado.textContent = "No se pudo enviar. Inténtalo otra vez."; }
  });
})();
