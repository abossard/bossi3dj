// Pure deterministic control shaping, orbital kinematics, and trace replay for Horizon.
// Zero heap allocations inside step() and applyPacket().

export const FIXED_DT = 1 / 60;
export const MAX_SHOCKS = 4;

const TWO_PI = Math.PI * 2;
const DEG2RAD = Math.PI / 180;

// Contract wire ranges matching osc/contract.json (shared core v0 + proposed scene rows).
export const WIRE_LIMITS = {
  "/vj/level":     [0, 1, 0.5],
  "/vj/bass":      [0, 1, 0.0],
  "/vj/beat":      [0, 1, 0.0],
  "/vj/hue":       [0, 1, 0.0],
  "/vj/intensity": [0, 1, 0.5],
  "/vj/strobe":    [0, 1, 0.0],
  "/vj/energy":    [0, 1, 0.3],
  "/vj/hit":       [0, 1, 0.0],
  "/vj/shock":     [0, 1.5, 0.0],
  "/vj/cam":       [0, 11, 0],
  "/vj/height":    [0, 1, 0.3],
  "/vj/fog":       [0, 1, 0.35],
};

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function nextRand() {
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

function smoothstep(e0, e1, x) {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

// Asymmetric exponential smoothing: fast attack, musical release.
function expFollow(cur, target, dt, tauAttack, tauRelease) {
  const tau = target > cur ? tauAttack : tauRelease;
  const k = 1 - Math.exp(-dt / Math.max(1e-4, tau));
  return cur + (target - cur) * k;
}

// Sanitize arbitrary wire inputs: drop NaN/Inf/non-numbers, clamp to contract range.
export function sanitizeWire(value, lo, hi, fallback) {
  if (typeof value === "boolean") value = value ? 1 : 0;
  if (typeof value !== "number" || !Number.isFinite(value)) return fallback;
  return clamp(value, lo, hi);
}

// Map /vj/height (active auto band 0.237..0.336, full manual 0..1) to inclination in degrees.
// Clear 3-act architectural choreography: calm ~26 deg wide spiral -> build ~18 deg sculpted oblique
// -> drop/stress ~13 deg monumental Gargantua lower-third framing (unbroken black shadow core).
function mapHeightToInclinationDeg(h) {
  if (h <= 0.237) {
    const u = smoothstep(0.0, 0.237, h);
    return 11.8 + u * 1.2; // 11.8 .. 13.0 deg
  }
  if (h <= 0.336) {
    const u = (h - 0.237) / (0.336 - 0.237);
    const s = u * 0.8 + u * u * (3 - 2 * u) * 0.2;
    return 13.0 + s * 14.0; // 13.0 .. 27.0 deg
  }
  const u = smoothstep(0.336, 1.0, h);
  return 27.0 + u * 15.0; // 27.0 .. 42.0 deg
}

// Map /vj/intensity (active auto band 0.32..0.58, manual 0..1) with tight filmic worst-case ceiling.
function mapIntensityGain(v) {
  if (v <= 0.32) {
    return 0.62 + (v / 0.32) * 0.20; // 0.62 .. 0.82
  }
  if (v <= 0.58) {
    const u = (v - 0.32) / (0.58 - 0.32);
    return 0.82 + u * 0.36; // 0.82 .. 1.18
  }
  // Tight filmic saturation above 0.58 so stress (1.0) stays composed with zero white-out.
  const u = (v - 0.58) / 0.42;
  return 1.18 + 0.09 * (1 - Math.exp(-2.2 * u)); // 1.18 .. 1.26
}

// Map /vj/fog (active auto band 0.29..0.46, manual 0..1) to localized disk coronal haze.
function mapFogHalo(v) {
  if (v <= 0.29) return (v / 0.29) * 0.22;
  if (v <= 0.46) return 0.22 + ((v - 0.29) / 0.17) * 0.53; // 0.22 .. 0.75
  return 0.75 + 0.25 * smoothstep(0.46, 1.0, v);
}

export function createSimulation(seed = 1337) {
  const rng = mulberry32(seed);
  // Deterministic phase seeds for autonomous slow drift (never allocated per frame).
  const phaseAz = rng() * TWO_PI;
  const phaseInc = rng() * TWO_PI;

  // Raw sanitized wire values (12 slots aligned with traces.json addrs).
  const raw = {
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
    height: 0.3,
    fog: 0.35,
  };

  // Previous trigger values for rising-edge detection.
  let prevShock = 0;
  let prevHit = 0;

  // Shaped envelopes.
  const env = {
    level: 0.35,
    levelSlow: 0.35,
    bass: 0.0,
    bassSlow: 0.0,
    beat: 0.0,
    intensity: 0.5,
    strobe: 0.0,
    energy: 0.3,
    height: 0.3,
    fog: 0.35,
    hit: 0.0,
    hueCos: 1.0,
    hueSin: 0.0,
  };

  // Fixed 4-slot overlapping shockwave ring buffer (zero allocations).
  const shockActive = new Uint8Array(MAX_SHOCKS);
  const shockAge = new Float32Array(MAX_SHOCKS);
  const shockAmp = new Float32Array(MAX_SHOCKS);
  const shockRadius = new Float32Array(MAX_SHOCKS);
  const shockEffAmp = new Float32Array(MAX_SHOCKS);
  let newestShockSlot = -1;

  // Integrated continuous phase clocks (monotonic, never jump on parameter changes).
  let simTime = 0;
  let orbitAngle = 0;
  let diskFlowTime = 0;
  let camRadius = 14.2;
  let camInclination = 16.0 * DEG2RAD;
  let camRoll = 4.0 * DEG2RAD;
  let silenceTime = 0;

  // Pre-allocated output camera & shader parameter bag (mutated in place, zero per-frame allocs).
  const out = {
    time: 0,
    diskFlowTime: 0,
    // Camera orthonormal basis & position in black-hole units (r_s = 1).
    camPosX: 0, camPosY: 0, camPosZ: 14.2,
    camRightX: 1, camRightY: 0, camRightZ: 0,
    camUpX: 0, camUpY: 1, camUpZ: 0,
    camFwdX: 0, camFwdY: 0, camFwdZ: -1,
    tanHalfFov: Math.tan(21.5 * DEG2RAD), // fixed ~43 deg vertical FOV (anamorphic IMAX feel, zero beat pumping!)
    framingOffsetX: -0.045,               // subtle composition offset so approaching crescent sits on golden section
    framingOffsetY: 0.012,
    // Optical & plasma uniforms
    radiativeTemp: 0.5,
    turbulence: 0.2,
    diskThickness: 0.36,
    innerRadius: 2.85,
    outerRadius: 11.8,
    photonPulse: 0.0,
    coronaGlow: 0.35,
    intensityGain: 1.0,
    strobeHighlight: 0.0,
    hueCos: 1.0,
    hueSin: 0.0,
    starIntensity: 1.0,
    exposure: 1.0,
    bloomStrength: 0.28,
    bloomThreshold: 1.08,
    bloomRadius: 0.55,
    // 4 overlapping shockwave slots
    shockRadius,
    shockEffAmp,
    // Telemetry snapshot
    inclinationDeg: 16.0,
    camRadius: 14.2,
    activeShocks: 0,
  };

  function spawnOrBoostShock(amp) {
    // Same 50 ms wire pulse can step up (e.g. 0.6 -> 1.5 within 12 ms in show__drowning).
    if (newestShockSlot >= 0 && shockActive[newestShockSlot] && shockAge[newestShockSlot] < 0.065) {
      if (amp > shockAmp[newestShockSlot]) shockAmp[newestShockSlot] = amp;
      return;
    }
    // Choose an inactive slot, or recycle the oldest active slot.
    let slot = -1;
    let maxAge = -1;
    for (let i = 0; i < MAX_SHOCKS; i++) {
      if (!shockActive[i]) {
        slot = i;
        break;
      }
      if (shockAge[i] > maxAge) {
        maxAge = shockAge[i];
        slot = i;
      }
    }
    shockActive[slot] = 1;
    shockAge[slot] = 0;
    shockAmp[slot] = amp;
    shockRadius[slot] = 2.6;
    shockEffAmp[slot] = 0;
    newestShockSlot = slot;
  }

  function reset(initialValues, addrs) {
    simTime = 0;
    orbitAngle = 0;
    diskFlowTime = 0;
    silenceTime = 0;
    prevShock = 0;
    prevHit = 0;
    newestShockSlot = -1;
    for (let i = 0; i < MAX_SHOCKS; i++) {
      shockActive[i] = 0;
      shockAge[i] = 0;
      shockAmp[i] = 0;
      shockRadius[i] = 0;
      shockEffAmp[i] = 0;
    }

    // Load contract defaults first.
    raw.level = 0.5;
    raw.bass = 0.0;
    raw.beat = 0.0;
    raw.hue = 0.0;
    raw.intensity = 0.5;
    raw.strobe = 0.0;
    raw.energy = 0.3;
    raw.hit = 0.0;
    raw.shock = 0.0;
    raw.cam = 0;
    raw.height = 0.3;
    raw.fog = 0.35;

    if (initialValues && addrs) {
      for (let i = 0; i < addrs.length; i++) {
        applyByIndex(i, initialValues[i], addrs, true);
      }
    }

    // Snap slow state to initial conditions so replay starts settled without an artificial jump.
    env.level = raw.level;
    env.levelSlow = raw.level;
    env.bass = raw.bass;
    env.bassSlow = raw.bass;
    env.beat = raw.beat;
    env.intensity = raw.intensity;
    env.strobe = raw.strobe;
    env.energy = raw.energy;
    env.height = raw.height;
    env.fog = raw.fog;
    env.hit = 0;
    const hRad = raw.hue * TWO_PI;
    env.hueCos = Math.cos(hRad);
    env.hueSin = Math.sin(hRad);

    camInclination = mapHeightToInclinationDeg(env.height) * DEG2RAD;
    camRadius = 14.5;
    camRoll = 5.0 * DEG2RAD;
    computeOutputs();
  }

  function applyByIndex(addrIdx, value, addrs, silent = false) {
    const addr = addrs[addrIdx];
    const lim = WIRE_LIMITS[addr];
    if (!lim) return;
    const v = sanitizeWire(value, lim[0], lim[1], lim[2]);
    if (!silent) silenceTime = 0;
    switch (addr) {
      case "/vj/level":     raw.level = v; break;
      case "/vj/bass":      raw.bass = v; break;
      case "/vj/beat":      raw.beat = v; break;
      case "/vj/hue":       raw.hue = v - Math.floor(v); break;
      case "/vj/intensity": raw.intensity = v; break;
      case "/vj/strobe":    raw.strobe = v; break;
      case "/vj/energy":    raw.energy = v; break;
      case "/vj/height":    raw.height = v; break;
      case "/vj/fog":       raw.fog = v; break;
      case "/vj/cam":       raw.cam = Math.round(v); break;
      case "/vj/hit":
        if (!silent && v > 0.1 && prevHit <= 0.1) env.hit = Math.min(1.0, env.hit + v);
        prevHit = v;
        raw.hit = v;
        break;
      case "/vj/shock":
        if (!silent) {
          if (v > 0.05 && prevShock <= 0.05) {
            spawnOrBoostShock(v);
          } else if (v > prevShock + 0.1 && prevShock > 0.05) {
            // Same pulse stepped higher (observed 0.6 -> 1.5 in show__drowning).
            spawnOrBoostShock(v);
          }
        }
        prevShock = v;
        raw.shock = v;
        break;
      default:
        break;
    }
  }

  function computeOutputs() {
    // 1. Structural & optical parameters from shaped envelopes.
    // Separate slow phrase intensity from fast transients so calm/build/drop differ in geometry & density.
    const intensityGain = mapIntensityGain(env.intensity);
    const fogHalo = mapFogHalo(env.fog);

    // Radiative temperature rises smoothly with level + drop intensity; calm retains a surgical hot crescent peak.
    const tempDrive = clamp(0.46 + 0.48 * env.level + 0.16 * (intensityGain - 0.82), 0.42, 1.06);
    // Bass drives vertical disk scale height and Keplerian filament shear turbulence.
    const turbDrive = clamp(0.08 + 0.84 * env.bass + 0.22 * env.bassSlow, 0.06, 1.08);

    // Clear 3-act structural evolution (calm -> build -> drop):
    // calm: compact sparse wispy disk (rOut ~7.7, thin H=0.08);
    // build: braided turbulent spiral + dark dust belt (rOut ~8.9, H=0.16);
    // drop/stress: flared wide crown & sweeping turbulent wings (rOut ~10.1, H=0.25) with ISCO >= 3.22 r_s!
    const dropBoost = smoothstep(0.43, 0.56, env.intensity);
    const macroEnergy = clamp(0.38 * env.levelSlow + 0.34 * env.bassSlow + 0.28 * dropBoost, 0, 1);
    const innerR = 3.70 - 0.46 * macroEnergy; // 3.70 (calm) -> 3.24 (drop/stress)
    const outerR = 7.6 + 2.45 * macroEnergy;  // 7.6 (calm) -> 8.8 (build) -> 10.05 (drop/stress)
    const diskThickness = 0.08 + 0.17 * clamp(turbDrive, 0, 1);

    // 2. Smooth orbital camera geometry (no lens pumping on beat!).
    // Slow autonomous drift persists cleanly through 30 s OSC silence (idle).
    const idleFactor = smoothstep(2.0, 8.0, silenceTime);
    const idleIncOffset = idleFactor * (4.2 * Math.sin(simTime * 0.14 + phaseInc) * DEG2RAD);
    const inc = clamp(camInclination + idleIncOffset, 4.5 * DEG2RAD, 44.0 * DEG2RAD);

    // Azimuth orbits smoothly at a majestic, steady angular rate.
    const az = orbitAngle + 0.35 + 0.05 * Math.sin(phaseAz);
    const cosInc = Math.cos(inc);
    const sinInc = Math.sin(inc);
    const cosAz = Math.cos(az);
    const sinAz = Math.sin(az);

    const px = camRadius * cosInc * sinAz;
    const py = camRadius * sinInc;
    const pz = camRadius * cosInc * cosAz;

    // Look at origin (0, 0, 0). Forward = normalize(-pos).
    const invR = 1 / Math.max(1e-5, Math.hypot(px, py, pz));
    const fx = -px * invR;
    const fy = -py * invR;
    const fz = -pz * invR;

    // World up = (0, 1, 0), right = normalize(cross(fwd, worldUp)).
    let rx = -fz;
    let ry = 0;
    let rz = fx;
    const rLen = Math.hypot(rx, ry, rz);
    if (rLen > 1e-5) {
      rx /= rLen;
      rz /= rLen;
    } else {
      rx = 1; ry = 0; rz = 0;
    }
    // Unrolled camera up = cross(right, fwd).
    const ux0 = ry * fz - rz * fy;
    const uy0 = rz * fx - rx * fz;
    const uz0 = rx * fy - ry * fx;

    // Apply smooth cinematic bank/roll around forward axis.
    const cosRoll = Math.cos(camRoll);
    const sinRoll = Math.sin(camRoll);
    const rightX = rx * cosRoll + ux0 * sinRoll;
    const rightY = ry * cosRoll + uy0 * sinRoll;
    const rightZ = rz * cosRoll + uz0 * sinRoll;
    const upX = ux0 * cosRoll - rx * sinRoll;
    const upY = uy0 * cosRoll - ry * sinRoll;
    const upZ = uz0 * cosRoll - rz * sinRoll;

    // Write all outputs in place.
    out.time = simTime;
    out.diskFlowTime = diskFlowTime;
    out.camPosX = px; out.camPosY = py; out.camPosZ = pz;
    out.camRightX = rightX; out.camRightY = rightY; out.camRightZ = rightZ;
    out.camUpX = upX; out.camUpY = upY; out.camUpZ = upZ;
    out.camFwdX = fx; out.camFwdY = fy; out.camFwdZ = fz;

    // Subtle cinematic asymmetry keeping >=12-18% pitch-black margin on BOTH left & right borders even in stress.
    out.framingOffsetX = -0.022 + 0.052 * smoothstep(12.5, 25.0, inc / DEG2RAD);
    out.framingOffsetY = -0.008;

    out.radiativeTemp = tempDrive;
    out.turbulence = turbDrive;
    out.diskThickness = diskThickness;
    out.innerRadius = innerR;
    out.outerRadius = outerR;

    // Beat drives crisp localized photon-ring pulse; strobe adds bounded electric rim sheen.
    out.photonPulse = clamp(env.beat * 0.90 + env.strobe * 0.24 + env.hit * 0.20, 0, 1.05);
    out.coronaGlow = clamp(0.10 + 0.35 * fogHalo + 0.16 * env.levelSlow, 0.08, 0.60);
    out.intensityGain = intensityGain;
    out.strobeHighlight = clamp(env.strobe * 0.22, 0, 0.22);
    out.hueCos = env.hueCos;
    out.hueSin = env.hueSin;
    out.starIntensity = clamp(1.00 + 0.18 * (1 - env.levelSlow), 0.85, 1.18);

    // Laser-tight high-threshold surgical optical glare: radiant approaching focal peak with
    // ZERO milky bloom veil over the 8:30-10:30 dark ISCO moat even in drop & stress!
    out.exposure = clamp(1.02 + 0.06 * (intensityGain - 0.82), 0.98, 1.08);
    out.bloomStrength = clamp(0.09 + 0.04 * env.level + 0.02 * env.beat, 0.08, 0.14);
    out.bloomThreshold = 1.78;
    out.bloomRadius = 0.22;

    out.inclinationDeg = inc / DEG2RAD;
    out.camRadius = camRadius;
  }

  function step(dt) {
    simTime += dt;
    silenceTime += dt;

    // 1. Asymmetric attack/release envelopes tuned to real show__drowning wire characteristics.
    env.level     = expFollow(env.level,     raw.level,     dt, 0.035, 0.260);
    env.levelSlow = expFollow(env.levelSlow, raw.level,     dt, 0.320, 0.750);
    env.bass      = expFollow(env.bass,      raw.bass,      dt, 0.028, 0.240);
    env.bassSlow  = expFollow(env.bassSlow,  raw.bass,      dt, 0.300, 0.700);
    env.beat      = expFollow(env.beat,      raw.beat,      dt, 0.012, 0.145);
    env.intensity = expFollow(env.intensity, raw.intensity, dt, 0.100, 0.400);
    env.strobe    = expFollow(env.strobe,    raw.strobe,    dt, 0.010, 0.085);
    env.energy    = expFollow(env.energy,    raw.energy,    dt, 0.250, 0.650);
    env.height    = expFollow(env.height,    raw.height,    dt, 0.300, 0.380);
    env.fog       = expFollow(env.fog,       raw.fog,       dt, 0.450, 0.600);
    env.hit       = expFollow(env.hit,       0.0,           dt, 0.020, 0.420);

    // 2. Unit-circle shortest-arc smoothing for /vj/hue (zero seam pop across 0.99 -> 0.01).
    const targetRad = raw.hue * TWO_PI;
    const tCos = Math.cos(targetRad);
    const tSin = Math.sin(targetRad);
    const hueK = 1 - Math.exp(-dt / 0.32);
    let hc = env.hueCos + (tCos - env.hueCos) * hueK;
    let hs = env.hueSin + (tSin - env.hueSin) * hueK;
    const hLen = Math.hypot(hc, hs);
    if (hLen > 1e-4) {
      env.hueCos = hc / hLen;
      env.hueSin = hs / hLen;
    } else {
      // Exact 180-deg antipodal edge case: break symmetry deterministically clockwise.
      env.hueCos = tCos;
      env.hueSin = tSin;
    }

    // 3. Smooth orbital kinematics (no beat pumping on camera lens!).
    // Direct single-stage tracking from already-smooth env.height avoids sluggish double-lag on drops.
    const targetInc = mapHeightToInclinationDeg(env.height) * DEG2RAD;
    camInclination = expFollow(camInclination, targetInc, dt, 0.18, 0.22);

    // Clear 3-act camera distance escalation:
    // calm ~19.8 (serene wide void) -> build ~18.4 (sculpted mid-orbit) -> drop ~16.1 (~12% tighter hero impact!)
    // -> stress clamped >= 16.0 so all 4 borders retain >= 13% dark margin.
    const energyDrive = clamp(0.40 * env.levelSlow + 0.36 * env.bassSlow + 0.24 * env.energy, 0, 1);
    const heightProx = 1 - smoothstep(0.24, 0.336, env.height);
    const intensityProx = smoothstep(0.42, 0.56, env.intensity);
    const targetRadius = clamp(19.9 - 1.1 * energyDrive - 1.0 * heightProx - 2.1 * intensityProx, 16.0, 20.0);
    camRadius = expFollow(camRadius, targetRadius, dt, 0.32, 0.55);

    // Distinct architectural roll choreography: calm ~ -4 deg -> build ~ +4.5 deg -> drop ~ +11.5 deg!
    const targetRoll = (-4.2 + 6.5 * energyDrive + 4.5 * heightProx + 5.2 * intensityProx) * DEG2RAD;
    camRoll = expFollow(camRoll, targetRoll, dt, 0.32, 0.50);

    // Steady orbital angular velocity (continuous even during 30 s OSC silence).
    const angularVel = 0.028 + 0.026 * env.energy + 0.018 * env.hit;
    orbitAngle += angularVel * dt;

    // Keplerian plasma advection clock.
    const flowRate = 0.42 + 0.55 * env.levelSlow + 0.45 * env.bassSlow + 0.25 * env.energy;
    diskFlowTime += flowRate * dt;

    // 4. Advance all 4 overlapping relativistic shockwave slots.
    let activeCount = 0;
    for (let i = 0; i < MAX_SHOCKS; i++) {
      if (!shockActive[i]) {
        shockEffAmp[i] = 0;
        continue;
      }
      const age = shockAge[i] + dt;
      shockAge[i] = age;
      if (age >= 1.55) {
        shockActive[i] = 0;
        shockAmp[i] = 0;
        shockRadius[i] = 0;
        shockEffAmp[i] = 0;
        continue;
      }
      // Relativistic Mach shockwave propagation:
      // shock0 (+0.02s) ignites inner rim r~3.6; drop (+0.08s) tears across sculpted mid-disk r~5.1;
      // shock1 (+0.15s) sweeps mid-outer disk r~6.3; prior overlapping shock (0.55..0.86s) rides outer disk r~8.5-9.5!
      const r = 3.15 + 6.4 * (1 - Math.exp(-age * 4.2)) + age * 1.1;
      const rise = smoothstep(0.0, 0.025, age);
      const decay = Math.exp(-age * 1.80);
      const normAmp = clamp(shockAmp[i] / 1.5, 0, 1);
      shockRadius[i] = r;
      shockEffAmp[i] = normAmp * rise * decay;
      activeCount++;
    }
    out.activeShocks = activeCount;

    computeOutputs();
  }

  // Run a trace window from t=0 to targetTime in exact 1/60 s fixed steps.
  function runTrace(trace, addrs, targetTime) {
    reset(trace ? trace.initial : null, addrs);
    const events = trace ? trace.events : null;
    const nEvents = events ? events.length : 0;
    let evIdx = 0;
    const totalSteps = Math.max(0, Math.round(targetTime / FIXED_DT));

    for (let k = 0; k < totalSteps; k++) {
      const nextT = (k + 1) * FIXED_DT;
      while (evIdx < nEvents && events[evIdx][0] <= nextT + 1e-7) {
        const ev = events[evIdx];
        applyByIndex(ev[1], ev[2], addrs, false);
        evIdx++;
      }
      step(FIXED_DT);
    }
    return out;
  }

  return {
    out,
    raw,
    env,
    reset,
    applyByIndex,
    step,
    runTrace,
  };
}
