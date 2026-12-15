// Pure control and kinematic core for Gravity Lattice.
// Zero three.js / DOM dependencies; zero per-frame heap allocations; zero state-name branching.
// Maps kit frame `f` ({ t, dt, c, hits, peak }) through fixed 1/120 s substeps
// into bounded, mass-weighted architectural kinematics:
//   - Orthogonal control axes (shear -> cantilevers & voids, collapse -> yield/suspension/calving,
//     datum -> living interference seam, glow -> optical energy, key -> directional chiaroscuro)
//   - Stateful hysteresis, fracture yield thresholds, 12 staggered ballistic calving waves,
//     slow weighty tumble (0.35..1.13 rad/s), impact shatter timers, dust excitation, and slow re-assembly.

export const FIXED_DT = 1 / 120;
export const BAND_COUNT = 8;
export const WAVE_COUNT = 12;
export const BAND_Y_MIN = -40.0;
export const BAND_Y_MAX = 200.0;
export const DATUM_Y_MIN = -22.0;
export const DATUM_Y_MAX = 96.0;

// Calibrated cobalt OKLCH bounds (Planet keeps 230..290 clear) & frame-rate-invariant beat envelope constants.
export const COBALT_HUE_MIN_DEG = 245.0;
export const COBALT_HUE_MAX_DEG = 285.0;
export const BEAT_TAU_ATTACK = 0.0065; // 90% rise in ~15 ms (< 30 ms)
export const BEAT_TAU_DECAY = 0.19;    // 1/e decay in 190 ms (within 150..250 ms)

// Fracture hysteresis thresholds (separates sub-yield suspension from super-yield ballistic calving).
export const FRACTURE_YIELD_THRESH = 0.58;
export const FRACTURE_RELOCK_THRESH = 0.14;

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

// Staggered calving schedules across 12 architectural cluster waves (0.00 s .. 1.98 s).
// Smooth weighty breakaway from rest -> accelerating gravity fall (44..56 m/s^2) plunging 175..215 m
// deep down the chasm into a lower rubble field before slowly re-ascending (zero abrupt snap on strip00->01!).
export const WAVE_CALVE_DELAY = new Float32Array([
  0.00, 0.04, 0.10, 0.18, 0.28, 0.42, 0.60, 0.82, 1.08, 1.36, 1.66, 1.98,
]);
const WAVE_INIT_VEL = new Float32Array([
  46.0, 44.0, 42.0, 40.0, 38.0, 36.0, 34.0, 32.0, 30.0, 28.0, 26.0, 24.0,
]);
const WAVE_GRAVITY = new Float32Array([
  44.0, 46.0, 48.0, 50.0, 46.0, 44.0, 46.0, 48.0, 44.0, 46.0, 48.0, 50.0,
]);
export const WAVE_MAX_DROP = new Float32Array([
  184.0, 194.0, 202.0, 210.0, 190.0, 178.0, 188.0, 198.0, 176.0, 186.0, 196.0, 206.0,
]);
const WAVE_RUBBLE_DWELL = new Float32Array([
  0.80, 0.90, 1.00, 1.10, 1.20, 1.28, 1.36, 1.44, 1.42, 1.48, 1.54, 1.60,
]);
const WAVE_CLIMB_SPEED = new Float32Array([
  32.0, 33.0, 34.0, 35.0, 33.0, 30.0, 31.0, 32.0, 29.0, 30.0, 31.0, 32.0,
]);
export const WAVE_ANG_SPEED = new Float32Array(WAVE_COUNT);
for (let w = 0; w < WAVE_COUNT; w++) {
  // Architectural slow tumble strictly in [0.35, 1.13] rad/s.
  WAVE_ANG_SPEED[w] = 0.35 + (((w * 0.6180339887) % 1.0) * 0.78);
}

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

function smoothstep(edge0, edge1, x) {
  const t = clamp01((x - edge0) / Math.max(1e-6, edge1 - edge0));
  return t * t * (3.0 - 2.0 * t);
}

function expFollow(cur, target, dt, tauAttack, tauRelease) {
  const tau = target > cur ? tauAttack : tauRelease;
  const k = 1 - Math.exp(-dt / Math.max(1e-4, tau));
  return cur + (target - cur) * k;
}

function softCap(x, knee, ceiling) {
  if (x <= knee) return x;
  const head = Math.max(1e-4, ceiling - knee);
  const excess = x - knee;
  return knee + head * (excess / (excess + head));
}

// Precomputed vertical band centers (-40..+200 m -> 8 bands of 30 m).
export const BAND_CENTERS = new Float32Array(BAND_COUNT);
for (let b = 0; b < BAND_COUNT; b++) {
  BAND_CENTERS[b] = BAND_Y_MIN + ((b + 0.5) / BAND_COUNT) * (BAND_Y_MAX - BAND_Y_MIN);
}

function rawOklchToLinearSrgb(L, C, hueDeg, outRgb) {
  const hr = (hueDeg * Math.PI) / 180.0;
  const a = C * Math.cos(hr);
  const b = C * Math.sin(hr);
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = L - 0.0894841775 * a - 1.2914855480 * b;
  const l = l_ * l_ * l_;
  const m = m_ * m_ * m_;
  const s = s_ * s_ * s_;
  outRgb[0] = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s;
  outRgb[1] = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s;
  outRgb[2] = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s;
}

// Gamut-safe OKLCH -> linear sRGB conversion (zero allocations, clamps chroma cleanly into [0, 1]^3).
export function oklchToLinearSrgb(L, C, hueDeg, outRgb) {
  const cClamped = Math.max(0.0, finite(C, 0.0));
  const lClamped = clamp01(finite(L, 0.5));
  const h = finite(hueDeg, 264.0);
  rawOklchToLinearSrgb(lClamped, cClamped, h, outRgb);
  if (
    outRgb[0] >= 0.0 && outRgb[1] >= 0.0 && outRgb[2] >= 0.0 &&
    outRgb[0] <= 1.0 && outRgb[1] <= 1.0 && outRgb[2] <= 1.0
  ) {
    return outRgb;
  }
  let lo = 0.0;
  let hi = cClamped;
  let bestR = lClamped;
  let bestG = lClamped;
  let bestB = lClamped;
  rawOklchToLinearSrgb(lClamped, 0.0, h, outRgb);
  bestR = clamp01(outRgb[0]);
  bestG = clamp01(outRgb[1]);
  bestB = clamp01(outRgb[2]);
  for (let i = 0; i < 18; i++) {
    const mid = 0.5 * (lo + hi);
    rawOklchToLinearSrgb(lClamped, mid, h, outRgb);
    if (
      outRgb[0] >= 0.0 && outRgb[1] >= 0.0 && outRgb[2] >= 0.0 &&
      outRgb[0] <= 1.0 && outRgb[1] <= 1.0 && outRgb[2] <= 1.0
    ) {
      bestR = outRgb[0];
      bestG = outRgb[1];
      bestB = outRgb[2];
      lo = mid;
    } else {
      hi = mid;
    }
  }
  outRgb[0] = bestR;
  outRgb[1] = bestG;
  outRgb[2] = bestB;
  return outRgb;
}

// Post-AgX calibrated cobalt-indigo chromaticity sweeping monotonically inside OKLCH 245..285 deg.
// Pre-compensates AgX radiance-dependent hue splay so both glow=0 and glow=1 stay strictly inside 245..285 deg.
export function writeCobaltRgb(hueNorm, outRgb, glowDrive = 0.4) {
  const h01 = clamp01(finite(hueNorm, 0.0));
  const g = clamp01(finite(glowDrive, 0.4));
  // Monotonic input sweep calibrated so post-AgX sRGB OKLCH lands cleanly in ~248..282 deg across glow=0..1.
  const hIn = 254.2 + h01 * 30.6;
  const dev = hIn - 267.0;
  const hComp = clamp(hIn - dev * (0.14 * g) + (1.0 - h01) * (1.2 * g), 248.0, 284.5);
  oklchToLinearSrgb(0.54, 0.24, hComp, outRgb);
  const peak = Math.max(outRgb[0], outRgb[1], outRgb[2], 1e-4);
  const scale = 1.44 / peak;
  outRgb[0] = Math.max(0.024, outRgb[0] * scale);
  outRgb[1] = Math.max(0.034, outRgb[1] * scale);
  outRgb[2] = Math.max(0.10, outRgb[2] * scale);
  return outRgb;
}

// Luminance-normalized key & counter light temperature shift: cold steel (hue=0) -> neutral (0.5) -> warm sodium-grey (hue=1).
// Keeps stone low-chroma (post-AgX OKLCH C <= 0.020) across the full sweep.
export function writeKeyLightRgb(hueNorm, outKeyRgb, outCounterRgb) {
  const h = clamp01(finite(hueNorm, 0.0));
  let kr, kg, kb;
  let cr, cg, cb;
  if (h <= 0.5) {
    const t = h * 2.0;
    kr = 0.895 + (0.980 - 0.895) * t;
    kg = 0.988 + (0.985 - 0.988) * t;
    kb = 1.163 + (1.000 - 1.163) * t;
    cr = 0.820 + (0.920 - 0.820) * t;
    cg = 0.920 + (0.940 - 0.920) * t;
    cb = 1.120 + (0.980 - 1.120) * t;
  } else {
    const t = (h - 0.5) * 2.0;
    kr = 0.980 + (1.158 - 0.980) * t;
    kg = 0.985 + (0.962 - 0.985) * t;
    kb = 1.000 + (0.736 - 1.000) * t;
    cr = 0.920 + (1.100 - 0.920) * t;
    cg = 0.940 + (0.940 - 0.940) * t;
    cb = 0.980 + (0.740 - 0.980) * t;
  }
  outKeyRgb[0] = kr;
  outKeyRgb[1] = kg;
  outKeyRgb[2] = kb;
  if (outCounterRgb) {
    outCounterRgb[0] = cr;
    outCounterRgb[1] = cg;
    outCounterRgb[2] = cb;
  }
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
  let datumScanPhase = 0.0;
  let suspendDriftPhase = 0.0;
  let beatWavePhase = 0.0;
  let bassPhase = 0.0;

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

  // Monotonic smoothed hue (0..1 -> OKLCH 245..285 cobalt + cold steel to warm sodium-grey key).
  let hueEnv = DEFAULTS.hue;

  // Heavy second-order spring states (basalt shear, datum gantry, raking key azimuth).
  let shearPos = DEFAULTS.shear;
  let shearVel = 0.0;

  let datumPos = DEFAULTS.datum;
  let datumVel = 0.0;
  let datumRecoilPos = 0.0;
  let datumRecoilVel = 0.0;
  let datumWakeY = DATUM_Y_MIN + DEFAULTS.datum * (DATUM_Y_MAX - DATUM_Y_MIN);
  let datumWakeStrength = 0.0;
  let datumSplitEnv = 0.0;
  let datumRippleEnv = 0.0;

  let keyPos = DEFAULTS.key;
  let keyVel = 0.0;

  // Orthogonal kinematic regimes: sub-yield suspension vs super-yield hysteretic ballistic calving.
  let collapseSmooth = DEFAULTS.collapse;
  let suspendEnv = 0.0;
  let fractureArmed = false;
  let calveClock = 99.0;
  let dustExcitation = 0.0;
  let shockCollapseDrive = 0.0;

  // 12 independent staggered ballistic calving waves (pre-allocated TypedArrays, zero heap allocs).
  // waveMode: 0 = INTACT, 1 = FALLING, 2 = RUBBLE_DWELL, 3 = REASCENDING.
  const waveMode = new Uint8Array(WAVE_COUNT);
  const waveFallY = new Float32Array(WAVE_COUNT);      // vertical drop distance in meters (0..maxDrop)
  const waveVelY = new Float32Array(WAVE_COUNT);       // downward velocity (m/s)
  const waveAngle = new Float32Array(WAVE_COUNT);      // accumulated tumble angle (rad)
  const waveAngVel = new Float32Array(WAVE_COUNT);     // active angular velocity (rad/s)
  const waveShatter = new Float32Array(WAVE_COUNT);    // 0..1 impact shatter / rubble field intensity
  const waveVoid = new Float32Array(WAVE_COUNT);       // 0..1 open tower socket cavity
  const waveLateral = new Float32Array(WAVE_COUNT);    // 0..1 outward chasm displacement
  const waveDwell = new Float32Array(WAVE_COUNT);      // seconds spent in rubble dwell

  // 2 overlapping optical wave-crest rings for datum seam shock visualization.
  let w0Active = false;
  let w0Age = 99.0;
  let w0Amp = 0.0;
  let w0OriginY = DATUM_Y_MIN + 0.5 * (DATUM_Y_MAX - DATUM_Y_MIN);
  let w0Speed = 148.0;

  let w1Active = false;
  let w1Age = 99.0;
  let w1Amp = 0.0;
  let w1OriginY = w0OriginY;
  let w1Speed = 148.0;

  // Per-band summary & datum wake arrays (kept for compatibility and band-level wake glow).
  const bandFallPhase = new Float32Array(BAND_COUNT);
  const bandVoidOpen = new Float32Array(BAND_COUNT);
  const bandGlowWake = new Float32Array(BAND_COUNT);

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

    // Architectural shear & cantilevered floor bands (orthogonal axis from /vj/shear).
    shear: DEFAULTS.shear,
    cantileverExtend: 0.0,
    cantileverMeters: 0.0,
    bandVoidGapMeters: 0.0,
    shearMeters: 0.0,
    shearLiftMeters: 0.0,
    bassTremor: 0.0,
    bassDrive: 0.0,
    bassDustLift: 0.0,
    bassShudderAmp: 0.0,
    bassPhase: 0.0,

    // Sub-yield poised suspension (orthogonal axis for sub-yield collapse / breakdown).
    suspendAmount: 0.0,
    suspendDriftPhase: 0.0,

    // Super-yield staggered ballistic calving, impact shatter, dust, and slow re-assembly.
    collapse: 0.0,
    collapseDepth: 0.0,
    fractureArmed: false,
    calveClock: 99.0,
    activeFallingCount: 0,
    rubbleActiveCount: 0,
    reascendingCount: 0,
    meanWaveFallY: 0.0,
    meanWaveVoid: 0.0,
    totalShatter: 0.0,
    dustExcitation: 0.0,
    waveMode,
    waveFallY,
    waveVelY,
    waveAngle,
    waveAngVel,
    waveShatter,
    waveVoid,
    waveLateral,

    // Optical shock crest slots + per-band summaries.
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

    // Focal character: living modulated tectonic datum interference/scan sheet.
    datumNorm: DEFAULTS.datum,
    datumY: w0OriginY,
    datumVelocity: 0.0,
    datumTilt: 0.0,
    datumRippleAmp: 0.0,
    datumRippleFreq: 1.0,
    datumSplitWidth: 0.0,
    datumSplitFrac: 0.0,
    datumScanPhase: 0.0,
    datumFlicker: 1.0,
    datumGlow: 1.0,
    datumCoreGain: 2.0,
    datumStrandThick: 0.95,
    datumBounceDecay: 0.34,
    glowDrive: 0.244,
    datumWakeY: w0OriginY,
    datumWakeStrength: 0.0,

    // Lighting & palette.
    keyNorm: DEFAULTS.key,
    keyAzimuth: 0.0,
    keyDir: new Float32Array([-0.86, 0.34, 0.38]),
    keyCol: new Float32Array([0.895, 0.988, 1.163]),
    counterCol: new Float32Array([0.820, 0.920, 1.120]),
    keyIntensity: 3.4,
    counterIntensity: 0.45,
    fillIntensity: 0.03,
    exposure: 1.0,
    bloomStrength: 0.20,
    bloomThreshold: 1.24,
    bloomRadius: 0.22,
    cobaltRgb: new Float32Array([0.025, 0.298, 1.44]),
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
    beatWavePhase: 0.0,
    beatEdgeFlash: 0.0,
    strobeFlash: 0.0,
    strobePeakActive: false,
    flashesAccepted: 0,
    flashesSuppressed: 0,
    cumulativeImpulse: 0.0,

    // Camera shot & motion.
    shot: 0,
    shotChanged: false,
    camPos: new Float32Array([0, -56, 52]),
    camTarget: new Float32Array([0, 68, -56]),
    camFov: 52.0,
    camRoll: 0.0,

    // Autonomous drift phase & harmonics.
    driftPhase: 0.0,
    driftA: 0.0,
    driftB: 0.0,
    driftC: 0.0,
    driftD: 0.0,
  };

  function launchOpticalWave(originY, amp, speed) {
    w1Active = w0Active;
    w1Age = w0Age;
    w1Amp = w0Amp;
    w1OriginY = w0OriginY;
    w1Speed = w0Speed;
    w0Active = true;
    w0Age = 0.0;
    w0Amp = clamp(amp, 0.0, 1.5);
    w0OriginY = clamp(originY, DATUM_Y_MIN - 10.0, DATUM_Y_MAX + 10.0);
    w0Speed = speed;
  }

  function armFractureCascade(forceRestart) {
    if (!fractureArmed || forceRestart) {
      fractureArmed = true;
      calveClock = 0.0;
    }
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

    if (dropHits > 0) {
      const n = Math.min(8, Math.max(1, Math.round(dropHits)));
      const p = clamp(dropPeak > 0 ? dropPeak : 1.0, 0.5, 1.5);
      const gain = p * (1.0 + 0.35 * (n - 1));
      dropPulseEnv = clamp(dropPulseEnv + 0.95 * gain, 0.0, 1.5);
      dropAge = 0.0;
      datumSplitEnv = clamp(datumSplitEnv + 0.72 * gain, 0.0, 1.35);
      datumRippleEnv = clamp(datumRippleEnv + 1.15 * gain, 0.0, 1.5);
      // Smooth heavy surge (no abrupt strip00->01 teleport jump!)
      datumRecoilVel += 32.0 * gain;
      shockRecoilVel += 7.5 * gain;
      dustExcitation = clamp(dustExcitation + 0.42 * gain, 0.0, 1.5);
      cumulativeImpulse += gain;
      launchOpticalWave(datumYNow, Math.min(1.5, 1.15 * gain), 155.0);
      armFractureCascade(true);
    }

    if (shockHits > 0) {
      const n = Math.min(8, Math.max(1, Math.round(shockHits)));
      const p = clamp(shockPeak > 0 ? shockPeak : 0.75, 0.25, 1.5);
      const totalShock = Math.min(2.6, p * (1.0 + 0.42 * (n - 1)));
      shockEnv = clamp(shockEnv + totalShock * 0.72, 0.0, 1.5);
      shockRecoilVel += totalShock * 6.0;
      datumRippleEnv = clamp(datumRippleEnv + totalShock * 0.55, 0.0, 1.5);
      datumSplitEnv = clamp(datumSplitEnv + totalShock * 0.26, 0.0, 1.35);
      cumulativeImpulse += totalShock;
      // Heavy shocks (>= 0.88) arm calving on core-only recordings (e.g. drowning) cleanly.
      if (dropHits === 0 && p >= 0.88) {
        shockCollapseDrive = clamp(Math.max(shockCollapseDrive, 0.75 + (p - 0.88) * 0.6), 0.0, 1.2);
        launchOpticalWave(datumYNow, clamp((p - 0.55) * 1.15, 0.35, 1.35), 210.0);
        armFractureCascade(dropAge > 2.4);
      } else if (dropHits === 0 && collapseSmooth > 0.25) {
        launchOpticalWave(datumYNow, clamp(totalShock * 0.28, 0.12, 0.55), 195.0);
      }
    }

    if (hitHits > 0) {
      const n = Math.min(8, Math.max(1, Math.round(hitHits)));
      const p = clamp(hitPeak > 0 ? hitPeak : 1.0, 0.3, 1.2);
      const gain = p * (1.0 + 0.35 * (n - 1));
      hitEnv = clamp(hitEnv + 0.75 * gain, 0.0, 1.4);
      hitFovKick = clamp(hitFovKick + 3.0 * gain, 0.0, 5.5);
      datumRippleEnv = clamp(datumRippleEnv + 0.35 * gain, 0.0, 1.5);
      cumulativeImpulse += gain * 0.6;
    }
  }

  function stepOne(dt) {
    simTime += dt;
    idleClock += dt;

    // 1. Asymmetric followers for fast/slow controls (integrated at fixed 1/120 s for exact 30/60/120 Hz timing).
    levelFast = expFollow(levelFast, inLevel, dt, 0.030, 0.20);
    levelSlow = expFollow(levelSlow, inLevel, dt, 0.45, 1.25);
    bassFast = expFollow(bassFast, inBass, dt, 0.018, 0.14);
    bassSlow = expFollow(bassSlow, inBass, dt, 0.085, 0.35);
    beatEnv = expFollow(beatEnv, inBeat, dt, BEAT_TAU_ATTACK, BEAT_TAU_DECAY);
    intensityEnv = expFollow(intensityEnv, inIntensity, dt, 0.18, 0.35);
    energyEnv = expFollow(energyEnv, inEnergy, dt, 0.35, 0.65);
    buildEnv = expFollow(buildEnv, inBuild, dt, 0.08, 0.45);
    breakdownEnv = expFollow(breakdownEnv, inBreakdown, dt, 0.38, 0.50);
    dropEnvSmooth = expFollow(dropEnvSmooth, inDropEnv, dt, 0.030, 0.30);
    camSpeedEnv = expFollow(camSpeedEnv, inCamSpeed, dt, 0.08, 0.40);
    glowEnv = expFollow(glowEnv, inGlow, dt, 0.032, 0.14);
    hueEnv = expFollow(hueEnv, inHue, dt, 0.045, 0.045);

    // 2. Autonomous slow drift, living datum scan phase, dt-integrated beat pulse wave & bass shudder phase.
    const driftRate = 0.55 + 0.90 * camSpeedEnv;
    driftPhase += dt * driftRate;
    const scanRate = 0.85 + 1.85 * buildEnv + 2.20 * dropPulseEnv - 0.50 * breakdownEnv;
    datumScanPhase += dt * Math.max(0.20, scanRate);
    suspendDriftPhase += dt * (0.45 + 0.35 * breakdownEnv);
    const beatCurStep = 0.45 * beatEnv + 0.55 * Math.pow(beatEnv, 1.45);
    const bassCurStep = 0.40 * bassFast + 0.60 * Math.pow(bassFast, 1.35);
    beatWavePhase = (beatWavePhase + dt * (2.8 + 4.8 * beatCurStep)) % 1000.0;
    bassPhase = (bassPhase + dt * (20.0 + 12.0 * bassCurStep)) % (TWO_PI * 1000.0);

    // 3. Heavy basalt shear spring (drives cantilevered floor bands & deep horizontal voids).
    const shearOmega = inShear > shearPos ? 4.0 : 2.6;
    const shearZeta = inShear > shearPos ? 0.92 : 1.05;
    const shearAcc = shearOmega * shearOmega * (inShear - shearPos) - 2.0 * shearZeta * shearOmega * shearVel;
    shearVel += shearAcc * dt;
    shearPos = clamp01(shearPos + shearVel * dt);

    // 4. Datum plane heavy gantry spring + autonomous breathing.
    const dA = Math.sin((driftPhase / PERIOD_A) * TWO_PI + seedPhaseA);
    const dB = Math.cos((driftPhase / PERIOD_B) * TWO_PI + seedPhaseB);
    const dC = Math.sin((driftPhase / PERIOD_C) * TWO_PI + seedPhaseC);
    const dD = Math.cos((idleClock / PERIOD_D) * TWO_PI + seedPhaseA * 0.5);
    const dE = Math.sin((idleClock / PERIOD_E) * TWO_PI + seedPhaseB * 0.7);

    const datumTarget = clamp01(inDatum + (0.032 * dA + 0.028 * dC + 0.024 * dD) * (1.0 - 0.35 * breakdownEnv));
    const datumOmega = 3.8;
    const datumZeta = 0.94;
    const datumAcc = datumOmega * datumOmega * (datumTarget - datumPos) - 2.0 * datumZeta * datumOmega * datumVel;
    datumVel += datumAcc * dt;
    datumPos = clamp01(datumPos + datumVel * dt);

    const drAcc = -1.45 * 1.45 * datumRecoilPos - 2.0 * 0.52 * 1.45 * datumRecoilVel;
    datumRecoilVel += drAcc * dt;
    datumRecoilPos = clamp(datumRecoilPos + datumRecoilVel * dt, -12.0, 18.0);

    const datumYNow = clamp(
      DATUM_Y_MIN + datumPos * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilPos,
      DATUM_Y_MIN - 6.0,
      DATUM_Y_MAX + 12.0
    );
    const datumVelMps = datumVel * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilVel;

    datumWakeY = expFollow(datumWakeY, datumYNow, dt, 1.55, 1.55);
    const sweepSpeedNorm = clamp01(Math.abs(datumVelMps) / 8.0);
    const wakeGapNorm = clamp01(Math.abs(datumYNow - datumWakeY) / 10.0);
    const wakeTarget = clamp01(0.18 + Math.max(sweepSpeedNorm, wakeGapNorm) * 0.65 + dropPulseEnv * 0.45 + shockEnv * 0.25);
    datumWakeStrength = expFollow(datumWakeStrength, wakeTarget, dt, 0.06, 1.55);

    const splitTarget = clamp01(shearPos * 0.40 + breakdownEnv * 0.95 + collapseSmooth * 0.35);
    datumSplitEnv = expFollow(datumSplitEnv, splitTarget, dt, 0.09, 0.48);

    const rippleTarget = clamp01(0.12 + bassFast * 0.45 + beatEnv * 0.30 + buildEnv * 0.50 + shockEnv * 0.55);
    datumRippleEnv = expFollow(datumRippleEnv, rippleTarget, dt, 0.025, 0.28);

    // 5. Raking key light azimuth spring (smooths sparse Magic updates).
    const keyTarget = clamp01(inKey + 0.032 * dB + 0.028 * dE + 0.018 * dA);
    const keyOmega = 2.2;
    const keyZeta = 0.98;
    const keyAcc = keyOmega * keyOmega * (keyTarget - keyPos) - 2.0 * keyZeta * keyOmega * keyVel;
    keyVel += keyAcc * dt;
    keyPos = clamp01(keyPos + keyVel * dt);

    // 6. Collapse hysteresis, sub-yield suspension, and 12-wave staggered ballistic calving.
    collapseSmooth = expFollow(collapseSmooth, inCollapse, dt, 0.045, 0.30);
    shockCollapseDrive *= Math.exp(-dt / 1.4);

    const fractureStress = Math.max(collapseSmooth, shockCollapseDrive, dropPulseEnv * 0.85);

    // Hysteresis latch: arm fracture cascade when stress crosses FRACTURE_YIELD_THRESH,
    // disarm only after stress falls below FRACTURE_RELOCK_THRESH AND drop cascade completes.
    if (!fractureArmed && fractureStress >= FRACTURE_YIELD_THRESH) {
      armFractureCascade(false);
    } else if (fractureArmed && fractureStress < FRACTURE_RELOCK_THRESH && dropAge > 2.35 && calveClock > 2.25) {
      fractureArmed = false;
    }

    if (fractureArmed) {
      calveClock = Math.min(99.0, calveClock + dt);
    }

    // Sub-yield suspension regime (collapse below yield threshold + low-gravity breakdown poise).
    let anyActiveCalved = 0;
    for (let w = 0; w < WAVE_COUNT; w++) {
      if (waveMode[w] !== 0) anyActiveCalved++;
    }
    const calvedSuppress = clamp01(1.0 - (anyActiveCalved / 4.0));
    const subYieldBand = collapseSmooth * (1.0 - smoothstep(0.45, 0.62, collapseSmooth));
    const suspendTarget = clamp01((subYieldBand * 2.1 + breakdownEnv * 0.82) * calvedSuppress * (fractureArmed ? 0.0 : 1.0));
    suspendEnv = expFollow(suspendEnv, suspendTarget, dt, 0.40, 0.50);

    // Step each of the 12 staggered architectural calving waves.
    let activeFalling = 0;
    let activeRubble = 0;
    let activeReascend = 0;

    for (let w = 0; w < WAVE_COUNT; w++) {
      const mode = waveMode[w];
      const maxDrop = WAVE_MAX_DROP[w];

      if (mode === 0) {
        // INTACT: check staggered calving trigger while fracture cascade is armed.
        const withinCascade = fractureArmed && (fractureStress >= FRACTURE_RELOCK_THRESH || dropAge <= 2.30);
        if (withinCascade && calveClock >= WAVE_CALVE_DELAY[w]) {
          waveMode[w] = 1;
          waveVelY[w] = WAVE_INIT_VEL[w];
          waveAngVel[w] = WAVE_ANG_SPEED[w];
          waveVoid[w] = Math.min(1.0, waveVoid[w] + dt * 16.0);
          waveLateral[w] = Math.min(1.0, waveLateral[w] + dt * 5.0);
          // Smooth shear spall ramp & dust puff at the fracture line (zero single-frame teleport).
          waveShatter[w] = expFollow(waveShatter[w], 0.34, dt, 0.04, 0.35);
          dustExcitation = clamp(dustExcitation + 0.10, 0.0, 1.5);
          activeFalling++;
        } else {
          waveFallY[w] = 0.0;
          waveVelY[w] = 0.0;
          waveAngle[w] = 0.0;
          waveAngVel[w] = 0.0;
          waveShatter[w] *= Math.exp(-dt / 0.35);
          waveVoid[w] = expFollow(waveVoid[w], 0.0, dt, 0.15, 0.25);
          waveLateral[w] = expFollow(waveLateral[w], 0.0, dt, 0.15, 0.25);
        }
      } else if (mode === 1) {
        // FALLING: true ballistic gravity + slow weighty architectural tumble (0.35..1.13 rad/s).
        waveVelY[w] += WAVE_GRAVITY[w] * dt;
        waveFallY[w] += waveVelY[w] * dt;
        waveAngle[w] += waveAngVel[w] * dt;
        waveLateral[w] = Math.min(1.0, waveLateral[w] + dt * 5.0);
        waveVoid[w] = Math.min(1.0, waveVoid[w] + dt * 16.0);
        // Modest shear-spall trailing shards while mid-air.
        waveShatter[w] = expFollow(waveShatter[w], 0.26, dt, 0.12, 0.45);

        if (waveFallY[w] >= maxDrop) {
          // IMPACT on lower chasm / rubble shelf! Trigger shatter timer and dust plume.
          waveFallY[w] = maxDrop;
          waveVelY[w] = 0.0;
          waveMode[w] = 2;
          waveDwell[w] = 0.0;
          dustExcitation = clamp(dustExcitation + 0.34, 0.0, 1.5);
          shockRecoilVel += 0.9;
          activeRubble++;
        } else {
          activeFalling++;
        }
      } else if (mode === 2) {
        // RUBBLE_DWELL: settled angular rubble field, damped rock-settling, strong shard/dust visibility.
        waveDwell[w] += dt;
        waveAngVel[w] *= Math.exp(-dt * 4.5);
        waveAngle[w] += waveAngVel[w] * dt;
        waveVoid[w] = 1.0;
        waveLateral[w] = expFollow(waveLateral[w], 1.0, dt, 0.15, 0.25);
        // Smooth explosive shatter bloom on impact (~0.22 s), then hold visible rubble across dwell.
        const shatterTarget = waveDwell[w] < 0.28 ? 1.0 : Math.max(0.78, 1.0 * Math.exp(-(waveDwell[w] - 0.28) / 4.2));
        waveShatter[w] = expFollow(waveShatter[w], shatterTarget, dt, 0.095, 0.85);

        const canReassemble =
          (waveDwell[w] >= WAVE_RUBBLE_DWELL[w] && fractureStress < 0.52) ||
          waveDwell[w] >= WAVE_RUBBLE_DWELL[w] + 1.65;
        if (canReassemble) {
          waveMode[w] = 3;
          activeReascend++;
        } else {
          activeRubble++;
        }
      } else {
        // REASCENDING: slow heavy anti-gravity climb back into half-empty tower slots.
        const climb = WAVE_CLIMB_SPEED[w] * dt;
        const prevFall = waveFallY[w];
        const nextFall = Math.max(0.0, prevFall - climb);
        waveFallY[w] = nextFall;
        const fracRem = nextFall / Math.max(1.0, maxDrop);
        // Smoothly un-rotate and pull lateral offset back only in the final 35% of re-seating.
        waveAngle[w] *= prevFall > 1e-4 ? (nextFall / prevFall) : 0.0;
        waveAngVel[w] = 0.0;
        waveLateral[w] = smoothstep(0.0, 0.35, fracRem);
        // Socket stays open as a half-empty void until slab nearly returns home.
        waveVoid[w] = smoothstep(0.0, 0.25, fracRem);
        // Rubble field decays smoothly as fragments coalesce back into the ascending slab.
        waveShatter[w] = Math.max(0.0, fracRem * 0.72);

        if (nextFall <= 0.05) {
          waveMode[w] = 0;
          waveFallY[w] = 0.0;
          waveVelY[w] = 0.0;
          waveAngle[w] = 0.0;
          waveAngVel[w] = 0.0;
          waveShatter[w] = 0.0;
          waveVoid[w] = 0.0;
          waveLateral[w] = 0.0;
          waveDwell[w] = 0.0;
        } else {
          activeReascend++;
        }
      }
    }

    // Dust excitation decays smoothly over ~2.4 s so datum-lit plumes linger cleanly after impact.
    dustExcitation = Math.max(
      dustExcitation * Math.exp(-dt / 2.2),
      clamp01((activeFalling * 0.06 + activeRubble * 0.09) * (0.45 + 0.55 * dropEnvSmooth))
    );

    // Optical shock crest slots.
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

    // Update per-band summary & datum wake glow.
    for (let b = 0; b < BAND_COUNT; b++) {
      const by = BAND_CENTERS[b];
      const distDatum = Math.abs(by - datumYNow);
      const nearDatum = Math.max(0.0, 1.0 - distDatum / 24.0);
      const wakeDrive = nearDatum * nearDatum * (0.45 + 0.45 * glowEnv + 0.35 * dropPulseEnv);
      if (wakeDrive > bandGlowWake[b]) {
        bandGlowWake[b] = expFollow(bandGlowWake[b], wakeDrive, dt, 0.04, 1.25);
      } else {
        bandGlowWake[b] *= Math.exp(-dt / 1.35);
      }

      // Map band b to representative waves so legacy bandFallPhase / bandVoidOpen stay truthful.
      const wA = b % WAVE_COUNT;
      const wB = (b + 4) % WAVE_COUNT;
      const fA = waveFallY[wA] / WAVE_MAX_DROP[wA];
      const fB = waveFallY[wB] / WAVE_MAX_DROP[wB];
      bandFallPhase[b] = clamp01(0.5 * (fA + fB));
      bandVoidOpen[b] = clamp01(0.5 * (waveVoid[wA] + waveVoid[wB]));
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
      tryAcceptFlash(inStrobe, simTime);
    }
    prevRawStrobeHigh = rawStrobeHigh;

    if (flashPeakTimer > 0.0) {
      flashPeakTimer = Math.max(0.0, flashPeakTimer - dt);
    } else {
      flashPeakAmp = 0.0;
    }
    strobeTailEnv *= Math.exp(-dt / 0.14);

    // Store counts for output sync.
    state.activeFallingCount = activeFalling;
    state.rubbleActiveCount = activeRubble;
    state.reascendingCount = activeReascend;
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

    // Orthogonal Axis 1 (/vj/shear): nonlinear cantilever slide + vertical band void dilation.
    // Idle (0.15) stays flush; build (0.65+) slides whole floor bands 14..20 m into chasm & opens deep voids.
    state.shear = shearPos;
    const cantileverExtend = smoothstep(0.18, 0.72, shearPos);
    state.cantileverExtend = cantileverExtend;
    state.cantileverMeters = cantileverExtend * 18.5;
    state.bandVoidGapMeters = cantileverExtend * 5.2;
    state.shearMeters = cantileverExtend * 14.5 + shearPos * 2.5;
    state.shearLiftMeters = cantileverExtend * 4.4;
    const glowCurve = 0.35 * glowEnv + 0.65 * glowEnv * glowEnv;
    const beatCurve = 0.45 * beatEnv + 0.55 * Math.pow(beatEnv, 1.45);
    const bassCurve = 0.40 * bassFast + 0.60 * Math.pow(bassFast, 1.35);
    const bassDustCurve = 0.40 * bassSlow + 0.60 * Math.pow(bassSlow, 1.35);
    state.bassDrive = bassCurve;
    state.bassDustLift = bassDustCurve;
    state.bassShudderAmp = bassCurve * 2.45;
    state.bassPhase = bassPhase;
    state.bassTremor = bassCurve * 0.85 + shockEnv * 0.45;

    // Orthogonal Axis 2 (sub-yield suspension): slabs hang suspended mid-air in poised slow drift.
    state.suspendAmount = clamp01(suspendEnv);
    state.suspendDriftPhase = suspendDriftPhase;

    // Orthogonal Axis 3 (super-yield ballistic calving & rubble summary).
    let fallNormSum = 0.0;
    let fallMetersSum = 0.0;
    let voidSum = 0.0;
    let shatterSum = 0.0;
    for (let w = 0; w < WAVE_COUNT; w++) {
      fallNormSum += waveFallY[w] / WAVE_MAX_DROP[w];
      fallMetersSum += waveFallY[w];
      voidSum += waveVoid[w];
      shatterSum += waveShatter[w];
    }
    state.collapse = collapseSmooth;
    state.collapseDepth = clamp(Math.max(fallNormSum / WAVE_COUNT, voidSum / (WAVE_COUNT * 1.4)), 0.0, 1.25);
    state.fractureArmed = fractureArmed;
    state.calveClock = calveClock;
    state.meanWaveFallY = fallMetersSum / WAVE_COUNT;
    state.meanWaveVoid = voidSum / WAVE_COUNT;
    state.totalShatter = shatterSum;
    state.dustExcitation = clamp(dustExcitation, 0.0, 1.5);

    state.wave0Age = w0Age;
    state.wave0Amp = w0Amp;
    state.wave0OriginY = w0OriginY;
    state.wave0Radius = w0Active ? w0Age * w0Speed : 0.0;
    state.wave1Age = w1Age;
    state.wave1Amp = w1Amp;
    state.wave1OriginY = w1OriginY;
    state.wave1Radius = w1Active ? w1Age * w1Speed : 0.0;

    // Focal character: living modulated tectonic datum interference/scan sheet.
    const datumYNow = clamp(
      DATUM_Y_MIN + datumPos * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilPos,
      DATUM_Y_MIN - 6.0,
      DATUM_Y_MAX + 12.0
    );
    state.datumNorm = datumPos;
    state.datumY = datumYNow;
    state.datumVelocity = datumVel * (DATUM_Y_MAX - DATUM_Y_MIN) + datumRecoilVel;
    state.datumTilt = clamp(
      (datumVel * 0.40) + 0.032 * dB + 0.028 * cantileverExtend * dA,
      -0.16,
      0.16
    );
    state.datumRippleAmp = clamp(0.14 + datumRippleEnv * 0.90, 0.0, 1.5);
    state.datumRippleFreq = 1.15 + buildEnv * 1.55 + dropPulseEnv * 1.10 + bassFast * 0.50;

    // Split widens dramatically in breakdown (dual suspended seam) and modestly under shear/drop.
    const splitFrac = clamp01(breakdownEnv * 0.95 + suspendEnv * 0.55);
    state.datumSplitFrac = splitFrac;
    state.datumSplitWidth = clamp(
      0.24 + datumSplitEnv * 2.15 + splitFrac * 2.85 + dropPulseEnv * 0.90,
      0.18,
      5.4
    );
    state.datumScanPhase = datumScanPhase;

    // Slow organic interference flicker/dimming during breakdown (strictly slow < 2 Hz, seizure-safe).
    const slowMod = 0.5 + 0.5 * Math.sin(simTime * 1.75 + seedPhaseA) * Math.cos(simTime * 2.45 + seedPhaseB);
    state.datumFlicker = clamp(1.0 - breakdownEnv * (0.28 + 0.30 * slowMod), 0.38, 1.0);

    const flashActive = flashPeakTimer > 0.0;
    const strobeFlash = flashActive ? flashPeakAmp : Math.min(0.32, strobeTailEnv);
    state.strobePeakActive = flashActive;
    state.strobeFlash = clamp(strobeFlash, 0.0, 0.85);
    state.flashesAccepted = totalFlashesAccepted;
    state.flashesSuppressed = totalFlashesSuppressed;

    // Datum HDR radiance, strand thickness, & wall bounce reach (faint seam at glow=0, blazing cobalt wall bounce at glow=1,
    // soft-capped under stacked high drive so peak luma never clips to white).
    const intScale = 0.72 + 0.62 * intensityEnv;
    const bdDim = state.datumFlicker;
    const glowBase = 0.14 + glowEnv * 1.50 + glowCurve * 6.45;
    const rawDatumGlow = (
      glowBase + beatCurve * 2.15 + bassCurve * 1.85 + buildEnv * 1.10 + dropEnvSmooth * 0.95 + dropPulseEnv * 1.35 + strobeFlash * 0.65
    ) * intScale * bdDim;
    state.datumGlow = clamp(softCap(rawDatumGlow, 6.4, 8.2), 0.10, 8.2);

    const coreBase = 0.20 + glowEnv * 3.15 + glowCurve * 4.65;
    const rawCoreGain = (
      coreBase + beatCurve * 2.55 + bassCurve * 1.85 + buildEnv * 1.40 + dropEnvSmooth * 0.85 + dropPulseEnv * 1.25 + strobeFlash * 0.55
    ) * intScale * bdDim;
    state.datumCoreGain = clamp(softCap(rawCoreGain, 6.4, 8.4), 0.16, 8.4);

    state.glowDrive = glowCurve;
    state.datumStrandThick = clamp(0.48 + glowEnv * 0.56 + glowCurve * 0.82 + bassCurve * 0.95 + buildEnv * 0.55, 0.44, 2.25);
    state.datumBounceDecay = clamp(0.48 - 0.425 * glowCurve - 0.12 * bassCurve - 0.05 * beatCurve - 0.16 * buildEnv, 0.052, 0.50);
    state.datumWakeY = datumWakeY;
    state.datumWakeStrength = clamp01(datumWakeStrength);

    // Raking key light: key=0 grazing left (-70 deg), key=1 grazing right (+70 deg).
    state.keyNorm = keyPos;
    const azimuth = (keyPos - 0.5) * 2.44; // +-70 deg strong lateral chiaroscuro
    state.keyAzimuth = azimuth;
    const kx = Math.sin(azimuth) * 0.93;
    const ky = 0.30 + 0.06 * levelSlow - 0.04 * buildEnv;
    const kz = 0.22 + 0.16 * Math.cos(azimuth);
    const kLen = Math.hypot(kx, ky, kz) || 1.0;
    state.keyDir[0] = kx / kLen;
    state.keyDir[1] = ky / kLen;
    state.keyDir[2] = kz / kLen;

    // Strong value-first directional key-to-shadow contrast (>= 5:1 on megaslabs, zero ambient lift).
    // Keeps volcanic basalt deeply dark while lit ridges and machined steel bevels punch cleanly over aurora & swarm.
    const keyBdScale = 1.0 - 0.24 * breakdownEnv;
    state.keyIntensity = clamp(
      (2.75 + levelSlow * 1.25 + levelFast * 0.45 + buildEnv * 0.70 + dropEnvSmooth * 0.55 + dropPulseEnv * 0.65) * intScale * keyBdScale,
      1.75,
      4.9
    );
    state.counterIntensity = clamp(
      (0.24 + levelSlow * 0.16 + bassCurve * 0.85) * intScale * keyBdScale,
      0.14,
      1.45
    );
    state.fillIntensity = clamp(0.012 + levelSlow * 0.018 + dropEnvSmooth * 0.016, 0.008, 0.05);

    // Post-processing settings handed to ctx.post (bounded against whiteout under stacked drive).
    state.exposure = clamp(0.95 + intensityEnv * 0.18 + strobeFlash * 0.07, 0.82, 1.18);
    const rawBloom = 0.06 + glowEnv * 0.24 + glowCurve * 0.18 + beatCurve * 0.08 + bassCurve * 0.05 + dropPulseEnv * 0.08 + strobeFlash * 0.06;
    state.bloomStrength = clamp(softCap(rawBloom, 0.38, 0.46), 0.05, 0.46);
    state.bloomThreshold = clamp(1.36 - glowEnv * 0.24 - glowCurve * 0.16 - beatCurve * 0.08, 0.92, 1.38);
    state.bloomRadius = 0.22;

    const huePhase = clamp01(hueEnv);
    state.huePhase = huePhase;
    const radianceNorm = clamp01(glowCurve + beatCurve * 0.25 + bassCurve * 0.15);
    writeCobaltRgb(huePhase, state.cobaltRgb, radianceNorm);
    writeKeyLightRgb(huePhase, state.keyCol, state.counterCol);

    // Impulses & song-arc tension/poise.
    state.shockEnv = shockEnv;
    state.shockRecoil = shockRecoilPos;
    state.hitEnv = hitEnv;
    state.dropPulse = dropPulseEnv;
    state.dropEnv = dropEnvSmooth;
    state.dropAge = dropAge;
    state.buildTension = buildEnv;
    state.breakdownPoise = breakdownEnv;
    state.beatPulse = beatCurve;
    state.beatWavePhase = beatWavePhase;
    state.beatEdgeFlash = beatCurve;
    state.cumulativeImpulse = cumulativeImpulse;

    // Camera selection & collision-safe trajectories for all 4 shots (min(cam, 3)).
    const shot = Math.min(3, Math.max(0, Math.round(inCam)));
    state.shotChanged = shot !== prevShot;
    prevShot = currentShot;
    currentShot = shot;
    state.shot = shot;

    const motionAmp = (0.45 + 0.85 * energyEnv) * (1.0 - 0.35 * breakdownEnv);
    const recoilY = -shockRecoilPos * 1.25;
    const hitZoom = hitFovKick;

    if (shot === 0) {
      // Shot 0: Worm's-eye looking straight up the colossal chasm corridor.
      state.camPos[0] = (dB * 1.55 + dC * 1.05 + dE * 0.55) * motionAmp;
      state.camPos[1] = -58.0 + (dD * 2.2 + dA * 1.2) * motionAmp + recoilY;
      state.camPos[2] = 52.0 - levelSlow * 3.6 - (dC * 1.8 + dB * 1.1) * motionAmp;
      state.camTarget[0] = (dB * 1.0 + dE * 0.5) * motionAmp;
      state.camTarget[1] = 66.0 + cantileverExtend * 6.0 + dropPulseEnv * 3.0;
      state.camTarget[2] = -56.0;
      state.camFov = clamp(52.0 + hitZoom + dropPulseEnv * 1.4, 46.0, 60.0);
      state.camRoll = clamp((dE * 0.016 + shockRecoilPos * 0.010) * motionAmp, -0.05, 0.05);
    } else if (shot === 1) {
      // Shot 1: Sweeping low three-quarter diagonal hero along the right monolith, keeping the datum seam framed cleanly in the middle third!
      state.camPos[0] = -14.8 + (dA * 1.1 + dC * 0.45) * motionAmp;
      state.camPos[1] = -26.0 + dD * 3.5 * motionAmp + recoilY * 0.8;
      state.camPos[2] = 34.0 + dB * 2.2 * motionAmp;
      state.camTarget[0] = 28.0 + dE * 1.1 * motionAmp;
      state.camTarget[1] = 50.0 + clamp(datumYNow, 0.0, 75.0) * 0.35 + cantileverExtend * 3.0;
      state.camTarget[2] = -76.0;
      state.camFov = clamp(47.0 + hitZoom * 0.80, 42.0, 55.0);
      state.camRoll = clamp((0.055 + dB * 0.014) * motionAmp, -0.09, 0.09);
    } else if (shot === 2) {
      // Shot 2: Architectural medium-close study tracking datumY with clear monumental verticality & opposing cliffs.
      const focusY = clamp(datumYNow, -6.0, 86.0);
      state.camPos[0] = (dA * 1.0 + dB * 0.40) * motionAmp;
      state.camPos[1] = focusY - 26.0 + dD * 1.4 * motionAmp + recoilY * 0.35;
      state.camPos[2] = 49.0 + dC * 2.0 * motionAmp;
      state.camTarget[0] = dE * 0.8 * motionAmp;
      state.camTarget[1] = focusY + 15.0 + dB * 0.9 * motionAmp;
      state.camTarget[2] = -54.0;
      state.camFov = clamp(50.0 + hitZoom * 0.55, 44.0, 56.0);
      state.camRoll = clamp((dA * 0.008 - state.datumTilt * 0.14) * motionAmp, -0.04, 0.04);
    } else {
      // Shot 3: High oblique abyss overlook (-68 deg pitch) tracking datumY gently so the living cobalt seam
      // stays anchored in the focal center across idle, build, drop, drop4, and low-datum breakdown!
      const dTrack = clamp(datumYNow, -15.0, 80.0);
      state.camPos[0] = (dB * 1.5 + dA * 0.6) * motionAmp;
      state.camPos[1] = 228.0 + dD * 3.0 * motionAmp - recoilY * 0.5;
      state.camPos[2] = 26.0 + dC * 2.2 * motionAmp;
      state.camTarget[0] = dE * 0.9 * motionAmp;
      state.camTarget[1] = -58.0 + dTrack * 0.32;
      state.camTarget[2] = -72.0 - dTrack * 0.22 + dB * 1.4 * motionAmp;
      state.camFov = clamp(50.0 + hitZoom * 0.8, 44.0, 56.0);
      state.camRoll = clamp(dC * 0.015 * motionAmp, -0.05, 0.05);
    }
    // A faster camera opens the lens: wider angle reads as speed in every shot.
    state.camFov += 7.0 * (camSpeedEnv - DEFAULTS.cam_speed);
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
