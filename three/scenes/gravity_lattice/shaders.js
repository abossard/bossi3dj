// WebGPU TSL shader system for Gravity Lattice (build 2):
// - Value-first PBR contrast: matte carved volcanic basalt (roughness 0.64..0.97, dielectric F0 0.04)
//   vs forged machined blackened steel (low roughness 0.14..0.38, metallic specular catchlights)
//   with >= 4:1 directional key-to-shadow contrast and zero ambient black-floor lift
// - Shared analytical datum-intersection lighting chunk across megaslabs, spines, cantilevers,
//   falling rigid clusters, fine cladding, cleaved shards, and datum-lit chasm dust
// - Living modulated tectonic datum interference/scan sheet (breathing scan in idle, splitting/dimming
//   in breakdown, horizontal abyss scan sheet anchoring Cam 3)
// - Exact 12-wave staggered GPU kinematics matching geometry.js CPU transforms 1:1
// - Shader-level AA: fwidth geometric + Toksvig normal-map roughness clamping, >=1.5px datum width
// - Clean value-pass mode (?value=1: linear greyscale, no bloom, no grade)
import * as THREE from "three/webgpu";
import {
  Fn,
  abs,
  attribute,
  clamp,
  cos,
  cross,
  dFdx,
  dFdy,
  dot,
  exp,
  float,
  floor,
  fract,
  fwidth,
  instancedBufferAttribute,
  length,
  luminance,
  max,
  min,
  mix,
  normalGeometry,
  normalize,
  positionGeometry,
  pow,
  reflect,
  select,
  sin,
  smoothstep,
  sqrt,
  texture,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} from "three/tsl";
import { WAVE_MAX_DROP } from "./control.js";

// Deterministic 2D/3D value noise (macro quarry variation & continuous top-face strata).
const hash2 = Fn(([p]) => {
  const h = dot(p, vec2(127.1, 311.7));
  return fract(sin(h).mul(43758.5453));
});

const valueNoise2 = Fn(([p]) => {
  const i = floor(p);
  const f = fract(p);
  const u = f.mul(f).mul(float(3.0).sub(f.mul(2.0)));
  const n00 = hash2(i);
  const n10 = hash2(i.add(vec2(1.0, 0.0)));
  const n01 = hash2(i.add(vec2(0.0, 1.0)));
  const n11 = hash2(i.add(vec2(1.0, 1.0)));
  return mix(mix(n00, n10, u.x), mix(n01, n11, u.x), u.y);
});

const hash3 = Fn(([p]) => {
  const h = dot(p, vec3(127.1, 311.7, 74.7));
  return fract(sin(h).mul(43758.5453));
});

const valueNoise3 = Fn(([p]) => {
  const i = floor(p);
  const f = fract(p);
  const u = f.mul(f).mul(float(3.0).sub(f.mul(2.0)));

  const n000 = hash3(i.add(vec3(0.0, 0.0, 0.0)));
  const n100 = hash3(i.add(vec3(1.0, 0.0, 0.0)));
  const n010 = hash3(i.add(vec3(0.0, 1.0, 0.0)));
  const n110 = hash3(i.add(vec3(1.0, 1.0, 0.0)));
  const n001 = hash3(i.add(vec3(0.0, 0.0, 1.0)));
  const n101 = hash3(i.add(vec3(1.0, 0.0, 1.0)));
  const n011 = hash3(i.add(vec3(0.0, 1.0, 1.0)));
  const n111 = hash3(i.add(vec3(1.0, 1.0, 1.0)));

  const nx00 = mix(n000, n100, u.x);
  const nx10 = mix(n010, n110, u.x);
  const nx01 = mix(n001, n101, u.x);
  const nx11 = mix(n011, n111, u.x);

  const nxy0 = mix(nx00, nx10, u.y);
  const nxy1 = mix(nx01, nx11, u.y);
  return mix(nxy0, nxy1, u.z);
});

const rotEuler = Fn(([v, ax, ay, az]) => {
  const cx = cos(ax), sx = sin(ax);
  const r1 = vec3(v.x, cx.mul(v.y).sub(sx.mul(v.z)), sx.mul(v.y).add(cx.mul(v.z)));
  const cy = cos(ay), sy = sin(ay);
  const r2 = vec3(cy.mul(r1.x).add(sy.mul(r1.z)), r1.y, sy.negate().mul(r1.x).add(cy.mul(r1.z)));
  const cz = cos(az), sz = sin(az);
  return vec3(cz.mul(r2.x).sub(sz.mul(r2.y)), sz.mul(r2.x).add(cz.mul(r2.y)), r2.z);
});

// Branchless lookup across 8 elevation bands packed in two vec4 uniforms.
const sampleBand8 = Fn(([bIdx, v0, v1]) => {
  const low = select(
    bIdx.lessThan(1.5),
    select(bIdx.lessThan(0.5), v0.x, v0.y),
    select(bIdx.lessThan(2.5), v0.z, v0.w)
  );
  const high = select(
    bIdx.lessThan(5.5),
    select(bIdx.lessThan(4.5), v1.x, v1.y),
    select(bIdx.lessThan(6.5), v1.z, v1.w)
  );
  return select(bIdx.lessThan(3.5), low, high);
});

// Branchless lookup across 12 staggered calving waves packed in three vec4 uniforms.
const sampleWave12 = Fn(([wIdx, v0, v1, v2]) => {
  const g0 = select(
    wIdx.lessThan(1.5),
    select(wIdx.lessThan(0.5), v0.x, v0.y),
    select(wIdx.lessThan(2.5), v0.z, v0.w)
  );
  const g1 = select(
    wIdx.lessThan(5.5),
    select(wIdx.lessThan(4.5), v1.x, v1.y),
    select(wIdx.lessThan(6.5), v1.z, v1.w)
  );
  const g2 = select(
    wIdx.lessThan(9.5),
    select(wIdx.lessThan(8.5), v2.x, v2.y),
    select(wIdx.lessThan(10.5), v2.z, v2.w)
  );
  return select(wIdx.lessThan(3.5), g0, select(wIdx.lessThan(7.5), g1, g2));
});

const WAVE_MAX_DROP_V0 = vec4(WAVE_MAX_DROP[0], WAVE_MAX_DROP[1], WAVE_MAX_DROP[2], WAVE_MAX_DROP[3]);
const WAVE_MAX_DROP_V1 = vec4(WAVE_MAX_DROP[4], WAVE_MAX_DROP[5], WAVE_MAX_DROP[6], WAVE_MAX_DROP[7]);
const WAVE_MAX_DROP_V2 = vec4(WAVE_MAX_DROP[8], WAVE_MAX_DROP[9], WAVE_MAX_DROP[10], WAVE_MAX_DROP[11]);

// Matches geometry.js computeHeadroomFallScale() 1:1.
const computeHeadroomFallScaleTSL = Fn(([restY, seed, wIdx]) => {
  const maxDrop = sampleWave12(wIdx, WAVE_MAX_DROP_V0, WAVE_MAX_DROP_V1, WAVE_MAX_DROP_V2);
  const shelfY = float(-112.0).add(fract(seed.mul(37.13)).mul(40.0));
  const avail = max(float(96.0), restY.sub(shelfY));
  return clamp(avail.div(max(float(1.0), maxDrop)), float(0.56), float(1.0));
});

// Physically-based Cook-Torrance GGX specular BRDF with colored F0 and Lagarde rough Fresnel.
const ggxSpecVec3 = Fn(([n, v, l, roughness, f0]) => {
  const h = normalize(l.add(v));
  const nDotL = max(dot(n, l), float(0.0));
  const nDotV = max(dot(n, v), float(0.001));
  const nDotH = max(dot(n, h), float(0.0));
  const vDotH = max(dot(v, h), float(0.0));

  const a = max(roughness.mul(roughness), float(0.014));
  const a2 = a.mul(a);
  const dDen = nDotH.mul(nDotH).mul(a2.sub(1.0)).add(1.0);
  const D = a2.div(dDen.mul(dDen).mul(3.14159265).add(0.0001));

  const k = roughness.add(1.0).mul(roughness.add(1.0)).mul(0.125);
  const gV = nDotV.div(nDotV.mul(float(1.0).sub(k)).add(k));
  const gL = nDotL.div(nDotL.mul(float(1.0).sub(k)).add(k));
  const G = gV.mul(gL);

  const fPow = pow(clamp(float(1.0).sub(vDotH), 0.0, 1.0), float(5.0));
  const fresnelMax = max(vec3(float(1.0).sub(roughness.mul(0.72))), f0);
  const F = f0.add(fresnelMax.sub(f0).mul(fPow));
  const denom = nDotV.mul(nDotL).mul(4.0).add(0.001);
  return F.mul(D.mul(G).div(denom).mul(nDotL));
});

export function createSceneUniforms(valueMode = false) {
  return {
    uDatumY: uniform(37.0),
    uDatumTilt: uniform(0.0),
    uDatumRippleAmp: uniform(0.15),
    uDatumRippleFreq: uniform(1.15),
    uDatumSplitWidth: uniform(0.25),
    uDatumSplitFrac: uniform(0.0),
    uDatumScanPhase: uniform(0.0),
    uDatumFlicker: uniform(1.0),
    uDatumGlow: uniform(2.2),
    uDatumCoreGain: uniform(2.4),
    uDatumStrandThick: uniform(0.95),
    uDatumBounceDecay: uniform(0.34),
    uGlowDrive: uniform(0.244),
    uDatumWakeY: uniform(37.0),
    uDatumWakeStrength: uniform(0.3),
    uCobaltRgb: uniform(new THREE.Vector3(0.025, 0.298, 1.44)),

    uKeyDir: uniform(new THREE.Vector3(-0.86, 0.34, 0.38)),
    uKeyCol: uniform(new THREE.Vector3(0.895, 0.988, 1.163)),
    uCounterCol: uniform(new THREE.Vector3(0.820, 0.920, 1.120)),
    uKeyInt: uniform(3.6),
    uCounterInt: uniform(0.42),
    uFillInt: uniform(0.03),

    uCantileverMeters: uniform(0.0),
    uBandVoidGapMeters: uniform(0.0),
    uShearMeters: uniform(0.0),
    uShearLift: uniform(0.0),
    uBassTremor: uniform(0.0),
    uBassDrive: uniform(0.0),
    uBassDustLift: uniform(0.0),
    uBassShudderAmp: uniform(0.0),
    uBassPhase: uniform(0.0),
    uSuspendAmount: uniform(0.0),
    uSuspendDriftPhase: uniform(0.0),

    uCollapse: uniform(0.0),
    uDropPulse: uniform(0.0),
    uDropEnv: uniform(0.0),
    uShockEnv: uniform(0.0),
    uStrobeFlash: uniform(0.0),
    uBuildTension: uniform(0.0),
    uBreakdownPoise: uniform(0.0),
    uBeatPulse: uniform(0.0),
    uBeatWavePhase: uniform(0.0),
    uBeatEdgeFlash: uniform(0.0),
    uDustExcitation: uniform(0.0),
    uDriftPhase: uniform(0.0),
    uSimTime: uniform(0.0),

    // 12 staggered calving waves (packed into 3 vec4s per physical quantity).
    uWaveFall0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveFall1: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveFall2: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveAngle0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveAngle1: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveAngle2: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveShatter0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveShatter1: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveShatter2: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveLat0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveLat1: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uWaveLat2: uniform(new THREE.Vector4(0, 0, 0, 0)),

    uWave0: uniform(new THREE.Vector4(99.0, 0.0, 37.0, 0.0)),
    uWave1: uniform(new THREE.Vector4(99.0, 0.0, 37.0, 0.0)),
    uBandWake0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uBandWake1: uniform(new THREE.Vector4(0, 0, 0, 0)),

    uCamPos: uniform(new THREE.Vector3(0, -58, 52)),
    uCamRight: uniform(new THREE.Vector3(1, 0, 0)),
    uCamUp: uniform(new THREE.Vector3(0, 1, 0)),
    uValueMode: uniform(valueMode ? 1.0 : 0.0),
  };
}

// Compute live warped datum height at world (x, z): living tectonic energy seam with graceful
// wall-anchored standing wave oscillation (tapered smoothly to 0 at |x|=20 m so cliffs anchor cleanly,
// surging energetically on drop!).
function makeDatumSeamY(u) {
  return Fn(([x, z]) => {
    const spanNorm = clamp(x.div(21.0), float(-1.0), float(1.0));
    const bowEnv = max(float(0.0), float(1.0).sub(spanNorm.mul(spanNorm)));
    const mainArc = sin(x.mul(0.15).add(u.uDatumScanPhase.mul(1.35)).add(z.mul(0.02)));
    const harmonic = cos(x.mul(0.34).sub(u.uDatumScanPhase.mul(2.15))).mul(0.45);
    const waveAmp = float(0.65).add(u.uDatumRippleAmp.mul(0.85)).add(u.uDropEnv.mul(1.35)).add(u.uDropPulse.mul(1.15));
    const disp = bowEnv.mul(mainArc.add(harmonic)).mul(waveAmp);
    return u.uDatumY.add(u.uDatumTilt.mul(x).mul(0.36)).add(disp);
  });
}

// ONE shared analytical datum-intersection lighting chunk used across megaslabs, spines, cantilevers,
// falling rigid clusters, fine cladding, cleaved shards, AND dust so the living plane optically carves
// every surface it crosses while staying anchored tightly to post-AgX OKLCH hue 264!
function makeDatumSurfaceLighting(u, seamYFn) {
  return (p, n, nGeo, vDir, diffuseCol, f0, roughness, effectiveAo, canyonVis, outerSpecMask, effBevel, matTexR, bandIdx, highCamMask, floorOcc) => {
    const sY = seamYFn(p.x, p.z);
    // Twin-sheet split separation in breakdown; tight ribbon in idle/build/drop.
    const splitHalf = u.uDatumSplitWidth.mul(0.38).mul(u.uDatumSplitFrac.mul(0.75).add(0.25));
    const upperY = sY.add(splitHalf);
    const lowerY = sY.sub(splitHalf);

    // Closest vertical point on either the unified ribbon or the split twin planes.
    const dUp = abs(p.y.sub(upperY));
    const dLo = abs(p.y.sub(lowerY));
    const nearestSplitY = select(dUp.lessThan(dLo), upperY, lowerY);
    const closestY = mix(clamp(p.y, lowerY, upperY), nearestSplitY, u.uDatumSplitFrac);

    // Anchor analytic datum light strictly to the live datum sheet volume (x in [-23, 23], z in [-84, -22]).
    const nearestP = vec3(
      clamp(p.x, float(-23.0), float(23.0)),
      closestY,
      clamp(p.z, float(-84.0), float(-22.0))
    );
    const toRibbon = nearestP.sub(p);
    const distRibbon = length(toRibbon);
    const lRibbon = toRibbon.div(max(distRibbon, float(0.001)));

    const rDir = reflect(vDir.negate(), n);
    const reflBias = rDir.mul(min(distRibbon, float(18.0)));
    const specTarget = vec3(
      clamp(p.x.add(reflBias.x), float(-23.0), float(23.0)),
      closestY,
      clamp(p.z.add(reflBias.z), float(-84.0), float(-22.0))
    );
    const toSpec = specTarget.sub(p);
    const lSpecRibbon = toSpec.div(max(length(toSpec), float(0.05)));

    const nDotLRibbon = max(dot(n, lRibbon), float(0.0));
    const rawSpecRibbon = ggxSpecVec3(n, vDir, lSpecRibbon, roughness, f0).mul(outerSpecMask);
    const specRibbon = rawSpecRibbon.div(vec3(1.0).add(rawSpecRibbon.mul(1.35)));

    // Dynamic vertical & radial falloff driven by glow/bass: tight faint whisper at glow=0,
    // wide blazing cobalt bounce across flanking canyon cliffs at glow=1.
    const dyUnified = max(float(0.0), abs(p.y.sub(sY)).sub(splitHalf));
    const dyTwin = min(dUp, dLo);
    const dySeam = mix(dyUnified, dyTwin, u.uDatumSplitFrac);

    const radialK = mix(float(0.016), float(0.0028), u.uGlowDrive);
    const radialAtten = float(1.0).div(float(1.0).add(distRibbon.mul(distRibbon).mul(radialK)));
    const vertAtten = exp(dySeam.negate().mul(u.uDatumBounceDecay));
    const lateralGate = smoothstep(float(36.0).add(u.uGlowDrive.mul(16.0)), float(21.0), abs(p.x));
    const zDatumFade = smoothstep(float(-112.0), float(-70.0), p.z).mul(smoothstep(float(-4.0), float(-18.0), p.z));
    const ribbonAtten = radialAtten.mul(vertAtten).mul(lateralGate).mul(canyonVis).mul(zDatumFade);

    // Living scan interference modulation + fast beat pulse reaching cliff edges, broken up by strata & grazing angle.
    const beatPulseX = fract(u.uBeatWavePhase).mul(23.5);
    const beatCliffHit = exp(pow(abs(p.x).sub(beatPulseX).div(5.0), float(2.0)).negate()).mul(u.uBeatPulse).mul(0.95);
    const scanMod = float(0.78)
      .add(sin(p.x.mul(0.45).add(p.z.mul(0.18)).add(u.uDatumScanPhase.mul(2.1))).mul(0.22))
      .add(beatCliffHit);
    const texBreakup = pow(clamp(matTexR, float(0.05), float(1.0)), float(1.35));
    const grazingMask = mix(float(0.32).add(u.uGlowDrive.mul(0.36)), float(1.0), float(1.0).sub(abs(nGeo.y).mul(0.68)));
    const diffShape = pow(nDotLRibbon, mix(float(1.85), float(1.05), u.uGlowDrive)).mul(grazingMask);
    const diffGain = float(1.55).add(u.uGlowDrive.mul(4.85));

    const lowCamMask = float(1.0).sub(highCamMask);
    const highCamBounceVis = mix(float(1.0), smoothstep(float(0.18), float(0.55), floorOcc), highCamMask);

    const bounceRaw = u.uCobaltRgb
      .mul(ribbonAtten)
      .mul(u.uDatumGlow)
      .mul(scanMod)
      .mul(texBreakup)
      .mul(diffuseCol.mul(diffShape).mul(diffGain).add(specRibbon.mul(mix(float(0.30), float(1.15), effBevel))))
      .mul(effectiveAo.mul(0.82).add(0.18))
      .mul(highCamBounceVis);

    // Crisp rectilinear laser intersection seam seared ONLY onto chasm-facing vertical cliff edges (never crooked underside lines!).
    // Suppressed on steep high-cam abyss views where grazing vertical cliff walls project into 1-px detached blue slivers on black rock.
    const chasmFacing = smoothstep(float(0.18), float(0.60), max(dot(nGeo, lRibbon), float(0.0)))
      .mul(smoothstep(float(0.82), float(0.35), abs(nGeo.y)));
    const physSliceW = float(0.20).mul(mix(float(0.68), float(1.75), clamp(u.uDatumStrandThick.sub(0.52).mul(0.75), float(0.0), float(1.0))));
    const pxY = max(fwidth(p.y), float(0.02));
    const effSliceW = max(physSliceW, pxY.mul(1.55));
    const sliceEnergy = clamp(physSliceW.div(effSliceW), float(0.28), float(1.0));
    const sliceLine = exp(dySeam.negate().div(effSliceW))
      .mul(sliceEnergy)
      .mul(chasmFacing)
      .mul(zDatumFade)
      .mul(smoothstep(float(38.0), float(21.0), abs(p.x)))
      .mul(canyonVis)
      .mul(mix(float(0.78), float(1.22), effBevel))
      .mul(scanMod)
      .mul(u.uDatumGlow)
      .mul(0.84)
      .mul(lowCamMask);
    const cobaltSlice = u.uCobaltRgb.mul(sliceLine);

    // Lagging phosphorescent stratum wake along recently-swept tower courses.
    const bandWake = sampleBand8(bandIdx, u.uBandWake0, u.uBandWake1);
    const wakeMinY = min(sY, u.uDatumWakeY);
    const wakeMaxY = max(sY, u.uDatumWakeY);
    const betweenDatumWake = smoothstep(wakeMinY.sub(3.0), wakeMinY.add(1.5), p.y)
      .mul(smoothstep(wakeMaxY.add(3.0), wakeMaxY.sub(1.5), p.y));
    const wakeMask = clamp(bandWake.mul(0.32).add(betweenDatumWake.mul(u.uDatumWakeStrength).mul(0.75)), float(0.0), float(1.0));
    const wakeGlow = wakeMask
      .mul(canyonVis)
      .mul(chasmFacing)
      .mul(lateralGate)
      .mul(zDatumFade)
      .mul(matTexR.mul(0.65).add(0.25))
      .mul(u.uDatumGlow.mul(0.18))
      .mul(lowCamMask);
    const cobaltWake = u.uCobaltRgb.mul(wakeGlow);

    // Expanding shock crest ring tracing along cliffs on drop/shock (makes drop peak unmistakably intense).
    const w0Dist = abs(abs(p.y.sub(u.uWave0.z)).sub(u.uWave0.w));
    const waveCrest = exp(w0Dist.negate().mul(0.16))
      .mul(u.uWave0.y)
      .mul(exp(u.uWave0.x.negate().mul(1.15)))
      .mul(canyonVis)
      .mul(chasmFacing)
      .mul(lateralGate)
      .mul(zDatumFade)
      .mul(0.58)
      .mul(lowCamMask);
    const cobaltWave = u.uCobaltRgb.mul(waveCrest);

    // Scalar chromaticity-preserving shoulder keeps cobalt wall bounce strictly inside OKLCH 245..285 (zero cyan/lavender drift!).
    const rawTotal = bounceRaw.add(cobaltSlice).add(cobaltWake).add(cobaltWave);
    const rawPeak = max(rawTotal.x, max(rawTotal.y, rawTotal.z));
    const totalCobalt = rawTotal.div(float(1.0).add(rawPeak.mul(0.14)));
    return { totalCobalt, specRibbon };
  };
}

// Shared value-first PBR shading for ALL solid architecture AND falling debris (basalt vs machined blackened steel).
// Identical lighting for intact towers, falling multi-slab clusters, and cleaved shards!
function makeSurfaceShading(u, seamYFn, textures) {
  const basaltTexNode = texture(textures.basalt);
  const steelTexNode = texture(textures.steel);
  const datumLightFn = makeDatumSurfaceLighting(u, seamYFn);

  return Fn(([p, nGeoRaw, texUv, cavity, canyonFace, slabSeed, localXZ, matType, bandIdx, isFalling, isBevel, creviceAO, edgeWear]) => {
    const nGeo = normalize(nGeoRaw);
    const vDir = normalize(u.uCamPos.sub(p));

    // --- 1. Geometric Specular AA (fwidth normal variance clamping + sub-pixel bevel wear damping eliminates dotted bevel aliasing!) ---
    const dndu = dFdx(nGeo);
    const dndv = dFdy(nGeo);
    const geoVar = dot(dndu, dndu).add(dot(dndv, dndv));
    const aaRoughSq = min(geoVar.mul(1.25), float(0.72));
    const subpxEdgeDamp = smoothstep(float(0.32), float(0.025), geoVar);

    // --- 2. Hardware-Mipmapped 8x Anisotropic Basalt & Brushed Steel PBR Maps ---
    const bTap = basaltTexNode.sample(texUv);
    const sTap = steelTexNode.sample(texUv);
    const macroVar = valueNoise3(p.mul(0.042));

    const underDamp = smoothstep(float(-0.88), float(-0.20), nGeo.y);
    const effBevel = isBevel.mul(mix(float(0.50), float(1.0), underDamp)).mul(subpxEdgeDamp);
    const effWear = edgeWear.mul(mix(float(0.50), float(1.0), underDamp)).mul(subpxEdgeDamp);

    // --- 2b. Upward Top-Face Continuous World-Space Basalt Geology + Bespoke Asymmetric Plates ---
    // Strictly gated on top normals (N.y > 0.72) so vertical faces & bevels seen in Cams 0..2 stay locked.
    // Multi-scale ridged/cellular world-space basalt geology spans continuously across adjacent slabs
    // (masked strictly to basalt — never smearing veins onto brushed steel!). Bespoke per-slab asymmetric
    // plate layouts (4 topologies, pier-decorrelated) mix cleaved basalt and rotated brushed steel.
    const topFaceMask = smoothstep(float(0.72), float(0.94), nGeo.y);
    const fwXZ = max(length(fwidth(p.xz)), float(0.02));
    const aaGeoMacro = smoothstep(float(0.65), float(0.14), fwXZ.mul(0.14));
    const aaGeoMeso = smoothstep(float(0.55), float(0.12), fwXZ.mul(0.38));
    const aaGeoFine = smoothstep(float(0.45), float(0.14), fwXZ.mul(0.90));

    // Continuous world-space multi-octave quarry relief (angular cellular rock cleavage, ZERO linear stripes!).
    const nMacro = valueNoise2(vec2(p.x.mul(0.026).add(p.y.mul(0.008)), p.z.mul(0.026).sub(p.y.mul(0.006))));
    const qWarpX = p.x.mul(0.072).add(nMacro.mul(2.5)).add(p.y.mul(0.014));
    const qWarpZ = p.z.mul(0.072).sub(nMacro.mul(2.2)).sub(p.y.mul(0.011));
    const nMeso = valueNoise2(vec2(qWarpX, qWarpZ));
    const nFine = valueNoise2(vec2(p.x.mul(0.19).add(nMeso.mul(1.8)), p.z.mul(0.19).sub(nMacro.mul(1.6)).add(p.y.mul(0.03))));

    // Organic cellular volcanic fracture network along ridged noise troughs (basalt only — never straight lines!).
    const ridgeMeso = float(1.0).sub(abs(nMeso.mul(2.0).sub(1.0)));
    const basaltFracture = smoothstep(float(0.84), float(0.98), ridgeMeso).mul(aaGeoMeso);
    const basaltFractureLip = smoothstep(float(0.72), float(0.86), ridgeMeso).mul(float(1.0).sub(basaltFracture)).mul(aaGeoMeso);
    const basaltHeight = clamp(
      nMacro.mul(0.36).mul(aaGeoMacro)
        .add(nMeso.mul(0.40).mul(aaGeoMeso))
        .add(nFine.mul(0.24).mul(aaGeoFine)),
      float(0.0),
      float(1.0)
    );

    // Instance-seeded bespoke plate topologies (pier-decorrelated via slabSeed; never a centered cross or symmetric lid!).
    const hA = fract(slabSeed.mul(17.31));
    const hB = fract(slabSeed.mul(31.73));
    const hC = fract(slabSeed.mul(53.19));
    const hD = fract(slabSeed.mul(79.37));
    const hE = fract(slabSeed.mul(113.53));
    const slabTopTone = mix(float(0.78), float(1.30), hA);
    const slabTopRoughDelta = hB.sub(0.5).mul(0.24);

    const fwLoc = max(length(fwidth(localXZ)), float(0.002));
    const seamW = max(float(0.009), fwLoc.mul(1.60));
    const aaLoc = smoothstep(float(0.13), float(0.028), fwLoc);
    const axL = abs(localXZ.x);
    const azL = abs(localXZ.y);
    const edgeDist = max(float(0.0), float(0.49).sub(max(axL, azL)));
    const insideSlab = smoothstep(float(0.012), float(0.045), edgeDist);

    const orientFlip = hD.greaterThan(0.5);
    const sideFlip = hC.greaterThan(0.5);
    const pAx = select(orientFlip, localXZ.y, localXZ.x);
    const sAx = select(orientFlip, localXZ.x, localXZ.y);

    // 4 bespoke layouts keyed by hE:
    //   0 (hE < 0.28): Monolithic raw quarried stone (zero geometric plate seams — pure continuous basalt geology!)
    //   1 (0.28..0.52): Single asymmetric off-center joint (2 unequal plates, varied axis & ratio)
    //   2 (0.52..0.78): Asymmetric stepped L/T 3-plate mosaic (never centered)
    //   3 (hE >= 0.78): Unequal staggered parallel armor strips (no cross)
    const hasPrimarySeam = hE.greaterThanEqual(0.28);
    const hasTSeam = hE.greaterThanEqual(0.52).and(hE.lessThan(0.78));
    const hasParallelStrip = hE.greaterThanEqual(0.78);

    const s1Mag = mix(float(0.08), float(0.36), hA);
    const s1 = select(sideFlip, s1Mag, s1Mag.negate());
    const onLargerHalf = select(sideFlip, pAx.lessThan(s1), pAx.greaterThan(s1));
    const s2Mag = mix(float(0.07), float(0.35), hB);
    const s2 = select(hA.greaterThan(0.5), s2Mag, s2Mag.negate());
    const onSubHalf = select(hA.greaterThan(0.5), sAx.lessThan(s2), sAx.greaterThan(s2));
    const s3 = select(sideFlip, s1.sub(mix(float(0.24), float(0.44), hD)), s1.add(mix(float(0.24), float(0.44), hD)));

    const dS1 = abs(pAx.sub(s1));
    const dS2 = abs(sAx.sub(s2));
    const dS3 = abs(pAx.sub(s3));
    const seam1 = smoothstep(seamW.mul(1.5), seamW.mul(0.35), dS1).mul(select(hasPrimarySeam, float(1.0), float(0.0))).mul(insideSlab);
    const seam2 = smoothstep(seamW.mul(1.5), seamW.mul(0.35), dS2).mul(select(hasTSeam.and(onLargerHalf), float(1.0), float(0.0))).mul(insideSlab);
    const seam3 = smoothstep(seamW.mul(1.4), seamW.mul(0.35), dS3).mul(select(hasParallelStrip, float(1.0), float(0.0))).mul(insideSlab);
    const plateSeam = clamp(max(seam1, max(seam2, seam3)).mul(aaLoc), float(0.0), float(1.0));

    // Per-subplate identity mixing cleaved basalt and blackened steel across asymmetric plates.
    const inPlate0 = select(hasPrimarySeam, select(onLargerHalf, float(0.0), float(1.0)), float(0.0));
    const inPlate1 = select(hasTSeam.and(onLargerHalf).and(onSubHalf), float(1.0), float(0.0));
    const inPlate2 = select(hasParallelStrip.and(pAx.greaterThan(s3)), float(1.0), float(0.0));
    const plateSeed = fract(slabSeed.mul(11.3).add(inPlate0.mul(0.37)).add(inPlate1.mul(0.61)).add(inPlate2.mul(0.23)));
    const plateTone = mix(float(0.78), float(1.32), plateSeed);
    const plateRoughOff = plateSeed.sub(0.5).mul(0.22);
    const geoMacroTone = mix(float(0.84), float(1.20), nMacro);

    // Monolithic raw layout stays pure basalt; plated layouts mix cleaved basalt and oil-quenched blackened steel.
    const steelInlayOnBasalt = smoothstep(float(0.56), float(0.62), plateSeed).mul(select(hasPrimarySeam, float(0.90), float(0.0)));
    const basaltInlayOnSteel = smoothstep(float(0.36), float(0.42), plateSeed);
    const topMatMix = select(matType.greaterThan(0.5), basaltInlayOnSteel, steelInlayOnBasalt);
    const effMatType = mix(matType, topMatMix, topFaceMask);
    const basaltTop = float(1.0).sub(effMatType);

    // Mask basalt fracture crevices strictly onto basalt plates — brushed steel keeps ONLY crisp machined plate seams!
    const grooveMask = clamp(max(plateSeam, basaltFracture.mul(0.75).mul(basaltTop)), float(0.0), float(1.0));

    // Analytic forward-difference rock relief strictly on basalt top faces (zero geological distortion on steel!).
    const epsG = float(0.55);
    const nMesoX = valueNoise2(vec2(qWarpX.add(epsG.mul(0.072)), qWarpZ));
    const nMesoZ = valueNoise2(vec2(qWarpX, qWarpZ.add(epsG.mul(0.072))));
    const dGeoX = nMeso.sub(nMesoX).mul(4.8).mul(aaGeoMeso).mul(basaltTop);
    const dGeoZ = nMeso.sub(nMesoZ).mul(4.8).mul(aaGeoMeso).mul(basaltTop);

    // Rotate brushed steel grain 90 deg per sub-plate on +Y top faces so adjacent steel plates catch distinct specular angles.
    const rotSteelUv = select(
      plateSeed.greaterThan(0.5),
      vec2(texUv.y.add(hB), texUv.x.add(hC)),
      texUv.add(vec2(hC.mul(0.5), hA.mul(0.5)))
    );
    const sTapTop = steelTexNode.sample(rotSteelUv);
    const effSTap = mix(sTap, sTapTop, topFaceMask);

    // Concentrated wear strictly on slab perimeters, asymmetric plate seams, and basalt fracture lips.
    const topPerimeterWear = smoothstep(float(0.075), float(0.010), edgeDist)
      .mul(smoothstep(float(0.24), float(0.78), nMeso.mul(0.60).add(nFine.mul(0.40))))
      .mul(aaGeoMeso);
    const seamLip1 = smoothstep(seamW.mul(3.4), seamW.mul(1.1), dS1).mul(float(1.0).sub(seam1)).mul(select(hasPrimarySeam, float(1.0), float(0.0))).mul(insideSlab);
    const seamLip2 = smoothstep(seamW.mul(3.4), seamW.mul(1.1), dS2).mul(float(1.0).sub(seam2)).mul(select(hasTSeam.and(onLargerHalf), float(1.0), float(0.0))).mul(insideSlab);
    const seamLip3 = smoothstep(seamW.mul(3.2), seamW.mul(1.1), dS3).mul(float(1.0).sub(seam3)).mul(select(hasParallelStrip, float(1.0), float(0.0))).mul(insideSlab);
    const plateSeamLip = clamp(max(seamLip1, max(seamLip2, seamLip3)).mul(aaLoc).add(basaltFractureLip.mul(0.55).mul(basaltTop)), float(0.0), float(1.0));
    const topEdgeWear = clamp(topPerimeterWear.add(plateSeamLip.mul(0.78)), float(0.0), float(1.0)).mul(topFaceMask);

    // Subtle bevel slope along active asymmetric plate seams so recessed joints catch the raking lateral key light.
    const s1Slope = select(pAx.greaterThanEqual(s1), float(1.0), float(-1.0))
      .mul(smoothstep(seamW.mul(2.2), seamW.mul(0.4), dS1)).mul(select(hasPrimarySeam, float(1.0), float(0.0))).mul(insideSlab).mul(aaLoc).mul(0.32);
    const s2Slope = select(sAx.greaterThanEqual(s2), float(1.0), float(-1.0))
      .mul(smoothstep(seamW.mul(2.2), seamW.mul(0.4), dS2)).mul(select(hasTSeam.and(onLargerHalf), float(1.0), float(0.0))).mul(insideSlab).mul(aaLoc).mul(0.32);
    const grooveSlopeX = select(orientFlip, s2Slope, s1Slope);
    const grooveSlopeZ = select(orientFlip, s1Slope, s2Slope);

    const upRef = select(abs(nGeo.y).greaterThan(0.9), vec3(0.0, 0.0, 1.0), vec3(0.0, 1.0, 0.0));
    const T = normalize(cross(upRef, nGeo));
    const B = normalize(cross(nGeo, T));

    const bNxy = bTap.ba.mul(2.0).sub(1.0).mul(0.34);
    const sNxy = effSTap.ba.mul(2.0).sub(1.0).mul(0.22);
    const baseNxy = mix(bNxy, sNxy, effMatType).mul(float(1.0).sub(effBevel.mul(0.75)));
    // On +Y top faces, apply band-limited basalt rock cleavage & asymmetric plate joint slopes.
    const topWorldPerturb = vec3(
      dGeoX.mul(0.78).add(grooveSlopeX).mul(topFaceMask),
      float(0.0),
      dGeoZ.mul(0.78).add(grooveSlopeZ).mul(topFaceMask)
    );
    const n = normalize(nGeo.add(T.mul(baseNxy.x)).add(B.mul(baseNxy.y)).add(topWorldPerturb));
    // Normal-variance specular AA (dFdx/dFdy in uniform control flow) suppresses Cam 3 distant roughness shimmer.
    const nDx = dFdx(n);
    const nDy = dFdy(n);
    const nScreenVar = min(dot(nDx, nDx).add(dot(nDy, nDy)).mul(0.36), float(0.42)).mul(topFaceMask);
    const normMapVar = dot(baseNxy, baseNxy).mul(0.38).add(dot(topWorldPerturb, topWorldPerturb).mul(0.26));

    // --- 3. Value-First Calibrated PBR: Fractured Dark Volcanic Basalt vs Forged Machined Blackened Steel ---
    // Basalt top breakup uses multi-scale rock cleavage; steel top breakup uses clean per-plate tone & mill mottle (zero diagonal smears!).
    const topBasaltBreakup = mix(
      float(1.0),
      slabTopTone
        .mul(geoMacroTone)
        .mul(plateTone)
        .mul(mix(float(0.56), float(1.58), basaltHeight))
        .mul(mix(float(1.0), float(0.28), grooveMask))
        .mul(mix(float(1.0), float(1.48), topEdgeWear)),
      topFaceMask
    );
    const topSteelBreakup = mix(
      float(1.0),
      slabTopTone
        .mul(mix(float(0.88), float(1.14), nMacro))
        .mul(plateTone)
        .mul(mix(float(1.0), float(0.24), plateSeam))
        .mul(mix(float(1.0), float(1.45), topEdgeWear)),
      topFaceMask
    );
    // Keep horizontal roofs dark volcanic obsidian overall while preserving tonal separation across ridges and slabs.
    const topCapTone = mix(float(1.0), float(0.22), smoothstep(float(0.42), float(0.84), nGeo.y));

    // Fractured volcanic charcoal-slate basalt (cool dark igneous stone, NEVER warm tan wood!),
    // high matte roughness (0.72..0.98) with subtle chiseled bevel catchlights & top-face cleavage breakup!
    const basaltAlbedoScalar = mix(float(0.008), float(0.044), pow(clamp(cavity, float(0.02), float(1.0)), float(1.05)))
      .mul(mix(float(0.22), float(1.44), bTap.r))
      .mul(mix(float(0.76), float(1.24), macroVar))
      .mul(creviceAO)
      .mul(topCapTone)
      .mul(topBasaltBreakup)
      .mul(mix(float(1.0), float(1.24), effBevel));
    const basaltDiffuse = vec3(basaltAlbedoScalar.mul(0.95), basaltAlbedoScalar.mul(0.965), basaltAlbedoScalar.mul(0.99));
    const basaltF0 = mix(
      vec3(0.042, 0.042, 0.044),
      vec3(0.068, 0.070, 0.076),
      topEdgeWear.mul(0.65)
    );
    const basaltTopRough = clamp(
      bTap.g.add(slabTopRoughDelta).add(plateRoughOff).sub(nMeso.mul(0.22).mul(aaGeoMeso)).sub(topEdgeWear.mul(0.26)).add(grooveMask.mul(0.18)),
      float(0.44),
      float(0.98)
    );
    const basaltRough = mix(mix(bTap.g, basaltTopRough, topFaceMask), float(0.54), effBevel.mul(0.42));

    // Forged machined blackened steel: deep oil-quenched gunmetal with brushed anisotropic specular breakup
    // and crisp machined chamfer highlights contrasting matte volcanic basalt!
    const steelDiffuse = vec3(0.0022, 0.0027, 0.0036)
      .mul(mix(float(0.38), float(1.30), effSTap.r))
      .mul(creviceAO)
      .mul(topCapTone)
      .mul(topSteelBreakup);
    const wornF0 = mix(
      vec3(0.10, 0.12, 0.15)
        .mul(mix(float(0.42), float(1.35), effSTap.r))
        .mul(mix(float(1.0), plateTone.mul(mix(float(0.86), float(1.16), nMacro)).mul(mix(float(1.0), float(0.26), plateSeam)), topFaceMask))
        .mul(topCapTone.mul(0.45).add(0.55)),
      vec3(0.38, 0.42, 0.48).mul(topCapTone.mul(0.35).add(0.65)),
      clamp(effWear.add(topEdgeWear.mul(0.75)), float(0.0), float(1.0))
    );
    const steelTopRough = clamp(
      effSTap.g.add(slabTopRoughDelta.mul(0.60)).add(plateRoughOff.mul(0.75)).add(plateSeam.mul(0.26)).sub(topEdgeWear.mul(0.10)),
      float(0.16),
      float(0.54)
    );
    const steelRough = mix(mix(sTap.g, steelTopRough, topFaceMask), float(0.18), effWear.mul(0.62));

    const diffuseCol = mix(basaltDiffuse, steelDiffuse, effMatType);
    const f0 = mix(basaltF0, wornF0, effMatType);
    const baseRough = mix(basaltRough, steelRough, effMatType);
    const roughness = sqrt(clamp(baseRough.mul(baseRough).add(aaRoughSq).add(normMapVar).add(nScreenVar), float(0.055), float(0.98)));

    // --- 4. Occlusion & Zero Ambient Floor Lift (True 300 m Aerial Abyss Depth Falloff!) ---
    const highCamMask = smoothstep(float(120.0), float(195.0), u.uCamPos.y);
    const floorOccLow = pow(smoothstep(float(-62.0), float(-10.0), p.y), float(1.15));
    // In Cam 3 (high -70 deg overlook at y=236, z=+18), upper stepped cliffs hold dramatic raking chiaroscuro
    // while deep lower abyss tiers plunge progressively into true pitch black (C4 cathedral vertigo!).
    const floorOccHigh = pow(smoothstep(float(-15.0), float(215.0), p.y), float(1.85)).mul(1.25);
    const floorOcc = mix(floorOccLow, floorOccHigh, highCamMask);

    const ao = clamp(cavity.mul(creviceAO), float(0.04), float(1.0));
    const canyonVis = clamp(smoothstep(float(0.08), float(0.42), canyonFace), float(0.0), float(1.0));
    const specSpan = mix(float(52.0), float(115.0), highCamMask);
    const outerSpecMask = mix(
      clamp(canyonVis.mul(smoothstep(specSpan, float(22.5), abs(p.x))), float(0.0), float(1.0)),
      clamp(canyonVis.add(0.35), float(0.0), float(1.0)),
      highCamMask
    );

    // --- 5. Strong Value-First Raking Directional Key Light (Cold Steel -> Warm Sodium-Grey via uKeyCol, Low-Chroma Stone) ---
    const nDotLKey = max(dot(n, u.uKeyDir), float(0.0));
    const rawSpecKey = ggxSpecVec3(n, vDir, u.uKeyDir, roughness, f0).mul(outerSpecMask);
    const specKey = rawSpecKey.div(vec3(1.0).add(rawSpecKey.mul(1.45)));
    const keyCol = u.uKeyCol.mul(u.uKeyInt).mul(floorOcc);
    const directKey = diffuseCol.mul(nDotLKey).add(specKey.mul(0.88)).mul(keyCol).mul(ao);

    const counterDir = normalize(vec3(u.uKeyDir.x.negate(), float(0.28), float(0.30)));
    const nDotLCounter = max(dot(n, counterDir), float(0.0));
    const rawSpecCounter = ggxSpecVec3(n, vDir, counterDir, roughness, f0).mul(outerSpecMask);
    const specCounter = rawSpecCounter.div(vec3(1.0).add(rawSpecCounter.mul(1.45)));
    const counterCol = u.uCounterCol.mul(u.uCounterInt).mul(floorOcc).mul(canyonVis);
    const directCounter = diffuseCol.mul(nDotLCounter).add(specCounter.mul(0.75)).mul(counterCol).mul(ao);

    // Directional canyon-sky sheen strictly on key-side machined blackened steel faces & chamfered bevels.
    // Shadow-side grazing faces drop cleanly to true dark shadow rather than lifting drop_cam1's black floor.
    const rDir = reflect(vDir.negate(), n);
    const steelTopSheenMod = mix(
      float(1.0),
      plateTone
        .mul(mix(float(0.86), float(1.16), nMacro))
        .mul(mix(float(1.0), float(0.24), plateSeam))
        .mul(mix(float(1.0), float(1.42), topEdgeWear)),
      topFaceMask
    );
    const shadowGate = max(
      mix(float(0.18), float(1.0), smoothstep(float(0.02), float(0.42), nDotLKey)),
      topFaceMask
    );
    const steelSkySheen = effMatType
      .mul(smoothstep(float(-0.15), float(0.85), rDir.y.mul(0.55).add(abs(rDir.x).mul(0.45))))
      .mul(effSTap.r.mul(0.62).add(0.14))
      .mul(steelTopSheenMod)
      .mul(shadowGate)
      .mul(float(0.036))
      .mul(u.uKeyInt.mul(0.42))
      .mul(ao)
      .mul(outerSpecMask)
      .mul(floorOcc);
    const steelSheenCol = mix(vec3(0.86, 0.90, 0.96), u.uKeyCol, float(0.65)).mul(steelSkySheen);

    // Subtle upward canyon fill on deep overhangs only (strictly directional, zero floor lift).
    // On tumbling falling boulders in Cam 3 (isFalling * highCamMask), provide subtle chasm-sky bounce
    // so shadowed boulder facets read as solid 3D stone/steel masses rather than black cutouts over the beam.
    const fillDir = normalize(vec3(0.06, -0.82, 0.56));
    const nDotLFill = max(dot(n, fillDir), float(0.0));
    const directFill = diffuseCol.mul(nDotLFill).mul(mix(vec3(0.88, 0.91, 0.96), u.uCounterCol, float(0.50))).mul(u.uFillInt).mul(floorOcc).mul(canyonVis).mul(ao);
    const sYFill = seamYFn(p.x, p.z);
    const nearDatumFill = exp(max(float(0.0), abs(p.y.sub(sYFill)).sub(12.0)).negate().mul(0.055))
      .mul(smoothstep(float(-82.0), float(-64.0), p.z))
      .mul(smoothstep(float(-14.0), float(-28.0), p.z));
    const fallingChasmFill = diffuseCol
      .mul(vec3(0.86, 0.90, 0.98))
      .mul(float(0.85).add(max(dot(n, normalize(vec3(0.0, 0.35, 0.94))), float(0.0)).mul(0.95)))
      .mul(isFalling.mul(highCamMask).mul(nearDatumFill))
      .mul(smoothstep(float(-20.0), float(45.0), p.y))
      .mul(1.35);

    // Crisp grazing catchlight on key-lit chamfered bevels & machined steel edges (shadow-gated against black-floor lift).
    const fresnel = pow(clamp(float(1.0).sub(max(dot(n, vDir), float(0.0))), 0.0, 1.0), float(3.9));
    const bevelRim = fresnel
      .mul(mix(effBevel.mul(0.24), effWear.mul(0.62).add(effSTap.r.mul(0.20)), effMatType))
      .mul(mix(float(0.22), float(1.0), smoothstep(float(0.02), float(0.42), nDotLKey)))
      .mul(float(0.18).add(u.uBeatPulse.mul(0.22)).add(u.uDropPulse.mul(0.16)))
      .mul(ao)
      .mul(outerSpecMask)
      .mul(floorOcc);
    const rimCol = u.uKeyCol.mul(bevelRim);

    // Beat flash on lit edges & chamfers: keeps idle/build/drop4 look intact while cutting drop_cam1's
    // high-drop shadow-side and flat-wall spillover that lifted the black floor.
    const dropWallSuppress = smoothstep(float(0.45), float(0.82), u.uDropEnv);
    const litGate = smoothstep(float(0.10), float(0.45), nDotLKey.add(nDotLCounter.mul(mix(float(0.36), float(0.04), dropWallSuppress))));
    const edgeFresnel = pow(clamp(float(1.0).sub(max(dot(n, vDir), float(0.0))), 0.0, 1.0), mix(float(3.6), float(5.4), dropWallSuppress));
    const slabRim = smoothstep(float(0.43), float(0.495), max(axL, azL))
      .mul(mix(float(0.40), float(0.05), dropWallSuppress));
    const beatEdgeMask = clamp(
      effBevel.mul(1.00)
        .add(effWear.mul(0.68))
        .add(edgeFresnel.mul(mix(float(0.54), float(0.26), dropWallSuppress)))
        .add(slabRim),
      float(0.0),
      float(1.20)
    );
    const beatEdgeRaw = beatEdgeMask
      .mul(litGate)
      .mul(u.uBeatEdgeFlash)
      .mul(canyonVis.mul(0.80).add(0.20))
      .mul(ao.mul(0.70).add(0.30))
      .mul(floorOcc)
      .mul(mix(float(0.38), float(0.16), highCamMask));
    const beatEdgeCap = beatEdgeRaw.div(float(1.0).add(beatEdgeRaw.mul(0.85)));
    const beatEdgeTint = mix(u.uKeyCol, vec3(0.92, 0.96, 1.02), float(0.35));
    const beatEdgeCol = beatEdgeTint.mul(beatEdgeCap);

    // --- 6. Shared Analytical Datum-Intersection Lighting ---
    const matTexR = mix(bTap.r, effSTap.r, effMatType);
    const datumOut = datumLightFn(
      p, n, nGeo, vDir, diffuseCol, f0, roughness, ao, canyonVis, outerSpecMask, effBevel, matTexR, bandIdx, highCamMask, floorOcc
    );

    // Specular-only strobe glint strictly on worn machined chamfers (seizure-clamped in control.js).
    const glint = effWear
      .mul(u.uStrobeFlash)
      .mul(specKey.add(datumOut.specRibbon).add(vec3(fresnel.mul(0.16))))
      .mul(0.55);

    const lit = directKey
      .add(directCounter)
      .add(steelSheenCol)
      .add(directFill)
      .add(fallingChasmFill)
      .add(rimCol)
      .add(beatEdgeCol)
      .add(datumOut.totalCobalt)
      .add(glint);

    // --- 7. Continuous True-Black Atmospheric Extinction (Natural Vertical Aerial Falloff, Zero Harsh Spotlight!) ---
    const distCam = length(p.sub(u.uCamPos));
    const nearSafety = smoothstep(float(10.0), float(28.0), distCam);
    // Gentle distance-based aerial extinction up into the towering black void (proves 300 m height in Cam 0/1/3!).
    const depthAbyss = exp(max(float(0.0), distCam.sub(118.0)).negate().mul(0.0085));
    const outerFadeLo = smoothstep(float(45.0), float(21.5), abs(p.x));
    const outerFadeHi = smoothstep(float(92.0), float(46.0), abs(p.x));
    const outerAbyss = mix(outerFadeLo, outerFadeHi, highCamMask);
    const heightFade = mix(smoothstep(float(255.0), float(130.0), p.y), float(1.0), highCamMask);
    const bottomAbyss = mix(
      pow(smoothstep(float(-58.0), float(-12.0), p.y), float(1.35)),
      pow(smoothstep(float(-35.0), float(70.0), p.y), float(1.75)),
      highCamMask
    );

    const finalRgb = lit.mul(nearSafety).mul(depthAbyss).mul(outerAbyss).mul(heightFade).mul(bottomAbyss);
    const valRgb = vec3(luminance(finalRgb));
    return vec4(mix(finalRgb, valRgb, u.uValueMode), float(1.0));
  });
}

// Unified TSL material for all 5 architectural geometry pools (megaslab, steel spine, cantilever deck,
// rigid multi-slab cluster, and fine cladding). Zero CPU per-slab updates!
export function createSlabMaterial(u, attrs, textures) {
  const seamYFn = makeDatumSeamY(u);
  const shadeFn = makeSurfaceShading(u, seamYFn, textures);

  const aBase = instancedBufferAttribute(attrs.attrBasePos);
  const aScale = instancedBufferAttribute(attrs.attrSlabScale);
  const aMeta = instancedBufferAttribute(attrs.attrSlabMeta);
  const aTrait = instancedBufferAttribute(attrs.attrSlabTrait);
  const aSurfaceMask = attribute("aSurfaceMask", "vec3");

  const vWorldPos = varying(vec3(), "vWorldPos");
  const vWorldNrm = varying(vec3(), "vWorldNrm");
  const vTexUv = varying(vec2(), "vTexUv");
  const vMeta = varying(vec4(), "vMeta");
  const vMatBand = varying(vec3(), "vMatBand");
  const vEdge = varying(vec3(), "vEdge");
  const vLocalXZ = varying(vec2(), "vLocalXZ");

  const mat = new THREE.MeshBasicNodeMaterial();
  mat.name = "GravityLattice_SlabMat";

  mat.positionNode = Fn(() => {
    const rest = aBase;
    const scl = aScale;
    const cavity = aMeta.x;
    const canyonFace = aMeta.y;
    const seed = aMeta.z;
    const pierSign = aMeta.w;

    const matType = aTrait.x;
    const kinRole = aTrait.y;
    const bayLayer = aTrait.z;
    const waveIdx = aTrait.w;

    // Role classification matching geometry.js evaluateSlabTransform() 1:1.
    const isCantilever = kinRole.greaterThan(0.75).and(kinRole.lessThan(1.75));
    const isCantileverRib = kinRole.greaterThan(3.75).and(kinRole.lessThan(4.75));
    const isCluster = kinRole.greaterThan(1.75).and(kinRole.lessThan(2.25));
    const isMovable = isCantilever.or(isCantileverRib).or(isCluster);
    const canCalve = kinRole.greaterThan(1.25).and(kinRole.lessThan(2.25))
      .or(kinRole.greaterThan(4.25));

    // 1. Sub-bass vertical slab shudder (largest near the datum seam, damped away & damped once calved airborne) + subtle lateral tremor.
    const fallScale = computeHeadroomFallScaleTSL(rest.y, seed, waveIdx);
    const rawWaveFall = sampleWave12(waveIdx, u.uWaveFall0, u.uWaveFall1, u.uWaveFall2);
    const rawWaveAngle = sampleWave12(waveIdx, u.uWaveAngle0, u.uWaveAngle1, u.uWaveAngle2);
    const rawWaveLat = sampleWave12(waveIdx, u.uWaveLat0, u.uWaveLat1, u.uWaveLat2);

    const wFall = select(canCalve, rawWaveFall.mul(fallScale), float(0.0));
    const wAngle = select(canCalve, rawWaveAngle, float(0.0));
    const wLat = select(canCalve, rawWaveLat, float(0.0));

    const dyToDatum = abs(rest.y.sub(u.uDatumY));
    const nearSeam = exp(dyToDatum.negate().mul(0.018));
    const attachedMask = float(1.0).sub(smoothstep(float(0.2), float(4.0), wFall));
    const isCladding = kinRole.greaterThan(2.5).and(kinRole.lessThan(3.5));
    const shudderTier = select(isMovable, float(1.0), select(isCladding, float(0.85), float(0.62)));
    const shudderAmp = u.uBassShudderAmp.mul(nearSeam).mul(attachedMask).mul(shudderTier).mul(float(0.45).add(canyonFace.mul(0.55)));
    const bassShudderY = shudderAmp.mul(sin(u.uBassPhase.add(seed.mul(19.3)).add(rest.y.mul(0.17))).sub(0.45));
    const tremor = sin(rest.y.mul(0.22).add(u.uBassPhase).add(seed.mul(19.0)))
      .mul(u.uBassTremor)
      .mul(attachedMask)
      .mul(float(0.14).add(nearSeam.mul(0.16)))
      .mul(canyonFace);

    // 2. Build shear (/vj/shear): bold stepped horizontal cantilever thrust & deep vertical void opening
    //    (tapered smoothly on uppermost crown y > 170 m so Cam 3 upper abyss stays wide open!).
    const bandParity = fract(floor(bayLayer.add(0.5)).mul(0.5)).mul(2.0);
    const bandSign = select(bandParity.lessThan(0.5), float(1.0), float(-1.0));
    const crownTaper = smoothstep(float(220.0), float(160.0), rest.y);
    const shearInwardCant = u.uCantileverMeters.mul(float(0.64).add(fract(seed.mul(5.7)).mul(0.14))).mul(crownTaper);
    const shearInwardClust = u.uCantileverMeters.negate().mul(float(0.14).add(fract(seed.mul(3.1)).mul(0.06)));
    const shearInward = select(
      isCantilever.or(isCantileverRib),
      shearInwardCant,
      select(isCluster, shearInwardClust, float(0.0))
    );
    const shearY = select(
      isCantilever.or(isCantileverRib),
      bandSign.mul(u.uBandVoidGapMeters).mul(1.15),
      select(isCluster, bandSign.negate().mul(u.uBandVoidGapMeters).mul(0.45), float(0.0))
    );

    // 3. Breakdown sub-yield suspension: poised mid-air hover & slow incommensurate drift (zero fall!).
    const hAmp = select(isCluster, float(1.0), select(isCantilever.or(isCantileverRib), float(0.72), float(0.0)));
    const suspInward = u.uSuspendAmount.mul(hAmp).mul(float(3.6).add(fract(seed.mul(7.31)).mul(2.8))).mul(float(0.35).add(crownTaper.mul(0.65)));
    const suspY = u.uSuspendAmount.mul(hAmp).mul(
      sin(u.uSuspendDriftPhase.mul(1.15).add(seed.mul(13.7))).mul(3.0)
        .add(fract(seed.mul(11.3)).sub(0.5).mul(3.6))
    );
    const suspZ = u.uSuspendAmount.mul(hAmp).mul(cos(u.uSuspendDriftPhase.mul(0.85).add(seed.mul(17.9))).mul(1.8));
    const suspTilt = u.uSuspendAmount.mul(hAmp).mul(0.060).mul(sin(u.uSuspendDriftPhase.mul(0.95).add(seed.mul(9.1))));

    // 4. Staggered 12-wave ballistic calving & slow weighty architectural tumble (0.35..1.13 rad/s).
    // Broad asymmetric inward spread breaks symmetrical wall curtains so heavy masses cross into the chasm!

    const crownSightGuard = smoothstep(float(125.0), float(185.0), rest.y);
    const calveInward = wLat.mul(float(7.0).add(fract(seed.mul(17.31)).mul(13.5))).mul(float(1.0).sub(crownSightGuard.mul(0.55)));
    const nearCam = smoothstep(float(-32.0), float(-10.0), rest.z);
    const safeMinX = max(mix(float(2.0), float(12.0), nearCam), crownSightGuard.mul(12.5));
    const maxInward = max(float(0.0), abs(rest.x).sub(safeMinX).sub(scl.x.mul(0.35)));
    const totalInward = max(float(-4.5), min(shearInward.add(suspInward).add(calveInward), maxInward));

    const dx = select(isMovable, pierSign.negate().mul(totalInward), float(0.0)).add(tremor);
    const dy = wFall.negate().add(shearY).add(suspY).add(bassShudderY);
    const dz = sin(seed.mul(29.7)).mul(wLat).mul(3.5).add(suspZ);

    const tumble = wAngle.mul(pierSign);
    const rotX = tumble.mul(float(0.48).add(fract(seed.mul(7.13)).mul(0.42))).add(suspTilt.mul(0.6));
    const rotY = tumble.mul(float(-0.55).add(fract(seed.mul(13.71)).mul(1.10)));
    const rotZ = tumble.mul(0.62).add(suspTilt.mul(pierSign));

    // Off-center internal tumble pivot registered strictly inside each slab's bounding box.
    const pivot = vec3(
      fract(seed.mul(5.3)).sub(0.5).mul(0.24),
      fract(seed.mul(11.1)).sub(0.5).mul(0.24),
      fract(seed.mul(17.9)).sub(0.5).mul(0.24)
    ).mul(scl);
    const localP = positionGeometry.mul(scl).sub(pivot);
    const localRot = rotEuler(localP, rotX, rotY, rotZ).add(pivot);

    // Rotate real world normals through the exact same Euler rotation so falling masses shade identically to towers!
    const scaledNrm = normalize(normalGeometry.div(max(scl, vec3(0.05))));
    const nrmRot = normalize(rotEuler(scaledNrm, rotX, rotY, rotZ));

    const worldP = rest.add(vec3(dx, dy, dz)).add(localRot);
    const bandIdx = clamp(floor(worldP.y.add(40.0).div(30.0)), float(0.0), float(7.0));

    // True physical-meter object-space triplanar UVs: ZERO stretching on undersides, tops, or side walls,
    // and consistent 2.5 m architectural course scale across megaslabs, cantilevers, clusters, and cladding!
    const localMeters = positionGeometry.mul(scl);
    const absN = abs(normalGeometry);
    const isXFace = absN.x.greaterThanEqual(absN.y).and(absN.x.greaterThanEqual(absN.z));
    const isYFace = absN.y.greaterThan(absN.x).and(absN.y.greaterThanEqual(absN.z));
    const rawTriUv = select(
      isXFace,
      vec2(localMeters.z, localMeters.y),
      select(isYFace, vec2(localMeters.x, localMeters.z), vec2(localMeters.x, localMeters.y))
    );
    const uvOff = vec2(fract(seed.mul(13.71)), fract(seed.mul(29.37)));
    const scaledUv = rawTriUv.mul(0.145).add(uvOff);

    const isFalling = smoothstep(float(0.8), float(8.0), wFall);
    vWorldPos.assign(worldP);
    vWorldNrm.assign(nrmRot);
    vTexUv.assign(scaledUv);
    vMeta.assign(vec4(cavity, canyonFace, seed, pierSign));
    vMatBand.assign(vec3(matType, bandIdx, isFalling));
    vEdge.assign(aSurfaceMask);
    vLocalXZ.assign(vec2(positionGeometry.x, positionGeometry.z));
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    // Mix pierSign into slabSeed so opposite towers never share mirrored plate-seam layouts on +Y slab tops.
    const topDecorrelatedSeed = fract(vMeta.z.add(select(vMeta.w.greaterThan(0.0), float(0.3719), float(0.0))));
    return shadeFn(
      vWorldPos,
      vWorldNrm,
      vTexUv,
      vMeta.x,
      vMeta.y,
      topDecorrelatedSeed,
      vLocalXZ,
      vMatBand.x,
      vMatBand.y,
      vMatBand.z,
      vEdge.x,
      vEdge.y,
      vEdge.z
    );
  })();

  return mat;
}

// Angular cleaved stone & blackened steel shards (shear spall + impact rubble field)
// shaded through the EXACT same PBR key light & datum lighting chunk as intact towers!
export function createShardMaterial(u, attrs, textures) {
  const seamYFn = makeDatumSeamY(u);
  const shadeFn = makeSurfaceShading(u, seamYFn, textures);

  const aBase = instancedBufferAttribute(attrs.attrBasePos);
  const aMeta = instancedBufferAttribute(attrs.attrMeta);
  const aKin = instancedBufferAttribute(attrs.attrKin);
  const aSurfaceMask = attribute("aSurfaceMask", "vec3");

  const vWorldPos = varying(vec3(), "vShardPos");
  const vWorldNrm = varying(vec3(), "vShardNrm");
  const vTexUv = varying(vec2(), "vShardUv");
  const vShardInfo = varying(vec4(), "vShardInfo");
  const vEdge = varying(vec3(), "vShardEdge");

  const mat = new THREE.MeshBasicNodeMaterial();
  mat.name = "GravityLattice_ShardMat";

  mat.positionNode = Fn(() => {
    const rest = aBase;
    const canyonFace = aMeta.x;
    const seed = aMeta.y;
    const pierSign = aMeta.z;
    const waveIdx = aMeta.w;

    const sizeScale = aKin.x;
    const spinRate = aKin.y;
    const ejectAngle = aKin.z;
    const roleAndMat = aKin.w;

    const isImpactRubble = roleAndMat.greaterThan(1.5);
    const matType = clamp(select(isImpactRubble, roleAndMat.sub(2.0), roleAndMat), float(0.0), float(1.0));

    const fallScale = computeHeadroomFallScaleTSL(rest.y, seed, waveIdx);
    const wFall = sampleWave12(waveIdx, u.uWaveFall0, u.uWaveFall1, u.uWaveFall2).mul(fallScale);
    const wAngle = sampleWave12(waveIdx, u.uWaveAngle0, u.uWaveAngle1, u.uWaveAngle2);
    const wLat = sampleWave12(waveIdx, u.uWaveLat0, u.uWaveLat1, u.uWaveLat2);
    const wShatter = sampleWave12(waveIdx, u.uWaveShatter0, u.uWaveShatter1, u.uWaveShatter2);

    const visFactor = select(
      isImpactRubble,
      smoothstep(float(0.26), float(0.88), wShatter),
      smoothstep(float(0.04), float(0.24), wShatter)
    );
    const effScale = sizeScale.mul(visFactor);

    const scatterR = select(
      isImpactRubble,
      float(2.8).add(fract(seed.mul(23.1)).mul(6.4)).mul(visFactor),
      float(2.2).add(fract(seed.mul(19.7)).mul(4.5)).mul(wLat)
    );
    const rawInward = wLat.mul(float(7.0).add(fract(seed.mul(13.9)).mul(6.5)))
      .add(abs(cos(ejectAngle)).mul(scatterR).mul(0.55));
    const nearCam = smoothstep(float(-30.0), float(-8.0), rest.z);
    const safeMinX = mix(float(6.5), float(13.0), nearCam);
    const clampedInward = min(rawInward, max(float(0.0), abs(rest.x).sub(safeMinX)));

    const bounceY = select(
      isImpactRubble,
      sin(clamp(wShatter, float(0.0), float(1.0)).mul(3.14159265)).mul(3.8).mul(fract(seed.mul(7.7))),
      float(0.0)
    );
    const dx = pierSign.negate().mul(clampedInward).add(cos(ejectAngle).mul(scatterR).mul(0.35));
    const dy = wFall.negate().add(bounceY).sub(select(isImpactRubble, float(0.0), wLat.mul(3.5)));
    const dz = sin(ejectAngle).mul(scatterR);

    const tumble = wAngle.mul(spinRate).mul(1.45).mul(pierSign);
    const rotX = tumble.mul(1.05);
    const rotY = tumble.mul(0.85).add(ejectAngle);
    const rotZ = tumble.mul(1.25);

    const localScaled = positionGeometry.mul(vec3(effScale.mul(0.78), effScale.mul(1.18), effScale.mul(0.72)));
    const localRot = rotEuler(localScaled, rotX, rotY, rotZ);
    const nrmRot = normalize(rotEuler(normalGeometry, rotX, rotY, rotZ));

    const worldP = rest.add(vec3(dx, dy, dz)).add(localRot);
    const bandIdx = clamp(floor(worldP.y.add(40.0).div(30.0)), float(0.0), float(7.0));
    const shardUv = uv().mul(0.75).add(vec2(fract(seed.mul(19.1)), fract(seed.mul(31.7))));

    vWorldPos.assign(worldP);
    vWorldNrm.assign(nrmRot);
    vTexUv.assign(shardUv);
    vShardInfo.assign(vec4(canyonFace, matType, bandIdx, visFactor));
    vEdge.assign(aSurfaceMask);
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    // Identical basalt/steel PBR shader and lighting as towers (cavity 0.85 so lit stone & steel read solidly!).
    return shadeFn(
      vWorldPos,
      vWorldNrm,
      vTexUv,
      float(0.85),
      vShardInfo.x,
      vShardInfo.w,
      vec2(0.0, 0.0),
      vShardInfo.y,
      vShardInfo.z,
      vShardInfo.w,
      vEdge.x,
      vEdge.y,
      vEdge.z
    );
  })();

  return mat;
}

const stepScale = Fn(([x]) => select(x.greaterThan(0.01), float(1.0), float(0.0)));

// Datum-lit chasm dust: completely dark outside the cobalt datum plane,
// illuminated strictly where the living cobalt datum sheet intersects active calving/rubble plumes!
export function createDustMaterial(u, attrs) {
  const seamYFn = makeDatumSeamY(u);

  const aBase = instancedBufferAttribute(attrs.attrBasePos);
  const aMeta = instancedBufferAttribute(attrs.attrMeta); // [seed, pierSign, waveIdx, radius]

  const vWorldPos = varying(vec3(), "vDustPos");
  const vUv = varying(vec2(), "vDustUv");
  const vDustVis = varying(float(), "vDustVis");

  const mat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    side: THREE.DoubleSide,
  });
  mat.name = "GravityLattice_DustMat";

  mat.positionNode = Fn(() => {
    const rest = aBase;
    const seed = aMeta.x;
    const pierSign = aMeta.y;
    const waveIdx = aMeta.z;
    const radius = aMeta.w;

    const fallScale = computeHeadroomFallScaleTSL(rest.y, seed, waveIdx);
    const wFall = sampleWave12(waveIdx, u.uWaveFall0, u.uWaveFall1, u.uWaveFall2).mul(fallScale);
    const wLat = sampleWave12(waveIdx, u.uWaveLat0, u.uWaveLat1, u.uWaveLat2);
    const wShatter = sampleWave12(waveIdx, u.uWaveShatter0, u.uWaveShatter1, u.uWaveShatter2);

    const release = clamp(wShatter.mul(0.95).add(wFall.div(120.0).mul(0.70)).add(u.uDustExcitation.mul(0.45)).add(u.uBassDustLift.mul(0.95)), float(0.0), float(1.35));

    const driftX = pierSign.negate().mul(wLat.mul(float(7.5).add(fract(seed.mul(13.7)).mul(8.5))).add(release.mul(3.5)));
    const bassLiftY = u.uBassDustLift.mul(float(2.2).add(fract(seed.mul(9.7)).mul(4.8))).mul(exp(abs(rest.y.sub(u.uDatumY)).negate().mul(0.032)));
    const driftY = wFall.mul(0.82).negate().add(sin(u.uDriftPhase.mul(0.9).add(seed.mul(21.0))).mul(2.2)).add(bassLiftY);
    const driftZ = cos(u.uDriftPhase.mul(0.7).add(seed.mul(17.0))).mul(3.0);

    const center = rest.add(vec3(driftX, driftY, driftZ));

    // Strictly gated to the live datum plane volume (supports breakdown twin-split sheets & bass beam lift!).
    const sY = seamYFn(center.x, center.z);
    const splitHalf = u.uDatumSplitWidth.mul(0.38).mul(u.uDatumSplitFrac.mul(0.75).add(0.25));
    const dyUnified = max(float(0.0), abs(center.y.sub(sY)).sub(splitHalf));
    const dyTwin = min(abs(center.y.sub(sY.add(splitHalf))), abs(center.y.sub(sY.sub(splitHalf))));
    const dyBeam = mix(dyUnified, dyTwin, u.uDatumSplitFrac);

    const beamRange = float(3.2).add(u.uDatumSplitWidth.mul(0.45)).add(u.uBassDustLift.mul(12.0));
    const inBeam = smoothstep(beamRange, float(0.0), dyBeam);
    const zBeamGate = smoothstep(float(-92.0), float(-74.0), center.z).mul(smoothstep(float(-10.0), float(-22.0), center.z));
    const xGate = smoothstep(float(25.0), float(16.0), abs(center.x));
    const gate = inBeam.mul(zBeamGate).mul(xGate);

    const effRadius = radius.mul(float(0.75).add(u.uBassDustLift.mul(1.15))).mul(smoothstep(float(0.08), float(0.32), release)).mul(stepScale(gate));
    const worldP = center
      .add(u.uCamRight.mul(positionGeometry.x.mul(effRadius)))
      .add(u.uCamUp.mul(positionGeometry.y.mul(effRadius)));

    vWorldPos.assign(worldP);
    vUv.assign(uv());
    vDustVis.assign(release.mul(gate));
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    const p = vWorldPos;
    const centered = vUv.sub(0.5).mul(2.0);
    const r2 = dot(centered, centered);
    // Crisp, whisper-fine mineral micro-mist strictly sliced by the razor datum plane (ZERO floating blue blobs!).
    const wispLo = mix(float(0.45), float(0.26), u.uBassDustLift);
    const wisp = smoothstep(wispLo, float(0.90), valueNoise3(p.mul(0.45)));
    const puff = exp(r2.negate().mul(3.4)).mul(smoothstep(float(1.0), float(0.18), r2)).mul(wisp);

    // Tight datum-sheet intersection (widens smoothly when bass lifts dust inside the beam).
    const sY = seamYFn(p.x, p.z);
    const splitHalf = u.uDatumSplitWidth.mul(0.38).mul(u.uDatumSplitFrac.mul(0.75).add(0.25));
    const dyUnified = max(float(0.0), abs(p.y.sub(sY)).sub(splitHalf));
    const dyTwin = min(abs(p.y.sub(sY.add(splitHalf))), abs(p.y.sub(sY.sub(splitHalf))));
    const dyBand = mix(dyUnified, dyTwin, u.uDatumSplitFrac);

    const beamThick = float(0.68).add(u.uBassDustLift.mul(6.5));
    const beamLight = exp(dyBand.mul(dyBand).negate().div(beamThick.mul(beamThick)));
    const zTight = smoothstep(float(12.0).add(u.uBassDustLift.mul(32.0)), float(2.0), abs(p.z.add(mix(float(30.0), float(44.0), u.uBassDustLift))));

    const distCam = length(p.sub(u.uCamPos));
    const nearFade = smoothstep(float(22.0), float(42.0), distCam);
    const farFade = exp(max(float(0.0), distCam.sub(135.0)).negate().mul(0.014));
    const highCamDustFade = float(1.0).sub(smoothstep(float(120.0), float(195.0), u.uCamPos.y));

    const energy = puff.mul(beamLight).mul(zTight).mul(vDustVis).mul(nearFade).mul(farFade).mul(highCamDustFade).mul(u.uDatumGlow).mul(float(0.24).add(u.uBassDustLift.mul(1.65)));
    const rawRgb = u.uCobaltRgb.mul(energy);
    const rawPeak = max(rawRgb.x, max(rawRgb.y, rawRgb.z));
    const rgb = rawRgb.div(float(1.0).add(rawPeak.mul(0.35)));
    const valRgb = vec3(luminance(rgb));
    return vec4(mix(rgb, valRgb, u.uValueMode), float(1.0));
  })();

  return mat;
}

// Living modulated tectonic datum interference/scan sheet material:
//   - Idle: breathing optical interference wave + sweeping scan pulse + glowing cliff-bite flares (never a plain line!)
//   - Build: intensified interference tension & widened energized shear plane
//   - Breakdown: splits dramatically into a dimmed, gently flickering twin parallel interference sheet
//   - Drop: bright seismic surge across primary + deep echo + horizontal abyss scan sheet (Cam 3 anchor!)
export function createDatumMaterial(u) {
  const seamYFn = makeDatumSeamY(u);
  const aRole = attribute("aDatumRole", "float");

  const vWorldPos = varying(vec3(), "vDatumWorld");
  const vLocalY = varying(float(), "vDatumLocalY");
  const vLocalZ = varying(float(), "vDatumLocalZ");
  const vRole = varying(float(), "vDatumRole");

  const mat = new THREE.MeshBasicNodeMaterial({
    side: THREE.DoubleSide,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
  });
  mat.name = "GravityLattice_DatumMat";

  mat.positionNode = Fn(() => {
    const pos = positionGeometry;
    const sY = seamYFn(pos.x, pos.z);
    const isHorizSlice = aRole.greaterThan(0.75);
    const localY = select(isHorizSlice, float(0.0), pos.y);
    const worldP = vec3(pos.x, sY.add(localY), pos.z);

    vWorldPos.assign(worldP);
    vLocalY.assign(localY);
    vLocalZ.assign(pos.z.add(46.0)); // centered on z = -46 m directly along Cam 3's steep abyss sightline
    vRole.assign(aRole);
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    const p = vWorldPos;
    const isHorizSlice = vRole.greaterThan(0.75);
    const isEchoSlice = vRole.greaterThan(0.25).and(vRole.lessThan(0.75));
    const vDir = normalize(u.uCamPos.sub(p));

    // Pixel-footprint-clamped strand width (>= 1.5 px) thickened smoothly by glow & bass.
    const physHalfW = float(0.072).mul(u.uDatumStrandThick);
    const pxY = max(fwidth(vLocalY), float(0.006));
    const effHalfW = max(physHalfW, pxY.mul(0.95));
    const energyConserv = pow(clamp(physHalfW.div(effHalfW), float(0.22), float(1.0)), float(0.80));

    // Living striated multi-strand cobalt standing-wave membrane in ALL states (P3 focal character!):
    // - Smoothly wall-tapered standing wave filaments weave & pulse in idle/build
    // - Violently expand with surging harmonic plasma strands as collapsing monoliths crash through on drop/strip
    // - Split wide apart into dimmed twin flickering membranes in breakdown (zero hard quad edges!).
    const xAbs = abs(p.x);
    const spanNorm = clamp(p.x.div(21.0), float(-1.0), float(1.0));
    const bowEnv = max(float(0.0), float(1.0).sub(spanNorm.mul(spanNorm)));
    const vertEdgeFeather = smoothstep(float(4.8), float(2.8), abs(vLocalY));

    const splitHalf = u.uDatumSplitWidth.mul(0.36).mul(u.uDatumSplitFrac.mul(0.75).add(0.25));
    const strandSpread = bowEnv.mul(
      float(0.75).mul(mix(float(0.72), float(1.42), clamp(u.uDatumStrandThick.sub(0.52).mul(0.65), float(0.0), float(1.0))))
        .add(u.uDatumRippleAmp.mul(0.70))
        .add(u.uDropEnv.mul(1.25))
        .add(u.uDropPulse.mul(0.95))
    );
    const strandA = sin(p.x.mul(0.22).add(u.uDatumScanPhase.mul(1.85))).mul(strandSpread);
    const strandB = cos(p.x.mul(0.31).sub(u.uDatumScanPhase.mul(1.45))).mul(strandSpread.mul(0.85));

    const dMain = abs(vLocalY);
    const dStrA = abs(vLocalY.sub(strandA));
    const dStrB = abs(vLocalY.sub(strandB));
    const unifiedCore = exp(dMain.negate().div(effHalfW.mul(1.15))).mul(energyConserv)
      .add(exp(dStrA.negate().div(effHalfW.mul(1.45))).mul(0.68).mul(energyConserv))
      .add(exp(dStrB.negate().div(effHalfW.mul(1.45))).mul(0.52).mul(energyConserv));

    const dTwinA = abs(vLocalY.sub(splitHalf).sub(strandA.mul(0.35)));
    const dTwinB = abs(vLocalY.add(splitHalf).add(strandB.mul(0.35)));
    const dTwin = min(dTwinA, dTwinB);
    const twinCore = exp(dTwinA.negate().div(effHalfW.mul(1.05))).add(exp(dTwinB.negate().div(effHalfW.mul(1.05))))
      .mul(energyConserv).mul(0.88);

    // Subtle feathered energy membrane strictly inside the center gap between filaments (zero wall clipping!).
    const centerGapOnly = smoothstep(float(17.0), float(9.5), xAbs);
    const betweenSplit = smoothstep(splitHalf.add(0.08), splitHalf.sub(0.25), abs(vLocalY)).mul(vertEdgeFeather).mul(centerGapOnly);
    const splitInterf = betweenSplit
      .mul(float(0.10).add(sin(p.x.mul(0.95).add(u.uDatumScanPhase.mul(2.4))).mul(0.05)))
      .mul(u.uDatumSplitFrac);

    const coreSignal = mix(unifiedCore, twinCore, u.uDatumSplitFrac).add(splitInterf).mul(vertEdgeFeather);
    const haloDist = mix(min(dMain, min(dStrA, dStrB)), dTwin, u.uDatumSplitFrac);
    const haloMult = float(7.0).add(u.uGlowDrive.mul(3.4)).add(u.uBassDrive.mul(2.4));
    const haloAmp = float(0.28).add(u.uGlowDrive.mul(0.26)).add(u.uBassDrive.mul(0.20));
    const tightHalo = exp(haloDist.negate().div(effHalfW.mul(haloMult))).mul(haloAmp).mul(energyConserv).mul(vertEdgeFeather);

    // Living longitudinal energy waves + fast beat pulse racing outward along the datum seam!
    const pulseWaveA = exp(abs(fract(p.x.mul(0.024).sub(u.uDatumScanPhase.mul(0.24))).sub(0.5)).negate().mul(6.0));
    const pulseWaveB = exp(abs(fract(p.x.mul(0.036).add(u.uDatumScanPhase.mul(0.16))).sub(0.5)).negate().mul(8.5));
    const beatPulseX = fract(u.uBeatWavePhase).mul(23.5);
    const beatWaveCrest = exp(pow(xAbs.sub(beatPulseX).div(3.8), float(2.0)).negate()).mul(u.uBeatPulse).mul(1.85);
    const breathMod = float(0.56)
      .add(sin(p.x.mul(0.24).add(u.uDatumScanPhase.mul(1.75))).mul(0.24))
      .add(pulseWaveA.mul(1.25))
      .add(pulseWaveB.mul(0.60))
      .add(beatWaveCrest)
      .add(u.uBeatPulse.mul(0.45));

    // Smooth feathering inside open chasm for low cams; fully off on steep Cam 3 overlook so Role 0 never leaks below Role 1.
    const highCamMask = smoothstep(float(120.0), float(195.0), u.uCamPos.y);
    const spanMask = smoothstep(float(22.2), float(16.2), xAbs);
    const wallBite = exp(abs(xAbs.sub(20.2)).negate().mul(0.38)).mul(1.15).add(1.0);

    const echoGain = select(isEchoSlice, float(0.0), float(1.0));
    const vertAngleMask = smoothstep(float(0.76), float(0.42), vDir.y).mul(float(1.0).sub(highCamMask));
    const vertEnergy = coreSignal.add(tightHalo).mul(spanMask).mul(wallBite).mul(breathMod).mul(echoGain).mul(vertAngleMask);

    // Organic C1/C2 compact-support multi-strand cobalt abyss seam for Cam 3:
    // - Analytically adapts chasm clearance width xClear to overhanging cantilevers & suspended slabs so dark overhangs
    //   never razor-clip the glow into a hard block or jagged lower edge.
    // - Uses cubic smoothstep (C2 compact support: f=f'=f''=0) well inside both mesh borders (|x|<=27, vLocalZ in [-40,+28])
    //   so post-bloom sRGB falls strictly below 1/255 before any polygon edge.
    // - Replaces C0 min() distance kinks with C^inf sums of smooth Gaussians inside an elliptical halo envelope.
    const steepDownAngle = smoothstep(float(0.66), float(0.86), vDir.y).mul(highCamMask);
    const xClear = clamp(
      float(19.6).sub(u.uCantileverMeters.mul(0.52)).sub(u.uSuspendAmount.mul(2.8)),
      float(10.0),
      float(19.6)
    );
    const xNorm = clamp(xAbs.div(xClear), float(0.0), float(1.0));
    const xSm = float(1.0).sub(xNorm.mul(xNorm).mul(float(3.0).sub(xNorm.mul(2.0))));

    // Core filaments span cleanly across the chasm aperture inside the wider soft Gaussian aura so
    // idle_cam3 and breakdown_cam3 read from above as a chasm-spanning living seam (not a dim pinched dot)
    // while keeping C2 compact support well inside mesh & cliff borders.
    const xCoreNorm = clamp(xAbs.div(xClear.mul(0.90)), float(0.0), float(1.0));
    const xCoreSm = float(1.0).sub(xCoreNorm.mul(xCoreNorm).mul(float(3.0).sub(xCoreNorm.mul(2.0))));
    const xCoreCompact = xCoreSm.mul(xCoreSm);

    // Keep elliptical aura well-proportioned (landscape aspect) across every state strictly inside vLocalZ in [-40, +28].
    const zClear = clamp(
      max(xClear.mul(1.08), float(16.5).mul(u.uDatumSplitFrac)),
      float(12.2),
      float(21.5)
    );
    const zNorm = clamp(abs(vLocalZ).div(zClear), float(0.0), float(1.0));
    const zSm = float(1.0).sub(zNorm.mul(zNorm).mul(float(3.0).sub(zNorm.mul(2.0))));

    const rEllip = clamp(length(vec2(xNorm, zNorm)), float(0.0), float(1.0));
    const rSm = float(1.0).sub(rEllip.mul(rEllip).mul(float(3.0).sub(rEllip.mul(2.0))));
    // C1 compact support (rSm^2 -> f=f'=0 strictly inside mesh borders) with gentle horizontal Gaussian falloff.
    const rCompact = rSm.mul(rSm).mul(exp(xNorm.mul(xNorm).mul(-1.05)));
    const auraNarrowScale = clamp(xClear.div(18.5), float(0.36), float(1.0));

    // Singularity-free, Nyquist-safe living strands:
    // - Smooth radial damping near x=0 merges strands into one monotonic focal spine (eliminates the internal eye/glyph!).
    // - Harmonic side-strands weave gracefully along the flanking chasm span below Cam 3 Nyquist frequency.
    // - Breakdown twin-split keeps clear dark interference trough (~40 px span across ~140 px seam) with subtle shimmer bridge.
    const zSplit = splitHalf.mul(2.40).mul(float(0.68).add(xCoreSm.mul(0.32)));
    const xCenterDamp = smoothstep(float(0.0), float(5.5), xAbs);
    const zSpread = xCenterDamp.mul(xCoreSm).mul(float(1.25).add(u.uDropEnv.mul(1.55)).add(u.uDatumRippleAmp.mul(0.65)));
    const zStrA = sin(p.x.mul(0.15).add(u.uDatumScanPhase.mul(1.55))).mul(zSpread);
    const zStrB = cos(p.x.mul(0.21).sub(u.uDatumScanPhase.mul(1.20))).mul(zSpread.mul(0.78));

    const dZUnified = abs(vLocalZ);
    const dZStrA = abs(vLocalZ.sub(zStrA));
    const dZStrB = abs(vLocalZ.sub(zStrB));
    const dZTwinA = abs(vLocalZ.sub(zSplit));
    const dZTwinB = abs(vLocalZ.add(zSplit));

    // Band-limit horizontal filament width well below Cam 3 Nyquist (>= 3 px sigma) to eliminate aliased internal strokes.
    const pxZ = max(fwidth(vLocalZ), float(0.015));
    const effZW = max(float(0.56), pxZ.mul(2.35));
    const zCons = pow(clamp(float(0.56).div(effZW), float(0.45), float(1.0)), float(0.45));

    const wCore = effZW.mul(1.12).mul(mix(float(1.0), u.uDatumStrandThick, float(0.32)));
    const wStr = wCore.mul(1.55);
    const tU0 = dZUnified.div(wCore);
    const tUA = dZStrA.div(wStr);
    const tUB = dZStrB.div(wStr);
    const zCoreUnified = exp(tU0.mul(tU0).negate())
      .add(exp(tUA.mul(tUA).negate()).mul(0.44))
      .add(exp(tUB.mul(tUB).negate()).mul(0.34));

    const aU0 = dZUnified.div(3.4);
    const aUA = dZStrA.div(4.2);
    const aUB = dZStrB.div(4.2);
    const aWide = dZUnified.div(8.2);
    const zAuraUnified = exp(aU0.mul(aU0).negate()).mul(0.125)
      .add(exp(aUA.mul(aUA).negate()).mul(0.06))
      .add(exp(aUB.mul(aUB).negate()).mul(0.048))
      .add(exp(aWide.mul(aWide).negate()).mul(0.040));

    const wTwin = wCore.mul(1.08);
    const tTA = dZTwinA.div(wTwin);
    const tTB = dZTwinB.div(wTwin);
    const zCoreTwin = exp(tTA.mul(tTA).negate()).add(exp(tTB.mul(tTB).negate())).mul(0.98);

    const aTA1 = dZTwinA.div(1.65);
    const aTB1 = dZTwinB.div(1.65);
    const aTA2 = dZTwinA.div(4.0);
    const aTB2 = dZTwinB.div(4.0);
    const zAuraTwin = exp(aTA1.mul(aTA1).negate()).add(exp(aTB1.mul(aTB1).negate())).mul(0.088)
      .add(exp(aTA2.mul(aTA2).negate()).add(exp(aTB2.mul(aTB2).negate())).mul(0.020));

    // C^inf smooth periodic traveling scan waves (replaces C0 abs(fract()-0.5) cusps on overhead seam).
    const hScanA = pow(float(0.5).add(cos(p.x.mul(0.20).sub(u.uDatumScanPhase.mul(1.75))).mul(0.5)), float(3.0));
    const hScanB = pow(float(0.5).add(cos(p.x.mul(0.29).add(u.uDatumScanPhase.mul(1.25))).mul(0.5)), float(3.0));
    const horizBreath = float(0.62)
      .add(sin(p.x.mul(0.16).add(u.uDatumScanPhase.mul(1.40))).mul(0.16))
      .add(hScanA.mul(0.95))
      .add(hScanB.mul(0.45))
      .add(beatWaveCrest.mul(0.35))
      .add(u.uBeatPulse.mul(0.18));
    const zCore = mix(zCoreUnified, zCoreTwin, u.uDatumSplitFrac).mul(xCoreCompact).mul(rCompact);
    const zAura = mix(zAuraUnified, zAuraTwin, u.uDatumSplitFrac).mul(rCompact).mul(auraNarrowScale);
    const horizEnergy = zCore.add(zAura)
      .mul(zCons)
      .mul(horizBreath)
      .mul(steepDownAngle)
      .mul(1.75);

    const distCam = length(p.sub(u.uCamPos));
    const camDistFade = exp(max(float(0.0), distCam.sub(320.0)).negate().mul(0.0035));
    // Decouple overhead core visibility from low-cam dimness (respecting faint glow=0) while soft-capping stacked drive.
    const glowActiveGate = smoothstep(float(0.16), float(0.75), u.uDatumCoreGain);
    const overheadBoost = mix(
      float(1.85),
      float(1.20).mul(float(0.68).add(u.uDatumFlicker.mul(0.32))),
      u.uDatumSplitFrac
    ).mul(glowActiveGate);
    const boostedCoreGain = u.uDatumCoreGain.add(overheadBoost);
    const horizCoreGain = boostedCoreGain.div(float(1.0).add(max(float(0.0), boostedCoreGain.sub(3.0)).mul(0.30)));
    const totalEnergy = select(isHorizSlice, horizEnergy.mul(horizCoreGain), vertEnergy.mul(u.uDatumCoreGain)).mul(camDistFade);

    // Scalar chromaticity-preserving shoulder keeps beam highlights strictly inside OKLCH 245..285 at both glow=0 and glow=1!
    const rawRgb = u.uCobaltRgb.mul(totalEnergy);
    const rawPeak = max(rawRgb.x, max(rawRgb.y, rawRgb.z));
    const rgb = rawRgb.div(float(1.0).add(rawPeak.mul(0.12)));
    const valRgb = vec3(luminance(rgb));
    return vec4(mix(rgb, valRgb, u.uValueMode), float(1.0));
  })();

  return mat;
}

