import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { createHmac } from "node:crypto";
import worker from "../src/worker/_worker.js";

const env = {
  COMUNIDAD_IDENTIDAD: "test",
  COMUNIDAD_KV: { get: async () => null },
  ASSETS: { fetch: async () => new Response("html", { headers: { "Cache-Control": "public" } }) }
};
function request(path, cookie = "", method = "GET") {
  return worker.fetch(new Request("https://example.org" + path, { method, headers: { cookie } }), env);
}

test("sesión anterior, caché pública intacta, pista sin autoridad y cierre", async () => {
  const data = Buffer.from(JSON.stringify({ sub: "a", exp: Date.now() + 60000 })).toString("base64url");
  const sig = createHmac("sha256", "test").update(data).digest("base64url");
  const cookie = "trabajaia_cuenta=" + data + "." + sig;
  const hint = "__Host-trabajaia_session=1";
  for (const path of ["/", "/mi-cuenta/"]) {
    const headers = (await request(path, cookie)).headers;
    assert.match(headers.get("Set-Cookie"), /^__Host-trabajaia_session=1; Path=\/; Secure/);
    assert.match(headers.get("Cache-Control"), /private/);
    assert.equal((await request(path, "trabajaia_cuenta=%")).headers.get("Set-Cookie"), null);
  }
  for (const [path, value] of [["/", ""], ["/main.js", cookie], ["/", cookie + "; " + hint]]) {
    const headers = (await request(path, value)).headers;
    assert.equal(headers.get("Cache-Control"), "public");
    assert.equal(headers.get("Set-Cookie"), null);
  }
  assert.equal((await (await request("/api/cuenta", cookie)).json()).conectado, true);
  const stale = await request("/api/cuenta", hint);
  assert.equal((await stale.json()).conectado, false);
  assert.match(stale.headers.get("Set-Cookie"), /Max-Age=0/);
  const logout = await request("/api/cuenta/salir", cookie, "POST");
  assert.equal(logout.status, 200);
  const cleared = logout.headers.getSetCookie();
  assert.equal(cleared.length, 2);
  for (const value of cleared) assert.match(value, /Max-Age=0/);
});

test("muestreo estable entre páginas, incluso con almacenamiento bloqueado", () => {
  const src = readFileSync(new URL("../src/templates/main.js", import.meta.url), "utf8");
  const code = src.slice(src.indexOf("function initClickTracking"), src.indexOf("const calculator = document.querySelector", src.indexOf("function initClickTracking")));
  for (const draw of [0.09, 0.1, null]) {
    let stored = null, sent = 0, click;
    const sessionStorage = {
      getItem() { if (draw === null) throw Error(); return stored; },
      setItem(_, v) { stored = v; }
    };
    for (const n of [draw, 1 - draw]) {
      runInNewContext(code + "initClickTracking()", {
        document: { addEventListener(_, cb) { click = cb; } },
        sessionStorage, Math: { random: () => n }, URL, Blob, location: { pathname: "/" },
        navigator: { sendBeacon() { sent++; } }
      });
      click({target:{closest: () => ({href:"https://example.org"})}});
    }
    assert.equal(sent, draw === 0.09 ? 2 : 0);
  }
});

test("login con credencial de prueba entrega cookies separadas y restaura la cuenta", async t => {
  const pair = await crypto.subtle.generateKey({
    name: "RSASSA-PKCS1-v1_5", modulusLength: 2048,
    publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256"
  }, true, ["sign", "verify"]);
  const key = await crypto.subtle.exportKey("jwk", pair.publicKey);
  t.mock.method(globalThis, "fetch", async () => Response.json({keys: [{...key, kid: "fixture"}]}));
  const encode = obj => Buffer.from(JSON.stringify(obj)).toString("base64url");
  const client = readFileSync(new URL("../src/templates/mi-cuenta.js", import.meta.url), "utf8");
  const payload = {
    aud: client.match(/const GOOGLE_CLIENT_ID = "([^"]+)"/)[1],
    iss: "accounts.google.com", exp: Date.now()/1000 + 60, sub: "fixture", given_name: "Ana"
  };
  const data = encode({kid:"fixture",alg:"RS256"}) + "." + encode(payload);
  const signature = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", pair.privateKey, Buffer.from(data));
  const credential = data + "." + Buffer.from(signature).toString("base64url");
  const response = await worker.fetch(new Request("https://example.org/api/cuenta/google", {
    method: "POST", body: JSON.stringify({credential})
  }), {...env, COMUNIDAD_KV: {...env.COMUNIDAD_KV, put: async () => {}}});
  assert.equal(response.status, 200);
  const [session, hint] = response.headers.getSetCookie();
  assert.match(session, /^trabajaia_cuenta=.*HttpOnly; Secure/);
  assert.match(hint, /^__Host-trabajaia_session=1; Path=\/; Secure; SameSite=Lax; Max-Age=7776000$/);
  const account = await request("/api/cuenta", session.split(";")[0]);
  assert.equal((await account.json()).nombre, "Ana");
});

test("portada y Mi cuenta consultan solo con la pista exacta", () => {
  for (const file of ["index.html", "mi-cuenta.js"]) {
    const source = readFileSync(new URL("../src/templates/" + file, import.meta.url), "utf8");
    const start = source.indexOf("if (/(?:^|;\\s*)__Host-trabajaia_session");
    const end = source.indexOf(file === "index.html" ? "const _persistMesa" : "\n  }\n\n  if (window.TrabajaIACuenta)", start);
    assert.ok(start >= 0 && end > start);
    for (const cookie of ["", "other__Host-trabajaia_session=1", "__Host-trabajaia_session=10", "a=b; __Host-trabajaia_session=1"]) {
      const requests = [];
      runInNewContext(source.slice(start, end), {
        document: {cookie},
        fetch: async path => { requests.push(path); return {json: () => ({conectado:false})}; }
      });
      assert.deepEqual(requests, cookie.startsWith("a=b") ? ["/api/cuenta"] : []);
    }
  }
});
