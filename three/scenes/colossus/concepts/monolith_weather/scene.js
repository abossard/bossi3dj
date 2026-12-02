// Concept 1: Monolith Weather
// Colossal bevelled brutalist storm-gate citadel half-swallowed by directional volumetric weather,
// backlit by one low hard key sun cutting crisp shadow-occluded shafts through swirling dust/mist.
// Optical mechanics: Greig Fraser (Dune), Roger Deakins (Blade Runner 2049), Tarkovsky (Stalker).
import * as THREE from "three/webgpu";
import {
  Fn,
  If,
  Loop,
  abs,
  clamp,
  cos,
  dot,
  exp,
  float,
  floor,
  fract,
  int,
  interleavedGradientNoise,
  luminance,
  max,
  min,
  mix,
  mx_noise_float,
  normalize,
  pass,
  perspectiveDepthToViewZ,
  positionWorld,
  normalWorld,
  pow,
  rtt,
  screenCoordinate,
  screenUV,
  sin,
  smoothstep,
  uniform,
  vec2,
  vec3,
  vec4,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { runConcept } from "../shared/concept_host.js";

const clamp01 = (x) => Math.max(0, Math.min(1, x));

// === PURE CAUSAL OSC TRANSFER LAYER (zero scene side effects, zero state-name branching) ===
export function computeWeatherRig(sig) {
  const mass = sig.sustainedMass;
  const coil = sig.coiledPressure;
  const impact = sig.impactEnergy;
  const fogD = sig.fogDrive;
  const fogS = sig.fogSlope;
  const heightD = sig.heightDrive;
  const camSpd = sig.camSpeedDrive;
  const shockSpr = sig.shockSpring;

  // Orthogonal physical weather regimes emerging continuously from real wire signals
  const stormVeil = clamp01(fogD * 0.56 + coil * 0.68 + fogS * 0.24 - impact * 0.52);
  const dryClarity = clamp01((1.0 - fogD) * 0.72 + mass * 0.58 - coil * 0.50);
  const impactBlend = clamp01(Math.max(0, impact - 0.38) / 0.62);
  const quietFactor = clamp01(1.0 - mass * 1.45 - coil * 0.95 - impact * 1.25);

  // Kinetic architectural aperture: closes tight under coiled pressure, slams wide open on shock impact
  const sluiceOpen = clamp01(0.08 + mass * 0.42 + impactBlend * 0.88 + shockSpr * 0.14 - coil * 0.30);
  const sluiceGapHalf = 1.1 + sluiceOpen * 9.2; // inner half-gap: 1.5m (build) .. 10.3m (drop)
  // Grounded monolith pistons sliding vertically out of the flanking bastions (never float!)
  const counterweightLift = coil * 15.0 + mass * 2.5 - impactBlend * 8.5 - shockSpr * 2.0;

  // Continuous sun/weather azimuth & elevation sweep:
  // Quiet floor (idle) -> low far-left grazing rim (-0.98 rad)
  // High coiled storm (build) -> swings behind right-rear shoulder (+0.74 rad -> bold right-to-left diagonal storm shafts!)
  // Dry sustained mass (hero) -> crisp left-rear 3/4 diagonal (-0.74 rad -> translucent left-to-right sunbeams across dark chasm!)
  // Peak impact (drop) -> snaps dead-center behind wide-open breached chasm (-0.02 rad -> blazing multi-beam cathedral fan!)
  const calmToStormAz = -1.00 + coil * 1.78 + dryClarity * 0.26 + sig.driftA * 0.05;
  const sunAz = calmToStormAz * (1.0 - impactBlend * 0.96) + (-0.02 + sig.driftB * 0.02) * (impactBlend * 0.96);
  const sunEl = 0.12 + coil * 0.35 + dryClarity * 0.22 + impactBlend * 0.11;

  const sunDir = [
    Math.sin(sunAz) * Math.cos(sunEl),
    Math.sin(sunEl),
    -Math.cos(sunAz) * Math.cos(sunEl),
  ];

  // Monumental low-angle camera vantage:
  // idle: solemn left-offset profile; build: low left approach looking up-right into surging storm sea;
  // hero: majestic 3/4 right-of-axis architectural vista (+28m) exposing deep 3D reliefs & causeway diagonal;
  // drop: dramatic ultra-low dead-center push-in right down the breached canyon axis!
  const camXBase = -14.0 - coil * 13.0 + dryClarity * 48.0 + sig.driftA * 2.4;
  const camXFinal = camXBase * (1.0 - impactBlend * 0.94) + (sig.driftB * 1.2) * (impactBlend * 0.94);
  const camY = 4.2 + heightD * 5.2 - impactBlend * 1.6 - Math.max(0, shockSpr) * 0.35;
  const camZ = 122.0 - mass * 4.0 - coil * 6.0 - impactBlend * 20.0 - camSpd * 3.5 - sig.driftC * 1.8;
  const lookX = -2.0 + dryClarity * 2.5 - coil * 4.0 + sig.driftB * 0.6;
  const lookY = 63.0 + coil * 2.0 + impactBlend * 4.5 - dryClarity * 1.0;
  const fov = 40.0 + impactBlend * 4.8 + coil * 1.2;

  // High-contrast 3-value sculptural lighting (opposite key sides across regimes for strong state identity):
  // - idle: crisp 66-deg left grazing key (-1.14 rad) carves West flutes & bevels cleanly (vSpan > 0.30) while East plunges to obsidian!
  // - build: strong RIGHT-side storm key (+1.38 rad) illuminates East spire + rising storm sea, West flank drops to backlit silhouette!
  // - hero: bold LEFT-FRONT 3/4 Dune sculptural sunlight (-0.82 rad) carves full 3D facade with razor diagonal shadows!
  // - drop: minimal frontal rake so outer monolith wings frame the blazing triple-rib cathedral breach in high-contrast silhouette!
  const keyStrength = 2.2 + dryClarity * 2.5 + coil * 1.9 + impactBlend * 3.2 + sig.strobeEnv * 0.9;
  const rakeAz = (-1.14 * quietFactor) + (1.38 * coil) + (-0.82 * dryClarity) + (0.06 * impactBlend);
  const rakeStrength = 5.8 * quietFactor + 4.4 * coil + 5.6 * dryClarity + 0.22 * impactBlend + 0.18;
  const rimStrength = 0.03 + quietFactor * 0.025 + coil * 0.04 + impactBlend * 0.11;
  const cleftIntensity = (55 + dryClarity * 115 + coil * 250 + impactBlend * 1750) * (1.0 + sig.beatEnv * 0.12);

  // Bounded forward-only volumetric weather (zero behind-citadel sky halo!):
  // build: dense surging 66m storm-mist sea half-swallowing the lower citadel with crisp right-to-left diagonal storm bands!
  // hero: dry crystal-clear air (14m whisper) + crisp translucent diagonal shafts slicing across shadowed chasm!
  // drop: structured multi-beam cathedral fan around inner chasm monolith ribs + violent radial basal dust shockwave!
  // idle: whisper-quiet low mist sliver!
  const fogHeight = 9.0 + stormVeil * 60.0 + impactBlend * 16.0;
  const fogDensity = 0.0020 + stormVeil * 0.0300 + impactBlend * 0.0110 + dryClarity * 0.0026;
  const shaftPower = 0.78 + coil * 4.2 + dryClarity * 1.55 + impactBlend * 1.85 + sig.strobeEnv * 0.50;
  const stormFrontScatter = coil * 13.5; // sweeping organic wind-sheared Dune storm cloud decks swallowing lower citadel in build!
  const ambientMist = 0.001 + stormVeil * 0.012;
  const solarSlitCore = 0.18 + coil * 0.25 + dryClarity * 0.16 + impactBlend * 0.65 + sig.strobeEnv * 0.28;
  const shockRingR = sig.shockAge < 2.2 ? sig.shockAge * 92.0 : -40.0;
  const shockRingAmp = sig.shockAge < 2.2 ? sig.shockAmp * Math.exp(-sig.shockAge * 1.45) : 0.0;

  // Narrow desaturated sandstone-ochre dust palette (OKLCH h ~ 68..78 deg)
  const hueShift = (sig.huePhase - 0.5) * 0.16;
  const dustRgb = [
    0.97 + 0.025 * Math.cos(hueShift * Math.PI * 2),
    0.77 + 0.03 * Math.sin(hueShift * Math.PI * 2 + 0.4) - 0.03 * impactBlend,
    0.49 - 0.03 * Math.cos(hueShift * Math.PI * 2) - 0.04 * impactBlend,
  ];

  // Tight restrained optical HDR bloom (small radius 0.14 prevents bloom halo skirt over Planet!)
  const bloomStrength = 0.06 + coil * 0.04 + dryClarity * 0.04 + impactBlend * 0.10;
  const bloomThreshold = 1.32;

  return {
    stormVeil,
    dryClarity,
    quietFactor,
    impactBlend,
    sluiceOpen,
    sluiceGapHalf,
    counterweightLift,
    sunAz,
    sunEl,
    sunDir,
    camX: camXFinal,
    camY,
    camZ,
    lookX,
    lookY,
    fov,
    keyStrength,
    rakeAz,
    rakeStrength,
    rimStrength,
    cleftIntensity,
    fogHeight,
    fogDensity,
    shaftPower,
    stormFrontScatter,
    ambientMist,
    solarSlitCore,
    shockRingR,
    shockRingAmp,
    dustRgb,
    bloomStrength,
    bloomThreshold,
    windOffset: [sig.driftPhase * 2.6 + coil * 11.0, sig.driftB * 1.6, -sig.driftPhase * 1.6],
  };
}

// === PROCEDURAL CHAMFERED / BEVELLED BRUTALIST GEOMETRY ===
// Watertight 4-ring octagonal loft: real 45-degree bevels on all 12 edges (60 tris per block)
// so grazing key and rim light catch razor-sharp specular highlights on every architectural ridge.
function addBeveledPrism(verts, norms, idx, cx, y0, y1, cz, bx, bz, tx, tz, bevel = 0.45) {
  const h = Math.max(0.05, y1 - y0);
  const hx0 = bx * 0.5;
  const hz0 = bz * 0.5;
  const hx1 = tx * 0.5;
  const hz1 = tz * 0.5;
  const b = Math.min(bevel, h * 0.22, hx0 * 0.28, hz0 * 0.28, hx1 * 0.28, hz1 * 0.28);

  const makeRing = (y, hx, hz, corner) => {
    const c = Math.max(0.005, Math.min(corner, hx * 0.48, hz * 0.48));
    return [
      [cx + hx - c, y, cz + hz],
      [cx + hx, y, cz + hz - c],
      [cx + hx, y, cz - hz + c],
      [cx + hx - c, y, cz - hz],
      [cx - hx + c, y, cz - hz],
      [cx - hx, y, cz - hz + c],
      [cx - hx, y, cz + hz - c],
      [cx - hx + c, y, cz + hz],
    ];
  };

  // Interpolate taper at y0 + b and y1 - b
  const fLow = b / h;
  const fHigh = 1.0 - fLow;
  const hxL = hx0 + (hx1 - hx0) * fLow;
  const hzL = hz0 + (hz1 - hz0) * fLow;
  const hxU = hx0 + (hx1 - hx0) * fHigh;
  const hzU = hz0 + (hz1 - hz0) * fHigh;

  const rings = [
    makeRing(y0, Math.max(0.02, hx0 - b), Math.max(0.02, hz0 - b), b * 0.72),
    makeRing(y0 + b, hxL, hzL, b),
    makeRing(y1 - b, hxU, hzU, b),
    makeRing(y1, Math.max(0.02, hx1 - b), Math.max(0.02, hz1 - b), b * 0.72),
  ];

  const emitQuad = (p0, p1, p2, p3) => {
    const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
    const vx = p3[0] - p0[0], vy = p3[1] - p0[1], vz = p3[2] - p0[2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz);
    if (len < 1e-7) return;
    nx /= len; ny /= len; nz /= len;
    const base = verts.length / 3;
    for (const p of [p0, p1, p2, p3]) {
      verts.push(p[0], p[1], p[2]);
      norms.push(nx, ny, nz);
    }
    idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  };

  // Side bands: ring r -> ring r+1 (order: p0=low[k], p1=low[k+1], p2=high[k+1], p3=high[k])
  for (let r = 0; r < 3; r++) {
    const lo = rings[r];
    const hi = rings[r + 1];
    for (let k = 0; k < 8; k++) {
      const kn = (k + 1) & 7;
      emitQuad(lo[k], lo[kn], hi[kn], hi[k]);
    }
  }

  // Top cap (+Y)
  const topBase = verts.length / 3;
  for (const p of rings[3]) {
    verts.push(p[0], p[1], p[2]);
    norms.push(0, 1, 0);
  }
  for (let k = 1; k < 7; k++) idx.push(topBase, topBase + k, topBase + k + 1);

  // Bottom cap (-Y)
  const botBase = verts.length / 3;
  for (const p of rings[0]) {
    verts.push(p[0], p[1], p[2]);
    norms.push(0, -1, 0);
  }
  for (let k = 1; k < 7; k++) idx.push(botBase, botBase + k + 1, botBase + k);
}

function finalizeGeometry(verts, norms, idx) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(norms, 3));
  geo.setIndex(idx);
  geo.computeBoundingSphere();
  return geo;
}

function buildCitadelStaticGeometry() {
  const verts = [];
  const norms = [];
  const idx = [];
  const bp = (cx, y0, y1, cz, bx, bz, tx, tz, bev = 0.55) =>
    addBeveledPrism(verts, norms, idx, cx, y0, y1, cz, bx, bz, tx, tz, bev);
  const bx = (cx, y0, y1, cz, sx, sz, bev = 0.35) => bp(cx, y0, y1, cz, sx, sz, sx, sz, bev);

  // === 1. WEST CITADEL MASS (108m asymmetrical battered ziggurat) ===
  bp(-26.5, 0.0, 52.0, -110.0, 38.0, 32.0, 30.0, 26.0, 0.85);
  bp(-24.5, 50.0, 84.0, -110.5, 27.5, 24.5, 21.0, 19.5, 0.72);
  bp(-22.5, 82.0, 104.0, -111.0, 18.0, 17.5, 13.5, 13.5, 0.58);
  bp(-21.5, 102.5, 110.0, -111.2, 10.8, 11.2, 7.6, 8.6, 0.42);

  // West front vertical architectural flutes / structural pilasters (carve deep raking shadow bands!)
  for (let i = 0; i < 5; i++) {
    const px = -38.5 + i * 6.2;
    const hTop = 48.0 + (i >= 1 && i <= 3 ? 30.0 : 0.0);
    bp(px, 2.0, hTop, -94.0 - i * 0.25, 2.6, 5.2, 1.8, 3.6, 0.28);
  }
  // West cantilevered gallery reveals & horizontal cornice ledges
  bp(-25.8, 25.0, 28.2, -93.2, 34.0, 7.4, 32.8, 6.2, 0.35);
  bp(-24.2, 50.0, 53.6, -95.2, 28.5, 7.2, 27.2, 6.0, 0.35);
  bp(-22.8, 76.0, 79.4, -98.5, 21.5, 6.6, 20.4, 5.4, 0.32);
  // Sculpted west monolithic prow bay grounded solidly onto the y=26m deck via twin structural piers
  bp(-24.0, 27.5, 50.5, -92.5, 14.5, 8.2, 12.0, 6.2, 0.42);
  bp(-28.6, 2.0, 28.0, -92.8, 3.6, 7.6, 3.0, 6.4, 0.28);
  bp(-19.4, 2.0, 28.0, -92.8, 3.6, 7.6, 3.0, 6.4, 0.28);
  bp(-23.8, 53.2, 76.2, -96.2, 11.8, 6.8, 9.6, 5.4, 0.36);

  // === 2. EAST SOVEREIGN MONOLITH SPIRE (134m towering asymmetrical crown) ===
  bp(22.0, 0.0, 62.0, -111.5, 35.0, 31.0, 26.0, 24.5, 0.85);
  bp(20.0, 60.0, 102.0, -112.0, 23.8, 22.5, 16.5, 16.8, 0.70);
  bp(18.2, 100.0, 125.0, -112.5, 14.2, 14.8, 9.6, 10.6, 0.52);
  bp(17.4, 123.5, 134.5, -112.5, 7.8, 8.6, 4.6, 5.8, 0.36);

  // East vertical structural fins & recessed canyon ribs
  for (let i = 0; i < 4; i++) {
    const px = 11.8 + i * 6.4;
    const hTop = 94.0 - Math.abs(i - 1.5) * 14.0;
    bp(px, 2.0, hTop, -96.2 - i * 0.3, 2.7, 5.4, 1.7, 3.6, 0.28);
  }
  // East stepped exterior shoulder buttress
  bp(34.5, 0.0, 68.0, -108.0, 10.5, 19.0, 5.8, 12.5, 0.48);
  // East horizontal cornice shadow bands
  bp(21.2, 28.0, 31.4, -95.2, 31.0, 7.0, 29.8, 5.8, 0.35);
  bp(19.8, 58.0, 61.6, -97.8, 24.8, 6.8, 23.6, 5.6, 0.34);
  bp(18.6, 90.0, 93.2, -101.2, 18.2, 6.0, 17.0, 5.0, 0.30);

  // === 3. PERFORATED MONUMENTAL SKY-BRIDGE (3 vertical embrasures slice parallel god-rays!) ===
  // Lower massive lintel beam spanning the central chasm
  bp(-2.0, 72.0, 78.0, -110.5, 34.0, 22.0, 35.5, 23.0, 0.52);
  // Upper cantilevered crown deck
  bp(-2.0, 86.5, 92.0, -110.5, 36.0, 23.0, 37.8, 24.5, 0.52);
  // 4 monumental vertical bridge piers creating 3 open vertical light-slit embrasures
  for (const px of [-11.5, -5.2, 1.2, 7.5]) {
    bp(px, 77.2, 87.2, -110.5, 2.8, 19.5, 2.6, 19.5, 0.28);
  }
  // Recessed deep inner-chasm cathedral spine ribs & high transverse cross-lintel (revealed when sluices slam open!
  // Splits the open breach light into dramatic parallel shafts & monumental depth instead of a flat white box!)
  bp(-5.4, 13.0, 72.5, -116.5, 2.1, 5.5, 1.7, 4.8, 0.22);
  bp(1.4, 13.0, 72.5, -116.5, 2.1, 5.5, 1.7, 4.8, 0.22);
  bp(-2.0, 46.5, 50.5, -116.0, 20.0, 6.2, 20.0, 6.2, 0.26);
  // Recessed inner canyon structural steps along west & east chasm walls
  for (let y = 18.0; y <= 66.0; y += 12.0) {
    bx(-10.5, y, y + 2.6, -109.5, 3.4, 22.5, 0.24);
    bx(6.8, y + 3.0, y + 5.6, -110.5, 3.4, 22.5, 0.24);
  }

  // === 4. LOWER CYCLOPEAN THRESHOLD DAM & STEPPED SANCTUARY PLINTHS ===
  bp(-2.0, 0.0, 13.0, -110.0, 38.0, 26.0, 31.0, 21.0, 0.55);
  // Tiered monumental sanctuary stairs descending from threshold toward the causeway
  bp(-2.0, 0.0, 7.6, -95.0, 32.0, 14.0, 27.0, 11.0, 0.38);
  bp(-2.0, 0.0, 4.4, -85.5, 24.0, 10.5, 20.5, 8.5, 0.30);
  bp(-2.0, 0.0, 2.1, -78.5, 17.5, 8.0, 15.0, 6.5, 0.22);

  // Broad flanking brutalist retaining bastions (taper cleanly into dark flanks, no stray background pokers)
  bp(-52.0, 0.0, 42.0, -117.0, 26.0, 24.0, 17.5, 16.5, 0.72);
  bp(-59.5, 0.0, 22.0, -122.0, 16.0, 18.0, 10.5, 13.0, 0.55);
  bp(48.5, 0.0, 50.0, -118.5, 27.0, 25.0, 17.5, 17.5, 0.72);
  bp(57.0, 0.0, 26.0, -123.5, 16.5, 18.5, 10.5, 13.5, 0.55);

  // Sculpted lower base apron plinths
  bp(-26.0, 0.0, 10.5, -88.0, 38.0, 20.0, 31.0, 16.0, 0.52);
  bp(22.5, 0.0, 11.5, -90.0, 34.0, 19.0, 27.5, 15.0, 0.52);

  // === 5. FOREGROUND PROCESSIONAL CAUSEWAY & SLENDER HUMAN-SCALE SENTINEL OBELISKS ===
  // Narrow raised dark basalt causeway ending cleanly at z=+34 so approach reads strongly while bottom fades to Y=0
  bp(-2.0, 0.0, 1.45, -24.0, 11.4, 108.0, 9.8, 106.0, 0.22);
  // Crisp low parapet curbs
  bx(-6.6, 1.25, 2.05, -26.0, 0.85, 100.0, 0.14);
  bx(2.6, 1.25, 2.05, -26.0, 0.85, 100.0, 0.14);
  // Pair of mid-causeway monumental threshold pylons (14m tall -> intermediate scale bridge between 4m obelisks and 134m spire!)
  bp(-13.5, 0.0, 14.5, -56.0, 3.6, 4.2, 2.1, 2.6, 0.28);
  bp(9.5, 0.0, 14.5, -56.0, 3.6, 4.2, 2.1, 2.6, 0.28);
  // Receding pairs of tall, ultra-slender 4.4m sentinel obelisks (1:30 scale cue against 134m spire!)
  for (let z = 22.0; z >= -72.0; z -= 13.5) {
    const sh = 4.2 + (-z + 22.0) * 0.012;
    bp(-9.4, 0.0, sh, z, 0.85, 0.85, 0.40, 0.40, 0.10);
    bp(-9.4, 0.0, 0.78, z, 1.55, 1.55, 1.22, 1.22, 0.12);
    bp(5.4, 0.0, sh, z, 0.85, 0.85, 0.40, 0.40, 0.10);
    bp(5.4, 0.0, 0.78, z, 1.55, 1.55, 1.22, 1.22, 0.12);
    // Subtle transverse causeway stone expansion ribs
    bx(-2.0, 1.40, 1.62, z, 8.8, 0.45, 0.06);
  }

  return finalizeGeometry(verts, norms, idx);
}

// Kinetic central chasm sluice monolith (one half; mirrored/positioned dynamically by rig.sluiceGapHalf)
function buildSluiceBaffleGeometry() {
  const verts = [];
  const norms = [];
  const idx = [];
  addBeveledPrism(verts, norms, idx, 0, 13.0, 72.5, 0, 9.6, 14.5, 8.8, 13.5, 0.42);
  // Vertical architectural structural ribs carved into the sluice face
  for (const rx of [-2.8, 0.0, 2.8]) {
    addBeveledPrism(verts, norms, idx, rx, 14.5, 70.5, 7.1, 1.3, 1.6, 1.1, 1.3, 0.18);
  }
  // Mid-height horizontal locking collar
  addBeveledPrism(verts, norms, idx, 0, 41.0, 45.2, 0.6, 10.4, 15.8, 10.2, 15.6, 0.28);
  return finalizeGeometry(verts, norms, idx);
}

// Grounded monolithic flanking piston-tower sliding vertically inside the bastion socket
// Bottom sits at -24m local -> always >= +4m above ground in drop and >= 13m embedded inside the bastion in build!
function buildCounterweightGeometry() {
  const verts = [];
  const norms = [];
  const idx = [];
  addBeveledPrism(verts, norms, idx, 0, -24.0, 28.0, 0, 10.6, 14.0, 7.4, 10.4, 0.48);
  addBeveledPrism(verts, norms, idx, 0, 27.0, 32.5, 0.3, 8.0, 11.0, 5.8, 8.6, 0.32);
  return finalizeGeometry(verts, norms, idx);
}

runConcept({
  name: "monolith_weather",
  async build({ renderer, params, sig }) {
    const isValue = params.passMode === "value";
    const rig = computeWeatherRig(sig);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x000000);

    const camera = new THREE.PerspectiveCamera(rig.fov, params.w / params.h, 1.0, 420);
    camera.position.set(rig.camX, rig.camY, rig.camZ);
    camera.lookAt(rig.lookX, rig.lookY, -110.0);
    camera.updateMatrixWorld(true);

    const sunDir = new THREE.Vector3(...rig.sunDir).normalize();
    const dustColor = new THREE.Color(...rig.dustRgb);

    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;

    // 1. Primary low backlit sun cutting dramatic shadow shafts & hot bevel rims
    const keyLight = new THREE.DirectionalLight(dustColor.clone(), rig.keyStrength);
    keyLight.position.copy(sunDir).multiplyScalar(220).add(new THREE.Vector3(-2, 0, -110));
    keyLight.target.position.set(-2, 42, -110);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.near = 35;
    keyLight.shadow.camera.far = 380;
    keyLight.shadow.camera.left = -92;
    keyLight.shadow.camera.right = 92;
    keyLight.shadow.camera.top = 155;
    keyLight.shadow.camera.bottom = -10;
    keyLight.shadow.bias = -0.0024;
    keyLight.shadow.normalBias = 0.20;
    scene.add(keyLight, keyLight.target);

    // 2. Sculptural raking directional light (swings smoothly: crisp left grazing in idle, bold right storm-key in build, 3/4 left Dune key in hero!)
    const rakeDist = 175.0;
    const rakeX = -2.0 + Math.sin(rig.rakeAz) * rakeDist;
    const rakeZ = -110.0 + Math.cos(rig.rakeAz) * rakeDist;
    const rakeY = 58.0 + rig.dryClarity * 24.0 + rig.stormVeil * 14.0;
    const rakeLight = new THREE.DirectionalLight(
      new THREE.Color(dustColor.r * 0.99, dustColor.g * 0.88, dustColor.b * 0.72),
      rig.rakeStrength
    );
    rakeLight.position.set(rakeX, rakeY, rakeZ);
    rakeLight.target.position.set(-2, 46, -110);
    rakeLight.castShadow = true;
    rakeLight.shadow.mapSize.set(1024, 1024);
    rakeLight.shadow.camera.near = 25;
    rakeLight.shadow.camera.far = 360;
    rakeLight.shadow.camera.left = -95;
    rakeLight.shadow.camera.right = 95;
    rakeLight.shadow.camera.top = 155;
    rakeLight.shadow.camera.bottom = -10;
    rakeLight.shadow.bias = -0.0024;
    rakeLight.shadow.normalBias = 0.20;
    scene.add(rakeLight, rakeLight.target);

    // 3. Cold slate high rim fill (kept ultra-deep so shadow faces plunge to true obsidian < 0.03!)
    const rimFill = new THREE.DirectionalLight(new THREE.Color(0.26, 0.38, 0.58), rig.rimStrength);
    rimFill.position.set(-rakeX * 0.85, 96, 10);
    scene.add(rimFill);

    // 4. Warm canyon chasm bounce illuminating inner stepped canyon walls & flooded causeway trench
    const cleftLight = new THREE.PointLight(dustColor.clone(), rig.cleftIntensity, 125, 1.65);
    cleftLight.position.set(-2.0, 36.0, -98.0);
    scene.add(cleftLight);

    // === TSL Brutalist Board-Formed Basalt & Cast Concrete Material (Zero blotches, crisp formwork) ===
    const uEnergy = uniform(sig.sustainedMass);
    const uImpact = uniform(sig.impactEnergy);
    const uDustCol = uniform(dustColor.clone());

    const concreteMat = new THREE.MeshPhysicalNodeMaterial({
      metalness: 0.08,
      roughness: 0.74,
      specularIntensity: 0.75,
    });

    const pW = positionWorld;
    const nW = normalWorld;

    // Monumental board-formed cast concrete: bold primary 11m lift seams + subtle 3.6m formwork impressions
    // Avoids uniform brick/tile grid look on outer battered flanks while keeping crisp architectural scale!
    const liftCoord = pW.y.div(11.0);
    const liftId = floor(liftCoord);
    const liftFrac = fract(liftCoord);
    const liftHash = fract(sin(liftId.mul(127.1).add(31.7)).mul(43758.5453));
    const seamDistH = min(liftFrac, float(1.0).sub(liftFrac));
    const hGroove = smoothstep(0.0, 0.028, seamDistH);

    const subLiftFrac = fract(pW.y.div(3.667));
    const subSeam = smoothstep(0.0, 0.025, min(subLiftFrac, float(1.0).sub(subLiftFrac)));

    // Subtle vertical formwork panel seams attenuated softly on broad outer battered flanks
    const panelX = floor(pW.x.add(pW.z.mul(0.5)).div(7.5));
    const panelFrac = fract(pW.x.add(pW.z.mul(0.5)).div(7.5));
    const panelHash = fract(sin(panelX.mul(73.1).add(liftId.mul(19.3))).mul(29137.13));
    const seamDistV = min(panelFrac, float(1.0).sub(panelFrac));
    const vGroove = mix(float(1.0), smoothstep(0.0, 0.018, seamDistV), smoothstep(52.0, 24.0, abs(pW.x.add(2.0))));

    // Multi-scale mineral & rain-weathering grain (carries surface tactility in roughness, NEVER blotchy albedo!)
    const microGrain = mx_noise_float(pW.mul(1.45));
    const mesoGrain = mx_noise_float(pW.mul(vec3(0.24, 0.10, 0.24)));
    const dampStreak = mx_noise_float(pW.mul(vec3(0.42, 0.055, 0.42)));

    // Crisp architectural height grounding + under-seam weathering + chamfer dust catch
    const baseAO = smoothstep(0.0, 16.0, pW.y).mul(0.38).add(0.62);
    const underSeamDrip = smoothstep(0.35, 0.0, float(1.0).sub(liftFrac)).mul(dampStreak.mul(0.5).add(0.5)).mul(0.14);
    const upFacing = clamp(nW.y, 0.0, 1.0);
    // Chamfer faces have intermediate normal slope -> honed basalt edge catching razor grazing highlights!
    const isBevel = smoothstep(0.15, 0.55, abs(nW.y)).mul(smoothstep(0.95, 0.65, abs(nW.y)));

    // Clean analytic normal tilt across primary horizontal pour seams + subtle micro-grain (zero dFdx blockiness!)
    const seamSlopeY = smoothstep(0.04, 0.0, liftFrac).sub(smoothstep(0.96, 1.0, liftFrac));
    const microN = vec3(microGrain.mul(0.022), seamSlopeY.mul(0.18), mesoGrain.mul(0.022));
    const perturbedN = normalize(nW.add(microN));

    // Disciplined weathered volcanic-basalt concrete albedo (clean tonal range, strong light/shadow readability)
    const courseTone = mix(float(0.86), float(1.14), liftHash.mul(0.70).add(panelHash.mul(0.30)));
    const baseStone = vec3(0.118, 0.112, 0.105)
      .mul(courseTone)
      .mul(mix(float(0.54), float(1.0), hGroove))
      .mul(mix(float(0.90), float(1.0), subSeam))
      .mul(mix(float(0.86), float(1.0), vGroove))
      .mul(float(1.0).sub(underSeamDrip))
      .mul(float(1.0).add(mesoGrain.mul(0.05)))
      .mul(baseAO);

    // Subtle warm mineral dust settling on upward-facing ledges & bevel chamfers
    const dustSettled = mix(baseStone, baseStone.mul(vec3(1.38, 1.24, 1.02)), upFacing.mul(0.55));

    // Smooth world-space outer extinction so flanking plinths & foreground causeway dissolve seamlessly into ink black!
    const archXFade = smoothstep(70.0, 44.0, abs(pW.x.add(2.0)));
    const archZFade = smoothstep(-2.0, -44.0, pW.z);
    const worldFade = archXFade.mul(archZFade);

    // Subtle recessed warm inner-canyon bounce glow
    const cleftProximity = exp(abs(pW.x.add(2.0)).mul(-0.095))
      .mul(smoothstep(12.0, 26.0, pW.y))
      .mul(smoothstep(90.0, 62.0, pW.y))
      .mul(smoothstep(28.0, 6.0, abs(pW.z.add(110.0))));

    concreteMat.colorNode = dustSettled.mul(worldFade);
    concreteMat.specularIntensityNode = mix(float(0.30), float(0.50), isBevel).mul(worldFade);
    concreteMat.roughnessNode = clamp(
      float(0.82)
        .sub(isBevel.mul(0.20))
        .sub(upFacing.mul(0.05))
        .sub(dampStreak.mul(0.09))
        .add(panelHash.mul(0.10).sub(0.05))
        .add(microGrain.mul(0.08)),
      0.50,
      0.95
    );
    concreteMat.normalNode = perturbedN;
    concreteMat.emissiveNode = uDustCol
      .mul(cleftProximity)
      .mul(float(0.008).add(uEnergy.mul(0.09)).add(uImpact.mul(0.45)))
      .mul(worldFade);

    // Static monumental citadel + foreground causeway & sentinel obelisks
    const archGeo = buildCitadelStaticGeometry();
    const archMesh = new THREE.Mesh(archGeo, concreteMat);
    archMesh.castShadow = true;
    archMesh.receiveShadow = true;
    scene.add(archMesh);

    // Kinetic central chasm sluice monoliths (physically open/close with causal OSC!)
    const sluiceGeo = buildSluiceBaffleGeometry();
    const leftSluiceX = -2.0 - rig.sluiceGapHalf - 4.8;
    const rightSluiceX = -2.0 + rig.sluiceGapHalf + 4.8;
    const leftSluice = new THREE.Mesh(sluiceGeo, concreteMat);
    leftSluice.position.set(leftSluiceX, 0, -110.5);
    leftSluice.castShadow = true;
    leftSluice.receiveShadow = true;
    const rightSluice = new THREE.Mesh(sluiceGeo, concreteMat);
    rightSluice.position.set(rightSluiceX, 0, -110.5);
    rightSluice.castShadow = true;
    rightSluice.receiveShadow = true;
    scene.add(leftSluice, rightSluice);

    // Grounded kinetic flanking piston-towers (extend deep into bastions -> never float!)
    const cwGeo = buildCounterweightGeometry();
    const cwY = 38.0 + rig.counterweightLift;
    const leftCW = new THREE.Mesh(cwGeo, concreteMat);
    leftCW.position.set(-48.0, cwY, -116.5);
    leftCW.castShadow = true;
    leftCW.receiveShadow = true;
    const rightCW = new THREE.Mesh(cwGeo, concreteMat);
    rightCW.position.set(45.5, cwY + 5.0, -118.0);
    rightCW.castShadow = true;
    rightCW.receiveShadow = true;
    scene.add(leftCW, rightCW);

    // === Dark Wet-Obsidian Reflection Channel (Strictly extinguished to Y=0 before bottom & side edges!) ===
    // Uses MeshPhysicalNodeMaterial with specularIntensityNode = 0 outside the narrow central reflection channel
    // so grazing Fresnel NEVER lifts the bottom border into a flat beige sheet!
    const basinMat = new THREE.MeshPhysicalNodeMaterial({
      metalness: 0.0,
      roughness: 0.45,
      specularIntensity: 0.0,
    });
    const wRipple = mx_noise_float(
      pW.mul(vec3(0.32, 0.32, 0.14)).add(vec3(sig.driftPhase * 0.35, 0, -sig.driftPhase * 0.25))
    );
    const basinXFade = smoothstep(22.0, 5.0, abs(pW.x.add(2.0)));
    const basinZFade = smoothstep(-6.0, -42.0, pW.z).mul(smoothstep(-122.0, -96.0, pW.z));
    const basinMask = basinXFade.mul(basinZFade);

    const cleftMirror = exp(abs(pW.x.add(2.0)).mul(-0.11))
      .mul(smoothstep(6.0, -86.0, pW.z))
      .mul(smoothstep(-114.0, -88.0, pW.z))
      .mul(float(0.65).add(wRipple.mul(0.35)));

    basinMat.colorNode = vec3(0.008, 0.009, 0.011).mul(basinMask);
    basinMat.specularIntensityNode = basinMask.mul(0.62);
    basinMat.roughnessNode = clamp(float(0.42).add(wRipple.mul(0.24)), 0.22, 0.78);
    basinMat.normalNode = normalize(vec3(wRipple.mul(0.02), float(1.0), wRipple.mul(0.03)));
    basinMat.emissiveNode = uDustCol
      .mul(cleftMirror)
      .mul(float(0.015).add(uEnergy.mul(0.11)).add(uImpact.mul(0.48)))
      .mul(basinMask);

    const basinMesh = new THREE.Mesh(new THREE.PlaneGeometry(80, 150), basinMat);
    basinMesh.rotation.x = -Math.PI * 0.5;
    basinMesh.position.set(-2.0, 0.0, -62.0);
    basinMesh.receiveShadow = true;
    scene.add(basinMesh);

    // === Dynamic Analytical Shadow Occluders matching live monolith + kinetic sluices + perforated sky-bridge ===
    // Format: [cx, yBase, cz, hxBot, hxTop, height, hzBot, hzTop]
    const OCCLUDERS = [
      // West citadel tower (lower + upper)
      [-26.5, 0.0, -110.0, 19.0, 15.0, 52.0, 16.0, 13.0],
      [-24.5, 50.0, -110.5, 13.8, 10.5, 54.0, 12.2, 9.5],
      // East sovereign monolith spire (lower + upper)
      [22.0, 0.0, -111.5, 17.5, 13.0, 62.0, 15.5, 12.2],
      [20.0, 60.0, -112.0, 11.9, 6.5, 72.0, 11.2, 7.5],
      // Kinetic central sluice monoliths (move with rig.sluiceGapHalf!)
      [leftSluiceX, 13.0, -110.5, 4.8, 4.4, 59.5, 7.2, 6.8],
      [rightSluiceX, 13.0, -110.5, 4.8, 4.4, 59.5, 7.2, 6.8],
      // Deep inner-chasm cathedral spine ribs & transverse cross-lintel (carve multiple vertical shafts in drop!)
      [-5.4, 13.0, -116.5, 1.05, 0.85, 59.5, 2.75, 2.4],
      [1.4, 13.0, -116.5, 1.05, 0.85, 59.5, 2.75, 2.4],
      [-2.0, 46.5, -116.0, 10.0, 10.0, 4.0, 3.1, 3.1],
      // Sky-bridge lintel & crown deck + 4 vertical bridge piers (leave 3 embrasure light shafts!)
      [-2.0, 72.0, -110.5, 17.5, 18.0, 6.0, 11.2, 11.5],
      [-2.0, 86.5, -110.5, 18.2, 19.0, 5.5, 11.6, 12.2],
      [-5.2, 77.2, -110.5, 1.4, 1.3, 10.0, 9.8, 9.8],
      [1.2, 77.2, -110.5, 1.4, 1.3, 10.0, 9.8, 9.8],
      // Lower threshold dam
      [-2.0, 0.0, -110.0, 19.0, 15.5, 13.0, 13.0, 10.5],
    ];

    // === Post-processing: Half-Res Volumetric Weather RTT + Depth-Aware Upsample + Restrained Bloom ===
    const renderPipeline = new THREE.RenderPipeline(renderer);
    const scenePass = pass(scene, camera);
    const sceneColor = scenePass.getTextureNode("output");
    const sceneDepth = scenePass.getTextureNode("depth");

    const uCamPos = uniform(camera.position.clone());
    const uInvProj = uniform(camera.projectionMatrixInverse.clone());
    const uCamWorld = uniform(camera.matrixWorld.clone());
    const uNear = uniform(camera.near);
    const uFar = uniform(camera.far);
    const uSunDir = uniform(sunDir.clone());
    const uFogColor = uniform(dustColor.clone());
    const uWindOffset = uniform(new THREE.Vector3(...rig.windOffset));

    const uFogDensity = uniform(rig.fogDensity);
    const uFogHeight = uniform(rig.fogHeight);
    const uShaftPower = uniform(rig.shaftPower);
    const uStormFrontScatter = uniform(rig.stormFrontScatter);
    const uAmbMist = uniform(rig.ambientMist);
    const uStormVeil = uniform(rig.stormVeil);
    const uImpactBlend = uniform(rig.impactBlend);
    const uShockRingR = uniform(rig.shockRingR);
    const uShockRingAmp = uniform(rig.shockRingAmp);
    const uSolarCore = uniform(rig.solarSlitCore);
    const uVolMaxY = uniform(Math.max(98.0, rig.fogHeight + 28.0));
    const uHalfInvRes = uniform(new THREE.Vector2(2.0 / params.w, 2.0 / params.h));

    // Fast smooth 2-octave 3D gyroid wind-stratified turbulence (10x faster than 3D Perlin, silky dust sheets)
    const gyroidTurb = Fn(([p]) => {
      const g1 = dot(sin(p), cos(p.yzx));
      const p2 = p.mul(2.11).add(vec3(g1.mul(0.52)));
      const g2 = dot(sin(p2), cos(p2.yzx));
      return g1.mul(0.62).add(g2.mul(0.38));
    });

    // Smooth penumbra ray-box occlusion test (crisp architectural shaft edges without stepping!)
    const rayBoxPenumbra = Fn(([ro, invRd, bMin, bMax]) => {
      const t0 = bMin.sub(ro).mul(invRd);
      const t1 = bMax.sub(ro).mul(invRd);
      const tmin = min(t0, t1);
      const tmax = max(t0, t1);
      const tNear = max(max(tmin.x, tmin.y), tmin.z);
      const tFar = min(min(tmax.x, tmax.y), tmax.z);
      const overlap = tFar.sub(max(tNear, float(0.0)));
      return float(1.0).sub(smoothstep(float(0.0), float(2.4), overlap));
    });

    const sunVisibility = Fn(([p]) => {
      const invDir = vec3(1.0).div(uSunDir.add(vec3(1e-5)));
      const vis = float(1.0).toVar();
      for (const [cx, yBase, cz, hxBot, hxTop, h, hzBot, hzTop] of OCCLUDERS) {
        const fH = clamp(p.y.sub(yBase).div(h), 0.0, 1.0);
        const hx = mix(float(hxBot), float(hxTop), fH);
        const hz = mix(float(hzBot), float(hzTop), fH);
        const bMin = vec3(float(cx).sub(hx), float(yBase), float(cz).sub(hz));
        const bMax = vec3(float(cx).add(hx), float(yBase + h), float(cz).add(hz));
        vis.mulAssign(rayBoxPenumbra(p, invDir, bMin, bMax));
      }
      return vis;
    });

    // Analytic ray-AABB intersection to tightly clamp march interval and skip empty sky rays completely!
    const rayBoxBounds = Fn(([ro, invRd, bMin, bMax]) => {
      const t0 = bMin.sub(ro).mul(invRd);
      const t1 = bMax.sub(ro).mul(invRd);
      const tmin = min(t0, t1);
      const tmax = max(t0, t1);
      const tNear = max(max(tmin.x, tmin.y), tmin.z);
      const tFar = min(min(tmax.x, tmax.y), tmax.z);
      return vec2(tNear, tFar);
    });

    const VOL_STEPS = 28;

    // Half-resolution FORWARD-ONLY jittered volumetric raymarch pass returning vec4(accumLight.rgb, transmittance).
    // March stops at monolith plane z=-111.5 (NEVER behind the towers!), and projects each sample back along
    // uSunDir to the monolith gate plane -> razor-sharp shafts ONLY through the chasm & sky-bridge embrasures,
    // ZERO round glow egg floating in the open black sky beside or above the silhouette!
    const volMarchPass = Fn(() => {
      const uv = screenUV;
      const rawDepth = sceneDepth.sample(uv).x;

      const ndc = vec4(uv.x.mul(2.0).sub(1.0), uv.y.mul(2.0).sub(1.0).negate(), 1.0, 1.0);
      const viewPos = uInvProj.mul(ndc);
      const viewDir = normalize(viewPos.xyz.div(viewPos.w));
      const rayDir = normalize(uCamWorld.mul(vec4(viewDir, 0.0)).xyz);

      const viewZ = perspectiveDepthToViewZ(rawDepth, uNear, uFar);
      const geomDist = viewZ.negate().div(max(float(0.001), viewDir.z.negate()));
      const isSky = rawDepth.greaterThan(0.9999);
      const maxRayDist = min(isSky.select(float(250.0), geomDist), float(250.0));

      // Forward-only weather box: z in [-112.5, +4.0] -> ZERO behind-citadel sky halo!
      const invRayDir = vec3(1.0).div(rayDir.add(vec3(1e-5)));
      const bounds = rayBoxBounds(uCamPos, invRayDir, vec3(-62.0, 0.0, -112.5), vec3(62.0, uVolMaxY, 4.0));
      const tEnter = max(bounds.x, float(26.0));
      const tExit = min(bounds.y, maxRayDist);

      const accumLight = vec3(0.0).toVar();
      const transmittance = float(1.0).toVar();

      If(tExit.greaterThan(tEnter.add(0.5)), () => {
        const cosTheta = dot(rayDir, uSunDir);
        const g = float(0.76);
        const g2 = g.mul(g);
        const denom = pow(max(float(0.07), float(1.0).add(g2).sub(g.mul(2.0).mul(cosTheta))), float(1.5));
        const hgPhase = float(1.0).sub(g2).div(denom.mul(4.0 * Math.PI)).mul(3.4);

        const stepLen = tExit.sub(tEnter).div(float(VOL_STEPS));
        const jitter = interleavedGradientNoise(screenCoordinate.xy);
        const invSunZ = float(1.0).div(min(float(-0.15), uSunDir.z));

        Loop({ start: int(0), end: int(VOL_STEPS), type: "int" }, ({ i }) => {
          const t = tEnter.add(float(i).add(jitter).mul(stepLen));
          const p = uCamPos.add(rayDir.mul(t));

          // Wind-sheared horizontally stratified storm cloud sheets (organic Dune dust decks, never periodic stripes!)
          const windSkewX = p.x.add(p.y.mul(0.32));
          const turbCoord = vec3(windSkewX.mul(0.024), p.y.mul(0.095), p.z.mul(0.028)).add(uWindOffset.mul(0.08));
          const strata = gyroidTurb(turbCoord);
          const fineWisp = gyroidTurb(vec3(windSkewX.mul(0.062), p.y.mul(0.18), p.z.mul(0.062)).sub(uWindOffset.mul(0.14)));

          // Project p backward along +uSunDir to the monolith gate plane (z = -110.5):
          // Only rays that passed THROUGH the central chasm or perforated sky-bridge embrasures are illuminated!
          const tToGate = float(-110.5).sub(p.z).mul(invSunZ);
          const gateX = p.x.add(uSunDir.x.mul(tToGate));
          const gateY = p.y.add(uSunDir.y.mul(tToGate));

          // Tight aperture mask at monolith plane: covers central chasm + 3 sky-bridge embrasures, ZERO outer sky spill!
          const apertureX = smoothstep(float(16.5), float(10.5), abs(gateX.add(2.0)));
          const apertureY = smoothstep(float(92.0), float(85.0), gateY).mul(smoothstep(float(9.0), float(15.0), gateY));
          const forwardFade = smoothstep(float(-112.5), float(-104.0), p.z).mul(smoothstep(float(-2.0), float(-62.0), p.z));
          const shaftMask = apertureX.mul(apertureY).mul(forwardFade);

          // 2. Bounded low-to-mid storm-mist sea hugging the monolith front plinths & causeway
          // Under high stormVeil (build), sweeping wind-sheared cloud decks swallow the lower ~45% of the citadel!
          const localCeil = uFogHeight.add(strata.mul(12.0)).add(fineWisp.mul(4.5));
          const groundMist = exp(max(float(0.0), p.y.sub(1.0)).negate().div(max(float(4.5), localCeil.mul(0.56))))
            .mul(smoothstep(localCeil.mul(1.12), localCeil.mul(0.18), p.y));
          const radialXZ = p.xz.sub(vec2(-2.0, -90.0)).length().add(strata.mul(12.0));
          const baseEnvelope = smoothstep(58.0, 14.0, radialXZ)
            .mul(smoothstep(-6.0, -48.0, p.z))
            .mul(smoothstep(-112.5, -94.0, p.z));
          const baseVol = groundMist.mul(baseEnvelope);

          // Organic wind-torn cloud density modulation (layered horizontal filaments & eddies)
          const dustMod = clamp(float(0.58).add(strata.mul(0.50)).add(fineWisp.mul(0.28)), 0.08, 1.65);

          // Expanding radial basal shockwave dust curl on /vj/shock
          const ringDist = abs(radialXZ.sub(uShockRingR));
          const shockBillow = exp(ringDist.mul(ringDist).negate().mul(0.0052))
            .mul(smoothstep(24.0, 1.5, p.y))
            .mul(baseEnvelope)
            .mul(uShockRingAmp)
            .mul(3.2);

          const medium = max(baseVol, shaftMask.mul(0.75)).mul(dustMod).add(shockBillow);
          const density = uFogDensity.mul(medium);

          // True geometric occlusion by towers, moving sluice gates, inner cathedral ribs, and sky-bridge piers
          const vis = sunVisibility(p);
          const directScatter = uFogColor
            .mul(vis)
            .mul(shaftMask)
            .mul(hgPhase.mul(0.55).add(0.80))
            .mul(uShaftPower);

          // Physically shadowed rolling storm-mist bank (windward right-side cloud crests & diagonal tower shadow cutouts!)
          // Uses real sunVisibility(p) + organic turbulent cloud-top scattering (ZERO periodic sine striping!)
          const windwardRight = smoothstep(float(-38.0), float(28.0), p.x.add(p.y.mul(0.35)));
          const cloudBillowCrest = clamp(strata.mul(0.55).add(fineWisp.mul(0.30)).add(0.45), 0.10, 1.0);
          const heightRim = smoothstep(float(2.0), localCeil.mul(0.62), p.y).mul(0.65).add(0.35);
          // Blend direct geometric shadow vis with soft cloud multiple-scattering so tower shadows carve deep rifts in the mist
          const stormShadow = vis.mul(0.72).add(0.28);
          const stormLight = uFogColor
            .mul(baseVol)
            .mul(windwardRight)
            .mul(cloudBillowCrest)
            .mul(heightRim)
            .mul(stormShadow)
            .mul(uStormFrontScatter.mul(0.92));

          // Intense radial basal shockwave dust-wave scatter lit directly from the open central chasm in drop!
          const shockGlow = uFogColor
            .mul(shockBillow)
            .mul(smoothstep(float(52.0), float(8.0), radialXZ))
            .mul(uImpactBlend.mul(1.65));

          // Subtle cool shadow-side volume depth strictly inside basal storm mist
          const ambientDust = uFogColor
            .mul(vec3(0.32, 0.42, 0.62))
            .mul(uAmbMist)
            .mul(baseVol);

          const scatterStep = directScatter.add(stormLight).add(shockGlow).add(ambientDust).mul(density).mul(stepLen);
          accumLight.addAssign(transmittance.mul(scatterStep));
          transmittance.mulAssign(exp(density.mul(stepLen).mul(-1.35)));
        });
      });

      return vec4(accumLight, transmittance);
    });

    // Half-res HDR volumetric RTT -> 2-pass separable depth-aware bilateral blur (eliminates ALL dither & step bands!)
    const volRawTex = rtt(volMarchPass(), null, null, {
      type: THREE.HalfFloatType,
      resolutionScale: 0.5,
      depthBuffer: false,
    });

    const depthBilateralSep = (srcTex, dirVec) =>
      Fn(() => {
        const uv = screenUV;
        const cDepth = perspectiveDepthToViewZ(sceneDepth.sample(uv).x, uNear, uFar).negate();
        const invScale = float(1.0).div(max(cDepth.mul(0.065), float(1.5)));
        const acc = srcTex.sample(uv).mul(0.30).toVar();
        const wTot = float(0.30).toVar();
        const taps = [
          [-2.0, 0.12],
          [-1.0, 0.23],
          [1.0, 0.23],
          [2.0, 0.12],
        ];
        for (const [k, gw] of taps) {
          const suv = clamp(uv.add(dirVec.mul(uHalfInvRes).mul(k)), vec2(0.001), vec2(0.999));
          const sDepth = perspectiveDepthToViewZ(sceneDepth.sample(suv).x, uNear, uFar).negate();
          const dDiff = abs(sDepth.sub(cDepth)).mul(invScale);
          const w = exp(dDiff.mul(dDiff).negate().mul(2.2)).mul(gw);
          acc.addAssign(srcTex.sample(suv).mul(w));
          wTot.addAssign(w);
        }
        return acc.div(wTot);
      })();

    const volBlurH = rtt(depthBilateralSep(volRawTex, vec2(1.0, 0.0)), null, null, {
      type: THREE.HalfFloatType,
      resolutionScale: 0.5,
      depthBuffer: false,
    });
    const volTex = rtt(depthBilateralSep(volBlurH, vec2(0.0, 1.0)), null, null, {
      type: THREE.HalfFloatType,
      resolutionScale: 0.5,
      depthBuffer: false,
    });

    // Full-resolution depth-aware composite + depth-occluded chasm sky-break + true-black floor discipline
    const compositeFinal = Fn(() => {
      const uv = screenUV;
      const baseCol = sceneColor.sample(uv).rgb;
      const centerRawDepth = sceneDepth.sample(uv).x;
      const isSky = centerRawDepth.greaterThan(0.9999);

      const centerZ = perspectiveDepthToViewZ(centerRawDepth, uNear, uFar).negate();
      const invDepthScale = float(1.0).div(max(centerZ.mul(0.06), float(1.5)));

      // 5-tap depth-aware upsample from denoised half-res volumetric RTT
      const volAccum = volTex.sample(uv).toVar();
      const wSum = float(1.0).toVar();
      const offsets = [
        vec2(0.75, 0.0),
        vec2(-0.75, 0.0),
        vec2(0.0, 0.75),
        vec2(0.0, -0.75),
      ];
      for (const off of offsets) {
        const suv = clamp(uv.add(off.mul(uHalfInvRes)), vec2(0.001), vec2(0.999));
        const sDepth = perspectiveDepthToViewZ(sceneDepth.sample(suv).x, uNear, uFar).negate();
        const depthDiff = abs(sDepth.sub(centerZ)).mul(invDepthScale);
        const w = exp(depthDiff.mul(depthDiff).negate().mul(2.5)).mul(0.45);
        volAccum.addAssign(volTex.sample(suv).mul(w));
        wSum.addAssign(w);
      }
      const volFinal = volAccum.div(wSum);
      const scatterLight = volFinal.rgb;
      const trans = clamp(volFinal.a, 0.0, 1.0);

      // Depth-occluded sky-break strictly INSIDE the central architectural chasm & sky-bridge embrasures (world-projected!)
      const ndc = vec4(uv.x.mul(2.0).sub(1.0), uv.y.mul(2.0).sub(1.0).negate(), 1.0, 1.0);
      const viewPos = uInvProj.mul(ndc);
      const viewDir = normalize(viewPos.xyz.div(viewPos.w));
      const rayDir = normalize(uCamWorld.mul(vec4(viewDir, 0.0)).xyz);

      // Project sky ray onto the monolith gate plane z = -110.5 so sky glow NEVER leaks outside the towers!
      const tGateSky = float(-110.5).sub(uCamPos.z).div(min(float(-0.05), rayDir.z));
      const skyGateP = uCamPos.add(rayDir.mul(tGateSky));
      const inChasmGate = smoothstep(float(14.5), float(9.0), abs(skyGateP.x.add(2.0)))
        .mul(smoothstep(float(90.0), float(84.0), skyGateP.y))
        .mul(smoothstep(float(11.0), float(17.0), skyGateP.y));

      const sunAlign = clamp(dot(rayDir, uSunDir), 0.0, 1.0);
      // Turbulent wind-sheared clouds visible inside the open chasm break (prevents flat clipped white rectangle!)
      const skyWisps = gyroidTurb(skyGateP.mul(vec3(0.055, 0.085, 0.055)).add(uWindOffset.mul(0.08))).mul(0.38).add(0.68);
      const vertGrad = smoothstep(float(12.0), float(64.0), skyGateP.y).mul(0.45).add(0.55);
      const solarGlow = pow(sunAlign, float(24.0)).mul(0.70).add(float(0.28)).mul(skyWisps).mul(vertGrad);
      const skySolar = isSky.select(uFogColor.mul(solarGlow).mul(inChasmGate).mul(uSolarCore), vec3(0.0));

      const combined = baseCol.add(skySolar).mul(trans).add(scatterLight);
      return vec4(combined, 1.0);
    });

    const compNode = compositeFinal();

    // Post-bloom true-black sky floor + perimeter discipline:
    // Tight bloom adds crisp halation on geometry and shafts, while sky-floor toe prevents wide dim bloom skirts
    // from leaking into empty sky over Planet's aurora under Magic luma key (0.04)!
    const finalizeOutput = (node) =>
      Fn(() => {
        const uv = screenUV;
        const isSky = sceneDepth.sample(uv).x.greaterThan(0.9999);
        const lum = luminance(node.rgb);
        const skyToe = isSky.select(smoothstep(float(0.030), float(0.095), lum), float(1.0));
        const edgeX = smoothstep(0.008, 0.055, uv.x).mul(smoothstep(0.008, 0.055, float(1.0).sub(uv.x)));
        const edgeY = smoothstep(0.008, 0.040, uv.y).mul(smoothstep(0.015, 0.135, float(1.0).sub(uv.y)));
        return vec4(node.rgb.mul(skyToe).mul(edgeX.mul(edgeY)), 1.0);
      })();

    if (isValue) {
      renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = 1.02;
      const vOut = finalizeOutput(compNode);
      renderPipeline.outputNode = vec4(vec3(luminance(vOut.rgb)), 1.0);
    } else {
      renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = 1.02;
      const bloomSrc = min(compNode, vec4(2.1, 2.1, 2.1, 1.0));
      const bloomPass = bloom(bloomSrc, rig.bloomStrength, 0.14, rig.bloomThreshold);
      renderPipeline.outputNode = finalizeOutput(compNode.add(bloomPass));
    }

    return {
      render() {
        renderPipeline.render();
      },
      telemetry() {
        return {
          activeInstanceCount: 5,
          shaderPasses: isValue ? 5 : 6,
          raymarchSteps: VOL_STEPS,
        };
      },
    };
  },
});
