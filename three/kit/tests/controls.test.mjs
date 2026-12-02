import { test } from "node:test";
import assert from "node:assert/strict";
import { createControls } from "../runtime/controls.js";

const ROWS = [
  { name: "level", address: "/vj/level", kind: "float", min: 0, max: 1, default: 0.5 },
  { name: "cam", address: "/vj/cam", kind: "int", min: 0, max: 11, default: 0 },
  { name: "shock", address: "/vj/shock", kind: "trigger", min: 0, max: 1.5, default: 0 },
  { name: "takeover", address: "/vj/takeover", kind: "float", min: 0, max: 1, default: 0.33 },
];
const msg = (addr, v) => ({ addr, args: [v] });

const cleaning = [
  ["in range", "/vj/level", 0.25, "level", 0.25],
  ["above max clamps", "/vj/level", 7, "level", 1],
  ["below min clamps", "/vj/level", -2, "level", 0],
  ["NaN is dropped", "/vj/level", NaN, "level", 0.5],
  ["Infinity is dropped", "/vj/level", Infinity, "level", 0.5],
  ["string is dropped", "/vj/level", "x", "level", 0.5],
  ["bool true is 1", "/vj/level", true, "level", 1],
  ["int rounds", "/vj/cam", 3.6, "cam", 4],
  ["int clamps", "/vj/cam", 42, "cam", 11],
  ["unknown address ignored", "/vj/nope", 1, "level", 0.5],
];
for (const [label, addr, v, name, want] of cleaning) {
  test(`clean: ${label}`, () => {
    const k = createControls(ROWS);
    k.apply([msg(addr, v)], 0);
    assert.equal(k.c[name], want);
  });
}

const edges = [
  ["one pulse inside a frame", [1, 0], 1, 1],
  ["two pulses inside a frame", [1, 0, 0.7, 0], 2, 1],
  ["peak is the largest edge", [0.6, 0, 1.5, 0], 2, 1.5],
  ["below 0.5 is no edge", [0.4, 0, 0.001, 0], 0, 0],
  ["0.5 is an edge", [0.5, 0], 1, 0.5],
  ["dip below 0.5 rearms", [1, 0.3, 1], 2, 1],
  ["held high is one edge", [1, 1, 1], 1, 1],
  ["zeros are no edge", [0, 0], 0, 0],
  ["clamped peak", [9, 0], 1, 1.5],
];
for (const [label, values, wantHits, wantPeak] of edges) {
  test(`trigger: ${label}`, () => {
    const k = createControls(ROWS);
    k.apply(values.map((v) => msg("/vj/shock", v)), 0);
    assert.equal(k.hits.shock, wantHits);
    assert.equal(k.peak.shock, wantPeak);
  });
}

test("trigger: edges reset each frame, a high value carried over is no new edge", () => {
  const k = createControls(ROWS);
  k.apply([msg("/vj/shock", 1)], 0);
  k.apply([msg("/vj/shock", 1)], 0.016);
  assert.equal(k.hits.shock, 0);
  assert.equal(k.peak.shock, 0);
});

// [label, steps], each step [time, action, arg, wantLevel, wantSource]; takeover 0.1 = 6 s pause.
const takeover = [
  ["default before any value", [[0, "osc", null, 0.5, "default"]]],
  ["osc applies", [[0, "osc", 0.2, 0.2, "osc"]]],
  ["page claims, music kept", [[0, "touch", 0.9, 0.9, "page"], [1, "osc", 0.1, 0.9, "page"]]],
  ["music returns after the pause", [[0, "touch", 0.9, 0.9, "page"], [1, "osc", 0.1, 0.9, "page"], [6.5, "osc", null, 0.1, "osc"]]],
  ["a new touch restarts the pause", [[0, "touch", 0.9, 0.9, "page"], [5, "touch", 0.8, 0.8, "page"], [5.5, "osc", 0.1, 0.8, "page"], [10, "osc", null, 0.8, "page"], [11.1, "osc", null, 0.1, "osc"]]],
  ["hold outlasts the pause", [[0, "hold", true, 0.5, "page"], [1, "osc", 0.3, 0.5, "page"], [100, "osc", null, 0.5, "page"]]],
  ["release returns the music", [[0, "hold", true, 0.5, "page"], [1, "osc", 0.3, 0.5, "page"], [100, "hold", false, 0.3, "osc"]]],
];
for (const [label, steps] of takeover) {
  test(`takeover: ${label}`, () => {
    const k = createControls(ROWS);
    k.apply([msg("/vj/takeover", 0.1)], 0);
    for (const [t, action, arg, wantLevel, wantSource] of steps) {
      if (action === "touch") k.touch("level", arg, t);
      if (action === "hold") k.hold("level", arg, t);
      k.apply(action === "osc" && arg !== null ? [msg("/vj/level", arg)] : [], t);
      assert.equal(k.c.level, wantLevel, `t=${t}`);
      assert.equal(k.source.level, wantSource, `t=${t}`);
    }
  });
}

test("takeover: triggers always pass while a row is touched", () => {
  const k = createControls(ROWS);
  k.touch("level", 1, 0);
  k.apply([msg("/vj/shock", 1)], 0.1);
  assert.equal(k.hits.shock, 1);
});

test("release: hold(false) deletes touched so later /vj/takeover increase never resurrects row", () => {
  const k = createControls(ROWS);
  k.apply([msg("/vj/takeover", 0.1)], 0); // 6 s pause
  k.apply([
    { op: "hold", addr: "/vj/level", on: true },
    { op: "set", addr: "/vj/level", value: 0.9 },
  ], 10);
  assert.equal(k.c.level, 0.9);
  assert.equal(k.source.level, "page");
  // Release at t=10 when no OSC arrived while held, then immediately raise takeover to 60 s.
  k.apply([
    { op: "hold", addr: "/vj/level", on: false },
    msg("/vj/takeover", 1.0),
    msg("/vj/level", 0.25),
  ], 10.1);
  assert.equal(k.remaining("level", 10.1), 0);
  assert.equal(k.c.level, 0.25);
  assert.equal(k.source.level, "osc");
});

const fireCases = [
  ["rapid double page fire in one frame", [{ op: "fire", addr: "/vj/shock", strength: 1.0 }, { op: "fire", addr: "/vj/shock", strength: 1.4 }], 2, 1.4, 2],
  ["page fire after stuck-high OSC 1", [msg("/vj/shock", 1.0), { op: "fire", addr: "/vj/shock", strength: 0.9 }], 2, 1.0, 2],
  ["interleaved OSC and page fires", [msg("/vj/shock", 1), msg("/vj/shock", 0), { op: "fire", addr: "/vj/shock", strength: 1.2 }, msg("/vj/shock", 0.8), msg("/vj/shock", 0)], 3, 1.2, 3],
];
for (const [label, events, wantHits, wantPeak, wantTotal] of fireCases) {
  test(`fire: ${label}`, () => {
    const k = createControls(ROWS);
    k.apply(events, 1.0);
    assert.equal(k.hits.shock, wantHits);
    assert.equal(k.peak.shock, wantPeak);
    assert.equal(k.hitsTotal.shock, wantTotal);
    assert.equal(k.c.shock, 0);
    // Next frame: per-frame hits reset, cumulative hitsTotal and lastPeak preserved.
    k.apply([], 1.016);
    assert.equal(k.hits.shock, 0);
    assert.equal(k.peak.shock, 0);
    assert.equal(k.hitsTotal.shock, wantTotal);
    assert.equal(k.lastPeak.shock, wantPeak);
    const snap = k.snapshot(1.016);
    assert.equal(snap["/vj/shock"].hits_total, wantTotal);
    assert.equal(snap["/vj/shock"].last_peak, wantPeak);
  });
}

test("ordered stream: interleaved OSC, set, hold, release apply in arrival order", () => {
  const k = createControls(ROWS);
  k.apply([msg("/vj/takeover", 0.5)], 0); // 30 s pause
  k.apply([
    msg("/vj/level", 0.2),
    { op: "set", addr: "/vj/level", value: 0.85 },
    msg("/vj/level", 0.35), // buffered as music while page owns it
  ], 1.0);
  assert.equal(k.c.level, 0.85);
  assert.equal(k.source.level, "page");
  assert.ok(k.remaining("level", 1.0) > 29.0);

  // Release restores buffered 0.35 immediately, then later OSC 0.4 applies cleanly.
  k.apply([
    { op: "hold", addr: "/vj/level", on: false },
    msg("/vj/level", 0.4),
  ], 2.0);
  assert.equal(k.c.level, 0.4);
  assert.equal(k.source.level, "osc");
  assert.equal(k.remaining("level", 2.0), 0);
});

test("defaults: resets values and holds while keeping hitsTotal monotonic", () => {
  const k = createControls(ROWS);
  k.apply([
    { op: "set", addr: "/vj/level", value: 0.9, hold: true },
    { op: "fire", addr: "/vj/shock", strength: 1.1 },
  ], 1.0);
  assert.equal(k.hitsTotal.shock, 1);
  k.apply([{ op: "defaults" }], 2.0);
  assert.equal(k.c.level, 0.5);
  assert.equal(k.source.level, "default");
  assert.equal(k.held.level, undefined);
  assert.equal(k.hitsTotal.shock, 1);
});
