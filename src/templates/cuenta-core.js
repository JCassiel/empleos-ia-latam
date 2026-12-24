/* src/templates/cuenta-core.js — Motor puro de identidad y gamificación de Mi cuenta (TrabajaIA).
 * Compatible con navegador (globalThis.TrabajaIACuenta) y Node (module.exports).
 * Regla de oro: nunca inventa fechas, historial, puntos ni logros; todo deriva de eventos reales.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module && module.exports) {
    module.exports = api;
  }
  root.TrabajaIACuenta = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const STORAGE_KEY = "trabajaia:cuenta:v1";
  const MESA_KEY = "trabajaia:mesa";
  const TRACKING_KEY = "trabajaia:postulaciones";
  const ALIAS_RE = /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_-]{3,30}$/;
  const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

  const PROFANITY_PARTS = [
    "puto", "puta", "pendej", "verga", "chinga", "mierd", "cabron",
    "culer", "idiota", "estupid", "imbecil", "nazi", "hitler", "zorra",
    "perra", "malparid", "hijueput", "jodid", "pinche", "maricon",
  ];

  const ANIMALS = [
    { name: "Lagartija", gender: "f", emoji: "🦎" },
    { name: "Elefante", gender: "m", emoji: "🐘" },
    { name: "Capibara", gender: "m", emoji: "🦫" },
    { name: "Ajolote", gender: "m", emoji: "🫧" },
    { name: "Mapache", gender: "m", emoji: "🦝" },
    { name: "Nutria", gender: "f", emoji: "🦦" },
    { name: "Colibri", gender: "m", emoji: "🐦" },
    { name: "Pinguino", gender: "m", emoji: "🐧" },
    { name: "Panda", gender: "m", emoji: "🐼" },
    { name: "Zorro", gender: "m", emoji: "🦊" },
    { name: "Buho", gender: "m", emoji: "🦉" },
    { name: "Tortuga", gender: "f", emoji: "🐢" },
    { name: "Alpaca", gender: "f", emoji: "🦙" },
    { name: "Koala", gender: "m", emoji: "🐨" },
    { name: "Castor", gender: "m", emoji: "🪵" },
    { name: "Flamenco", gender: "m", emoji: "🦩" },
    { name: "Armadillo", gender: "m", emoji: "🛡️" },
    { name: "Gato", gender: "m", emoji: "🐱" },
    { name: "Pato", gender: "m", emoji: "🦆" },
    { name: "Ardilla", gender: "f", emoji: "🐿️" },
  ];

  const ADJECTIVES = [
    ["Trabajador", "Trabajadora"],
    ["Desempleado", "Desempleada"],
    ["Remoto", "Remota"],
    ["EnJunta", "EnJunta"],
    ["ConCafe", "ConCafe"],
    ["Puntual", "Puntual"],
    ["EnPijama", "EnPijama"],
    ["Freelance", "Freelance"],
    ["DeQuincena", "DeQuincena"],
    ["Productivo", "Productiva"],
    ["Aplicando", "Aplicando"],
    ["Bilingue", "Bilingue"],
    ["Curioso", "Curiosa"],
    ["SinJefe", "SinJefe"],
  ];

  const AVATAR_PALETTES = [
    { bg: "#16425b", accent: "#f07b5b", ink: "#f6f3ec" },
    { bg: "#b53d20", accent: "#e8b85c", ink: "#ffffff" },
    { bg: "#1e5631", accent: "#e8b85c", ink: "#f6f3ec" },
    { bg: "#5b3758", accent: "#f0a27a", ink: "#f6f3ec" },
    { bg: "#2b4162", accent: "#7ac0de", ink: "#f6f3ec" },
    { bg: "#7c4a03", accent: "#f6e7cb", ink: "#ffffff" },
  ];

  const LEVELS = [
    { level: 1, min: 0, name: "Explorador inicial" },
    { level: 2, min: 35, name: "Buscador activo" },
    { level: 3, min: 90, name: "Candidato constante" },
    { level: 4, min: 180, name: "Estratega remoto" },
    { level: 5, min: 300, name: "Veterano de postulaciones" },
    { level: 6, min: 500, name: "Leyenda de TrabajaIA" },
  ];

  const STATUS_RANK = {
    Descartada: 0,
    Guardada: 1,
    Postulado: 2,
    "En evaluación": 3,
    Oferta: 4,
  };

  const EVENT_POINTS = {
    save: 10,
    apply: 25,
    eval: 30,
    offer: 50,
    note: 5,
  };

  function hash32(input) {
    let h = 2166136261;
    const str = String(input || "trabajaia");
    for (let i = 0; i < str.length; i += 1) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function todayIsoLocal() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  function isIsoDate(value) {
    return typeof value === "string" && ISO_DATE_RE.test(value);
  }

  function extractIsoDate(value, fallback) {
    if (typeof value === "string") {
      const prefix = value.slice(0, 10);
      if (ISO_DATE_RE.test(prefix)) return prefix;
    }
    return fallback;
  }

  function stripAccents(str) {
    return String(str || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function generateAlias(seed, nonce) {
    const n = Number.isFinite(Number(nonce)) ? Math.max(0, Math.floor(Number(nonce))) : 0;
    const h1 = hash32(`${seed}:${n}:animal`);
    const h2 = hash32(`${seed}:${n}:adj`);
    const h3 = hash32(`${seed}:${n}:num`);
    const animal = ANIMALS[h1 % ANIMALS.length];
    const adjPair = ADJECTIVES[h2 % ADJECTIVES.length];
    const adj = animal.gender === "f" ? adjPair[1] : adjPair[0];
    const suffix = 10 + (h3 % 90);
    return `${animal.name}${adj}${suffix}`;
  }

  function validateAlias(raw) {
    const cleaned = String(raw || "").trim();
    if (!ALIAS_RE.test(cleaned)) {
      return {
        ok: false,
        alias: cleaned,
        error: "Usa de 3 a 30 caracteres: letras, números, guion o guion bajo (sin espacios).",
      };
    }
    const folded = stripAccents(cleaned);
    if (PROFANITY_PARTS.some((part) => folded.includes(part))) {
      return {
        ok: false,
        alias: cleaned,
        error: "Elige un alias amigable, sin palabras ofensivas.",
      };
    }
    return { ok: true, alias: cleaned, error: "" };
  }

  function findAnimalForAlias(alias, seed) {
    const folded = stripAccents(alias);
    for (const animal of ANIMALS) {
      if (folded.startsWith(stripAccents(animal.name))) return animal;
    }
    return ANIMALS[hash32(`${seed}:fallback-animal`) % ANIMALS.length];
  }

  function escapeXml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function buildAvatarData(alias, seed) {
    const safeAlias = String(alias || "TrabajaIA");
    const h = hash32(`${seed || safeAlias}:avatar`);
    const palette = AVATAR_PALETTES[h % AVATAR_PALETTES.length];
    const animal = findAnimalForAlias(safeAlias, seed || safeAlias);
    const initial = escapeXml(safeAlias.charAt(0).toUpperCase() || "T");
    const emoji = animal.emoji;
    const svg =
      `<svg viewBox="0 0 64 64" width="64" height="64" role="img" aria-label="Avatar de ${escapeXml(safeAlias)}" xmlns="http://www.w3.org/2000/svg">` +
      `<rect width="64" height="64" rx="20" fill="${palette.bg}"/>` +
      `<circle cx="50" cy="14" r="10" fill="${palette.accent}" opacity="0.28"/>` +
      `<circle cx="14" cy="52" r="12" fill="${palette.accent}" opacity="0.2"/>` +
      `<circle cx="32" cy="32" r="21" fill="none" stroke="${palette.accent}" stroke-width="2" opacity="0.55"/>` +
      `<text x="32" y="40" text-anchor="middle" font-size="24" font-family="Space Grotesk, sans-serif" font-weight="700" fill="${palette.ink}">${escapeXml(emoji)}</text>` +
      `</svg>`;
    return {
      svg,
      bg: palette.bg,
      accent: palette.accent,
      ink: palette.ink,
      emoji,
      initial,
      label: `Avatar de ${safeAlias}`,
    };
  }

  function createEmptyState(seed, todayIso) {
    const cleanSeed = String(seed || `guest-${Math.random().toString(36).slice(2, 10)}`);
    const alias = generateAlias(cleanSeed, 0);
    return {
      seed: cleanSeed,
      nonce: 0,
      alias,
      customAlias: false,
      localFirstSeenAt: isIsoDate(todayIso) ? todayIso : todayIsoLocal(),
      events: {},
    };
  }

  function normalizeState(raw, fallbackSeed, todayIso) {
    const base = raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
    const seed = typeof base.seed === "string" && base.seed.trim()
      ? base.seed.trim().slice(0, 64)
      : String(fallbackSeed || "guest-local");
    const nonce = Number.isFinite(Number(base.nonce)) ? Math.max(0, Math.floor(Number(base.nonce))) : 0;
    const validAlias = validateAlias(base.alias);
    const alias = validAlias.ok ? validAlias.alias : generateAlias(seed, nonce);
    const events = {};
    if (base.events && typeof base.events === "object" && !Array.isArray(base.events)) {
      for (const [id, ev] of Object.entries(base.events)) {
        if (!ev || typeof ev !== "object") continue;
        const pts = Number(ev.pts);
        if (!Number.isFinite(pts) || pts < 0 || pts > 50) continue;
        events[String(id).slice(0, 100)] = {
          type: String(ev.type || "save").slice(0, 20),
          jobId: String(ev.jobId || "").slice(0, 80),
          pts: Math.round(pts),
          date: extractIsoDate(ev.date, isIsoDate(todayIso) ? todayIso : todayIsoLocal()),
        };
      }
    }
    return {
      seed,
      nonce,
      alias,
      customAlias: Boolean(base.customAlias && validAlias.ok),
      localFirstSeenAt: isIsoDate(base.localFirstSeenAt) ? base.localFirstSeenAt : "",
      events,
    };
  }

  function recordEvent(state, ev) {
    if (!state || !ev || !ev.id) return false;
    if (!state.events || typeof state.events !== "object") state.events = {};
    if (Object.prototype.hasOwnProperty.call(state.events, ev.id)) return false;
    const pts = Math.max(0, Math.min(50, Math.round(Number(ev.pts) || 0)));
    state.events[ev.id] = {
      type: String(ev.type || "save").slice(0, 20),
      jobId: String(ev.jobId || "").slice(0, 80),
      pts,
      date: extractIsoDate(ev.date, todayIsoLocal()),
    };
    return true;
  }

  function reconcileFromStorage(state, mesa, postulaciones, todayIso) {
    const today = isIsoDate(todayIso) ? todayIso : todayIsoLocal();
    const safeMesa = mesa && typeof mesa === "object" && !Array.isArray(mesa) ? mesa : {};
    const safeTrack = postulaciones && typeof postulaciones === "object" && !Array.isArray(postulaciones)
      ? postulaciones
      : {};
    let changed = false;

    for (const [jobId, rec] of Object.entries(safeMesa)) {
      if (!rec || typeof rec !== "object") continue;
      const date = extractIsoDate(rec.updated, today);
      if (recordEvent(state, { id: `save:${jobId}`, type: "save", jobId, pts: EVENT_POINTS.save, date })) {
        changed = true;
      }
      const status = String(rec.status || "Guardada");
      if (status === "Postulado" || status === "En evaluación" || status === "Oferta") {
        if (recordEvent(state, { id: `apply:${jobId}`, type: "apply", jobId, pts: EVENT_POINTS.apply, date })) {
          changed = true;
        }
      }
      if (status === "En evaluación" || status === "Oferta") {
        if (recordEvent(state, { id: `eval:${jobId}`, type: "eval", jobId, pts: EVENT_POINTS.eval, date })) {
          changed = true;
        }
      }
      if (status === "Oferta") {
        if (recordEvent(state, { id: `offer:${jobId}`, type: "offer", jobId, pts: EVENT_POINTS.offer, date })) {
          changed = true;
        }
      }
      if (typeof rec.notes === "string" && rec.notes.trim().length > 0) {
        if (recordEvent(state, { id: `note:${jobId}`, type: "note", jobId, pts: EVENT_POINTS.note, date })) {
          changed = true;
        }
      }
    }

    for (const [jobId, rawDate] of Object.entries(safeTrack)) {
      const date = extractIsoDate(rawDate, today);
      if (recordEvent(state, { id: `apply:${jobId}`, type: "apply", jobId, pts: EVENT_POINTS.apply, date })) {
        changed = true;
      }
    }

    return changed;
  }

  function addDays(isoDate, delta) {
    const [y, m, d] = isoDate.split("-").map(Number);
    const dt = new Date(Date.UTC(y, m - 1, d + delta));
    return dt.toISOString().slice(0, 10);
  }

  function computeStreak(events, todayIso) {
    const today = isIsoDate(todayIso) ? todayIso : todayIsoLocal();
    const dates = Array.from(
      new Set(
        Object.values(events || {})
          .map((ev) => ev && ev.date)
          .filter(isIsoDate)
      )
    ).sort();

    if (!dates.length) return { current: 0, best: 0, activeDates: 0 };

    let best = 1;
    let run = 1;
    for (let i = 1; i < dates.length; i += 1) {
      if (dates[i] === addDays(dates[i - 1], 1)) {
        run += 1;
        if (run > best) best = run;
      } else {
        run = 1;
      }
    }

    const dateSet = new Set(dates);
    let anchor = null;
    if (dateSet.has(today)) anchor = today;
    else if (dateSet.has(addDays(today, -1))) anchor = addDays(today, -1);

    let current = 0;
    if (anchor) {
      let cursor = anchor;
      while (dateSet.has(cursor)) {
        current += 1;
        cursor = addDays(cursor, -1);
      }
    }

    return { current, best, activeDates: dates.length };
  }

  function computeStats(mesa, postulaciones) {
    const safeMesa = mesa && typeof mesa === "object" && !Array.isArray(mesa) ? mesa : {};
    const safeTrack = postulaciones && typeof postulaciones === "object" && !Array.isArray(postulaciones)
      ? postulaciones
      : {};
    const appliedIds = new Set(Object.keys(safeTrack));
    const savedIds = new Set();
    let evalCount = 0;
    let offerCount = 0;
    let notesCount = 0;

    for (const [id, rec] of Object.entries(safeMesa)) {
      if (!rec || typeof rec !== "object") continue;
      savedIds.add(id);
      const status = String(rec.status || "Guardada");
      if (status === "Postulado" || status === "En evaluación" || status === "Oferta") {
        appliedIds.add(id);
      }
      if (status === "En evaluación" || status === "Oferta") evalCount += 1;
      if (status === "Oferta") offerCount += 1;
      if (typeof rec.notes === "string" && rec.notes.trim().length > 0) notesCount += 1;
    }

    return {
      savedCount: savedIds.size,
      appliedCount: appliedIds.size,
      evalCount,
      offerCount,
      notesCount,
    };
  }

  function computeGamification(state, mesa, postulaciones, todayIso) {
    const events = state && state.events ? state.events : {};
    const points = Object.values(events).reduce((sum, ev) => sum + (Number(ev?.pts) || 0), 0);
    const stats = computeStats(mesa, postulaciones);
    const streak = computeStreak(events, todayIso);

    let levelObj = LEVELS[0];
    for (const lvl of LEVELS) {
      if (points >= lvl.min) levelObj = lvl;
    }
    const nextLevel = LEVELS.find((lvl) => lvl.min > points) || null;
    const progressPct = nextLevel
      ? Math.max(0, Math.min(100, Math.round(((points - levelObj.min) / (nextLevel.min - levelObj.min)) * 100)))
      : 100;
    const pointsToNext = nextLevel ? Math.max(0, nextLevel.min - points) : 0;

    const badges = [
      {
        id: "primera_guardada",
        icon: "🔖",
        title: "Primera guardada",
        description: "Guarda tu primera vacante en Mi cuenta.",
        unlocked: stats.savedCount >= 1,
        progress: `${Math.min(stats.savedCount, 1)}/1`,
      },
      {
        id: "primera_postulacion",
        icon: "🚀",
        title: "Primera postulación",
        description: "Marca tu primera vacante como postulada.",
        unlocked: stats.appliedCount >= 1,
        progress: `${Math.min(stats.appliedCount, 1)}/1`,
      },
      {
        id: "notas_claras",
        icon: "📝",
        title: "Notas claras",
        description: "Agrega notas útiles en 2 vacantes guardadas.",
        unlocked: stats.notesCount >= 2,
        progress: `${Math.min(stats.notesCount, 2)}/2`,
      },
      {
        id: "postulante_constante",
        icon: "🎯",
        title: "Postulante constante",
        description: "Acumula 3 vacantes aplicadas.",
        unlocked: stats.appliedCount >= 3,
        progress: `${Math.min(stats.appliedCount, 3)}/3`,
      },
      {
        id: "radar_activo",
        icon: "🧭",
        title: "Radar activo",
        description: "Guarda 5 vacantes para comparar con criterio.",
        unlocked: stats.savedCount >= 5,
        progress: `${Math.min(stats.savedCount, 5)}/5`,
      },
      {
        id: "racha_3",
        icon: "🔥",
        title: "Racha de 3 días",
        description: "Registra actividad real durante 3 días seguidos.",
        unlocked: streak.best >= 3,
        progress: `${Math.min(streak.best, 3)}/3`,
      },
      {
        id: "en_evaluacion",
        icon: "💬",
        title: "En evaluación",
        description: "Lleva al menos 1 vacante a evaluación u oferta.",
        unlocked: stats.evalCount >= 1,
        progress: `${Math.min(stats.evalCount, 1)}/1`,
      },
      {
        id: "leyenda",
        icon: "👑",
        title: "Leyenda de TrabajaIA",
        description: "Alcanza 500 puntos con acciones reales.",
        unlocked: points >= 500,
        progress: `${Math.min(points, 500)}/500`,
      },
    ];

    let nextMilestone;
    if (stats.savedCount === 0 && stats.appliedCount === 0) {
      nextMilestone = {
        title: "Guarda tu primera vacante",
        detail: "Explora vacantes activas y guarda una para ganar +10 pts.",
        ctaLabel: "Explorar vacantes",
        ctaHref: "/empleos/",
      };
    } else if (stats.appliedCount === 0) {
      nextMilestone = {
        title: "Registra tu primera postulación",
        detail: "Cuando postules a una vacante, márcala como Postulado (+25 pts).",
        ctaLabel: "Ver mis guardadas",
        ctaHref: "#sec-guardadas",
      };
    } else if (stats.appliedCount < 3) {
      nextMilestone = {
        title: "Llega a 3 vacantes aplicadas",
        detail: `Llevas ${stats.appliedCount} de 3 para desbloquear «Postulante constante».`,
        ctaLabel: "Descubrir más vacantes",
        ctaHref: "/descubre/",
      };
    } else if (nextLevel) {
      nextMilestone = {
        title: `Sube a ${nextLevel.name}`,
        detail: `Te faltan ${pointsToNext} pts para alcanzar el nivel ${nextLevel.level}.`,
        ctaLabel: "Revisar vacantes",
        ctaHref: "/empleos/",
      };
    } else {
      nextMilestone = {
        title: "Nivel máximo alcanzado",
        detail: "Sigue dando seguimiento real a tus vacantes y notas.",
        ctaLabel: "Ir a empleos",
        ctaHref: "/empleos/",
      };
    }

    return {
      points,
      level: levelObj.level,
      levelName: levelObj.name,
      nextLevel,
      progressPct,
      pointsToNext,
      streak,
      stats,
      badges,
      unlockedCount: badges.filter((b) => b.unlocked).length,
      nextMilestone,
    };
  }

  function mergeMesaRecords(localRec, remoteRec) {
    if (!localRec) return { ...remoteRec };
    if (!remoteRec) return { ...localRec };
    const localRank = STATUS_RANK[localRec.status] ?? 0;
    const remoteRank = STATUS_RANK[remoteRec.status] ?? 0;
    const winner = remoteRank > localRank ? remoteRec : localRec;
    const notes =
      (localRec.notes && localRec.notes.trim()) ||
      (remoteRec.notes && remoteRec.notes.trim()) ||
      "";
    return {
      status: winner.status || "Guardada",
      updated: winner.updated || localRec.updated || remoteRec.updated || "",
      notes,
    };
  }

  function mergeAccountState(localAccount, remoteProfile, localMesa, remoteMesa, localPostulaciones) {
    const mergedMesa = {};
    const lMesa = localMesa && typeof localMesa === "object" ? localMesa : {};
    const rMesa = remoteMesa && typeof remoteMesa === "object" ? remoteMesa : {};
    const allIds = new Set([...Object.keys(lMesa), ...Object.keys(rMesa)]);
    for (const id of allIds) {
      mergedMesa[id] = mergeMesaRecords(lMesa[id], rMesa[id]);
    }

    const mergedPostulaciones = { ...(localPostulaciones && typeof localPostulaciones === "object" ? localPostulaciones : {}) };
    for (const [id, rec] of Object.entries(mergedMesa)) {
      if (
        (rec.status === "Postulado" || rec.status === "En evaluación" || rec.status === "Oferta") &&
        !mergedPostulaciones[id]
      ) {
        mergedPostulaciones[id] = extractIsoDate(rec.updated, todayIsoLocal());
      }
    }

    const mergedEvents = {
      ...(localAccount && localAccount.events ? localAccount.events : {}),
    };
    const rEvents = remoteProfile && remoteProfile.events && typeof remoteProfile.events === "object"
      ? remoteProfile.events
      : {};
    for (const [evId, ev] of Object.entries(rEvents)) {
      if (!mergedEvents[evId] && ev && typeof ev === "object") {
        mergedEvents[evId] = ev;
      }
    }

    const localValid = localAccount && validateAlias(localAccount.alias).ok;
    const remoteValid = remoteProfile && validateAlias(remoteProfile.alias).ok;
    let alias = localValid ? localAccount.alias : generateAlias(localAccount?.seed || "guest", 0);
    let customAlias = Boolean(localAccount?.customAlias && localValid);
    let nonce = Number.isFinite(Number(localAccount?.nonce)) ? Number(localAccount.nonce) : 0;

    if (remoteProfile?.customAlias && remoteValid) {
      alias = remoteProfile.alias;
      customAlias = true;
    } else if (!customAlias && remoteValid) {
      alias = remoteProfile.alias;
      if (Number.isFinite(Number(remoteProfile.nonce))) nonce = Number(remoteProfile.nonce);
    }

    const mergedAccount = {
      seed: localAccount?.seed || "guest",
      nonce,
      alias,
      customAlias,
      localFirstSeenAt: isIsoDate(localAccount?.localFirstSeenAt) ? localAccount.localFirstSeenAt : "",
      firstConnectedAt: isIsoDate(remoteProfile?.firstConnectedAt) ? remoteProfile.firstConnectedAt : "",
      events: mergedEvents,
    };

    reconcileFromStorage(mergedAccount, mergedMesa, mergedPostulaciones, todayIsoLocal());

    return {
      account: mergedAccount,
      mesa: mergedMesa,
      postulaciones: mergedPostulaciones,
    };
  }

  function safeReadJson(key, fallback) {
    try {
      const storage = typeof localStorage !== "undefined" ? localStorage : null;
      if (!storage) return fallback;
      const parsed = JSON.parse(storage.getItem(key) || "null");
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : fallback;
    } catch {
      return fallback;
    }
  }

  function safeWriteJson(key, value) {
    try {
      const storage = typeof localStorage !== "undefined" ? localStorage : null;
      if (!storage) return;
      storage.setItem(key, JSON.stringify(value));
    } catch {
      // Sin almacenamiento disponible (modo privado / cuota).
    }
  }

  function loadOrCreateAccount() {
    const today = todayIsoLocal();
    const raw = safeReadJson(STORAGE_KEY, null);
    if (raw) {
      const normalized = normalizeState(raw, raw.seed, today);
      if (!normalized.localFirstSeenAt) normalized.localFirstSeenAt = today;
      return normalized;
    }
    const seed = `local-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    const created = createEmptyState(seed, today);
    safeWriteJson(STORAGE_KEY, created);
    return created;
  }

  function persistAccount(account) {
    safeWriteJson(STORAGE_KEY, account);
    if (typeof document !== "undefined" && typeof Event === "function") {
      document.dispatchEvent(new Event("trabajaia:cuenta-updated"));
    }
  }

  function reconcileAndPersist() {
    const account = loadOrCreateAccount();
    const mesa = safeReadJson(MESA_KEY, {});
    const postulaciones = safeReadJson(TRACKING_KEY, {});
    const changed = reconcileFromStorage(account, mesa, postulaciones, todayIsoLocal());
    if (changed) persistAccount(account);
    return {
      account,
      mesa,
      postulaciones,
      summary: computeGamification(account, mesa, postulaciones, todayIsoLocal()),
    };
  }

  return {
    STORAGE_KEY,
    MESA_KEY,
    TRACKING_KEY,
    LEVELS,
    STATUS_RANK,
    EVENT_POINTS,
    todayIsoLocal,
    generateAlias,
    validateAlias,
    buildAvatarData,
    createEmptyState,
    normalizeState,
    recordEvent,
    reconcileFromStorage,
    computeStreak,
    computeStats,
    computeGamification,
    mergeAccountState,
    loadOrCreateAccount,
    persistAccount,
    reconcileAndPersist,
    safeReadJson,
    safeWriteJson,
  };
});
