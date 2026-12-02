// Concept 2: Tectonic Wake
// Monumental ~48 m carved volcanic-basalt Colossus towering above a dark abyssal chasm,
// framed from a low-angle ruined Shrine cliff overlook where a tiny cloaked Wanderer
// locks the scale.
// Signature technique: Analytic faceted sculptural SDF raymarching in TSL (zero noise
// inside the march loop) with physically carved 3D tectonic fault-plane canyons that
// split open causally on /vj/shock, 10-step soft self-shadowing, GGX PBR basalt rock
// relief, and high-threshold HDR magma bloom confined strictly inside the silhouette.
import * as THREE from "three/webgpu";
import {
  Break,
  Fn,
  If,
  Loop,
  abs,
  clamp,
  cos,
  dot,
  exp,
  float,
  int,
  length,
  luminance,
  max,
  min,
  mix,
  mx_noise_float,
  normalize,
  pass,
  pow,
  sin,
  smoothstep,
  sqrt,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { runConcept } from "../shared/concept_host.js";

const clamp01 = (x) => Math.max(0, Math.min(1, x));

// Pure OSC-to-scene transfer calculation (zero state-name branching, smooth continuous curves).
function computeRigState(sig, aspect) {
  const mass = sig.sustainedMass;
  const bass = sig.bassSlow;
  const level = sig.levelSlow;
  const beat = sig.beatEnv;
  const coil = sig.coiledPressure;
  const shock = sig.shockEnv;
  const shockPunch = sig.shockPunch;
  const shockSpring = sig.shockSpring;
  const impact = sig.impactEnergy;
  const strobe = sig.strobeEnv;
  const fog = sig.fogDrive;
  const fogSlope = sig.fogSlope;
  const height = sig.heightDrive;

  // Low-angle monumental camera on the approach cliff looking steeply UP (~23 deg) at the 48 m Colossus
  const camYaw = 0.21 + sig.driftA * 0.04 + sig.driftB * 0.02 - coil * 0.035;
  const camDist = 44.0 - mass * 1.4 - impact * 1.1 + shockSpring * 0.7 - sig.driftC * 0.6;
  const camY = 5.4 + height * 0.85 - impact * 0.65 - shockSpring * 0.40;
  const camPos = new THREE.Vector3(
    Math.sin(camYaw) * camDist,
    camY,
    Math.cos(camYaw) * camDist
  );
  const camTarget = new THREE.Vector3(
    0.9 + sig.driftB * 0.25,
    24.4 + mass * 0.55 + impact * 0.45 - coil * 0.45,
    0.0
  );
  const camFwd = camTarget.clone().sub(camPos).normalize();
  const camRight = new THREE.Vector3().crossVectors(camFwd, new THREE.Vector3(0, 1, 0)).normalize();
  const camUp = new THREE.Vector3().crossVectors(camRight, camFwd).normalize();

  // Solemn posture: slight tilt at rest, lifting head slowly with sustained mass and shock recoil
  const headPitch = 0.05 - mass * 0.08 - impact * 0.08 + coil * 0.03;
  const headYaw = -0.24 + sig.driftA * 0.05 + impact * 0.05;

  // Causal key-light angle & dramatic chiaroscuro:
  // high crisp lunar key on idle/hero -> brooding low back/rim angle under coiled build pressure
  // so build shifts unmistakably from top-down stone lighting to internal volcanic pressure!
  const keyElev = 0.70 - coil * 0.56 + level * 0.12;
  const keyAzim = -0.84 + coil * 0.62 - impact * 0.10;
  const keyDir = new THREE.Vector3(keyAzim, keyElev, 0.36 - coil * 0.30).normalize();

  // Disciplined chiaroscuro key/rim balance (calm dark basalt on Planet add, crisp 3-value hierarchy!)
  const keyStrength = Math.max(
    0.34,
    1.56 + level * 1.05 + mass * 0.30 - coil * 1.15 + impact * 0.22
  );
  const rimStrength = Math.max(
    0.85,
    1.50 + level * 0.40 + beat * 0.20 + impact * 0.55 - coil * 0.52
  );

  // Rising vertical tectonic shockwave band sweeping upward across torso on /vj/shock
  const shockWaveY = sig.shockAge < 2.2 ? 12.5 + sig.shockAge * 76.0 : -40.0;
  const shockWaveStr =
    sig.shockAge < 2.2 ? Math.min(1.5, sig.shockAmp) * Math.exp(-sig.shockAge * 1.55) : 0.0;

  // Physically carved primary tectonic fault canyon width & lateral plate split
  const shockExcess = Math.max(0.0, shock - 0.55);
  const riftAperture =
    0.12 + bass * 0.14 + coil * 0.21 + shock * 0.18 + shockExcess * 0.30 + shockPunch * 0.12;
  const plateHeave = clamp01(shock * 0.42 + Math.max(0, shockSpring) * 0.48 + shockWaveStr * 0.32);
  // Secondary angled branch faults activate cleanly only at high sustained/shock energy
  const branchDrive = clamp01(shock * 0.65 + shockExcess * 1.15 + shockPunch * 0.45 - 0.28);
  const emissiveDrive =
    0.018 +
    bass * 0.52 +
    coil * 2.45 +
    shock * 0.65 +
    shockExcess * 4.1 +
    shockPunch * 1.35 +
    strobe * 1.8;

  // Atmospheric depth falloff strengthens with fogDrive / fogSlope / coiledPressure
  const mistDensity = clamp01(0.05 + fog * 0.45 + fogSlope * 0.35 + coil * 0.34 + impact * 0.10);

  // Rich volcanic crimson-garnet -> fiery vermilion -> tight incandescent ember-gold core
  const hueRad = (sig.huePhase - 0.5) * 0.14 * Math.PI * 2.0;
  const magmaDeep = new THREE.Vector3(
    0.95 + 0.05 * Math.cos(hueRad),
    0.028 + 0.012 * Math.sin(hueRad),
    0.014 + 0.008 * Math.cos(hueRad + 1.1)
  );
  const magmaMid = new THREE.Vector3(
    1.55,
    0.16 + 0.03 * Math.sin(hueRad + 0.4),
    0.020 + 0.008 * Math.cos(hueRad)
  );
  const magmaCore = new THREE.Vector3(
    1.85,
    0.62 + 0.05 * Math.sin(hueRad),
    0.11
  );

  // Tight high-threshold HDR bloom strictly on molten canyon cores (zero beige washout!)
  const bloomStrength = 0.08 + coil * 0.07 + impact * 0.15 + shockExcess * 0.06;

  return {
    aspect,
    fovTan: Math.tan(THREE.MathUtils.degToRad(45 * 0.5)),
    camPos,
    camFwd,
    camRight,
    camUp,
    headPitch,
    headYaw,
    keyDir,
    keyStrength,
    rimStrength,
    shockWaveY,
    shockWaveStr,
    riftAperture,
    plateHeave,
    branchDrive,
    emissiveDrive,
    mistDensity,
    magmaDeep,
    magmaMid,
    magmaCore,
    bloomStrength,
    mass,
    bass,
    level,
    coil,
    shock,
    impact,
  };
}

runConcept({
  name: "tectonic_wake",
  async build({ renderer, params, sig }) {
    const isValue = params.passMode === "value";
    const rig = computeRigState(sig, params.w / params.h);

    const scene = new THREE.Scene();
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

    const uAspect = uniform(rig.aspect);
    const uFovTan = uniform(rig.fovTan);
    const uResY = uniform(params.h);
    const uCamPos = uniform(rig.camPos);
    const uCamFwd = uniform(rig.camFwd);
    const uCamRight = uniform(rig.camRight);
    const uCamUp = uniform(rig.camUp);

    const uHeadPitch = uniform(rig.headPitch);
    const uHeadYaw = uniform(rig.headYaw);
    const uKeyDir = uniform(rig.keyDir);
    const uKeyStrength = uniform(rig.keyStrength);
    const uRimStrength = uniform(rig.rimStrength);

    const uShockWaveY = uniform(rig.shockWaveY);
    const uShockWaveStr = uniform(rig.shockWaveStr);
    const uRiftAperture = uniform(rig.riftAperture);
    const uPlateHeave = uniform(rig.plateHeave);
    const uBranchDrive = uniform(rig.branchDrive);
    const uEmissiveDrive = uniform(rig.emissiveDrive);
    const uMistDensity = uniform(rig.mistDensity);

    const uMass = uniform(rig.mass);
    const uBass = uniform(rig.bass);
    const uLevel = uniform(rig.level);
    const uCoil = uniform(rig.coil);
    const uShock = uniform(rig.shock);
    const uImpact = uniform(rig.impact);

    const uMagmaDeep = uniform(rig.magmaDeep);
    const uMagmaMid = uniform(rig.magmaMid);
    const uMagmaCore = uniform(rig.magmaCore);

    // WGSL-safe helpers (strictly lo < hi smoothsteps; sqr instead of pow(x, 2))
    const invSmooth = (lo, hi, x) => float(1.0).sub(smoothstep(lo, hi, x));
    const sqr = (x) => x.mul(x);

    // === Pure Analytic SDF Operators ===
    const smin = Fn(([a, b, k]) => {
      const h = clamp(float(0.5).add(float(0.5).mul(b.sub(a)).div(k)), 0.0, 1.0);
      return mix(b, a, h).sub(k.mul(h).mul(float(1.0).sub(h)));
    });

    const smax = Fn(([a, b, k]) => {
      const h = clamp(float(0.5).sub(float(0.5).mul(b.sub(a)).div(k)), 0.0, 1.0);
      return mix(b, a, h).add(k.mul(h).mul(float(1.0).sub(h)));
    });

    const sdRoundBox = Fn(([p, b, r]) => {
      const q = abs(p).sub(b);
      return length(max(q, vec3(0.0))).add(min(max(q.x, max(q.y, q.z)), float(0.0))).sub(r);
    });

    const sdEllipsoid = Fn(([p, r]) => {
      const k0 = length(p.div(r));
      const k1 = length(p.div(r.mul(r)));
      return k0.mul(k0.sub(1.0)).div(max(k1, float(1e-4)));
    });

    const sdCapsule = Fn(([p, a, b, r]) => {
      const pa = p.sub(a);
      const ba = b.sub(a);
      const h = clamp(dot(pa, ba).div(max(dot(ba, ba), float(1e-5))), 0.0, 1.0);
      return length(pa.sub(ba.mul(h))).sub(r);
    });

    const sdTaperedCapsule = Fn(([p, a, b, ra, rb]) => {
      const pa = p.sub(a);
      const ba = b.sub(a);
      const h = clamp(dot(pa, ba).div(max(dot(ba, ba), float(1e-5))), 0.0, 1.0);
      return length(pa.sub(ba.mul(h))).sub(mix(ra, rb, h));
    });

    const rotX = Fn(([p, ang]) => {
      const c = cos(ang);
      const s = sin(ang);
      return vec3(p.x, c.mul(p.y).sub(s.mul(p.z)), s.mul(p.y).add(c.mul(p.z)));
    });

    const rotY = Fn(([p, ang]) => {
      const c = cos(ang);
      const s = sin(ang);
      return vec3(c.mul(p.x).add(s.mul(p.z)), p.y, s.negate().mul(p.x).add(c.mul(p.z)));
    });

    const rotZ = Fn(([p, ang]) => {
      const c = cos(ang);
      const s = sin(ang);
      return vec3(c.mul(p.x).sub(s.mul(p.y)), s.mul(p.x).add(c.mul(p.y)), p.z);
    });

    // === Pure Analytic Angular Geological Fault Distance (ZERO 3D noise -> usable inside raymarch!) ===
    // Smooth-tipped triangular fold (C1-safe normals, zero wavy dent artifacts on canyon walls!)
    const triWave = (x) => sqrt(sqr(sin(x)).add(0.045)).mul(1.92).sub(0.96);

    const evalFaultGeo = Fn(([pc]) => {
      // Multi-scale crisp angular snapped-basalt fracture kinks (zero noise lookups!)
      const k1x = triWave(pc.y.mul(0.24).add(pc.z.mul(0.11)).add(0.4)).mul(1.30)
        .add(triWave(pc.y.mul(0.68).sub(pc.x.mul(0.19)).add(1.7)).mul(0.36))
        .add(triWave(pc.y.mul(1.45).add(pc.z.mul(0.45))).mul(0.10));
      const k1y = triWave(pc.x.mul(0.22).add(pc.z.mul(0.13)).add(1.1)).mul(1.10)
        .add(triWave(pc.x.mul(0.64).add(pc.y.mul(0.17)).add(2.4)).mul(0.30))
        .add(triWave(pc.x.mul(1.40).sub(pc.z.mul(0.38))).mul(0.09));

      const px = pc.x.add(k1x);
      const py = pc.y.add(k1y);

      // Fault A: Great Sternum Heart Chasm (main vertical-diagonal focal fault from y=12.5 to y=30.6)
      const distA = abs(px.mul(0.985).add(py.sub(22.5).mul(0.17)));
      const spanA = max(float(0.0), max(float(12.2).sub(pc.y), pc.y.sub(30.6)));
      const dA = sqrt(sqr(distA).add(sqr(spanA.mul(1.8))));

      // Fault B: Left Clavicle & Cathedral Shoulder Shear Fault
      const distB = abs(py.sub(26.2).mul(0.92).add(px.add(0.4).mul(0.39)));
      const spanB = max(float(0.0), max(pc.x.sub(0.3), float(-15.8).sub(pc.x)));
      const dB = sqrt(sqr(distB).add(sqr(spanB.mul(1.6))));

      // Fault C: Asymmetric Right Pectoral / Flank Shear Fault
      const distC = abs(py.sub(22.0).mul(0.91).add(px.sub(0.2).mul(0.42)));
      const spanC = max(float(0.0), max(float(-0.2).sub(pc.x), pc.x.sub(14.8)));
      const dC = sqrt(sqr(distC).add(sqr(spanC.mul(1.6))));

      const dPrimary = min(dA, min(dB, dC));

      // 3 crisp angular secondary shear branches off the primary junctions (active on hero/drop only!)
      const distS1 = abs(py.sub(24.5).mul(0.74).sub(px.sub(2.8).mul(0.67)));
      const spanS1 = max(float(0.0), max(float(1.2).sub(pc.x), pc.x.sub(9.8)));
      const dS1 = sqrt(sqr(distS1).add(sqr(spanS1.mul(1.9))));

      const distS2 = abs(py.sub(17.8).mul(0.76).add(px.add(0.6).mul(0.65)));
      const spanS2 = max(float(0.0), max(pc.x.add(0.2), float(-8.4).sub(pc.x)));
      const dS2 = sqrt(sqr(distS2).add(sqr(spanS2.mul(1.9))));

      const distS3 = abs(py.sub(28.5).mul(0.82).sub(px.add(4.8).mul(0.57)));
      const spanS3 = max(float(0.0), max(pc.x.add(2.5), float(-12.0).sub(pc.x)));
      const dS3 = sqrt(sqr(distS3).add(sqr(spanS3.mul(1.9))));

      const dBranch = min(dS1, min(dS2, dS3));
      return vec2(dPrimary, dBranch);
    });

    // === 1. Chiseled Monumental Carved-Basalt Colossus SDF (~48 m tall!) ===
    const mapColossus = Fn(([pWorld]) => {
      const pcRaw = pWorld.sub(vec3(2.2, 0.0, 0.0));
      const pc = rotY(pcRaw, float(0.18)).toVar();

      // Physical plate separation & shockwave heave on /vj/shock
      const dyWave = pc.y.sub(uShockWaveY);
      const waveMask = exp(sqr(dyWave).negate().mul(0.015)).mul(uShockWaveStr);
      const heaveMask = clamp(uPlateHeave.mul(0.65).add(waveMask.mul(0.85)), 0.0, 1.6);
      const chestZone = smoothstep(float(11.0), float(21.0), pc.y).mul(invSmooth(float(29.0), float(35.0), pc.y));
      const latSign = smoothstep(float(-1.2), float(1.2), pc.x).mul(2.0).sub(1.0);
      pc.x.subAssign(latSign.mul(heaveMask).mul(chestZone).mul(0.72));
      pc.z.subAssign(waveMask.mul(chestZone).mul(0.45));

      const ps = vec3(abs(pc.x), pc.y, pc.z);

      // A. ARCHITECTURAL CHISELED BASALT TORSO (smooth differentiable chest facets -> ZERO vertical seam!)
      const ribCore = sdEllipsoid(pc.sub(vec3(0.0, 21.6, -1.0)), vec3(11.4, 14.2, 7.2));
      const waistCore = sdTaperedCapsule(pc, vec3(0.0, 5.5, -0.8), vec3(0.0, 22.8, -0.2), float(6.6), float(9.4));
      const torsoRaw = smin(ribCore, waistCore, float(2.2));

      // Smoothly bevelled broad architectural front chest plane (sqrt(x^2 + 3.2) eliminates C1 seam at x=0!)
      const smoothAbsX = sqrt(sqr(pc.x).add(3.2));
      const frontChisel = pc.z.sub(6.8).add(smoothAbsX.mul(0.22)).sub(pc.y.sub(23.5).mul(0.08));
      const lowerBevel = pc.z.sub(5.9).add(float(21.5).sub(pc.y).mul(0.26)).add(smoothAbsX.mul(0.14));
      const torsoFaceted = smax(smax(torsoRaw, frontChisel, float(1.15)), lowerBevel, float(1.25));

      // Sweeping collar monolith beams & stepped cathedral-terrace basalt shoulder pauldrons
      const clavicle = sdTaperedCapsule(ps, vec3(1.2, 29.4, 3.8), vec3(12.2, 30.2, -0.4), float(1.35), float(1.85));
      const trapButtress = sdTaperedCapsule(ps, vec3(2.4, 35.0, -2.2), vec3(13.2, 29.6, -1.6), float(2.4), float(3.8));

      const shoulderMain = sdEllipsoid(
        rotZ(rotY(ps.sub(vec3(12.8, 27.6, -0.8)), float(-0.20)), float(-0.25)),
        vec3(5.0, 5.8, 5.2)
      );
      const shoulderTopCut = ps.y.sub(32.2).add(ps.x.sub(11.5).mul(0.26));
      const shoulderStep1 = sdRoundBox(
        rotZ(rotY(ps.sub(vec3(11.8, 30.8, -1.2)), float(-0.18)), float(-0.22)),
        vec3(4.2, 0.95, 3.4),
        float(0.32)
      );
      const shoulderStep2 = sdRoundBox(
        rotZ(rotY(ps.sub(vec3(9.4, 32.8, -2.4)), float(-0.15)), float(-0.28)),
        vec3(3.4, 0.85, 2.6),
        float(0.28)
      );
      const shoulderSculpt = smin(smax(shoulderMain, shoulderTopCut, float(0.65)), smin(shoulderStep1, shoulderStep2, float(0.45)), float(0.65));
      const dorsalMantle = sdTaperedCapsule(ps, vec3(4.8, 36.4, -4.8), vec3(14.6, 29.2, -3.0), float(2.3), float(2.8));

      // Heavy planted monumental basalt arms descending cleanly into abyssal chasm
      const armL = sdTaperedCapsule(pc, vec3(-13.8, 24.4, -0.6), vec3(-16.0, 7.5, 2.8), float(3.8), float(3.1));
      const armR = sdTaperedCapsule(pc, vec3(13.8, 24.4, -0.8), vec3(15.2, 7.5, 0.8), float(3.8), float(3.2));
      const armCutL = pc.x.negate().sub(17.8).add(pc.z.mul(0.15));
      const armCutR = pc.x.sub(17.2).add(pc.z.mul(0.15));
      const arms = min(smax(armL, armCutL, float(0.65)), smax(armR, armCutR, float(0.65)));

      const shoulders = smin(smin(clavicle, trapButtress, float(1.2)), smin(shoulderSculpt, dorsalMantle, float(1.1)), float(1.2));
      const upperBody = smin(smin(torsoFaceted, shoulders, float(1.25)), arms, float(1.4));

      // Monumental pillared neck
      const neckCore = sdTaperedCapsule(pc, vec3(0.0, 29.8, -0.8), vec3(0.0, 36.8, 0.1), float(3.35), float(2.6));
      const neckRib = sdCapsule(ps, vec3(1.0, 29.8, 2.6), vec3(2.2, 36.0, -0.4), float(0.75));
      const bodyNeck = smin(upperBody, smin(neckCore, neckRib, float(0.65)), float(1.35));

      // B. SOARING ANCIENT MONOLITH HEAD & TALL CARVED CATHEDRAL CROWN (y = 35.5..48.2 m!)
      const ph = rotX(rotY(pc.sub(vec3(0.0, 39.4, 0.75)), uHeadYaw), uHeadPitch);
      const phs = vec3(abs(ph.x), ph.y, ph.z);

      const cranium = sdEllipsoid(ph.sub(vec3(0.0, 1.4, -0.4)), vec3(2.95, 4.15, 3.65));
      const maskCore = sdRoundBox(
        rotX(ph.sub(vec3(0.0, -0.85, 1.05)), float(0.08)),
        vec3(1.95, 2.75, 2.05),
        float(0.65)
      );
      const smoothPhX = sqrt(sqr(ph.x).add(0.4));
      const jawTaper = smoothPhX.mul(0.88).add(ph.y.negate().mul(0.38)).sub(2.65);
      const maskTapered = smax(maskCore, jawTaper, float(0.45));
      const chinPlane = ph.y.negate().sub(3.45).add(ph.z.mul(0.20));
      const visage = smax(smin(cranium, maskTapered, float(0.85)), chinPlane, float(0.35));

      // Soaring architectural monolith crown crest + twin angled cathedral crown wings
      const crownCentral = sdRoundBox(
        rotX(ph.sub(vec3(0.0, 5.2, -0.45)), float(-0.12)),
        vec3(0.78, 3.6, 1.55),
        float(0.24)
      );
      const crownWings = sdRoundBox(
        rotZ(rotX(phs.sub(vec3(1.85, 4.4, -0.35)), float(-0.10)), float(-0.16)),
        vec3(0.42, 3.1, 1.35),
        float(0.18)
      );
      const crownTrimTop = ph.y.sub(8.2).add(smoothPhX.mul(0.35));
      const crownSculpt = smax(smin(crownCentral, crownWings, float(0.55)), crownTrimTop, float(0.25));

      const templeGuard = sdRoundBox(
        rotY(rotZ(phs.sub(vec3(2.55, 0.65, -0.15)), float(-0.10)), float(-0.22)),
        vec3(0.48, 2.85, 1.55),
        float(0.22)
      );

      // Sharp cantilevered architectural brow visor + sleek vertical carved stone nasal monolith
      const browCantilever = sdRoundBox(
        rotX(ph.sub(vec3(0.0, 1.35, 2.65)), float(-0.18)),
        vec3(2.45, 0.44, 1.25),
        float(0.18)
      );
      const noseMonolith = sdTaperedCapsule(ph, vec3(0.0, 1.15, 3.10), vec3(0.0, -1.25, 3.35), float(0.26), float(0.34));

      const headAssembled = smin(
        smin(smin(visage, crownSculpt, float(0.55)), templeGuard, float(0.48)),
        smin(browCantilever, noseMonolith, float(0.28)),
        float(0.35)
      );

      // Deep recessed horizontal visor shadow-cleft cleanly beneath the cantilevered brow
      const visorRecess = sdRoundBox(ph.sub(vec3(0.0, 0.42, 3.15)), vec3(2.25, 0.30, 1.15), float(0.12));
      const headFinal = smax(headAssembled, visorRecess.negate(), float(0.18));

      const sculpture = smin(bodyNeck, headFinal, float(1.05));

      // C. PHYSICALLY CARVE THE 3 PRIMARY TECTONIC FAULT CANYONS INTO THE 3D STONE!
      const fGeo = evalFaultGeo(pc);
      const dPrimary = fGeo.x;
      const headProtect = invSmooth(float(31.2), float(34.5), pc.y);
      const frontZone = smoothstep(float(-2.5), float(1.5), pc.z);
      const heartProx = exp(length(pc.sub(vec3(0.0, 22.8, 5.5))).mul(-0.08));
      const carveWidth = uRiftAperture
        .add(waveMask.mul(0.26))
        .mul(float(0.42).add(heartProx.mul(0.88)))
        .mul(headProtect)
        .mul(frontZone);
      const canyonCarve = invSmooth(carveWidth.mul(0.20), carveWidth.mul(1.18).add(0.14), dPrimary)
        .mul(float(0.28).add(uPlateHeave.mul(0.42)))
        .mul(headProtect)
        .mul(frontZone);

      return sculpture.add(canyonCarve);
    });

    // === 2. Foreground Rugged Basalt Shrine Cliff Promontory + Ruined Monolith + Cloaked Wanderer ===
    const mapShrineAndWanderer = Fn(([p]) => {
      const pLedge = rotY(p.sub(vec3(-9.5, 8.2, 14.3)), float(-0.24));
      // Clean stepped megalithic basalt overlook deck & layered cliff crags descending into left shadow
      const cliffTop = sdRoundBox(pLedge.sub(vec3(-0.7, 0.38, 0.0)), vec3(4.2, 0.50, 1.55), float(0.12));
      const cliffTier2 = sdRoundBox(pLedge.sub(vec3(-2.1, -0.55, -0.10)), vec3(4.4, 0.85, 1.75), float(0.22));
      const cliffTier3 = sdRoundBox(
        rotZ(pLedge.sub(vec3(-3.8, -1.95, -0.20)), float(0.24)),
        vec3(4.8, 1.55, 1.95),
        float(0.32)
      );
      const cliffOutcrop = sdRoundBox(
        rotZ(pLedge.sub(vec3(1.5, -0.45, 0.12)), float(-0.32)),
        vec3(1.75, 0.58, 1.22),
        float(0.14)
      );

      // 3 crisp human-scale ancient carved basalt Shrine steps
      const step1 = sdRoundBox(pLedge.sub(vec3(-1.5, 1.00, 0.0)), vec3(1.35, 0.15, 1.08), float(0.025));
      const step2 = sdRoundBox(pLedge.sub(vec3(-2.5, 1.28, 0.0)), vec3(1.05, 0.15, 0.96), float(0.025));
      const step3 = sdRoundBox(pLedge.sub(vec3(-3.4, 1.56, 0.0)), vec3(0.85, 0.15, 0.88), float(0.025));

      // Ruined ancient monolithic Shrine basalt obelisk pillars (sharp weathered masonry!)
      const obeliskA = sdRoundBox(
        rotZ(rotY(p.sub(vec3(-11.4, 11.4, 14.7)), float(-0.18)), float(0.04)),
        vec3(0.56, 2.75, 0.44),
        float(0.04)
      );
      const obeliskCut = p.y.sub(13.2).add(p.x.add(11.4).mul(0.62));
      const obeliskAFinal = smax(obeliskA, obeliskCut, float(0.04));

      const obeliskB = sdRoundBox(
        rotZ(rotY(p.sub(vec3(-12.9, 10.6, 15.1)), float(-0.14)), float(-0.03)),
        vec3(0.46, 1.85, 0.38),
        float(0.04)
      );
      const obeliskBCut = p.y.sub(11.9).sub(p.x.add(12.9).mul(0.48));
      const obeliskBFinal = smax(obeliskB, obeliskBCut, float(0.04));

      const cliffBody = smin(min(cliffTop, cliffOutcrop), smin(cliffTier2, cliffTier3, float(0.28)), float(0.24));
      const shrineD = min(
        smin(cliffBody, min(step1, min(step2, step3)), float(0.04)),
        min(obeliskAFinal, obeliskBFinal)
      );

      // The Wanderer: crisp 1.75 m cloaked pilgrim standing near cliff prow facing up-right at the Colossus
      const pw = p.sub(vec3(-6.40, 9.22, 13.72));
      const cloakCore = sdTaperedCapsule(pw, vec3(-0.04, 0.06, 0.0), vec3(0.0, 1.28, 0.0), float(0.32), float(0.17));
      const cloakSweep = sdTaperedCapsule(pw, vec3(-0.06, 0.50, 0.0), vec3(-0.36, 0.07, -0.05), float(0.18), float(0.11));
      const shouldersW = sdCapsule(pw, vec3(-0.21, 1.26, 0.03), vec3(0.21, 1.26, -0.03), float(0.10));
      const headW = length(pw.sub(vec3(0.02, 1.56, 0.0))).sub(0.145);
      const staff = sdCapsule(pw, vec3(0.28, 0.0, 0.10), vec3(0.37, 2.04, 0.15), float(0.028));
      const wandererD = min(
        smin(smin(cloakCore, cloakSweep, float(0.08)), smin(shouldersW, headW, float(0.05)), float(0.05)),
        staff
      );

      const dMin = min(shrineD, wandererD);
      const isWanderer = invSmooth(float(-0.01), float(0.01), wandererD.sub(shrineD));
      return vec2(dMin, mix(float(1.0), float(2.0), isWanderer));
    });

    // === 3. Primary Tectonic Rift Evaluation (100% aligned with physically carved 3D canyons!) ===
    const evalPrimaryRifts = Fn(([pWorld, pxWorld]) => {
      const pc = rotY(pWorld.sub(vec3(2.2, 0.0, 0.0)), float(0.18));
      const fGeo = evalFaultGeo(pc);
      const dPrimary = fGeo.x;
      const dBranch = fGeo.y;

      const headProtect = invSmooth(float(31.2), float(34.5), pc.y);
      const frontMask = smoothstep(float(-2.8), float(1.2), pc.z);
      const heartProx = exp(length(pc.sub(vec3(0.0, 22.8, 5.5))).mul(-0.082));
      const dyWave = pc.y.sub(uShockWaveY);
      const waveBand = exp(sqr(dyWave).negate().mul(0.015)).mul(uShockWaveStr);

      const edgeJag = float(0.76).add(abs(mx_noise_float(pc.mul(0.78).add(vec3(3.1, 1.4, 5.7)))).mul(0.45));
      const locWidth = uRiftAperture
        .add(waveBand.mul(0.32))
        .mul(float(0.45).add(heartProx.mul(0.92)))
        .mul(edgeJag)
        .mul(headProtect)
        .mul(float(0.20).add(frontMask.mul(0.80)));

      const aaW = max(pxWorld.mul(1.75), float(0.075));
      const riftMask = invSmooth(max(float(0.01), locWidth.sub(aaW)), locWidth.add(aaW), dPrimary);

      const bWidth = locWidth.mul(0.35).mul(uBranchDrive);
      const branchMask = invSmooth(max(float(0.01), bWidth.sub(aaW)), bWidth.add(aaW), dBranch)
        .mul(uBranchDrive)
        .mul(headProtect)
        .mul(frontMask)
        .mul(0.76);

      const combinedMask = max(riftMask, branchMask);
      // Tight incandescent spine strictly inside the deepest canyon throat (rich lava gradient!)
      const throatCore = invSmooth(float(0.0), max(locWidth.mul(0.64), aaW.mul(1.15)), dPrimary);
      const reach = clamp(
        heartProx.mul(1.05).add(uMass.mul(0.28)).add(uCoil.mul(0.52)).add(waveBand.mul(1.12)).add(uImpact.mul(0.46)),
        0.0,
        1.55
      );
      const coreHeat = max(pow(max(throatCore, float(0.0)), float(2.05)), branchMask.mul(0.58)).mul(reach).mul(headProtect);

      return vec4(min(dPrimary, dBranch.add(float(1.0).sub(uBranchDrive).mul(8.0))), combinedMask, coreHeat, waveBand.mul(pow(max(throatCore, float(0.0)), float(1.6))));
    });

    // === 4. Clean Calm Monolithic Basalt Normals (calm macro planes + crisp geological strata!) ===
    const calcColossusNormal = Fn(([p, pxWorld]) => {
      const e = max(float(0.04), pxWorld.mul(0.85));
      const k1 = vec3(1.0, -1.0, -1.0);
      const k2 = vec3(-1.0, -1.0, 1.0);
      const k3 = vec3(-1.0, 1.0, -1.0);
      const k4 = vec3(1.0, 1.0, 1.0);
      const baseN = normalize(
        k1.mul(mapColossus(p.add(k1.mul(e))))
          .add(k2.mul(mapColossus(p.add(k2.mul(e)))))
          .add(k3.mul(mapColossus(p.add(k3.mul(e)))))
          .add(k4.mul(mapColossus(p.add(k4.mul(e)))))
      );

      // Calm carved monolithic basalt relief: subtle horizontal geological strata + crisp micro-grain
      // (ZERO blotchy low-frequency cloud noise!)
      const pc = rotY(p.sub(vec3(2.2, 0.0, 0.0)), float(0.18));
      const faceQuiet = invSmooth(float(32.5), float(36.0), pc.y);
      const nLow = mx_noise_float(pc.mul(0.20).add(vec3(1.7, 0.4, 3.2)));
      const strataSlope = cos(pc.y.mul(1.65).add(nLow.mul(1.6))).mul(0.085).mul(faceQuiet);

      const gFine = vec3(
        mx_noise_float(pc.mul(2.1)),
        mx_noise_float(pc.mul(2.1).add(vec3(11.3, 4.1, 6.9))),
        mx_noise_float(pc.mul(2.1).add(vec3(3.7, 13.5, 2.2)))
      ).mul(0.032);

      const gLocal = vec3(gFine.x, gFine.y.add(strataSlope), gFine.z);
      const gWorld = rotY(gLocal, float(-0.18));
      const tangentGrad = gWorld.sub(baseN.mul(dot(gWorld, baseN)));
      return normalize(baseN.sub(tangentGrad.mul(0.55)));
    });

    const calcShrineNormal = Fn(([p]) => {
      const e = float(0.022);
      const k1 = vec3(1.0, -1.0, -1.0);
      const k2 = vec3(-1.0, -1.0, 1.0);
      const k3 = vec3(-1.0, 1.0, -1.0);
      const k4 = vec3(1.0, 1.0, 1.0);
      const g = k1.mul(mapShrineAndWanderer(p.add(k1.mul(e))).x)
        .add(k2.mul(mapShrineAndWanderer(p.add(k2.mul(e))).x))
        .add(k3.mul(mapShrineAndWanderer(p.add(k3.mul(e))).x))
        .add(k4.mul(mapShrineAndWanderer(p.add(k4.mul(e))).x));
      return normalize(g.add(vec3(0.0, 1e-5, 0.0)));
    });

    // Fast 3-tap analytic SDF ambient occlusion
    const calcAO = Fn(([p, n]) => {
      const d1 = mapColossus(p.add(n.mul(0.70)));
      const d2 = mapColossus(p.add(n.mul(2.0)));
      const d3 = mapColossus(p.add(n.mul(4.0)));
      const occ = max(float(0.0), float(0.70).sub(d1)).mul(0.52)
        .add(max(float(0.0), float(2.0).sub(d2)).mul(0.28))
        .add(max(float(0.0), float(4.0).sub(d3)).mul(0.14));
      return clamp(float(1.0).sub(occ.mul(0.72)), 0.06, 1.0);
    });

    // Fast 10-step soft analytic self-shadowing along key light
    const calcSoftShadow = Fn(([ro, rd]) => {
      const res = float(1.0).toVar();
      const t = float(0.65).toVar();
      Loop({ start: int(0), end: int(10), name: "sh", condition: "<" }, () => {
        const h = mapColossus(ro.add(rd.mul(t)));
        If(h.lessThan(0.04), () => {
          res.assign(0.04);
          Break();
        });
        res.assign(min(res, h.mul(4.2).div(t)));
        t.addAssign(clamp(h, 0.55, 3.6));
        If(t.greaterThan(22.0), () => {
          Break();
        });
      });
      return clamp(res, 0.04, 1.0);
    });

    // Proper GGX PBR Microfacet Specular (sculpted volcanic basalt sheen!)
    const ggxSpec = Fn(([n, v, l, rough]) => {
      const h = normalize(l.add(v));
      const ndh = max(dot(n, h), float(0.0));
      const ndl = max(dot(n, l), float(0.0));
      const ndv = max(dot(n, v), float(0.001));
      const vdh = max(dot(v, h), float(0.0));
      const a = rough.mul(rough);
      const a2 = a.mul(a);
      const denom = ndh.mul(ndh).mul(a2.sub(1.0)).add(1.0);
      const D = a2.div(max(denom.mul(denom).mul(3.14159), float(1e-4)));
      const k = rough.add(1.0).mul(rough.add(1.0)).div(8.0);
      const gv = ndv.div(ndv.mul(float(1.0).sub(k)).add(k));
      const gl = ndl.div(ndl.mul(float(1.0).sub(k)).add(k));
      const F = float(0.042).add(float(0.958).mul(pow(max(float(1.0).sub(vdh), float(0.0)), float(5.0))));
      return D.mul(gv).mul(gl).mul(F).div(max(float(4.0).mul(ndv).mul(ndl), float(0.01)));
    });

    // === Main Raymarch & Shading Kernel ===
    const RAYMARCH_STEPS = 54;
    const renderScene = Fn(() => {
      const uvCoord = uv();
      const pScreen = uvCoord.mul(2.0).sub(1.0);
      const px = pScreen.x.mul(uAspect).mul(uFovTan);
      const py = pScreen.y.mul(uFovTan);
      const rd = normalize(uCamFwd.add(uCamRight.mul(px)).add(uCamUp.mul(py)));
      const ro = uCamPos;

      const bestT = float(1e5).toVar();
      // hitKind: 0 = void, 1 = Colossus, 3 = Shrine stone, 4 = Wanderer
      const hitKind = float(0.0).toVar();

      // A. Tight bounding-sphere early-out for foreground Shrine + Wanderer
      const sCenter = vec3(-9.5, 9.6, 14.3);
      const sRad = float(7.2);
      const soc = ro.sub(sCenter);
      const sb = dot(soc, rd);
      const sc = dot(soc, soc).sub(sRad.mul(sRad));
      const sDisc = sb.mul(sb).sub(sc);

      If(sDisc.greaterThan(0.0), () => {
        const sSqrt = sqrt(sDisc);
        const tS = max(float(0.5), sb.negate().sub(sSqrt)).toVar();
        const tSMax = sb.negate().add(sSqrt);
        Loop({ start: int(0), end: int(32), name: "rms", condition: "<" }, () => {
          const p = ro.add(rd.mul(tS));
          const res = mapShrineAndWanderer(p);
          If(res.x.lessThan(0.015), () => {
            bestT.assign(tS);
            hitKind.assign(res.y.add(2.0));
            Break();
          });
          tS.addAssign(res.x.mul(0.88));
          If(tS.greaterThan(tSMax), () => {
            Break();
          });
        });
      });

      // B. Bounding-sphere early-out for Colossus (pure ink-black void exits in 0 steps!)
      const bCenter = vec3(2.2, 26.2, 0.2);
      const bRad = float(24.5);
      const oc = ro.sub(bCenter);
      const bDot = dot(oc, rd);
      const cDot = dot(oc, oc).sub(bRad.mul(bRad));
      const disc = bDot.mul(bDot).sub(cDot);

      If(disc.greaterThan(0.0).and(hitKind.lessThan(0.5)), () => {
        const sqrtD = sqrt(disc);
        const tMin = max(float(1.0), bDot.negate().sub(sqrtD));
        const tMax = min(bestT, bDot.negate().add(sqrtD));
        const t = tMin.toVar();

        Loop({ start: int(0), end: int(RAYMARCH_STEPS), name: "rm", condition: "<" }, () => {
          const p = ro.add(rd.mul(t));
          const d = mapColossus(p);
          const eps = max(float(0.022), t.mul(0.0008));
          If(d.lessThan(eps), () => {
            bestT.assign(t);
            hitKind.assign(1.0);
            Break();
          });
          // Smooth conservative step near carved canyon walls -> zero stair-stepping artifacts!
          const stepScale = mix(float(0.62), float(0.90), smoothstep(float(0.25), float(2.2), d));
          t.addAssign(d.mul(stepScale));
          If(t.greaterThan(tMax), () => {
            Break();
          });
        });
      });

      const finalCol = vec3(0.0).toVar();
      const surfaceMask = float(0.0).toVar();

      // Shared lighting vectors & strict neutral volcanic-obsidian palette (ultra-narrow OKLCH dispersion!)
      const v = rd.negate();
      const keyCol = vec3(0.90, 0.91, 0.93).mul(uKeyStrength);
      const rimDirR = normalize(vec3(0.86, 0.42, -0.32));
      const rimDirL = normalize(vec3(-0.86, 0.50, -0.28));
      const rimCol = vec3(0.84, 0.88, 0.93).mul(uRimStrength);
      const heartPos = vec3(2.2, 22.8, 5.5);

      // === Shade Carved Basalt Colossus (hitKind == 1) ===
      If(hitKind.greaterThan(0.5).and(hitKind.lessThan(2.5)), () => {
        const p = ro.add(rd.mul(bestT));
        const pc = rotY(p.sub(vec3(2.2, 0.0, 0.0)), float(0.18));
        const pxWorld = bestT.mul(uFovTan).mul(2.0).div(uResY);

        const n = calcColossusNormal(p, pxWorld);
        const ao = calcAO(p, n);
        const sh = calcSoftShadow(p.add(n.mul(0.24)), uKeyDir);

        // Calm, unified dark volcanic obsidian-basalt albedo (zero blotchy stains!)
        const fineGrain = mx_noise_float(pc.mul(2.2)).mul(0.5).add(0.5);
        const mesoTone = mx_noise_float(pc.mul(0.22).add(vec3(1.7, 0.4, 3.2))).mul(0.5).add(0.5);
        const albedo = mix(
          vec3(0.017, 0.019, 0.023),
          vec3(0.032, 0.034, 0.039),
          mesoTone.mul(0.45).add(fineGrain.mul(0.55))
        );
        const rough = clamp(float(0.52).add(fineGrain.mul(0.22)).sub(mesoTone.mul(0.06)), 0.44, 0.82);

        // 1. Key Light (crisp 3/4 Rembrandt key + real cast shadows + GGX microfacet specular)
        const ndl = max(dot(n, uKeyDir), float(0.0));
        const spec = ggxSpec(n, v, uKeyDir, rough);
        const diffuse = albedo.mul(keyCol).mul(ndl).mul(sh).mul(ao);
        const specular = keyCol.mul(spec).mul(ndl).mul(sh).mul(ao.mul(0.7).add(0.3)).mul(1.65);

        // 2. Razor Cold-Steel Grazing Fresnel Rim Light (tight silhouette carving, keeps head dark on Planet add!)
        const headMask = smoothstep(float(35.0), float(39.0), pc.y);
        const fresPow = mix(float(3.8), float(4.8), headMask);
        const fres = pow(max(float(1.0).sub(max(dot(n, v), float(0.0))), float(0.0)), fresPow);
        const rimWrapL = clamp(dot(n, rimDirL).mul(0.75).add(0.22), 0.0, 1.0);
        const rimWrapR = clamp(dot(n, rimDirR).mul(0.72).add(0.20), 0.0, 1.0);
        const rimTerm = rimCol.mul(fres).mul(rimWrapL.mul(1.12).add(rimWrapR.mul(0.75))).mul(ao.mul(0.65).add(0.35));

        // 3. Physically Carved Primary Tectonic Rifts
        const rInfo = evalPrimaryRifts(p, pxWorld);
        const dPrimary = rInfo.x;
        const riftMask = rInfo.y;
        const coreHeat = rInfo.z;
        const shockSurge = rInfo.w;

        // Directional crimson-ember bounce tightly onto carved canyon walls & under-chin/clavicles
        // (shifts light direction dramatically in build without creating a hazy flat-grey pedestal!)
        const toHeart = heartPos.sub(p);
        const distHeart = length(toHeart);
        const heartDir = toHeart.div(max(distHeart, float(0.1)));
        const riftBounceDir = clamp(dot(n, heartDir).mul(0.68).add(0.32), 0.0, 1.0);
        const underBounceDir = clamp(n.y.negate().mul(0.75).add(0.25), 0.0, 1.0);
        const bevelProx = exp(dPrimary.mul(-1.15)).mul(0.95).add(exp(distHeart.mul(-0.11)).mul(0.22));
        const riftBouncePower = float(0.01).add(uBass.mul(0.14)).add(uCoil.mul(0.62)).add(uImpact.mul(0.34));
        const warmBounce = uMagmaMid.mul(albedo.mul(6.8))
          .mul(max(riftBounceDir.mul(bevelProx), underBounceDir.mul(headMask).mul(0.38)))
          .mul(riftBouncePower)
          .mul(ao.mul(0.65).add(0.35));

        // Deep dark-charcoal neutral-graphite interior basalt floor kept cleanly above 0.088 sRGB (linear ~0.0085)
        // so the sculpture stays 100% hole-free under Magic luma key 0.04 and leaves zero flat [0.04,0.08) plateau!
        const upHem = n.y.mul(0.5).add(0.5);
        const ambFill = albedo.mul(vec3(0.49, 0.50, 0.52))
          .mul(float(0.88).add(upHem.mul(0.24)).add(headMask.mul(0.26)).add(uLevel.mul(0.14)))
          .mul(ao.mul(0.42).add(0.58));

        // Recessed Visor Cleft Ember (aligned to the upper recessed cavity ph.y ~ 0.56 visible at +35 deg upward gaze!)
        const phLit = rotX(rotY(pc.sub(vec3(0.0, 39.4, 0.75)), uHeadYaw), uHeadPitch);
        const visorSlit = exp(sqr(phLit.y.sub(0.56)).negate().mul(18.0))
          .mul(invSmooth(float(0.85), float(2.05), abs(phLit.x)))
          .mul(smoothstep(float(1.45), float(2.25), phLit.z))
          .mul(invSmooth(float(2.75), float(3.25), phLit.z));
        const visorEmber = mix(uMagmaMid, uMagmaCore, clamp(uImpact.mul(1.1), 0.0, 1.0))
          .mul(visorSlit)
          .mul(float(0.26).add(uCoil.mul(2.15)).add(uMass.mul(1.35)).add(uImpact.mul(3.4)));

        // Rich Volcanic Blackbody HDR Emission strictly inside the carved primary canyon throats
        const shockExcess = max(float(0.0), uShock.sub(0.55));
        const temp = clamp(coreHeat.mul(uEmissiveDrive).add(shockSurge.mul(shockExcess.mul(4.5))), 0.0, 6.2);
        const c1 = mix(vec3(0.0), uMagmaDeep.mul(1.85), smoothstep(float(0.03), float(0.42), temp));
        const c2 = mix(c1, uMagmaMid.mul(2.15), smoothstep(float(0.68), float(2.35), temp));
        const c3 = mix(c2, uMagmaCore.mul(4.0), smoothstep(float(3.25), float(5.4), temp));
        const riftEmissive = c3.mul(smoothstep(float(0.025), float(0.15), coreHeat)).add(visorEmber);

        const riftDarken = float(1.0).sub(riftMask.mul(0.88));
        const stoneCol = diffuse.add(specular).add(ambFill).add(warmBounce).mul(riftDarken).add(rimTerm);

        // Scale cue: aerial atmospheric depth attenuation across the 40-58 m vertical span
        const depthSpan = clamp(bestT.sub(28.0).div(32.0), 0.0, 1.0);
        const aerialFade = mix(float(1.0), float(0.76), depthSpan.mul(float(0.26).add(uMistDensity.mul(0.42))));

        // Crisp, clean abyssal chasm extinction well above the bottom frame border (tight 2.8 m falloff -> zero flat [0.04..0.08] band!)
        const abyssExtinct = pow(max(smoothstep(float(10.6), float(13.4), pc.y), float(0.0)), float(1.8));

        const colOut = stoneCol.mul(aerialFade).add(riftEmissive).mul(abyssExtinct);
        finalCol.assign(colOut);
        surfaceMask.assign(abyssExtinct);
      });

      // === Shade Foreground Stratified Basalt Shrine Cliff (3) & Cloaked Wanderer (4) ===
      If(hitKind.greaterThan(2.5), () => {
        const p = ro.add(rd.mul(bestT));
        const nBase = calcShrineNormal(p);
        const isWanderer = smoothstep(float(3.4), float(3.6), hitKind);

        // Crisp horizontal stratified basalt cliff rock + fine dry stone grit (ZERO blurry zebra worms!)
        const rockStrata = cos(p.y.mul(8.5).add(mx_noise_float(p.mul(0.85)).mul(1.2))).mul(0.12);
        const rockGrit = vec3(
          mx_noise_float(p.mul(5.5)),
          mx_noise_float(p.mul(5.5).add(vec3(7.1, 2.3, 5.9))).add(rockStrata),
          mx_noise_float(p.mul(5.5).add(vec3(3.4, 9.2, 1.7)))
        ).mul(0.065).mul(float(1.0).sub(isWanderer));
        const n = normalize(nBase.add(rockGrit));

        const heartDir = normalize(heartPos.sub(p));
        const fres = pow(max(float(1.0).sub(max(dot(n, v), float(0.0))), float(0.0)), float(3.0));

        const stoneGrain = mx_noise_float(p.mul(4.8)).mul(0.5).add(0.5);
        const baseAlb = mix(
          mix(vec3(0.012, 0.013, 0.016), vec3(0.024, 0.026, 0.030), stoneGrain),
          vec3(0.010, 0.011, 0.014),
          isWanderer
        );
        const ndl = max(dot(n, uKeyDir), float(0.0));
        const spec = ggxSpec(n, v, uKeyDir, mix(float(0.58), float(0.84), isWanderer));

        // Clean cold edge rim defining the Shrine steps, broken obelisks & Wanderer silhouette
        const topEdge = clamp(n.y.mul(0.85).add(0.15), 0.0, 1.0);
        const coolRim = rimCol.mul(fres.mul(0.62).add(topEdge.mul(0.18))).mul(mix(float(0.16), float(0.58), isWanderer));

        // Warm crimson-amber reflected edge light from the Colossus's glowing primary rifts onto the Wanderer
        const warmFace = clamp(dot(n, heartDir).mul(0.85).add(0.15), 0.0, 1.0);
        const riftLightPower = float(0.025).add(uBass.mul(0.22)).add(uCoil.mul(0.62)).add(uImpact.mul(0.92));
        const warmRim = uMagmaMid.mul(warmFace).mul(fres.mul(0.85).add(0.18)).mul(riftLightPower).mul(mix(float(0.20), float(0.85), isWanderer));

        const keyLit = baseAlb.mul(keyCol).mul(ndl).add(keyCol.mul(spec).mul(ndl).mul(0.45));
        const pLantern = p.sub(vec3(-6.10, 10.75, 13.84));
        const lanternGlow = uMagmaCore.mul(exp(dot(pLantern, pLantern).mul(-60.0))).mul(isWanderer).mul(0.65);

        // Steep clean plunge into pitch-black abyssal chasm well above bottom border
        const ledgeFade = pow(max(smoothstep(float(7.5), float(8.7), p.y), float(0.0)), float(2.0));
        const colFg = keyLit.add(coolRim).add(warmRim).add(lanternGlow).mul(ledgeFade);
        finalCol.assign(colFg);
        surfaceMask.assign(ledgeFade);
      });

      // Strict perimeter safety feather (WGSL-safe lo < hi smoothsteps; never clips midtones!)
      const borderClean = smoothstep(float(0.015), float(0.055), uvCoord.y)
        .mul(invSmooth(float(0.945), float(0.985), uvCoord.y));
      return vec4(finalCol.mul(borderClean), surfaceMask.mul(borderClean));
    });

    const quadMat = new THREE.MeshBasicNodeMaterial();
    quadMat.fragmentNode = renderScene();
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), quadMat);
    scene.add(quad);

    const renderPipeline = new THREE.RenderPipeline(renderer);
    const scenePass = pass(scene, camera);
    const sceneColor = scenePass.getTextureNode("output");

    if (isValue) {
      renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = 1.08;
      renderPipeline.outputNode = vec4(vec3(luminance(sceneColor.rgb)), 1.0);
    } else {
      renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = 1.08;
      // High-threshold restrained HDR bloom (>= 1.65) strictly confined to molten canyon throats!
      const bloomSrc = min(sceneColor, vec4(4.4, 4.4, 4.4, 1.0));
      const bloomPass = bloom(bloomSrc, rig.bloomStrength, 0.14, 1.65);
      const glowMask = clamp(
        sceneColor.a.mul(0.90).add(smoothstep(float(0.38), float(0.92), luminance(bloomPass.rgb))),
        0.0,
        1.0
      );
      const compRgb = sceneColor.rgb.add(bloomPass.rgb.mul(glowMask));
      renderPipeline.outputNode = vec4(compRgb, 1.0);
    }

    return {
      render() {
        renderPipeline.render();
      },
      telemetry() {
        return {
          activeInstanceCount: 1,
          shaderPasses: isValue ? 1 : 2,
          raymarchSteps: RAYMARCH_STEPS,
        };
      },
    };
  },
});
