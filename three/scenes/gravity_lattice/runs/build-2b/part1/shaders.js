// WebGPU TSL shader system for Gravity Lattice:
// - Physically calibrated honed/fractured basalt (dielectric F0 0.04) vs blackened brushed steel (metalness 0.92, worn chamfers)
// - Analytic closest-point datum ribbon area lighting + lagging stratum wake + raking key light
// - Shader-level AA: fwidth geometric specular roughness clamping, Nyquist procedural fade, >=1.5px footprint-clamped datum
// - Causal GPU collapse kinematics (zero per-slab CPU loops), cleaved basalt shards, and beam-only dust plumes
// - Clean value-pass switch (linear greyscale, no bloom, no grade)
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

// Deterministic 3D value noise (zero texture fetches, Nyquist-faded at fragment stage).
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

// Physically-based Cook-Torrance GGX specular BRDF with colored F0 (for dielectric basalt & metallic blackened steel).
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
  // Rough-surface Fresnel attenuation (Lagarde): rough basalt & brushed steel never turn into glossy mirrors at grazing angles!
  const fresnelMax = max(vec3(float(1.0).sub(roughness.mul(0.75))), f0);
  const F = f0.add(fresnelMax.sub(f0).mul(fPow));
  const denom = nDotV.mul(nDotL).mul(4.0).add(0.001);
  return F.mul(D.mul(G).div(denom).mul(nDotL));
});

export function createSceneUniforms(valueMode = false) {
  return {
    uDatumY: uniform(37.0),
    uDatumTilt: uniform(0.0),
    uDatumRippleAmp: uniform(0.15),
    uDatumRippleFreq: uniform(1.0),
    uDatumSplitWidth: uniform(0.25),
    uDatumGlow: uniform(2.2),
    uDatumCoreGain: uniform(2.4),
    uDatumWakeY: uniform(37.0),
    uDatumWakeStrength: uniform(0.3),
    uCobaltRgb: uniform(new THREE.Vector3(0.112, 0.196, 1.42)),

    uKeyDir: uniform(new THREE.Vector3(-0.86, 0.34, 0.38)),
    uKeyInt: uniform(2.4),
    uCounterInt: uniform(0.42),
    uFillInt: uniform(0.04),

    uShearMeters: uniform(1.4),
    uShearLift: uniform(0.4),
    uBassTremor: uniform(0.0),
    uCollapse: uniform(0.0),
    uDropPulse: uniform(0.0),
    uDropEnv: uniform(0.0),
    uShockEnv: uniform(0.0),
    uStrobeFlash: uniform(0.0),
    uBuildTension: uniform(0.0),
    uBreakdownPoise: uniform(0.0),
    uBeatPulse: uniform(0.0),
    uDriftPhase: uniform(0.0),
    uSimTime: uniform(0.0),

    uWave0: uniform(new THREE.Vector4(99.0, 0.0, 37.0, 0.0)),
    uWave1: uniform(new THREE.Vector4(99.0, 0.0, 37.0, 0.0)),
    uBandFall0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uBandFall1: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uBandWake0: uniform(new THREE.Vector4(0, 0, 0, 0)),
    uBandWake1: uniform(new THREE.Vector4(0, 0, 0, 0)),

    uCamPos: uniform(new THREE.Vector3(0, -64, 48)),
    uCamRight: uniform(new THREE.Vector3(1, 0, 0)),
    uCamUp: uniform(new THREE.Vector3(0, 1, 0)),
    uValueMode: uniform(valueMode ? 1.0 : 0.0),
  };
}

// Compute live warped datum height at world (x, z).
// Keeps the datum rectilinear & architectural: razor-tight micro-seismic ripple (+-0.08 m), never cartoon waves!
function makeDatumSeamY(u) {
  return Fn(([x, z]) => {
    const wave = sin(x.mul(0.32).mul(u.uDatumRippleFreq).add(u.uDriftPhase.mul(2.4)))
      .mul(cos(z.mul(0.09).sub(u.uDriftPhase.mul(1.2))))
      .mul(u.uDatumRippleAmp)
      .mul(0.085);
    return u.uDatumY.add(u.uDatumTilt.mul(x).mul(0.38)).add(wave);
  });
}

// Shared PBR basalt + blackened steel shading using hardware-mipmapped anisotropic DataTextures,
// analytic closest-point datum ribbon light, geometric specular AA, and zero ambient floor lift.
function makeSurfaceShading(u, seamYFn, textures) {
  const basaltTexNode = texture(textures.basalt);
  const steelTexNode = texture(textures.steel);

  return Fn(([p, nGeoRaw, texUv, cavity, canyonFace, matType, fracAmt, bandIdx, isBevel, creviceAO, edgeWear]) => {
    const nGeo = normalize(nGeoRaw);
    const vDir = normalize(u.uCamPos.sub(p));

    // --- 1. Geometric Specular AA (fwidth normal variance clamping prevents single-pixel bevel shimmer) ---
    const dndu = dFdx(nGeo);
    const dndv = dFdy(nGeo);
    const geoVar = dot(dndu, dndu).add(dot(dndv, dndv));
    const aaRoughSq = min(geoVar.mul(0.55), float(0.36));

    // --- 2. Hardware-Mipmapped 8x Anisotropic PBR Textures (Worley Cleaved Basalt & Directional Brushed Steel) ---
    // Single hardware tap per material gives crisp strata, fracture cracks, brushed grain, and machined seams
    // from 10 m (Shot 2) to 200 m (Shot 0/3) with automatic hardware Nyquist filtering and zero shader noise cost!
    const bTap = basaltTexNode.sample(texUv);
    const sTap = steelTexNode.sample(texUv);

    // Subtle macro world-space variation so adjacent cathedral piers vary organically in quarry tone.
    const macroVar = valueNoise3(p.mul(0.055));

    const underDamp = smoothstep(float(-0.88), float(-0.20), nGeo.y);
    const effBevel = isBevel.mul(mix(float(0.45), float(1.0), underDamp));
    const effWear = edgeWear.mul(mix(float(0.45), float(1.0), underDamp));

    // Orthonormal tangent basis (T, B, nGeo) for crisp Sobel normal-map relief on every slab and tumbled shard!
    const upRef = select(abs(nGeo.y).greaterThan(0.9), vec3(0.0, 0.0, 1.0), vec3(0.0, 1.0, 0.0));
    const T = normalize(cross(upRef, nGeo));
    const B = normalize(cross(nGeo, T));

    const bNxy = bTap.ba.mul(2.0).sub(1.0).mul(0.50);
    const sNxy = sTap.ba.mul(2.0).sub(1.0).mul(0.32);
    const nxy = mix(bNxy, sNxy, matType).mul(float(1.0).sub(effBevel.mul(0.75)));
    const n = normalize(nGeo.add(T.mul(nxy.x)).add(B.mul(nxy.y)));

    // Toksvig normal-map variance roughness coupling eliminates sawtooth specular edges and crevice sparkles!
    const normMapVar = dot(nxy, nxy).mul(0.34);

    // --- 3. Physically Calibrated Material Parameters: Cleaved Basalt vs Forged Blackened Steel ---
    // Strong weathered top-cap darkening so horizontal caps in Shot 3 stay dark volcanic slate, never pale grey!
    const topCapDarken = mix(float(1.0), float(0.24), smoothstep(float(0.38), float(0.86), nGeo.y));

    // Honed / Fractured Basalt: dielectric F0=0.04, bold stratified volcanic stone albedo from basaltTex.r, matte roughness 0.48..0.96.
    const basaltAlbedoScalar = mix(float(0.008), float(0.042), pow(cavity, float(1.06)))
      .mul(mix(float(0.34), float(1.32), bTap.r))
      .mul(mix(float(0.76), float(1.24), macroVar))
      .mul(creviceAO)
      .mul(topCapDarken)
      .mul(mix(float(1.0), float(1.12), effBevel));
    const basaltDiffuse = vec3(basaltAlbedoScalar.mul(0.96), basaltAlbedoScalar.mul(0.98), basaltAlbedoScalar.mul(1.02));
    const basaltF0 = vec3(0.04, 0.04, 0.04);
    const basaltRough = mix(bTap.g, float(0.46), effBevel.mul(0.55));

    // Blackened Brushed Steel: genuinely dark oil-quenched gunmetal F0 (0.09..0.14 on faces) with burnished worn chamfers (0.34..0.42).
    // Keeps flat steel faces richly textured dark metal instead of slick glossy silver-blue mirror panels!
    const steelDiffuse = vec3(0.0022, 0.0025, 0.0030).mul(mix(float(0.45), float(1.25), sTap.r)).mul(creviceAO).mul(topCapDarken);
    const wornF0 = mix(
      vec3(0.09, 0.105, 0.135).mul(mix(float(0.45), float(1.30), sTap.r)).mul(topCapDarken.mul(0.6).add(0.4)),
      vec3(0.34, 0.37, 0.43).mul(topCapDarken.mul(0.5).add(0.5)),
      effWear
    );
    const steelRough = mix(sTap.g, float(0.22), effWear.mul(0.65));

    const diffuseCol = mix(basaltDiffuse, steelDiffuse, matType);
    const f0 = mix(basaltF0, wornF0, matType);
    const baseRough = mix(basaltRough, steelRough, matType);
    const roughness = sqrt(clamp(baseRough.mul(baseRough).add(aaRoughSq).add(normMapVar), float(0.055), float(0.98)));

    // --- 4. Occlusion & Zero-Lift Shadow Architecture ---
    const floorOcc = pow(smoothstep(float(-46.0), float(-6.0), p.y), float(1.25));
    const ao = clamp(cavity.mul(creviceAO), float(0.03), float(1.0));
    const fracMask = smoothstep(float(0.08), float(0.48), fracAmt);
    const effectiveAo = mix(ao, clamp(ao.add(0.40), float(0.38), float(1.0)), fracMask);
    const canyonVis = clamp(smoothstep(float(0.06), float(0.42), canyonFace).add(fracMask), float(0.0), float(1.0));
    const outerSpecMask = clamp(canyonVis.mul(smoothstep(float(35.0), float(23.5), abs(p.x))), float(0.0), float(1.0));

    // --- 5. Raking Key Light (Driven by /vj/key) + Canyon Counter Bounce (Zero Ambient Floor!) ---
    const nDotLKey = max(dot(n, u.uKeyDir), float(0.0));
    const rawSpecKey = ggxSpecVec3(n, vDir, u.uKeyDir, roughness, f0).mul(outerSpecMask);
    const specKey = rawSpecKey.div(vec3(1.0).add(rawSpecKey.mul(0.95)));
    const keyCol = vec3(0.96, 0.97, 1.0).mul(u.uKeyInt).mul(floorOcc);
    const directKey = diffuseCol.mul(nDotLKey).add(specKey.mul(0.92)).mul(keyCol).mul(effectiveAo);

    const counterDir = normalize(vec3(u.uKeyDir.x.negate(), float(0.26), float(0.28)));
    const nDotLCounter = max(dot(n, counterDir), float(0.0));
    const rawSpecCounter = ggxSpecVec3(n, vDir, counterDir, roughness, f0).mul(outerSpecMask);
    const specCounter = rawSpecCounter.div(vec3(1.0).add(rawSpecCounter.mul(0.95)));
    const counterCol = vec3(0.86, 0.90, 0.98).mul(u.uCounterInt).mul(floorOcc).mul(canyonVis);
    const directCounter = diffuseCol.mul(nDotLCounter).add(specCounter.mul(0.78)).mul(counterCol).mul(effectiveAo);

    // Subtle directional canyon-sky sheen strictly on brushed steel faces facing the open chasm so blackened steel
    // reads as brushed forged metal (never binary pitch-black cubes with neon cyan outlines!).
    const rDir = reflect(vDir.negate(), n);
    const steelSkySheen = matType
      .mul(smoothstep(float(-0.2), float(0.85), rDir.y.mul(0.55).add(abs(rDir.x).mul(0.45))))
      .mul(sTap.r.mul(0.55).add(0.10))
      .mul(float(0.022))
      .mul(u.uKeyInt.mul(0.42))
      .mul(effectiveAo)
      .mul(outerSpecMask)
      .mul(floorOcc);
    const steelSheenCol = vec3(0.78, 0.84, 0.94).mul(steelSkySheen);

    // Tight upward canyon bounce on falling slabs & deep overhangs only (zero global floor lift).
    const fillDir = normalize(vec3(0.08, -0.84, 0.52));
    const nDotLFill = max(dot(n, fillDir), float(0.0));
    const fillGate = clamp(fracMask.mul(0.75).add(canyonVis.mul(0.25)), float(0.0), float(1.0));
    const directFill = diffuseCol.mul(nDotLFill).mul(vec3(0.82, 0.87, 0.96)).mul(u.uFillInt).mul(floorOcc).mul(fillGate).mul(effectiveAo);

    // Controlled grazing worn-edge rim strictly on canyon-facing steel & beveled debris (coherent across face+bevel).
    const fresnel = pow(clamp(float(1.0).sub(max(dot(n, vDir), float(0.0))), 0.0, 1.0), float(4.4));
    const steelRim = fresnel
      .mul(mix(effBevel.mul(0.14), effWear.mul(0.45).add(sTap.r.mul(0.18)), matType))
      .mul(float(0.11).add(u.uBeatPulse.mul(0.10)).add(u.uDropPulse.mul(0.20)))
      .mul(effectiveAo)
      .mul(outerSpecMask)
      .mul(floorOcc);
    const rimCol = vec3(0.84, 0.88, 0.96).mul(steelRim);

    // --- 6. Analytic Closest-Point Datum Ribbon Lighting (Height, Tilt, Ripple, Split, Wake) ---
    const sY = seamYFn(p.x, p.z);
    const halfSplit = u.uDatumSplitWidth.mul(0.32);
    const upperY = sY.add(halfSplit);
    const lowerY = sY.sub(halfSplit);
    const closestY = clamp(p.y, lowerY, upperY);

    // Anchor analytic datum light strictly to the ACTUAL visible datum blade volume (z in [-36, -24] m, NOT z = +2 m!)
    // so foreground side walls in Shot 2 (z = -4..-18 m) never receive phantom grazing cobalt-white mirror washes!
    const nearestP = vec3(
      clamp(p.x, float(-22.5), float(22.5)),
      closestY,
      clamp(p.z, float(-36.0), float(-24.0))
    );
    const toRibbon = nearestP.sub(p);
    const distRibbon = length(toRibbon);
    const lRibbon = toRibbon.div(max(distRibbon, float(0.001)));

    // Smooth singularity-free ribbon specular direction anchored strictly to the visible datum blade (z in [-36, -24]).
    const reflBias = rDir.mul(min(distRibbon, float(18.0)));
    const specTarget = vec3(
      clamp(p.x.add(reflBias.x), float(-22.5), float(22.5)),
      closestY,
      clamp(p.z.add(reflBias.z), float(-36.0), float(-24.0))
    );
    const toSpec = specTarget.sub(p);
    const lSpecRibbon = toSpec.div(max(length(toSpec), float(0.05)));

    const nDotLRibbon = max(dot(n, lRibbon), float(0.0));
    const rawSpecRibbon = ggxSpecVec3(n, vDir, lSpecRibbon, roughness, f0).mul(outerSpecMask);
    const specRibbon = rawSpecRibbon.div(vec3(1.0).add(rawSpecRibbon.mul(1.35)));

    const dyBand = max(float(0.0), abs(p.y.sub(sY)).sub(halfSplit));
    const radialAtten = float(1.0).div(float(1.0).add(distRibbon.mul(distRibbon).mul(0.0068)));
    const vertAtten = exp(dyBand.negate().mul(0.105));
    const lateralGate = smoothstep(float(33.5), float(21.5), abs(p.x));
    const zDatumFade = smoothstep(float(-105.0), float(-42.0), p.z).mul(smoothstep(float(-4.0), float(-18.0), p.z));
    const ribbonAtten = radialAtten.mul(vertAtten).mul(lateralGate).mul(canyonVis).mul(zDatumFade);

    const cobaltBounce = u.uCobaltRgb
      .mul(ribbonAtten)
      .mul(u.uDatumGlow)
      .mul(diffuseCol.mul(nDotLRibbon).mul(3.2).add(specRibbon.mul(mix(float(0.45), float(1.35), effBevel))))
      .mul(effectiveAo.mul(0.65).add(0.35));

    // Physical laser intersection seam seared coherently across chasm-facing stone & steel faces (not wireframe outlines!).
    const chasmFacing = smoothstep(float(0.12), float(0.52), max(dot(nGeo, lRibbon), float(0.0)));
    const physSliceW = float(0.24);
    const pxY = max(fwidth(p.y), float(0.02));
    const effSliceW = max(physSliceW, pxY.mul(1.60));
    const sliceEnergy = clamp(physSliceW.div(effSliceW), float(0.28), float(1.0));
    const sliceLine = exp(dyBand.negate().div(effSliceW))
      .mul(sliceEnergy)
      .mul(chasmFacing)
      .mul(zDatumFade)
      .mul(smoothstep(float(42.0), float(21.5), abs(p.x)))
      .mul(smoothstep(float(0.20), float(0.60), canyonFace))
      .mul(mix(float(0.82), float(1.18), effBevel))
      .mul(u.uDatumGlow)
      .mul(0.88);
    const cobaltSlice = u.uCobaltRgb.mul(sliceLine);

    // Visible lagging phosphorescent wake glowing across recently-swept rock & steel courses!
    const bandWake = sampleBand8(bandIdx, u.uBandWake0, u.uBandWake1);
    const wakeMinY = min(sY, u.uDatumWakeY);
    const wakeMaxY = max(sY, u.uDatumWakeY);
    const betweenDatumWake = smoothstep(wakeMinY.sub(3.5), wakeMinY.add(1.5), p.y)
      .mul(smoothstep(wakeMaxY.add(3.5), wakeMaxY.sub(1.5), p.y));
    const wakeMask = clamp(bandWake.mul(0.38).add(betweenDatumWake.mul(u.uDatumWakeStrength).mul(0.90)), float(0.0), float(1.0));
    const wakeGlow = wakeMask
      .mul(canyonVis)
      .mul(chasmFacing)
      .mul(lateralGate)
      .mul(zDatumFade)
      .mul(mix(bTap.r.mul(0.65).add(0.25), sTap.r.mul(0.75).add(0.25), matType))
      .mul(u.uDatumGlow.mul(0.24));
    const cobaltWake = u.uCobaltRgb.mul(wakeGlow);

    // Expanding collapse wave crest tracing along tower flutes when drop/shock fires.
    const w0Dist = abs(abs(p.y.sub(u.uWave0.z)).sub(u.uWave0.w));
    const waveCrest = exp(w0Dist.negate().mul(0.18))
      .mul(u.uWave0.y)
      .mul(exp(u.uWave0.x.negate().mul(1.25)))
      .mul(canyonVis)
      .mul(chasmFacing)
      .mul(lateralGate)
      .mul(zDatumFade)
      .mul(0.45);
    const cobaltWave = u.uCobaltRgb.mul(waveCrest);

    // Controlled specular-only strobe glint strictly on chamfered steel & fractured bevels (never whiteout!).
    const glint = effWear
      .mul(u.uStrobeFlash)
      .mul(specKey.add(specRibbon).add(vec3(fresnel.mul(0.18))))
      .mul(float(0.45).add(fracMask.mul(0.55)));

    const lit = directKey
      .add(directCounter)
      .add(steelSheenCol)
      .add(directFill)
      .add(rimCol)
      .add(cobaltBounce)
      .add(cobaltSlice)
      .add(cobaltWake)
      .add(cobaltWave)
      .add(glint);

    // Smooth continuous atmospheric extinction into literal linear 0.000 void (ZERO hard toe blotches!).
    // Gentle near-lens foreground falloff (distCam < 38 m) keeps close-up Shot 2 outer frame borders dark obsidian!
    const distCam = length(p.sub(u.uCamPos));
    const nearEdgeVignette = mix(smoothstep(float(22.0), float(46.0), distCam), float(1.0), smoothstep(float(25.0), float(21.0), abs(p.x)));
    const depthAbyss = exp(max(float(0.0), distCam.sub(128.0)).negate().mul(0.012));
    const outerAbyss = smoothstep(float(38.5), float(25.0), abs(p.x));
    const heightFade = smoothstep(float(284.0), float(176.0), p.y);
    const bottomAbyss = pow(smoothstep(float(-48.0), float(-12.0), p.y), float(1.4));
    const highCamMask = smoothstep(float(70.0), float(120.0), u.uCamPos.y);
    const highRimFade = mix(float(1.0), smoothstep(float(92.0), float(34.0), p.y), highCamMask);
    const finalRgb = lit.mul(nearEdgeVignette).mul(depthAbyss).mul(outerAbyss).mul(heightFade).mul(bottomAbyss).mul(highRimFade);

    // Value-pass mode outputs pure linear greyscale luminance (no color, no bloom, no grade).
    const valRgb = vec3(luminance(finalRgb));
    return vec4(mix(finalRgb, valRgb, u.uValueMode), float(1.0));
  });
}

// Create the unified TSL material for all 4 structural slab profiles (zero CPU per-slab updates!).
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
  const vMatFracBand = varying(vec4(), "vMatFracBand");
  const vEdge = varying(vec3(), "vEdge");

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
    const massClass = aTrait.y;
    const bayLayer = aTrait.z;
    const bandIdx = aTrait.w;

    // 1. Slow heavy basalt cantilevered shear per discrete horizontal bay layer (driven by /vj/shear).
    const layerPhase = sin(bayLayer.mul(1.79).add(u.uDriftPhase.mul(0.14)));
    const steppedLayer = smoothstep(float(-0.22), float(0.22), layerPhase).mul(2.0).sub(1.0);
    const shearXBand = steppedLayer.mul(u.uShearMeters).mul(canyonFace).mul(smoothstep(float(0.05), float(0.25), massClass));
    const shearYBand = abs(steppedLayer).mul(u.uShearLift).mul(canyonFace).mul(smoothstep(float(0.05), float(0.25), massClass));

    const tremor = sin(rest.y.mul(0.28).add(u.uSimTime.mul(18.0)).add(seed.mul(19.0)))
      .mul(u.uBassTremor)
      .mul(0.18)
      .mul(canyonFace);

    // 2. Causal GPU Collapse: combines per-band physics from control.js with continuous wave front from datum plane.
    const bandFall = sampleBand8(bandIdx, u.uBandFall0, u.uBandFall1);

    const d0 = abs(rest.y.sub(u.uWave0.z));
    const wave0Reach = smoothstep(d0.sub(16.0), d0.add(8.0), u.uWave0.w);
    const wave0Decay = exp(max(float(0.0), u.uWave0.x.sub(d0.div(155.0))).negate().mul(1.55));
    const localWave = wave0Reach.mul(wave0Decay).mul(u.uWave0.y);

    const detachMask = smoothstep(float(0.52), float(0.78), seed)
      .mul(smoothstep(float(0.18), float(0.62), canyonFace))
      .mul(smoothstep(float(0.08), float(0.22), massClass));
    const altGate = smoothstep(float(-18.0), float(12.0), rest.y).mul(smoothstep(float(200.0), float(132.0), rest.y));
    const nearLensCalm = mix(float(0.32), float(1.0), smoothstep(float(-10.0), float(-30.0), rest.z));
    const activeMask = detachMask.mul(altGate).mul(nearLensCalm);

    const fallPhase = clamp(max(bandFall, localWave.mul(0.45)).mul(activeMask), float(0.0), float(1.0));

    // Lower slabs accelerate slightly ahead of upper slabs so falling tiers separate cleanly without box-through-box clipping!
    const tierLead = mix(float(1.22), float(0.76), smoothstep(float(-15.0), float(165.0), rest.y));
    const massSpeed = mix(float(0.82), float(1.14), massClass).mul(tierLead);
    const fallY = fallPhase.mul(6.5).add(fallPhase.mul(fallPhase).mul(22.0)).negate().mul(massSpeed);

    // Diverging inward fan keeps detached slabs spaced apart cleanly in mid-air (zero clipping!).
    const lateralRand = mix(float(0.65), float(1.08), fract(seed.mul(17.31)));
    const rawInward = fallPhase.mul(9.2).mul(massSpeed).mul(lateralRand);
    const nearCamCorridor = smoothstep(float(-32.0), float(-10.0), rest.z);
    const safeMinX = mix(float(10.0), float(16.8), nearCamCorridor);
    const maxInward = max(float(0.0), abs(rest.x).sub(safeMinX));
    const clampedInward = min(rawInward, maxInward);

    const dx = pierSign.negate().mul(clampedInward).add(shearXBand).add(tremor);
    const dz = sin(seed.mul(29.7)).mul(fallPhase.mul(3.4)).mul(massSpeed);

    const spinGain = mix(float(0.36), float(0.88), massClass);
    const tumble = fallPhase.mul(spinGain).mul(pierSign);
    const rotX = tumble.mul(mix(float(0.40), float(0.90), fract(seed.mul(7.13))));
    const rotY = tumble.mul(mix(float(-0.75), float(0.80), fract(seed.mul(13.71))));
    const rotZ = tumble.mul(0.60);

    const pivot = vec3(
      fract(seed.mul(5.3)).sub(0.5).mul(0.28),
      fract(seed.mul(11.1)).sub(0.5).mul(0.24),
      fract(seed.mul(17.9)).sub(0.5).mul(0.28)
    ).mul(scl);
    const localP = positionGeometry.mul(scl).sub(pivot);
    const localRot = rotEuler(localP, rotX, rotY, rotZ).add(pivot);

    const scaledNrm = normalize(normalGeometry.div(max(scl, vec3(0.05))));
    const nrmRot = normalize(rotEuler(scaledNrm, rotX, rotY, rotZ));

    const worldP = rest.add(vec3(dx, fallY.add(shearYBand), dz)).add(localRot);

    // Finer physical-scale masonry UVs so close-up Shot 2 shows crisp basalt strata, course seams & brushed steel grain!
    const uvScale = vec2(scl.x.add(scl.z).mul(0.18), scl.y.mul(0.22));
    const uvOff = vec2(fract(seed.mul(13.71)), fract(seed.mul(29.37)));
    const scaledUv = uv().mul(uvScale).add(uvOff);

    vWorldPos.assign(worldP);
    vWorldNrm.assign(nrmRot);
    vTexUv.assign(scaledUv);
    vMeta.assign(vec4(cavity, canyonFace, seed, pierSign));
    vMatFracBand.assign(vec4(matType, fallPhase, bandIdx, massClass));
    vEdge.assign(aSurfaceMask);
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    return shadeFn(
      vWorldPos,
      vWorldNrm,
      vTexUv,
      vMeta.x,
      vMeta.y,
      vMatFracBand.x,
      vMatFracBand.y,
      vMatFracBand.z,
      vEdge.x,
      vEdge.y,
      vEdge.z
    );
  })();

  return mat;
}

// Create the TSL material for cleaved multi-faceted basalt shards erupting from active collapse voids.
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
    const bandIdx = aMeta.w;

    const sizeScale = aKin.x;
    const spinRate = aKin.y;
    const ejectAngle = aKin.z;
    const matMix = aKin.w;

    const bandFall = sampleBand8(bandIdx, u.uBandFall0, u.uBandFall1);
    const d0 = abs(rest.y.sub(u.uWave0.z));
    const wave0Reach = smoothstep(d0.sub(14.0), d0.add(8.0), u.uWave0.w);
    const wave0Decay = exp(max(float(0.0), u.uWave0.x.sub(d0.div(155.0))).negate().mul(1.6));
    const localWave = wave0Reach.mul(wave0Decay).mul(u.uWave0.y);

    const altGate = smoothstep(float(-16.0), float(12.0), rest.y);
    const nearCalm = mix(float(0.35), float(1.0), smoothstep(float(-10.0), float(-28.0), rest.z));
    const activeFall = clamp(max(bandFall, localWave.mul(0.55)).mul(altGate).mul(nearCalm), float(0.0), float(1.0));
    const visScale = smoothstep(float(0.08), float(0.28), activeFall).mul(sizeScale);

    const fallY = activeFall.mul(10.0).add(activeFall.mul(activeFall).mul(34.0)).negate();
    const rawInward = activeFall.mul(13.5).mul(mix(float(0.55), float(1.25), fract(seed.mul(23.1))));
    const nearCamCorridor = smoothstep(float(-32.0), float(-10.0), rest.z);
    const safeMinX = mix(float(7.5), float(15.5), nearCamCorridor);
    const clampedInward = min(rawInward, max(float(0.0), abs(rest.x).sub(safeMinX)));

    const dx = pierSign.negate().mul(clampedInward);
    const dz = sin(ejectAngle.mul(3.14)).mul(activeFall.mul(9.5));

    const tumble = activeFall.mul(spinRate).mul(2.1).mul(pierSign);
    const rotX = tumble.mul(1.1);
    const rotY = tumble.mul(0.85).add(ejectAngle);
    const rotZ = tumble.mul(1.35);

    const localScaled = positionGeometry.mul(vec3(visScale.mul(0.75), visScale.mul(1.35), visScale.mul(0.65)));
    const localRot = rotEuler(localScaled, rotX, rotY, rotZ);
    const nrmRot = normalize(rotEuler(normalGeometry, rotX, rotY, rotZ));

    const worldP = rest.add(vec3(dx, fallY, dz)).add(localRot);
    const shardUv = uv().mul(0.75).add(vec2(fract(seed.mul(19.1)), fract(seed.mul(31.7))));

    vWorldPos.assign(worldP);
    vWorldNrm.assign(nrmRot);
    vTexUv.assign(shardUv);
    vShardInfo.assign(vec4(canyonFace, matMix, activeFall, bandIdx));
    vEdge.assign(aSurfaceMask);
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    return shadeFn(
      vWorldPos,
      vWorldNrm,
      vTexUv,
      float(0.72),
      vShardInfo.x,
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

// Create beam-lit chasm dust material: invisible outside the cobalt datum plane,
// ignites strictly inside the cobalt light beam during collapse/aftershock!
export function createDustMaterial(u, attrs) {
  const seamYFn = makeDatumSeamY(u);

  const aBase = instancedBufferAttribute(attrs.attrBasePos);
  const aMeta = instancedBufferAttribute(attrs.attrMeta); // [seed, pierSign, bandIdx, radius]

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
    const bandIdx = aMeta.z;
    const radius = aMeta.w;

    const bandFall = sampleBand8(bandIdx, u.uBandFall0, u.uBandFall1);
    const release = clamp(bandFall.mul(1.25).add(u.uDropEnv.mul(0.45)).add(u.uShockEnv.mul(0.35)), float(0.0), float(1.2));

    // Dust drifts downward and slowly billows inward around the falling slabs.
    const driftY = release.mul(12.0).add(release.mul(release).mul(16.0)).negate()
      .add(sin(u.uDriftPhase.mul(0.9).add(seed.mul(21.0))).mul(2.4));
    const driftX = pierSign.negate().mul(release.mul(9.5).mul(mix(float(0.5), float(1.2), fract(seed.mul(13.7)))));
    const driftZ = cos(u.uDriftPhase.mul(0.7).add(seed.mul(17.0))).mul(3.2);

    const center = rest.add(vec3(driftX, driftY, driftZ));
    // Restrict sparkling mineral dust motes strictly to the actual visible optical beam volume (z near -30 m, y near datumY)!
    // Zero stray floating dots above or below the beam in ANY camera perspective!
    const sY = seamYFn(center.x, center.z);
    const dyBeam = abs(center.y.sub(sY));
    const beamRange = float(2.0).add(u.uDatumSplitWidth.mul(0.55));
    const inBeam = smoothstep(beamRange, float(0.0), dyBeam);
    const zBeamGate = smoothstep(float(12.0), float(2.0), abs(center.z.add(30.0)));
    const wallHug = smoothstep(float(6.0), float(14.0), abs(center.x)).mul(smoothstep(float(24.0), float(19.5), abs(center.x)));
    const gate = inBeam.mul(zBeamGate).mul(wallHug);
    const effRadius = radius.mul(0.75).mul(smoothstep(float(0.08), float(0.32), release)).mul(stepScale(gate));

    // Crisp sparkling rock-dust motes catching bright cobalt glint strictly inside the visible beam bridge!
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
    const grain = exp(r2.negate().mul(4.5)).mul(smoothstep(float(1.0), float(0.22), r2));

    const sY = seamYFn(p.x, p.z);
    const dyBand = abs(p.y.sub(sY));
    const beamThick = float(1.15).add(u.uDatumSplitWidth.mul(0.28));
    const beamLight = exp(dyBand.mul(dyBand).negate().div(beamThick.mul(beamThick)));

    const distCam = length(p.sub(u.uCamPos));
    const nearFade = smoothstep(float(14.0), float(28.0), distCam);
    const farFade = exp(max(float(0.0), distCam.sub(112.0)).negate().mul(0.015));

    const energy = grain.mul(beamLight).mul(vDustVis).mul(nearFade).mul(farFade).mul(u.uDatumGlow).mul(2.55);
    const rgb = u.uCobaltRgb.mul(energy);
    const valRgb = vec3(luminance(rgb));
    return vec4(mix(rgb, valRgb, u.uValueMode), float(1.0));
  })();

  return mat;
}

const stepScale = Fn(([x]) => select(x.greaterThan(0.01), float(1.0), float(0.0)));

// Create the active tectonic datum plane material:
// ONE unified solid-core cobalt light blade that thickens/brightens smoothly under shear with razor outer skin
// (NEVER a hollow 2-line track or 3-rail stripes!), embedded cleanly inside both tower cliffs.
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
    const isHorizSlice = aRole.greaterThan(0.5);
    const ySpanScale = float(1.0).add(u.uDatumSplitWidth.mul(0.18));
    const localY = select(isHorizSlice, float(0.0), pos.y.mul(ySpanScale));
    const worldP = vec3(pos.x, sY.add(localY), pos.z);

    vWorldPos.assign(worldP);
    vLocalY.assign(localY);
    vLocalZ.assign(pos.z.add(30.0));
    vRole.assign(aRole);
    return worldP;
  })();

  mat.fragmentNode = Fn(() => {
    const p = vWorldPos;
    const isHorizSlice = vRole.greaterThan(0.5);

    // Unified solid-core razor tectonic blade: smooth solid ribbon that expands subtly under shear
    // with bright outer tension skins and a glowing continuous core (zero hollow stripes!).
    const bandHalf = u.uDatumSplitWidth.mul(0.14).mul(smoothstep(float(0.35), float(1.30), u.uDatumSplitWidth));
    const dOutside = max(float(0.0), abs(vLocalY).sub(bandHalf));

    const physHalfW = float(0.062);
    const pxY = max(fwidth(vLocalY), float(0.006));
    const effHalfW = max(physHalfW, pxY.mul(0.90));
    const energyConserv = pow(clamp(physHalfW.div(effHalfW), float(0.18), float(1.0)), float(0.82));

    const solidCore = exp(dOutside.negate().div(effHalfW)).mul(energyConserv);
    const tightHalo = exp(dOutside.negate().div(effHalfW.mul(4.5))).mul(0.16).mul(energyConserv);
    const scanTick = float(0.92).add(sin(p.x.mul(1.8).add(u.uDriftPhase.mul(2.0))).mul(0.08));

    // Strictly bounded inside both cliffs (|x| <= 23.2 m -> zero exterior poke-through in Shot 3!).
    const xAbs = abs(p.x);
    const spanMask = smoothstep(float(23.4), float(20.4), xAbs);
    const wallBite = exp(abs(xAbs.sub(21.2)).negate().mul(0.40)).mul(0.55).add(1.0);
    const vertEnergy = solidCore.add(tightHalo).mul(spanMask).mul(wallBite).mul(scanTick);

    // Horizontal top-down component activates ONLY in Shot 3 (abs(vDir.y) > 0.72), zero double-line in Shots 0/1/2!
    const vDir = normalize(u.uCamPos.sub(p));
    const steepAngle = smoothstep(float(0.72), float(0.90), abs(vDir.y));
    const dZ = abs(vLocalZ);
    const pxZ = max(fwidth(vLocalZ), float(0.01));
    const effZW = max(float(0.08), pxZ.mul(0.90));
    const zCons = pow(clamp(float(0.08).div(effZW), float(0.20), float(1.0)), float(0.80));
    const horizEnergy = exp(dZ.negate().div(effZW)).add(exp(dZ.negate().div(effZW.mul(4.2))).mul(0.15))
      .mul(zCons).mul(spanMask).mul(wallBite).mul(scanTick).mul(steepAngle);

    const rawEnergy = select(isHorizSlice, horizEnergy, vertEnergy);

    const distCam = length(p.sub(u.uCamPos));
    const camDistFade = exp(max(float(0.0), distCam.sub(128.0)).negate().mul(0.010));
    const totalEnergy = rawEnergy.mul(u.uDatumCoreGain).mul(camDistFade);

    const rgb = u.uCobaltRgb.mul(totalEnergy);
    const valRgb = vec3(luminance(rgb));
    return vec4(mix(rgb, valRgb, u.uValueMode), float(1.0));
  })();

  return mat;
}
