// Pure CPU control and physics shaper for the Swarm production scene (three/kit v0.5).
// Zero three.js imports, zero DOM dependencies, zero per-frame heap allocations.
// Consumes all 17 osc/contract.json rows (15 core + orbit + sun_angle) exclusively from
// kit frame `f = { t, dt, c, hits, peak, osc }` via fixed 1/120 s sub-stepping for exact
// 30 / 60 / 120 Hz and dt = 0.1 s hitch stability.

export const FIXED_DT = 1 / 120;
export const MAX_FRAME_DT = 0.1;
export const MAX_SUBSTEPS = 16;
export const MAX_SHOCKS = 4;
export const CAM_SHOT_COUNT = 6;

const TWO_PI = Math.PI * 2;

// Seizure-safe strobe gate: strictly <= 3 flashes per 1.0 s sliding window, min spacing 0.34 s.
const STROBE_WINDOW_S = 1.0;
const STROBE_MAX_PER_WINDOW = 3;
const STROBE_MIN_SPACING_S = 0.34;
const STROBE_PEAK_DURATION_S = 0.032; // ~2 frames at 60 Hz
const STROBE_ONSET_THRESH = 0.15;
const STROBE_RING_SIZE = 8;

export const DEFAULTS = Object.freeze({
  level: 0.5,
  bass: 0.0,
  beat: 0.0,
  hue: 0.0,
  intensity: 0.5,
  strobe: 0.0,
  cam: 0,
  shock: 0.0,
  takeover: 0.33,
  energy: 0.3,
  hit: 0.0,
  build: 0.0,
  breakdown: 0.0,
  drop: 0.0,
  drop_env: 0.0,
  orbit: 0.35,
  sun_angle: 0.4,
});

// Curated camera vantages (min(cam, CAM_SHOT_COUNT - 1)). Every shot composes cleanly with /vj/orbit.
export const CAM_SHOTS = Object.freeze([
  // 0: Classic hero 3/4 oblique (signature framing; generous dark margins & lower-half headroom)
  Object.freeze({ dist: 5.05, elev: 0.30, az: 0.0, fov: 36.0, tx: 0.04, ty: -0.21, tz: 0.0 }),
  // 1: Low equatorial ring skim (foreground boulders sweep across lower third)
  Object.freeze({ dist: 4.55, elev: 0.12, az: -0.34, fov: 38.0, tx: 0.10, ty: -0.10, tz: 0.0 }),
  // 2: High orbital survey (reveals full Cassini gap, spiral geometry, and planetary umbra)
  Object.freeze({ dist: 5.45, elev: 0.62, az: 0.36, fov: 37.0, tx: 0.0, ty: -0.12, tz: 0.0 }),
  // 3: Backlit crescent close profile (blazing eclipse crescent on left third, rings sweeping right)
  Object.freeze({ dist: 4.40, elev: 0.24, az: -0.56, fov: 35.0, tx: -0.26, ty: -0.14, tz: 0.0 }),
  // 4: Shadow-side umbra lookback (planetary umbra slicing right rings toward blazing left limb)
  Object.freeze({ dist: 4.85, elev: 0.22, az: 0.60, fov: 36.0, tx: 0.18, ty: -0.16, tz: 0.0 }),
  // 5: Low under-ring halo vista (looking slightly up beneath the backlit ring plane)
  Object.freeze({ dist: 5.55, elev: -0.24, az: -0.22, fov: 38.0, tx: 0.0, ty: 0.14, tz: 0.0 }),
]);

// Curated shock epicenters spanning the Planet silhouette so shocks rupture crust & sweep rings.
const EPICENTERS = [
  [-0.78, 0.36, 0.51],
  [0.34, 0.44, 0.83],
  [-0.64, -0.22, 0.74],
  [0.58, 0.24, 0.78],
  [-0.30, 0.58, 0.76],
  [0.18, -0.34, 0.92],
];
for (let i = 0; i < EPICENTERS.length; i++) {
  const e = EPICENTERS[i];
  const inv = 1 / Math.hypot(e[0], e[1], e[2]);
  e[0] *= inv;
  e[1] *= inv;
  e[2] *= inv;
}

export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function finite(v, fallback) {
  return typeof v === "number" && Number.isFinite(v) ? v : fallback;
}

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

function arFollow(cur, target, dt, atkSec, relSec) {
  const tau = target > cur ? atkSec : relSec;
  const alpha = 1 - Math.exp(-dt / Math.max(0.001, tau));
  return cur + (target - cur) * alpha;
}

// Strictly monotonic intensity curve across [0, 1] with extra contrast in the real-show 0.30..0.60 band.
// Zero dead zone at [0, 0.25] and zero early saturation at [0.75, 1.0].
export function remapIntensity(v) {
  const x = clamp(finite(v, DEFAULTS.intensity), 0, 1);
  return clamp(
    0.28 * x + 0.52 * smoothstep(0.26, 0.60, x) + 0.20 * smoothstep(0.55, 1.0, x),
    0,
    1
  );
}

// Pure camera evaluator composing /vj/cam shot index, /vj/orbit, /vj/energy, /vj/breakdown, and /vj/hit.
// Writes into pre-allocated `outCam` (zero allocations). Guards against planet/ring clipping at orbit=0.
export function evaluateCamera(state, outCam) {
  const shotIdx = clamp(Math.round(state.cam), 0, CAM_SHOT_COUNT - 1);
  const shot = CAM_SHOTS[shotIdx];
  const orbit = clamp(state.orbit, 0, 1);

  // At orbit = 0.35 (default), orbitRel = 0 so every shot matches its curated nominal framing.
  // At orbit = 0.0 (close skim): pulls in safely to 0.68x distance (min >= 3.05, clear of outer rings).
  // At orbit = 1.0 (whole planet & rings): pulls out to 1.48x distance with lifted vantage.
  const closeBlend = orbit < 0.35 ? (0.35 - orbit) / 0.35 : 0;
  const wideBlend = orbit > 0.35 ? (orbit - 0.35) / 0.65 : 0;

  const distScale = 1.0 - closeBlend * 0.32 + wideBlend * 0.48 + state.breakdown * 0.08 + (0.3 - state.energy) * 0.03;
  const dist = Math.max(3.05, shot.dist * distScale);

  const skimSign = shot.elev < 0 ? -1 : 1;
  const skimElev = skimSign * 0.13;
  const elevBase = shot.elev * (1.0 - closeBlend * 0.45) + skimElev * (closeBlend * 0.45) + wideBlend * 0.14 * skimSign;

  // Energy scales autonomous orbital drift amplitude and subtle breath; zero drift when lockCam is set.
  const driftAmp = 0.012 + state.energy * 0.12;
  const azDrift = state.lockCam ? 0.0 : Math.sin(state.camPhase * 0.41) * driftAmp + Math.sin(state.camPhase * 0.19 + 1.1) * driftAmp * 0.45;
  const elevDrift = state.lockCam ? 0.0 : Math.sin(state.camPhase * 0.29 + 0.6) * (0.004 + state.energy * 0.032);

  const az = shot.az + azDrift;
  const elev = clamp(elevBase + elevDrift, -0.78, 0.92);

  // /vj/hit wide-angle FOV kick + subtle /vj/drop recoil punch (bounded for clean framing).
  const fovKick = Math.min(5.5, state.hitEnv * 3.6 + state.dropImpulse * 1.8);
  const fov = clamp(shot.fov + fovKick, 30.0, 46.5);

  const cosE = Math.cos(elev);
  const sinE = Math.sin(elev);
  outCam.x = dist * cosE * Math.sin(az);
  outCam.y = dist * sinE;
  outCam.z = dist * cosE * Math.cos(az);
  outCam.tx = shot.tx * (1.0 - wideBlend * 0.35);
  outCam.ty = shot.ty * (1.0 - wideBlend * 0.30);
  outCam.tz = shot.tz;
  outCam.fov = fov;
  outCam.dist = dist;
  outCam.shot = shotIdx;
  return outCam;
}

// Pure sun direction evaluator from /vj/sun_angle (0..1, default 0.4).
// 0.0 = thin backlit eclipse crescent; 0.4 = classic upper-left backlit crescent + right-ring umbra;
// 1.0 = wide lit side (~half-crescent face while keeping right half dark obsidian).
export function evaluateSunDir(sunAngle, t, lockCam, outSun) {
  const s = clamp(finite(sunAngle, DEFAULTS.sun_angle), 0, 1);
  // Azimuth around the planet behind/beside upper-left limb:
  // s=0.0 -> angle = -2.76 rad (-158 deg, almost dead behind planet -> ultra-thin backlit crescent)
  // s=0.4 -> angle = -2.152 rad (exact calm upper-left backlit crescent; unchanged for s <= 0.4)
  // s=1.0 -> angle = -1.12 rad with elevated upper-left angle so the terminator curves cleanly over the 3D sphere.
  const drift = lockCam ? 0.0 : Math.sin(t * 0.03) * 0.025;
  const hi = smoothstep(0.4, 1.0, s);
  const az = -2.76 + s * 1.52 + 0.12 * hi + drift;
  const elevY = 0.23 + 0.06 * Math.sin(s * Math.PI) + 0.22 * hi;
  const horiz = Math.sqrt(Math.max(0.01, 1.0 - elevY * elevY));
  const x = Math.sin(az) * horiz;
  const z = Math.cos(az) * horiz;
  const inv = 1 / Math.hypot(x, elevY, z);
  outSun.x = x * inv;
  outSun.y = elevY * inv;
  outSun.z = z * inv;
  return outSun;
}

export function createControlShaper(options = {}) {
  const seed = finite(options.seed, 1337);
  let rng = typeof options.random === "function" ? options.random : mulberry32(seed);
  const lockCamDefault = options.lockCam === true;

  // Pre-allocated overlapping shockwave slots.
  const shocks = [];
  for (let i = 0; i < MAX_SHOCKS; i++) {
    shocks.push({
      active: 0,
      age: 99,
      strength: 0,
      dirX: 0,
      dirY: 0,
      dirZ: 1,
      frontAngle: 0,
      width: 0.26,
      fade: 0,
      ringRadius: 1.06,
    });
  }

  // Pre-allocated seizure-safe strobe flash timestamp ring.
  const flashTimes = new Float64Array(STROBE_RING_SIZE);
  flashTimes.fill(-100);
  let flashHead = 0;
  let lastFlashT = -100;
  let flashAge = 99;
  let flashAmp = 0;
  let prevStrobeWire = 0;
  let flashCountTotal = 0;

  // Fixed-substep accumulator & edge trackers.
  let initialized = false;
  let accum = 0;
  let simT = 0;
  let prevBeatWire = DEFAULTS.beat;
  let beatArmed = true;
  let beatPulseAge = 5.0;
  let beatPulseAmp = 0.0;
  let shockCursor = 0;
  let epicenterCursor = 0;

  // Previous wire snapshot for activity detection (so page holds/sweeps never trigger idle override).
  const prevWire = {
    level: DEFAULTS.level,
    bass: DEFAULTS.bass,
    beat: DEFAULTS.beat,
    hue: DEFAULTS.hue,
    intensity: DEFAULTS.intensity,
    strobe: DEFAULTS.strobe,
    cam: DEFAULTS.cam,
    energy: DEFAULTS.energy,
    build: DEFAULTS.build,
    breakdown: DEFAULTS.breakdown,
    drop_env: DEFAULTS.drop_env,
    orbit: DEFAULTS.orbit,
    sun_angle: DEFAULTS.sun_angle,
  };

  // Scratch raw values for substepping (zero allocations).
  const raw = {
    level: DEFAULTS.level,
    bass: DEFAULTS.bass,
    beat: DEFAULTS.beat,
    hue: DEFAULTS.hue,
    intensity: DEFAULTS.intensity,
    strobe: DEFAULTS.strobe,
    cam: DEFAULTS.cam,
    energy: DEFAULTS.energy,
    build: DEFAULTS.build,
    breakdown: DEFAULTS.breakdown,
    drop_env: DEFAULTS.drop_env,
    orbit: DEFAULTS.orbit,
    sun_angle: DEFAULTS.sun_angle,
  };

  // Output state mutated in place every step (zero allocations).
  const out = {
    t: 0,
    spin: 0,
    orbitPhase: 0,
    camPhase: 0,
    level: DEFAULTS.level,
    bass: DEFAULTS.bass,
    bassBreath: DEFAULTS.bass,
    beat: DEFAULTS.beat,
    beatWave: 0,
    beatEnergy: 0,
    hue: DEFAULTS.hue,
    hueCos: 1.0,
    hueSin: 0.0,
    intensity: DEFAULTS.intensity,
    intensityNorm: remapIntensity(DEFAULTS.intensity),
    strobe: 0.0,        // gated flash pulse (<= 3 flashes/s)
    strobeGlow: 0.0,    // gentle non-flashing rim sheen
    strobeFlashes: 0,
    cam: DEFAULTS.cam,
    energy: DEFAULTS.energy,
    hitEnv: 0.0,
    build: 0.0,
    breakdown: 0.0,
    dropEnv: 0.0,
    dropImpulse: 0.0,
    orbit: DEFAULTS.orbit,
    sunAngle: DEFAULTS.sun_angle,
    agitation: 0.0,
    buildFactor: 0.0,
    rupture: 0.0,
    shockActivity: 0.0,
    shockSwell: 0.0,
    idleBlend: 0.0,
    silenceSec: 0.0,
    lockCam: lockCamDefault,
    shocks,
    camera: { x: 0, y: 1.5, z: 4.8, tx: 0.04, ty: -0.21, tz: 0, fov: 36, dist: 5.05, shot: 0 },
    sun: { x: -0.76, y: 0.26, z: -0.59 },
  };

  function spawnShock(strength) {
    let slotIdx = -1;
    let maxAge = -1;
    for (let i = 0; i < MAX_SHOCKS; i++) {
      if (shocks[i].active === 0) {
        slotIdx = i;
        break;
      }
      if (shocks[i].age > maxAge) {
        maxAge = shocks[i].age;
        slotIdx = i;
      }
    }
    if (slotIdx < 0) {
      slotIdx = shockCursor;
      shockCursor = (shockCursor + 1) % MAX_SHOCKS;
    }

    const base = EPICENTERS[epicenterCursor % EPICENTERS.length];
    epicenterCursor += 1;

    const jx = (rng() - 0.5) * 0.16;
    const jy = (rng() - 0.5) * 0.16;
    const jz = (rng() - 0.5) * 0.12;
    let dx = base[0] + jx;
    let dy = base[1] + jy;
    let dz = base[2] + jz;
    const inv = 1 / Math.max(1e-5, Math.hypot(dx, dy, dz));
    dx *= inv;
    dy *= inv;
    dz *= inv;

    const s = shocks[slotIdx];
    s.active = 1;
    s.age = 0;
    s.strength = clamp(strength, 0.35, 1.5);
    s.dirX = dx;
    s.dirY = dy;
    s.dirZ = dz;
    s.frontAngle = 0.05;
    s.width = 0.25 + 0.08 * (s.strength / 1.5);
    s.fade = 1.0;
    s.ringRadius = 1.06;
  }

  function tryTriggerStrobeFlash(nowT, amp) {
    if (nowT - lastFlashT < STROBE_MIN_SPACING_S) return false;
    let recent = 0;
    for (let i = 0; i < STROBE_RING_SIZE; i++) {
      if (nowT - flashTimes[i] < STROBE_WINDOW_S) recent += 1;
    }
    if (recent >= STROBE_MAX_PER_WINDOW) return false;
    flashTimes[flashHead] = nowT;
    flashHead = (flashHead + 1) % STROBE_RING_SIZE;
    lastFlashT = nowT;
    flashAge = 0;
    flashAmp = clamp(amp, 0.15, 1.0);
    flashCountTotal += 1;
    out.strobeFlashes = flashCountTotal;
    return true;
  }

  function isNearDefaults() {
    return (
      Math.abs(raw.level - DEFAULTS.level) < 1e-4 &&
      Math.abs(raw.bass - DEFAULTS.bass) < 1e-4 &&
      Math.abs(raw.beat - DEFAULTS.beat) < 1e-4 &&
      Math.abs(raw.hue - DEFAULTS.hue) < 1e-4 &&
      Math.abs(raw.intensity - DEFAULTS.intensity) < 1e-4 &&
      Math.abs(raw.strobe - DEFAULTS.strobe) < 1e-4 &&
      raw.cam === DEFAULTS.cam &&
      Math.abs(raw.energy - DEFAULTS.energy) < 1e-4 &&
      Math.abs(raw.build - DEFAULTS.build) < 1e-4 &&
      Math.abs(raw.breakdown - DEFAULTS.breakdown) < 1e-4 &&
      Math.abs(raw.drop_env - DEFAULTS.drop_env) < 1e-4 &&
      Math.abs(raw.orbit - DEFAULTS.orbit) < 1e-4 &&
      Math.abs(raw.sun_angle - DEFAULTS.sun_angle) < 1e-4
    );
  }

  function reset(initialC) {
    initialized = initialC !== undefined && initialC !== null;
    rng = typeof options.random === "function" ? options.random : mulberry32(seed);
    accum = 0;
    simT = 0;
    flashTimes.fill(-100);
    flashHead = 0;
    lastFlashT = -100;
    flashAge = 99;
    flashAmp = 0;
    prevStrobeWire = 0;
    flashCountTotal = 0;

    raw.level = clamp(finite(initialC?.level, DEFAULTS.level), 0, 1);
    raw.bass = clamp(finite(initialC?.bass, DEFAULTS.bass), 0, 1);
    raw.beat = clamp(finite(initialC?.beat, DEFAULTS.beat), 0, 1);
    const h0 = finite(initialC?.hue, DEFAULTS.hue) % 1;
    raw.hue = h0 < 0 ? h0 + 1 : h0;
    raw.intensity = clamp(finite(initialC?.intensity, DEFAULTS.intensity), 0, 1);
    raw.strobe = clamp(finite(initialC?.strobe, DEFAULTS.strobe), 0, 1);
    raw.cam = clamp(Math.round(finite(initialC?.cam, DEFAULTS.cam)), 0, 11);
    raw.energy = clamp(finite(initialC?.energy, DEFAULTS.energy), 0, 1);
    raw.build = clamp(finite(initialC?.build, DEFAULTS.build), 0, 1);
    raw.breakdown = clamp(finite(initialC?.breakdown, DEFAULTS.breakdown), 0, 1);
    raw.drop_env = clamp(finite(initialC?.drop_env, DEFAULTS.drop_env), 0, 1);
    raw.orbit = clamp(finite(initialC?.orbit, DEFAULTS.orbit), 0, 1);
    raw.sun_angle = clamp(finite(initialC?.sun_angle, DEFAULTS.sun_angle), 0, 1);

    prevWire.level = raw.level;
    prevWire.bass = raw.bass;
    prevWire.beat = raw.beat;
    prevWire.hue = raw.hue;
    prevWire.intensity = raw.intensity;
    prevWire.strobe = raw.strobe;
    prevWire.cam = raw.cam;
    prevWire.energy = raw.energy;
    prevWire.build = raw.build;
    prevWire.breakdown = raw.breakdown;
    prevWire.drop_env = raw.drop_env;
    prevWire.orbit = raw.orbit;
    prevWire.sun_angle = raw.sun_angle;

    prevBeatWire = raw.beat;
    beatArmed = raw.beat < 0.45;
    beatPulseAge = 5.0;
    beatPulseAmp = 0.0;
    shockCursor = 0;
    epicenterCursor = 0;

    out.t = 0;
    out.spin = 0;
    out.orbitPhase = 0;
    out.camPhase = 0;
    out.level = raw.level;
    out.bass = raw.bass;
    out.bassBreath = raw.bass;
    out.beat = raw.beat;
    out.beatWave = 0;
    out.beatEnergy = 0;
    out.hue = raw.hue;
    out.hueCos = Math.cos(raw.hue * TWO_PI);
    out.hueSin = Math.sin(raw.hue * TWO_PI);
    out.intensity = raw.intensity;
    out.intensityNorm = remapIntensity(raw.intensity);
    out.strobe = 0;
    out.strobeGlow = 0;
    out.strobeFlashes = 0;
    out.cam = raw.cam;
    out.energy = raw.energy;
    out.hitEnv = 0;
    out.build = raw.build;
    out.breakdown = raw.breakdown;
    out.dropEnv = raw.drop_env;
    out.dropImpulse = 0;
    out.orbit = raw.orbit;
    out.sunAngle = raw.sun_angle;
    out.agitation = clamp(0.45 * out.level + 0.45 * out.bassBreath + 0.10 * out.intensityNorm, 0, 1);
    out.buildFactor = clamp(smoothstep(0.18, 0.46, out.agitation) * 0.72 + raw.build * 0.82 - raw.breakdown * 0.45, 0, 1);
    out.rupture = clamp(raw.drop_env * 0.75, 0, 1.35);
    out.shockActivity = 0;
    out.shockSwell = 0;
    out.idleBlend = 0;
    out.silenceSec = 0;

    for (let i = 0; i < MAX_SHOCKS; i++) {
      const s = shocks[i];
      s.active = 0;
      s.age = 99;
      s.strength = 0;
      s.dirX = 0;
      s.dirY = 0;
      s.dirZ = 1;
      s.frontAngle = 0;
      s.width = 0.26;
      s.fade = 0;
      s.ringRadius = 1.06;
    }

    evaluateCamera(out, out.camera);
    evaluateSunDir(out.sunAngle, 0, out.lockCam, out.sun);
    return out;
  }

  function advanceSubstep(dt) {
    simT += dt;
    out.t = simT;

    // Gentle deliberate idle breathing ONLY when no OSC arrives and all controls sit at contract defaults.
    if (isNearDefaults()) {
      out.silenceSec += dt;
    } else {
      out.silenceSec = 0;
    }
    const idleTarget = smoothstep(4.5, 9.5, out.silenceSec);
    out.idleBlend = arFollow(out.idleBlend, idleTarget, dt, 1.4, 0.30);

    // Incommensurate slow waves so 30 s idle drifts deliberately without visible periodicity.
    const idleWaveA = 0.5 + 0.5 * Math.sin(simT * 0.29);
    const idleWaveB = 0.5 + 0.5 * Math.sin(simT * 0.17 + 1.3);

    const effLevel = raw.level * (1 - out.idleBlend) + (0.38 + 0.15 * idleWaveA) * out.idleBlend;
    const effBass = raw.bass * (1 - out.idleBlend) + (0.03 + 0.09 * idleWaveB) * out.idleBlend;

    out.level = arFollow(out.level, effLevel, dt, 0.045, 0.28);
    out.bass = arFollow(out.bass, effBass, dt, 0.035, 0.29);
    out.bassBreath = arFollow(out.bassBreath, effBass, dt, 0.090, 0.42);
    out.beat = arFollow(out.beat, raw.beat, dt, 0.018, 0.20);
    out.intensity = arFollow(out.intensity, raw.intensity, dt, 0.16, 0.36);
    out.intensityNorm = remapIntensity(out.intensity);
    out.energy = arFollow(out.energy, raw.energy, dt, 0.18, 0.38);
    out.build = arFollow(out.build, raw.build, dt, 0.18, 0.42);
    out.breakdown = arFollow(out.breakdown, raw.breakdown, dt, 0.22, 0.45);
    out.dropEnv = arFollow(out.dropEnv, raw.drop_env, dt, 0.05, 0.45);
    out.orbit = arFollow(out.orbit, raw.orbit, dt, 0.14, 0.22);
    out.sunAngle = arFollow(out.sunAngle, raw.sun_angle, dt, 0.14, 0.22);
    out.cam = raw.cam;

    // Decaying trigger envelopes.
    out.hitEnv = Math.max(0, out.hitEnv * Math.exp(-dt / 0.36));
    out.dropImpulse = Math.max(0, out.dropImpulse * Math.exp(-dt / 1.45));

    // Seizure-safe strobe gate: flash peak lasts <= 32 ms and repeats at most 3/s (>= 0.34 s apart).
    if (raw.strobe >= STROBE_ONSET_THRESH) {
      if (prevStrobeWire < STROBE_ONSET_THRESH || raw.strobe > prevStrobeWire + 0.14 || simT - lastFlashT >= STROBE_MIN_SPACING_S) {
        tryTriggerStrobeFlash(simT, raw.strobe);
      }
    }
    prevStrobeWire = raw.strobe;
    flashAge += dt;
    if (flashAge <= STROBE_PEAK_DURATION_S) {
      out.strobe = flashAmp;
    } else {
      out.strobe = flashAmp * Math.exp(-(flashAge - STROBE_PEAK_DURATION_S) / 0.055);
      if (out.strobe < 1e-4) out.strobe = 0;
    }
    // Gentle non-flashing rim sheen so steady strobe holds stay distinguishable without strobing.
    out.strobeGlow = arFollow(out.strobeGlow, raw.strobe, dt, 0.08, 0.22);

    // Shortest-arc unit-circle smoothing for /vj/hue (zero jump across 0.997 -> 0.000).
    const hueTarget = (raw.hue + out.idleBlend * 0.006 * simT) % 1;
    const targetAngle = hueTarget * TWO_PI;
    const tc = Math.cos(targetAngle);
    const ts = Math.sin(targetAngle);
    const hAlpha = 1 - Math.exp(-dt / 0.18);
    const dotH = out.hueCos * tc + out.hueSin * ts;
    let nc = out.hueCos + (tc - out.hueCos) * hAlpha;
    let ns = out.hueSin + (ts - out.hueSin) * hAlpha;
    if (dotH < -0.999) {
      nc -= out.hueSin * 0.02;
      ns += out.hueCos * 0.02;
    }
    const hLen = Math.hypot(nc, ns);
    if (hLen > 1e-6) {
      out.hueCos = nc / hLen;
      out.hueSin = ns / hLen;
    }
    let ang = Math.atan2(out.hueSin, out.hueCos) / TWO_PI;
    if (ang < 0) ang += 1;
    out.hue = ang;

    // Orbital ring resonance wave driven by /vj/beat rising edges + subtle idle pulse.
    beatPulseAge += dt;
    if (out.idleBlend > 0.25 && beatPulseAge > 4.2) {
      beatPulseAge = 0;
      beatPulseAmp = 0.22 * out.idleBlend;
    }
    out.beatWave = beatPulseAge * 1.55;
    out.beatEnergy = beatPulseAmp * Math.exp(-beatPulseAge * 2.1);

    // Planet spin, orbital ring phase & camera drift integrate monotonically (zero phase teleportation when controls move).
    out.spin += dt * (0.032 + 0.028 * out.energy + 0.022 * out.hitEnv);
    const orbitRate = Math.max(0.35, 1.0 + 0.45 * out.energy + 0.18 * out.buildFactor + 0.32 * out.hitEnv - 0.28 * out.breakdown);
    out.orbitPhase += dt * orbitRate;
    out.camPhase += dt * (0.20 + 1.05 * out.energy);

    // Advance 4-slot overlapping shockwave pool (launches quickly into the hero B-band by 0.12..0.28 s).
    let shockSum = 0;
    let swellSum = 0;
    for (let i = 0; i < MAX_SHOCKS; i++) {
      const s = shocks[i];
      if (s.active === 0) continue;
      s.age += dt;
      if (s.age >= 3.2) {
        s.active = 0;
        s.fade = 0;
        continue;
      }
      s.frontAngle = 0.08 + 1.75 * Math.pow(s.age, 0.80);
      s.width = 0.24 + 0.18 * Math.min(1.4, s.age);
      const envIn = smoothstep(0.0, 0.03, s.age);
      const envOut = Math.exp(-s.age * 1.08);
      s.fade = envIn * envOut;
      s.ringRadius = 1.26 + s.age * 2.10;
      shockSum += s.fade * (s.strength / 1.5);
      swellSum += envIn * Math.exp(-s.age * 0.68) * (s.strength / 1.5);
    }
    out.shockActivity = clamp(shockSum, 0, 1.5);
    out.shockSwell = clamp(swellSum, 0, 1.5);

    // Macro physical drivers:
    // - Works strongly for BOTH show__drowning (song rows at 0) AND three_show__synthetic_sim (active song rows).
    // - Also gives /vj/build, /vj/breakdown, and /vj/drop_env direct monotonic authority on standalone sweeps.
    const rawAgit = clamp(
      0.42 * out.level +
        0.44 * out.bassBreath +
        0.16 * out.intensityNorm +
        0.14 * out.beatEnergy -
        0.34 * out.breakdown,
      0,
      1
    );
    out.agitation = arFollow(out.agitation, rawAgit, dt, 0.20, 0.65);

    const buildFromAudio = smoothstep(0.24, 0.56, out.agitation) * (1.0 - out.breakdown * 0.72);
    const buildTarget = clamp(Math.max(buildFromAudio, out.build * 0.96) + out.build * 0.22 - out.breakdown * 0.35, 0, 1);
    out.buildFactor = arFollow(out.buildFactor, buildTarget, dt, 0.16, 0.50);

    const rawRupture = clamp(
      0.76 * out.shockSwell +
        0.54 * smoothstep(0.56, 0.88, out.intensityNorm) +
        0.24 * out.hitEnv +
        0.72 * out.dropEnv +
        0.65 * out.dropImpulse -
        0.35 * out.breakdown,
      0,
      1.35
    );
    out.rupture = arFollow(out.rupture, rawRupture, dt, 0.06, 0.52);
  }

  // Main per-frame update consuming kit frame `f = { t, dt, c, hits, peak, osc }`.
  function step(f) {
    const dt = clamp(finite(f?.dt, 1 / 60), 0, MAX_FRAME_DT);
    const c = f?.c;
    const hits = f?.hits;
    const peak = f?.peak;
    const osc = f?.osc;

    // On first live/replay frame, align initial continuous state to kit's pre-rolled or ?c= values
    // so replays and ?c= stills start without an artificial transient from contract defaults.
    if (!initialized && c) {
      reset(c);
    }
    initialized = true;

    const nextLevel = clamp(finite(c?.level, DEFAULTS.level), 0, 1);
    const nextBass = clamp(finite(c?.bass, DEFAULTS.bass), 0, 1);
    const nextBeat = clamp(finite(c?.beat, DEFAULTS.beat), 0, 1);
    const hRaw = finite(c?.hue, DEFAULTS.hue) % 1;
    const nextHue = hRaw < 0 ? hRaw + 1 : hRaw;
    const nextIntensity = clamp(finite(c?.intensity, DEFAULTS.intensity), 0, 1);
    const nextStrobe = clamp(finite(c?.strobe, DEFAULTS.strobe), 0, 1);
    const nextCam = clamp(Math.round(finite(c?.cam, DEFAULTS.cam)), 0, 11);
    const nextEnergy = clamp(finite(c?.energy, DEFAULTS.energy), 0, 1);
    const nextBuild = clamp(finite(c?.build, DEFAULTS.build), 0, 1);
    const nextBreakdown = clamp(finite(c?.breakdown, DEFAULTS.breakdown), 0, 1);
    const nextDropEnv = clamp(finite(c?.drop_env, DEFAULTS.drop_env), 0, 1);
    const nextOrbit = clamp(finite(c?.orbit, DEFAULTS.orbit), 0, 1);
    const nextSunAngle = clamp(finite(c?.sun_angle, DEFAULTS.sun_angle), 0, 1);

    const anyOsc = Array.isArray(osc) && osc.length > 0;
    const anyChanged =
      anyOsc ||
      nextLevel !== prevWire.level ||
      nextBass !== prevWire.bass ||
      nextBeat !== prevWire.beat ||
      nextHue !== prevWire.hue ||
      nextIntensity !== prevWire.intensity ||
      nextStrobe !== prevWire.strobe ||
      nextCam !== prevWire.cam ||
      nextEnergy !== prevWire.energy ||
      nextBuild !== prevWire.build ||
      nextBreakdown !== prevWire.breakdown ||
      nextDropEnv !== prevWire.drop_env ||
      nextOrbit !== prevWire.orbit ||
      nextSunAngle !== prevWire.sun_angle;

    if (anyChanged) out.silenceSec = 0;

    raw.level = prevWire.level = nextLevel;
    raw.bass = prevWire.bass = nextBass;
    raw.beat = prevWire.beat = nextBeat;
    raw.hue = prevWire.hue = nextHue;
    raw.intensity = prevWire.intensity = nextIntensity;
    raw.strobe = prevWire.strobe = nextStrobe;
    raw.cam = prevWire.cam = nextCam;
    raw.energy = prevWire.energy = nextEnergy;
    raw.build = prevWire.build = nextBuild;
    raw.breakdown = prevWire.breakdown = nextBreakdown;
    raw.drop_env = prevWire.drop_env = nextDropEnv;
    raw.orbit = prevWire.orbit = nextOrbit;
    raw.sun_angle = prevWire.sun_angle = nextSunAngle;

    // /vj/beat is a float row (f.hits.beat is undefined): detect rising edges cleanly with hysteresis.
    if (nextBeat < 0.30) beatArmed = true;
    if (nextBeat >= 0.45 && (prevBeatWire < 0.45 || beatArmed)) {
      beatPulseAge = 0;
      beatPulseAmp = clamp(nextBeat, 0.40, 1.0);
      beatArmed = false;
    }
    prevBeatWire = nextBeat;

    // Trigger rows: handle multi-edge frames cleanly via f.hits and f.peak.
    const shockHits = Math.max(0, Math.floor(finite(hits?.shock, 0)));
    if (shockHits > 0) {
      out.silenceSec = 0;
      const pVal = clamp(finite(peak?.shock, 1.0), 0.35, 1.5);
      const count = Math.min(shockHits, MAX_SHOCKS);
      for (let i = 0; i < count; i++) {
        spawnShock(pVal);
      }
    }

    const hitHits = Math.max(0, Math.floor(finite(hits?.hit, 0)));
    if (hitHits > 0) {
      out.silenceSec = 0;
      const pVal = clamp(finite(peak?.hit, 1.0), 0.25, 1.0);
      out.hitEnv = clamp(out.hitEnv + hitHits * (0.62 + 0.38 * pVal), 0, 1.5);
    }

    const dropHits = Math.max(0, Math.floor(finite(hits?.drop, 0)));
    if (dropHits > 0) {
      out.silenceSec = 0;
      const pVal = clamp(finite(peak?.drop, 1.0), 0.5, 1.0);
      const count = Math.min(dropHits, MAX_SHOCKS);
      for (let i = 0; i < count; i++) {
        spawnShock(1.35 * pVal);
      }
      out.dropImpulse = clamp(out.dropImpulse + dropHits * pVal, 0, 1.4);
    }

    // Fixed 1/120 s sub-stepping for 30/60/120 Hz & dt = 0.1 s hitch invariance.
    accum += dt;
    let steps = 0;
    while (accum >= FIXED_DT - 1e-9 && steps < MAX_SUBSTEPS) {
      advanceSubstep(FIXED_DT);
      accum -= FIXED_DT;
      steps += 1;
    }
    if (accum < 0) accum = 0;
    if (steps === 0 && dt > 0) {
      advanceSubstep(dt);
      accum = 0;
    }

    evaluateCamera(out, out.camera);
    evaluateSunDir(out.sunAngle, out.t, out.lockCam, out.sun);
    return out;
  }

  reset(null);

  return {
    reset,
    step,
    state: out,
    setLockCam(v) {
      out.lockCam = Boolean(v);
      evaluateCamera(out, out.camera);
      evaluateSunDir(out.sunAngle, out.t, out.lockCam, out.sun);
    },
  };
}
