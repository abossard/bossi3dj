// Pure control and physics core for Gravity Lattice.
// Zero three.js / DOM dependencies; zero per-frame heap allocations.
// Maps kit frame `f` ({ t, dt, c, hits, peak }) through fixed 1/120 s substeps
// into bounded, mass-weighted architectural state.

export const FIXED_DT = 1 / 120;
export const BAND_COUNT = 8;
export const BAND_Y_MIN = -40.0;
export const BAND_Y_MAX = 200.0;
export const DATUM_Y_MIN = -22.0;
export const DATUM_Y_MAX = 96.0;

const MAX_FRAME_DT = 0.1;
const MAX_SUBSTEPS = 16; // covers up to 0.1 s at 120 Hz + remainder
const FLASH_RING_SIZE = 8;
const FLASH_WINDOW_S = 1.0;
const FLASH_MAX_PER_WINDOW = 3;
const FLASH_MIN_SPACING_S = 0.28;
const FLASH_PEAK_DURATION_S = 0.016; // <= 2 frames at 120 fps, <= 1..2 at 60 fps, <= 1 at 30 fps
const FLASH_ONSET_THRESH = 0.25;
const TWO_PI = Math.PI * 2;

// Incommensurate slow periods (golden-ratio spaced) so autonomous idle never repeats within 20 s.
const PERIOD_A = 11.313;
const PERIOD_B = 18.431;
const PERIOD_C = 29.973;
const PERIOD_D = 48.719;
const PERIOD_E = 79.111;

const DEFAULTS = Object.freeze({
  level: 0.5,
  bass: 0.0,
  beat: 0.0,
  hue: 0.0,
  intensity: 0.5,
  strobe: 0.0,
  energy: 0.3,
  hit: 0.0,
  shock: 0.0,
  cam: 0,
  takeover: 0.33,
  build: 0.0,
  breakdown: 0.0,
  drop: 0.0,
  drop_env: 0.0,
  shear: 0.15,
  collapse: 0.0,
  datum: 0.5,
  glow: 0.4,
  key: 0.35,
  cam_speed: 0.25,
});

function finite(v, fallback) {
  return typeof v === "number" && Number.isFinite(v) ? v : fallback;
}

function clamp(x, lo, hi) {
  if (!Number.isFinite(x)) return lo;
  return x < lo ? lo : x > hi ? hi : x;
}

function clamp01(x) {
  return clamp(x, 0, 1);
}

function expFollow(cur, target, dt, tauAttack, tauRelease) {
  const tau = target > cur ? tauAttack : tauRelease;
  const k = 1 - Math.exp(-dt / Math.max(1e-4, tau));
  return cur + (target - cur) * k;
}

// Precomputed vertical band centers (-40..+200 m -> 8 bands of 30 m).
export const BAND_CENTERS = new Float32Array(BAND_COUNT);
for (let b = 0; b < BAND_COUNT; b++) {
  BAND_CENTERS[b] = BAND_Y_MIN + ((b + 0.5) / BAND_COUNT) * (BAND_Y_MAX - BAND_Y_MIN);
}

// Narrow post-AgX cobalt-indigo linear chromaticity centered on OKLCH h ~ 264 deg.
// Calibrated through Three.js AgX + sRGB OETF to stay clear of cyan (200..230), green, and magenta.
export function writeCobaltRgb(huePhase, outRgb) {
  const shift = Math.sin(huePhase * TWO_PI); // bounded +-4 deg tint trim around 264 deg
  const r = clamp(0.112 + 0.014 * shift, 0.092, 0.134);
  const g = clamp(0.196 - 0.012 * shift, 0.178, 0.216);
  const b = clamp(1.42 - 0.015 * Math.abs(shift), 1.38, 1.45);
  outRgb[0] = r;
  outRgb[1] = g;
  outRgb[2] = b;
}

export function createController(options = {}) {
  const seed = finite(options.seed, 1);
  const seedPhaseA = ((seed * 1.6180339887) % 1) * TWO_PI;
  const seedPhaseB = ((seed * 2.7182818284) % 1) * TWO_PI;
  const seedPhaseC = ((seed * 3.1415926535) % 1) * TWO_PI;

  // Fixed substep clock and phase accumulators (zero allocations).
  let accum = 0.0;
  let simTime = 0.0;
  let driftPhase = 0.0;
  let idleClock = 0.0;

  // Smoothed core & scene signals.
  let levelFast = DEFAULTS.level;
  let levelSlow = DEFAULTS.level;
  let bassFast = DEFAULTS.bass;
  let bassSlow = DEFAULTS.bass;
  let beatEnv = DEFAULTS.beat;
  let intensityEnv = DEFAULTS.intensity;
  let energyEnv = DEFAULTS.energy;
  let buildEnv = DEFAULTS.build;
  let breakdownEnv = DEFAULTS.breakdown;
  let dropEnvSmooth = DEFAULTS.drop_env;
  let camSpeedEnv = DEFAULTS.cam_speed;
  let glowEnv = DEFAULTS.glow;

  // Circular unwrapped hue phase.
  let hueUnwrapped = DEFAULTS.hue;
  let prevRawHue = DEFAULTS.hue;

  // Heavy second-order spring states (basalt shear, datum gantry, raking key azimuth).
  let shearPos = DEFAULTS.shear;
  let shearVel = 0.0;

  let datumPos = DEFAULTS.datum;
  let datumVel = 0.0;
  let datumRecoilPos = 0.0; // physical damped tectonic recoil on drop/shock (returns to 0)
  let datumRecoilVel = 0.0;
  let datumWakeY = DATUM_Y_MIN + DEFAULTS.datum * (DATUM_Y_MAX - DATUM_Y_MIN);
  let datumWakeStrength = 0.0;
  let datumSplitEnv = 0.0;
  let datumRippleEnv = 0.0;

  let keyPos = DEFAULTS.key;
  let keyVel = 0.0;

  // Collapse continuous follower + 2 overlapping travelling wave slots.
  let collapseSmooth = DEFAULTS.collapse;
  let w0Active = false;
  let w0Age = 99.0;
  let w0Amp = 0.0;
  let w0OriginY = DATUM_Y_MIN + 0.5 * (DATUM_Y_MAX - DATUM_Y_MIN);
  let w0Speed = 128.0;

  let w1Active = false;
  let w1Age = 99.0;
  let w1Amp = 0.0;
  let w1OriginY = w0OriginY;
  let w1Speed = 128.0;

  // Per-band collapse fall phase, velocity, void openness, and datum lagging wake glow.
  const bandFallPhase = new Float32Array(BAND_COUNT);
  const bandFallVel = new Float32Array(BAND_COUNT);
  const bandVoidOpen = new Float32Array(BAND_COUNT);
  const bandGlowWake = new Float32Array(BAND_COUNT);
  const bandWaveHit0 = new Uint8Array(BAND_COUNT);
  const bandWaveHit1 = new Uint8Array(BAND_COUNT);

  // Impulses and camera spring-mass recoil.
  let shockEnv = 0.0;
  let shockRecoilPos = 0.0;
  let shockRecoilVel = 0.0;
  let hitEnv = 0.0;
  let hitFovKick = 0.0;
  let dropPulseEnv = 0.0;
  let dropAge = 99.0;
  let cumulativeImpulse = 0.0;

  // Seizure-safe sliding-window strobe limiter.
  const flashTimes = new Float64Array(FLASH_RING_SIZE);
  flashTimes.fill(-10.0);
  let flashHead = 0;
  let lastFlashTime = -10.0;
  let flashPeakTimer = 0.0;
  let flashPeakAmp = 0.0;
  let strobeTailEnv = 0.0;
  let prevRawStrobeHigh = false;
  let totalFlashesAccepted = 0;
  let totalFlashesSuppressed = 0;

  // Camera cut tracking.
  let currentShot = 0;
  let prevShot = 0;

  // Sanitized frame inputs (scalar scratch; zero allocation).
  let inLevel = DEFAULTS.level;
  let inBass = DEFAULTS.bass;
  let inBeat = DEFAULTS.beat;
  let inHue = DEFAULTS.hue;
  let inIntensity = DEFAULTS.intensity;
  let inStrobe = DEFAULTS.strobe;
  let inEnergy = DEFAULTS.energy;
  let inBuild = DEFAULTS.build;
  let inBreakdown = DEFAULTS.breakdown;
  let inDropEnv = DEFAULTS.drop_env;
  let inShear = DEFAULTS.shear;
  let inCollapse = DEFAULTS.collapse;
  let inDatum = DEFAULTS.datum;
  let inGlow = DEFAULTS.glow;
  let inKey = DEFAULTS.key;
  let inCamSpeed = DEFAULTS.cam_speed;
  let inCam = DEFAULTS.cam;

  // Pre-allocated output state (mutated in place and returned each update).
  const state = {
    simTime: 0.0,
    substeps: 0,

    // Architectural shear (meters & normalized).
    shear: DEFAULTS.shear,
    shearMeters: DEFAULTS.shear * 9.5,
    shearLiftMeters: DEFAULTS.shear * 2.6,
    bassTremor: 0.0,

    // Collapse wave front & per-band kinematics.
    collapse: 0.0,
    collapseDepth: 0.0,
    wave0Age: 99.0,
    wave0Amp: 0.0,
    wave0OriginY: w0OriginY,
    wave0Radius: 0.0,
    wave1Age: 99.0,
    wave1Amp: 0.0,
    wave1OriginY: w1OriginY,
    wave1Radius: 0.0,
    bandFallPhase,
    bandVoidOpen,
    bandGlowWake,

    // Focal character: active tectonic datum plane.
    datumNorm: DEFAULTS.datum,
    datumY: w0OriginY,
    datumVelocity: 0.0,
    datumTilt: 0.0,
    datumRippleAmp: 0.0,
    datumRippleFreq: 1.0,
    datumSplitWidth: 0.0,
    datumGlow: 1.0,
    datumCoreGain: 2.0,
    datumWakeY: w0OriginY,
    datumWakeStrength: 0.0,

    // Lighting & palette.
    keyNorm: DEFAULTS.key,
    keyAzimuth: 0.0,
    keyDir: new Float32Array([-0.86, 0.34, 0.38]),
    keyIntensity: 2.2,
    counterIntensity: 0.55,
    fillIntensity: 0.05,
    exposure: 1.0,
    bloomStrength: 0.22,
    bloomThreshold: 1.25,
    bloomRadius: 0.24,
    cobaltRgb: new Float32Array([0.115, 0.245, 1.38]),
    huePhase: 0.0,

    // Impulses & seizure-safe flash.
    shockEnv: 0.0,
    shockRecoil: 0.0,
    hitEnv: 0.0,
    dropPulse: 0.0,
    dropEnv: 0.0,
    dropAge: 99.0,
    buildTension: 0.0,
    breakdownPoise: 0.0,
    beatPulse: 0.0,
    strobeFlash: 0.0,
    strobePeakActive: false,
    flashesAccepted: 0,
    flashesSuppressed: 0,
    cumulativeImpulse: 0.0,

    // Camera shot & motion.
    shot: 0,
    shotChanged: false,
    camPos: new Float32Array([0, -64, 48]),
    camTarget: new Float32Array([0, 62, -52]),
    camFov: 54.0,
    camRoll: 0.0,

    // Autonomous drift phase & harmonics.
    driftPhase: 0.0,
    driftA: 0.0,
    driftB: 0.0,
    driftC: 0.0,
    driftD: 0.0,
  };

  function launchWave(originY, amp, speed) {
    // Shift wave 0 into wave 1 so overlapping triggers never snap an active wave.
    w1Active = w0Active;
    w1Age = w0Age;
    w1Amp = w0Amp;
    w1OriginY = w0OriginY;
    w1Speed = w0Speed;
    for (let b = 0; b < BAND_COUNT; b++) {
      bandWaveHit1[b] = bandWaveHit0[b];
      bandWaveHit0[b] = 0;
    }
    w0Active = true;
    w0Age = 0.0;
    w0Amp = clamp(amp, 0.0, 1.5);
    w0OriginY = clamp(originY, DATUM_Y_MIN - 10.0, DATUM_Y_MAX + 10.0);
    w0Speed = speed;
  }

  function countFlashesInWindow(nowT) {
    let count = 0;
    for (let i = 0; i < FLASH_RING_SIZE; i++) {
      const dt = nowT - flashTimes[i];
      if (dt >= 0.0 && dt < FLASH_WINDOW_S) count++;
    }
    return count;
  }

  function tryAcceptFlash(amp, nowT) {
    if (nowT - lastFlashTime < FLASH_MIN_SPACING_S) {
      totalFlashesSuppressed++;
      return false;
    }
    if (countFlashesInWindow(nowT) >= FLASH_MAX_PER_WINDOW) {
      totalFlashesSuppressed++;
      return false;
    }
    flashTimes[flashHead] = nowT;
    flashHead = (flashHead + 1) % FLASH_RING_SIZE;
    lastFlashTime = nowT;
    flashPeakTimer = FLASH_PEAK_DURATION_S;
    flashPeakAmp = clamp(amp, 0.0, 0.85);
    strobeTailEnv = Math.max(strobeTailEnv, flashPeakAmp * 0.42);
    totalFlashesAccepted++;
    return true;
  }

  function applyTriggers(dropHits, dropPeak, shockHits, shockPeak, hitHits, hitPeak) {
    const datumYNow = DATUM_Y_MIN + datumPos * (DATUM_Y_MAX - DATUM_Y_MIN);

    // Accumulate multiple drop edges inside one frame without losing impulse.
    if (dropHits > 0) {
      const n = Math.min(8, Math.max(1, Math.round(dropHits)));
      const p = clamp(dropPeak > 0 ? dropPeak : 1.0, 0.5, 1.5);
      const gain = p * (1.0 + 0.35 * (n - 1));
      dropPulseEnv = clamp(dropPulseEnv + 0.95 * gain, 0.0, 1.5);
      dropAge = 0.0;
      datumSplitEnv = clamp(datumSplitEnv + 0.75 * gain, 0.0, 1.35);
      datumRippleEnv = clamp(datumRippleEnv + 0.95 * gain, 0.0, 1.5);
      datumRecoilVel += 64.0 * gain; // bold upward tectonic surge (~18 m) on drop -> visibly sweeps across strip with trailing wake!
      shockRecoilVel += 8.2 * gain;
      cumulativeImpulse += gain;
      launchWave(datumYNow, Math.min(1.5, 1.15 * gain), 155.0);
    }

    // Accumulate multiple shock edges inside one frame.
    if (shockHits > 0) {
      const n = Math.min(8, Math.max(1, Math.round(shockHits)));
      const p = clamp(shockPeak > 0 ? shockPeak : 0.75, 0.25, 1.5);
      const totalShock = Math.min(2.6, p * (1.0 + 0.42 * (n - 1)));
      shockEnv = clamp(shockEnv + totalShock * 0.72, 0.0, 1.5);
      shockRecoilVel += totalShock * 6.4;
      datumRippleEnv = clamp(datumRippleEnv + totalShock * 0.55, 0.0, 1.5);
      datumSplitEnv = clamp(datumSplitEnv + totalShock * 0.28, 0.0, 1.35);
      cumulativeImpulse += totalShock;
      // Heavy shocks (>= 0.90) launch a full collapse wave (supports core-only recordings like drowning);
      // routine groove shocks (< 0.90) create a tight ripple/recoil without collapsing idle towers.
      if (dropHits === 0 && p >= 0.88) {
        const waveAmp = clamp((p - 0.55) * 1.15, 0.35, 1.35);
        launchWave(datumYNow, waveAmp, 220.0);
      } else if (dropHits === 0 && collapseSmooth > 0.25) {
        const waveAmp = clamp(totalShock * 0.28, 0.12, 0.55);
        launchWave(datumYNow, waveAmp, 200.0);
      }
    }

    // Accumulate multiple hit edges inside one frame (wide-angle camera kick + datum spark).
    if (hitHits > 0) {
      const n = Math.min(8, Math.max(1, Math.round(hitHits)));
      const p = clamp(hitPeak > 0 ? hitPeak : 1.0, 0.3, 1.2);
      const gain = p * (1.0 + 0.35 * (n - 1));
      hitEnv = clamp(hitEnv + 0.75 * gain, 0.0, 1.4);
      hitFovKick = clamp(hitFovKick + 3.2 * gain, 0.0, 6.0);
      datumRippleEnv = clamp(datumRippleEnv + 0.35 * gain, 0.0, 1.5);
      cumulativeImpulse += gain * 0.6;
    }
  }

  function stepOne(dt) {
    simTime += dt;
    idleClock += dt;

    // 1. Asymmetric followers for fast/slow music controls.
    levelFast = expFollow(levelFast, inLevel, dt, 0.030, 0.20);
    levelSlow = expFollow(levelSlow, inLevel, dt, 0.45, 1.25);
    bassFast = expFollow(bassFast, inBass, dt, 0.022, 0.16);
    bassSlow = expFollow(bassSlow, inBass, dt, 0.35, 1.05);
    beatEnv = expFollow(beatEnv, inBeat, dt, 0.014, 0.17);
    intensityEnv = expFollow(intensityEnv, inIntensity, dt, 0.18, 0.35);
    energyEnv = expFollow(energyEnv, inEnergy, dt, 0.35, 0.65);
    buildEnv = expFollow(buildEnv, inBuild, dt, 0.25, 0.45);
    breakdownEnv = expFollow(breakdownEnv, inBreakdown, dt, 0.40, 0.55);
    dropEnvSmooth = expFollow(dropEnvSmooth, inDropEnv, dt, 0.030, 0.30);
    camSpeedEnv = expFollow(camSpeedEnv, inCamSpeed, dt, 0.35, 0.55);
    glowEnv = expFollow(glowEnv, inGlow, dt, 0.040, 0.22);

    // Circular hue unwrap so 0.99 -> 0.01 never snaps.
    let dh = inHue - prevRawHue;
    if (dh < -0.5) dh += 1.0;
    if (dh > 0.5) dh -= 1.0;
    hueUnwrapped += dh * Math.min(1.0, dt * 3.0);
    prevRawHue = inHue;

    // 2. Autonomous slow drift phase (never halts, never snaps).
    const driftRate = 0.55 + 0.90 * camSpeedEnv;
    driftPhase += dt * driftRate;

    // 3. Heavy basalt shear spring (asymmetric: slower heave apart, heavier damped settle).
    const shearOmega = inShear > shearPos ? 4.2 : 2.8;
    const shearZeta = inShear > shearPos ? 0.92 : 1.05;
    const shearAcc = shearOmega * shearOmega * (inShear - shearPos) - 2.0 * shearZeta * shearOmega * shearVel;
    shearVel += shearAcc * dt;
    shearPos = clamp01(shearPos + shearVel * dt);

    // 4. Datum plane heavy gantry spring (smooths sparse 1.4 Hz Magic updates cleanly).
    const dA = Math.sin((driftPhase / PERIOD_A) * TWO_PI + seedPhaseA);
    const dB = Math.cos((driftPhase / PERIOD_B) * TWO_PI + seedPhaseB);
    const dC = Math.sin((driftPhase / PERIOD_C) * TWO_PI + seedPhaseC);
    const dD = Math.cos((idleClock / PERIOD_D) * TWO_PI + seedPhaseA * 0.5);
    const dE = Math.sin((idleClock / PERIOD_E) * TWO_PI + seedPhaseB * 0.7);

    // Small autonomous breathing on datum & key using balanced incommensurate harmonics.
    const datumTarget = clamp01(inDatum + (0.034 * dA + 0.032 * dC + 0.026 * dD) * (1.0 - 0.35 * breakdownEnv));
    const datumOmega = 3.8;
    const datumZeta = 0.94;
    const datumAcc = datumOmega * datumOmega * (datumTarget - datumPos) - 2.0 * datumZeta * datumOmega * datumVel;
    datumVel += datumAcc * dt;
    datumPos = clamp01(datumPos + datumVel * dt);

    // Physical damped datum recoil spring (surges visibly upward on drop ignition, settles back cleanly to /vj/datum).
    const drAcc = -1.30 * 1.30 * datumRecoilPos - 2.0 * 0.78 * 1.30 * datumRecoilVel;
    datumRecoilVel += drAcc * dt;
    datumRecoilPos = clamp(datumRecoilPos + datumRecoilVel * dt, -14.0, 28.0);

    const datumYNow = clamp(DATUM_Y_MIN + datumPos * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilPos, DATUM_Y_MIN - 6.0, DATUM_Y_MAX + 12.0);
    const datumVelMps = datumVel * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilVel;

    // Lagging wake follows datum plane altitude with a rich 1.6 s phosphorescent trail on passed strata.
    datumWakeY = expFollow(datumWakeY, datumYNow, dt, 1.65, 1.65);
    const sweepSpeedNorm = clamp01(Math.abs(datumVelMps) / 7.5);
    const wakeGapNorm = clamp01(Math.abs(datumYNow - datumWakeY) / 10.0);
    const wakeTarget = clamp01(0.26 + Math.max(sweepSpeedNorm, wakeGapNorm) * 0.74 + dropPulseEnv * 0.50 + shockEnv * 0.30);
    datumWakeStrength = expFollow(datumWakeStrength, wakeTarget, dt, 0.06, 1.65);

    // Datum seam split (opens under shear, build tension, and drop/shock impulses).
    const splitTarget = clamp01(shearPos * 0.75 + buildEnv * 0.30 + collapseSmooth * 0.45);
    datumSplitEnv = expFollow(datumSplitEnv, splitTarget, dt, 0.08, 0.48);

    // Datum ripple excitation (driven by bass, beat, build tension, and impulses).
    const rippleTarget = clamp01(bassFast * 0.55 + beatEnv * 0.35 + buildEnv * 0.45 + shockEnv * 0.55);
    datumRippleEnv = expFollow(datumRippleEnv, rippleTarget, dt, 0.025, 0.28);

    // 5. Raking key light azimuth spring (smooths sparse 1.4 Hz Magic updates).
    const keyTarget = clamp01(inKey + 0.034 * dB + 0.030 * dE + 0.020 * dA);
    const keyOmega = 2.2;
    const keyZeta = 0.98;
    const keyAcc = keyOmega * keyOmega * (keyTarget - keyPos) - 2.0 * keyZeta * keyOmega * keyVel;
    keyVel += keyAcc * dt;
    keyPos = clamp01(keyPos + keyVel * dt);

    // 6. Collapse envelope & travelling wave propagation across 8 architectural elevation bands.
    collapseSmooth = expFollow(collapseSmooth, inCollapse, dt, 0.045, 0.32);

    if (w0Active) {
      w0Age += dt;
      if (w0Age > 8.0) {
        w0Active = false;
        w0Amp = 0.0;
      }
    }
    if (w1Active) {
      w1Age += dt;
      if (w1Age > 8.0) {
        w1Active = false;
        w1Amp = 0.0;
      }
    }

    const r0 = w0Active ? w0Age * w0Speed : -1.0;
    const r1 = w1Active ? w1Age * w1Speed : -1.0;

    for (let b = 0; b < BAND_COUNT; b++) {
      const by = BAND_CENTERS[b];

      // Charge per-band phosphorescent wake whenever the datum plane passes near this stratum.
      const distDatum = Math.abs(by - datumYNow);
      const nearDatum = Math.max(0.0, 1.0 - distDatum / 26.0);
      const wakeDrive = nearDatum * nearDatum * (0.55 + 0.45 * glowEnv + 0.4 * dropPulseEnv);
      if (wakeDrive > bandGlowWake[b]) {
        bandGlowWake[b] = expFollow(bandGlowWake[b], wakeDrive, dt, 0.04, 1.35);
      } else {
        bandGlowWake[b] *= Math.exp(-dt / 1.45);
      }

      // Check travelling wave arrival at this band's altitude -> impart smooth progressive release impulse.
      if (w0Active && bandWaveHit0[b] === 0 && Math.abs(by - w0OriginY) <= r0) {
        bandWaveHit0[b] = 1;
        const atten = Math.exp(-Math.abs(by - w0OriginY) / 160.0);
        const kick = w0Amp * atten * (1.25 + 1.15 * Math.max(collapseSmooth, dropPulseEnv));
        bandFallVel[b] += kick;
        bandGlowWake[b] = Math.min(1.4, bandGlowWake[b] + 0.85 * w0Amp * atten);
      }
      if (w1Active && bandWaveHit1[b] === 0 && Math.abs(by - w1OriginY) <= r1) {
        bandWaveHit1[b] = 1;
        const atten = Math.exp(-Math.abs(by - w1OriginY) / 160.0);
        bandFallVel[b] += w1Amp * atten * (0.8 + 0.8 * collapseSmooth);
      }

      // Track collapseSmooth with natural ballistic fall-and-re-stack envelope across the 2.5 s strip window.
      let bandTarget = collapseSmooth * 0.90;
      if (w0Active) {
        const d0 = Math.abs(by - w0OriginY);
        const tau0 = Math.max(0.0, w0Age - d0 / w0Speed);
        if (tau0 > 0.0) {
          const waveTail = w0Amp * Math.exp(-tau0 / 0.34) * Math.exp(-d0 / 160.0);
          bandTarget = Math.min(0.95, Math.max(bandTarget * Math.exp(-tau0 * 0.22), waveTail * 0.65 + collapseSmooth * 0.78));
        }
      }

      // Asymmetric gravity fall (progressive heavy basalt detachment) vs crisp damped re-stacking.
      const phase = bandFallPhase[b];
      const vel = bandFallVel[b];
      const falling = bandTarget > phase || vel > 0.05;
      const kSpring = falling ? 18.0 : 16.0;
      const kDamp = falling ? 6.6 : 8.2;
      const acc = kSpring * (bandTarget - phase) - kDamp * vel;
      let nextVel = vel + acc * dt;
      let nextPhase = phase + nextVel * dt;
      if (nextPhase < 0.0) {
        nextPhase = 0.0;
        if (nextVel < 0.0) nextVel *= -0.06;
      } else if (nextPhase > 1.0) {
        nextPhase = 1.0;
        if (nextVel > 0.0) nextVel = 0.0;
      }
      bandFallPhase[b] = nextPhase;
      bandFallVel[b] = nextVel;

      // Excavated void opens sharply on release and closes smoothly as slabs re-seat.
      const voidTarget = clamp01(nextPhase * 1.15);
      bandVoidOpen[b] = expFollow(bandVoidOpen[b], voidTarget, dt, 0.03, 0.24);
    }

    // 7. Impulse envelopes & camera spring-mass recoil.
    shockEnv *= Math.exp(-dt / 0.42);
    hitEnv *= Math.exp(-dt / 0.28);
    hitFovKick *= Math.exp(-dt / 0.24);
    dropPulseEnv *= Math.exp(-dt / 0.55);
    if (dropAge < 99.0) dropAge = Math.min(99.0, dropAge + dt);

    const recoilAcc = -11.5 * 11.5 * shockRecoilPos - 2.0 * 0.58 * 11.5 * shockRecoilVel;
    shockRecoilVel += recoilAcc * dt;
    shockRecoilPos = clamp(shockRecoilPos + shockRecoilVel * dt, -0.8, 1.5);

    // 8. Seizure-safe strobe limiter: sliding 1.0 s window (<= 3 flashes/s) & <= 2 frames peak.
    const rawStrobeHigh = inStrobe >= FLASH_ONSET_THRESH;
    if (rawStrobeHigh && !prevRawStrobeHigh) {
      tryAcceptFlash(inStrobe, simTime);
    } else if (rawStrobeHigh && flashPeakTimer <= 0.0 && simTime - lastFlashTime >= FLASH_MIN_SPACING_S) {
      // Sustained high strobe re-checks window safely (never exceeds 3/s).
      tryAcceptFlash(inStrobe, simTime);
    }
    prevRawStrobeHigh = rawStrobeHigh;

    if (flashPeakTimer > 0.0) {
      flashPeakTimer = Math.max(0.0, flashPeakTimer - dt);
    } else {
      flashPeakAmp = 0.0;
    }
    strobeTailEnv *= Math.exp(-dt / 0.14);
  }

  function writeOutputs() {
    const dA = Math.sin((driftPhase / PERIOD_A) * TWO_PI + seedPhaseA);
    const dB = Math.cos((driftPhase / PERIOD_B) * TWO_PI + seedPhaseB);
    const dC = Math.sin((driftPhase / PERIOD_C) * TWO_PI + seedPhaseC);
    const dD = Math.cos((idleClock / PERIOD_D) * TWO_PI + seedPhaseA * 0.5);
    const dE = Math.sin((idleClock / PERIOD_E) * TWO_PI + seedPhaseB * 0.7);

    state.simTime = simTime;
    state.driftPhase = driftPhase;
    state.driftA = dA;
    state.driftB = dB;
    state.driftC = dC;
    state.driftD = dD;

    // Architectural shear (heavy basalt cantilevers).
    state.shear = shearPos;
    state.shearMeters = shearPos * 9.8;
    state.shearLiftMeters = shearPos * 2.8;
    state.bassTremor = bassFast * 0.55 + shockEnv * 0.45;

    // Collapse summary.
    let fallSum = 0.0;
    for (let b = 0; b < BAND_COUNT; b++) fallSum += bandFallPhase[b];
    state.collapse = collapseSmooth;
    state.collapseDepth = clamp(fallSum / BAND_COUNT, 0.0, 1.25);
    state.wave0Age = w0Age;
    state.wave0Amp = w0Amp;
    state.wave0OriginY = w0OriginY;
    state.wave0Radius = w0Active ? w0Age * w0Speed : 0.0;
    state.wave1Age = w1Age;
    state.wave1Amp = w1Amp;
    state.wave1OriginY = w1OriginY;
    state.wave1Radius = w1Active ? w1Age * w1Speed : 0.0;

    // Focal character: active tectonic datum plane.
    const datumYNow = clamp(DATUM_Y_MIN + datumPos * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilPos, DATUM_Y_MIN - 6.0, DATUM_Y_MAX + 12.0);
    state.datumNorm = datumPos;
    state.datumY = datumYNow;
    state.datumVelocity = datumVel * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilVel;
    state.datumTilt = clamp(
      (datumVel * 0.42) + 0.032 * dB + 0.025 * shearPos * dA,
      -0.16,
      0.16
    );
    state.datumRippleAmp = clamp(0.10 + datumRippleEnv * 0.90, 0.0, 1.5);
    state.datumRippleFreq = 1.0 + buildEnv * 1.45 + dropPulseEnv * 1.1 + bassFast * 0.5;
    state.datumSplitWidth = clamp(
      0.12 + datumSplitEnv * 1.85 + dropPulseEnv * 0.95,
      0.10,
      3.4
    );

    const flashActive = flashPeakTimer > 0.0;
    const strobeFlash = flashActive ? flashPeakAmp : Math.min(0.32, strobeTailEnv);
    state.strobePeakActive = flashActive;
    state.strobeFlash = clamp(strobeFlash, 0.0, 0.85);
    state.flashesAccepted = totalFlashesAccepted;
    state.flashesSuppressed = totalFlashesSuppressed;

    // Datum HDR radiance & core energy (disciplined to avoid whiteout and stay in cobalt OKLCH 264).
    const intScale = 0.64 + 0.72 * intensityEnv;
    const bdDim = 1.0 - 0.24 * breakdownEnv;
    state.datumGlow = clamp(
      (1.25 + glowEnv * 1.95 + beatEnv * 0.45 + dropPulseEnv * 1.35 + strobeFlash * 0.75) * intScale * bdDim,
      0.65,
      4.5
    );
    state.datumCoreGain = clamp(
      (1.75 + glowEnv * 1.85 + buildEnv * 0.45 + dropPulseEnv * 1.20 + strobeFlash * 0.65) * intScale,
      0.90,
      4.4
    );
    state.datumWakeY = datumWakeY;
    state.datumWakeStrength = clamp01(datumWakeStrength);

    // Raking key light: key=0 grazing left (-68 deg), key=1 grazing right (+68 deg).
    state.keyNorm = keyPos;
    const azimuth = (keyPos - 0.5) * 2.35; // -1.175 .. +1.175 rad (~ +-67 deg)
    state.keyAzimuth = azimuth;
    // Grazing directional vector: strong lateral X so vertical fluted piers get sharp chiaroscuro.
    const kx = Math.sin(azimuth) * 0.94;
    const ky = 0.34 + 0.06 * levelSlow - 0.05 * buildEnv;
    const kz = 0.18 + 0.16 * Math.cos(azimuth);
    const kLen = Math.hypot(kx, ky, kz) || 1.0;
    state.keyDir[0] = kx / kLen;
    state.keyDir[1] = ky / kLen;
    state.keyDir[2] = kz / kLen;

    // Disciplined HDR lighting ratios (zero ambient floor lift; rich carved basalt + sharp steel glints).
    state.keyIntensity = clamp(
      (2.15 + levelSlow * 1.35 + levelFast * 0.50 + dropEnvSmooth * 0.55 + dropPulseEnv * 0.45) * intScale * bdDim,
      1.15,
      4.3
    );
    state.counterIntensity = clamp(
      (0.42 + levelSlow * 0.28 + bassSlow * 0.16) * intScale * bdDim,
      0.22,
      1.05
    );
    // Zero flat ambient lift; tiny canyon bounce only.
    state.fillIntensity = clamp(0.025 + levelSlow * 0.035 + dropEnvSmooth * 0.025, 0.015, 0.10);

    // Post-processing settings handed to ctx.post (bounded against whiteout).
    state.exposure = clamp(0.92 + intensityEnv * 0.20 + strobeFlash * 0.08, 0.80, 1.18);
    state.bloomStrength = clamp(
      0.16 + glowEnv * 0.11 + dropPulseEnv * 0.09 + strobeFlash * 0.07,
      0.10,
      0.38
    );
    state.bloomThreshold = 1.24;
    state.bloomRadius = 0.22;

    const huePhase = ((hueUnwrapped % 1.0) + 1.0) % 1.0;
    state.huePhase = huePhase;
    writeCobaltRgb(huePhase, state.cobaltRgb);

    // Impulses & song-arc tension/poise.
    state.shockEnv = shockEnv;
    state.shockRecoil = shockRecoilPos;
    state.hitEnv = hitEnv;
    state.dropPulse = dropPulseEnv;
    state.dropEnv = dropEnvSmooth;
    state.dropAge = dropAge;
    state.buildTension = buildEnv;
    state.breakdownPoise = breakdownEnv;
    state.beatPulse = beatEnv;
    state.cumulativeImpulse = cumulativeImpulse;

    // Camera selection & collision-safe trajectories for all 4 shots (min(cam, 3)).
    const shot = Math.min(3, Math.max(0, Math.round(inCam)));
    state.shotChanged = shot !== prevShot;
    prevShot = currentShot;
    currentShot = shot;
    state.shot = shot;

    const motionAmp = (0.45 + 0.85 * energyEnv) * (1.0 - 0.35 * breakdownEnv);
    const recoilY = -shockRecoilPos * 1.35;
    const hitZoom = hitFovKick;

    if (shot === 0) {
      // Shot 0: Worm's-eye straight up the chasm (signature hero view).
      state.camPos[0] = (dB * 1.65 + dC * 1.15 + dE * 0.65) * motionAmp;
      state.camPos[1] = -64.0 + (dD * 2.4 + dA * 1.3) * motionAmp + recoilY;
      state.camPos[2] = 48.0 - levelSlow * 3.8 - (dC * 1.9 + dB * 1.2) * motionAmp;
      state.camTarget[0] = (dB * 1.1 + dE * 0.6) * motionAmp;
      state.camTarget[1] = 64.0 + shearPos * 5.0 + dropPulseEnv * 3.0;
      state.camTarget[2] = -54.0;
      state.camFov = clamp(54.0 + hitZoom + dropPulseEnv * 1.5, 48.0, 62.0);
      state.camRoll = clamp((dE * 0.018 + shockRecoilPos * 0.012) * motionAmp, -0.05, 0.05);
    } else if (shot === 1) {
      // Shot 1: Low three-quarter along the right tower with bold black negative-space chasm on the left.
      state.camPos[0] = -12.8 + (dA * 1.2 + dC * 0.5) * motionAmp;
      state.camPos[1] = -42.0 + dD * 3.8 * motionAmp + recoilY * 0.8;
      state.camPos[2] = 40.0 + dB * 2.4 * motionAmp;
      state.camTarget[0] = 16.0 + dE * 1.2 * motionAmp;
      state.camTarget[1] = 48.0 + datumPos * 12.0 + shearPos * 4.0;
      state.camTarget[2] = -68.0;
      state.camFov = clamp(50.0 + hitZoom * 0.85, 44.0, 58.0);
      state.camRoll = clamp((0.020 + dB * 0.014) * motionAmp, -0.06, 0.06);
    } else if (shot === 2) {
      // Shot 2: Intimate low-angle architectural study tracking the datum plane and opposing basalt/steel cliff edges.
      // 22-deg upward tilt + receding 3-pier chasm depth preserves monumental 100 m scale while focusing tightly on the datum seam!
      const focusY = clamp(datumYNow, -8.0, 88.0);
      state.camPos[0] = (dA * 1.1 + dB * 0.45) * motionAmp;
      state.camPos[1] = focusY - 21.0 + dD * 1.5 * motionAmp + recoilY * 0.40;
      state.camPos[2] = 34.0 + dC * 2.2 * motionAmp;
      state.camTarget[0] = dE * 0.9 * motionAmp;
      state.camTarget[1] = focusY + 13.5 + dB * 1.0 * motionAmp;
      state.camTarget[2] = -54.0;
      state.camFov = clamp(44.0 + hitZoom * 0.60, 38.0, 52.0);
      state.camRoll = clamp((dA * 0.008 - state.datumTilt * 0.14) * motionAmp, -0.04, 0.04);
    } else {
      // Shot 3: High looking down into the pitch-black abyss across both towers and datum seam.
      state.camPos[0] = (dB * 2.2 + dA * 0.8) * motionAmp;
      state.camPos[1] = 148.0 + dD * 4.0 * motionAmp - recoilY * 0.6;
      state.camPos[2] = 26.0 + dC * 3.0 * motionAmp;
      state.camTarget[0] = dE * 1.5 * motionAmp;
      state.camTarget[1] = -34.0 + datumPos * 12.0;
      state.camTarget[2] = -64.0;
      state.camFov = clamp(52.0 + hitZoom * 0.9, 46.0, 60.0);
      state.camRoll = clamp(dC * 0.02 * motionAmp, -0.05, 0.05);
    }
  }

  function update(f) {
    const c = (f && f.c) || DEFAULTS;
    const hits = (f && f.hits) || null;
    const peak = (f && f.peak) || null;

    // Sanitize all inputs against NaN / Inf / missing / out-of-range.
    inLevel = clamp01(finite(c.level, DEFAULTS.level));
    inBass = clamp01(finite(c.bass, DEFAULTS.bass));
    inBeat = clamp01(finite(c.beat, DEFAULTS.beat));
    inHue = clamp01(finite(c.hue, DEFAULTS.hue));
    inIntensity = clamp01(finite(c.intensity, DEFAULTS.intensity));
    inStrobe = clamp01(finite(c.strobe, DEFAULTS.strobe));
    inEnergy = clamp01(finite(c.energy, DEFAULTS.energy));
    inBuild = clamp01(finite(c.build, DEFAULTS.build));
    inBreakdown = clamp01(finite(c.breakdown, DEFAULTS.breakdown));
    inDropEnv = clamp01(finite(c.drop_env, DEFAULTS.drop_env));

    // Scene rows: keep contract defaults when absent; never re-derive from build or drop.
    inShear = clamp01(finite(c.shear, DEFAULTS.shear));
    inCollapse = clamp01(finite(c.collapse, DEFAULTS.collapse));
    inDatum = clamp01(finite(c.datum, DEFAULTS.datum));
    inGlow = clamp01(finite(c.glow, DEFAULTS.glow));
    inKey = clamp01(finite(c.key, DEFAULTS.key));
    inCamSpeed = clamp01(finite(c.cam_speed, DEFAULTS.cam_speed));
    inCam = clamp(Math.round(finite(c.cam, DEFAULTS.cam)), 0, 11);

    const dropHits = hits ? clamp(Math.round(finite(hits.drop, 0)), 0, 32) : 0;
    const dropPeak = peak ? clamp(finite(peak.drop, 0), 0, 1.5) : 0;
    const shockHits = hits ? clamp(Math.round(finite(hits.shock, 0)), 0, 32) : 0;
    const shockPeak = peak ? clamp(finite(peak.shock, 0), 0, 1.5) : 0;
    const hitHits = hits ? clamp(Math.round(finite(hits.hit, 0)), 0, 32) : 0;
    const hitPeak = peak ? clamp(finite(peak.hit, 0), 0, 1.5) : 0;

    const rawDt = f ? finite(f.dt, 0) : 0;
    const dt = clamp(rawDt, 0.0, MAX_FRAME_DT);
    accum += dt;

    let steps = 0;
    while (accum + 1e-9 >= FIXED_DT && steps < MAX_SUBSTEPS) {
      accum = Math.max(0.0, accum - FIXED_DT);
      stepOne(FIXED_DT);
      steps++;
    }
    state.substeps = steps;

    // Apply this frame's trigger impulses at the exact end-of-frame timestamp so 30/60/120 fps
    // inject triggers at the exact same simulation time with machine-precision trajectory invariance.
    if (dropHits > 0 || shockHits > 0 || hitHits > 0) {
      applyTriggers(dropHits, dropPeak, shockHits, shockPeak, hitHits, hitPeak);
    }

    writeOutputs();
    return state;
  }

  writeOutputs();
  return { update, state };
}
