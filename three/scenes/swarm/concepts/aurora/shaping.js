// Pure deterministic OSC intake, sanitization, and musical envelope shaping for the aurora slice.
// Zero DOM or Three.js dependencies; zero per-frame allocations inside stepSimulation.

export const FIXED_DT = 1 / 60;
export const SHOCK_SLOTS = 4;

const BOUNDS = {
  level: { min: 0, max: 1, def: 0.5, kind: "float" },
  bass: { min: 0, max: 1, def: 0.0, kind: "float" },
  beat: { min: 0, max: 1, def: 0.0, kind: "float" },
  hue: { min: 0, max: 1, def: 0.0, kind: "float" },
  intensity: { min: 0, max: 1, def: 0.5, kind: "float" },
  strobe: { min: 0, max: 1, def: 0.0, kind: "float" },
  energy: { min: 0, max: 1, def: 0.3, kind: "float" },
  hit: { min: 0, max: 1, def: 0.0, kind: "trigger" },
  shock: { min: 0, max: 1.5, def: 0.0, kind: "trigger" },
  cam: { min: 0, max: 11, def: 0, kind: "int" },
  takeover: { min: 0, max: 1, def: 0.33, kind: "float" },
  fog: { min: 0, max: 1, def: 0.35, kind: "float" },
  height: { min: 0, max: 1, def: 0.3, kind: "float" },
  cam_speed: { min: 0, max: 1, def: 0.25, kind: "float" },
};

const ADDR_TO_KEY = {
  "/vj/level": "level",
  "/vj/bass": "bass",
  "/vj/beat": "beat",
  "/vj/hue": "hue",
  "/vj/intensity": "intensity",
  "/vj/strobe": "strobe",
  "/vj/energy": "energy",
  "/vj/hit": "hit",
  "/vj/shock": "shock",
  "/vj/cam": "cam",
  "/vj/takeover": "takeover",
  "/vj/fog": "fog",
  "/vj/height": "height",
  "/vj/cam_speed": "cam_speed",
};

const TWO_PI = Math.PI * 2;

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

export function sanitizeValue(key, value) {
  const b = BOUNDS[key];
  if (!b) return null;
  if (typeof value === "boolean") value = value ? 1 : 0;
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  let v = value;
  if (key === "hue") {
    v = ((v % 1) + 1) % 1;
    return v;
  }
  if (v < b.min) v = b.min;
  if (v > b.max) v = b.max;
  return b.kind === "int" ? Math.round(v) : v;
}

function clamp01(x) {
  return x < 0 ? 0 : x > 1 ? 1 : x;
}

function smoothstep(e0, e1, x) {
  const t = clamp01((x - e0) / (e1 - e0));
  return t * t * (3 - 2 * t);
}

// Asymmetric one-pole follower in seconds.
function followAsym(cur, target, dt, tauAttack, tauRelease) {
  const tau = target > cur ? tauAttack : tauRelease;
  const alpha = 1 - Math.exp(-dt / Math.max(tau, 1e-4));
  return cur + (target - cur) * alpha;
}

// Shortest-arc unit-circle angular smoother for /vj/hue in [0, 1).
function followHueCircle(cur, target, dt, tau) {
  let delta = ((target - cur + 0.5) % 1 + 1) % 1 - 0.5;
  const alpha = 1 - Math.exp(-dt / Math.max(tau, 1e-4));
  let next = (cur + delta * alpha) % 1;
  if (next < 0) next += 1;
  return next;
}

// Piecewise response that gives full travel across the real auto-mode wire band
// while softly compressing extreme manual/stress values without clipping.
function shapeBandWithKnee(x, bandLo, bandHi, outLo, outHi, maxOut) {
  if (x <= bandLo) {
    const t = bandLo > 0 ? clamp01(x / bandLo) : 0;
    return outLo * t;
  }
  if (x <= bandHi) {
    const t = (x - bandLo) / Math.max(bandHi - bandLo, 1e-5);
    return outLo + (outHi - outLo) * t;
  }
  const excess = (x - bandHi) / Math.max(1 - bandHi, 1e-5);
  const k = excess / (1 + 1.35 * excess);
  return outHi + (maxOut - outHi) * (k / (1 / 2.35));
}

export function createSimulation(seed = 1337) {
  const rand = mulberry32(seed);
  const raw = {
    level: BOUNDS.level.def,
    bass: BOUNDS.bass.def,
    beat: BOUNDS.beat.def,
    hue: BOUNDS.hue.def,
    intensity: BOUNDS.intensity.def,
    strobe: BOUNDS.strobe.def,
    energy: BOUNDS.energy.def,
    hit: 0,
    shock: 0,
    cam: 0,
    takeover: BOUNDS.takeover.def,
    fog: BOUNDS.fog.def,
    height: BOUNDS.height.def,
    cam_speed: BOUNDS.cam_speed.def,
  };

  const sim = {
    seed,
    rand,
    t: 0,
    raw,
    prevShockRaw: 0,
    prevHitRaw: 0,
    prevBeatRaw: 0,
    pendingShockAmp: 0,
    pendingHitAmp: 0,

    // Smoothed / shaped musical state
    level: 0.25,
    levelSlow: 0.25,
    bass: 0.0,
    bassSlow: 0.0,
    beatEnv: 0.0,
    beatPhase: 0.0,
    hue: 0.0,
    hueRad: 0.0,
    hueCos: 1.0,
    hueSin: 0.0,
    intensityRaw: 0.42,
    intensityGain: 1.0,
    strobe: 0.0,
    fogRaw: 0.35,
    fogDensity: 0.35,
    heightRaw: 0.30,
    camSpeed: 0.25,
    energy: 0.30,
    hitShear: 0.0,

    // Derived structural aurora controls (distinct morphology per state)
    foldCurl: 0.25,
    curtainSpread: 0.20,
    altitudeReach: 0.60,
    upperRed: 0.16,
    driftPhase: 0.0,
    glideDist: 0.0,

    // Overlapping shock ring buffer (4 concurrent coronal bursts)
    shockNextSlot: 0,
    shockActive: new Uint8Array(SHOCK_SLOTS),
    shockAge: new Float32Array(SHOCK_SLOTS),
    shockAmp: new Float32Array(SHOCK_SLOTS),
    shockSeed: new Float32Array(SHOCK_SLOTS),
    shockRadius: new Float32Array(SHOCK_SLOTS),
    shockEnv: new Float32Array(SHOCK_SLOTS),
    shockTotal: 0.0,

    // Camera pose (beat-free smooth polar glide)
    camX: 0.0,
    camY: 2.05,
    camZ: 0.0,
    lookX: 0.0,
    lookY: 13.0,
    lookZ: -85.0,
    camFov: 46.0,
  };

  return sim;
}

export function resetSimulation(sim, initialMap) {
  sim.rand = mulberry32(sim.seed);
  sim.t = 0;

  for (const key in BOUNDS) {
    sim.raw[key] = BOUNDS[key].def;
  }
  if (initialMap) {
    for (const addr in initialMap) {
      const key = ADDR_TO_KEY[addr];
      if (!key) continue;
      const v = sanitizeValue(key, initialMap[addr]);
      if (v !== null) sim.raw[key] = v;
    }
  }

  sim.prevShockRaw = 0;
  sim.prevHitRaw = 0;
  sim.prevBeatRaw = sim.raw.beat;
  sim.pendingShockAmp = 0;
  sim.pendingHitAmp = 0;

  sim.level = sim.raw.level;
  sim.levelSlow = sim.raw.level;
  sim.bass = sim.raw.bass;
  sim.bassSlow = sim.raw.bass;
  sim.beatEnv = sim.raw.beat * 0.5;
  sim.beatPhase = 0.0;
  sim.hue = sim.raw.hue;
  sim.hueRad = sim.hue * TWO_PI;
  sim.hueCos = Math.cos(sim.hueRad);
  sim.hueSin = Math.sin(sim.hueRad);
  sim.intensityRaw = sim.raw.intensity;
  sim.intensityGain = 1.0;
  sim.strobe = 0.0;
  sim.fogRaw = sim.raw.fog;
  sim.fogDensity = 0.36;
  sim.heightRaw = sim.raw.height;
  sim.camSpeed = sim.raw.cam_speed;
  sim.energy = sim.raw.energy;
  sim.hitShear = 0.0;

  sim.foldCurl = 0.25;
  sim.curtainSpread = 0.20;
  sim.altitudeReach = 0.62;
  sim.upperRed = 0.16;
  sim.driftPhase = 1.2;
  sim.glideDist = 0.0;

  sim.shockNextSlot = 0;
  for (let i = 0; i < SHOCK_SLOTS; i++) {
    sim.shockActive[i] = 0;
    sim.shockAge[i] = 10.0;
    sim.shockAmp[i] = 0.0;
    sim.shockSeed[i] = 0.0;
    sim.shockRadius[i] = 4.0;
    sim.shockEnv[i] = 0.0;
  }
  sim.shockTotal = 0.0;

  updateCameraPose(sim);
}

export function ingestWireEvent(sim, addr, value) {
  const key = ADDR_TO_KEY[addr];
  if (!key) return;
  const v = sanitizeValue(key, value);
  if (v === null) return;

  if (key === "shock") {
    if (v > 0.05 && sim.prevShockRaw <= 0.05) {
      if (v > sim.pendingShockAmp) sim.pendingShockAmp = v;
    }
    sim.prevShockRaw = v;
    sim.raw.shock = v;
    return;
  }

  if (key === "hit") {
    if (v > 0.05 && sim.prevHitRaw <= 0.05) {
      if (v > sim.pendingHitAmp) sim.pendingHitAmp = v;
    }
    sim.prevHitRaw = v;
    sim.raw.hit = v;
    return;
  }

  sim.raw[key] = v;
}

function triggerShockSlot(sim, amp) {
  const slot = sim.shockNextSlot;
  sim.shockNextSlot = (slot + 1) % SHOCK_SLOTS;
  sim.shockActive[slot] = 1;
  sim.shockAge[slot] = 0.0;
  sim.shockAmp[slot] = clamp01(amp / 1.5);
  sim.shockSeed[slot] = sim.rand();
}

function updateCameraPose(sim) {
  // Real wire /vj/height stays in 0.237..0.336 under auto mode, 0..1 manual.
  // Phrase-smoothed camera choreography gives clear cinematographic reframing across
  // calm (quiet wide bay), build (low rightward push past near bluff), drop (dramatic wide
  // coronal sweep), and stress (elevated Arctic panorama) — zero beat-pumping on lens/position!
  const hManual = smoothstep(0.45, 0.98, sim.heightRaw);
  const hAuto = shapeBandWithKnee(sim.heightRaw, 0.235, 0.34, 0.0, 1.0, 1.0);
  const tension = clamp01(sim.levelSlow * 0.6 + sim.bassSlow * 0.4);
  const storm = clamp01(sim.shockTotal * 0.65 + smoothstep(0.58, 0.92, sim.levelSlow) * 0.55);
  const t = sim.t;

  // Wide lateral parallax across the frozen fjord visibly shifts Plane 1 bluff vs Plane 2/3 mountains!
  const stateLateral = -10.0 + tension * 26.0 - storm * 22.0 + hManual * 14.0;
  sim.camX = Math.sin(t * 0.075 + 0.35) * 1.4 + stateLateral;

  // Calm: 2.6 m serene; build: low 1.42 m close to snow drifts; drop: 1.85 m wide; stress: 6.2 m elevated overview.
  const baseHeight = 2.65 - tension * 1.15 + (hAuto - 0.5) * 0.35 + hManual * 4.2;
  sim.camY = Math.max(1.40, baseHeight + Math.sin(t * 0.055) * 0.04);
  sim.camZ = -sim.glideDist;

  // Rule-of-thirds waterline (~62-66% from top), opening upward in drop and looking out in stress.
  const pitchDeg = 6.2 + tension * 0.8 + storm * 1.5 - hManual * 2.6 + Math.sin(t * 0.042) * 0.16;
  const pitchRad = pitchDeg * (Math.PI / 180);
  const yawOffset = Math.sin(t * 0.048 + 0.6) * 1.4 + (tension - 0.32) * 14.0 - storm * 16.0;
  sim.lookX = sim.camX * 0.45 + yawOffset;
  sim.lookY = sim.camY + Math.tan(pitchRad) * 90.0;
  sim.lookZ = sim.camZ - 90.0;

  // Smooth phrase-only FOV breadth (44 deg calm -> 48 deg build -> 53 deg drop -> 48 deg stress).
  sim.camFov = 44.0 + tension * 4.2 + storm * 5.0 - hManual * 2.5;
}

export function stepSimulation(sim, dt) {
  sim.t += dt;

  // Handle pending trigger rising edges without resetting existing waves.
  if (sim.pendingShockAmp > 0) {
    triggerShockSlot(sim, sim.pendingShockAmp);
    sim.pendingShockAmp = 0;
  }
  if (sim.pendingHitAmp > 0) {
    sim.hitShear = Math.min(1.0, sim.hitShear + sim.pendingHitAmp * 0.75);
    sim.pendingHitAmp = 0;
  }

  // Asymmetric attack/release envelopes tuned to real 100 Hz wire jitter.
  sim.level = followAsym(sim.level, sim.raw.level, dt, 0.065, 0.34);
  sim.levelSlow = followAsym(sim.levelSlow, sim.raw.level, dt, 1.1, 2.2);

  sim.bass = followAsym(sim.bass, sim.raw.bass, dt, 0.04, 0.28);
  sim.bassSlow = followAsym(sim.bassSlow, sim.raw.bass, dt, 0.9, 1.8);

  const beatTarget = sim.raw.beat;
  sim.beatEnv = followAsym(sim.beatEnv, beatTarget, dt, 0.025, 0.32);
  sim.prevBeatRaw = beatTarget;

  // Travelling magnetic Alfvén ripple along curtains: accelerates subtly on beat pulses.
  sim.beatPhase += dt * (0.42 + sim.beatEnv * 2.6 + sim.level * 0.55);

  // Unit-circle shortest-arc hue smoothing (zero jump across 0.997 -> 0.000).
  sim.hue = followHueCircle(sim.hue, sim.raw.hue, dt, 0.32);
  sim.hueRad = sim.hue * TWO_PI;
  sim.hueCos = Math.cos(sim.hueRad);
  sim.hueSin = Math.sin(sim.hueRad);

  sim.intensityRaw = followAsym(sim.intensityRaw, sim.raw.intensity, dt, 0.16, 0.45);
  // Real /vj/intensity stays in 0.32..0.58; soft-cap at 1.0 so stress never clips.
  sim.intensityGain = 0.78 + shapeBandWithKnee(sim.intensityRaw, 0.36, 0.56, 0.08, 0.34, 0.46);

  sim.strobe = followAsym(sim.strobe, sim.raw.strobe, dt, 0.018, 0.14);
  if (sim.strobe > 0.65) sim.strobe = 0.65;

  sim.fogRaw = followAsym(sim.fogRaw, sim.raw.fog, dt, 0.35, 0.85);
  // Real /vj/fog stays in 0.293..0.458 in auto mode; sensitive within that band, soft knee to 1.0.
  sim.fogDensity = shapeBandWithKnee(sim.fogRaw, 0.29, 0.46, 0.16, 0.78, 1.0);

  sim.heightRaw = followAsym(sim.heightRaw, sim.raw.height, dt, 0.45, 0.85);
  sim.camSpeed = followAsym(sim.camSpeed, sim.raw.cam_speed, dt, 0.4, 0.8);
  sim.energy = followAsym(sim.energy, sim.raw.energy, dt, 0.35, 0.65);
  sim.hitShear *= Math.exp(-dt / 0.42);

  // Advance overlapping coronal shock waves in ring buffer.
  let shockSum = 0.0;
  for (let i = 0; i < SHOCK_SLOTS; i++) {
    if (!sim.shockActive[i]) {
      sim.shockEnv[i] = 0.0;
      sim.shockRadius[i] = 3.0;
      continue;
    }
    const age = sim.shockAge[i] + dt;
    sim.shockAge[i] = age;
    if (age > 2.6) {
      sim.shockActive[i] = 0;
      sim.shockEnv[i] = 0.0;
      sim.shockRadius[i] = 3.0;
      continue;
    }
    // Fast zenith ignition (peaks around 0.13-0.16 s), smooth fan-out and decay by 0.6-1.5 s.
    const attack = 1 - Math.exp(-age / 0.045);
    const decay = Math.exp(-age / 0.38);
    const env = sim.shockAmp[i] * attack * decay * 1.45;
    sim.shockEnv[i] = env;
    // Normalized radial coronal expansion [0..1.4] fanning outward from magnetic zenith.
    sim.shockRadius[i] = 0.08 + 0.92 * (1 - Math.exp(-age * 2.8)) + age * 0.25;
    shockSum += env;
  }
  // Soft saturation so 2-3 overlapping max shocks stay incandescent without washing out black sky.
  sim.shockTotal = 1.0 - Math.exp(-shockSum * 0.92);

  // Autonomous breathing (visible during 30 s OSC silence as deliberate polar motion).
  const autoBreath = 0.5 + 0.5 * Math.sin(sim.t * 0.34 + 0.6);
  const autoDriftWave = 0.5 + 0.5 * Math.sin(sim.t * 0.19 - 0.8);

  // Macro structural morphology: calm (1 serene arc) -> build (coiled double curtains) -> drop (coronal storm).
  const macroEnergy = clamp01(
    sim.level * 0.48 + sim.levelSlow * 0.32 + sim.bass * 0.22 + sim.bassSlow * 0.16 + sim.shockTotal * 0.35
  );
  const targetFold = clamp01(0.14 + smoothstep(0.14, 0.82, macroEnergy) * 0.86 + sim.bass * 0.18 + autoBreath * 0.05);
  const targetSpread = clamp01(0.06 + smoothstep(0.18, 0.78, sim.levelSlow * 0.55 + sim.bassSlow * 0.45 + sim.shockTotal * 0.45) * 0.94);
  const targetReach = clamp01(0.36 + smoothstep(0.08, 0.88, sim.level * 0.65 + sim.levelSlow * 0.35) * 0.64);
  const targetRed = clamp01(0.04 + smoothstep(0.28, 0.86, sim.level * 0.5 + sim.bass * 0.35 + sim.shockTotal * 0.55) * 0.96);

  sim.foldCurl = followAsym(sim.foldCurl, targetFold, dt, 0.22, 0.65);
  sim.curtainSpread = followAsym(sim.curtainSpread, targetSpread, dt, 0.25, 0.75);
  sim.altitudeReach = followAsym(sim.altitudeReach, targetReach, dt, 0.18, 0.55);
  sim.upperRed = followAsym(sim.upperRed, targetRed, dt, 0.22, 0.65);

  const driftRate = 0.11 + sim.camSpeed * 0.16 + sim.level * 0.14 + autoDriftWave * 0.03;
  sim.driftPhase += dt * driftRate;

  // Smooth constant polar glide across the ice plain (no beat-pumping).
  const glideSpeed = 0.22 + sim.camSpeed * 0.48;
  sim.glideDist += dt * glideSpeed;

  updateCameraPose(sim);
}

// Resolve a named URL state into { windowName, targetS, holdQuietAfter }.
export function resolveStateSpec(traces, stateName) {
  if (stateName.startsWith("motion")) {
    const k = Number(stateName.slice("motion".length)) || 0;
    const base = traces.windows.calm;
    return {
      windowName: "calm",
      targetS: base.capture_s + k * FIXED_DT,
      holdQuietAfter: base.capture_s,
    };
  }
  if (stateName.startsWith("shock")) {
    const idx = Number(stateName.slice("shock".length)) || 0;
    const offsets = [0.02, 0.15, 0.60];
    const off = offsets[Math.max(0, Math.min(offsets.length - 1, idx))];
    const base = traces.windows.drop;
    return {
      windowName: "drop",
      targetS: (base.shock_ref_s ?? 8.605) + off,
      holdQuietAfter: null,
    };
  }
  const win = traces.windows[stateName] || traces.windows.calm;
  return {
    windowName: traces.windows[stateName] ? stateName : "calm",
    targetS: win.capture_s,
    holdQuietAfter: null,
  };
}

// Deterministically replay a trace window at exact 1/60 s steps to targetS.
export function simulateToState(traces, stateName, sim) {
  const spec = resolveStateSpec(traces, stateName);
  const win = traces.windows[spec.windowName];
  const addrs = traces.addresses;
  const events = win.events;

  resetSimulation(sim, win.initial);

  // Use exact integer step count so motion0..motion5 step cleanly by +1 tick each.
  const totalSteps = Math.max(1, Math.round(spec.targetS / FIXED_DT));
  let evIdx = 0;
  const evCount = events.length;

  for (let step = 1; step <= totalSteps; step++) {
    const tNext = step * FIXED_DT;
    while (evIdx < evCount && events[evIdx][0] <= tNext + 1e-7) {
      const ev = events[evIdx];
      evIdx++;
      if (spec.holdQuietAfter !== null && ev[0] > spec.holdQuietAfter + 1e-7) {
        continue;
      }
      ingestWireEvent(sim, addrs[ev[1]], ev[2]);
    }
    stepSimulation(sim, FIXED_DT);
  }

  return spec;
}
