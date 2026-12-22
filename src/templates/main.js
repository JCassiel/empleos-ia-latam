// src/templates/main.js
(() => {
  "use strict";

  // Idioma de la página (Fase 1 /en/): todas las cadenas que main.js
  // escribe en el DOM salen de aquí; en español son las mismas de antes.
  const LANG = document.documentElement.lang &&
    document.documentElement.lang.toLowerCase().startsWith("en") ? "en" : "es";
  const FALLBACK_LOCALE = LANG === "en" ? "en-US" : "es-MX";
  const STR = {
    es: {
      areaLabels: { espanol: "Español", finanzas: "Finanzas y contabilidad", datos: "Datos y evaluación" },
      monthsShort: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
      rolesCounter: (count, total) => "Mostrando " + count + " de " + total + " roles",
      fromPay: value => "Desde $" + value + " USD/hora",
      floorNote: "Se compara el mínimo publicado en USD por hora. Se excluyen topes sin mínimo, tarifas escalonadas, estimadas y pagos por tarea o proyecto.",
      variantLanguage: "Idioma",
      variants: count => count === 1 ? "variante" : "variantes",
      minPayNote: value => "Solo se muestran roles con paga publicada que puede llegar al menos a $" + value + " USD/hora. Los roles sin paga publicada no aparecen con este filtro.",
      noexpNote: () => "Solo se muestran roles documentados como que no piden título ni experiencia previa. Los roles que no documentan sus requisitos no aparecen con este filtro. <a href=\"/guias/como-postularse-sin-experiencia\">Cómo postularse sin experiencia</a>.",
      removeFilter: label => "Quitar filtro: " + label,
      recommendOneLeft: "Falta una respuesta",
      recommendTwoLeft: "Faltan dos respuestas",
      recommendCount: n => "Te recomendamos " + n + (n === 1 ? " rol" : " roles"),
      recommendEmpty: "Prueba otra área o elige «Cualquiera» en la paga para ampliar tu búsqueda.",
      recommendAdvanced: "Estos son para subir de nivel.",
      recommendEasy: "Estos ya los puedes hacer hoy.",
      jobsBase: "/empleos/",
      trackingOne: "1 rol marcado como postulado",
      trackingMany: n => n + " roles marcados como postulados",
      trackingRemove: "Quitar",
      usdPerMonth: " USD/mes",
      localPerMonth: "/mes)",
      fxPerHour: "/hora)",
      fxPerMonthApprox: "/mes aprox.)",
      fxUpTo: "(hasta ≈ ",
      fxNote: (dateStr, rate, currency, source) => "Tipo de cambio del " + dateStr + ": 1 USD = " + rate + " " + currency + " (fuente: " + source + ").",
      fxSourceFallback: "referencia diaria",
      calcPerHour: "/hora",
      calcPerWeek: " h/semana",
      calcPerMonth: "/mes",
      calcRolesFrom: min => "Ver roles desde $" + min + "/hora →",
      calcRolesAll: "Ver todos los roles →",
      netGross: "Bruto mensual",
      netReceive: "Menos recepción (4,45% + IVA)",
      netFixed: "Menos comisión fija (US$0,30 por pago + IVA)",
      netFx: "Menos conversión (3,5% + IVA)",
      netTotal: "Neto mensual",
      netNoFee: "Sin comisión de cobro documentada",
      netWise: "Menos conversión (0,4%–1%)",
      netFixedNote: "Comisión fija no restada: frecuencia no publicada",
      glossaryCounter: (count, total) => "Mostrando " + count + " de " + total + " términos",
      newsletterUnavailable: "Las alertas aún no están disponibles. Tu correo no se guardó.",
      themeToLight: "Cambiar a tema claro",
      themeToDark: "Cambiar a tema oscuro",
      menuOpen: "Abrir menú",
      menuClose: "Cerrar menú",
      compatStatusDefault: "Responde las preguntas para ver qué roles encajan con tu perfil.",
      compatStatusRanked: (shown, total) => "Mostrando " + shown + " de " + total + " roles, ordenados por compatibilidad",
      compatHidden: n => n + (n === 1 ? " rol oculto" : " roles ocultos") + " porque su dificultad supera la máxima que elegiste.",
      compatLabels: { alta: "Encaja con tu perfil", media: "Te puede encajar", baja: "Fuera de tu área" },
      simuladorCorrecto: "Correcto: tu puntuación coincide con la guía.",
      simuladorIncorrecto: "No es así: lee el porqué abajo.",
      simuladorGoldenInicial: "Marca los puntos que cumple tu respuesta.",
      simuladorGoldenConteo: n => "Marcaste " + n + " de 5 puntos." + (n === 5 ? " Si cumple los cinco, ya sabes escribir una." : ""),
      papPerWeek: " h/semana",
      papMesSingular: "1 mes",
      papMesesPlural: n => n + " meses",
      papBadge: "Te alcanza en 1 mes"
    },
    en: {
      areaLabels: { espanol: "Spanish", finanzas: "Finance and accounting", datos: "Data and evaluation" },
      monthsShort: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
      rolesCounter: (count, total) => "Showing " + count + " of " + total + " roles",
      fromPay: value => "From $" + value + " USD/hr",
      floorNote: "Compares posted minimums in USD per hour. Rates with only a cap, stepped or estimated rates, and pay per task or project are excluded.",
      variantLanguage: "Language",
      variants: count => count === 1 ? "variant" : "variants",
      minPayNote: value => "Only roles with posted pay that can reach at least $" + value + " USD/hr are shown. Roles without posted pay do not appear with this filter.",
      noexpNote: () => "Only roles documented as not requiring a degree or previous experience are shown. Roles that do not document their requirements do not appear with this filter. <a href=\"/en/guides/como-postularse-sin-experiencia\">How to apply with no experience</a>.",
      removeFilter: label => "Remove filter: " + label,
      recommendOneLeft: "One answer left",
      recommendTwoLeft: "Two answers left",
      recommendCount: n => "We recommend " + n + (n === 1 ? " role" : " roles"),
      recommendEmpty: "Try another area or choose \u201cAny\u201d for pay to widen your search.",
      recommendAdvanced: "These are to level up.",
      recommendEasy: "You can do these today.",
      jobsBase: "/en/jobs/",
      trackingOne: "1 role marked as applied",
      trackingMany: n => n + " roles marked as applied",
      trackingRemove: "Remove",
      usdPerMonth: " USD/mo",
      localPerMonth: "/mo)",
      fxPerHour: "/hr)",
      fxPerMonthApprox: "/mo approx.)",
      fxUpTo: "(up to ≈ ",
      fxNote: (dateStr, rate, currency, source) => "Exchange rate as of " + dateStr + ": 1 USD = " + rate + " " + currency + " (source: " + source + ").",
      fxSourceFallback: "daily reference",
      calcPerHour: "/hr",
      calcPerWeek: " h/week",
      calcPerMonth: "/mo",
      calcRolesFrom: min => "See roles from $" + min + "/hr →",
      calcRolesAll: "See all roles →",
      netGross: "Gross per month",
      netReceive: "Less receiving fee (4.45% + VAT)",
      netFixed: "Less fixed fee (US$0.30 per payment + VAT)",
      netFx: "Less conversion (3.5% + VAT)",
      netTotal: "Net per month",
      netNoFee: "No collection fee documented",
      netWise: "Less conversion (0.4%–1%)",
      netFixedNote: "Fixed fee not subtracted: payment frequency not published",
      glossaryCounter: (count, total) => "Showing " + count + " of " + total + " terms",
      newsletterUnavailable: "Alerts aren't available yet. Your email wasn't saved.",
      themeToLight: "Switch to light theme",
      themeToDark: "Switch to dark theme",
      menuOpen: "Open menu",
      menuClose: "Close menu",
      compatStatusDefault: "Answer the questions to see which roles fit your profile.",
      compatStatusRanked: (shown, total) => "Showing " + shown + " of " + total + " roles, ranked by fit",
      compatHidden: n => n + (n === 1 ? " role hidden" : " roles hidden") + " because their difficulty is above the maximum you picked.",
      compatLabels: { alta: "Strong match", media: "Possible match", baja: "Outside your area" },
      simuladorCorrecto: "Correct: your score matches the guide.",
      simuladorIncorrecto: "Not quite: read why below.",
      simuladorGoldenInicial: "Check the points your answer meets.",
      simuladorGoldenConteo: n => "You checked " + n + " of 5 points." + (n === 5 ? " If it meets all five, you know how to write one." : ""),
      papPerWeek: " h/week",
      papMesSingular: "1 month",
      papMesesPlural: n => n + " months",
      papBadge: "Fits in 1 month"
    }
  };
  const T = STR[LANG];
  const areaLabels = T.areaLabels;
  const filterFields = {
    plataforma: "platform",
    dificultad: "difficulty",
    tipo: "type",
    paga: "hasPay",
    sin_experiencia: "sinExperiencia"
  };
  // Paga mínima (T-FILT): opciones del filtro visible en /empleos/ y
  // /en/jobs/. El 40 solo llega por el recomendador, que ya lo usaba.
  const MINPAY_OPTIONS = ["10", "15", "20", "30", "40"];
  // Semántica del filtro: el rol califica si su paga puede llegar al
  // menos al mínimo (tope del rango >= mínimo). Sin paga publicada el
  // rol nunca cumple un mínimo: no se esconde en silencio, la nota
  // #minpay-note lo dice mientras el filtro está activo.
  function meetsMinPay(payTop, minimum) {
    if (!(minimum > 0)) return true;
    if (payTop === "" || payTop === null || payTop === undefined) return false;
    return Number(payTop) >= minimum;
  }
  const fold = text => (text || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  // Mapa de zonas horarias IANA a moneda local (sin IP ni backend).
  const TIMEZONE_TO_CURRENCY = {
    // México
    "America/Mexico_City": "MXN",
    "America/Cancun": "MXN",
    "America/Merida": "MXN",
    "America/Monterrey": "MXN",
    "America/Matamoros": "MXN",
    "America/Mazatlan": "MXN",
    "America/Chihuahua": "MXN",
    "America/Ojinaga": "MXN",
    "America/Hermosillo": "MXN",
    "America/Tijuana": "MXN",
    "America/Bahia_Banderas": "MXN",
    "America/Ciudad_Juarez": "MXN",
    "Mexico/General": "MXN",
    "Mexico/BajaNorte": "MXN",
    "Mexico/BajaSur": "MXN",
    // Brasil
    "America/Sao_Paulo": "BRL",
    "America/Fortaleza": "BRL",
    "America/Recife": "BRL",
    "America/Bahia": "BRL",
    "America/Belem": "BRL",
    "America/Manaus": "BRL",
    "America/Cuiaba": "BRL",
    "America/Campo_Grande": "BRL",
    "America/Porto_Velho": "BRL",
    "America/Rio_Branco": "BRL",
    "America/Maceio": "BRL",
    "America/Araguaina": "BRL",
    "America/Santarem": "BRL",
    "America/Boa_Vista": "BRL",
    "America/Noronha": "BRL",
    "Brazil/East": "BRL",
    // Colombia
    "America/Bogota": "COP",
    // Argentina
    "America/Argentina/Buenos_Aires": "ARS",
    "America/Argentina/Cordoba": "ARS",
    "America/Argentina/Salta": "ARS",
    "America/Argentina/Jujuy": "ARS",
    "America/Argentina/Tucuman": "ARS",
    "America/Argentina/Catamarca": "ARS",
    "America/Argentina/La_Rioja": "ARS",
    "America/Argentina/San_Juan": "ARS",
    "America/Argentina/Mendoza": "ARS",
    "America/Argentina/San_Luis": "ARS",
    "America/Argentina/Rio_Gallegos": "ARS",
    "America/Argentina/Ushuaia": "ARS",
    "America/Buenos_Aires": "ARS",
    "America/Cordoba": "ARS",
    "America/Mendoza": "ARS",
    // Chile
    "America/Santiago": "CLP",
    "America/Punta_Arenas": "CLP",
    "Pacific/Easter": "CLP",
    "Chile/Continental": "CLP",
    // Perú
    "America/Lima": "PEN",
    // Resto de LATAM
    "America/Montevideo": "UYU",
    "America/Santo_Domingo": "DOP",
    "America/Costa_Rica": "CRC",
    "America/Guatemala": "GTQ",
    "America/La_Paz": "BOB",
    "America/Asuncion": "PYG",
    "America/Tegucigalpa": "HNL",
    "America/Managua": "NIO",
    // Países dolarizados / EE. UU.
    "America/Guayaquil": "USD",
    "America/El_Salvador": "USD",
    "America/Panama": "USD",
    "America/Puerto_Rico": "USD",
    "America/New_York": "USD",
    "America/Chicago": "USD",
    "America/Denver": "USD",
    "America/Los_Angeles": "USD",
    "America/Phoenix": "USD",
    "America/Anchorage": "USD",
    "Pacific/Honolulu": "USD",
    // Canadá y Reino Unido
    "America/Toronto": "CAD",
    "America/Vancouver": "CAD",
    "America/Montreal": "CAD",
    "America/Edmonton": "CAD",
    "America/Winnipeg": "CAD",
    "America/Halifax": "CAD",
    "Europe/London": "GBP",
    // Eurozona
    "Europe/Madrid": "EUR",
    "Atlantic/Canary": "EUR",
    "Europe/Paris": "EUR",
    "Europe/Berlin": "EUR",
    "Europe/Rome": "EUR",
    "Europe/Lisbon": "EUR",
    "Europe/Amsterdam": "EUR",
    "Europe/Brussels": "EUR",
    "Europe/Vienna": "EUR",
    "Europe/Dublin": "EUR",
    "Europe/Helsinki": "EUR",
    "Europe/Athens": "EUR",
    // India
    "Asia/Kolkata": "INR",
    "Asia/Calcutta": "INR"
  };
  const REGION_TO_CURRENCY = {
    MX: "MXN",
    BR: "BRL",
    CO: "COP",
    AR: "ARS",
    CL: "CLP",
    PE: "PEN",
    UY: "UYU",
    DO: "DOP",
    CR: "CRC",
    GT: "GTQ",
    BO: "BOB",
    PY: "PYG",
    HN: "HNL",
    NI: "NIO",
    IN: "INR",
    ES: "EUR",
    FR: "EUR",
    DE: "EUR",
    IT: "EUR",
    PT: "EUR",
    NL: "EUR",
    BE: "EUR",
    AT: "EUR",
    IE: "EUR",
    FI: "EUR",
    GR: "EUR",
    GB: "GBP",
    CA: "CAD",
    US: "USD",
    EC: "USD",
    SV: "USD",
    PA: "USD",
    PR: "USD"
  };
  const CURRENCY_SYMBOLS = {
    MXN: "$",
    ARS: "$",
    CLP: "$",
    COP: "$",
    UYU: "$",
    DOP: "$",
    CAD: "$",
    BRL: "R$",
    PEN: "S/",
    EUR: "€",
    INR: "₹",
    GBP: "£",
    CRC: "₡",
    GTQ: "Q",
    BOB: "Bs ",
    PYG: "₲",
    HNL: "L ",
    NIO: "C$"
  };
  function detectVisitorCurrency() {
    try {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (tz && Object.hasOwn(TIMEZONE_TO_CURRENCY, tz)) {
        return TIMEZONE_TO_CURRENCY[tz];
      }
    } catch (_) {
      // Continuar al fallback por idioma.
    }

    const langs = Array.isArray(navigator.languages) && navigator.languages.length
      ? navigator.languages
      : [navigator.language];
    for (const lang of langs) {
      if (typeof lang !== "string") continue;
      const parts = lang.replace("_", "-").split("-");
      if (parts.length >= 2) {
        const region = parts[parts.length - 1].toUpperCase();
        if (Object.hasOwn(REGION_TO_CURRENCY, region)) {
          return REGION_TO_CURRENCY[region];
        }
      }
    }
    return "USD";
  }

  function formatLocalAmount(amount, currency, locale, maxDecimals) {
    let formatted;
    try {
      formatted = new Intl.NumberFormat(locale, {
        minimumFractionDigits: 0,
        maximumFractionDigits: maxDecimals
      }).format(amount);
    } catch (_) {
      formatted = amount.toFixed(2);
    }
    const symbol = CURRENCY_SYMBOLS[currency] || "";
    return symbol + formatted + " " + currency;
  }

  function formatShortDate(isoDate) {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate || "");
    if (!match) return isoDate || "";
    const day = Number(match[3]);
    const month = T.monthsShort[Number(match[2]) - 1] || match[2];
    return day + " " + month + " " + match[1];
  }

  function parsePlatformHourlyTop(text) {
    // Solo parsea rangos simples por hora (sin ";" ni unidades mixtas).
    // Acepta "/hora" y "/hr" (las fichas en inglés usan "USD/hr").
    if (!text || text.includes(";") || !/\/\s*(hora|hr)\b/i.test(text)) return null;
    const match = /\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*[–-]\s*\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?))?\s*(?:USD\s*)?\/\s*(hora|hr)\b/i.exec(text);
    if (!match) return null;
    const topStr = match[2] || match[1];
    const value = Number(topStr.replace(/,/g, ""));
    return Number.isFinite(value) && value > 0 ? value : null;
  }

  // Tema claro/oscuro (3 dic 2026): el script inline de base.html ya
  // fijó data-theme antes de pintar (guardado > hora del día, con
  // ?tema=claro|oscuro solo para esa carga). Aquí solo se cablea el
  // toggle del header y se persiste la elección manual, que manda
  // siempre sobre la hora del día.
  const THEME_KEY = "trabajaia:tema";
  const THEME_META = { claro: "#f6f3ec", oscuro: "#0e1216" };
  function initTheme() {
    const toggle = document.querySelector("#theme-toggle");
    const meta = document.querySelector('meta[name="theme-color"]');
    function currentTheme() {
      return document.documentElement.getAttribute("data-theme") === "light" ? "claro" : "oscuro";
    }
    function applyTheme(theme, save) {
      document.documentElement.setAttribute("data-theme", theme === "claro" ? "light" : "dark");
      if (meta) meta.setAttribute("content", THEME_META[theme]);
      if (toggle) {
        const toLight = theme === "oscuro";
        toggle.setAttribute("aria-label", toLight ? T.themeToLight : T.themeToDark);
      }
      if (save) {
        try {
          localStorage.setItem(THEME_KEY, theme);
        } catch (_) {
          // Almacenamiento no disponible: el tema solo dura esta carga.
        }
      }
    }
    if (toggle) {
      toggle.addEventListener("click", () => {
        applyTheme(currentTheme() === "claro" ? "oscuro" : "claro", true);
      });
    }
    applyTheme(currentTheme(), false);
  }

  // Menú móvil (3 dic 2026, como Gangaka): estado puro para el
  // harness Node (window.__trabajaiaMenu). "toggle" invierte;
  // "escape", "outside" y "link" cierran; cualquier otro evento no
  // cambia el estado.
  function menuNextState(isOpen, event) {
    if (event === "toggle") return !isOpen;
    if (event === "escape" || event === "outside" || event === "link") return false;
    return isOpen;
  }

  function initMenu() {
    const toggle = document.querySelector("#menu-toggle");
    const panel = document.querySelector("#menu-panel");
    if (!toggle || !panel) return;
    let isOpen = false;
    function setOpen(open) {
      isOpen = open;
      panel.classList.toggle("menu--open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? T.menuClose : T.menuOpen);
    }
    toggle.addEventListener("click", () => {
      setOpen(menuNextState(isOpen, "toggle"));
    });
    panel.addEventListener("click", event => {
      if (event.target.closest("a")) setOpen(menuNextState(isOpen, "link"));
    });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && isOpen) {
        setOpen(menuNextState(isOpen, "escape"));
        toggle.focus();
      }
    });
    document.addEventListener("click", event => {
      if (isOpen && !event.target.closest("#menu-panel")
          && !event.target.closest("#menu-toggle")) {
        setOpen(menuNextState(isOpen, "outside"));
      }
    });
  }

  function initLocalCurrency() {
    const ratesEl = document.querySelector("#rates-data");
    if (!ratesEl) return;

    let data;
    try {
      data = JSON.parse(ratesEl.textContent);
    } catch (_) {
      return;
    }
    if (!data || !data.rates || typeof data.rates !== "object") return;

    const currency = detectVisitorCurrency();
    if (!currency || currency === "USD") return;

    const rate = Number(data.rates[currency]);
    if (!Number.isFinite(rate) || rate <= 0) return;

    // El slider de horas reutiliza este tipo de cambio para recalcular
    // los equivalentes locales cuando cambian las horas o los filtros.
    document.documentElement.dataset.fxRate = String(rate);
    document.documentElement.dataset.fxCurrency = currency;

    const locale = navigator.language || FALLBACK_LOCALE;
    let convertedCount = 0;

    // 1. Tarjetas de rol: tarifa por hora y potencial mensual.
    for (const card of document.querySelectorAll(".role-card:not([data-pay-status])")) {
      if (card.dataset.fxApplied === "true") continue;
      const payTop = Number(card.dataset.payTop);
      if (card.dataset.payTop && Number.isFinite(payTop) && payTop > 0) {
        const payEl = card.querySelector(".role-pay--known");
        if (payEl && !(currency === "MXN" && /\bMXN\b/.test(payEl.textContent))) {
          const localHourly = payTop * rate;
          const decimals = localHourly >= 100 ? 0 : 2;
          const span = document.createElement("span");
          span.className = "role-pay-local";
          span.textContent = "(≈ " + formatLocalAmount(localHourly, currency, locale, decimals) + T.fxPerHour;
          payEl.append(span);
          convertedCount++;
        }
      }

      const monthlyUsd = Number(card.dataset.monthlyUsd);
      if (card.dataset.monthlyUsd && Number.isFinite(monthlyUsd) && monthlyUsd > 0) {
        const monthlyEl = card.querySelector(".role-monthly");
        if (monthlyEl) {
          const localMonthly = monthlyUsd * rate;
          const span = document.createElement("span");
          span.className = "role-monthly-local";
          span.textContent = "(≈ " + formatLocalAmount(localMonthly, currency, locale, 0) + T.fxPerMonthApprox;
          monthlyEl.append(span);
          convertedCount++;
        }
      }
      card.dataset.fxApplied = "true";
    }

    // 2. Rangos de plataforma (tarjetas y página de detalle).
    for (const el of document.querySelectorAll(".platform-pay, .platform-detail-pay, .platform-group-meta")) {
      if (el.dataset.fxApplied === "true") continue;
      if (currency === "MXN" && /\bMXN\b/.test(el.textContent)) {
        el.dataset.fxApplied = "true";
        continue;
      }
      const topUsd = parsePlatformHourlyTop(el.textContent);
      if (topUsd !== null) {
        const localHourly = topUsd * rate;
        const decimals = localHourly >= 100 ? 0 : 2;
        const span = document.createElement("span");
        span.className = "platform-pay-local";
        span.textContent = T.fxUpTo + formatLocalAmount(localHourly, currency, locale, decimals) + T.fxPerHour;
        el.append(span);
        convertedCount++;
      }
      el.dataset.fxApplied = "true";
    }

    // 3. Nota única con fecha y fuente del tipo de cambio.
    if (convertedCount > 0 && !document.querySelector(".fx-note")) {
      const rateFormatted = new Intl.NumberFormat(locale, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      }).format(rate);
      const note = document.createElement("p");
      note.className = "updated-note fx-note";
      note.textContent = T.fxNote(formatShortDate(data.date), rateFormatted, currency, data.source || T.fxSourceFallback);
      const footerInner = document.querySelector(".site-footer .footer-inner");
      if (footerInner) {
        footerInner.append(note);
      }
    }
  }

  function matchesArea(role, area) {
    const type = fold(role.type);
    if (area === "espanol") {
      return type.includes("espanol") || type.includes("spanish") ||
        (/evalua|rater/i.test(type + " " + fold(role.description)) &&
         /\b(espanol|spanish)\b/.test(fold(role.description)));
    }
    if (area === "finanzas") return type === "finanzas / contabilidad" || type === "finance / accounting";
    if (area === "datos") return /evalua|rubrica|datos|evaluat|rubric|data/.test(type);
    return true;
  }

  // Los dos documentos ejecutan la misma consulta sobre los mismos roles.
  function matchesRole(role, params) {
    for (const [key, field] of Object.entries(filterFields)) {
      const values = params.getAll(key);
      if (values.length && !values.includes(role[field])) return false;
    }
    const language = params.get("idioma");
    if (language && !role.language?.split(" ").includes(language)) return false;
    if (!meetsMinPay(role.payFloor, Number(params.get("piso")))) return false;
    const minimum = Number(params.get("minimo"));
    if (!meetsMinPay(role.payTop, minimum)) return false;
    return matchesArea(role, params.get("area")) &&
      fold(role.search).includes(fold(params.get("q")).trim());
  }

  function initCatalog(form) {
    const list = document.querySelector("#roles-list");
    if (!form || !list) {
      return;
    }
    const cards = Array.from(list.querySelectorAll(".role-card"));
    const groups = list.querySelectorAll("[data-platform-group]");
    const search = form.querySelector("#filter-search");
    const counter = document.querySelector("#roles-counter");
    const minPayNote = document.querySelector("#minpay-note");
    const noexpNote = document.querySelector("#noexp-note");
    const empty = document.querySelector("#roles-empty");
    const profile = form.querySelector("#profile-filters");
    const profileChips = form.querySelector("#profile-chips");
    const controls = Array.from(form.querySelectorAll("[data-filter]"));
    const selects = Array.from(form.querySelectorAll("[data-catalog-select]"));
    const moreFilters = form.querySelector("#catalog-more-filters");
    const primaryKeys = selects.map(select => select.name);
    const sortSelect = form.querySelector("#sort-roles");
    const sortedList = document.querySelector("#roles-sorted");
    const filtersToggle = document.querySelector("#filters-toggle");
    const filtersCount = document.querySelector("#filters-count");
    let filtersInitDone = false;

    function countActiveFilters() {
      let count = 0;
      for (const key of Object.keys(filterFields)) count += params.getAll(key).length;
      for (const key of ["idioma", "piso", "area"]) if (params.get(key)) count++;
      if (params.get("minimo")) count++;
      if (params.get("q")) count++;
      return count;
    }

    function updateFilterCount() {
      if (!filtersCount) return;
      const count = countActiveFilters();
      filtersCount.textContent = String(count);
      filtersCount.hidden = count === 0;
    }

    function setFiltersCollapsed(collapsed) {
      moreFilters.hidden = collapsed;
      if (filtersToggle) filtersToggle.setAttribute("aria-expanded", String(!collapsed));
    }
    const SORTS = ["", "paga", "recientes", "faciles"];
    const difficultyRank = {sencilla: 0, media: 1, alta: 2};
    const variants = [...list.querySelectorAll(".catalog-variants")];
    const variantCards = new Map(variants.map(group => [group, [...group.querySelectorAll(".role-card")]]));
    const units = [...list.querySelectorAll(".ledger > .role-card, .ledger > .catalog-variants")];
    const homeParent = new Map(units.map(unit => [unit, unit.parentNode]));

    function compareCards(a, b, sort) {
      if (sort === "paga") {
        const pa = Number(a.dataset.payTop) || -1;
        const pb = Number(b.dataset.payTop) || -1;
        return pb - pa || b.dataset.firstSeen.localeCompare(a.dataset.firstSeen);
      }
      if (sort === "recientes") {
        return b.dataset.firstSeen.localeCompare(a.dataset.firstSeen);
      }
      if (sort === "faciles") {
        const da = difficultyRank[a.dataset.difficulty] ?? 9;
        const db = difficultyRank[b.dataset.difficulty] ?? 9;
        return da - db || (Number(b.dataset.payTop) || -1) - (Number(a.dataset.payTop) || -1);
      }
      return 0;
    }

    function readParams() {
      const params = new URLSearchParams(location.search);
      for (const group of controls) {
        const key = group.dataset.filter;
        const available = new Set(Array.from(group.querySelectorAll("button"), b => b.value));
        const selected = [...new Set(params.getAll(key).filter(v => v && available.has(v)))];
        params.delete(key);
        selected.forEach(value => params.append(key, value));
      }
      for (const select of selects) {
        if (![...select.options].some(option => option.value && option.value === params.get(select.name))) {
          params.delete(select.name);
        }
      }
      if (!Object.hasOwn(areaLabels, params.get("area"))) params.delete("area");
      if (!MINPAY_OPTIONS.includes(params.get("minimo"))) params.delete("minimo");
      if (!SORTS.includes(params.get("orden") || "")) params.delete("orden");
      return params;
    }

    let params = readParams();

    function render() {
      let count = 0;
      for (const card of cards) {
        card.hidden = !matchesRole(card.dataset, params);
        if (!card.hidden) count++;
      }
      const matchingUnits = [];
      for (const unit of units) {
        const members = variantCards.get(unit);
        const visible = members ? members.filter(card => !card.hidden) : [unit].filter(card => !card.hidden);
        unit.hidden = !visible.length;
        if (!visible.length) continue;
        matchingUnits.push({ unit, visible });
        if (members) {
          unit.querySelector("[data-variant-count]").textContent = String(visible.length);
          unit.querySelector("[data-variant-label]").textContent = T.variants(visible.length);
          unit.querySelector("[data-variant-eligibility]").textContent = [...new Set(visible.map(card => card.dataset.eligibility))].join(" · ");
          const languages = [...new Set(visible.map(card => card.dataset.languageLabel))].join(", ");
          unit.querySelector("[data-variant-language]").textContent = T.variantLanguage + ": " + languages;
        }
      }
      counter.textContent = T.rolesCounter(count, cards.length);
      // Nota honesta del filtro de paga mínima: con el filtro activo
      // los roles sin paga publicada no aparecen; la nota lo dice.
      if (minPayNote) {
        const min = params.get("minimo");
        const floor = params.get("piso");
        minPayNote.hidden = !min && !floor;
        minPayNote.textContent = [floor ? T.floorNote : "", min ? T.minPayNote(min) : ""].filter(Boolean).join(" ");
      }
      // Nota honesta del filtro sin experiencia: con el filtro activo
      // solo aparecen los roles documentados como que no piden título
      // ni experiencia previa; la nota enlaza la guía.
      if (noexpNote) {
        const noexp = params.get("sin_experiencia") === "true";
        noexpNote.hidden = !noexp;
        if (noexp) noexpNote.innerHTML = T.noexpNote();
      }
      empty.hidden = count > 0;
      updateFilterCount();
      const sort = params.get("orden") || "";
      if (sortSelect) sortSelect.value = sort;
      if (sort && sortedList) {
        const ranked = matchingUnits.map(({ unit, visible }) => ({
          unit, first: visible.sort((a, b) => compareCards(a, b, sort))[0]
        }));
        ranked.sort((a, b) => compareCards(a.first, b.first, sort));
        sortedList.replaceChildren(...ranked.map(({ unit }) => unit));
      } else if (list.hidden) {
        for (const unit of units) homeParent.get(unit).appendChild(unit);
      }
      list.hidden = Boolean(sort);
      if (sortedList) sortedList.hidden = !sort;
      for (const group of groups) group.hidden = !group.querySelector(".role-card:not([hidden])");
      for (const select of selects) select.value = params.get(select.name) || "";
      for (const group of controls) {
        const selected = params.getAll(group.dataset.filter);
        for (const button of group.querySelectorAll("button")) {
          const pressed = button.value ? selected.includes(button.value) : selected.length === 0;
          button.setAttribute("aria-pressed", String(pressed));
          // La clase visual va en consonancia con aria-pressed (mismo
          // patrón que el slider de horas): sin esto, tras "Limpiar
          // filtros" los chips antes seleccionados conservaban el fondo
          // de activo aunque ya no estaban aplicados.
          button.classList.toggle("chip--active", pressed);
        }
      }
      // Conservar el foco de teclado cuando se edita otra preferencia.
      const focusedKey = document.activeElement?.dataset.remove;
      profileChips.replaceChildren();
      for (const key of ["area", "minimo"]) {
        const value = params.get(key);
        if (!value) continue;
        const label = key === "area" ? areaLabels[value] : T.fromPay(value);
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "chip chip--active";
        chip.dataset.remove = key;
        chip.textContent = label + " ×";
        chip.setAttribute("aria-label", T.removeFilter(label));
        profileChips.append(chip);
      }
      profile.hidden = !profileChips.childElementCount;
      if (focusedKey) (profileChips.firstElementChild || search).focus();
      document.dispatchEvent(new CustomEvent("ledger-filters-changed"));
    }

    function update() {
      const url = new URL(location.href);
      url.search = params.toString();
      history.replaceState(history.state, "", url);
      render();
    }

    function resetFilters() {
      for (const key of [...Object.keys(filterFields), ...primaryKeys, "area", "minimo", "orden", "q"]) {
        params.delete(key);
      }
      search.value = "";
      update();
    }

    empty.querySelector("#filter-reset-empty").addEventListener("click", () => {
      resetFilters();
      selects[0].focus();
    });
    form.addEventListener("submit", event => event.preventDefault());
    form.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button || button === filtersToggle) return;
      if (button.id === "filter-reset") {
        resetFilters();
        return;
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
    for (const select of selects) {
      select.addEventListener("change", () => {
        if (select.value) params.set(select.name, select.value);
        else params.delete(select.name);
        update();
      });
    }
    search.addEventListener("input", () => {
      if (search.value.trim()) params.set("q", search.value);
      else params.delete("q");
      update();
    });
    if (sortSelect) {
      sortSelect.addEventListener("change", () => {
        if (sortSelect.value) params.set("orden", sortSelect.value);
        else params.delete("orden");
        update();
      });
    }
    function restore() {
      params = readParams();
      search.value = params.get("q") || "";
      render();
    }
    window.addEventListener("pageshow", restore);
    window.addEventListener("popstate", restore);
    restore();
    // Estado inicial del panel: colapsado en móvil (<768 px) salvo que
    // ya haya filtros activos en la URL (entonces se muestra para que
    // se vean); abierto en escritorio. Solo se fija una vez: después
    // manda el botón, no cada restore/popstate.
    if (filtersToggle && !filtersInitDone) {
      filtersInitDone = true;
      const isMobile = window.matchMedia("(max-width: 767px)").matches;
      const filtersRequested = location.hash === "#filters-toggle";
      setFiltersCollapsed(isMobile && !filtersRequested && countActiveFilters() === 0 && !params.get("orden"));
      if (filtersRequested && search) {
        const focusSearch = () => requestAnimationFrame(() => search.focus({ preventScroll: true }));
        if (document.readyState === "complete") focusSearch();
        else window.addEventListener("load", focusSearch, { once: true });
      }
      filtersToggle.addEventListener("click", () => {
        setFiltersCollapsed(!moreFilters.hidden);
      });
    }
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
        count.textContent = remaining === 1 ? T.recommendOneLeft : T.recommendTwoLeft;
        return;
      }
      const params = new URLSearchParams();
      if (experiencia !== "experta") params.append("dificultad", "sencilla");
      if (experiencia === "intermedia") params.append("dificultad", "media");
      if (area !== "todo") params.set("area", area);
      if (minimo !== "0") params.set("minimo", minimo);
      const matches = roles.filter(role => matchesRole(role, params));
      count.textContent = T.recommendCount(matches.length);
      if (matches.length === 0) {
        note.textContent = T.recommendEmpty;
      } else {
        const advanced = matches.some(role => role.difficulty !== "sencilla");
        note.textContent = advanced ? T.recommendAdvanced : T.recommendEasy;
      }
      link.href = params.size ? T.jobsBase + "?" + params : T.jobsBase;
      link.hidden = false;
    });
    panel.hidden = false;
  }



  // Mapa de Compatibilidad de Perfil (auditoría Gemini Top 8, 3 dic 2026):
  // 3 preguntas -> ordena los roles abiertos por puntos transparentes.
  // +30 si el tipo del rol es el área elegida; +20 si el visitante no
  // tiene experiencia y el rol trae sin_experiencia. La dificultad es un
  // filtro duro. La ausencia del flag sin_experiencia NO significa que el
  // rol exija experiencia: solo no está documentado (la tarjeta lo dice).
  const COMPAT_DIFF_RANK = { sencilla: 0, media: 1, alta: 2 };
  const COMPAT_AREA_POINTS = 30;
  const COMPAT_NOEXP_POINTS = 20;
  function compatScore(role, answers) {
    if (COMPAT_DIFF_RANK[role.difficulty] > COMPAT_DIFF_RANK[answers.dificultadMax]) return null;
    let score = 0;
    if (answers.area && answers.area !== "cualquiera" && role.type === answers.area) score += COMPAT_AREA_POINTS;
    if (answers.experiencia === "sin" && role.sinExperiencia === "true") score += COMPAT_NOEXP_POINTS;
    return score;
  }
  function compatLabelFor(score) {
    if (score >= 50) return "alta";
    if (score >= 20) return "media";
    return "baja";
  }
  function initCompat(panel) {
    const results = document.querySelector("#compat-results");
    const status = document.querySelector("#compat-status");
    const hiddenNote = document.querySelector("#compat-hidden-note");
    const empty = document.querySelector("#compat-empty");
    if (!results) return;
    const items = Array.from(results.querySelectorAll(".compat-item"));
    const answers = { experiencia: "", area: "", dificultadMax: "alta" };
    function labelsActive() {
      return answers.experiencia !== "" || answers.area !== "";
    }
    function render() {
      const active = labelsActive();
      let shown = 0;
      let hidden = 0;
      const scored = items.map(item => {
        const role = {
          type: item.dataset.type,
          difficulty: item.dataset.difficulty,
          sinExperiencia: item.dataset.sinExperiencia,
          payTop: item.dataset.payTop === "" ? null : Number(item.dataset.payTop),
          title: item.dataset.title
        };
        return { item, role, score: compatScore(role, answers) };
      });
      scored.sort((a, b) => {
        if (a.score === null && b.score === null) return 0;
        if (a.score === null) return 1;
        if (b.score === null) return -1;
        if (b.score !== a.score) return b.score - a.score;
        const payA = a.role.payTop === null ? -1 : a.role.payTop;
        const payB = b.role.payTop === null ? -1 : b.role.payTop;
        if (payB !== payA) return payB - payA;
        return a.role.title.localeCompare(b.role.title);
      });
      for (const entry of scored) {
        const label = entry.item.querySelector(".compat-label");
        const reasons = entry.item.querySelector(".compat-reasons");
        if (entry.score === null) {
          entry.item.hidden = true;
          hidden++;
          continue;
        }
        entry.item.hidden = false;
        shown++;
        results.appendChild(entry.item);
        if (!active) {
          if (label) label.hidden = true;
          if (reasons) reasons.hidden = true;
          continue;
        }
        const level = compatLabelFor(entry.score);
        if (label) {
          label.textContent = T.compatLabels[level];
          label.className = "compat-label compat-label--" + level;
          label.hidden = false;
        }
        if (reasons) {
          let anyVisible = false;
          for (const li of reasons.querySelectorAll("[data-reason]")) {
            const key = li.dataset.reason;
            let show = false;
            if (key === "area") show = answers.area !== "" && entry.role.type === answers.area;
            else if (key === "noexp") show = answers.experiencia === "sin" && entry.role.sinExperiencia === "true";
            else if (key === "noexp-unknown") show = answers.experiencia === "sin" && entry.role.sinExperiencia !== "true";
            else if (key === "none") show = entry.score === 0;
            li.hidden = !show;
            if (show) anyVisible = true;
          }
          reasons.hidden = !anyVisible;
        }
      }
      if (status) {
        status.textContent = active
          ? T.compatStatusRanked(shown, items.length)
          : T.compatStatusDefault;
      }
      if (hiddenNote) {
        hiddenNote.hidden = hidden === 0;
        if (hidden > 0) hiddenNote.textContent = T.compatHidden(hidden);
      }
      if (empty) empty.hidden = shown > 0;
    }
    panel.addEventListener("click", event => {
      const button = event.target.closest("[data-question] button");
      if (!button) return;
      const group = button.closest("[data-question]");
      const key = group.dataset.question === "dificultad" ? "dificultadMax" : group.dataset.question;
      answers[key] = button.value;
      for (const option of group.querySelectorAll("button")) {
        option.setAttribute("aria-pressed", String(option === button));
        option.classList.toggle("chip--active", option === button);
      }
      render();
    });
    render();
  }

  // Simulador de pruebas/entrevistas (auditoría Gemini Top 9, 3 dic 2026):
  // (A) puntuar 2 respuestas con una rúbrica de 3 criterios; la
  // retroalimentación se pre-renderiza en el HTML y el JS solo la revela.
  // (B) auto-revisión del golden response: el JS solo cuenta los puntos
  // marcados, no califica nada. Espejo en Python (build.py).
  const SIMULADOR_RUBRICA_ESPERADA = {
    "respuesta-buena": { fidelidad: true, cobertura: true, brevedad: true },
    "respuesta-mala": { fidelidad: false, cobertura: false, brevedad: true }
  };
  function simuladorContarPalabras(texto) {
    return String(texto || "").split(/\s+/).filter(Boolean).length;
  }
  function simuladorEvaluarRubrica(respuestaId, elecciones) {
    const esperado = SIMULADOR_RUBRICA_ESPERADA[respuestaId] || {};
    const resultado = {};
    for (const criterio of Object.keys(esperado)) {
      resultado[criterio] = elecciones[criterio] === esperado[criterio];
    }
    return resultado;
  }
  function initSimulador() {
    const rubrica = document.querySelector("#simulador-rubrica");
    if (rubrica) {
      rubrica.addEventListener("click", event => {
        const button = event.target.closest(".sim-criterio button");
        if (!button) return;
        const grupo = button.closest(".sim-criterio");
        const respuestaId = grupo.dataset.respuesta;
        const criterio = grupo.dataset.criterio;
        const elegido = button.dataset.valor === "si";
        for (const option of grupo.querySelectorAll("button")) {
          option.setAttribute("aria-pressed", String(option === button));
          option.classList.toggle("chip--active", option === button);
        }
        const acierto = simuladorEvaluarRubrica(respuestaId, { [criterio]: elegido })[criterio];
        const resultado = grupo.querySelector(".sim-resultado");
        if (resultado) {
          resultado.textContent = acierto ? T.simuladorCorrecto : T.simuladorIncorrecto;
          resultado.className = "sim-resultado sim-resultado--" + (acierto ? "ok" : "no");
          resultado.hidden = false;
        }
        const feedback = grupo.querySelector(".sim-feedback");
        if (feedback) feedback.hidden = false;
      });
    }
    const golden = document.querySelector("#simulador-golden");
    if (golden) {
      const estado = golden.querySelector("#simulador-golden-estado");
      const checks = Array.from(golden.querySelectorAll(".sim-check"));
      if (estado && checks.length) {
        golden.addEventListener("change", () => {
          const marcados = checks.filter(c => c.checked).length;
          estado.textContent = marcados === 0
            ? T.simuladorGoldenInicial
            : T.simuladorGoldenConteo(marcados);
        });
      }
    }
  }

  // v4 "La Nómina": el slider de horas recalcula el mensual de cada rol
  // (USD y equivalente local) y el TOTAL ESTIMADO de los roles visibles.
  function initHoursSlider() {
    const control = document.querySelector("#hours-control");
    const totalEl = document.querySelector("#ledger-total");
    if (!control) return;
    const buttons = Array.from(control.querySelectorAll("[data-hours]"));
    if (!buttons.length) return;
    let hours = 25;

    function formatUsdMonthly(amount) {
      return "$" + Math.round(amount).toLocaleString("en-US") + T.usdPerMonth;
    }

    function localMonthly(usd) {
      const rate = Number(document.documentElement.dataset.fxRate || "");
      const currency = document.documentElement.dataset.fxCurrency || "";
      if (!Number.isFinite(rate) || rate <= 0 || !currency || currency === "USD") return "";
      const locale = navigator.language || FALLBACK_LOCALE;
      return " (≈ " + formatLocalAmount(Math.round(usd * rate), currency, locale, 0) + T.localPerMonth;
    }

    function applyHours(next, userPicked) {
      hours = next;
      for (const button of buttons) {
        const active = Number(button.dataset.hours) === hours;
        button.setAttribute("aria-pressed", String(active));
        button.classList.toggle("chip--active", active);
      }
      // Al elegir horas, el mensual ya no es una proyección a 25 h/semana
      // asumidas: se oculta la marca "estimado" de las tarjetas (P0-5).
      if (userPicked) {
        for (const el of document.querySelectorAll(".monthly-estimate")) el.hidden = true;
      }
      let total = 0;
      for (const card of document.querySelectorAll(".role-card")) {
        const payTop = Number(card.dataset.payTop);
        if (!card.dataset.payTop || !Number.isFinite(payTop) || payTop <= 0) continue;
        const monthly = Math.round(payTop * hours * 4.33);
        card.dataset.monthlyUsd = String(monthly);
        const valueEl = card.querySelector(".monthly-value");
        if (valueEl) valueEl.textContent = formatUsdMonthly(monthly);
        const hoursEl = card.querySelector(".monthly-hours");
        if (hoursEl) hoursEl.textContent = String(hours);
        const localEl = card.querySelector(".role-monthly-local");
        if (localEl) localEl.textContent = localMonthly(monthly);
        if (!card.hidden) total += monthly;
      }
      if (totalEl) {
        const totalValue = totalEl.querySelector(".ledger-total-value");
        if (totalValue) totalValue.textContent = formatUsdMonthly(total);
        const totalLocal = totalEl.querySelector(".ledger-total-local");
        if (totalLocal) totalLocal.textContent = localMonthly(total);
        const totalHours = totalEl.querySelector(".ledger-total-hours");
        if (totalHours) totalHours.textContent = String(hours);
      }
    }

    control.addEventListener("click", event => {
      const button = event.target.closest("[data-hours]");
      if (!button) return;
      applyHours(Number(button.dataset.hours), true);
    });
    document.addEventListener("ledger-filters-changed", () => applyHours(hours));
    applyHours(hours);
  }

  function initSavedJobs() {
    const dialog = document.getElementById("en-mesa");
    if (!dialog) return;

    const roles = JSON.parse(document.getElementById("en-saved-roles").textContent);
    const list = document.getElementById("en-mesa-list");
    const filter = document.getElementById("en-mesa-filter");
    const filterLabel = document.getElementById("en-mesa-filter-label");
    const count = document.getElementById("en-mesa-count");
    const badge = document.getElementById("mesa-count-bot");
    const closeButton = dialog.querySelector("button[autofocus]");
    const itemTemplate = document.getElementById("en-mesa-item");
    const saveButtons = document.querySelectorAll("[data-en-save]");
    const mesaKey = "trabajaia:mesa";
    const trackingKey = "trabajaia:postulaciones";
    let opener;
    let localMesa = {};
    let localTracking = {};

    function read(key, fallback) {
      try {
        const value = JSON.parse(localStorage.getItem(key) || "{}");
        return value && typeof value === "object" && !Array.isArray(value) ? value : {};
      } catch {
        return fallback;
      }
    }

    function load() {
      localMesa = read(mesaKey, localMesa);
      localTracking = read(trackingKey, localTracking);
      for (const [id, updated] of Object.entries(localTracking)) {
        if (!localMesa[id]) localMesa[id] = { status: "Postulado", updated, notes: "" };
      }
    }

    function save() {
      try {
        localStorage.setItem(mesaKey, JSON.stringify(localMesa));
        localStorage.setItem(trackingKey, JSON.stringify(localTracking));
        document.dispatchEvent(new Event("trabajaia:mesa-tracking-updated"));
      } catch {
        // The current page still works when browser storage is unavailable.
      }
    }

    function render() {
      const ids = Object.keys(localMesa).filter(id => Object.hasOwn(roles, id));
      const visible = ids.filter(id => !filter.value || localMesa[id].status === filter.value);
      badge.textContent = String(ids.length);
      filter.hidden = filterLabel.hidden = ids.length === 0;
      count.textContent = ids.length === 0 ? "No active saved jobs."
        : visible.length === 0 ? "No jobs with this status."
        : `${visible.length} of ${ids.length} saved jobs`;
      for (const button of saveButtons) {
        const saved = Boolean(localMesa[button.dataset.enSave]);
        button.textContent = saved ? "Saved" : "Save";
        button.setAttribute("aria-pressed", String(saved));
      }
      if (!dialog.open) return;
      list.replaceChildren(...visible.map(id => {
        const role = roles[id];
        const item = itemTemplate.content.firstElementChild.cloneNode(true);
        const link = item.querySelector("[data-role-link]");
        link.href = "/en/jobs/" + id + "/";
        link.textContent = role.title + " · " + role.platform;
        item.querySelector("[data-terms]").textContent = [
          role.location, role.pay || "Pay not published", role.schedule,
        ].filter(Boolean).join(" · ");
        const status = item.querySelector("[data-status]");
        status.value = localMesa[id].status;
        status.addEventListener("change", () => {
          load();
          if (!localMesa[id]) return;
          const updated = new Date().toISOString();
          localMesa[id].status = status.value;
          localMesa[id].updated = updated;
          if (status.value === "Postulado") localTracking[id] = updated.slice(0, 10);
          else delete localTracking[id];
          save();
          render();
          filter.focus();
        });
        const notes = item.querySelector("[data-notes]");
        notes.value = localMesa[id].notes || "";
        notes.addEventListener("input", () => {
          load();
          if (!localMesa[id]) return;
          localMesa[id].notes = notes.value;
          save();
        });
        item.querySelector("[data-remove]").addEventListener("click", () => {
          load();
          delete localMesa[id];
          delete localTracking[id];
          save();
          render();
          (list.querySelector("a") || closeButton).focus();
        });
        return item;
      }));
    }

    document.querySelectorAll('[aria-controls="en-mesa"]').forEach(button => {
      button.addEventListener("click", () => {
        opener = button;
        load();
        dialog.showModal();
        render();
      });
    });
    dialog.addEventListener("close", () => opener?.focus());
    filter.addEventListener("change", render);
    for (const button of saveButtons) {
      button.addEventListener("click", () => {
        load();
        const id = button.dataset.enSave;
        if (localMesa[id]) {
          delete localMesa[id];
          delete localTracking[id];
        } else {
          localMesa[id] = { status: "Guardada", updated: new Date().toISOString(), notes: "" };
        }
        save();
        render();
      });
    }
    window.addEventListener("storage", event => {
      if (event.key !== mesaKey && event.key !== trackingKey) return;
      load();
      render();
    });
    document.addEventListener("trabajaia:tracking-updated", () => {
      load();
      render();
    });
    load();
    render();
  }

  // Seguimiento de postulaciones en localStorage, sin cuentas (P1-2).
  function initTracking() {
    const STORAGE_KEY = "trabajaia:postulaciones";
    const buttons = Array.from(document.querySelectorAll("[data-track-role]"));
    const panel = document.querySelector("#mis-postulaciones");
    const panelList = document.querySelector("#mis-postulaciones-list");
    const panelCount = document.querySelector("#mis-postulaciones-count");
    if (!buttons.length && !panel) return;

    function load() {
      try {
        const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
        if (raw && typeof raw === "object" && !Array.isArray(raw)) return raw;
      } catch {
        // Datos corruptos: se reinicia el seguimiento.
      }
      return {};
    }

    function save(tracked) {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(tracked));
      } catch {
        // Almacenamiento no disponible (modo privado): el botón no persiste.
      }
    }

    let tracked = load();

    function render() {
      for (const button of buttons) {
        const id = button.dataset.trackRole;
        const on = Object.hasOwn(tracked, id);
        button.setAttribute("aria-pressed", String(on));
        button.textContent = on ? button.dataset.labelOn : button.dataset.labelOff;
      }
      // Pase de segunda postulación: visible solo con la marca puesta,
      // primera candidata a la que aún no se haya postulado.
      const planb = document.querySelector("[data-planb]");
      if (planb) {
        const on = Object.hasOwn(tracked, planb.dataset.planb);
        let shown = false;
        planb.querySelectorAll("[data-planb-row]").forEach(row => {
          const show = on && !shown && !Object.hasOwn(tracked, row.dataset.planbRow);
          row.hidden = !show;
          if (show) shown = true;
        });
        planb.hidden = !shown;
      }
      if (!panel) return;
      const ids = Object.keys(tracked).sort((a, b) => tracked[b].localeCompare(tracked[a]));
      panel.hidden = ids.length === 0;
      if (panelCount) {
        panelCount.textContent = ids.length === 1
          ? T.trackingOne
          : T.trackingMany(ids.length);
      }
      if (panelList) {
        panelList.replaceChildren();
        for (const id of ids) {
          const card = document.querySelector("#rol-" + CSS.escape(id));
          const title = card?.querySelector(".card-title a")?.textContent?.trim() || id;
          const platform = card?.querySelector(".card-platform")?.textContent?.trim() || "";
          const item = document.createElement("li");
          const link = document.createElement("a");
          link.href = T.jobsBase + id + "/";
          link.textContent = title + (platform ? " — " + platform : "");
          item.append(link, " · " + formatShortDate(tracked[id]) + " ");
          const remove = document.createElement("button");
          remove.type = "button";
          remove.className = "track-btn";
          remove.dataset.trackRole = id;
          remove.textContent = T.trackingRemove;
          item.append(remove);
          panelList.append(item);
        }
      }
    }

    document.addEventListener("click", event => {
      const button = event.target.closest("[data-track-role]");
      if (!button) return;
      const id = button.dataset.trackRole;
      if (Object.hasOwn(tracked, id)) delete tracked[id];
      else tracked[id] = new Date().toISOString().slice(0, 10);
      save(tracked);
      render();
      document.dispatchEvent(new Event("trabajaia:tracking-updated"));
    });

    document.addEventListener("trabajaia:mesa-tracking-updated", () => {
      tracked = load();
      render();
    });
    render();
  }

  function initCalculator() {
    const panel = document.querySelector("#calculator");
    if (!panel) return;

    let rates = null;
    const ratesEl = document.querySelector("#rates-data");
    if (ratesEl) {
      try {
        const data = JSON.parse(ratesEl.textContent);
        rates = data && data.rates ? data.rates : null;
      } catch (_) {
        // Sin tasas no hay equivalente local, pero la calculadora en USD sigue.
      }
    }

    const payInput = panel.querySelector("#calc-pay");
    const hoursInput = panel.querySelector("#calc-hours");
    const currencySelect = panel.querySelector("#calc-currency");
    const payValue = panel.querySelector("#calc-pay-value");
    const hoursValue = panel.querySelector("#calc-hours-value");
    const monthlyUsd = panel.querySelector("#calc-monthly-usd");
    const monthlyLocal = panel.querySelector("#calc-monthly-local");
    const rolesLink = panel.querySelector("#calc-roles-link");
    const netMethod = panel.querySelector("#net-method");
    const netFrequency = panel.querySelector("#net-frequency");
    const netLines = panel.querySelector("#net-lines");
    const netLocal = panel.querySelector("#net-local");
    const netUnavailable = panel.querySelector("#net-unavailable");

    // La moneda local se autodetecta como en el resto del sitio
    // (zona horaria + idioma); si no está en rates.json, queda USD.
    const currency = detectVisitorCurrency();
    if (currencySelect && currency && currency !== "USD") {
      const option = currencySelect.querySelector('option[value="' + currency + '"]');
      if (option) currencySelect.value = currency;
    }

    function formatUsd(amount) {
      return "$" + new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(amount) + " USD";
    }

    // Neto con las comisiones documentadas en la guía de pagos (mismas
    // constantes que build.py: PAYPAL_RECEIVE_RATE y compañía). Sin medio
    // documentado no hay neto: se dice así, no se inventa.
    const NET = { receive: 0.0445, fixed: 0.30, fx: 0.035, iva: 0.16, wiseMin: 0.004, wiseMax: 0.01 };
    const NET_PAYMENTS = { weekly: 4.33, biweekly: 2, monthly: 1 };
    const fmtNum = n => new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Math.round(n));
    const fmtUsd = n => "$" + fmtNum(n) + " USD";

    function updateNet(monthly) {
      if (!netLines) return;
      const method = netMethod ? netMethod.value : "paypal";
      const freq = netFrequency ? netFrequency.value : "weekly";
      const code = currencySelect ? currencySelect.value : "USD";
      if (method === "other") {
        netLines.hidden = true;
        if (netLocal) netLocal.textContent = "";
        if (netUnavailable) netUnavailable.hidden = false;
        return;
      }
      if (netUnavailable) netUnavailable.hidden = true;
      netLines.hidden = false;
      let rows = "";
      let netValue = null;
      let netRange = null;
      if (method === "stripe") {
        rows += "<div><dt>" + T.netGross + "</dt><dd>" + fmtUsd(monthly) + "</dd></div>";
        rows += "<div><dt>" + T.netNoFee + "</dt><dd>" + fmtUsd(0) + "</dd></div>";
        netValue = monthly;
      } else if (method === "wise") {
        const netMin = monthly * (1 - NET.wiseMax);
        const netMax = monthly * (1 - NET.wiseMin);
        rows += "<div><dt>" + T.netGross + "</dt><dd>" + fmtUsd(monthly) + "</dd></div>";
        rows += "<div><dt>" + T.netWise + "</dt><dd>−$" + fmtNum(monthly - netMax) + "–$" + fmtNum(monthly - netMin) + " USD</dd></div>";
        netRange = [netMin, netMax];
      } else {
        const receive = monthly * NET.receive * (1 + NET.iva);
        const payments = NET_PAYMENTS[freq];
        const fixed = payments ? NET.fixed * (1 + NET.iva) * payments : 0;
        const afterReceive = monthly - receive - fixed;
        const fx = afterReceive * NET.fx * (1 + NET.iva);
        netValue = afterReceive - fx;
        rows += "<div><dt>" + T.netGross + "</dt><dd>" + fmtUsd(monthly) + "</dd></div>";
        rows += "<div><dt>" + T.netReceive + "</dt><dd>−" + fmtUsd(receive) + "</dd></div>";
        if (payments) {
          rows += "<div><dt>" + T.netFixed + "</dt><dd>−" + fmtUsd(fixed) + "</dd></div>";
        } else {
          rows += "<div><dt>" + T.netFixedNote + "</dt><dd>—</dd></div>";
        }
        rows += "<div><dt>" + T.netFx + "</dt><dd>−" + fmtUsd(fx) + "</dd></div>";
      }
      const netText = netRange
        ? "$" + fmtNum(netRange[0]) + "–$" + fmtNum(netRange[1]) + " USD"
        : fmtUsd(netValue);
      rows += '<div class="net-total"><dt>' + T.netTotal + "</dt><dd><strong>" + netText + "</strong></dd></div>";
      netLines.innerHTML = rows;
      if (netLocal) {
        let localText = "";
        if (rates && code && code !== "USD") {
          const rate = Number(rates[code]);
          if (Number.isFinite(rate) && rate > 0) {
            const locale = navigator.language || FALLBACK_LOCALE;
            if (netRange) {
              localText = "(≈ " + formatLocalAmount(netRange[0] * rate, code, locale, 0) + "–" + formatLocalAmount(netRange[1] * rate, code, locale, 0) + T.localPerMonth;
            } else {
              localText = "(≈ " + formatLocalAmount(netValue * rate, code, locale, 0) + T.localPerMonth;
            }
          }
        }
        netLocal.textContent = localText;
      }
    }

    function update() {
      const pay = Number(payInput.value);
      const hours = Number(hoursInput.value);
      // Misma fórmula que compute_monthly_potential() en el build.
      const monthly = Math.round(pay * hours * 4.33);
      payValue.textContent = formatUsd(pay) + T.calcPerHour;
      hoursValue.textContent = hours + T.calcPerWeek;
      monthlyUsd.textContent = formatUsd(monthly) + T.calcPerMonth;

      let localText = "";
      const code = currencySelect ? currencySelect.value : "USD";
      if (rates && code && code !== "USD") {
        const rate = Number(rates[code]);
        if (Number.isFinite(rate) && rate > 0) {
          const locale = navigator.language || FALLBACK_LOCALE;
          localText = "(≈ " + formatLocalAmount(monthly * rate, code, locale, 0) + T.localPerMonth;
        }
      }
      monthlyLocal.textContent = localText;

      if (rolesLink) {
        const minimo = pay >= 40 ? 40 : pay >= 15 ? 15 : 0;
        rolesLink.href = minimo ? T.jobsBase + "?minimo=" + minimo : T.jobsBase;
        rolesLink.textContent = minimo
          ? T.calcRolesFrom(minimo)
          : T.calcRolesAll;
      }

      updateNet(monthly);
    }

    payInput.addEventListener("input", update);
    hoursInput.addEventListener("input", update);
    if (currencySelect) currencySelect.addEventListener("change", update);
    if (netMethod) netMethod.addEventListener("change", update);
    if (netFrequency) netFrequency.addEventListener("change", update);
    for (const button of panel.querySelectorAll(".calc-shortcuts [data-pay]")) {
      button.addEventListener("click", () => {
        payInput.value = button.dataset.pay;
        update();
      });
    }
    update();

  }

  // Calculadora de Poder Adquisitivo Local (conjunta TrabajaIA × Gangaka,
  // «la siguiente ola», 3 dic 2026): el neto usa las mismas constantes
  // que la calculadora (NET de arriba) y los precios vienen de la tabla
  // (foto fechada del snapshot de Gangaka). Espejo en Python (build.py:
  // poder_adquisitivo_meses / poder_adquisitivo_alcanza). Sin medio
  // documentado no hay neto: se dice así y la tabla queda sin meses.
  function poderAdquisitivoMeses(precioMxn, netoMxn) {
    const precio = Number(precioMxn);
    const neto = Number(netoMxn);
    if (!Number.isFinite(precio) || !Number.isFinite(neto) || precio <= 0 || neto <= 0) return null;
    return Math.ceil(precio / neto);
  }
  function poderAdquisitivoAlcanza(precioMxn, netoMxn) {
    if (precioMxn === null || precioMxn === undefined || netoMxn === null || netoMxn === undefined) return null;
    const precio = Number(precioMxn);
    const neto = Number(netoMxn);
    if (!Number.isFinite(precio) || !Number.isFinite(neto)) return null;
    return precio <= neto;
  }
  function initPoderAdquisitivo() {
    const panel = document.querySelector("#poder-adquisitivo");
    if (!panel) return;
    const roleSelect = panel.querySelector("#pap-rol");
    const hoursInput = panel.querySelector("#pap-horas");
    const hoursValue = panel.querySelector("#pap-horas-value");
    const brutoEl = panel.querySelector("#pap-bruto");
    const metodoEl = panel.querySelector("#pap-metodo");
    const netoEl = panel.querySelector("#pap-neto");
    const netoMxnEl = panel.querySelector("#pap-neto-mxn");
    const sinNeto = panel.querySelector("#pap-sin-neto");
    const resumen = panel.querySelector("#pap-resumen");
    const alcanzanEl = panel.querySelector("#pap-alcanzan");
    const mesesMaxEl = panel.querySelector("#pap-meses-max");
    const soloAlcanza = panel.querySelector("#pap-solo-alcanzan");
    const categoriaSelect = panel.querySelector("#pap-categoria");
    const cuerpo = panel.querySelector("#pap-cuerpo");
    const vacio = panel.querySelector("#pap-vacio");
    const rolesDataEl = panel.querySelector("#pap-roles-data");
    if (!roleSelect || !hoursInput || !cuerpo) return;

    let roles = [];
    try {
      roles = JSON.parse(rolesDataEl ? rolesDataEl.textContent : "[]");
    } catch (_) {
      roles = [];
    }
    const rolesById = {};
    for (const role of roles) rolesById[role.id] = role;

    let rateMxn = null;
    const ratesEl = document.querySelector("#rates-data");
    if (ratesEl) {
      try {
        const data = JSON.parse(ratesEl.textContent);
        const rate = data && data.rates ? Number(data.rates.MXN) : NaN;
        if (Number.isFinite(rate) && rate > 0) rateMxn = rate;
      } catch (_) {
        // Sin tasa no hay equivalente en pesos.
      }
    }

    const NET = { receive: 0.0445, fixed: 0.30, fx: 0.035, iva: 0.16, wiseMin: 0.004, wiseMax: 0.01 };
    const fmtNum = n => new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Math.round(n));
    const fmtUsd = n => "$" + fmtNum(n) + " USD";
    const fmtUsdRange = (a, b) => "$" + fmtNum(a) + "–$" + fmtNum(b) + " USD";
    const fmtMxn = n => "MX$" + fmtNum(n);
    const fmtMxnRange = (a, b) => "MX$" + fmtNum(a) + "–MX$" + fmtNum(b);

    // Mismas constantes que compute_net() en el build.
    function computeNetUsd(gross, method, paymentsPerMonth) {
      if (method === "stripe") return { net: gross };
      if (method === "wise") return { netMin: gross * (1 - NET.wiseMax), netMax: gross * (1 - NET.wiseMin) };
      if (method === "paypal") {
        const receive = gross * NET.receive * (1 + NET.iva);
        const fixed = paymentsPerMonth ? NET.fixed * (1 + NET.iva) * paymentsPerMonth : 0;
        const afterReceive = gross - receive - fixed;
        const fx = afterReceive * NET.fx * (1 + NET.iva);
        return { net: afterReceive - fx };
      }
      return null;
    }

    function mesesTexto(meses) {
      if (meses === null) return "—";
      return meses === 1 ? T.papMesSingular : T.papMesesPlural(meses);
    }

    function update() {
      const role = rolesById[roleSelect.value];
      const hours = Number(hoursInput.value);
      if (hoursValue) hoursValue.textContent = hours + T.papPerWeek;
      if (!role) return;
      // Misma fórmula que compute_monthly_potential() en el build.
      const gross = Math.round(role.pay_top * hours * 4.33);
      const method = role.methods && role.methods.length ? role.methods[0] : null;
      const net = method ? computeNetUsd(gross, method, role.payments_per_month) : null;
      let netMinUsd = null;
      let netMaxUsd = null;
      if (net) {
        if (net.net !== undefined) {
          netMinUsd = net.net;
          netMaxUsd = net.net;
        } else {
          netMinUsd = net.netMin;
          netMaxUsd = net.netMax;
        }
      }
      // Wise da un rango: para decidir qué alcanza se usa el mínimo
      // (cifra conservadora), como en el build.
      const netoMxnMin = netMinUsd !== null && rateMxn !== null ? netMinUsd * rateMxn : null;
      const netoMxnMax = netMaxUsd !== null && rateMxn !== null ? netMaxUsd * rateMxn : null;

      if (brutoEl) brutoEl.textContent = fmtUsd(gross);
      if (metodoEl) metodoEl.textContent = role.method_label || "—";
      if (netoEl) {
        netoEl.innerHTML = net
          ? "<strong>" + (netMinUsd === netMaxUsd ? fmtUsd(netMinUsd) : fmtUsdRange(netMinUsd, netMaxUsd)) + "</strong>"
          : "—";
      }
      if (netoMxnEl) {
        netoMxnEl.innerHTML = netoMxnMin !== null
          ? "<strong>" + (netoMxnMin === netoMxnMax ? fmtMxn(netoMxnMin) : fmtMxnRange(netoMxnMin, netoMxnMax)) + "</strong>"
          : "—";
      }

      const solo = soloAlcanza ? soloAlcanza.checked : false;
      const categoria = categoriaSelect ? categoriaSelect.value : "";
      let alcanzan = 0;
      let maxMeses = 0;
      let shown = 0;
      for (const row of cuerpo.querySelectorAll("tr")) {
        const precio = Number(row.dataset.priceMxn);
        const meses = poderAdquisitivoMeses(precio, netoMxnMin);
        const alcanza = poderAdquisitivoAlcanza(precio, netoMxnMin);
        const celda = row.querySelector(".pap-meses");
        if (celda) {
          if (meses === null) {
            celda.textContent = "—";
            celda.removeAttribute("data-meses");
          } else if (meses === 1) {
            celda.textContent = "";
            celda.append(document.createTextNode(T.papMesSingular + " "));
            const badge = document.createElement("span");
            badge.className = "pap-badge";
            badge.textContent = T.papBadge;
            celda.append(badge);
            celda.setAttribute("data-meses", "1");
          } else {
            celda.textContent = T.papMesesPlural(meses);
            celda.setAttribute("data-meses", String(meses));
          }
        }
        row.dataset.alcanza = alcanza ? "1" : "0";
        if (alcanza) alcanzan++;
        if (meses !== null && meses > maxMeses) maxMeses = meses;
        const visible = (!solo || alcanza) && (!categoria || row.dataset.category === categoria);
        row.hidden = !visible;
        if (visible) shown++;
      }
      if (resumen) {
        if (netoMxnMin === null) {
          resumen.hidden = true;
        } else {
          resumen.hidden = false;
          if (alcanzanEl) alcanzanEl.textContent = String(alcanzan);
          if (mesesMaxEl) mesesMaxEl.textContent = mesesTexto(maxMeses);
        }
      }
      if (sinNeto) sinNeto.hidden = netoMxnMin !== null;
      if (vacio) vacio.hidden = shown > 0;
    }

    roleSelect.addEventListener("change", update);
    hoursInput.addEventListener("input", update);
    if (soloAlcanza) soloAlcanza.addEventListener("change", update);
    if (categoriaSelect) categoriaSelect.addEventListener("change", update);
    update();
  }

  function initGlossary() {
    const search = document.querySelector("#glossary-search");
    const list = document.querySelector("#glossary-list");
    if (!search || !list) return;
    const terms = Array.from(list.querySelectorAll(".glossary-term"));
    const counter = document.querySelector("#glossary-counter");
    const empty = document.querySelector("#glossary-empty");
    const total = terms.length;
    function render() {
      const query = fold(search.value).trim();
      let count = 0;
      for (const term of terms) {
        const visible = !query || fold(term.dataset.search).includes(query);
        term.hidden = !visible;
        if (visible) count++;
      }
      if (counter) counter.textContent = T.glossaryCounter(count, total);
      if (empty) empty.hidden = count > 0;
    }
    search.addEventListener("input", render);
    render();
  }

  // Mini-calculadora neto MXN en ficha (19 dic): espejo del ejemplo de
  // build.py role_net_html; recalcula con tope/tasa de la ficha.
  function initMiniNeto() {
    document.querySelectorAll("[data-mini-neto]").forEach(box => {
      const payTop = Number(box.getAttribute("data-pay-top"));
      const rate = Number(box.getAttribute("data-mxn-rate"));
      const hours = box.querySelector("[data-mini-hours]");
      const fee = box.querySelector("[data-mini-fee]");
      const result = box.querySelector("[data-mini-result]");
      if (!payTop || !rate || !hours || !fee || !result) return;
      const en = document.documentElement.lang.startsWith("en");
      function update() {
        const h = Math.min(60, Math.max(1, Number(hours.value) || 10));
        const f = Math.min(50, Math.max(0, Number(fee.value) || 0));
        const mxn = Math.round(payTop * h * 4.33 * (1 - f / 100) * rate);
        const fmt = "$" + new Intl.NumberFormat("en-US").format(mxn);
        result.innerHTML = "<strong>\u2248 " + fmt
          + (en ? " MXN/month estimated" : " MXN/mes estimado") + "</strong>";
      }
      hours.addEventListener("input", update);
      fee.addEventListener("input", update);
      update();
    });
  }


  function initCopyLink() {
    document.querySelectorAll("[data-copy-link]").forEach(function (btn) {
      const status = btn.closest(".job-header").querySelector(".job-share-status");
      const en = document.documentElement.lang === "en";
      let timer;
      btn.addEventListener("click", async function () {
        const url = btn.dataset.copyLink;
        clearTimeout(timer);
        try {
          await navigator.clipboard.writeText(url);
          btn.classList.add("job-share-control--copied");
          status.textContent = en ? "Link copied ✓" : "Enlace copiado ✓";
          timer = setTimeout(function () {
            btn.classList.remove("job-share-control--copied");
            status.textContent = "";
          }, 4000);
        } catch {
          btn.classList.remove("job-share-control--copied");
          status.textContent = en ? "Copy this link manually:" : "Copia este enlace manualmente:";
          const input = document.createElement("input");
          input.type = "url";
          input.readOnly = true;
          input.value = url;
          input.setAttribute("aria-label", en ? "Job link" : "Enlace de la vacante");
          status.appendChild(input);
          input.focus();
          input.select();
        }
      });
    });
  }

  function initStickyApply() {
    var sticky = document.querySelector(".sticky-apply");
    var heroCta = document.querySelector(".platform-detail-actions .btn--accent");
    if (!sticky || !heroCta || !("IntersectionObserver" in window)) return;
    sticky.classList.add("sticky-apply--hidden");
    new IntersectionObserver(function (entries) {
      sticky.classList.toggle("sticky-apply--hidden", entries[0].isIntersecting);
    }).observe(heroCta);
  }

  // Checklist «Antes de postular» marcable (loop 20 dic 08:57): estado
  // solo en este navegador por vacante; nunca bloquea aplicar.
  function initReqChecklist() {
    var box = document.querySelector("[data-req-role]");
    if (!box) return;
    var key = "trabajaia:requisitos:" + box.dataset.reqRole;
    var en = box.dataset.reqLang === "en";
    var checks = Array.from(box.querySelectorAll("[data-req-check]"));
    var progress = box.querySelector("[data-req-progress]");
    var saved = [];
    try { saved = JSON.parse(localStorage.getItem(key) || "[]"); } catch { saved = []; }
    if (!Array.isArray(saved)) saved = [];
    var similar = box.querySelector("[data-req-similar]");
    function render() {
      var done = checks.filter(c => c.checked).length;
      if (similar) similar.hidden = !(done === checks.length && done > 0);
      if (!progress) return;
      if (done === checks.length && done > 0) {
        progress.textContent = en
          ? "All checked — apply on the platform; it confirms eligibility and final pay."
          : "Todo revisado — aplica en la plataforma; ella confirma elegibilidad y paga final.";
      } else if (done > 0) {
        progress.textContent = en
          ? done + " of " + checks.length + " checked — saved only in this browser."
          : done + " de " + checks.length + " revisados — se guarda solo en este navegador.";
      }
    }
    checks.forEach(function (c, i) {
      c.checked = saved.indexOf(i) !== -1;
      c.addEventListener("change", function () {
        var state = checks.map((x, j) => x.checked ? j : -1).filter(j => j !== -1);
        try { localStorage.setItem(key, JSON.stringify(state)); } catch {}
        render();
      });
    });
    render();
  }

  initTheme();
  initMenu();
  initLocalCurrency();
  initGlossary();

  // Medición de clics de referido (checklist GPT-6.3 #4, 22 dic 2026):
  // beacon sin cookies ni datos personales a /api/clicks al tocar un
  // enlace rel=sponsored; nunca bloquea la navegación.
  function initClickTracking() {
    document.addEventListener("click", event => {
      const link = event.target.closest && event.target.closest("a[rel~=sponsored]");
      if (!link) return;
      let host = "";
      try { host = new URL(link.href).hostname; } catch (e) { return; }
      const payload = JSON.stringify({ page: location.pathname, host });
      try {
        if (navigator.sendBeacon) {
          navigator.sendBeacon("/api/clicks", new Blob([payload], { type: "application/json" }));
        } else {
          fetch("/api/clicks", { method: "POST", keepalive: true,
            headers: { "Content-Type": "application/json" }, body: payload }).catch(() => {});
        }
      } catch (e) { /* la medición nunca debe romper la postulación */ }
    });
  }

  const calculator = document.querySelector("#calculator");
  if (calculator) initCalculator();

  const catalog = document.querySelector("#roles-filters");
  if (catalog) initCatalog(catalog);
  initHoursSlider();
  initSavedJobs();
  initTracking();
  initReqChecklist();
  initStickyApply();
  initClickTracking();
  initCopyLink();
  const recommender = document.querySelector("#recommender");
  if (recommender) initRecommender(recommender);
  const compatPanel = document.querySelector("#compat-panel");
  if (compatPanel) initCompat(compatPanel);
  initSimulador();
  initPoderAdquisitivo();
  initMiniNeto();
  const newsletter = document.querySelector("#newsletter-form");
  if (newsletter) {
    newsletter.addEventListener("submit", event => {
      event.preventDefault();
      document.querySelector("#newsletter-status").textContent = T.newsletterUnavailable;
    });
    newsletter.querySelector("button").disabled = false;
  }

  // Harness Node del menú móvil (tests/fixtures/menu_toggle.js).
  if (typeof window !== "undefined") {
    window.__trabajaiaMenu = { menuNextState };
    // Harness Node del filtro de paga mínima (tests/fixtures/minpay_filter.js).
    window.__trabajaiaMinPay = { meetsMinPay, MINPAY_OPTIONS };
    // Harness Node del mapa de compatibilidad (tests/fixtures/compat_score.js).
    window.__trabajaiaCompat = { compatScore, compatLabelFor, COMPAT_DIFF_RANK };
    // Harness Node del simulador (tests/fixtures/simulador.js).
    window.__trabajaiaSimulador = { simuladorContarPalabras, simuladorEvaluarRubrica, SIMULADOR_RUBRICA_ESPERADA };
    // Harness Node del poder adquisitivo (tests/fixtures/poder_adquisitivo.js).
    window.__trabajaiaPoderAdquisitivo = { poderAdquisitivoMeses, poderAdquisitivoAlcanza };
  }
})();
