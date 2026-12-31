import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const source = await readFile(new URL("../src/worker/_worker.js", import.meta.url), "utf8");
const { default: worker } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
const jobs = [
  { id: "editor-ia", titulo: "Editor de IA" },
  { id: "revisor-ia", titulo: "Revisor de IA" },
  { id: "locutor-ia", titulo: "Locutor de IA" },
  { id: "analista-ia", titulo: "Analista de IA" },
];

class MockKV {
  entries = new Map();

  async get(key, type) {
    const entry = this.entries.get(key);
    if (!entry) return null;
    return type === "json" ? JSON.parse(entry.value) : entry.value;
  }

  async put(key, value, options) {
    this.entries.set(key, { value, ...options });
  }

  async delete(key) {
    this.entries.delete(key);
  }

  async list({ prefix, limit, cursor }) {
    const matches = [...this.entries.keys()].filter(key => key.startsWith(prefix)).sort();
    const start = Number(cursor ?? 0);
    const keys = matches.slice(start, start + limit).map(name => ({ name, metadata: this.entries.get(name).metadata }));
    const end = start + keys.length;
    return { keys, list_complete: end === matches.length, cursor: String(end) };
  }
}

function harness() {
  const env = {
    COMUNIDAD_KV: new MockKV(),
    COMUNIDAD_IDENTIDAD: "secreto-exclusivo-del-mock-de-pruebas",
    ASSETS: {
      async fetch(url) {
        return new URL(url.url ?? url).pathname === "/data/comunidad-vacantes.json"
          ? Response.json(jobs)
          : new Response("Activo estático");
      },
    },
  };
  const ua = "TrabajaIA test " + (harness.seq = (harness.seq || 0) + 1);
  async function call(path, { body, raw, guest = 1, headers, method } = {}) {
    const request = new Request("https://trabajaia.example" + path, {
      method: method ?? (body || raw ? "POST" : "GET"),
      body: raw ?? (body ? JSON.stringify(body) : undefined),
      headers: {
        "Content-Type": "application/json",
        "CF-Connecting-IP": "192.0.2." + guest,
        "User-Agent": ua,
        ...headers,
      },
    });
    const response = await worker.fetch(request, env);
    const data = response.headers.get("Content-Type")?.includes("application/json")
      ? await response.json()
      : await response.text();
    return { status: response.status, data, headers: response.headers };
  }
  return {
    env,
    call,
    read: (action, guest = 1) => call("/api/comunidad/" + action, { guest }),
    post: (action, body, guest = 1) => call("/api/comunidad/" + action, { body, guest }),
  };
}

test("valida el esquema de consulta, origen, tipo de contenido, campos, enums e IDs publicados", async () => {
  const { read, call, post } = harness();
  for (const query of ["limit=500", "limit=5&limit=10", "cursor=", "cursor=invalid", "other=1", "jobId=ausente", "jobId=Editor-ia"]) {
    const result = await read("feed?" + query);
    assert.equal(result.status, 400, query);
    assert.equal(typeof result.data.error, "string");
  }
  assert.equal((await read("podio?limit=5")).status, 400);
  for (const body of [
    { jobId: "no-existe", texto: "Buena vacante" },
    { jobId: "../editor-ia", texto: "Buena vacante" },
    { jobId: "editor-ia", texto: "Buena vacante", alias: "Otro" },
    { jobId: "editor-ia", texto: 123 },
    { jobId: "editor-ia" },
  ]) assert.equal((await post("comentario", body)).status, 400);
  assert.equal((await post("voto", { tipo: "perfil", id: "editor-ia", valor: "vale" })).status, 400);
  assert.equal((await post("voto", { tipo: "comentario", id: "a".repeat(64), valor: "vale" })).status, 400);
  assert.equal((await post("voto", { tipo: "vacante", id: "editor-ia", valor: "talvez" })).status, 400);
  assert.equal((await post("voto", { tipo: "vacante", id: "editor-ia" })).status, 400);
  assert.equal((await call("/api/comunidad/comentario", {
    raw: '{"jobId":"editor-ia","jobId":"editor-ia","texto":"Sí, buena"}',
  })).status, 400);
  for (const headers of [{ "Content-Type": "text/plain" }, { Origin: "https://otro.example" }]) {
    assert.equal((await call("/api/comunidad/comentario", {
      body: { jobId: "editor-ia", texto: "Buen proceso" },
      headers,
    })).status, 400);
  }
  assert.equal((await call("/api/comunidad/comentario", { raw: " ".repeat(4097) })).status, 400);
  assert.equal((await read("comentario")).status, 405);
  assert.equal((await read("otra")).status, 404);
});

test("rechaza XSS, caracteres de control, groserías y patrones de inyección", async () => {
  const { post } = harness();
  for (const texto of [
    "<script>hola</script>", "＜b＞hola＜/b＞", "&lt;b&gt;hola", "onclick = ejemplo",
    "javascript:ejemplo", "data:text/plain,ejemplo", "hola\u0000", "hola\u200b",
    "PÉNDEJOOO", "qué m13rd4!", "PuuuTA", "gilipollas",
    "UNION SELECT nombre", "DROP TABLE ejemplo", "$ne ejemplo",
    "{{ ejemplo }}", "${ejemplo}", "../ejemplo", "ruta%2eejemplo",
  ]) {
    const result = await post("comentario", { jobId: "editor-ia", texto });
    assert.equal(result.status, 400, texto);
  }
});

test("normaliza Unicode, controla largo en puntos de código y rechaza duplicados", async () => {
  const { post, read, env } = harness();
  const comment = texto => post("comentario", { jobId: "editor-ia", texto });
  assert.equal((await comment(" ab ")).status, 400);
  assert.equal((await comment("🦜".repeat(181))).status, 400);
  assert.equal((await comment("🦜".repeat(180))).status, 201);
  const created = await comment("  Piñata y cafe\u0301 ");
  assert.equal(created.status, 201);
  assert.equal(created.data.comentario.texto, "Piñata y café");
  assert.equal((await comment("Piñata y café")).status, 409);
  assert.equal((await comment("Sí.")).status, 201);
  assert.equal((await comment("Otro comentario")).status, 429);
  const feed = await read("feed");
  assert.equal(feed.data.alias, created.data.comentario.alias);
  assert.equal(feed.data.comentarios.length, 3);
  assert.equal((await read("feed", 2)).data.alias === feed.data.alias, false);
  assert.ok([...env.COMUNIDAD_KV.entries.entries()].every(entry => !JSON.stringify(entry).includes("192.0.2.")));
  assert.ok([...env.COMUNIDAD_KV.entries.entries()].every(([key]) => !key.includes(":limite:")));
});

test("el feed pagina con cursor estable, aplica filtro de vacante y no cachea el alias", async () => {
  const { read, post } = harness();
  for (let i = 0; i < 7; i++) {
    const jobId = i < 6 ? "editor-ia" : "revisor-ia";
    assert.equal((await post("comentario", { jobId, texto: "Experiencia " + i }, i + 1)).status, 201);
  }
  const first = await read("feed?limit=5&jobId=editor-ia");
  const second = await read("feed?limit=5&jobId=editor-ia&cursor=" + first.data.cursor);
  assert.equal(first.headers.get("Cache-Control"), "no-store");
  assert.equal(first.headers.get("Access-Control-Allow-Origin"), null);
  assert.equal(first.data.comentarios.length, 5);
  assert.equal(second.data.comentarios.length, 1);
  assert.equal(second.data.cursor, null);
  const all = [...first.data.comentarios, ...second.data.comentarios];
  assert.equal(new Set(all.map(comment => comment.id)).size, 6);
  assert.ok(all.every(comment => comment.jobId === "editor-ia"));
});

test("un voto por visitante y destino incluso con reintentos concurrentes", async () => {
  const { read, post } = harness();
  const { data } = await post("comentario", { jobId: "editor-ia", texto: "Me respondieron" });
  for (const target of [{ tipo: "vacante", id: "editor-ia", valor: "vale" }, { tipo: "comentario", id: data.comentario.id, valor: "vale" }]) {
    const results = await Promise.all([post("voto", target), post("voto", target)]);
    assert.ok(results.every(result => result.status === 200));
    assert.equal((await post("voto", target, 2)).status, 200);
  }
  const feed = (await read("feed")).data;
  assert.equal(feed.vacantes[0].votos, 2);
  assert.equal(feed.vacantes[0].votosNo, 0);
  assert.equal(feed.vacantes[0].miVoto, "vale");
  assert.equal(feed.comentarios[0].votos, 2);
  assert.equal(feed.comentarios[0].votado, true);
  assert.equal(feed.comentarios[0].miVoto, "vale");
  assert.equal((await read("feed", 3)).data.comentarios[0].votado, false);
  assert.equal((await read("feed", 3)).data.comentarios[0].miVoto, null);
});

test("permite votar vale, no_vale, cambiar en ambos sentidos y deseleccionar sin doble conteo", async () => {
  const { read, post, env } = harness();
  const { data: { comentario } } = await post("comentario", { jobId: "editor-ia", texto: "Buena paga" });
  const targets = [
    { tipo: "vacante", id: "editor-ia" },
    { tipo: "comentario", id: comentario.id },
  ];
  for (const target of targets) {
    // Initial vale vote
    let res = await post("voto", { ...target, valor: "vale" }, 1);
    assert.equal(res.status, 200);
    assert.deepEqual(res.data, { votado: true, miVoto: "vale", votos: 1, votosNo: 0 });

    // Second voter votes no_vale
    res = await post("voto", { ...target, valor: "no_vale" }, 2);
    assert.deepEqual(res.data, { votado: false, miVoto: "no_vale", votos: 1, votosNo: 1 });

    // Guest 1 switches vale -> no_vale
    res = await post("voto", { ...target, valor: "no_vale" }, 1);
    assert.deepEqual(res.data, { votado: false, miVoto: "no_vale", votos: 0, votosNo: 2 });

    // Guest 1 switches no_vale -> vale
    res = await post("voto", { ...target, valor: "vale" }, 1);
    assert.deepEqual(res.data, { votado: true, miVoto: "vale", votos: 1, votosNo: 1 });

    // Guest 1 deselects vale
    res = await post("voto", { ...target, valor: "ninguno" }, 1);
    assert.deepEqual(res.data, { votado: false, miVoto: null, votos: 0, votosNo: 1 });

    // Guest 2 deselects no_vale
    res = await post("voto", { ...target, valor: "ninguno" }, 2);
    assert.deepEqual(res.data, { votado: false, miVoto: null, votos: 0, votosNo: 0 });
  }

  // Legacy KV entry without metadata.valor is treated as vale
  await env.COMUNIDAD_KV.put("comunidad:v1:voto:vacante:editor-ia:legacyvoter", "", {
    expirationTtl: 3600,
    metadata: { fecha: Date.now() },
  });
  const feed = (await read("feed")).data;
  const job = feed.vacantes.find(v => v.id === "editor-ia");
  assert.equal(job.votos, 1);
  assert.equal(job.votosNo, 0);
  assert.equal(job.miVoto, null);
});

test("tres reportes distintos ocultan el comentario de todas las vistas y quitan su actividad del podio", async () => {
  const { read, post } = harness();
  const { data: { comentario } } = await post("comentario", { jobId: "editor-ia", texto: "Experiencia revisable" });
  const target = { id: comentario.id };
  for (let i = 0; i < 3; i++) assert.equal((await post("reporte", target, 2)).data.oculto, false);
  assert.equal((await post("reporte", target, 3)).data.oculto, false);
  assert.equal((await read("feed")).data.comentarios.length, 1);
  assert.equal((await read("populares")).data.comentarios.length, 1);
  assert.equal((await read("podio")).data.vacantes.length, 1);
  assert.equal((await post("reporte", target, 4)).data.oculto, true);
  assert.equal((await read("feed")).data.comentarios.length, 0);
  assert.equal((await read("populares")).data.comentarios.length, 0);
  assert.equal((await read("podio")).data.vacantes.length, 0);
  assert.equal((await post("voto", { tipo: "comentario", ...target, valor: "vale" })).status, 400);
});

test("populares y podio combinan votos con actividad y decaimiento", async () => {
  const { read, post, env } = harness();
  const old = (await post("comentario", { jobId: "editor-ia", texto: "Comentario anterior" })).data.comentario;
  await post("voto", { tipo: "vacante", id: "editor-ia", valor: "vale" });
  await post("voto", { tipo: "vacante", id: "editor-ia", valor: "vale" }, 2);
  for (const { metadata } of env.COMUNIDAD_KV.entries.values()) {
    if (metadata) metadata.fecha -= 21 * 86400000;
  }
  const recent = (await post("comentario", { jobId: "revisor-ia", texto: "Comentario reciente" })).data.comentario;
  await post("voto", { tipo: "comentario", id: recent.id, valor: "vale" }, 2);
  await post("voto", { tipo: "vacante", id: "locutor-ia", valor: "vale" });
  await post("voto", { tipo: "vacante", id: "analista-ia", valor: "vale" });
  const popular = (await read("populares")).data;
  assert.equal(popular.vacantes[0].id, "revisor-ia");
  assert.equal(popular.vacantes.at(-1).id, "editor-ia");
  assert.deepEqual(popular.comentarios.map(row => row.id), [recent.id, old.id]);
  const podium = (await read("podio")).data;
  assert.deepEqual(podium.vacantes, popular.vacantes.slice(0, 3));
});

test("sin binding KV hay un 503 JSON y los activos existentes conservan sus cabeceras", async () => {
  const { read, call, env } = harness();
  delete env.COMUNIDAD_KV;
  const result = await read("feed");
  assert.equal(result.status, 503);
  assert.match(result.data.error, /almacenamiento/);
  assert.equal(result.headers.get("Cache-Control"), "no-store");
  const asset = await call("/api/vacantes.json");
  assert.equal(asset.status, 200);
  assert.equal(asset.headers.get("Access-Control-Allow-Origin"), "*");
  assert.equal(asset.headers.get("Cache-Control"), "public, max-age=3600");
  const embed = await call("/embed/");
  assert.equal(embed.headers.get("X-Frame-Options"), null);
});

test("redirige /blog y /blog/ con 301 hacia /guias/ sin afectar /guias/ ni assets /blog/*.jpg", async () => {
  const { call } = harness();
  for (const [from, expected] of [
    ["/blog", "https://trabajaia.example/guias/"],
    ["/blog/", "https://trabajaia.example/guias/"],
    ["/blog/?utm=1", "https://trabajaia.example/guias/?utm=1"],
  ]) {
    const res = await call(from);
    assert.equal(res.status, 301, from);
    assert.equal(res.headers.get("Location"), expected, from);
    assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff", from);
  }
  const guias = await call("/guias/");
  assert.equal(guias.status, 200);
  const img = await call("/blog/ejemplo.jpg");
  assert.equal(img.status, 200);
});
