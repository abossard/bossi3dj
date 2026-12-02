import { test } from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_SCALES,
  createScaler,
  parseScaleConfig,
  scaleDimensions,
} from "../runtime/post/scaler.js";

// Deterministic PRNG for noise tests.
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Simulate closed-loop GPU load with configurable measurement lag (e.g. 2-frame timestamp latency).
function runClosedLoop(scaler, frames, loadAtFullResFn, lagFrames = 2) {
  const queue = [];
  const history = [];
  for (let i = 0; i < frames; i++) {
    const activeScale = scaler.scale;
    const baseMs = loadAtFullResFn(i, activeScale);
    // Fragment-bound workload scales roughly quadratically with resolution plus small fixed overhead.
    const measured = 1.0 + Math.max(0, baseMs - 1.0) * activeScale * activeScale;
    queue.push(measured);
    const delivered = queue.length > lagFrames ? queue.shift() : queue[0];
    const nextScale = scaler.update(delivered);
    history.push(nextScale);
  }
  return history;
}

const queryCases = [
  ["default unlocks at 1.0", "", false, 1.0, null],
  ["still locks at 1.0", "?still=1&t=5", true, 1.0, null],
  ["fixed locks at 1.0", "?fixed=1", true, 1.0, null],
  ["still with explicit scale override", "?still=1&scale=0.75", true, 0.75, null],
  ["fixed with explicit scale override", "?fixed=1&scale=0.5", true, 0.5, null],
  ["explicit scale locks live mode", "?scale=0.625", true, 0.625, null],
  ["scale clamps below 0.5", "?still=1&scale=0.2", true, 0.5, null],
  ["scale clamps above 1.0", "?fixed=1&scale=1.8", true, 1.0, null],
  ["custom budget parsed", "?budget=6.5", false, 1.0, 6.5],
];
for (const [label, search, wantLocked, wantScale, wantBudget] of queryCases) {
  test(`parseScaleConfig: ${label}`, () => {
    const cfg = parseScaleConfig(search);
    assert.equal(cfg.locked, wantLocked);
    assert.equal(cfg.initialScale, wantScale);
    assert.equal(cfg.budgetMs, wantBudget);
  });
}

const dimCases = [
  ["1.0 exact 1080p", 1920, 1080, 1.0, 1920, 1080],
  ["0.75 exact", 1920, 1080, 0.75, 1440, 810],
  ["0.5 exact", 1920, 1080, 0.5, 960, 540],
  ["0.625 even rounded", 1920, 1080, 0.625, 1200, 676],
  ["0.875 even rounded", 1920, 1080, 0.875, 1680, 946],
];
for (const [label, w, h, s, wantW, wantH] of dimCases) {
  test(`scaleDimensions: ${label}`, () => {
    const d = scaleDimensions(w, h, s);
    assert.equal(d.width, wantW);
    assert.equal(d.height, wantH);
    assert.equal(d.width % 2, 0);
    assert.equal(d.height % 2, 0);
  });
}

const stepUpCases = [
  ["moderate overload drops one step", 9.5, 8.0, 0.875],
  ["heavy overload drops to 0.75", 12.5, 8.0, 0.75],
  ["extreme overload hits 0.5 floor", 35.0, 8.0, 0.5],
  ["tighter readback budget drops further", 10.5, 6.0, 0.625],
];
for (const [label, fullLoadMs, budgetMs, wantScale] of stepUpCases) {
  test(`load step up (2-frame lag): ${label}`, () => {
    const s = createScaler({ budgetMs });
    // Warm up cleanly under budget.
    runClosedLoop(s, 20, () => 3.0, 2);
    assert.equal(s.scale, 1.0);
    // Step load up and settle with 2-frame measurement lag.
    const hist = runClosedLoop(s, 80, () => fullLoadMs, 2);
    assert.equal(s.scale, wantScale);
    // Confirm no overshoot below the settled scale (lag blackout prevents double-drops).
    assert.equal(Math.min(...hist), wantScale);
  });
}

test("asymmetric speed: drop is fast, recovery is slow and reaches 1.0 cleanly", () => {
  const s = createScaler({ budgetMs: 8.0 });
  runClosedLoop(s, 15, () => 3.0, 2);

  // Sudden spike to 14 ms full-res load.
  const dropHist = runClosedLoop(s, 40, () => 14.0, 2);
  const firstDropFrame = dropHist.findIndex((v) => v < 1.0);
  assert.ok(firstDropFrame >= 0 && firstDropFrame <= 10, `expected fast drop <= 10 frames, got ${firstDropFrame}`);
  const settledLow = s.scale;
  assert.ok(settledLow <= 0.75);

  // Load falls back to 3.0 ms: should NOT jump up on a brief 10-frame dip.
  runClosedLoop(s, 10, () => 3.0, 2);
  assert.equal(s.scale, settledLow, "brief dip must not trigger premature recovery");

  // Sustained low load recovers all the way back to 1.0.
  const recHist = runClosedLoop(s, 200, () => 3.0, 2);
  assert.equal(s.scale, 1.0);
  const firstRecoverFrame = recHist.findIndex((v) => v > settledLow);
  assert.ok(firstRecoverFrame > firstDropFrame, "recovery must be slower than drop");
});

const noiseCases = [
  ["alternating +-2 ms at budget (from 1.0)", 1.0, (i) => 8.0 + (i % 2 === 0 ? 2.0 : -2.0)],
  ["random +-2 ms uniform at budget (from 1.0)", 1.0, (() => { const r = mulberry32(42); return () => 8.0 + (r() * 4.0 - 2.0); })()],
  ["random +-2 ms uniform just below budget (from 1.0)", 1.0, (() => { const r = mulberry32(99); return () => 7.4 + (r() * 4.0 - 2.0); })()],
  ["random +-2 ms uniform at recover threshold (from 0.75)", 0.75, (() => { const r = mulberry32(7); return () => 8.5 + (r() * 4.0 - 2.0); })()],
];
for (const [label, startScale, sampleFn] of noiseCases) {
  test(`noise immunity (+-2 ms, zero oscillation): ${label}`, () => {
    const s = createScaler({ budgetMs: 8.0, initialScale: startScale });
    const hist = runClosedLoop(s, 300, sampleFn, 2);
    // Count direction reversals (up after down, or down after up).
    let reversals = 0;
    let prevDir = 0;
    for (let i = 1; i < hist.length; i++) {
      const d = Math.sign(hist[i] - hist[i - 1]);
      if (d !== 0) {
        if (prevDir !== 0 && d !== prevDir) reversals += 1;
        prevDir = d;
      }
    }
    assert.equal(reversals, 0, `oscillation detected: ${reversals} reversals`);
    assert.ok(s.transitions <= 1, `expected <= 1 settle step, got ${s.transitions}`);
  });
}

test("2-frame measurement lag: single-step overload does not double-drop", () => {
  // Full-res load 9.4 ms -> at 0.875 load becomes 1 + 8.4 * 0.7656 = 7.43 ms (< 8.0 ms budget).
  // Without lag blackout, the 2 stale 9.4 ms frames after dropping would falsely trigger a second drop to 0.75.
  const s = createScaler({ budgetMs: 8.0, lagFrames: 3 });
  runClosedLoop(s, 15, () => 4.0, 2);
  const hist = runClosedLoop(s, 80, () => 9.4, 2);
  assert.equal(s.scale, 0.875);
  assert.equal(Math.min(...hist), 0.875);
  assert.equal(s.transitions, 1);
});

const lockCases = [
  ["still mode ignores overload", { locked: true, initialScale: 1.0 }, 1.0],
  ["fixed mode with custom scale", { locked: true, initialScale: 0.75 }, 0.75],
  ["still mode with non-ladder scale", { locked: true, initialScale: 0.68 }, 0.68],
];
for (const [label, opts, want] of lockCases) {
  test(`scale lock: ${label}`, () => {
    const s = createScaler(opts);
    for (let i = 0; i < 60; i++) {
      assert.equal(s.update(40.0), want);
    }
    for (let i = 0; i < 60; i++) {
      assert.equal(s.update(0.5), want);
    }
    assert.equal(s.transitions, 0);
  });
}

test("frame-interval fallback drops on missed 60 Hz vsync and recovers when steady", () => {
  const s = createScaler({ metric: "frame", budgetMs: 17.5 });
  for (let i = 0; i < 20; i++) s.update(16.67);
  assert.equal(s.scale, 1.0);
  for (let i = 0; i < 20; i++) s.update(24.0);
  assert.ok(s.scale < 1.0, `expected drop under 24 ms frame interval, got ${s.scale}`);
  for (let i = 0; i < 150; i++) s.update(16.67);
  assert.equal(s.scale, 1.0);
});

test("non-finite and negative samples are ignored without mutating scale", () => {
  const s = createScaler({ budgetMs: 8.0 });
  for (const bad of [NaN, Infinity, -Infinity, -5, null, undefined]) {
    assert.equal(s.update(bad), DEFAULT_SCALES[DEFAULT_SCALES.length - 1]);
  }
  assert.equal(s.transitions, 0);
});
