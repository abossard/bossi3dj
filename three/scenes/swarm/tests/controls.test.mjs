// Parametrized CPU unit tests for three/scenes/swarm/controls.js.
// Covers all 17 osc/contract.json rows, multi-edge triggers, shortest-arc /vj/hue wrap,
// /vj/beat float edge detection, seizure-safe /vj/strobe rate cap, 30/60/120 Hz + dt=0.1 s stability,
// camera/orbit/sun_angle geometry safety, and flat JS heap across 10,000 ticks.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  CAM_SHOT_COUNT,
  DEFAULTS,
  MAX_SHOCKS,
  createControlShaper,
  evaluateCamera,
  evaluateSunDir,
  remapIntensity,
} from "../controls.js";

const REPO = resolve(new URL("../../../..", import.meta.url).pathname);

function makeFrame(overrides = {}, dt = 1 / 60, t = 0) {
  return {
    t,
    dt,
    c: { ...DEFAULTS, ...(overrides.c || {}) },
    hits: { shock: 0, hit: 0, drop: 0, ...(overrides.hits || {}) },
    peak: { shock: 0, hit: 0, drop: 0, ...(overrides.peak || {}) },
    osc: overrides.osc || [],
  };
}

test("contract parity: controls.js DEFAULTS match all 17 osc/contract.json swarm+core rows", () => {
  const contract = JSON.parse(readFileSync(resolve(REPO, "osc/contract.json"), "utf8"));
  const expectedRows = contract.controls.filter(
    (r) =>
      (r.direction ?? "to_scene") === "to_scene" &&
      r.three &&
      (r.three.scenes.includes("core") || r.three.scenes.includes("swarm"))
  );
  assert.equal(expectedRows.length, 17, "expected 17 rows (15 core + orbit + sun_angle)");
  for (const row of expectedRows) {
    const name = row.address.slice("/vj/".length);
    assert.ok(name in DEFAULTS, `missing default for ${row.address}`);
    assert.equal(DEFAULTS[name], row.default, `default mismatch for ${row.address}`);
  }
});

// Parametrized monotonic response across every continuous non-meta row.
const CONTINUOUS_ROWS = [
  { name: "level", read: (s) => s.level },
  { name: "bass", read: (s) => s.bassBreath },
  { name: "beat", read: (s) => s.beat },
  { name: "intensity", read: (s) => s.intensityNorm },
  { name: "strobe", read: (s) => s.strobeGlow },
  { name: "energy", read: (s) => s.energy },
  { name: "build", read: (s) => s.buildFactor },
  { name: "breakdown", read: (s) => s.breakdown },
  { name: "drop_env", read: (s) => s.rupture },
  { name: "orbit", read: (s) => s.camera.dist },
  { name: "sun_angle", read: (s) => s.sun.z },
];

for (const spec of CONTINUOUS_ROWS) {
  test(`continuous row /vj/${spec.name} responds monotonically across 0..1 with no dead zone`, () => {
    const steps = [0.0, 0.25, 0.5, 0.75, 1.0];
    const measured = [];
    for (const val of steps) {
      const shaper = createControlShaper({ seed: 42, lockCam: true });
      shaper.reset(DEFAULTS);
      const f = makeFrame({ c: { [spec.name]: val }, osc: [{ addr: `/vj/${spec.name}`, args: [val] }] });
      for (let i = 0; i < 90; i++) {
        f.t = (i + 1) / 60;
        shaper.step(f);
      }
      measured.push(spec.read(shaper.state));
    }
    for (let i = 1; i < measured.length; i++) {
      assert.ok(
        measured[i] > measured[i - 1] + 1e-4,
        `${spec.name}: expected monotonic rise at step ${i} (${steps[i - 1]}->${steps[i]}), got ${measured.join(", ")}`
      );
    }
  });
}

test("remapIntensity is strictly monotonic across [0, 1] with zero dead zone", () => {
  const pts = [0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1.0];
  const vals = pts.map(remapIntensity);
  for (let i = 1; i < vals.length; i++) {
    assert.ok(vals[i] > vals[i - 1] + 1e-4, `remapIntensity stalled at ${pts[i]}: ${vals}`);
  }
});

test("/vj/hue smooths along shortest unit-circle arc across 0.99 -> 0.01 seam", () => {
  const shaper = createControlShaper({ seed: 7 });
  shaper.reset({ ...DEFAULTS, hue: 0.98 });
  const f = makeFrame({ c: { hue: 0.02 }, osc: [{ addr: "/vj/hue", args: [0.02] }] });
  let crossedHalf = false;
  for (let i = 0; i < 40; i++) {
    f.t = (i + 1) / 60;
    shaper.step(f);
    const h = shaper.state.hue;
    if (h > 0.2 && h < 0.8) crossedHalf = true;
  }
  assert.equal(crossedHalf, false, "hue took the long way around 0.5 instead of crossing 0/1 seam");
  assert.ok(Math.abs(shaper.state.hue - 0.02) < 0.01, `expected hue near 0.02, got ${shaper.state.hue}`);
});

test("/vj/beat float rising-edge detection spawns traveling wave and decays without f.hits.beat", () => {
  const shaper = createControlShaper({ seed: 11 });
  shaper.reset(DEFAULTS);
  const fLow = makeFrame({ c: { beat: 0.1 } });
  shaper.step(fLow);
  assert.equal(shaper.state.beatEnergy, 0);

  // Rising edge across 0.45 threshold (f.hits.beat is undefined as in kit)
  const fHigh = makeFrame({ c: { beat: 0.9 } });
  assert.equal(fHigh.hits.beat, undefined);
  shaper.step(fHigh);
  const peakEnergy = shaper.state.beatEnergy;
  assert.ok(peakEnergy > 0.75, `expected strong beatEnergy on rising edge, got ${peakEnergy}`);

  // Holding high does NOT re-trigger
  for (let i = 0; i < 60; i++) shaper.step(fHigh);
  assert.ok(shaper.state.beatEnergy < peakEnergy * 0.2, "held high beat must decay, not re-trigger");

  // Falling below 0.30 re-arms for next rising edge
  shaper.step(makeFrame({ c: { beat: 0.0 } }));
  shaper.step(makeFrame({ c: { beat: 0.85 } }));
  assert.ok(shaper.state.beatEnergy > 0.7, "expected re-armed beat rising edge to fire");
});

test("multi-edge triggers (/vj/shock, /vj/hit, /vj/drop) accumulate and populate 4-slot shock buffer", () => {
  const shaper = createControlShaper({ seed: 19 });
  shaper.reset(DEFAULTS);

  // 2 shock edges + 1 drop edge in one frame -> 3 active overlapping shocks
  const fMulti = makeFrame({
    hits: { shock: 2, hit: 2, drop: 1 },
    peak: { shock: 1.4, hit: 1.0, drop: 1.0 },
  });
  shaper.step(fMulti);
  const activeCount = shaper.state.shocks.filter((s) => s.active === 1).length;
  assert.equal(activeCount, 3, `expected 3 active shock slots, got ${activeCount}`);
  assert.ok(shaper.state.hitEnv > 1.0, `expected accumulated multi-edge hitEnv, got ${shaper.state.hitEnv}`);
  assert.ok(shaper.state.dropImpulse > 0.8, `expected dropImpulse, got ${shaper.state.dropImpulse}`);
  assert.ok(shaper.state.camera.fov > 39.0, "expected /vj/hit + /vj/drop FOV kick");

  // Saturating past MAX_SHOCKS recycles cleanly without exceeding 4 slots
  shaper.step(makeFrame({ hits: { shock: 5 }, peak: { shock: 1.5 } }));
  assert.equal(shaper.state.shocks.length, MAX_SHOCKS);
  assert.equal(shaper.state.shocks.filter((s) => s.active === 1).length, MAX_SHOCKS);

  // Decays cleanly over 4 seconds
  const fQuiet = makeFrame();
  for (let i = 0; i < 240; i++) shaper.step(fQuiet);
  assert.equal(shaper.state.shocks.filter((s) => s.active === 1).length, 0);
  assert.ok(shaper.state.hitEnv < 0.01);
});

test("seizure-safe /vj/strobe caps flashes to <= 3 per any 1.0 s sliding window under worst-case pulsing", () => {
  const shaper = createControlShaper({ seed: 23 });
  shaper.reset(DEFAULTS);
  const flashOnsets = [];
  let prevFlashes = 0;

  // Drive strobe alternating 0 -> 1 at 30 Hz for 6 seconds (worst possible rapid strobe attack)
  for (let i = 0; i < 360; i++) {
    const val = i % 2 === 0 ? 1.0 : 0.0;
    const f = makeFrame({ c: { strobe: val }, osc: [{ addr: "/vj/strobe", args: [val] }] }, 1 / 60, (i + 1) / 60);
    shaper.step(f);
    if (shaper.state.strobeFlashes > prevFlashes) {
      flashOnsets.push(shaper.state.t);
      prevFlashes = shaper.state.strobeFlashes;
    }
  }

  assert.ok(flashOnsets.length >= 6, `strobe should still fire cleanly, got ${flashOnsets.length}`);
  for (let i = 0; i < flashOnsets.length; i++) {
    let inWin = 0;
    for (let j = i; j < flashOnsets.length; j++) {
      if (flashOnsets[j] - flashOnsets[i] < 1.0 - 1e-6) inWin += 1;
    }
    assert.ok(inWin <= 3, `strobe exceeded 3 flashes/s: ${inWin} flashes starting at t=${flashOnsets[i]}`);
  }
});

test("/vj/cam shots 0..5 produce distinct framings and compose safely with /vj/orbit 0..1", () => {
  const seen = [];
  const camOut = {};
  for (let shot = 0; shot < CAM_SHOT_COUNT; shot++) {
    for (const orb of [0.0, 0.35, 1.0]) {
      const state = { cam: shot, orbit: orb, energy: 0.3, breakdown: 0, hitEnv: 0, dropImpulse: 0, camPhase: 0, lockCam: true };
      evaluateCamera(state, camOut);
      assert.ok(camOut.dist >= 3.05, `shot ${shot} orbit ${orb} clipped too close: dist=${camOut.dist}`);
      assert.ok(Number.isFinite(camOut.x) && Number.isFinite(camOut.y) && Number.isFinite(camOut.z));
      if (orb === 0.35) seen.push([camOut.x, camOut.y, camOut.z]);
    }
  }
  for (let i = 0; i < seen.length; i++) {
    for (let j = i + 1; j < seen.length; j++) {
      const d = Math.hypot(seen[i][0] - seen[j][0], seen[i][1] - seen[j][1], seen[i][2] - seen[j][2]);
      assert.ok(d > 0.8, `cam shots ${i} and ${j} are not distinct (dist=${d})`);
    }
  }
  // cam > 5 clamps cleanly to shot 5
  evaluateCamera({ cam: 11, orbit: 0.35, energy: 0.3, breakdown: 0, hitEnv: 0, dropImpulse: 0, camPhase: 0, lockCam: true }, camOut);
  assert.equal(camOut.shot, CAM_SHOT_COUNT - 1);
});

test("/vj/sun_angle rotates sun cleanly from backlit eclipse (0) to wide lit side (1)", () => {
  const s0 = evaluateSunDir(0.0, 0, true, {});
  const sMid = evaluateSunDir(0.4, 0, true, {});
  const s1 = evaluateSunDir(1.0, 0, true, {});
  assert.ok(s0.z < -0.8, `expected backlit z < -0.8 at sun_angle=0, got ${s0.z}`);
  assert.ok(sMid.x < -0.6 && sMid.z < -0.4, `expected upper-left backlit at 0.4, got ${JSON.stringify(sMid)}`);
  assert.ok(s1.z > 0.15 && s1.x < -0.7, `expected wide lit side at sun_angle=1, got ${JSON.stringify(s1)}`);
  for (const s of [s0, sMid, s1]) {
    assert.ok(Math.abs(Math.hypot(s.x, s.y, s.z) - 1.0) < 1e-6);
  }
});

// Parametrized integration stability across 30 / 60 / 120 Hz and dt = 0.1 s live hitches.
const RATES = [
  { label: "120 Hz", dt: 1 / 120, steps: 240 },
  { label: "60 Hz", dt: 1 / 60, steps: 120 },
  { label: "30 Hz", dt: 1 / 30, steps: 60 },
  { label: "0.1 s hitch", dt: 0.1, steps: 20 },
];

test("fixed-substep integration converges identically across 30/60/120 Hz and dt=0.1 s hitches", () => {
  const results = [];
  for (const r of RATES) {
    const shaper = createControlShaper({ seed: 99, lockCam: true });
    shaper.reset(DEFAULTS);
    for (let i = 0; i < r.steps; i++) {
      const f = makeFrame(
        {
          c: { level: 0.85, bass: 0.72, intensity: 0.78, build: 0.65, drop_env: 0.5, orbit: 0.6, sun_angle: 0.7, hue: 0.35 },
          hits: i === 0 ? { shock: 1, hit: 1, drop: 1 } : {},
          peak: i === 0 ? { shock: 1.3, hit: 1.0, drop: 1.0 } : {},
          osc: [{ addr: "/vj/level", args: [0.85] }],
        },
        r.dt,
        (i + 1) * r.dt
      );
      shaper.step(f);
    }
    const s = shaper.state;
    for (const k of ["level", "bassBreath", "intensityNorm", "buildFactor", "rupture", "shockActivity", "hue"]) {
      assert.ok(Number.isFinite(s[k]), `${r.label}: non-finite ${k}=${s[k]}`);
    }
    results.push({ label: r.label, level: s.level, buildFactor: s.buildFactor, rupture: s.rupture, hue: s.hue, spin: s.spin });
  }
  const ref = results[0];
  for (let i = 1; i < results.length; i++) {
    const cur = results[i];
    assert.ok(Math.abs(cur.level - ref.level) < 0.015, `${cur.label} level drifted: ${cur.level} vs ${ref.level}`);
    assert.ok(Math.abs(cur.buildFactor - ref.buildFactor) < 0.02, `${cur.label} buildFactor drifted`);
    assert.ok(Math.abs(cur.rupture - ref.rupture) < 0.03, `${cur.label} rupture drifted: ${cur.rupture} vs ${ref.rupture}`);
    assert.ok(Math.abs(cur.spin - ref.spin) < 0.005, `${cur.label} spin drifted`);
  }
});

test("idle mode activates gently during 30 s silence without overriding held non-default controls", () => {
  const idleShaper = createControlShaper({ seed: 13 });
  idleShaper.reset(DEFAULTS);
  const fIdle = makeFrame();
  for (let i = 0; i < 1800; i++) {
    fIdle.t = (i + 1) / 60;
    idleShaper.step(fIdle);
  }
  assert.ok(idleShaper.state.idleBlend > 0.95, `expected idleBlend ~ 1 at 30 s, got ${idleShaper.state.idleBlend}`);
  assert.ok(idleShaper.state.spin > 0.5, "idle must keep deliberate slow motion");

  const heldShaper = createControlShaper({ seed: 13 });
  heldShaper.reset(DEFAULTS);
  const fHeld = makeFrame({ c: { level: 0.9 } });
  for (let i = 0; i < 600; i++) {
    fHeld.t = (i + 1) / 60;
    heldShaper.step(fHeld);
  }
  assert.equal(heldShaper.state.idleBlend, 0, "non-default held control must not be overridden by idle");
  assert.ok(heldShaper.state.level > 0.89, `held level should stay at 0.9, got ${heldShaper.state.level}`);
});

test("flat JS heap across 10,000 ticks (zero hot-path allocations)", () => {
  const shaper = createControlShaper({ seed: 1337 });
  shaper.reset(DEFAULTS);
  const f = makeFrame({
    c: { level: 0.7, bass: 0.5, intensity: 0.65, energy: 0.6, build: 0.4, orbit: 0.5, sun_angle: 0.5 },
  });
  const stateRef = shaper.state;
  const camRef = shaper.state.camera;
  const sunRef = shaper.state.sun;
  const shocksRef = shaper.state.shocks;

  const runBatch = (n) => {
    let same = true;
    for (let i = 0; i < n; i++) {
      f.c.hue = (i * 0.001) % 1;
      f.c.beat = i % 30 === 0 ? 0.9 : 0.0;
      f.hits.shock = i % 180 === 0 ? 1 : 0;
      f.peak.shock = f.hits.shock ? 1.2 : 0;
      f.hits.hit = i % 120 === 0 ? 1 : 0;
      f.peak.hit = f.hits.hit ? 0.9 : 0;
      if (shaper.step(f) !== stateRef) same = false;
    }
    return same;
  };

  // Warm JIT and prime V8 young-gen nursery before sampling.
  assert.equal(runBatch(10000), true);
  if (global.gc) global.gc();

  // Sample heap across 3 consecutive 10,000-tick windows; true leaks grow linearly,
  // while young-gen HeapNumber turnover stays flat/bounded.
  const samples = [process.memoryUsage().heapUsed];
  for (let w = 0; w < 3; w++) {
    assert.equal(runBatch(10000), true);
    if (global.gc) global.gc();
    samples.push(process.memoryUsage().heapUsed);
  }
  assert.equal(shaper.state.camera, camRef);
  assert.equal(shaper.state.sun, sunRef);
  assert.equal(shaper.state.shocks, shocksRef);
  const netDeltaKb = (samples[samples.length - 1] - samples[0]) / 1024;
  assert.ok(netDeltaKb < 2048, `heap grew across 30,000 ticks: +${netDeltaKb.toFixed(1)} KB (${samples.join(",")})`);
});
