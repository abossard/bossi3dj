// Pure OSC-to-rig transfer calculations for Gravity Lattice.
// Zero DOM, WebGPU, or state-name dependencies: all visual changes emerge smoothly
// from conditioned causal signals produced by shared/signal.js.

const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
const smoothstep = (e0, e1, x) => {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
};

// Narrow OKLCH cobalt-indigo accent (~264 deg OKLCH, far from aurora green/magenta and orange-white).
export function computeAccentCobalt(huePhase) {
  const shift = (huePhase - 0.5) * 0.14;
  const angle = shift * Math.PI * 2;
  return [
    0.11 + 0.025 * Math.sin(angle),
    0.31 + 0.035 * Math.cos(angle),
    1.36 - 0.045 * Math.sin(angle),
  ];
}

// Compute every physical, optical, and kinematic parameter from the causal signal snapshot.
export function computeRigState(sig) {
  const mass = clamp(sig.sustainedMass ?? 0, 0, 1);
  const level = clamp(sig.levelSlow ?? 0, 0, 1);
  const bass = clamp(sig.bassSlow ?? 0, 0, 1);
  const coil = clamp(sig.coiledPressure ?? 0, 0, 1);
  const impact = clamp(sig.impactEnergy ?? 0, 0, 1);
  const shockEnv = clamp(sig.shockEnv ?? 0, 0, 1.5);
  const strobe = clamp(sig.strobeEnv ?? 0, 0, 1);
  const intensity = clamp(sig.intensityDrive ?? 0, 0, 1);
  const height = clamp(sig.heightDrive ?? 0, 0, 1);
  const driftA = sig.driftA ?? 0;
  const driftB = sig.driftB ?? 0;
  const driftC = sig.driftC ?? 0;
  const driftPhase = sig.driftPhase ?? 0;

  // Heavy low-angle upward architectural camera with slow autonomous drift and damped shock recoil.
  const camPos = [
    driftA * 2.2 + driftB * 0.8,
    -70.0 + height * 7.0 - (sig.shockSpring ?? 0) * 1.4,
    52.0 - mass * 5.5 - driftC * 2.8,
  ];
  const camTarget = [
    driftB * 1.2,
    60.0 + coil * 4.5 + impact * 2.0,
    -52.0,
  ];

  // Single razor-thin horizontal cobalt datum plane shifts decisively in altitude and energy:
  // low & poised at quiet floor, ascending steeply under coiled pressure, commanding center on sustained peak.
  const planeY = -2.0 + level * 22.0 + coil * 42.0 + impact * 8.0 + driftA * 2.5;
  const planePower = 1.95 + level * 1.25 + coil * 1.45 + impact * 2.85 + strobe * 1.25;
  const planeCoreGain = 2.45 + level * 1.05 + coil * 1.25 + impact * 2.55 + intensity * 0.85;

  // Strongly side-raking monochrome architectural key light: carves blazing vertical canyon flutes
  // while keeping outer camera-facing flanks in deep obsidian shadow (eliminates flat grey fill leak).
  const keyX = -0.92 - coil * 0.03 + driftB * 0.02;
  const keyY = 0.28 - coil * 0.07 + level * 0.05;
  const keyZ = 0.22 + mass * 0.04 - coil * 0.06;
  const kLen = Math.hypot(keyX, keyY, keyZ);
  const keyDir = [keyX / kLen, keyY / kLen, keyZ / kLen];

  // Disciplined 4-stop chiaroscuro: distinct key/mid/shadow even at idle, radiant silver peak on hero/drop.
  const keyIntensity = 2.65 + level * 2.15 + mass * 1.35 + impact * 2.05 - coil * 0.55;
  const fillIntensity = 0.12 + level * 0.07 + mass * 0.05 + impact * 0.08;

  // Coiled seismic tectonic stepping: rigid cantilevered bay shifts under high coiled pressure (build).
  const tectonicShear = smoothstep(0.14, 0.88, coil) * 7.8 + bass * 0.65;
  const tectonicLift = smoothstep(0.18, 0.88, coil) * 2.4;

  // Two most recent causal shock impulses for finite-speed ballistic fracture waves.
  const impulses = sig.impulses || [];
  const imp0 = impulses.length ? impulses[impulses.length - 1] : { age: 99, amp: 0 };
  const imp1 = impulses.length > 1 ? impulses[impulses.length - 2] : { age: 99, amp: 0 };

  // Epicenter anchored near the mid-canyon datum plane so fractured monoliths cascade across mid-frame,
  // preserving an open lower chasm and true-black frame perimeter.
  const waveEpicenter = [0.0, planeY - 4.0, -34.0];

  // Restrained high-threshold HDR bloom: kisses only the razor datum line and hottest bevel glints.
  const bloomStrength = 0.19 + intensity * 0.08 + impact * 0.12 + strobe * 0.07;
  const bloomRadius = 0.18;
  const bloomThreshold = 1.34;

  return {
    camPos,
    camTarget,
    fov: 54,
    planeY,
    planePower,
    planeCoreGain,
    accentCobalt: computeAccentCobalt(sig.huePhase ?? 0),
    keyDir,
    keyIntensity,
    fillIntensity,
    tectonicShear,
    tectonicLift,
    waveEpicenter,
    imp0: { age: imp0.age, amp: imp0.amp },
    imp1: { age: imp1.age, amp: imp1.amp },
    mass,
    level,
    bass,
    coil,
    shockEnv,
    impact,
    strobe,
    driftPhase,
    bloomStrength,
    bloomRadius,
    bloomThreshold,
  };
}
