import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import {
  createController,
  BAND_COUNT,
  WAVE_COUNT,
  WAVE_ANG_SPEED,
  BEAT_TAU_ATTACK,
  BEAT_TAU_DECAY,
  COBALT_HUE_MIN_DEG,
  COBALT_HUE_MAX_DEG,
  oklchToLinearSrgb,
  writeCobaltRgb,
  writeKeyLightRgb,
} from "../control.js";
import { evaluateSlabTransform } from "../geometry.js";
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
    waveMode: first.waveMode,
    waveFallY: first.waveFallY,
    waveVelY: first.waveVelY,
    waveAngle: first.waveAngle,
    waveAngVel: first.waveAngVel,
    waveShatter: first.waveShatter,
    waveVoid: first.waveVoid,
    waveLateral: first.waveLateral,
    keyDir: first.keyDir,
    keyCol: first.keyCol,
    counterCol: first.counterCol,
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
    assert.equal(st.waveMode, refs.waveMode);
    assert.equal(st.waveFallY, refs.waveFallY);
    assert.equal(st.waveVelY, refs.waveVelY);
    assert.equal(st.waveAngle, refs.waveAngle);
    assert.equal(st.waveAngVel, refs.waveAngVel);
    assert.equal(st.waveShatter, refs.waveShatter);
    assert.equal(st.waveVoid, refs.waveVoid);
    assert.equal(st.waveLateral, refs.waveLateral);
    assert.equal(st.keyDir, refs.keyDir);
    assert.equal(st.keyCol, refs.keyCol);
    assert.equal(st.counterCol, refs.counterCol);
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

// 10. Parametrized capture.mjs trajectory verification: 5 distinct architectural states + 4 s ballistic drop strip.
const syntheticRaw = gunzipSync(
  readFileSync(resolve(repoRoot, "docs/port/osc/three_show__synthetic_sim.jsonl.gz"))
).toString("utf8");
const syntheticParsed = parseRecording(syntheticRaw);

function simulateCaptureState(from, durationS, cam = 0) {
  const replay = createReplay(syntheticParsed);
  const controls = createControls(ROWS);
  const ctrl = createController({ seed: 1 });
  controls.hold("cam", true, 0);
  controls.touch("cam", cam, 0);
  controls.apply(replay.upTo(from), 0);

  const dt = 1 / 60;
  const f = { t: 0, dt, c: controls.c, hits: controls.hits, peak: controls.peak };
  let st = ctrl.state;
  while (f.t + dt <= durationS + 1e-9) {
    f.t += dt;
    controls.apply(replay.upTo(from + f.t), f.t);
    st = ctrl.update(f);
  }
  return {
    cantileverExtend: st.cantileverExtend,
    cantileverMeters: st.cantileverMeters,
    bandVoidGapMeters: st.bandVoidGapMeters,
    suspendAmount: st.suspendAmount,
    datumSplitFrac: st.datumSplitFrac,
    datumSplitWidth: st.datumSplitWidth,
    datumFlicker: st.datumFlicker,
    activeFallingCount: st.activeFallingCount,
    rubbleActiveCount: st.rubbleActiveCount,
    reascendingCount: st.reascendingCount,
    meanWaveFallY: st.meanWaveFallY,
    meanWaveVoid: st.meanWaveVoid,
    totalShatter: st.totalShatter,
    dustExcitation: st.dustExcitation,
    waveFallY: Float32Array.from(st.waveFallY),
    waveAngle: Float32Array.from(st.waveAngle),
    waveMode: Uint8Array.from(st.waveMode),
  };
}

const CAPTURE_STATES = [
  ["idle",      10.80,   5.00, (m) => {
    assert.ok(m.cantileverExtend < 0.05, `idle cantileverExtend=${m.cantileverExtend}`);
    assert.ok(m.suspendAmount < 0.05, `idle suspendAmount=${m.suspendAmount}`);
    assert.equal(m.meanWaveFallY, 0, `idle must stay intact, got meanWaveFallY=${m.meanWaveFallY}`);
    assert.ok(m.meanWaveVoid < 0.05, `idle voids must stay closed, got ${m.meanWaveVoid}`);
  }],
  ["build",     24.85,   5.00, (m) => {
    assert.ok(m.cantileverExtend > 0.70, `build cantileverExtend=${m.cantileverExtend} too small`);
    assert.ok(m.bandVoidGapMeters > 3.5, `build void gap=${m.bandVoidGapMeters} too small`);
    assert.ok(m.suspendAmount < 0.05, `build must not enter breakdown suspension (${m.suspendAmount})`);
    assert.equal(m.meanWaveFallY, 0, `build must not prematurely calve (${m.meanWaveFallY})`);
  }],
  ["breakdown", 16.50,   5.00, (m) => {
    assert.ok(m.suspendAmount > 0.65, `breakdown suspendAmount=${m.suspendAmount} too low`);
    assert.ok(m.datumSplitFrac > 0.75, `breakdown datum split=${m.datumSplitFrac} too low`);
    assert.ok(m.datumFlicker < 0.85, `breakdown datum must dim/flicker (${m.datumFlicker})`);
    assert.equal(m.meanWaveFallY, 0, `breakdown must hover mid-air, not fall (${m.meanWaveFallY})`);
  }],
  ["drop",      25.1667, 6.20, (m) => {
    assert.ok(m.activeFallingCount >= 5, `drop +1.2s needs active calving waves (${m.activeFallingCount})`);
    assert.ok(m.meanWaveFallY > 35.0, `drop +1.2s needs heavy mid-plunge separation (${m.meanWaveFallY})`);
    assert.ok(m.meanWaveVoid > 0.50, `drop +1.2s needs excavated voids (${m.meanWaveVoid})`);
  }],
  ["drop4",     25.1667, 9.00, (m) => {
    assert.ok(m.rubbleActiveCount >= 2, `drop +4s needs visible rubble field (${m.rubbleActiveCount})`);
    assert.ok(m.reascendingCount >= 2, `drop +4s needs slabs slowly climbing back (${m.reascendingCount})`);
    assert.ok(m.meanWaveVoid > 0.60, `drop +4s needs half-empty tower bands (${m.meanWaveVoid})`);
    assert.ok(m.totalShatter > 4.0, `drop +4s needs active rubble shatter (${m.totalShatter})`);
    assert.ok(m.meanWaveFallY > 50.0, `drop +4s must stay non-idle (${m.meanWaveFallY})`);
  }],
];

const capturedMetrics = {};
for (const [name, from, dur, checkFn] of CAPTURE_STATES) {
  test(`capture trajectory state: ${name}`, () => {
    const m = simulateCaptureState(from, dur, 0);
    capturedMetrics[name] = m;
    checkFn(m);
  });
}

test("capture trajectory pairwise: all 10 state pairs have distinct geometric arrangement", () => {
  const names = CAPTURE_STATES.map(([n]) => n);
  for (const [n, from, dur] of CAPTURE_STATES) {
    if (!capturedMetrics[n]) capturedMetrics[n] = simulateCaptureState(from, dur, 0);
  }
  const vecOf = (m) => [
    m.cantileverExtend,
    m.suspendAmount,
    Math.min(1.0, m.meanWaveFallY / 80.0),
    m.meanWaveVoid,
    Math.min(1.0, m.totalShatter / 8.0),
    m.datumSplitFrac,
  ];
  for (let i = 0; i < names.length; i++) {
    for (let j = i + 1; j < names.length; j++) {
      const a = vecOf(capturedMetrics[names[i]]);
      const b = vecOf(capturedMetrics[names[j]]);
      let distSq = 0;
      for (let k = 0; k < a.length; k++) distSq += (a[k] - b[k]) ** 2;
      const dist = Math.sqrt(distSq);
      assert.ok(dist > 0.30, `states ${names[i]} and ${names[j]} too structurally similar: dist=${dist.toFixed(3)}`);
    }
  }
});

test("4s drop strip kinematics: continuous ballistic motion, architectural tumble, impact shatter, dust", () => {
  for (let w = 0; w < WAVE_COUNT; w++) {
    assert.ok(
      WAVE_ANG_SPEED[w] >= 0.30 && WAVE_ANG_SPEED[w] <= 1.20,
      `wave ${w} angular speed ${WAVE_ANG_SPEED[w]} outside [0.3, 1.2] rad/s`
    );
  }

  const from = 25.1667;
  const t0 = 5.0; // song_t = 30.1667 s (drop #1 edge)
  const frames = 12;
  const stepS = 4.0 / (frames - 1);

  const replay = createReplay(syntheticParsed);
  const controls = createControls(ROWS);
  const ctrl = createController({ seed: 1 });
  controls.apply(replay.upTo(from), 0);

  const dt = 1 / 60;
  const f = { t: 0, dt, c: controls.c, hits: controls.hits, peak: controls.peak };
  const snaps = [];
  let peakShatter = 0;
  let peakDust = 0;

  for (let idx = 0; idx < frames; idx++) {
    const targetT = t0 + idx * stepS;
    while (f.t + dt <= targetT + 1e-9) {
      f.t += dt;
      controls.apply(replay.upTo(from + f.t), f.t);
      const st = ctrl.update(f);
      if (st.totalShatter > peakShatter) peakShatter = st.totalShatter;
      if (st.dustExcitation > peakDust) peakDust = st.dustExcitation;
    }
    const st = ctrl.state;
    snaps.push({
      idx,
      tRel: idx * stepS,
      fallY: Float32Array.from(st.waveFallY),
      angle: Float32Array.from(st.waveAngle),
      shatter: st.totalShatter,
      dust: st.dustExcitation,
      falling: st.activeFallingCount,
      rubble: st.rubbleActiveCount,
      reascend: st.reascendingCount,
      meanVoid: st.meanWaveVoid,
    });
  }

  // Every step across 0..4 s (especially frames 4..11!) must show active vertical displacement & rotation.
  for (let i = 1; i < snaps.length; i++) {
    let sumAbsDy = 0;
    let sumAbsDTheta = 0;
    for (let w = 0; w < WAVE_COUNT; w++) {
      sumAbsDy += Math.abs(snaps[i].fallY[w] - snaps[i - 1].fallY[w]);
      sumAbsDTheta += Math.abs(snaps[i].angle[w] - snaps[i - 1].angle[w]);
    }
    assert.ok(sumAbsDy > 18.0, `strip step ${i - 1}->${i} plateaued: sumAbsDy=${sumAbsDy.toFixed(2)} m`);
    assert.ok(sumAbsDTheta > 0.25, `strip step ${i - 1}->${i} lacked angular tumble: sumAbsDTheta=${sumAbsDTheta.toFixed(3)} rad`);
  }

  assert.ok(peakShatter > 5.0, `impact shatter never peaked across 4 s (${peakShatter})`);
  assert.ok(peakDust > 0.65, `dust excitation never activated across 4 s (${peakDust})`);

  const last = snaps[snaps.length - 1];
  assert.ok(last.rubble >= 2 && last.reascend >= 2 && last.meanVoid > 0.60,
    `+4 s state did not stay in rubble+recovery: ${JSON.stringify(last)}`);
});

// 11. Four control rows: monotonic 0.0..1.0 progression, dt-invariant beat & bass, gamut-safe OKLCH 245..285, stacked headroom.
function agxSrgbApprox(lin, exposure = 1.02) {
  const m3 = (c0, c1, c2, v) => [
    c0[0] * v[0] + c1[0] * v[1] + c2[0] * v[2],
    c0[1] * v[0] + c1[1] * v[1] + c2[1] * v[2],
    c0[2] * v[0] + c1[2] * v[1] + c2[2] * v[2],
  ];
  const s2r = [[0.6274, 0.0691, 0.0164], [0.3293, 0.9195, 0.0880], [0.0433, 0.0113, 0.8956]];
  const r2s = [[1.6605, -0.1246, -0.0182], [-0.5876, 1.1329, -0.1006], [-0.0728, -0.0083, 1.1187]];
  const ins = [[0.856627153315983, 0.137318972929847, 0.11189821299995], [0.0951212405381588, 0.761241990602591, 0.0767994186031903], [0.0482516061458583, 0.101439036467562, 0.811302368396859]];
  const out = [[1.1271005818144368, -0.1413297634984383, -0.14132976349843826], [-0.11060664309660323, 1.157823702216272, -0.11060664309660294], [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405]];
  let c = lin.map((x) => x * exposure);
  c = m3(s2r[0], s2r[1], s2r[2], c);
  c = m3(ins[0], ins[1], ins[2], c);
  c = c.map((x) => {
    const v = Math.max(0, Math.min(1, (Math.log2(Math.max(x, 1e-10)) + 12.47393) / (4.026069 + 12.47393)));
    const v2 = v * v, v4 = v2 * v2;
    return 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + 0.4298 * v2 + 0.1191 * v - 0.00232;
  });
  c = m3(out[0], out[1], out[2], c);
  c = c.map((x) => Math.pow(Math.max(0, x), 2.2));
  c = m3(r2s[0], r2s[1], r2s[2], c);
  c = c.map((x) => Math.max(0, Math.min(1, x)));
  return c.map((x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055));
}

function srgbToOklch(srgb) {
  const lin = srgb.map((c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)));
  const [r, g, b] = lin;
  const l_ = Math.cbrt(Math.max(0, 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b));
  const m_ = Math.cbrt(Math.max(0, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b));
  const s_ = Math.cbrt(Math.max(0, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b));
  const L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_;
  const a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_;
  const b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_;
  return { L, C: Math.hypot(a, b_), h: ((Math.atan2(b_, a) * 180) / Math.PI + 360) % 360 };
}

function settleRow(rowName, val, holdS = 1.2) {
  const ctrl = createController({ seed: 7 });
  const dt = 1 / 60;
  const steps = Math.round(holdS * 60);
  const f = makeFrame({ dt, c: { [rowName]: val } });
  let st = null;
  for (let i = 0; i < steps; i++) {
    f.t = (i + 1) * dt;
    st = ctrl.update(f);
  }
  return st;
}

const SWEEP_POINTS = [0.0, 0.25, 0.5, 0.75, 1.0];
const MONOTONIC_SPECS = [
  ["glow", [
    ["datumGlow", (s) => s.datumGlow, 1, 0.45],
    ["datumCoreGain", (s) => s.datumCoreGain, 1, 0.45],
    ["datumStrandThick", (s) => s.datumStrandThick, 1, 0.15],
    ["datumBounceDecay", (s) => s.datumBounceDecay, -1, 0.04],
    ["bloomStrength", (s) => s.bloomStrength, 1, 0.04],
  ]],
  ["beat", [
    ["beatPulse", (s) => s.beatPulse, 1, 0.14],
    ["beatEdgeFlash", (s) => s.beatEdgeFlash, 1, 0.14],
    ["datumCoreGain", (s) => s.datumCoreGain, 1, 0.25],
    ["datumGlow", (s) => s.datumGlow, 1, 0.25],
  ]],
  ["bass", [
    ["bassDrive", (s) => s.bassDrive, 1, 0.14],
    ["bassShudderAmp", (s) => s.bassShudderAmp, 1, 0.25],
    ["datumStrandThick", (s) => s.datumStrandThick, 1, 0.08],
    ["counterIntensity", (s) => s.counterIntensity, 1, 0.06],
  ]],
  ["hue", [
    ["huePhase", (s) => s.huePhase, 1, 0.20],
    ["keyCol.r", (s) => s.keyCol[0], 1, 0.03],
    ["keyCol.b", (s) => s.keyCol[2], -1, 0.05],
    ["postAgxCobaltHue", (s) => {
      const raw = [s.cobaltRgb[0] * 1.2, s.cobaltRgb[1] * 1.2, s.cobaltRgb[2] * 1.2];
      const pk = Math.max(raw[0], raw[1], raw[2]);
      const comp = raw.map((x) => x / (1 + pk * 0.12));
      return srgbToOklch(agxSrgbApprox(comp)).h;
    }, 1, 4.0],
  ]],
  ["cam_speed", [
    ["camFov", (s) => s.camFov, 1, 1.0],
  ]],
  ["build", [
    ["keyIntensity", (s) => s.keyIntensity, 1, 0.10],
    ["datumCoreGain", (s) => s.datumCoreGain, 1, 0.25],
    ["datumStrandThick", (s) => s.datumStrandThick, 1, 0.10],
    ["datumBounceDecay", (s) => s.datumBounceDecay, -1, 0.03],
  ]],
];

for (const [rowName, metrics] of MONOTONIC_SPECS) {
  test(`monotonic 0.0..1.0 progression (no dead zone or early clip): ${rowName}`, () => {
    const states = SWEEP_POINTS.map((v) => settleRow(rowName, v));
    for (const [mName, getter, dir, minStep] of metrics) {
      const vals = states.map(getter);
      for (let i = 1; i < vals.length; i++) {
        const diff = (vals[i] - vals[i - 1]) * dir;
        assert.ok(
          diff >= minStep,
          `${rowName}.${mName} step ${SWEEP_POINTS[i - 1]}->${SWEEP_POINTS[i]} too small: ${vals[i - 1].toFixed(4)} -> ${vals[i].toFixed(4)} (delta=${diff.toFixed(4)} < ${minStep})`
        );
      }
    }
  });
}

// Parametrized beat attack (< 30 ms) and decay (150..250 ms) invariance across 30/60/120 Hz + dt spike.
function measureBeatPulseAtFps(fps) {
  const ctrl = createController({ seed: 13 });
  const dt = 1 / fps;
  const f = makeFrame({ dt });
  // Pulse on for 1/30 s (0.03333 s: 1 frame @ 30 Hz, 2 @ 60 Hz, 4 @ 120 Hz), then off for 0.6 s.
  const pulseEnd = 1 / 30;
  let peakVal = 0;
  let peakTime = 0;
  let attackTime90 = null;
  let decayTime1e = null;
  const trace = [];
  const totalFrames = Math.round(0.65 * fps);
  for (let i = 0; i < totalFrames; i++) {
    const tPrev = i * dt;
    const tNext = (i + 1) * dt;
    f.t = tNext;
    f.c.beat = tPrev < pulseEnd - 1e-9 ? 1.0 : 0.0;
    const st = ctrl.update(f);
    trace.push([tNext, st.beatPulse, st.beatWavePhase]);
    if (st.beatPulse > peakVal) {
      peakVal = st.beatPulse;
      peakTime = tNext;
    }
    if (attackTime90 === null && st.beatPulse >= 0.85) attackTime90 = tNext;
  }
  const target1e = peakVal / Math.E;
  for (const [t, v] of trace) {
    if (t > peakTime && v <= target1e) {
      decayTime1e = t - peakTime;
      break;
    }
  }
  const at200ms = trace.find(([t]) => Math.abs(t - (pulseEnd + 0.2)) < dt * 0.6);
  return { peakVal, peakTime, attackTime90, decayTime1e, valAt200ms: at200ms ? at200ms[1] : null, waveAt200ms: at200ms ? at200ms[2] : null };
}

for (const fps of [30, 60, 120]) {
  test(`beat envelope timing & fps invariance at ${fps} Hz`, () => {
    const ref = measureBeatPulseAtFps(60);
    const got = measureBeatPulseAtFps(fps);
    assert.ok(BEAT_TAU_ATTACK * Math.LN10 < 0.030, `attack time constant exceeds 30 ms`);
    assert.ok(BEAT_TAU_DECAY >= 0.15 && BEAT_TAU_DECAY <= 0.25, `decay tau ${BEAT_TAU_DECAY} outside 150..250 ms`);
    assert.ok(got.peakVal > 0.92, `beat pulse peak too weak at ${fps} Hz: ${got.peakVal}`);
    assert.ok(got.attackTime90 !== null && got.attackTime90 <= Math.max(0.030, 1 / fps + 1e-6),
      `attack to 85% too slow at ${fps} Hz: ${got.attackTime90}`);
    assert.ok(got.decayTime1e !== null && got.decayTime1e >= 0.145 && got.decayTime1e <= 0.260,
      `1/e decay time out of 150..250 ms range at ${fps} Hz: ${got.decayTime1e}`);
    assert.ok(Math.abs(got.valAt200ms - ref.valAt200ms) < 0.015,
      `beat decay mismatch vs 60 Hz at ${fps} Hz: ${got.valAt200ms} vs ${ref.valAt200ms}`);
    assert.ok(Math.abs(got.waveAt200ms - ref.waveAt200ms) < 0.02,
      `beatWavePhase mismatch vs 60 Hz at ${fps} Hz: ${got.waveAt200ms} vs ${ref.waveAt200ms}`);
  });
}

test("beat & bass handle dt spike cleanly (clamped dt, finite, bounded)", () => {
  const ctrl = createController({ seed: 19 });
  const f = makeFrame({ dt: 0.75, c: { beat: 1.0, bass: 1.0, glow: 1.0 } });
  const st1 = ctrl.update(f);
  assertAllFinite(st1, "dt spike beat/bass high");
  assert.ok(st1.beatPulse >= 0.9 && st1.beatPulse <= 1.0);
  assert.ok(st1.bassDrive > 0.8 && st1.bassDrive <= 1.0);
  f.dt = 0.50;
  f.c.beat = 0.0;
  f.c.bass = 0.0;
  const st2 = ctrl.update(f);
  assertAllFinite(st2, "dt spike beat/bass release");
  assert.ok(st2.beatPulse > 0.25 && st2.beatPulse < 0.85, `beat decay after clamped 0.1s spike: ${st2.beatPulse}`);
});

// Bass shudder: largest near datum seam, damped away from it, and 30/60/120 Hz invariant.
test("bass shudder: largest near seam, damped away, fps invariant", () => {
  const st = settleRow("bass", 1.0, 0.6);
  const near = evaluateSlabTransform(st, 30, st.datumY, -50, 12, 8, 12, 1.0, 0.25, 1, 2.0, 4, 0);
  const far = evaluateSlabTransform(st, 30, st.datumY + 110, -50, 12, 8, 12, 1.0, 0.25, 1, 2.0, 4, 0);
  const nearDisp = Math.abs(near.pos[1] - st.datumY);
  const farDisp = Math.abs(far.pos[1] - (st.datumY + 110));
  assert.ok(nearDisp > 0.20, `near-seam vertical shudder too small: ${nearDisp}`);
  assert.ok(farDisp < nearDisp * 0.20, `far-from-seam shudder must damp strongly: far=${farDisp} vs near=${nearDisp}`);

  const phases = [30, 60, 120].map((fps) => {
    const ctrl = createController({ seed: 23 });
    const dt = 1 / fps;
    const f = makeFrame({ dt, c: { bass: 0.8 } });
    let s = null;
    for (let i = 0; i < fps * 2; i++) {
      f.t = (i + 1) * dt;
      s = ctrl.update(f);
    }
    return { bassDrive: s.bassDrive, bassPhase: s.bassPhase, bassShudderAmp: s.bassShudderAmp };
  });
  for (const p of [phases[0], phases[2]]) {
    assert.ok(Math.abs(p.bassDrive - phases[1].bassDrive) < 1e-3);
    assert.ok(Math.abs(p.bassPhase - phases[1].bassPhase) < 1e-2);
    assert.ok(Math.abs(p.bassShudderAmp - phases[1].bassShudderAmp) < 1e-3);
  }
});

// Gamut-safe OKLCH 245..285 conversion across glow=0 and glow=1, plus low stone chroma on key light.
for (const glowLevel of [0.0, 0.4, 1.0]) {
  test(`OKLCH 245..285 cobalt conversion & low stone chroma at glow=${glowLevel}`, () => {
    const rgb = new Float32Array(3);
    const keyRgb = new Float32Array(3);
    const ctrRgb = new Float32Array(3);
    const energies = glowLevel === 0 ? [0.15, 0.4] : glowLevel === 1 ? [0.4, 2.0, 6.0] : [0.25, 1.2, 2.5];
    let prevHue = -1;
    for (const h of SWEEP_POINTS) {
      // Raw gamut-safe conversion stays strictly in [0, 1]^3.
      oklchToLinearSrgb(0.54, 0.35, 245 + h * 40, rgb);
      for (let k = 0; k < 3; k++) {
        assert.ok(Number.isFinite(rgb[k]) && rgb[k] >= 0 && rgb[k] <= 1, `out of gamut channel: ${rgb[k]}`);
      }
      writeCobaltRgb(h, rgb, glowLevel);
      let midHue = 0;
      for (const e of energies) {
        const raw = [rgb[0] * e, rgb[1] * e, rgb[2] * e];
        const pk = Math.max(raw[0], raw[1], raw[2]);
        const comp = raw.map((x) => x / (1 + pk * 0.12));
        const ok = srgbToOklch(agxSrgbApprox(comp));
        assert.ok(
          ok.h >= COBALT_HUE_MIN_DEG && ok.h <= COBALT_HUE_MAX_DEG,
          `post-AgX hue ${ok.h.toFixed(1)} outside [${COBALT_HUE_MIN_DEG}, ${COBALT_HUE_MAX_DEG}] at glow=${glowLevel}, hue=${h}, e=${e}`
        );
        midHue = ok.h;
      }
      if (prevHue >= 0) {
        assert.ok(midHue > prevHue + 3.0, `hue not monotonically increasing at glow=${glowLevel}: ${prevHue} -> ${midHue}`);
      }
      prevHue = midHue;

      // Key light stone chroma check on basalt diffuse (0.95, 0.965, 0.99).
      writeKeyLightRgb(h, keyRgb, ctrRgb);
      for (const rad of [0.06, 0.18, 0.36]) {
        const stone = srgbToOklch(agxSrgbApprox([0.95 * keyRgb[0] * rad, 0.965 * keyRgb[1] * rad, 0.99 * keyRgb[2] * rad]));
        assert.ok(stone.C <= 0.024, `stone chroma too high at hue=${h}, rad=${rad}: C=${stone.C.toFixed(4)}`);
      }
    }
  });
}

// Bounded stacked high-drive outputs (glow=1, beat=1, bass=1 across hue=0/1 and strobe=1).
const STACKED_CASES = [
  ["stacked hue=0 no strobe", { glow: 1, beat: 1, bass: 1, hue: 0, strobe: 0 }],
  ["stacked hue=1 no strobe", { glow: 1, beat: 1, bass: 1, hue: 1, strobe: 0 }],
  ["stacked hue=0 with strobe", { glow: 1, beat: 1, bass: 1, hue: 0, strobe: 1 }],
  ["stacked hue=1 with strobe", { glow: 1, beat: 1, bass: 1, hue: 1, strobe: 1 }],
];
for (const [label, cOverrides] of STACKED_CASES) {
  test(`bounded stacked high drive: ${label}`, () => {
    const ctrl = createController({ seed: 31 });
    const f = makeFrame({ dt: 1 / 60, c: cOverrides });
    let st = null;
    for (let i = 0; i < 60; i++) {
      f.t = (i + 1) / 60;
      st = ctrl.update(f);
      assertAllFinite(st, label);
      assert.ok(st.datumGlow <= 8.2, `datumGlow exceeded headroom cap: ${st.datumGlow}`);
      assert.ok(st.datumCoreGain <= 8.4, `datumCoreGain exceeded headroom cap: ${st.datumCoreGain}`);
      assert.ok(st.bloomStrength <= 0.46, `bloomStrength exceeded headroom cap: ${st.bloomStrength}`);
      assert.ok(st.exposure <= 1.18, `exposure exceeded headroom cap: ${st.exposure}`);
      assert.ok(st.datumStrandThick <= 2.25, `strandThick exceeded cap: ${st.datumStrandThick}`);
      assert.ok(st.beatEdgeFlash <= 1.0, `beatEdgeFlash exceeded 1.0: ${st.beatEdgeFlash}`);
      assert.ok(st.strobeFlash <= 0.85, `strobeFlash exceeded 0.85: ${st.strobeFlash}`);
    }
  });
}
