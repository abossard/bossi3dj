// Deterministic OSC control shaper for the Swarm planet concept.
// Pure fixed-step state machine: sanitizes wire values, smooths /vj/hue along the
// shortest unit-circle arc, applies asymmetric attack/release envelopes tuned to the
// observed show__drowning.jsonl.gz wire bands, and tracks up to 4 overlapping /vj/shock waves.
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

// Curated shock epicenters kept cleanly in central-to-upper sunlit continents so overlapping shocks sweep
// gracefully across sculpted terrain (zero detached polar caps, zero torn U-hooks inside the 7:30-8:30 ring lane!).
const EPICENTERS = [
  [-0.52, 0.18, 0.835],
  [-0.08, 0.14, 0.987],
  [-0.36, 0.06, 0.931],
  [-0.16, 0.20, 0.967],
  [-0.44, -0.06, 0.896],
  [-0.26, 0.12, 0.958],
];

// Normalize pre-baked epicenters once at module load.
for (let i = 0; i < EPICENTERS.length; i++) {
  const e = EPICENTERS[i];
  const inv = 1 / Math.hypot(e[0], e[1], e[2]);
  e[0] *= inv;
  e[1] *= inv;
  e[2] *= inv;
}

const LIMITS = {
  "/vj/level": [0, 1],
  "/vj/bass": [0, 1],
  "/vj/beat": [0, 1],
  "/vj/hue": [0, 1],
  "/vj/intensity": [0, 1],
  "/vj/strobe": [0, 1],
  "/vj/shock": [0, 1.5],
  "/vj/height": [0, 1],
  "/vj/fog": [0, 1],
  "/vj/energy": [0, 1],
  "/vj/hit": [0, 1],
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

  const raw = {
    level: 0.5,
    bass: 0.0,
    beat: 0.0,
    hue: 0.0,
    intensity: 0.5,
    strobe: 0.0,
    shock: 0.0,
    height: 0.3,
    fog: 0.35,
    energy: 0.3,
    hit: 0.0,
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
      ringRadius: 0,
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
    height: 0.3,
    heightNorm: 0.5,
    fog: 0.35,
    fogNorm: 0.35,
    energy: 0.3,
    hitEnv: 0.0,
    shockActivity: 0.0,
    idleBlend: 0.0,
    silenceSec: 0.0,
    shocks,
  };

  let prevShockWire = 0;
  let prevBeatWire = 0;
  let prevHitWire = 0;
  let lastShockSpawnT = -10;
  let shockCursor = 0;
  let epicenterCursor = 0;
  let beatPulseAge = 5.0;
  let beatPulseAmp = 0.0;

  function reset(initMap) {
    // Re-seed PRNG on reset so warmup passes never perturb deterministic trace playback.
    rng = mulberry32(seed);
    raw.level = sanitize("/vj/level", initMap?.["/vj/level"] ?? 0.5) ?? 0.5;
    raw.bass = sanitize("/vj/bass", initMap?.["/vj/bass"] ?? 0.0) ?? 0.0;
    raw.beat = sanitize("/vj/beat", initMap?.["/vj/beat"] ?? 0.0) ?? 0.0;
    raw.hue = sanitize("/vj/hue", initMap?.["/vj/hue"] ?? 0.0) ?? 0.0;
    raw.intensity = sanitize("/vj/intensity", initMap?.["/vj/intensity"] ?? 0.5) ?? 0.5;
    raw.strobe = sanitize("/vj/strobe", initMap?.["/vj/strobe"] ?? 0.0) ?? 0.0;
    raw.shock = 0.0;
    raw.height = sanitize("/vj/height", initMap?.["/vj/height"] ?? 0.3) ?? 0.3;
    raw.fog = sanitize("/vj/fog", initMap?.["/vj/fog"] ?? 0.35) ?? 0.35;
    raw.energy = sanitize("/vj/energy", initMap?.["/vj/energy"] ?? 0.3) ?? 0.3;
    raw.hit = 0.0;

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
    out.height = raw.height;
    out.heightNorm = remapHeight(raw.height);
    out.fog = raw.fog;
    out.fogNorm = remapFog(raw.fog);
    out.energy = raw.energy;
    out.hitEnv = 0;
    out.shockActivity = 0;
    out.idleBlend = 0;
    out.silenceSec = 0;

    prevShockWire = 0;
    prevBeatWire = raw.beat;
    prevHitWire = 0;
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
      s.ringRadius = 0;
    }
  }

  // Observed show__drowning auto-mode band: 0.32..0.58; expands cleanly to 0..1 manual range.
  function remapIntensity(v) {
    const core = smoothstep(0.35, 0.565, v) * 0.84;
    const manual = clamp((v - 0.565) / 0.435, 0, 1) * 0.16;
    return clamp(core + manual, 0, 1);
  }

  // Observed show__drowning auto-mode band: 0.237..0.336.
  // 0 = close oblique limb skim, 1 = full-planet orbital read.
  function remapHeight(v) {
    const autoBand = smoothstep(0.236, 0.338, v) * 0.86;
    const lowManual = -clamp((0.236 - v) / 0.236, 0, 1) * 0.12;
    const highManual = clamp((v - 0.338) / 0.662, 0, 1) * 0.14;
    return clamp(0.08 + autoBand + lowManual + highManual, 0, 1);
  }

  // Observed show__drowning auto-mode band: 0.29..0.46.
  function remapFog(v) {
    return clamp(smoothstep(0.28, 0.47, v) * 0.78 + clamp((v - 0.47) / 0.53, 0, 1) * 0.22, 0, 1);
  }

  function spawnShock(strength) {
    // Pick an inactive slot if available, otherwise overwrite the oldest active slot.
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

    // Small deterministic jitter around curated hemisphere anchor.
    const jx = (rng() - 0.5) * 0.14;
    const jy = (rng() - 0.5) * 0.14;
    const jz = (rng() - 0.5) * 0.08;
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
    s.strength = clamp(strength, 0.25, 1.5);
    s.dirX = dx;
    s.dirY = dy;
    s.dirZ = dz;
    s.frontAngle = 0.04;
    s.width = 0.24 + 0.06 * (s.strength / 1.5);
    s.fade = 1.0;
    s.ringRadius = 1.15;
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
      case "/vj/hue": raw.hue = v; break;
      case "/vj/intensity": raw.intensity = v; break;
      case "/vj/strobe": raw.strobe = v; break;
      case "/vj/shock":
        if (v > 0.12 && (prevShockWire <= 0.12 || (out.t - lastShockSpawnT > 0.14 && v > prevShockWire + 0.2))) {
          spawnShock(v);
        }
        prevShockWire = v;
        raw.shock = v;
        break;
      case "/vj/height": raw.height = v; break;
      case "/vj/fog": raw.fog = v; break;
      case "/vj/energy": raw.energy = v; break;
      case "/vj/hit":
        if (v > 0.5 && prevHitWire <= 0.5) {
          out.hitEnv = Math.min(1.0, out.hitEnv + 0.85);
        }
        prevHitWire = v;
        raw.hit = v;
        break;
    }
  }

  function step(dt, suppressTriggers = false) {
    out.t += dt;
    out.silenceSec += dt;

    // Deliberate autonomous motion engages smoothly during prolonged OSC silence.
    const idleTarget = smoothstep(2.5, 6.5, out.silenceSec);
    out.idleBlend = arFollow(out.idleBlend, idleTarget, dt, 1.2, 0.35);
    const idleWaveA = 0.5 + 0.5 * Math.sin(out.t * 0.34);
    const idleWaveB = 0.5 + 0.5 * Math.sin(out.t * 0.19 + 1.4);

    // Effective targets blend live wire with subtle autonomous breathing when idle.
    const effLevel = raw.level * (1 - out.idleBlend) + (0.28 + 0.16 * idleWaveA) * out.idleBlend;
    const effBass = raw.bass * (1 - out.idleBlend) + (0.08 + 0.14 * idleWaveB) * out.idleBlend;
    const effBeat = suppressTriggers ? 0 : raw.beat;
    const effStrobe = suppressTriggers ? 0 : raw.strobe;
    const effHeight = raw.height * (1 - out.idleBlend) + (0.312 + 0.018 * Math.sin(out.t * 0.13)) * out.idleBlend;

    // Asymmetric attack/release envelopes tuned to 100 Hz wire steps.
    out.level = arFollow(out.level, effLevel, dt, 0.042, 0.280);
    out.bass = arFollow(out.bass, effBass, dt, 0.032, 0.290);
    out.bassBreath = arFollow(out.bassBreath, effBass, dt, 0.075, 0.380);
    out.beat = arFollow(out.beat, effBeat, dt, 0.012, 0.190);
    out.intensity = arFollow(out.intensity, raw.intensity, dt, 0.220, 0.480);
    out.intensityNorm = remapIntensity(out.intensity);
    out.strobe = arFollow(out.strobe, effStrobe, dt, 0.012, 0.075);
    out.height = arFollow(out.height, effHeight, dt, 0.420, 0.560);
    out.heightNorm = remapHeight(out.height);
    out.fog = arFollow(out.fog, raw.fog, dt, 0.450, 0.650);
    out.fogNorm = remapFog(out.fog);
    out.energy = arFollow(out.energy, raw.energy, dt, 0.280, 0.480);
    out.hitEnv = Math.max(0, out.hitEnv * Math.exp(-dt / 0.35));

    // Shortest-arc unit-circle smoothing for /vj/hue (zero jump across 0.997 -> 0.000).
    const hueTarget = (raw.hue + out.idleBlend * 0.006 * out.t) % 1;
    const targetAngle = hueTarget * TWO_PI;
    const tc = Math.cos(targetAngle);
    const ts = Math.sin(targetAngle);
    const hAlpha = 1 - Math.exp(-dt / 0.22);
    // Guard exact antipodal vector so interpolation stays deterministic on shortest arc.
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

    // Orbital ring resonance wave driven by /vj/beat (with slow autonomous shimmer in idle).
    beatPulseAge += dt;
    if (out.idleBlend > 0.2 && beatPulseAge > 3.6) {
      beatPulseAge = 0;
      beatPulseAmp = 0.28 * out.idleBlend;
    }
    const waveSpeed = 1.45;
    out.beatWave = beatPulseAge * waveSpeed; // 0..1 sweeps inner->outer ring radius
    out.beatEnergy = beatPulseAmp * Math.exp(-beatPulseAge * 2.1);

    // Advance overlapping shockwave pool.
    let shockSum = 0;
    for (let i = 0; i < MAX_SHOCKS; i++) {
      const s = shocks[i];
      if (s.active === 0) continue;
      s.age += dt;
      if (s.age >= 2.8) {
        s.active = 0;
        s.fade = 0;
        continue;
      }
      // Nonlinear decelerating wavefront across planetary hemisphere (0.04 -> ~2.35 rad).
      s.frontAngle = 0.04 + 1.42 * Math.pow(s.age, 0.84);
      s.width = 0.20 + 0.16 * Math.min(1.2, s.age);
      // Fast rise, smooth exponential tail so overlapping waves build without clipping.
      const envIn = smoothstep(0.0, 0.045, s.age);
      const envOut = Math.exp(-s.age * 1.15);
      s.fade = envIn * envOut;
      s.ringRadius = 1.12 + s.age * 1.48;
      shockSum += s.fade * (s.strength / 1.5);
    }
    out.shockActivity = clamp(shockSum, 0, 1.5);

    return out;
  }

  return { reset, applyPacket, step, state: out };
}
