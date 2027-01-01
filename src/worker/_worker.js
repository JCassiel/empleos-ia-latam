// src/worker/_worker.js — Pages Advanced Mode (loop nocturno 14 dic 2026).
//
// Cloudflare Pages en Direct Upload NO procesa _headers (se sirve como
// archivo estático; verificado en vivo 14 dic: /_headers respondía 200
// sin aplicar cabeceras). Un _worker.js autocontenido en la raíz sí se
// despliega como Worker del proyecto: pasa todo a los activos estáticos
// y agrega las cabeceras de seguridad a cada respuesta. Mismo patrón
// probado en Gangaka. Sin CSP a propósito (scripts/estilos inline).
const SECURITY_HEADERS = {
  "X-Frame-Options": "DENY",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
  "Cross-Origin-Opener-Policy": "same-origin",
};

// Fichas cerradas -> hub de plataforma. El mapa lo inyecta build.py
// desde roles.json en cada build (placeholder vacío en el repo).
// Sin esto el 301 de _redirects nunca aplica: el Worker sirve el
// HTML estático de la ficha cerrada vía ASSETS.
const CLOSED_REDIRECTS = /*__CLOSED_REDIRECTS__*/ {};

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const closedTarget = CLOSED_REDIRECTS[url.pathname];
    if (closedTarget) {
      const location = new URL(closedTarget, url);
      location.search = url.search;
      return new Response(null, {
        status: 301,
        headers: { ...SECURITY_HEADERS, Location: location.toString() },
      });
    }
    if (url.pathname === "/blog" || url.pathname === "/blog/") {
      const location = new URL("/guias/", url);
      location.search = url.search;
      return new Response(null, {
        status: 301,
        headers: {
          ...SECURITY_HEADERS,
          Location: location.toString(),
        },
      });
    }
    if (url.pathname === COMUNIDAD || url.pathname.startsWith(COMUNIDAD + "/")) {
      return comunidad(request, env, url);
    }

    if (url.pathname.startsWith("/api/cuenta")) {
      return cuenta(request, env, url);
    }
    if (url.pathname === "/api/clicks") {
      return clicks(request, env, ctx, url);
    }
    const response = await env.ASSETS.fetch(request);
    const headers = new Headers(response.headers);
    for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
      headers.set(name, value);
    }
    // Migrar sesiones HttpOnly anteriores sin consultas anónimas ni HTML personalizado.
    if (request.method === "GET" && ["/", "/mi-cuenta", "/mi-cuenta/"].includes(url.pathname)
        && hasCookie(request, CUENTA_COOKIE) && !hasCookie(request, SESSION_HINT)) {
      const session = await cuentaSesion(request, env);
      if (session) {
        headers.append("Set-Cookie", sessionHint(Math.ceil((session.exp - Date.now()) / 1000)));
        headers.set("Cache-Control", "private, no-store");
      }
    }
    // Solo el widget /embed/ puede incrustarse en sitios ajenos
    // (blogs/Notion/Discord); el resto sigue DENY anti-clickjacking.
    const path = url.pathname;
    if (path === "/embed" || path.startsWith("/embed/")) {
      headers.delete("X-Frame-Options");
      headers.set("Content-Security-Policy", "frame-ancestors *");
    }
    // API JSON pública sin clave: CORS abierto solo en /api/* para
    // creadores y agentes; caché 1 hora (loop 20 dic 2026).
    if (path.startsWith("/api/")) {
      headers.set("Access-Control-Allow-Origin", "*");
      headers.set("Cache-Control", "public, max-age=3600");
      headers.set("X-Robots-Tag", "noindex");
    } else if (url.search) {
      const contentType = headers.get("Content-Type") || "";
      const hasIndexNoiseParam = [
        "q", "page", "pagina", "filter", "filtro", "plataforma", "platform",
        "categoria", "category", "pais", "country", "pago", "pay", "idioma",
        "lang", "orden", "sort", "tag",
      ].some((key) => url.searchParams.has(key));
      if (hasIndexNoiseParam && (contentType.includes("text/html") || !contentType)) {
        headers.set("X-Robots-Tag", "noindex, follow");
      }
    }
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
  },
};

const COMUNIDAD = "/api/comunidad";
const PREFIX = "comunidad:v1:";
const RETENTION = 30 * 86400;
const JOB_ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const COMMENT_ID = /^[a-f0-9]{64}$/;
const CURSOR = /^\d{13}\.[a-f0-9]{64}$/;
const POST_FIELDS = new Map([
  ["comentario", ["jobId", "texto"]],
  ["voto", ["tipo", "id", "valor"]],
  ["reporte", ["id"]],
  ["aviso", ["jobId", "tipo"]],
  ["estrellas", ["jobId", "valor"]],
  ["idea", ["texto", "tipo"]],
]);
const RATE = { comentario: 4, voto: 15, reporte: 5, aviso: 10, estrellas: 20, idea: 3 };
const PROFANITY = /^(?:put[oa]s?|mierdas?|pendej[oa]s?|ching(?:a|ar|ad[oa]s?)|cabr[oó]n(?:es)?|gilipol{1,2}as?|imbecil(?:es)?|vergas?|cojon(?:es)?|culer[oa]s?|joder)$/u;
const LEET = { 0: "o", 1: "i", 3: "e", 4: "a", 5: "s", 7: "t", 8: "b", "@": "a", "$": "s", "!": "i" };

class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function invalid(message) {
  throw new ApiError(400, message);
}

function json(data, status = 200, extraHeaders = {}) {
  return Response.json(data, {
    status,
    headers: {
      ...SECURITY_HEADERS,
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex",
      ...extraHeaders,
    },
  });
}

function normalizeComment(value) {
  const normalized = value.normalize("NFKC");
  if (/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(normalized)) {
    invalid("El comentario contiene caracteres de control o invisibles.");
  }
  const text = normalized.trim();
  const length = [...text].length;
  if (length < 3 || length > 180) invalid("Escribe entre 3 y 180 caracteres.");
  const folded = text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
  if (/[<>]|&(?:lt|gt|#x?\w+);?|\bon[a-z]+\s*=|\b(?:javascript|vbscript|data)\s*:/.test(folded)) {
    invalid("No se permiten etiquetas, eventos HTML ni enlaces de código.");
  }
  if (/\{\{|\}\}|\$\{|<%|\[\[|\.\.[/\\]|%(?:00|25|2e|2f|3c|3e|5c)|\\(?:x[\da-f]{2}|u[\da-f]{4})|\$\s*(?:ne|eq|gt|gte|lt|lte|or|and|regex|where|in|exists)\b|\b(?:union\s+(?:all\s+)?select|select\b.+\bfrom|drop\s+(?:table|database)|insert\s+into|delete\s+from|update\b.+\bset|(?:or|and)\s+['"]?\d+['"]?\s*=|eval\s*\(|document\s*\.|window\s*\.)/u.test(folded)) {
    invalid("El comentario contiene un patrón de código o inyección.");
  }
  const plainWords = folded.match(/[a-z]+/g) ?? [];
  const leetWords = folded.replace(/[0134578@$]|!(?=[a-z])/g, char => LEET[char]).match(/[a-z]+/g) ?? [];
  const words = [...plainWords, ...leetWords];
  if (words.some(word => PROFANITY.test(word) || PROFANITY.test(word.replace(/([a-z])\1+/g, "$1")))) {
    invalid("Cuéntanos tu experiencia sin insultos ni groserías.");
  }
  return text;
}

async function readBody(request, fields) {
  if (!/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(request.headers.get("Content-Type") ?? "")) {
    invalid("Envía los datos como application/json en UTF-8.");
  }
  if (!request.body) invalid("Faltan los datos JSON.");
  const reader = request.body.getReader();
  const bytes = new Uint8Array(4096);
  let length = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (length + value.length > bytes.length) {
      await reader.cancel();
      invalid("El cuerpo JSON supera 4096 bytes.");
    }
    bytes.set(value, length);
    length += value.length;
  }
  let raw;
  try {
    raw = new TextDecoder("utf-8", { fatal: true }).decode(bytes.subarray(0, length));
    JSON.parse(raw);
  } catch {
    invalid("El cuerpo debe ser JSON válido en UTF-8.");
  }
  // The write schema is a flat object of strings. Read pairs separately so
  // JSON.parse cannot silently overwrite repeated keys.
  const quoted = String.raw`"(?:[^"\\]|\\.)*"`;
  const pair = new RegExp(`(${quoted})\\s*:\\s*(${quoted})`, "g");
  const shape = new RegExp(`^\\s*\\{\\s*(?:${pair.source})(?:\\s*,\\s*(?:${pair.source}))*\\s*\\}\\s*$`);
  if (!shape.test(raw)) invalid("Envía únicamente los campos de texto requeridos.");
  const body = Object.create(null);
  for (const [, name, value] of raw.matchAll(pair)) {
    const key = JSON.parse(name);
    if (!fields.includes(key) || Object.hasOwn(body, key)) invalid("Hay un campo desconocido o repetido.");
    body[key] = JSON.parse(value);
  }
  if (Object.keys(body).length !== fields.length) invalid("Faltan campos requeridos.");
  return body;
}

function readQuery(url, action) {
  const options = new Map();
  for (const [key, value] of url.searchParams) {
    if (action !== "feed" || !["limit", "cursor", "jobId"].includes(key) || options.has(key)) {
      invalid("Hay un parámetro desconocido o repetido.");
    }
    options.set(key, value);
  }
  const limit = options.get("limit") ?? "10";
  const cursor = options.get("cursor");
  if (!["5", "10", "20"].includes(limit)) invalid("El límite debe ser 5, 10 o 20.");
  if (cursor !== undefined && !CURSOR.test(cursor)) invalid("El cursor no es válido.");
  return { limit: Number(limit), cursor, jobId: options.get("jobId") };
}

async function getCatalog(request, env) {
  const response = await env.ASSETS.fetch(new URL("/data/comunidad-vacantes.json", request.url));
  if (!response.ok) throw new Error("Catálogo de comunidad no disponible");
  return new Map((await response.json()).map(job => [job.id, job]));
}

function checkJob(id, catalog) {
  if (id.length > 160 || !JOB_ID.test(id) || !catalog.has(id)) invalid("La vacante no pertenece al catálogo abierto.");
}

const encode = value => new TextEncoder().encode(value);
const hex = buffer => Array.from(new Uint8Array(buffer), byte => byte.toString(16).padStart(2, "0")).join("");

async function guestId(request, secret) {
  const key = await crypto.subtle.importKey("raw", encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const signals = [
    request.headers.get("CF-Connecting-IP") ?? "",
    (request.headers.get("User-Agent") ?? "").slice(0, 512),
  ];
  return hex(await crypto.subtle.sign("HMAC", key, encode(JSON.stringify(signals))));
}

function alias(guest) {
  const adjectives = ["Ágil", "Curioso", "Audaz", "Tenaz", "Veloz", "Solar"];
  const animals = ["Ajolote", "Colibrí", "Carpincho", "Jaguar", "Quetzal", "Tucán"];
  return adjectives[parseInt(guest.slice(0, 4), 16) % adjectives.length] + " "
    + animals[parseInt(guest.slice(4, 8), 16) % animals.length] + " "
    + (100 + parseInt(guest.slice(8, 12), 16) % 900);
}

// KV 30 dic: cache en el isolate (300 s) de los listados de comunidad.
// La respuesta lleva miVoto/alias personales, asi que NO va al edge;
// cachear las claves crudas evita 5 list por visita repetida y la
// personalizacion se calcula igual por peticion. Se invalida al
// escribir con exito en este isolate; en otro, la frescura maxima es 300 s.
const listCache = new Map();
async function listAll(kv, suffix) {
  const hit = listCache.get(suffix);
  if (hit && Date.now() - hit.at < 300000) return hit.keys;
  const keys = [];
  let cursor;
  for (let page = 0; page < 8; page++) {
    const result = await kv.list({ prefix: PREFIX + suffix, limit: 1000, cursor });
    keys.push(...result.keys);
    if (result.list_complete) { listCache.set(suffix, { at: Date.now(), keys }); return keys; }
    cursor = result.cursor;
  }
  throw new ApiError(503, "La comunidad tiene mucha actividad. Intenta de nuevo más tarde.");
}

// KV 31 dic: rate limit en memoria del isolate (0 kv.list, 0 kv.put).
const rateRl = new Map();
function rateLimit(_kv, action, guest, now) {
  const minute = Math.floor(now / 60000);
  if (rateRl.size > 4000) {
    for (const [k, v] of rateRl) if (v.minute < minute) rateRl.delete(k);
  }
  const key = `${action}:${guest}:${minute}`;
  const rec = rateRl.get(key);
  const count = rec ? rec.count : 0;
  if (count >= RATE[action]) {
    throw new ApiError(429, "Vas muy rápido. Prueba de nuevo en un minuto.");
  }
  rateRl.set(key, { minute, count: count + 1 });
}

async function writeCommunity(kv, action, body, catalog, guest, now) {
  let text;
  if (action === "idea") {
    if (!["bug", "sugerencia", "feature"].includes(body.tipo)) invalid("Tipo de idea no válido.");
    text = normalizeComment(body.texto);
  } else if (action === "estrellas") {
    checkJob(body.jobId, catalog);
    if (![1, 2, 3, 4, 5].includes(body.valor)) invalid("Valor de estrellas no válido.");
  } else if (action === "aviso") {
    checkJob(body.jobId, catalog);
    if (!["cerro", "cambio_paga", "enlace_roto", "me_aceptaron", "me_rechazaron"].includes(body.tipo)) invalid("Tipo de aviso no válido.");
  } else if (action === "comentario") {
    checkJob(body.jobId, catalog);
    text = normalizeComment(body.texto);
  } else if (action === "voto") {
    if (!["vale", "no_vale", "ninguno"].includes(body.valor)) invalid("Valor de voto no válido.");
    if (body.tipo === "vacante") {
      checkJob(body.id, catalog);
    } else if (body.tipo !== "comentario" || !COMMENT_ID.test(body.id)) {
      invalid("El tipo o ID del comentario no es válido.");
    }
  } else {
    if (!COMMENT_ID.test(body.id)) {
      invalid("El tipo o ID del comentario no es válido.");
    }
  }
  rateLimit(kv, action, guest, now);
  listCache.clear();
  if (action === "idea") {
    if (!["bug", "sugerencia", "feature"].includes(body.tipo)) invalid("Tipo de idea no válido.");
    text = normalizeComment(body.texto);
  } else if (action === "estrellas") {
    const key = PREFIX + `estrellas:${body.jobId}:${guest}`;
    await kv.put(key, String(body.valor), { expirationTtl: RETENTION, metadata: { valor: body.valor, fecha: now } });
    return json({ ok: true });
  }
  if (action === "aviso") {
    const key = PREFIX + `aviso:${body.tipo}:${body.jobId}:${guest}`;
    if (await kv.get(key) === null) await kv.put(key, "", { expirationTtl: RETENTION, metadata: { fecha: now } });
    const list = await kv.list({ prefix: PREFIX + `aviso:${body.tipo}:${body.jobId}:`, limit: 100 });
    return json({ ok: true, avisos: list.keys.length });
  }
  let retention = { expirationTtl: RETENTION };
  if (action === "comentario") {
    const id = hex(await crypto.subtle.digest("SHA-256", encode(JSON.stringify([guest, body.jobId, text]))));
    const key = PREFIX + "comentario:" + id;
    if (await kv.get(key) !== null) throw new ApiError(409, "Ya publicaste ese comentario en esta vacante.");
    const comment = { id, jobId: body.jobId, texto: text, alias: alias(guest), fecha: now };
    await kv.put(key, JSON.stringify({ jobId: comment.jobId, fecha: now }), {
      expiration: Math.floor(now / 1000) + RETENTION,
      metadata: comment,
    });
    return json({ comentario: comment }, 201);
  }
  if (action === "reporte" || body.tipo === "comentario") {
    const comment = await kv.get(PREFIX + "comentario:" + body.id, "json");
    const expiration = comment ? Math.floor(comment.fecha / 1000) + RETENTION : 0;
    if (!comment || !catalog.has(comment.jobId) || expiration - Math.ceil(now / 1000) < 60) {
      invalid("El comentario no está disponible.");
    }
    retention = { expiration };
  }
  if (action === "reporte") {
    const prefix = PREFIX + "reporte:" + body.id + ":";
    const key = prefix + guest;
    if (await kv.get(key) === null) await kv.put(key, "", retention);
    const reports = await kv.list({ prefix, limit: 3 });
    const distinct = new Set(reports.keys.map(entry => entry.name));
    distinct.add(key);
    return json({ reportado: true, oculto: distinct.size >= 3 });
  }
  if (body.tipo === "comentario") {
    const reports = await kv.list({ prefix: PREFIX + "reporte:" + body.id + ":", limit: 3 });
    if (reports.keys.length >= 3) invalid("El comentario no está disponible.");
  }
  const key = PREFIX + `voto:${body.tipo}:${body.id}:${guest}`;
  const miVoto = body.valor === "ninguno" ? null : body.valor;
  if (miVoto === null) {
    await kv.delete(key);
  } else {
    await kv.put(key, miVoto, { ...retention, metadata: { fecha: now, valor: miVoto } });
  }
  const voteEntries = await listAll(kv, `voto:${body.tipo}:${body.id}:`);
  const voters = new Map();
  for (const { name, metadata } of voteEntries) {
    const voter = name.slice(PREFIX.length).split(":")[3];
    if (!voter) continue;
    voters.set(voter, metadata?.valor === "no_vale" ? "no_vale" : "vale");
  }
  if (miVoto === null) {
    voters.delete(guest);
  } else {
    voters.set(guest, miVoto);
  }
  let votos = 0;
  let votosNo = 0;
  for (const valor of voters.values()) {
    if (valor === "no_vale") votosNo++;
    else votos++;
  }
  return json({ votado: miVoto === "vale", miVoto, votos, votosNo });
}

const commentCursor = comment => `${comment.fecha}.${comment.id}`;

async function readCommunity(kv, action, query, catalog, guest, now) {
  const [commentKeys, voteKeys, reportKeys, avisoKeys, estrellaKeys] = await Promise.all([
    listAll(kv, "comentario:"), listAll(kv, "voto:"), listAll(kv, "reporte:"), listAll(kv, "aviso:"), listAll(kv, "estrellas:"),
  ]);
  const estrellas = new Map();
  for (const { name, metadata } of estrellaKeys) {
    const [, jobId, voter] = name.slice(PREFIX.length).split(":");
    const m = estrellas.get(jobId) ?? { suma: 0, total: 0, mia: 0 };
    m.suma += metadata?.valor ?? 0; m.total++;
    if (voter === guest) m.mia = metadata?.valor ?? 0;
    estrellas.set(jobId, m);
  }
  const avisos = new Map();
  for (const { name } of avisoKeys) {
    const [, tipo, jobId] = name.slice(PREFIX.length).split(":");
    const m = avisos.get(jobId) ?? {};
    m[tipo] = (m[tipo] ?? 0) + 1;
    avisos.set(jobId, m);
  }
  const reports = new Map();
  for (const { name } of reportKeys) {
    const [, id] = name.slice(PREFIX.length).split(":");
    reports.set(id, (reports.get(id) ?? 0) + 1);
  }
  const votes = new Map();
  const decay = (date, days) => 2 ** (-Math.max(0, now - date) / (days * 86400000));
  for (const { name, metadata } of voteKeys) {
    const [, type, id, voter] = name.slice(PREFIX.length).split(":");
    const key = type + ":" + id;
    const valor = metadata?.valor === "no_vale" ? "no_vale" : "vale";
    const tally = votes.get(key) ?? { votos: 0, votosNo: 0, miVoto: null, votado: false, score: 0 };
    if (valor === "no_vale") {
      tally.votosNo++;
    } else {
      tally.votos++;
      tally.score += decay(metadata?.fecha ?? now, 7);
    }
    if (voter === guest) {
      tally.miVoto = valor;
      tally.votado = valor === "vale";
    }
    votes.set(key, tally);
  }
  const tally = (type, id) => votes.get(type + ":" + id) ?? { votos: 0, votosNo: 0, miVoto: null, votado: false, score: 0 };
  function publicVotes(type, id) {
    const { votos, votosNo, miVoto, votado } = tally(type, id);
    return { votos, votosNo, miVoto, votado };
  }
  const comments = commentKeys.map(({ metadata }) => metadata)
    .filter(comment => catalog.has(comment.jobId) && (reports.get(comment.id) ?? 0) < 3);
  const guestAlias = alias(guest);
  const commentRow = comment => ({
    ...comment, titulo: catalog.get(comment.jobId).titulo,
    ...publicVotes("comentario", comment.id),
  });
  const jobRow = job => ({ ...job, ...publicVotes("vacante", job.id), avisos: avisos.get(job.id) ?? {},
    estrellas: (() => { const e = estrellas.get(job.id); return e ? { promedio: Math.round(e.suma / e.total * 10) / 10, total: e.total, mia: e.mia } : { promedio: 0, total: 0, mia: 0 }; })() });
  if (action === "feed") {
    const page = comments.filter(comment => (!query.jobId || comment.jobId === query.jobId)
      && (!query.cursor || commentCursor(comment) < query.cursor))
      .sort((a, b) => commentCursor(b).localeCompare(commentCursor(a)))
      .slice(0, query.limit + 1);
    const hasMore = page.length > query.limit;
    if (hasMore) page.pop();
    return json({
      alias: guestAlias,
      comentarios: page.map(commentRow),
      cursor: hasMore ? commentCursor(page.at(-1)) : null,
      vacantes: query.jobId ? [jobRow(catalog.get(query.jobId))] : [...catalog.values()].map(jobRow),
    });
  }
  const activity = new Map();
  for (const comment of comments) {
    const score = decay(comment.fecha, 3) + tally("comentario", comment.id).score;
    activity.set(comment.jobId, (activity.get(comment.jobId) ?? 0) + score);
  }
  const rank = (a, b) => b.score - a.score || a.item.id.localeCompare(b.item.id);
  const limit = action === "podio" ? 3 : 10;
  const jobs = [...catalog.values()].map(job => ({
    item: jobRow(job),
    score: tally("vacante", job.id).score + (activity.get(job.id) ?? 0),
  })).filter(row => row.score > 0).sort(rank).slice(0, limit).map(row => row.item);
  if (action === "podio") return json({ alias: guestAlias, vacantes: jobs });
  const popular = comments.map(comment => ({
    item: commentRow(comment),
    score: decay(comment.fecha, 3) + tally("comentario", comment.id).score,
  })).sort(rank).slice(0, limit).map(row => row.item);
  return json({ alias: guestAlias, vacantes: jobs, comentarios: popular });
}

async function comunidad(request, env, url) {
  try {
    const action = url.pathname.slice(COMUNIDAD.length + 1);
    const read = ["feed", "populares", "podio"].includes(action);
    if (!read && !POST_FIELDS.has(action)) throw new ApiError(404, "Ruta de comunidad desconocida.");
    const method = read ? "GET" : "POST";
    if (request.method !== method) return json({ error: `Usa el método ${method}.` }, 405, { Allow: method });
    const query = readQuery(url, action);
    if (!env.COMUNIDAD_KV) throw new ApiError(503, "La comunidad aún no tiene almacenamiento habilitado.");
    if (typeof env.COMUNIDAD_IDENTIDAD !== "string" || env.COMUNIDAD_IDENTIDAD.length < 32) {
      throw new ApiError(503, "La identidad de invitados aún no está habilitada.");
    }
    const origin = request.headers.get("Origin");
    if (!read && origin && origin !== url.origin) invalid("El origen de la solicitud no está permitido.");
    const body = read ? null : await readBody(request, POST_FIELDS.get(action));
    const [catalog, guest] = await Promise.all([getCatalog(request, env), guestId(request, env.COMUNIDAD_IDENTIDAD)]);
    if (query.jobId !== undefined) checkJob(query.jobId, catalog);
    const now = Date.now();
    if (read) return await readCommunity(env.COMUNIDAD_KV, action, query, catalog, guest, now);
    return await writeCommunity(env.COMUNIDAD_KV, action, body, catalog, guest, now);
  } catch (error) {
    if (error instanceof ApiError) return json({ error: error.message }, error.status);
    return json({ error: "La comunidad no está disponible en este momento." }, 503);
  }
}

// Clics de referido (checklist GPT-6.3 #4, 22 dic 2026; optimizado KV 30 dic 2026):
// 1 clave JSON agregada por página origen (en vez de 3 claves get+put por clic),
// límite en memoria por IP (0 ops KV para bots/bucles) y caché edge 300s en GET.
// Sin cookies, sin IP guardada, sin datos personales. Si el binding falta o KV
// falla, el beacon sigue devolviendo 204.
const CLICK_PAGE = /^\/[a-z0-9\/_-]{0,160}$/;
const CLICK_HOST = /^[a-z0-9.-]{1,80}$/;
const clickRl = new Map();
function isClickRateLimited(ip, key) {
  const now = Date.now();
  if (clickRl.size > 2000) {
    for (const [k, v] of clickRl) if (now - v.at > 60000) clickRl.delete(k);
  }
  const id = `${ip}|${key}`;
  const rec = clickRl.get(id);
  if (!rec || now - rec.at > 60000) {
    clickRl.set(id, { at: now, count: 1 });
    return false;
  }
  if (rec.count >= 10) return true;
  rec.count += 1;
  return false;
}
async function kvIncrClickAgg(kv, page, host, day) {
  const key = `clics:agg:${page}`;
  let data;
  try {
    const raw = await kv.get(key);
    data = raw ? JSON.parse(raw) : { total: 0, by_host: {}, days: {} };
  } catch {
    data = { total: 0, by_host: {}, days: {} };
  }
  if (!data || typeof data !== "object") data = { total: 0, by_host: {}, days: {} };
  if (!data.by_host || typeof data.by_host !== "object") data.by_host = {};
  if (!data.days || typeof data.days !== "object") data.days = {};
  data.total = (parseInt(data.total, 10) || 0) + 1;
  data.by_host[host] = (parseInt(data.by_host[host], 10) || 0) + 1;
  if (!data.days[day] || typeof data.days[day] !== "object") data.days[day] = {};
  data.days[day][host] = (parseInt(data.days[day][host], 10) || 0) + 1;
  const dayKeys = Object.keys(data.days).sort();
  if (dayKeys.length > 14) {
    for (const old of dayKeys.slice(0, dayKeys.length - 14)) delete data.days[old];
  }
  await kv.put(key, JSON.stringify(data));
}
async function clicks(request, env, ctx, url) {
  if (request.method === "POST") {
    try {
      const body = await request.json();
      const page = typeof body?.page === "string" ? body.page : "";
      const host = typeof body?.host === "string" ? body.host : "";
      if (!CLICK_PAGE.test(page) || !CLICK_HOST.test(host)) {
        return new Response(null, { status: 400 });
      }
      const ip = request.headers.get("CF-Connecting-IP") || "anon";
      if (env.COMUNIDAD_KV && ctx?.waitUntil && !isClickRateLimited(ip, `${page}|${host}`)) {
        const day = new Date().toISOString().slice(0, 10);
        ctx.waitUntil(kvIncrClickAgg(env.COMUNIDAD_KV, page, host, day).catch(() => {}));
      }
      return new Response(null, { status: 204 });
    } catch (e) {
      return new Response(null, { status: 400 });
    }
  }
  if (request.method === "GET") {
    const page = url.searchParams.get("page") || "";
    if (!CLICK_PAGE.test(page)) return new Response(null, { status: 400 });
    const cacheKey = new Request(url.origin + "/api/clicks?page=" + encodeURIComponent(page));
    const edgeCache = (typeof caches !== "undefined" && caches.default) ? caches.default : null;
    if (edgeCache) {
      const hit = await edgeCache.match(cacheKey);
      if (hit) return hit;
    }
    let total = 0;
    if (env.COMUNIDAD_KV) {
      try {
        const raw = await env.COMUNIDAD_KV.get(`clics:agg:${page}`);
        if (raw) {
          const data = JSON.parse(raw);
          total = parseInt(data?.total, 10) || 0;
        }
      } catch {}
    }
    const resp = Response.json({ page, total },
      { headers: { "Cache-Control": "public, max-age=300, s-maxage=300", "X-Robots-Tag": "noindex" } });
    if (edgeCache && ctx?.waitUntil) ctx.waitUntil(edgeCache.put(cacheKey, resp.clone()).catch(() => {}));
    return resp;
  }
  return new Response(null, { status: 405 });
}

/* Cuenta con Google (23 dic 2026): GIS en el cliente, JWT verificado
   aquí contra las claves públicas de Google, sesión propia en cookie
   HttpOnly firmada con COMUNIDAD_IDENTIDAD, mesa guardada en KV.
   El modo invitado/local no cambia. */
const GOOGLE_CLIENT_ID = "379707724920-2316qf611d3uvrrtcdu86bp59ho88qjv.apps.googleusercontent.com";
const CUENTA_COOKIE = "trabajaia_cuenta";
function b64url(buf){return btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"")}
function b64urlDecode(s){s=s.replace(/-/g,"+").replace(/_/g,"/");while(s.length%4)s+="=";return Uint8Array.from(atob(s),c=>c.charCodeAt(0))}
async function hmac(secret,data){const k=await crypto.subtle.importKey("raw",new TextEncoder().encode(secret),{name:"HMAC",hash:"SHA-256"},false,["sign"]);return b64url(await crypto.subtle.sign("HMAC",k,new TextEncoder().encode(data)))}
async function verifyGoogleJwt(token){
  const parts=String(token||"").split("."); if(parts.length!==3) invalid("Token inválido.");
  const head=JSON.parse(new TextDecoder().decode(b64urlDecode(parts[0])));
  const payload=JSON.parse(new TextDecoder().decode(b64urlDecode(parts[1])));
  if(payload.aud!==GOOGLE_CLIENT_ID) invalid("Token para otra app.");
  if(!["accounts.google.com","https://accounts.google.com"].includes(payload.iss)) invalid("Emisor inválido.");
  if(payload.exp*1000<Date.now()) invalid("Token vencido.");
  const jwks=await (await fetch("https://www.googleapis.com/oauth2/v3/certs")).json();
  const jwk=jwks.keys.find(k=>k.kid===head.kid); if(!jwk) invalid("Clave desconocida.");
  const key=await crypto.subtle.importKey("jwk",jwk,{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["verify"]);
  const ok=await crypto.subtle.verify("RSASSA-PKCS1-v1_5",key,b64urlDecode(parts[2]),new TextEncoder().encode(parts[0]+"."+parts[1]));
  if(!ok) invalid("Firma inválida.");
  return payload;
}
// Solo una pista para el cliente. La autorización sigue dependiendo de la firma.
const SESSION_HINT = "__Host-trabajaia_session";
function hasCookie(request, name) {
  return (request.headers.get("Cookie") || "").split(";").some(c => c.trim().startsWith(name + "="));
}
function sessionHint(seconds) {
  return SESSION_HINT + "=1; Path=/; Secure; SameSite=Lax; Max-Age=" + seconds;
}
function accountResponse(data, cookie, seconds) {
  const response = json(data, 200, {"Set-Cookie": cookie});
  response.headers.append("Set-Cookie", sessionHint(seconds));
  return response;
}
async function cuentaSesion(request,env){
  try {
    const raw=(request.headers.get("Cookie")||"").split(";").map(s=>s.trim()).find(s=>s.startsWith(CUENTA_COOKIE+"="));
    if(!raw||!env.COMUNIDAD_IDENTIDAD) return null;
    const val=decodeURIComponent(raw.slice(CUENTA_COOKIE.length+1));
    const [data,sig]=val.split("."); if(!data||!sig) return null;
    if(await hmac(env.COMUNIDAD_IDENTIDAD,data)!==sig) return null;
    const s=JSON.parse(new TextDecoder().decode(b64urlDecode(data)));
    return s.exp>Date.now()?s:null;
  } catch {
    return null;
  }
}
function cleanMesa(m){
  const out={}; if(!m||typeof m!=="object") return out;
  for(const [id,rec] of Object.entries(m).slice(0,300)){
    if(!JOB_ID.test(id)||!rec||typeof rec!=="object") continue;
    out[id]={status:String(rec.status||"Guardada").slice(0,20),updated:String(rec.updated||"").slice(0,20),notes:String(rec.notes||"").slice(0,500)};
  } return out;
}
function cleanPicture(raw){
  const url=String(raw||"").trim();
  return url.startsWith("https://")?url.slice(0,300):"";
}
function cleanEvents(raw){
  const out={}; if(!raw||typeof raw!=="object"||Array.isArray(raw)) return out;
  const isoRe=/^\d{4}-\d{2}-\d{2}$/;
  const idRe=/^[A-Za-z0-9:_-]{1,100}$/;
  const typeRe=/^(save|apply|eval|offer|note)$/;
  for(const [id,ev] of Object.entries(raw).slice(0,500)){
    if(!idRe.test(id)||!ev||typeof ev!=="object") continue;
    const type=String(ev.type||"");
    if(!typeRe.test(type)) continue;
    const pts=Number(ev.pts);
    if(!Number.isFinite(pts)||pts<0||pts>50) continue;
    const date=String(ev.date||"").slice(0,10);
    if(!isoRe.test(date)) continue;
    out[id]={type,jobId:String(ev.jobId||"").slice(0,80),pts:Math.round(pts),date};
  }
  return out;
}
function cleanPerfil(body,existing){
  const base=existing&&typeof existing==="object"?existing:{};
  const aliasRe=/^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_-]{3,30}$/;
  const rawAlias=String(body?.alias||"").trim();
  const alias=aliasRe.test(rawAlias)?rawAlias:(aliasRe.test(String(base.alias||""))?base.alias:"");
  const nonceNum=Number(body?.nonce);
  const nonce=Number.isFinite(nonceNum)?Math.max(0,Math.min(9999,Math.floor(nonceNum))):(Number(base.nonce)||0);
  const mergedEvents={...cleanEvents(base.events),...cleanEvents(body?.events)};
  const firstConnectedAt=/^\d{4}-\d{2}-\d{2}$/.test(String(base.firstConnectedAt||""))
    ? base.firstConnectedAt
    : new Date().toISOString().slice(0,10);
  return {
    alias,
    customAlias:Boolean(body?.customAlias&&aliasRe.test(rawAlias)),
    nonce,
    firstConnectedAt,
    events:mergedEvents,
  };
}
async function loadOrInitPerfil(env,sub){
  const key="cuenta:perfil:v1:"+sub;
  const raw=JSON.parse(await env.COMUNIDAD_KV.get(key)||"null");
  if(raw&&typeof raw==="object") return raw;
  const created={firstConnectedAt:new Date().toISOString().slice(0,10),events:{}};
  await env.COMUNIDAD_KV.put(key,JSON.stringify(created));
  return created;
}
async function cuenta(request,env,url){
  try{
    if(!env.COMUNIDAD_KV||!env.COMUNIDAD_IDENTIDAD) throw new ApiError(503,"Cuenta aún no disponible.");
    if(url.pathname==="/api/cuenta/google"&&request.method==="POST"){
      const body=await request.json().catch(()=>({}));
      const p=await verifyGoogleJwt(body.credential);
      const picture=cleanPicture(p.picture);
      const sesion={sub:p.sub,nombre:String(p.given_name||p.name||"").slice(0,40),picture,exp:Date.now()+90*86400e3};
      const data=b64url(new TextEncoder().encode(JSON.stringify(sesion)));
      const cookie=CUENTA_COOKIE+"="+encodeURIComponent(data+"."+await hmac(env.COMUNIDAD_IDENTIDAD,data))+"; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age="+(90*86400);
      const mesa=JSON.parse(await env.COMUNIDAD_KV.get("cuenta:v1:"+p.sub)||"{}");
      const perfil=await loadOrInitPerfil(env,p.sub);
      return accountResponse({ok:true,nombre:sesion.nombre,picture,mesa,perfil}, cookie, 90*86400);
    }
    if(url.pathname==="/api/cuenta/salir"&&request.method==="POST"){
      return accountResponse({ok:true}, CUENTA_COOKIE+"=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0", 0);
    }
    const sesion=await cuentaSesion(request,env);
    if(url.pathname==="/api/cuenta"&&request.method==="GET"){
      if(!sesion) return json({ok:true,conectado:false}, 200, {"Set-Cookie": sessionHint(0)});
      const mesa=JSON.parse(await env.COMUNIDAD_KV.get("cuenta:v1:"+sesion.sub)||"{}");
      const perfil=JSON.parse(await env.COMUNIDAD_KV.get("cuenta:perfil:v1:"+sesion.sub)||"null");
      return json({ok:true,conectado:true,nombre:sesion.nombre,picture:cleanPicture(sesion.picture),mesa,perfil});
    }
    if(!sesion) throw new ApiError(401,"Inicia sesión con Google.");
    if(url.pathname==="/api/cuenta/mesa"&&request.method==="POST"){
      const body=await request.json().catch(()=>({}));
      const mesa=cleanMesa(body.mesa);
      await env.COMUNIDAD_KV.put("cuenta:v1:"+sesion.sub,JSON.stringify(mesa));
      return json({ok:true,guardadas:Object.keys(mesa).length});
    }
    if(url.pathname==="/api/cuenta/perfil"&&request.method==="POST"){
      const body=await request.json().catch(()=>({}));
      const existing=JSON.parse(await env.COMUNIDAD_KV.get("cuenta:perfil:v1:"+sesion.sub)||"null");
      const perfil=cleanPerfil(body?.perfil||body,existing);
      if(JSON.stringify(perfil)!==JSON.stringify(existing)){
        await env.COMUNIDAD_KV.put("cuenta:perfil:v1:"+sesion.sub,JSON.stringify(perfil));
      }
      return json({ok:true,perfil});
    }
    throw new ApiError(404,"Ruta no encontrada.");
  }catch(e){
    if(e instanceof ApiError) return json({ok:false,error:e.message},e.status);
    return json({ok:false,error:"Error de cuenta."},500);
  }
}
