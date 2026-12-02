// Concept 3: Gravity Lattice
// Vast brutalist architectural field of 32,768 GPU-instanced chamfered monolithic slabs seen from far below,
// organized into colossal stepped cathedral piers framing an ink-black negative-space canyon.
// Strict achromatic obsidian-graphite monochrome with ONE razor-thin OKLCH cobalt-indigo datum light plane.
// Signature technique: Single TSL PBR + instance-transform kernel with chamfered bevel speculars,
// multi-scale roughness breakup, analytic cavity AO, and tiered damped ballistic fracture kinematics.
// Mechanics: Ryoji Ikeda, Tarik Barri, Inception.
import * as THREE from "three/webgpu";
import {
  Fn,
  abs,
  attribute,
  clamp,
  cos,
  dot,
  exp,
  float,
  floor,
  fract,
  instancedBufferAttribute,
  length,
  luminance,
  max,
  min,
  mix,
  normalGeometry,
  normalize,
  pass,
  positionGeometry,
  pow,
  sin,
  smoothstep,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { runConcept } from "../shared/concept_host.js";
import { computeRigState } from "./transfer.js";
import {
  INSTANCE_COUNT,
  buildMacroArchitecturalInstances,
  createChamferedSlabGeometry,
} from "./geometry.js";

// Cheap deterministic 3D value noise for multi-scale stone/metal roughness breakup (zero texture fetches).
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

// Cook-Torrance GGX specular BRDF (isotropic roughness, Schlick Fresnel)
const ggxSpec = Fn(([n, v, l, roughness, f0]) => {
  const h = normalize(l.add(v));
  const nDotL = max(dot(n, l), float(0.0));
  const nDotV = max(dot(n, v), float(0.001));
  const nDotH = max(dot(n, h), float(0.0));
  const vDotH = max(dot(v, h), float(0.0));

  const a = max(roughness.mul(roughness), float(0.025));
  const a2 = a.mul(a);
  const dDen = nDotH.mul(nDotH).mul(a2.sub(1.0)).add(1.0);
  const D = a2.div(dDen.mul(dDen).mul(3.14159).add(0.0001));

  const k = roughness.add(1.0).mul(roughness.add(1.0)).mul(0.125);
  const gV = nDotV.div(nDotV.mul(float(1.0).sub(k)).add(k));
  const gL = nDotL.div(nDotL.mul(float(1.0).sub(k)).add(k));
  const G = gV.mul(gL);

  const F = f0.add(float(1.0).sub(f0).mul(pow(clamp(float(1.0).sub(vDotH), 0.0, 1.0), float(5.0))));
  return D.mul(G).mul(F).div(nDotV.mul(nDotL).mul(4.0).add(0.001)).mul(nDotL);
});

const rotEuler = Fn(([v, ax, ay, az]) => {
  const cx = cos(ax), sx = sin(ax);
  const r1 = vec3(v.x, cx.mul(v.y).sub(sx.mul(v.z)), sx.mul(v.y).add(cx.mul(v.z)));
  const cy = cos(ay), sy = sin(ay);
  const r2 = vec3(cy.mul(r1.x).add(sy.mul(r1.z)), r1.y, sy.negate().mul(r1.x).add(cy.mul(r1.z)));
  const cz = cos(az), sz = sin(az);
  return vec3(cz.mul(r2.x).sub(sz.mul(r2.y)), sz.mul(r2.x).add(cz.mul(r2.y)), r2.z);
});

runConcept({
  name: "gravity_lattice",
  async build({ renderer, params, sig }) {
    const isValue = params.passMode === "value";
    const rig = computeRigState(sig);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x000000);

    const camera = new THREE.PerspectiveCamera(rig.fov, params.w / params.h, 1.0, 560);
    camera.position.set(rig.camPos[0], rig.camPos[1], rig.camPos[2]);
    camera.lookAt(rig.camTarget[0], rig.camTarget[1], rig.camTarget[2]);
    camera.updateMatrixWorld(true);

    // 32,768 chamfered monolithic slabs in ONE InstancedBufferGeometry (1 draw call!)
    const baseSlab = createChamferedSlabGeometry(0.085, 0.042, 0.085);
    const instGeo = new THREE.InstancedBufferGeometry();
    instGeo.index = baseSlab.index;
    instGeo.attributes.position = baseSlab.attributes.position;
    instGeo.attributes.normal = baseSlab.attributes.normal;
    instGeo.attributes.aBevelMask = baseSlab.attributes.aBevelMask;
    instGeo.instanceCount = INSTANCE_COUNT;

    const { basePos, slabScale, slabMeta, slabTrait } = buildMacroArchitecturalInstances();
    const attrBasePos = new THREE.InstancedBufferAttribute(basePos, 3);
    const attrSlabScale = new THREE.InstancedBufferAttribute(slabScale, 3);
    const attrSlabMeta = new THREE.InstancedBufferAttribute(slabMeta, 4);
    const attrSlabTrait = new THREE.InstancedBufferAttribute(slabTrait, 4);
    instGeo.setAttribute("aBasePos", attrBasePos);
    instGeo.setAttribute("aSlabScale", attrSlabScale);
    instGeo.setAttribute("aSlabMeta", attrSlabMeta);
    instGeo.setAttribute("aSlabTrait", attrSlabTrait);

    // Causal rig uniforms (strictly computed in pure transfer.js)
    const uPlaneY = uniform(rig.planeY);
    const uPlanePower = uniform(rig.planePower);
    const uPlaneCoreGain = uniform(rig.planeCoreGain);
    const uAccentCol = uniform(new THREE.Vector3(...rig.accentCobalt));
    const uKeyDir = uniform(new THREE.Vector3(...rig.keyDir));
    const uKeyInt = uniform(rig.keyIntensity);
    const uFillInt = uniform(rig.fillIntensity);
    const uTectonicShear = uniform(rig.tectonicShear);
    const uTectonicLift = uniform(rig.tectonicLift);
    const uEpicenter = uniform(new THREE.Vector3(...rig.waveEpicenter));
    const uImpact = uniform(rig.impact);
    const uStrobe = uniform(rig.strobe);
    const uLevel = uniform(rig.level);
    const uDriftPhase = uniform(rig.driftPhase);
    const uCamPos = uniform(camera.position.clone());

    const uImp0Age = uniform(rig.imp0.age);
    const uImp0Amp = uniform(rig.imp0.amp);
    const uImp1Age = uniform(rig.imp1.age);
    const uImp1Amp = uniform(rig.imp1.amp);

    const aBase = instancedBufferAttribute(attrBasePos);
    const aScale = instancedBufferAttribute(attrSlabScale);
    const aMeta = instancedBufferAttribute(attrSlabMeta);
    const aTrait = instancedBufferAttribute(attrSlabTrait);
    const aBevel = attribute("aBevelMask", "float");

    const vWorldPos = varying(vec3(), "vWorldPos");
    const vWorldNrm = varying(vec3(), "vWorldNrm");
    const vMeta = varying(vec4(), "vMeta");
    const vTrait = varying(vec4(), "vTrait");
    const vBevel = varying(float(), "vBevel");
    const vFractureAmt = varying(float(), "vFractureAmt");
    const vLocalPos = varying(vec3(), "vLocalPos");

    // Finite-speed damped ballistic fracture wave:
    // Selective canyon bays shear out cleanly in spaced arcs with motion hierarchy
    // (heavy hero monolith blocks vs smaller faster trailing rib shards), then magnetically re-stack.
    const ballisticWave = Fn(([restPos, seed, canyonFace, tier, impAge, impAmp]) => {
      // Elliptical wave radiating from mid-canyon datum plane (keeps bottom camera edge clean!)
      const dVec = restPos.sub(uEpicenter);
      const dist = length(vec3(dVec.x.mul(0.85), dVec.y.mul(0.68), dVec.z.mul(0.72)));
      const waveSpeed = float(520.0);
      const tau = max(float(0.0), impAge.sub(dist.div(waveSpeed)));

      // Strong shock (> 0.90) triggers full ballistic shear; groove shock (0.60) gives subtle crisp recoil
      const majorGate = smoothstep(float(0.78), float(1.25), impAmp);
      const grooveGate = smoothstep(float(0.35), float(0.75), impAmp).mul(float(1.0).sub(majorGate));

      // Selective spatial sparsity: ~25% of canyon-facing ribs shear cleanly into the chasm,
      // leaving readable negative space between tumbling monoliths and keeping piers monumental!
      const heroRelease = smoothstep(float(0.63), float(0.86), seed).mul(smoothstep(float(0.18), float(0.72), canyonFace));
      // Altitude window keeps debris in the dramatic mid/lower-mid canyon, never crashing into the bottom lens!
      const altGate = smoothstep(float(-40.0), float(-8.0), restPos.y).mul(smoothstep(float(185.0), float(115.0), restPos.y));
      const bayMask = heroRelease.mul(altGate);

      // Critically damped rise + fall envelope
      const rise = smoothstep(float(0.0), float(0.032), tau);
      const decay = exp(tau.negate().mul(2.35));
      const majorEnv = rise.mul(decay).mul(bayMask).mul(majorGate).mul(impAmp);

      // Subtle crisp piston recoil on moderate groove hits (hero state)
      const recoilEnv = rise.mul(exp(tau.negate().mul(5.5))).mul(smoothstep(float(0.55), float(0.85), seed))
        .mul(canyonFace).mul(grooveGate).mul(0.16);

      // Faster/wider arc for secondary rib shards (tier > 0.65), heavier arc for primary monoliths
      const speedMul = mix(float(0.68), float(1.38), tier);
      const fallY = tau.mul(22.0).add(tau.mul(tau).mul(72.0)).negate().mul(decay).mul(rise)
        .mul(bayMask).mul(majorGate).mul(impAmp).mul(speedMul);

      return vec2(majorEnv.add(recoilEnv), fallY);
    });

    const slabMat = new THREE.MeshBasicNodeMaterial();

    slabMat.positionNode = Fn(() => {
      const rest = aBase;
      const scl = aScale;
      const cavity = aMeta.x;
      const canyonFace = aMeta.y;
      const seed = aMeta.z;
      const pierSign = aMeta.w;
      const tone = aTrait.x;
      const tier = aTrait.y;
      const bayLayer = aTrait.z;
      const ledgeOcc = aTrait.w;

      // Rigid architectural tectonic stepping in build (discrete horizontal strata shift per bay layer!)
      const layerSign = sin(bayLayer.mul(1.73).add(uDriftPhase.mul(0.18)));
      const steppedWave = smoothstep(float(-0.25), float(0.25), layerSign).mul(2.0).sub(1.0);
      const shearBand = steppedWave.mul(uTectonicShear).mul(canyonFace);
      const liftBand = abs(steppedWave).mul(uTectonicLift).mul(canyonFace);

      // Two overlapping causal ballistic shockwaves
      const w0 = ballisticWave(rest, seed, canyonFace, tier, uImp0Age, uImp0Amp);
      const w1 = ballisticWave(rest, seed, canyonFace, tier, uImp1Age, uImp1Amp);
      const fracEnv = clamp(w0.x.add(w1.x.mul(0.45)), 0.0, 1.5);
      const dropY = w0.y.add(w1.y.mul(0.45));

      // Tiered debris spacing & motion hierarchy:
      // Primary blocks detach moderately inward (6-13m), secondary thinner shards travel deeper (11-18m)
      // while leaving a clean dark vertical corridor down the center of the chasm!
      const tierSpeed = mix(float(0.65), float(1.28), tier);
      const lateralSpread = mix(float(0.55), float(1.15), fract(seed.mul(19.37)));
      const inwardKick = fracEnv.mul(11.8).mul(tierSpeed).mul(lateralSpread);
      // Cap inward travel so left & right monolith streams frame the central abyss without closing it
      const maxInward = max(float(0.0), abs(rest.x).sub(8.5));
      const clampedInward = min(inwardKick, maxInward);

      const shearX = pierSign.negate().mul(clampedInward.add(shearBand));
      const shearZ = sin(seed.mul(31.7)).mul(fracEnv.mul(6.8)).mul(tierSpeed);

      // Thinner trailing shards shrink slightly on X/Z when airborne so debris has crisp multi-scale hierarchy
      const shardSlim = float(1.0).sub(smoothstep(float(0.58), float(0.95), tier).mul(smoothstep(float(0.18), float(0.75), fracEnv)).mul(0.36));
      const dynScale = vec3(scl.x.mul(shardSlim), scl.y.mul(mix(float(1.0), float(0.82), smoothstep(float(0.18), float(0.85), fracEnv))), scl.z.mul(shardSlim));

      // Weighted 3-axis architectural tumble (heavier blocks tilt purposefully, smaller shards spin more)
      const tumbleBase = fracEnv.mul(mix(float(0.38), float(1.05), tier)).mul(pierSign);
      const rotX = tumbleBase.mul(mix(float(0.5), float(1.1), fract(seed.mul(7.13))));
      const rotY = tumbleBase.mul(mix(float(-0.8), float(0.9), fract(seed.mul(13.71))));
      const rotZ = tumbleBase.mul(0.65);

      const localScaled = positionGeometry.mul(dynScale);
      const localRot = rotEuler(localScaled, rotX, rotY, rotZ);

      // Exact inverse-transpose normal transform for non-uniformly scaled chamfered faces!
      const scaledNrm = normalize(normalGeometry.div(max(dynScale, vec3(0.05))));
      const nrmRot = normalize(rotEuler(scaledNrm, rotX, rotY, rotZ));

      const worldP = rest.add(vec3(shearX, dropY.add(liftBand), shearZ)).add(localRot);

      vWorldPos.assign(worldP);
      vWorldNrm.assign(nrmRot);
      vMeta.assign(vec4(cavity, canyonFace, seed, pierSign));
      vTrait.assign(vec4(tone, tier, bayLayer, ledgeOcc));
      vBevel.assign(aBevel);
      vFractureAmt.assign(clamp(fracEnv, 0.0, 1.5));
      vLocalPos.assign(positionGeometry);

      return worldP;
    })();

    // === Fragment Shader: Unified PBR Obsidian-Graphite Architecture + ONE Cobalt Datum Light Plane ===
    // Both intact towers and fractured mid-air slabs execute the EXACT same physical material & lighting!
    slabMat.fragmentNode = Fn(() => {
      const p = vWorldPos;
      const nGeo = normalize(vWorldNrm);
      const cavity = vMeta.x;
      const canyonFace = vMeta.y;
      const fracAmt = vFractureAmt;
      const albedoTone = vTrait.x;
      const ledgeOcc = vTrait.w;
      const isBevel = vBevel;
      const vDir = normalize(uCamPos.sub(p));

      // Multi-scale procedural architectural basalt/anodized-graphite surface breakup (world + slab local)
      // Vertical architectural board-form striations + cast basalt mineral micro-grain eliminate smooth CG polygon look!
      const macroNoise = valueNoise3(p.mul(0.095));
      const mesoNoise = valueNoise3(vec3(p.x.mul(0.65), p.y.mul(0.24), p.z.mul(0.65)).add(vec3(3.1, 7.4, 1.9)));
      const microGrain = valueNoise3(p.mul(2.35).add(vec3(11.3, 2.7, 5.1)));
      const formStriation = valueNoise3(vec3(p.x.mul(2.8), p.y.mul(0.18), p.z.mul(2.8)));

      // Subtle architectural formwork seam along horizontal block joints
      const jointShadow = float(1.0).sub(smoothstep(float(0.455), float(0.495), abs(vLocalPos.y)).mul(0.42));

      // Moderate bevel specular contrast on downward-facing undersides so overhanging stone stays solid, never hollow-rimmed
      const underCapDamp = smoothstep(float(-0.88), float(-0.22), nGeo.y);
      const effBevel = isBevel.mul(mix(float(0.32), float(1.0), underCapDamp));

      // Architectural surface micro-normal breakup (weathered board-formed concrete / basalt grain on flat faces)
      const bumpStrength = mix(float(0.095), float(0.022), effBevel);
      const microOffset = vec3(
        mesoNoise.sub(0.5).mul(0.75).add(formStriation.sub(0.5).mul(0.45)),
        microGrain.sub(0.5).mul(0.55),
        macroNoise.sub(0.5).mul(0.65).add(mesoNoise.sub(0.5).mul(0.45))
      ).mul(bumpStrength);
      const n = normalize(nGeo.add(microOffset));

      // Physically disciplined dark obsidian-graphite monochrome albedo & multi-scale roughness
      const surfaceVar = mix(float(0.74), float(1.24), macroNoise.mul(0.55).add(formStriation.mul(0.45)));
      const toneMod = albedoTone.mul(surfaceVar);
      const baseAlbedo = mix(float(0.014), float(0.132), pow(cavity, float(1.16)))
        .mul(toneMod)
        .mul(jointShadow)
        .mul(mix(float(1.0), float(1.22), effBevel));
      const albedo = vec3(baseAlbedo);

      // Roughness: brushed architectural stone faces 0.26..0.66, honed chamfered bevels 0.14..0.28
      const faceRough = mix(float(0.26), float(0.66), mesoNoise.mul(0.55).add(microGrain.mul(0.45)));
      const bevelRough = mix(float(0.14), float(0.28), microGrain);
      const roughness = mix(faceRough, bevelRough, effBevel);
      const f0 = mix(float(0.055), float(0.19), effBevel);

      // Physical canyon-floor occlusion: deep chasm near camera floor is shadowed by surrounding megastructures
      const floorOcc = pow(smoothstep(float(-46.0), float(-6.0), p.y), float(1.25));
      // Local shadow occlusion from recessed galleries & cavities
      const ao = clamp(cavity.mul(ledgeOcc), float(0.03), float(1.0));
      // Fractured mid-air slabs leave their recessed cavity shadow behind and catch full open-canyon lighting
      const fracMask = smoothstep(float(0.08), float(0.45), fracAmt);
      const effectiveAo = mix(ao, clamp(ao.add(0.58), float(0.45), float(1.0)), fracMask);
      // Gate canyon-bound lighting cleanly so outer back-walls stay dark & crisp (zero floating edge speckles!)
      const canyonVis = clamp(smoothstep(float(0.08), float(0.45), canyonFace).add(fracMask), float(0.0), float(1.0));

      // 1. Primary side-raking architectural key light (achromatic silver-white, Cook-Torrance GGX + Lambert)
      // Suppress grazing specular slivers on far-outer back faces so left/right tower silhouettes stay solid & alias-free.
      const outerSpecMask = clamp(canyonVis.add(smoothstep(float(47.0), float(33.0), abs(p.x))), float(0.0), float(1.0));
      const nDotLKey = max(dot(n, uKeyDir), float(0.0));
      const specKey = ggxSpec(n, vDir, uKeyDir, roughness, f0).mul(outerSpecMask);
      const keyColor = vec3(0.96, 0.98, 1.0).mul(uKeyInt).mul(floorOcc);
      const directKey = albedo.mul(nDotLKey).add(vec3(specKey.mul(2.15))).mul(keyColor).mul(effectiveAo);

      // Secondary architectural bounce from opposite canyon wall (3:1 below key -> sculpts left-pier inner flutes!)
      const counterDir = normalize(vec3(0.90, 0.32, 0.24));
      const nDotLCounter = max(dot(n, counterDir), float(0.0));
      const specCounter = ggxSpec(n, vDir, counterDir, roughness, f0);
      const counterColor = vec3(0.86, 0.91, 0.98).mul(uKeyInt.mul(0.52)).mul(floorOcc);
      const directCounter = albedo.mul(nDotLCounter).add(vec3(specCounter.mul(1.65))).mul(counterColor)
        .mul(effectiveAo)
        .mul(canyonVis);

      // 2. Tight canyon-chasm underside & crevice fill (sculpts solid stone undersides without flat outer-flank grey)
      const fillDir = normalize(vec3(0.12, -0.82, 0.56));
      const nDotLFill = max(dot(n, fillDir), float(0.0));
      const fillSpec = ggxSpec(n, vDir, fillDir, roughness.add(0.10), f0);
      const fillGate = clamp(fracMask.mul(0.95).add(canyonVis.mul(0.55)), float(0.0), float(1.0));
      const fillColor = vec3(0.82, 0.88, 0.96).mul(uFillInt).mul(floorOcc).mul(fillGate);
      const directFill = albedo.mul(nDotLFill.mul(1.25)).add(vec3(fillSpec.mul(0.35))).mul(fillColor).mul(effectiveAo);

      // 3. Controlled grazing architectural chamfer rim (strictly on canyon-facing vertical flutes & beveled debris)
      const fresnel = pow(clamp(float(1.0).sub(max(dot(n, vDir), float(0.0))), 0.0, 1.0), float(3.8));
      const fluteRim = fresnel
        .mul(effBevel.mul(0.92).add(abs(n.x).mul(canyonFace).mul(0.28)))
        .mul(float(0.24).add(uLevel.mul(0.30)).add(uImpact.mul(0.45)))
        .mul(effectiveAo)
        .mul(canyonVis)
        .mul(floorOcc);

      // 4. Physical Area/Line-Light Bounce from the ONE Razor-Thin Cobalt-Indigo Datum Light Plane at y = uPlaneY
      const nearestPlaneP = vec3(
        clamp(p.x, float(-26.0), float(26.0)),
        uPlaneY,
        clamp(p.z, float(-115.0), float(-18.0))
      );
      const toPlane = nearestPlaneP.sub(p);
      const distPlane = length(toPlane);
      const lPlane = toPlane.div(max(distPlane, float(0.001)));
      const nDotLPlane = max(dot(n, lPlane), float(0.0));
      const specPlane = ggxSpec(n, vDir, lPlane, roughness, mix(f0, float(0.26), effBevel));

      const dyPlane = abs(p.y.sub(uPlaneY));
      const radialAtten = float(1.0).div(float(1.0).add(distPlane.mul(distPlane).mul(0.0024)));
      const verticalAtten = exp(dyPlane.negate().mul(0.036));
      const lateralGate = smoothstep(float(54.0), float(22.0), abs(p.x));
      const planeAtten = radialAtten.mul(verticalAtten).mul(lateralGate).mul(canyonVis);

      // Crisp razor intersection seam where the datum plane physically slices the canyon monoliths
      const datumSlice = exp(dyPlane.negate().mul(2.5))
        .mul(smoothstep(float(48.0), float(22.0), abs(p.x)))
        .mul(smoothstep(float(0.14), float(0.62), canyonFace))
        .mul(effBevel.mul(0.95).add(0.55))
        .mul(uPlanePower)
        .mul(1.12);

      const cobaltBounce = uAccentCol
        .mul(planeAtten)
        .mul(uPlanePower)
        .mul(
          albedo.mul(nDotLPlane).mul(2.7)
            .add(vec3(specPlane.mul(2.95)))
        )
        .mul(effectiveAo.mul(0.70).add(0.30));

      const cobaltSliceCol = mix(uAccentCol, vec3(0.74, 0.90, 1.54), float(0.42)).mul(datumSlice);

      // Crisp specular-only strobe/impact glint strictly on chamfered bevel edges of fractured monoliths (zero flat face fill!)
      const bevelSpark = effBevel
        .mul(smoothstep(float(0.14), float(0.88), fracAmt))
        .mul(specKey.mul(1.75).add(specCounter.mul(1.45)).add(specPlane.mul(2.15)).add(fresnel.mul(0.55)))
        .mul(float(0.65).add(uImpact.mul(1.15)).add(uStrobe.mul(1.25)));
      const bevelSparkCol = mix(vec3(0.96, 0.98, 1.0), uAccentCol, float(0.30)).mul(bevelSpark);

      const lit = directKey
        .add(directCounter)
        .add(directFill)
        .add(vec3(fluteRim))
        .add(cobaltBounce)
        .add(cobaltSliceCol)
        .add(bevelSparkCol);

      // Clean atmospheric extinction into literal #000000 void on distance, outer flanks, zenith, and bottom abyss
      const distCam = length(p.sub(uCamPos));
      const depthAbyss = exp(max(float(0.0), distCam.sub(128.0)).negate().mul(0.0115));
      const outerAbyss = smoothstep(float(58.0), float(33.0), abs(p.x));
      const heightFade = smoothstep(float(282.0), float(175.0), p.y);
      const bottomAbyss = pow(smoothstep(float(-46.0), float(-14.0), p.y), float(1.35));
      const col = lit.mul(depthAbyss).mul(outerAbyss).mul(heightFade).mul(bottomAbyss);

      // Crisp linear black toe: transitions cleanly from dark obsidian Z1 (~0.09+ sRGB) into literal #000000 void
      // so flat shadowed flanks never linger in the 0.04..0.08 luma-key leak band.
      const lum = luminance(col);
      const toe = smoothstep(float(0.0045), float(0.0115), lum);
      return vec4(col.mul(toe), 1.0);
    })();

    const latticeMesh = new THREE.Mesh(instGeo, slabMat);
    latticeMesh.frustumCulled = false;
    scene.add(latticeMesh);

    // === ONE Razor-Thin OKLCH Cobalt-Indigo Datum Light Plane slicing cleanly across the chasm ===
    const bladeMat = new THREE.MeshBasicNodeMaterial({
      side: THREE.DoubleSide,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    bladeMat.fragmentNode = Fn(() => {
      const u = uv();
      // Razor-thin sharp optical core + crisp narrow aura (zero fuzzy blobs!)
      const d = abs(u.y.sub(0.5)).mul(2.0);
      const razorCore = exp(d.negate().mul(34.0));
      const tightHalo = exp(d.negate().mul(9.0)).mul(0.18);
      const xSpan = smoothstep(float(0.0), float(0.14), u.x).mul(smoothstep(float(1.0), float(0.86), u.x));
      // Subtle Ryoji Ikeda precision micro-modulation along the laser datum
      const tick = float(0.92).add(sin(u.x.mul(36.0).add(uDriftPhase.mul(0.7))).mul(0.08));
      const intensity = razorCore.add(tightHalo).mul(xSpan).mul(tick).mul(uPlaneCoreGain);
      const coreTint = mix(uAccentCol.mul(1.15), vec3(0.76, 0.90, 1.52), smoothstep(float(1.1), float(3.2), intensity));
      return vec4(coreTint.mul(intensity), 1.0);
    })();

    // Single razor-thin horizontal datum light line spanning the foreground-to-mid canyon gap
    const bladeMesh = new THREE.Mesh(new THREE.PlaneGeometry(88, 3.6), bladeMat);
    bladeMesh.position.set(0.0, rig.planeY, -34.0);
    bladeMesh.rotation.x = 0.68;
    scene.add(bladeMesh);

    const renderPipeline = new THREE.RenderPipeline(renderer);
    const scenePass = pass(scene, camera);
    const sceneColor = scenePass.getTextureNode("output");
    const sceneDepth = scenePass.getTextureNode("depth");

    if (isValue) {
      renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = 1.08;
      renderPipeline.outputNode = vec4(vec3(luminance(sceneColor.rgb)), 1.0);
    } else {
      renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = 1.08;
      const bloomSrc = min(sceneColor, vec4(3.8, 3.8, 3.8, 1.0));
      const bloomPass = bloom(bloomSrc, rig.bloomStrength, rig.bloomRadius, rig.bloomThreshold);
      // Gate bloom strictly on empty chasm sky pixels so ink-black negative space stays Y = 0.0000 for Magic luma key!
      const isSky = sceneDepth.x.greaterThan(0.9999);
      const skyBloomGate = smoothstep(float(0.18), float(0.52), luminance(bloomPass.rgb));
      const gatedBloom = isSky.select(bloomPass.rgb.mul(skyBloomGate), bloomPass.rgb);
      const compRgb = sceneColor.rgb.add(gatedBloom);
      // Preserve sculpted Zone-1 dark midtones on geometry while crushing sub-threshold flat floor haze
      const cleanFloor = isSky.select(
        smoothstep(float(0.006), float(0.018), luminance(compRgb)),
        smoothstep(float(0.0045), float(0.0115), luminance(compRgb))
      );
      renderPipeline.outputNode = vec4(compRgb.mul(cleanFloor), 1.0);
    }

    return {
      render() {
        renderPipeline.render();
      },
      telemetry() {
        return {
          activeInstanceCount: INSTANCE_COUNT,
          shaderPasses: isValue ? 1 : 2,
          raymarchSteps: 0,
        };
      },
    };
  },
});

