/* src/templates/mi-cuenta.js — Controlador de la página /mi-cuenta/. */
(function () {
  "use strict";

  function boot() {
  const core = window.TrabajaIACuenta;
  if (!core) return;

  const GOOGLE_CLIENT_ID = "379707724920-2316qf611d3uvrrtcdu86bp59ho88qjv.apps.googleusercontent.com";
  const MESA_STATES = ["Guardada", "Postulado", "En evaluación", "Oferta", "Descartada"];

  const jobsEl = document.getElementById("cuenta-jobs-data");
  let jobsMap = {};
  try {
    const parsed = JSON.parse(jobsEl?.textContent || "{}");
    if (parsed && typeof parsed === "object") jobsMap = parsed;
  } catch {
    jobsMap = {};
  }

  let account = core.loadOrCreateAccount();
  let mesa = core.safeReadJson(core.MESA_KEY, {});
  let postulaciones = core.safeReadJson(core.TRACKING_KEY, {});
  let googleSession = { conectado: false, nombre: "", picture: "" };
  let toastTimer = null;

  function showStatus(msg) {
    const el = document.getElementById("cuenta-status");
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2800);
  }

  function formatDateEs(iso) {
    if (!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return "";
    const [y, m, d] = iso.split("-").map(Number);
    const dt = new Date(Date.UTC(y, m - 1, d));
    return dt.toLocaleDateString("es-MX", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  }

  function persistLocal() {
    core.reconcileFromStorage(account, mesa, postulaciones, core.todayIsoLocal());
    core.safeWriteJson(core.MESA_KEY, mesa);
    core.safeWriteJson(core.TRACKING_KEY, postulaciones);
    core.persistAccount(account);
    document.dispatchEvent(new Event("trabajaia:mesa-tracking-updated"));
  }

  function syncRemote(remote) {
    if (!googleSession.conectado) return;
    if (JSON.stringify(mesa) !== JSON.stringify(remote?.mesa)) fetch("/api/cuenta/mesa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mesa }),
    }).catch(() => {});
    if (remote?.perfil && ["alias", "customAlias", "nonce", "events"].every(
      key => JSON.stringify(account[key]) === JSON.stringify(remote.perfil[key])
    )) return;
    fetch("/api/cuenta/perfil", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        alias: account.alias,
        customAlias: account.customAlias,
        nonce: account.nonce,
        events: account.events,
      }),
    }).catch(() => {});
  }

  function applyRemoteAccount(data) {
    if (!data || !data.ok) return;
    googleSession = {
      conectado: true,
      nombre: String(data.nombre || ""),
      picture: String(data.picture || ""),
    };
    const merged = core.mergeAccountState(account, data.perfil, mesa, data.mesa, postulaciones);
    account = merged.account;
    mesa = merged.mesa;
    postulaciones = merged.postulaciones;
    core.safeWriteJson(core.MESA_KEY, mesa);
    core.safeWriteJson(core.TRACKING_KEY, postulaciones);
    core.persistAccount(account);
    syncRemote(data);
    render();
  }

  function initGoogleBtn() {
    const el = document.getElementById("google-btn");
    if (!el || googleSession.conectado || !window.google?.accounts?.id || el.dataset.listo) return;
    el.dataset.listo = "1";
    window.google.accounts.id.initialize({
      client_id: GOOGLE_CLIENT_ID,
      callback: (resp) => {
        fetch("/api/cuenta/google", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ credential: resp.credential }),
        })
          .then((r) => r.json())
          .then((d) => {
            if (d.ok) {
              applyRemoteAccount(d);
              showStatus("Cuenta de Google conectada y sincronizada.");
            }
          })
          .catch(() => showStatus("No se pudo conectar con Google."));
      },
    });
    window.google.accounts.id.renderButton(el, {
      type: "standard",
      shape: "pill",
      theme: "outline",
      text: "continue_with",
      size: "large",
      locale: "es",
    });
  }

  function createJobRow(id, rec, isAppliedSection) {
    const job = jobsMap[id];
    const row = document.createElement("article");
    row.className = "cuenta-job-row";

    const head = document.createElement("div");
    head.className = "cuenta-job-head";

    const info = document.createElement("div");
    const link = document.createElement("a");
    link.className = "cuenta-job-title";
    link.href = `/empleos/${id}/`;
    link.textContent = job?.title || id;
    info.append(link);

    const meta = document.createElement("p");
    meta.className = "cuenta-job-meta";
    const parts = [];
    if (job?.platform) parts.push(job.platform);
    if (job?.pay) parts.push(job.pay);
    if (rec.updated) parts.push(`Actualizado: ${rec.updated}`);
    meta.textContent = parts.join(" · ") || "Vacante registrada en este navegador";
    info.append(meta);

    head.append(info);
    row.append(head);

    const controls = document.createElement("div");
    controls.className = "cuenta-job-controls";

    const select = document.createElement("select");
    select.setAttribute("aria-label", `Estado de ${job?.title || id}`);
    for (const st of MESA_STATES) {
      const opt = document.createElement("option");
      opt.value = st;
      opt.textContent = st;
      if ((rec.status || "Guardada") === st) opt.selected = true;
      select.append(opt);
    }
    select.addEventListener("change", () => {
      const nextStatus = select.value;
      const today = core.todayIsoLocal();
      mesa[id] = { ...(mesa[id] || {}), status: nextStatus, updated: today, notes: rec.notes || "" };
      if (nextStatus === "Postulado" || nextStatus === "En evaluación" || nextStatus === "Oferta") {
        postulaciones[id] = today;
      } else {
        delete postulaciones[id];
      }
      persistLocal();
      syncRemote();
      render();
      showStatus(`Estado actualizado a ${nextStatus}.`);
    });
    controls.append(select);

    if (!isAppliedSection && (rec.status || "Guardada") === "Guardada") {
      const applyBtn = document.createElement("button");
      applyBtn.type = "button";
      applyBtn.className = "btn btn--primary cuenta-btn";
      applyBtn.textContent = "Marcar como postulada";
      applyBtn.addEventListener("click", () => {
        const today = core.todayIsoLocal();
        mesa[id] = { ...(mesa[id] || {}), status: "Postulado", updated: today, notes: rec.notes || "" };
        postulaciones[id] = today;
        persistLocal();
        syncRemote();
        render();
        showStatus("Vacante marcada como postulada (+25 pts si es primera vez).");
      });
      controls.append(applyBtn);
    }

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn--ghost cuenta-btn";
    removeBtn.textContent = "Quitar";
    removeBtn.addEventListener("click", () => {
      delete mesa[id];
      delete postulaciones[id];
      persistLocal();
      syncRemote();
      render();
      showStatus("Vacante quitada de tu lista.");
    });
    controls.append(removeBtn);

    row.append(controls);

    const notes = document.createElement("textarea");
    notes.className = "cuenta-job-notes";
    notes.rows = 2;
    notes.maxLength = 500;
    notes.placeholder = "Notas personales (requisitos, fechas, links)...";
    notes.setAttribute("aria-label", `Notas para ${job?.title || id}`);
    notes.value = rec.notes || "";
    notes.addEventListener("change", () => {
      mesa[id] = { ...(mesa[id] || { status: "Guardada", updated: core.todayIsoLocal() }), notes: notes.value };
      persistLocal();
      syncRemote();
      render();
    });
    row.append(notes);

    return row;
  }

  function render() {
    const summary = core.computeGamification(account, mesa, postulaciones, core.todayIsoLocal());
    const avatar = core.buildAvatarData(account.alias, account.seed);

    const avatarEl = document.getElementById("cuenta-avatar");
    if (avatarEl) {
      avatarEl.innerHTML = avatar.svg;
      avatarEl.setAttribute("aria-label", avatar.label);
    }

    const gPhoto = document.getElementById("cuenta-google-photo");
    if (gPhoto) {
      if (googleSession.conectado && googleSession.picture) {
        gPhoto.src = googleSession.picture;
        gPhoto.alt = `Foto de Google de ${googleSession.nombre || "tu cuenta"}`;
        gPhoto.hidden = false;
      } else {
        gPhoto.hidden = true;
      }
    }

    const aliasEl = document.querySelector("[data-cuenta-alias]");
    if (aliasEl) aliasEl.textContent = account.alias;

    const levelPill = document.getElementById("cuenta-nivel-pill");
    if (levelPill) levelPill.textContent = `Nivel ${summary.level} · ${summary.levelName}`;

    const sinceEl = document.getElementById("cuenta-desde");
    if (sinceEl) {
      if (googleSession.conectado && account.firstConnectedAt) {
        sinceEl.textContent = `Cuenta conectada desde ${formatDateEs(account.firstConnectedAt)}`;
        sinceEl.hidden = false;
      } else if (account.localFirstSeenAt) {
        sinceEl.textContent = `En este navegador desde ${formatDateEs(account.localFirstSeenAt)}`;
        sinceEl.hidden = false;
      } else {
        sinceEl.hidden = true;
      }
    }

    const syncCopy = document.getElementById("cuenta-sync-copy");
    const googleBtn = document.getElementById("google-btn");
    const logoutBtn = document.getElementById("cuenta-salir-btn");
    if (googleSession.conectado) {
      if (syncCopy) {
        syncCopy.textContent = `Conectado con Google${googleSession.nombre ? ` (${googleSession.nombre})` : ""}. Tus vacantes y progreso se sincronizan con tu cuenta.`;
      }
      if (googleBtn) googleBtn.hidden = true;
      if (logoutBtn) logoutBtn.hidden = false;
    } else {
      if (syncCopy) {
        syncCopy.innerHTML = "<strong>Modo local:</strong> tu progreso y vacantes se guardan solo en este navegador. Conecta Google para respaldar y llevar tu cuenta a otros dispositivos.";
      }
      if (googleBtn) googleBtn.hidden = false;
      if (logoutBtn) logoutBtn.hidden = true;
      initGoogleBtn();
    }

    document.getElementById("cuenta-puntos").textContent = String(summary.points);
    document.getElementById("cuenta-racha").textContent = String(summary.streak.current);
    document.getElementById("cuenta-racha-unit").textContent = summary.streak.current === 1 ? "día" : "días";
    document.getElementById("cuenta-guardadas-count").textContent = String(summary.stats.savedCount);
    document.getElementById("cuenta-aplicadas-count").textContent = String(summary.stats.appliedCount);

    const track = document.getElementById("cuenta-progress-track");
    const fill = document.getElementById("cuenta-progress-fill");
    const pctEl = document.getElementById("cuenta-progreso-pct");
    const progText = document.getElementById("cuenta-progreso-texto");
    if (track) track.setAttribute("aria-valuenow", String(summary.progressPct));
    if (fill) fill.style.width = `${summary.progressPct}%`;
    if (pctEl) pctEl.textContent = `${summary.progressPct}%`;
    if (progText) {
      progText.textContent = summary.nextLevel
        ? `Te faltan ${summary.pointsToNext} pts para llegar a ${summary.nextLevel.name}.`
        : "Alcanzaste el nivel más alto con acciones reales.";
    }

    const bestStreakEl = document.getElementById("cuenta-mejor-racha");
    if (bestStreakEl) {
      if (summary.streak.best > 0) {
        bestStreakEl.textContent = `Mejor racha registrada: ${summary.streak.best} ${summary.streak.best === 1 ? "día" : "días"}.`;
        bestStreakEl.hidden = false;
      } else {
        bestStreakEl.hidden = true;
      }
    }

    document.getElementById("cuenta-next-title").textContent = summary.nextMilestone.title;
    document.getElementById("cuenta-next-detail").textContent = summary.nextMilestone.detail;
    const nextCta = document.getElementById("cuenta-next-cta");
    nextCta.textContent = summary.nextMilestone.ctaLabel;
    nextCta.href = summary.nextMilestone.ctaHref;

    document.getElementById("cuenta-insignias-resumen").textContent =
      `${summary.unlockedCount} de ${summary.badges.length} desbloqueadas`;

    const badgesList = document.getElementById("cuenta-badges-list");
    badgesList.replaceChildren(
      ...summary.badges.map((badge) => {
        const li = document.createElement("li");
        li.className = `cuenta-badge-item${badge.unlocked ? " is-unlocked" : ""}`;
        const icon = document.createElement("span");
        icon.className = "cuenta-badge-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = badge.icon;

        const body = document.createElement("div");
        body.className = "cuenta-badge-body";
        const title = document.createElement("span");
        title.className = "cuenta-badge-title";
        title.textContent = badge.title;
        const desc = document.createElement("span");
        desc.className = "cuenta-badge-desc";
        desc.textContent = badge.description;
        const state = document.createElement("span");
        state.className = "cuenta-badge-state";
        state.textContent = badge.unlocked ? "Conseguida" : `Progreso: ${badge.progress}`;
        body.append(title, desc, state);
        li.append(icon, body);
        return li;
      })
    );

    const levelsList = document.getElementById("cuenta-levels-list");
    levelsList.replaceChildren(
      ...core.LEVELS.map((lvl) => {
        const li = document.createElement("li");
        li.textContent = `Nivel ${lvl.level}: ${lvl.name} (${lvl.min} pts)`;
        return li;
      })
    );

    const savedIds = Object.keys(mesa);
    const appliedIds = new Set(Object.keys(postulaciones));
    for (const [id, rec] of Object.entries(mesa)) {
      if (rec && (rec.status === "Postulado" || rec.status === "En evaluación" || rec.status === "Oferta")) {
        appliedIds.add(id);
      }
    }

    const savedContainer = document.getElementById("cuenta-guardadas-list");
    if (!savedIds.length) {
      savedContainer.innerHTML =
        '<div class="cuenta-empty"><p>Aún no tienes vacantes guardadas en este navegador.</p><a class="btn btn--primary cuenta-btn" href="/empleos/">Explorar vacantes</a></div>';
    } else {
      savedContainer.replaceChildren(...savedIds.map((id) => createJobRow(id, mesa[id], false)));
    }

    const appliedContainer = document.getElementById("cuenta-aplicadas-list");
    const appliedArr = Array.from(appliedIds);
    if (!appliedArr.length) {
      appliedContainer.innerHTML =
        '<div class="cuenta-empty"><p>Aún no has marcado vacantes como postuladas.</p><a class="btn btn--ghost cuenta-btn" href="/descubre/">Hacer match con vacantes</a></div>';
    } else {
      appliedContainer.replaceChildren(
        ...appliedArr.map((id) => {
          const rec = mesa[id] || { status: "Postulado", updated: postulaciones[id] || "", notes: "" };
          return createJobRow(id, rec, true);
        })
      );
    }
  }

  document.getElementById("cuenta-alias-reroll")?.addEventListener("click", () => {
    account.nonce = (Number(account.nonce) || 0) + 1;
    account.alias = core.generateAlias(account.seed, account.nonce);
    account.customAlias = false;
    core.persistAccount(account);
    syncRemote();
    render();
    showStatus(`Nuevo alias: ${account.alias}`);
  });

  const editToggle = document.getElementById("cuenta-alias-edit-toggle");
  const editForm = document.getElementById("cuenta-alias-form");
  const aliasInput = document.getElementById("cuenta-alias-input");
  const aliasError = document.getElementById("cuenta-alias-error");

  editToggle?.addEventListener("click", () => {
    const open = editForm.hidden;
    editForm.hidden = !open;
    editToggle.setAttribute("aria-expanded", String(open));
    if (open) {
      aliasInput.value = account.alias;
      aliasError.hidden = true;
      aliasInput.focus();
    }
  });

  editForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    const res = core.validateAlias(aliasInput.value);
    if (!res.ok) {
      aliasError.textContent = res.error;
      aliasError.hidden = false;
      return;
    }
    account.alias = res.alias;
    account.customAlias = true;
    aliasError.hidden = true;
    editForm.hidden = true;
    editToggle.setAttribute("aria-expanded", "false");
    core.persistAccount(account);
    syncRemote();
    render();
    showStatus(`Alias guardado: ${account.alias}`);
  });

  document.getElementById("cuenta-salir-btn")?.addEventListener("click", () => {
    fetch("/api/cuenta/salir", { method: "POST" }).then(response => {
      if (!response.ok) throw new Error();
      googleSession = { conectado: false, nombre: "", picture: "" };
      const gbtn = document.getElementById("google-btn");
      if (gbtn) delete gbtn.dataset.listo;
      render();
      showStatus("Sesión cerrada. Tu progreso sigue guardado en este navegador.");
    }).catch(() => showStatus("No se pudo cerrar la sesión. Intenta de nuevo."));
  });

  window.addEventListener("storage", (e) => {
    if (e.key === core.MESA_KEY || e.key === core.TRACKING_KEY || e.key === core.STORAGE_KEY) {
      account = core.loadOrCreateAccount();
      mesa = core.safeReadJson(core.MESA_KEY, {});
      postulaciones = core.safeReadJson(core.TRACKING_KEY, {});
      core.reconcileFromStorage(account, mesa, postulaciones, core.todayIsoLocal());
      render();
    }
  });

  document.addEventListener("trabajaia:mesa-tracking-updated", () => {
    mesa = core.safeReadJson(core.MESA_KEY, {});
    postulaciones = core.safeReadJson(core.TRACKING_KEY, {});
    core.reconcileFromStorage(account, mesa, postulaciones, core.todayIsoLocal());
    render();
  });

  core.reconcileFromStorage(account, mesa, postulaciones, core.todayIsoLocal());
  core.persistAccount(account);
  render();

  // El SDK async puede terminar después del primer render.
  window.addEventListener("load", initGoogleBtn, { once: true });
  if (/(?:^|;\s*)__Host-trabajaia_session=1(?:;|$)/.test(document.cookie)) {
    fetch("/api/cuenta")
      .then((r) => r.json())
      .then((d) => {
        if (d.conectado) applyRemoteAccount({ ...d, ok: true });
      })
      .catch(() => {}); // El modo local ya está disponible.
  }
  }

  if (window.TrabajaIACuenta) boot();
  else document.addEventListener("DOMContentLoaded", boot, { once: true });
})();
