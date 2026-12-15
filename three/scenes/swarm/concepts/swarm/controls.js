// Deterministic OSC control shaper for the Swarm planet concept (Round 2 — kit core rows only).
// Pure fixed-step state machine: sanitizes wire values, smooths /vj/hue along the shortest
// unit-circle arc, derives physical swarm agitation & rupture envelopes exclusively from shared
// core OSC rows (/vj/level, /vj/bass, /vj/beat, /vj/intensity, /vj/shock, /vj/strobe, /vj/energy,
// /vj/hit, plus optional kit song rows), and tracks up to 4 overlapping /vj/shock wavefronts.
// Zero per-frame heap allocations inside step().

const TWO_PI = Math.PI * 2;
export const MAX_SHOCKS = 4;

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

// Curated shock epicenters spanning the Planet silhouette (upper-left backlit limb,
// upper crest, mid-equatorial front, and outer limb) so shocks genuinely rupture the
// crust silhouette and sweep outward across the rings.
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

// Core v0/v0.1 rows only. Legacy /vj/height and /vj/fog are intentionally unused.
const LIMITS = {
  "/vj/level": [0, 1],
  "/vj/bass": [0, 1],
  "/vj/beat": [0, 1],
  "/vj/hue": [0, 1],
  "/vj/intensity": [0, 1],
  "/vj/strobe": [0, 1],
  "/vj/shock": [0, 1.5],
  "/vj/energy": [0, 1],
  "/vj/hit": [0, 1],
  "/vj/build": [0, 1],
  "/vj/breakdown": [0, 1],
  "/vj/drop": [0, 1],
  "/vj/drop_env": [0, 1],
};

function sanitize(addr, v) {
  if (typeof v !== "number" || !Number.isFinite(v)) return null;
  const lim = LIMITS[addr];
  if (!lim) return null;
  if (addr === "/vj/hue") {
    const f = v % 1;
    return f < 0 ? f + 1 : f;
  }
  return clamp(v, lim[0], lim[1]);
}

export function createControlShaper(seed = 1337) {
  let rng = mulberry32(seed);
  let hueOverride = null;

  const raw = {
    level: 0.5,
    bass: 0.0,
    beat: 0.0,
    hue: 0.0,
    intensity: 0.5,
    strobe: 0.0,
    shock: 0.0,
    energy: 0.3,
    hit: 0.0,
    buildRow: 0.0,
    breakdownRow: 0.0,
    dropEnvRow: 0.0,
  };

  // Pre-allocated overlapping shock slots.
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
      width: 0.28,
      fade: 0,
      ringRadius: 1.0,
    });
  }

  // Output shaped state mutated in place every step (zero allocations).
  const out = {
    t: 0,
    level: 0.5,
    bass: 0.0,
    bassBreath: 0.0,
    beat: 0.0,
    beatWave: 0.0,
    beatEnergy: 0.0,
    hue: 0.0,
    hueCos: 1.0,
    hueSin: 0.0,
    intensity: 0.5,
    intensityNorm: 0.4,
    strobe: 0.0,
    energy: 0.3,
    hitEnv: 0.0,
    agitation: 0.0,
    buildFactor: 0.0,
    rupture: 0.0,
    shockActivity: 0.0,
    shockSwell: 0.0,
    idleBlend: 0.0,
    silenceSec: 0.0,
    shocks,
  };

  let prevShockWire = 0;
  let prevBeatWire = 0;
  let prevHitWire = 0;
  let prevDropWire = 0;
  let lastShockSpawnT = -10;
  let shockCursor = 0;
  let epicenterCursor = 0;
  let beatPulseAge = 5.0;
  let beatPulseAmp = 0.0;

  function remapIntensity(v) {
    // Observed show__drowning auto-mode band: 0.38..0.58; expands cleanly across 0..1 manual range.
    const core = smoothstep(0.38, 0.565, v) * 0.84;
    const manual = clamp((v - 0.565) / 0.435, 0, 1) * 0.16;
    return clamp(core + manual, 0, 1);
  }

  function setHueOverride(val) {
    if (typeof val === "number" && Number.isFinite(val)) {
      const f = val % 1;
      hueOverride = f < 0 ? f + 1 : f;
    } else {
      hueOverride = null;
    }
  }

  function reset(initMap) {
    rng = mulberry32(seed);
    raw.level = sanitize("/vj/level", initMap?.["/vj/level"] ?? 0.5) ?? 0.5;
    raw.bass = sanitize("/vj/bass", initMap?.["/vj/bass"] ?? 0.0) ?? 0.0;
    raw.beat = sanitize("/vj/beat", initMap?.["/vj/beat"] ?? 0.0) ?? 0.0;
    raw.hue = hueOverride !== null ? hueOverride : (sanitize("/vj/hue", initMap?.["/vj/hue"] ?? 0.0) ?? 0.0);
    raw.intensity = sanitize("/vj/intensity", initMap?.["/vj/intensity"] ?? 0.5) ?? 0.5;
    raw.strobe = sanitize("/vj/strobe", initMap?.["/vj/strobe"] ?? 0.0) ?? 0.0;
    raw.shock = 0.0;
    raw.energy = sanitize("/vj/energy", initMap?.["/vj/energy"] ?? 0.3) ?? 0.3;
    raw.hit = 0.0;
    raw.buildRow = sanitize("/vj/build", initMap?.["/vj/build"] ?? 0.0) ?? 0.0;
    raw.breakdownRow = sanitize("/vj/breakdown", initMap?.["/vj/breakdown"] ?? 0.0) ?? 0.0;
    raw.dropEnvRow = sanitize("/vj/drop_env", initMap?.["/vj/drop_env"] ?? 0.0) ?? 0.0;

    out.t = 0;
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
    out.strobe = raw.strobe;
    out.energy = raw.energy;
    out.hitEnv = 0;
    out.agitation = clamp(0.45 * out.level + 0.45 * out.bassBreath + 0.10 * out.intensityNorm, 0, 1);
    out.buildFactor = smoothstep(0.16, 0.44, out.agitation);
    out.rupture = 0;
    out.shockActivity = 0;
    out.shockSwell = 0;
    out.idleBlend = 0;
    out.silenceSec = 0;

    prevShockWire = 0;
    prevBeatWire = raw.beat;
    prevHitWire = 0;
    prevDropWire = 0;
    lastShockSpawnT = -10;
    shockCursor = 0;
    epicenterCursor = 0;
    beatPulseAge = 5.0;
    beatPulseAmp = 0.0;

    for (let i = 0; i < MAX_SHOCKS; i++) {
      const s = shocks[i];
      s.active = 0;
      s.age = 99;
      s.strength = 0;
      s.dirX = 0;
      s.dirY = 0;
      s.dirZ = 1;
      s.frontAngle = 0;
      s.width = 0.28;
      s.fade = 0;
      s.ringRadius = 1.0;
    }
  }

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
    s.width = 0.26 + 0.08 * (s.strength / 1.5);
    s.fade = 1.0;
    s.ringRadius = 1.06;
    lastShockSpawnT = out.t;
  }

  function applyPacket(addr, value) {
    const v = sanitize(addr, value);
    if (v === null) return;
    out.silenceSec = 0;
    switch (addr) {
      case "/vj/level": raw.level = v; break;
      case "/vj/bass": raw.bass = v; break;
      case "/vj/beat":
        if (v >= 0.45 && prevBeatWire < 0.45) {
          beatPulseAge = 0;
          beatPulseAmp = clamp(v, 0.4, 1.0);
        }
        prevBeatWire = v;
        raw.beat = v;
        break;
      case "/vj/hue":
        if (hueOverride === null) raw.hue = v;
        break;
      case "/vj/intensity": raw.intensity = v; break;
      case "/vj/strobe": raw.strobe = v; break;
      case "/vj/shock":
        if (v > 0.12 && (prevShockWire <= 0.12 || (out.t - lastShockSpawnT > 0.14 && v > prevShockWire + 0.2))) {
          spawnShock(v);
        }
        prevShockWire = v;
        raw.shock = v;
        break;
      case "/vj/energy": raw.energy = v; break;
      case "/vj/hit":
        if (v > 0.5 && prevHitWire <= 0.5) {
          out.hitEnv = Math.min(1.0, out.hitEnv + 0.85);
        }
        prevHitWire = v;
        raw.hit = v;
        break;
      case "/vj/build": raw.buildRow = v; break;
      case "/vj/breakdown": raw.breakdownRow = v; break;
      case "/vj/drop":
        if (v >= 0.5 && prevDropWire < 0.5) {
          spawnShock(1.35);
        }
        prevDropWire = v;
        break;
      case "/vj/drop_env": raw.dropEnvRow = v; break;
    }
  }

  function step(dt, suppressTriggers = false) {
    out.t += dt;
    out.silenceSec += dt;

    // Gentle autonomous breathing during prolonged OSC silence.
    const idleTarget = smoothstep(2.5, 6.5, out.silenceSec);
    out.idleBlend = arFollow(out.idleBlend, idleTarget, dt, 1.2, 0.35);
    const idleWaveA = 0.5 + 0.5 * Math.sin(out.t * 0.32);
    const idleWaveB = 0.5 + 0.5 * Math.sin(out.t * 0.19 + 1.4);

    const effLevel = raw.level * (1 - out.idleBlend) + (0.24 + 0.14 * idleWaveA) * out.idleBlend;
    const effBass = raw.bass * (1 - out.idleBlend) + (0.06 + 0.10 * idleWaveB) * out.idleBlend;
    const effBeat = suppressTriggers ? 0 : raw.beat;
    const effStrobe = suppressTriggers ? 0 : raw.strobe;

    out.level = arFollow(out.level, effLevel, dt, 0.045, 0.280);
    out.bass = arFollow(out.bass, effBass, dt, 0.035, 0.290);
    out.bassBreath = arFollow(out.bassBreath, effBass, dt, 0.090, 0.420);
    out.beat = arFollow(out.beat, effBeat, dt, 0.015, 0.190);
    out.intensity = arFollow(out.intensity, raw.intensity, dt, 0.220, 0.480);
    out.intensityNorm = remapIntensity(out.intensity);
    out.strobe = arFollow(out.strobe, effStrobe, dt, 0.014, 0.085);
    out.energy = arFollow(out.energy, raw.energy, dt, 0.280, 0.480);
    out.hitEnv = Math.max(0, out.hitEnv * Math.exp(-dt / 0.38));

    // Shortest-arc unit-circle smoothing for /vj/hue (zero jump across 0.997 -> 0.000).
    const hueTarget = hueOverride !== null ? hueOverride : (raw.hue + out.idleBlend * 0.005 * out.t) % 1;
    const targetAngle = hueTarget * TWO_PI;
    const tc = Math.cos(targetAngle);
    const ts = Math.sin(targetAngle);
    const hAlpha = hueOverride !== null ? 1.0 : 1 - Math.exp(-dt / 0.22);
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

    // Orbital ring resonance wave driven by /vj/beat.
    beatPulseAge += dt;
    if (out.idleBlend > 0.2 && beatPulseAge > 3.8) {
      beatPulseAge = 0;
      beatPulseAmp = 0.26 * out.idleBlend;
    }
    out.beatWave = beatPulseAge * 1.35;
    out.beatEnergy = beatPulseAmp * Math.exp(-beatPulseAge * 2.0);

    // Advance overlapping shockwave pool (outer ring transit takes ~1.1s, reformation ~2.8s).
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
      s.frontAngle = 0.05 + 1.55 * Math.pow(s.age, 0.82);
      s.width = 0.22 + 0.18 * Math.min(1.4, s.age);
      const envIn = smoothstep(0.0, 0.04, s.age);
      const envOut = Math.exp(-s.age * 1.10);
      s.fade = envIn * envOut;
      s.ringRadius = 1.06 + s.age * 1.58;
      shockSum += s.fade * (s.strength / 1.5);
      swellSum += envIn * Math.exp(-s.age * 0.68) * (s.strength / 1.5);
    }
    out.shockActivity = clamp(shockSum, 0, 1.5);
    out.shockSwell = clamp(swellSum, 0, 1.5);

    // Continuous physical macro-drivers computed strictly from shared core rows:
    // - agitation / buildFactor: quiet in calm (~0.02), strong in build (~0.88), full in drop/stress (1.0)
    // - rupture: 0 in calm and build, dramatic in drop (~0.95) and stress (~1.30)
    const rawAgit = clamp(
      0.46 * out.level +
        0.46 * out.bassBreath +
        0.14 * out.intensityNorm +
        0.16 * out.beatEnergy +
        0.35 * raw.buildRow -
        0.25 * raw.breakdownRow,
      0,
      1
    );
    out.agitation = arFollow(out.agitation, rawAgit, dt, 0.22, 0.72);
    out.buildFactor = smoothstep(0.18, 0.45, out.agitation);

    const rawRupture = clamp(
      0.78 * out.shockSwell +
        0.58 * smoothstep(0.45, 0.86, out.intensityNorm) +
        0.25 * out.hitEnv +
        0.50 * raw.dropEnvRow,
      0,
      1.35
    );
    out.rupture = arFollow(out.rupture, rawRupture, dt, 0.06, 0.55);

    return out;
  }

  return { reset, applyPacket, step, setHueOverride, state: out };
}
