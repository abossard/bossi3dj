// Pure causal OSC signal-conditioning layer shared by all Colossus concepts.
// Zero state-name branching: takes only raw /vj/* events and steps physical followers.

const DT = 1 / 120;

const clamp01 = (x) => Math.max(0, Math.min(1, x));
const remap = (x, lo, hi) => clamp01((x - lo) / (hi - lo));

function follow(cur, target, dt, tauAttack, tauRelease) {
  const tau = target > cur ? tauAttack : tauRelease;
  const k = 1 - Math.exp(-dt / Math.max(1e-4, tau));
  return cur + (target - cur) * k;
}

function slew(cur, target, dt, maxRate) {
  const delta = target - cur;
  const lim = maxRate * dt;
  if (Math.abs(delta) <= lim) return target;
  return cur + Math.sign(delta) * lim;
}

export function stepCausalRig(slice, tOffset = 0) {
  const raw = {
    "/vj/level": 0.1,
    "/vj/bass": 0.0,
    "/vj/beat": 0.0,
    "/vj/shock": 0.0,
    "/vj/strobe": 0.0,
    "/vj/intensity": 0.42,
    "/vj/fog": 0.35,
    "/vj/fog_glow": 0.35,
    "/vj/cam_speed": 0.25,
    "/vj/height": 0.3,
    "/vj/hue": 0.0,
    "/vj/grid_speed": 0.15,
    "/vj/energy": 0.3,
    "/vj/hit": 0.0,
    ...(slice.initial || {}),
  };

  const endRel = Math.max(0, slice.window_s + tOffset);
  const events = slice.events || [];
  let evIdx = 0;

  let levelFast = raw["/vj/level"];
  let levelSlow = raw["/vj/level"];
  let bassFast = raw["/vj/bass"];
  let bassSlow = raw["/vj/bass"];
  let beatEnv = raw["/vj/beat"];
  let shockEnv = 0.0;
  let shockPunch = 0.0;
  let strobeEnv = 0.0;
  let prevRawShock = raw["/vj/shock"];

  // Damped second-order spring-mass shock response (inertia)
  let springPos = 0.0;
  let springVel = 0.0;
  const omega0 = 13.5; // rad/s natural frequency
  const zeta = 0.42;   // underdamped heavy mass recoil

  let intensityEnv = raw["/vj/intensity"];
  let fogEnv = raw["/vj/fog"];
  let fogBase = raw["/vj/fog"];
  let camSpeedEnv = raw["/vj/cam_speed"];
  let heightEnv = raw["/vj/height"];
  let hueUnwrapped = raw["/vj/hue"];
  let prevHue = raw["/vj/hue"];

  // Recent shock impulses (for finite-speed spatial wave propagation)
  const impulses = [];
  let integratedDrift = (slice.window_start_s || 0) * 0.25;
  let relT = 0;

  const steps = Math.max(1, Math.round(endRel / DT));
  for (let i = 0; i < steps; i++) {
    relT = (i + 1) * DT;
    let peakShockStep = 0;
    let peakStrobeStep = 0;

    while (evIdx < events.length && events[evIdx][0] <= relT) {
      const [, addr, val] = events[evIdx++];
      raw[addr] = val;
      if (addr === "/vj/shock" && val > peakShockStep) peakShockStep = val;
      if (addr === "/vj/strobe" && val > peakStrobeStep) peakStrobeStep = val;
      if (addr === "/vj/hue") {
        let d = val - prevHue;
        if (d < -0.5) d += 1.0;
        if (d > 0.5) d -= 1.0;
        hueUnwrapped += d;
        prevHue = val;
      }
    }

    const rLevel = raw["/vj/level"];
    const rBass = raw["/vj/bass"];
    const rBeat = raw["/vj/beat"];
    const rShock = Math.max(peakShockStep, raw["/vj/shock"]);
    const rStrobe = Math.max(peakStrobeStep, raw["/vj/strobe"]);

    // Asymmetric attack/release followers
    levelFast = follow(levelFast, rLevel, DT, 0.025, 0.18);
    levelSlow = follow(levelSlow, rLevel, DT, 0.45, 1.35);
    bassFast = follow(bassFast, rBass, DT, 0.018, 0.16);
    bassSlow = follow(bassSlow, rBass, DT, 0.35, 1.15);
    beatEnv = follow(beatEnv, rBeat, DT, 0.01, 0.18);

    // Shock rising-edge / surge detector
    const isRisingShock = (rShock > 0.25 && prevRawShock <= 0.25) || (rShock > prevRawShock + 0.35);
    if (isRisingShock) {
      impulses.push({ t: relT, amp: rShock });
      if (impulses.length > 6) impulses.shift();
      springVel += rShock * 14.0;
    }
    prevRawShock = raw["/vj/shock"];

    // Shock envelopes: preserve 0..1.5 wire amplitude
    if (rShock > shockEnv) {
      shockEnv = follow(shockEnv, rShock, DT, 0.008, 0.55);
    } else {
      shockEnv *= Math.exp(-DT / 0.48);
    }
    if (rShock > shockPunch) {
      shockPunch = follow(shockPunch, rShock, DT, 0.005, 0.18);
    } else {
      shockPunch *= Math.exp(-DT / 0.18);
    }

    if (rStrobe > strobeEnv) {
      strobeEnv = rStrobe;
    } else {
      strobeEnv *= Math.exp(-DT / 0.16);
    }

    // Spring-mass update
    const springAcc = -2 * zeta * omega0 * springVel - omega0 * omega0 * springPos;
    springVel += springAcc * DT;
    springPos += springVel * DT;

    // Slew-limited macro controls
    intensityEnv = slew(intensityEnv, raw["/vj/intensity"], DT, 1.2);
    fogEnv = slew(fogEnv, raw["/vj/fog"], DT, 0.12);
    fogBase = follow(fogBase, fogEnv, DT, 3.0, 3.0);
    camSpeedEnv = slew(camSpeedEnv, raw["/vj/cam_speed"], DT, 0.8);
    heightEnv = slew(heightEnv, raw["/vj/height"], DT, 0.25);

    integratedDrift += DT * (0.22 + 0.78 * camSpeedEnv);
  }

  // Normalize slow macro controls around real show__drowning wire ranges
  const intensityDrive = remap(intensityEnv, 0.40, 0.58);
  const fogDrive = remap(fogEnv, 0.33, 0.45);
  const fogSlope = clamp01((fogEnv - fogBase) * 18.0 + 0.0);
  const camSpeedDrive = remap(camSpeedEnv, 0.23, 0.46);
  const heightDrive = remap(heightEnv, 0.24, 0.34);

  // Sustained musical pressure without immediate shock release (coiled energy)
  const sustainedMass = clamp01(0.55 * levelSlow + 0.45 * bassSlow);
  const impactEnergy = clamp01((shockEnv / 1.45) * 0.75 + strobeEnv * 0.65 + intensityDrive * 0.35);
  const coiledPressure = clamp01(sustainedMass * (1.0 - Math.min(1.0, shockEnv * 1.1)) * (0.65 + 0.85 * fogDrive + 0.6 * fogSlope));

  // Most recent shock wave kinematics
  const latestImp = impulses.length ? impulses[impulses.length - 1] : null;
  const shockAge = latestImp ? Math.max(0, relT - latestImp.t) : 99.0;
  const shockAmp = latestImp ? latestImp.amp : 0.0;

  // Multi-period incommensurate autonomous drift (never repeats within 20s)
  const absT = (slice.window_start_s || 0) + relT;
  const p = integratedDrift;
  const driftA = Math.sin(p * (Math.PI * 2) / 17.31);
  const driftB = Math.cos(p * (Math.PI * 2) / 29.73 + 0.7);
  const driftC = Math.sin(p * (Math.PI * 2) / 47.17 + 1.9);
  const driftD = Math.cos(absT * (Math.PI * 2) / 73.89 + 0.3);

  return {
    absT,
    relT,
    levelFast: clamp01(levelFast),
    levelSlow: clamp01(levelSlow),
    bassFast: clamp01(bassFast),
    bassSlow: clamp01(bassSlow),
    beatEnv: clamp01(beatEnv),
    shockEnv: Math.min(1.5, Math.max(0, shockEnv)),
    shockPunch: Math.min(1.5, Math.max(0, shockPunch)),
    shockSpring: Math.max(-1.0, Math.min(1.5, springPos)),
    shockAge,
    shockAmp,
    impulses: impulses.map((im) => ({ age: Math.max(0, relT - im.t), amp: im.amp })),
    strobeEnv: clamp01(strobeEnv),
    intensityEnv,
    intensityDrive,
    fogEnv,
    fogDrive,
    fogSlope,
    camSpeedEnv,
    camSpeedDrive,
    heightEnv,
    heightDrive,
    huePhase: ((hueUnwrapped % 1) + 1) % 1,
    sustainedMass,
    impactEnergy,
    coiledPressure,
    driftA,
    driftB,
    driftC,
    driftD,
    driftPhase: p,
  };
}

export async function loadCausalSignal(slicesUrl, stateName, tOffset = 0) {
  const res = await fetch(slicesUrl);
  if (!res.ok) throw new Error(`Failed to fetch ${slicesUrl}: ${res.status}`);
  const data = await res.json();
  const slice = data.slices[stateName];
  if (!slice) throw new Error(`Unknown OSC slice "${stateName}"`);
  const sig = stepCausalRig(slice, tOffset);
  return { sig, meta: { source: data.source, target_s: slice.target_s, window_s: slice.window_s, event_count: slice.event_count } };
}
