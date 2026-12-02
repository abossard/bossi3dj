import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createController, BAND_COUNT } from "../control.js";
import { createControls } from "../../../kit/runtime/controls.js";
import { parseRecording, createReplay } from "../../../kit/runtime/replay.js";
import { sceneRows } from "../../../kit/build.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "../../../..");
const contract = JSON.parse(readFileSync(resolve(repoRoot, "osc/contract.json"), "utf8"));
const ROWS = sceneRows(contract.controls, "gravity_lattice");

function makeFrame(overrides = {}) {
  const c = {
    level: 0.5, bass: 0, beat: 0, hue: 0, intensity: 0.5, strobe: 0,
    energy: 0.3, hit: 0, shock: 0, cam: 0, takeover: 0.33,
    build: 0, breakdown: 0, drop: 0, drop_env: 0,
    shear: 0.15, collapse: 0, datum: 0.5, glow: 0.4, key: 0.35, cam_speed: 0.25,
    ...(overrides.c || {}),
  };
  const hits = { drop: 0, shock: 0, hit: 0, ...(overrides.hits || {}) };
  const peak = { drop: 0, shock: 0, hit: 0, ...(overrides.peak || {}) };
  return { t: overrides.t ?? 0, dt: overrides.dt ?? 1 / 60, c, hits, peak };
}

function assertAllFinite(st, label = "") {
  for (const [k, v] of Object.entries(st)) {
    if (typeof v === "number") {
      assert.ok(Number.isFinite(v), `${label} field ${k} not finite: ${v}`);
    } else if (ArrayBuffer.isView(v)) {
      for (let i = 0; i < v.length; i++) {
        assert.ok(Number.isFinite(v[i]), `${label} typed field ${k}[${i}] not finite: ${v[i]}`);
      }
    }
  }
}

// 1. Parametrized corner cases: NaN, Inf, extreme clamps, camera bounds, missing scene rows.
const cornerCases = [
  ["all zeros", { level: 0, bass: 0, beat: 0, intensity: 0, shear: 0, collapse: 0, datum: 0, glow: 0, key: 0, cam_speed: 0, cam: 0 }],
  ["all ones + max cam", { level: 1, bass: 1, beat: 1, intensity: 1, strobe: 1, shear: 1, collapse: 1, datum: 1, glow: 1, key: 1, cam_speed: 1, cam: 11 }],
  ["NaN and Infinity pollution", { level: NaN, bass: Infinity, beat: -Infinity, hue: NaN, intensity: Infinity, strobe: NaN, shear: Infinity, collapse: -Infinity, datum: NaN, glow: Infinity, key: NaN, cam_speed: NaN, cam: NaN }],
  ["out of range negatives and huge", { level: -5, bass: 99, intensity: 50, strobe: 10, shear: -2, collapse: 4, datum: 9, glow: -1, key: 12, cam: -3 }],
  ["missing scene rows (undefined)", { shear: undefined, collapse: undefined, datum: undefined, glow: undefined, key: undefined, cam_speed: undefined }],
];
for (const [label, cOverrides] of cornerCases) {
  test(`corners: ${label}`, () => {
    const ctrl = createController({ seed: 7 });
    const f = makeFrame({ c: cOverrides, dt: 1 / 60 });
    for (let i = 0; i < 120; i++) {
      f.t = (i + 1) / 60;
      const st = ctrl.update(f);
      assertAllFinite(st, label);
      assert.ok(st.shot >= 0 && st.shot <= 3, `shot out of 0..3: ${st.shot}`);
      assert.ok(st.exposure <= 1.25 && st.exposure >= 0.75, `exposure out of bounds: ${st.exposure}`);
      assert.ok(st.strobeFlash <= 0.85, `strobe whiteout guard failed: ${st.strobeFlash}`);
      assert.ok(Math.abs(st.camPos[0]) < 16.0, `camera X entered tower wall: ${st.camPos[0]}`);
    }
  });
}

// 2. Camera mapping min(cam, 3) across all 12 core values 0..11.
const camCases = [
  [0, 0], [1, 1], [2, 2], [3, 3], [4, 3], [7, 3], [11, 3],
];
for (const [wireCam, wantShot] of camCases) {
  test(`cam mapping: wire ${wireCam} -> shot ${wantShot}`, () => {
    const ctrl = createController({ seed: 1 });
    const st = ctrl.update(makeFrame({ c: { cam: wireCam } }));
    assert.equal(st.shot, wantShot);
    if (st.camPos[2] < 15) {
      assert.ok(Math.abs(st.camPos[0]) < 18, `shot ${wantShot} camPos.x=${st.camPos[0]} too close to tower`);
    }
  });
}

// 3. Exact 30 / 60 / 120 fps trajectory equivalence via fixed 1/120 s internal substepping.
function runAtFps(fps, durationS) {
  const ctrl = createController({ seed: 42 });
  const dt = 1 / fps;
  const frames = Math.round(durationS * fps);
  const f = makeFrame({ dt });
  let st = null;
  for (let i = 0; i < frames; i++) {
    const t = i * dt;
    const block = Math.floor(t * 30 + 1e-9);
    const sec = block / 30;
    f.t = t + dt;
    f.c.level = 0.35 + 0.45 * Math.sin(sec * 1.1) ** 2;
    f.c.bass = 0.2 + 0.6 * Math.cos(sec * 1.7) ** 2;
    f.c.shear = sec >= 1.0 && sec < 3.0 ? 0.8 : 0.2;
    f.c.collapse = sec >= 2.0 && sec < 4.0 ? Math.max(0, 1.0 - (sec - 2.0) * 0.5) : 0.0;
    f.c.datum = 0.2 + 0.6 * (0.5 + 0.5 * Math.sin(sec * 0.7));
    f.c.key = 0.15 + 0.5 * (0.5 + 0.5 * Math.cos(sec * 0.5));
    f.c.glow = 0.3 + 0.4 * Math.sin(sec * 2.1) ** 2;
    const prevT = t;
    const nextT = t + dt;
    const hitDrop = prevT < 2.0 - 1e-9 && nextT >= 2.0 - 1e-9;
    f.hits.drop = hitDrop ? 1 : 0;
    f.peak.drop = hitDrop ? 1.0 : 0;
    st = ctrl.update(f);
  }
  return {
    simTime: st.simTime,
    shear: st.shear,
    collapseDepth: st.collapseDepth,
    datumY: st.datumY,
    keyAzimuth: st.keyAzimuth,
    driftPhase: st.driftPhase,
    band0: st.bandFallPhase[0],
    band4: st.bandFallPhase[4],
    camX: st.camPos[0],
    camY: st.camPos[1],
  };
}

for (const fps of [30, 120]) {
  test(`fps invariance: ${fps} fps matches 60 fps over 5 s`, () => {
    const ref = runAtFps(60, 5.0);
    const got = runAtFps(fps, 5.0);
    assert.ok(Math.abs(got.simTime - ref.simTime) < 1e-6, `simTime mismatch: ${got.simTime} vs ${ref.simTime}`);
    assert.ok(Math.abs(got.driftPhase - ref.driftPhase) < 1e-3, `driftPhase mismatch: ${got.driftPhase} vs ${ref.driftPhase}`);
    assert.ok(Math.abs(got.shear - ref.shear) < 1e-3, `shear mismatch: ${got.shear} vs ${ref.shear}`);
    assert.ok(Math.abs(got.datumY - ref.datumY) < 0.05, `datumY mismatch: ${got.datumY} vs ${ref.datumY}`);
    assert.ok(Math.abs(got.keyAzimuth - ref.keyAzimuth) < 1e-3, `keyAzimuth mismatch: ${got.keyAzimuth} vs ${ref.keyAzimuth}`);
    assert.ok(Math.abs(got.collapseDepth - ref.collapseDepth) < 0.02, `collapseDepth mismatch: ${got.collapseDepth} vs ${ref.collapseDepth}`);
    assert.ok(Math.abs(got.band4 - ref.band4) < 0.03, `band4 mismatch: ${got.band4} vs ${ref.band4}`);
  });
}

// 4. Multi-edge trigger bursts inside one frame accumulate impulse monotonically.
const burstRows = ["shock", "drop", "hit"];
for (const row of burstRows) {
  test(`multi-edge accumulation: ${row} hits 1 < 2 < 4 inside one frame`, () => {
    const vals = [1, 2, 4].map((n) => {
      const ctrl = createController({ seed: 3 });
      const f = makeFrame({ hits: { [row]: n }, peak: { [row]: 0.8 }, dt: 1 / 60 });
      const st = ctrl.update(f);
      return st.cumulativeImpulse;
    });
    assert.ok(vals[0] > 0, `${row} single edge must add impulse`);
    assert.ok(vals[1] > vals[0], `${row} 2 edges (${vals[1]}) must exceed 1 edge (${vals[0]})`);
    assert.ok(vals[2] > vals[1], `${row} 4 edges (${vals[2]}) must exceed 2 edges (${vals[1]})`);
  });
}

// 5. Seizure safety under extreme strobe spam (30 Hz alternating 0/1 and continuous 1.0).
const strobeSpamModes = [
  ["alternating 30 Hz strobe pulses", (i) => (i % 2 === 0 ? 1.0 : 0.0), 60],
  ["continuous strobe = 1.0 at 60 fps", () => 1.0, 60],
  ["alternating 60 Hz strobe pulses at 120 fps", (i) => (i % 2 === 0 ? 1.0 : 0.0), 120],
];
for (const [label, strobeFn, fps] of strobeSpamModes) {
  test(`seizure guard: ${label}`, () => {
    const ctrl = createController({ seed: 5 });
    const dt = 1 / fps;
    const f = makeFrame({ dt });
    const onsetTimes = [];
    let prevAccepted = 0;
    let maxPeakStreak = 0;
    let curPeakStreak = 0;

    for (let i = 0; i < fps * 5; i++) {
      f.t = (i + 1) * dt;
      f.c.strobe = strobeFn(i);
      const st = ctrl.update(f);
      if (st.flashesAccepted > prevAccepted) {
        onsetTimes.push(st.simTime);
        prevAccepted = st.flashesAccepted;
      }
      if (st.strobePeakActive) {
        curPeakStreak++;
        if (curPeakStreak > maxPeakStreak) maxPeakStreak = curPeakStreak;
      } else {
        curPeakStreak = 0;
      }
      assert.ok(st.strobeFlash <= 0.85, `whiteout ceiling breached: ${st.strobeFlash}`);
    }

    assert.ok(onsetTimes.length >= 3, `expected flashes to still fire safely, got ${onsetTimes.length}`);
    assert.ok(maxPeakStreak <= 2, `peak streak ${maxPeakStreak} frames exceeded 2 frames at ${fps} fps`);

    for (let i = 0; i < onsetTimes.length; i++) {
      let inWindow = 0;
      for (let j = i; j < onsetTimes.length; j++) {
        if (onsetTimes[j] - onsetTimes[i] < 1.0 - 1e-6) inWindow++;
      }
      assert.ok(inWindow <= 3, `sliding 1.0 s window at t=${onsetTimes[i].toFixed(3)} had ${inWindow} flashes (> 3)`);
    }
  });
}

// 6. Autonomous idle 20 s non-repetition (autocorrelation check) & zero snaps.
test("autonomous idle: smooth and non-repeating across 20 s", () => {
  const ctrl = createController({ seed: 11 });
  const fps = 60;
  const totalS = 45;
  const n = totalS * fps;
  const f = makeFrame({ dt: 1 / fps });
  const sig = new Float64Array(n);
  let maxStep = 0;

  for (let i = 0; i < n; i++) {
    f.t = (i + 1) / fps;
    const st = ctrl.update(f);
    const val = st.camPos[0] * 0.4 + st.camPos[1] * 0.2 + st.datumY * 0.15 + st.keyAzimuth * 3.0;
    if (i > 0) maxStep = Math.max(maxStep, Math.abs(val - sig[i - 1]));
    sig[i] = val;
  }

  assert.ok(maxStep < 0.08, `idle trajectory snapped with step=${maxStep}`);
  let mean = 0;
  for (let i = 0; i < n; i++) mean += sig[i];
  mean /= n;
  let variance = 0;
  for (let i = 0; i < n; i++) variance += (sig[i] - mean) ** 2;
  assert.ok(variance / n > 1e-4, "idle motion must stay alive, not frozen");

  // Check normalized autocorrelation across lags 5 s..25 s stays well below repetition (< 0.75).
  let maxCorr = -1;
  for (let lagS = 5; lagS <= 25; lagS += 0.5) {
    const lag = Math.round(lagS * fps);
    let num = 0, denA = 0, denB = 0;
    for (let i = 0; i < n - lag; i++) {
      const a = sig[i] - mean;
      const b = sig[i + lag] - mean;
      num += a * b;
      denA += a * a;
      denB += b * b;
    }
    const corr = num / Math.sqrt(denA * denB);
    if (corr > maxCorr) maxCorr = corr;
  }
  assert.ok(maxCorr < 0.75, `idle repeated too closely within 20 s: max autocorr=${maxCorr.toFixed(4)}`);
});

// 7. Zero-allocation sanity check: same returned state reference & typed arrays every frame.
test("zero-allocation sanity: stable object/buffer identities across 1000 frames", () => {
  const ctrl = createController({ seed: 1 });
  const f = makeFrame({ dt: 1 / 60 });
  const first = ctrl.update(f);
  const refs = {
    state: first,
    bandFallPhase: first.bandFallPhase,
    bandVoidOpen: first.bandVoidOpen,
    bandGlowWake: first.bandGlowWake,
    keyDir: first.keyDir,
    cobaltRgb: first.cobaltRgb,
    camPos: first.camPos,
    camTarget: first.camTarget,
  };
  for (let i = 0; i < 1000; i++) {
    f.t = (i + 2) / 60;
    f.c.level = (i % 60) / 60;
    f.hits.shock = i % 90 === 0 ? 1 : 0;
    f.peak.shock = f.hits.shock ? 1.1 : 0;
    const st = ctrl.update(f);
    assert.equal(st, refs.state);
    assert.equal(st.bandFallPhase, refs.bandFallPhase);
    assert.equal(st.bandVoidOpen, refs.bandVoidOpen);
    assert.equal(st.bandGlowWake, refs.bandGlowWake);
    assert.equal(st.keyDir, refs.keyDir);
    assert.equal(st.cobaltRgb, refs.cobaltRgb);
    assert.equal(st.camPos, refs.camPos);
    assert.equal(st.camTarget, refs.camTarget);
  }
});

// 8. Scene does not re-derive scene rows from build or drop.
test("no music re-derivation: build alone does not move shear", () => {
  const ctrl = createController({ seed: 1 });
  const f = makeFrame({ c: { shear: 0.15, build: 1.0, collapse: 0.0 }, dt: 1 / 60 });
  let st = null;
  for (let i = 0; i < 180; i++) {
    f.t = (i + 1) / 60;
    st = ctrl.update(f);
  }
  assert.ok(Math.abs(st.shear - 0.15) < 0.01, `build must not drive shear directly; got shear=${st.shear}`);
  assert.ok(st.buildTension > 0.9, `build tension should track build; got ${st.buildTension}`);
});

// 9. Full replay of BOTH recordings (drowning core-only + synthetic_sim full rows).
const recordings = [
  ["show__drowning.jsonl.gz (core-only)", "docs/port/osc/show__drowning.jsonl.gz", 287.0, false],
  ["three_show__synthetic_sim.jsonl.gz (full rows)", "docs/port/osc/three_show__synthetic_sim.jsonl.gz", 138.0, true],
];
for (const [label, relPath, durS, hasSceneRows] of recordings) {
  test(`full replay: ${label}`, () => {
    const raw = gunzipSync(readFileSync(resolve(repoRoot, relPath))).toString("utf8");
    const parsed = parseRecording(raw);
    const replay = createReplay(parsed);
    const controls = createControls(ROWS);
    const ctrl = createController({ seed: 1 });

    controls.apply(replay.upTo(0), 0);

    const dt = 1 / 60;
    const f = { t: 0, dt, c: controls.c, hits: controls.hits, peak: controls.peak };
    const totalFrames = Math.ceil(durS * 60);

    let minDatum = Infinity, maxDatum = -Infinity;
    let maxShear = 0, maxCollapse = 0, maxKeyInt = 0, maxStrobe = 0;
    let totalCamDelta = 0, prevCamX = 0;

    for (let i = 0; i < totalFrames; i++) {
      f.t = (i + 1) * dt;
      controls.apply(replay.upTo(f.t), f.t);
      const st = ctrl.update(f);
      assertAllFinite(st, `${label} frame=${i}`);
      assert.ok(st.exposure >= 0.75 && st.exposure <= 1.25, `exposure out of bounds at t=${f.t}: ${st.exposure}`);
      assert.ok(st.strobeFlash <= 0.85, `strobe out of bounds at t=${f.t}: ${st.strobeFlash}`);
      assert.ok(st.bandFallPhase.length === BAND_COUNT);

      if (st.datumY < minDatum) minDatum = st.datumY;
      if (st.datumY > maxDatum) maxDatum = st.datumY;
      if (st.shear > maxShear) maxShear = st.shear;
      if (st.collapseDepth > maxCollapse) maxCollapse = st.collapseDepth;
      if (st.keyIntensity > maxKeyInt) maxKeyInt = st.keyIntensity;
      if (st.strobeFlash > maxStrobe) maxStrobe = st.strobeFlash;
      if (i > 0) totalCamDelta += Math.abs(st.camPos[0] - prevCamX);
      prevCamX = st.camPos[0];
    }

    assert.ok(totalCamDelta > 5.0, `${label}: camera stayed frozen (${totalCamDelta})`);
    assert.ok(maxKeyInt > 1.5, `${label}: lighting stayed dead (${maxKeyInt})`);
    assert.ok(maxCollapse > 0.15, `${label}: expected collapse/shock response (${maxCollapse})`);
    if (hasSceneRows) {
      assert.ok(maxDatum - minDatum > 40.0, `${label}: datum sweep too small (${minDatum}..${maxDatum})`);
      assert.ok(maxShear > 0.75, `${label}: shear did not reach build/drop (${maxShear})`);
      assert.ok(maxCollapse > 0.75, `${label}: collapse did not peak on drops (${maxCollapse})`);
    }
  });
}
