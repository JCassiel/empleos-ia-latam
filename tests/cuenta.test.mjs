import test from "node:test";
import assert from "node:assert/strict";
import core from "../src/templates/cuenta-core.js";

test("generateAlias es determinístico, amigable y respeta género", () => {
  const a1 = core.generateAlias("seed-demo-1", 0);
  const a2 = core.generateAlias("seed-demo-1", 0);
  const a3 = core.generateAlias("seed-demo-1", 1);

  assert.equal(a1, a2);
  assert.notEqual(a1, a3);
  assert.match(a1, /^[A-ZÁÉÍÓÚÜÑa-záéíóúüñ]+[0-9]{2}$/);
  assert.equal(core.validateAlias(a1).ok, true);
});

test("validateAlias rechaza groserías, espacios y longitudes inválidas", () => {
  assert.equal(core.validateAlias("ab").ok, false);
  assert.equal(core.validateAlias("alias con espacio").ok, false);
  assert.equal(core.validateAlias("Pendejo99").ok, false);
  assert.equal(core.validateAlias("LagartijaTrabajadora21").ok, true);
});

test("buildAvatarData genera SVG determinístico con etiqueta accesible", () => {
  const av1 = core.buildAvatarData("LagartijaTrabajadora21", "seed-1");
  const av2 = core.buildAvatarData("LagartijaTrabajadora21", "seed-1");
  assert.equal(av1.svg, av2.svg);
  assert.equal(av1.label, "Avatar de LagartijaTrabajadora21");
  assert.match(av1.svg, /role="img"/);
  assert.match(av1.svg, /aria-label="Avatar de LagartijaTrabajadora21"/);
});

test("gamificación e idempotencia: no duplica puntos ni inventa racha", () => {
  const state = core.createEmptyState("seed-empty", "2026-12-24");
  const emptySummary = core.computeGamification(state, {}, {}, "2026-12-24");
  assert.equal(emptySummary.points, 0);
  assert.equal(emptySummary.level, 1);
  assert.equal(emptySummary.streak.current, 0);
  assert.equal(emptySummary.streak.best, 0);
  assert.equal(emptySummary.unlockedCount, 0);

  const mesa = {
    "rol-1": { status: "Guardada", updated: "2026-12-24", notes: "Revisar inglés" },
  };
  const changed1 = core.reconcileFromStorage(state, mesa, {}, "2026-12-24");
  assert.equal(changed1, true);
  const changed2 = core.reconcileFromStorage(state, mesa, {}, "2026-12-24");
  assert.equal(changed2, false);

  const summary1 = core.computeGamification(state, mesa, {}, "2026-12-24");
  assert.equal(summary1.points, 15); // 10 save + 5 note
  assert.equal(summary1.streak.current, 1);
  assert.equal(summary1.badges.find((b) => b.id === "primera_guardada")?.unlocked, true);

  // Al marcar como Postulado se suma +25 sin duplicar save/note
  mesa["rol-1"].status = "Postulado";
  core.reconcileFromStorage(state, mesa, { "rol-1": "2026-12-24" }, "2026-12-24");
  const summary2 = core.computeGamification(state, mesa, { "rol-1": "2026-12-24" }, "2026-12-24");
  assert.equal(summary2.points, 40); // 10 + 5 + 25
  assert.equal(summary2.level, 2); // >= 35
  assert.equal(summary2.badges.find((b) => b.id === "primera_postulacion")?.unlocked, true);
});

test("computeStreak calcula rachas consecutivas y detecta racha rota", () => {
  const events = {
    a: { type: "save", jobId: "1", pts: 10, date: "2026-12-22" },
    b: { type: "save", jobId: "2", pts: 10, date: "2026-12-23" },
    c: { type: "apply", jobId: "2", pts: 25, date: "2026-12-24" },
  };
  const active = core.computeStreak(events, "2026-12-24");
  assert.equal(active.current, 3);
  assert.equal(active.best, 3);

  const broken = core.computeStreak(events, "2026-12-27");
  assert.equal(broken.current, 0);
  assert.equal(broken.best, 3);
});

test("mergeAccountState combina local y Google sin perder vacantes ni duplicar puntos", () => {
  const localAccount = core.createEmptyState("seed-local", "2026-12-20");
  const localMesa = {
    "rol-a": { status: "Guardada", updated: "2026-12-23", notes: "Nota local" },
    "rol-b": { status: "Postulado", updated: "2026-12-24", notes: "" },
  };
  core.reconcileFromStorage(localAccount, localMesa, { "rol-b": "2026-12-24" }, "2026-12-24");

  const remoteProfile = {
    alias: "CapibaraRemoto42",
    customAlias: true,
    nonce: 2,
    firstConnectedAt: "2026-12-10",
    events: {
      "save:rol-a": { type: "save", jobId: "rol-a", pts: 10, date: "2026-12-20" },
      "save:rol-c": { type: "save", jobId: "rol-c", pts: 10, date: "2026-12-21" },
    },
  };
  const remoteMesa = {
    "rol-a": { status: "En evaluación", updated: "2026-12-24", notes: "" },
    "rol-c": { status: "Guardada", updated: "2026-12-21", notes: "Remota" },
  };

  const merged = core.mergeAccountState(localAccount, remoteProfile, localMesa, remoteMesa, { "rol-b": "2026-12-24" });

  assert.equal(merged.account.alias, "CapibaraRemoto42");
  assert.equal(merged.account.firstConnectedAt, "2026-12-10");
  assert.equal(merged.account.localFirstSeenAt, "2026-12-20");
  assert.equal(Object.keys(merged.mesa).length, 3);
  assert.equal(merged.mesa["rol-a"].status, "En evaluación");
  assert.equal(merged.mesa["rol-a"].notes, "Nota local");
  assert.equal(merged.mesa["rol-b"].status, "Postulado");
  assert.equal(merged.mesa["rol-c"].status, "Guardada");
  assert.equal(Object.keys(merged.postulaciones).length, 2);

  // save:rol-a no debe duplicarse
  const saveEvents = Object.keys(merged.account.events).filter((k) => k === "save:rol-a");
  assert.equal(saveEvents.length, 1);
});
