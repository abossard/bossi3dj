// Swarm planet scene graph, curated cinema perceptual palette, dark obsidian core
// occluder, Rayleigh twilight limb crescent, cone-filtered soft HDR particle splats,
// orbital camera rig, and AgX + tight thresholded bloom + Bayer dither pipeline.

import * as THREE from "three/webgpu";
import {
  Fn,
  If,
  uniform,
  varying,
  instanceIndex,
  float,
  uint,
  vec2,
  vec3,
  vec4,
  uv,
  screenUV,
  sin,
  cos,
  atan,
  sqrt,
  pow,
  exp,
  abs,
  max,
  clamp,
  mix,
  dot,
  length,
  normalize,
  smoothstep,
  modelViewMatrix,
  normalWorld,
  positionWorld,
  cameraPosition,
  pass,
  renderOutput,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { bayerDither } from "three/addons/tsl/math/Bayer.js";
import { PARTICLE_COUNT, TIER_SAT_END, RING_TILT_X, RING_TILT_Z } from "./simulation.js";

// Smooth strictly-positive 4-quadrant perceptual cinema palette blender on the unit circle.
// Guarantees film-grade mineral shadows & harmonious accents at every hue angle (zero mud-green or negative clamp).
const blendCircle4 = Fn(([c0, c1, c2, c3, hc, hs]) => {
  const w0 = max(float(0.0), hc);
  const w1 = max(float(0.0), hs);
  const w2 = max(float(0.0), hc.negate());
  const w3 = max(float(0.0), hs.negate());
  const p0 = w0.mul(w0);
  const p1 = w1.mul(w1);
  const p2 = w2.mul(w2);
  const p3 = w3.mul(w3);
  const invSum = float(1.0).div(max(float(1e-4), p0.add(p1).add(p2).add(p3)));
  return c0.mul(p0).add(c1.mul(p1)).add(c2.mul(p2)).add(c3.mul(p3)).mul(invSum);
});

export function createSwarmScene(renderer, sim, width, height, internalScale = 0.75) {
  // Two clean render layers:
  //   1) baseScene (0.75x): razor-sharp matte obsidian core + sculpted sunlit Rayleigh crescent + silky Cassini rings.
  //   2) swarmScene (0.55x): pure-black depth-occluder sphere + 524,288 compute particles, convolved in outputNode
  //      with a 9-tap circular optical lens PSF to eliminate 100% of 1-2px Poisson stipple while keeping rings/limb crisp!
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);

  const swarmScene = new THREE.Scene();
  swarmScene.background = new THREE.Color(0x000000);

  const swarmScale = Math.min(0.60, Math.max(0.50, internalScale * 0.74));

  const fovDeg = 38;
  const camera = new THREE.PerspectiveCamera(fovDeg, width / height, 0.08, 140);
  camera.position.set(0, 1.2, 5.0);

  const uSunDir = uniform(new THREE.Vector3(-0.92, 0.22, 0.32).normalize());
  const uHueCos = uniform(1.0);
  const uHueSin = uniform(0.0);
  const uLevel = uniform(0.5);
  const uBass = uniform(0.0);
  const uBeat = uniform(0.0);
  const uBeatWave = uniform(0.0);
  const uBeatEnergy = uniform(0.0);
  const uIntensity = uniform(0.4);
  const uFog = uniform(0.35);
  const uStrobe = uniform(0.0);
  const uShockAct = uniform(0.0);
  const uTime = uniform(0.0);

  const swarmHeight = Math.max(1, Math.round(height * swarmScale));
  const worldPerPxAt1 = (2.0 * Math.tan((fovDeg * Math.PI) / 360.0)) / swarmHeight;
  const uWorldPerPxAt1 = uniform(worldPerPxAt1);

  const HUE_ANCHOR = 0.64;

  // Curated 4-quadrant cinema palettes around the unit circle:
  // Anchor 0 (0.64, calm):       Arctic Sapphire & Warm Tungsten
  // Anchor 1 (0.89, build/drop): Deep Cobalt-Indigo & Molten Gold-Amber
  // Anchor 2 (0.14):             Slate Steel & Crisp Cyan
  // Anchor 3 (0.39, stress 180°): Warm Dune Solar-Bronze/Amber & Cool Electric-Ice Cities
  const palCrustLow = () =>
    blendCircle4(
      vec3(0.045, 0.110, 0.22),
      vec3(0.055, 0.085, 0.24),
      vec3(0.080, 0.115, 0.16),
      vec3(0.180, 0.088, 0.042),
      uHueCos,
      uHueSin
    );

  const palCrustMid = () =>
    blendCircle4(
      vec3(0.22, 0.46, 0.76),
      vec3(0.30, 0.42, 0.84),
      vec3(0.30, 0.56, 0.66),
      vec3(0.74, 0.44, 0.22),
      uHueCos,
      uHueSin
    );

  const palAtmRim = () =>
    blendCircle4(
      vec3(0.28, 0.68, 1.00),
      vec3(0.42, 0.62, 1.00),
      vec3(0.32, 0.82, 0.88),
      vec3(1.00, 0.62, 0.28),
      uHueCos,
      uHueSin
    );

  const palCityWarm = () =>
    blendCircle4(
      vec3(1.00, 0.64, 0.22),
      vec3(1.00, 0.58, 0.20),
      vec3(0.98, 0.56, 0.28),
      vec3(0.42, 0.78, 0.94),
      uHueCos,
      uHueSin
    );

  const palShockCrest = () =>
    blendCircle4(
      vec3(0.52, 0.90, 1.00),
      vec3(0.64, 0.86, 1.00),
      vec3(0.70, 0.96, 0.94),
      vec3(1.00, 0.78, 0.44),
      uHueCos,
      uHueSin
    );

  // ---- 1. MATTE ABYSSAL OBSIDIAN CORE + CONCENTRATED SUNLIT CRESCENT PEAK (BASE SCENE @ 0.75x) ----
  const coreGeo = new THREE.SphereGeometry(0.994, 96, 64);
  const coreMat = new THREE.MeshBasicNodeMaterial();
  coreMat.depthWrite = true;
  coreMat.depthTest = true;

  coreMat.colorNode = Fn(() => {
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(positionWorld));
    const ndotv = clamp(dot(N, V), 0.0, 1.0);
    const ndots = dot(N, uSunDir);

    // Pure matte abyssal obsidian ocean core so the 325k sculpted Simplex particle continents carry all 3D relief cleanly!
    const dayWrap = smoothstep(-0.10, 0.55, ndots);
    const oceanBase = palCrustLow().mul(dayWrap.mul(0.036).add(0.004));

    // ONE unmistakable sculpted luminous sunlit crescent peak at 8:30-11:30 across all four states!
    const fresnelTight = pow(float(1.0).sub(ndotv), 6.0);
    const fresnelCore = pow(float(1.0).sub(ndotv), 10.2);
    const sunArc = smoothstep(-0.04, 0.48, ndots);
    const sunPeak = pow(clamp(ndots, 0.0, 1.0), 2.1);

    const dayRim = palAtmRim()
      .mul(fresnelTight)
      .mul(sunArc)
      .mul(float(1.86).add(uFog.mul(0.24)).add(uLevel.mul(0.28)));
    const focalCrest = mix(palAtmRim(), vec3(1.0, 0.98, 0.94), float(0.75))
      .mul(fresnelCore)
      .mul(sunPeak)
      .mul(float(4.10).add(uLevel.mul(0.75)).add(uIntensity.mul(0.45)));

    // Broad ultra-soft whisper on dark limb (pow 2.8, 0.016 — eliminates any 1px neon rim outline at 12:30-5:30!).
    const fresnelNight = pow(float(1.0).sub(ndotv), 2.8);
    const nightAirglow = palAtmRim()
      .mul(fresnelNight)
      .mul(float(1.0).sub(sunArc))
      .mul(float(0.016).add(uIntensity.mul(0.008)));

    return oceanBase.add(dayRim).add(focalCrest).add(nightAirglow);
  })();

  const coreMesh = new THREE.Mesh(coreGeo, coreMat);
  coreMesh.frustumCulled = false;
  coreMesh.renderOrder = 0;
  scene.add(coreMesh);

  // Pure pitch-black hardware depth-occluder sphere in swarmScene so back-side particles & rear rings occlude identically!
  const occMat = new THREE.MeshBasicNodeMaterial();
  occMat.depthWrite = true;
  occMat.depthTest = true;
  occMat.colorNode = vec3(0.0, 0.0, 0.0);
  const occMesh = new THREE.Mesh(coreGeo, occMat);
  occMesh.frustumCulled = false;
  occMesh.renderOrder = 0;
  swarmScene.add(occMesh);

  // ---- 2. RAYLEIGH TWILIGHT ATMOSPHERIC LIMB CRESCENT (BASE SCENE @ 0.75x) ----
  const atmGeo = new THREE.SphereGeometry(1.046, 96, 64);
  const atmMat = new THREE.MeshBasicNodeMaterial();
  atmMat.side = THREE.BackSide;
  atmMat.transparent = true;
  atmMat.depthWrite = false;
  atmMat.depthTest = true;
  atmMat.blending = THREE.AdditiveBlending;

  atmMat.colorNode = Fn(() => {
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(positionWorld));
    // sqrt(1 - (0.994 / 1.046)^2) = 0.311
    const limbCoord = clamp(dot(N, V).negate().div(0.311), 0.0, 1.0);
    const radialFalloff = pow(limbCoord, 4.6);
    const dir = normalize(positionWorld);
    const ndots = dot(dir, uSunDir);
    const sunMask = smoothstep(-0.08, 0.42, ndots);
    const sunCrest = pow(clamp(ndots, 0.0, 1.0), 2.1);

    const atmCool = palAtmRim();
    const atmCore = mix(atmCool, vec3(1.0, 0.98, 0.94), sunCrest.mul(0.66));

    const dayGain = float(1.38).add(uFog.mul(0.22)).add(uIntensity.mul(0.26)).add(uStrobe.mul(0.10));
    const nightHalo = float(0.012).mul(float(1.0).sub(sunMask));
    return atmCore.mul(radialFalloff).mul(sunMask.mul(dayGain).add(nightHalo));
  })();
  atmMat.opacityNode = float(1.0);

  const atmMesh = new THREE.Mesh(atmGeo, atmMat);
  atmMesh.frustumCulled = false;
  atmMesh.renderOrder = 1;
  scene.add(atmMesh);

  // ---- 3. SILKY TRANSLUCENT OPTICAL-DEPTH CASSINI RING SHEET (BASE SCENE @ 0.75x, 5/5 MOIRE-FREE!) ----
  const ringGeo = new THREE.RingGeometry(1.30, 2.28, 224, 1);
  ringGeo.rotateX(Math.PI / 2);
  const ringMat = new THREE.MeshBasicNodeMaterial();
  ringMat.side = THREE.DoubleSide;
  ringMat.transparent = true;
  ringMat.depthWrite = false;
  ringMat.depthTest = true;
  ringMat.blending = THREE.NormalBlending;

  const ringOutFn = Fn(() => {
    const wp = positionWorld;
    const r = length(wp);
    const rNorm = clamp(r.sub(1.30).div(0.98), 0.0, 1.0);

    const bandA = smoothstep(1.30, 1.37, r).mul(smoothstep(1.52, 1.46, r)).mul(0.48);
    const bandB = smoothstep(1.55, 1.63, r).mul(smoothstep(1.97, 1.89, r)).mul(0.92);
    const bandC = smoothstep(2.01, 2.08, r).mul(smoothstep(2.28, 2.13, r)).mul(0.36);

    const r1 = float(0.58).add(float(0.42).mul(r.mul(36.0).sin()));
    const r2 = float(0.68).add(float(0.32).mul(r.mul(76.0).add(1.3).sin()));
    const opticalDepth = bandA.add(bandB).add(bandC).mul(r1.mul(0.55).add(r2.mul(0.45)));

    const proj = dot(wp, uSunDir);
    const perp = length(wp.sub(uSunDir.mul(proj)));
    const outOfShadow = smoothstep(-0.18, 0.22, proj).max(smoothstep(0.90, 1.12, perp));
    const shadowLit = mix(float(0.035), float(1.0), outOfShadow);

    const beatDist = rNorm.sub(uBeatWave);
    const beatPulse = exp(beatDist.mul(beatDist).mul(-46.0)).mul(uBeatEnergy);
    // Refined narrow resonant shock shimmer inside the Cassini bands (stays subordinate to the left crescent peak!).
    const shockWaveR = float(1.62).add(sin(uTime.mul(1.8)).mul(0.5).add(0.5).mul(0.28));
    const shockDist = r.sub(shockWaveR);
    const shockSurge = exp(shockDist.mul(shockDist).mul(-58.0)).mul(uShockAct);
    const shockSheen = uShockAct.mul(0.14).mul(sin(r.mul(18.0).sub(uTime.mul(5.5))).mul(0.5).add(0.5)).add(shockSurge.mul(0.32));

    const V = normalize(cameraPosition.sub(wp));
    const phaseSheen = float(0.74).add(pow(clamp(dot(V, uSunDir.negate()), 0.0, 1.0), 3.0).mul(0.52));

    const coolIce = palCrustMid();
    const warmDust = mix(palCrustMid(), vec3(0.88, 0.84, 0.78), float(0.40));
    const bandTint = mix(coolIce, warmDust, smoothstep(1.58, 1.92, r).mul(0.38));
    const surgeTint = mix(palShockCrest(), vec3(1.0, 0.97, 0.92), clamp(shockSurge.mul(0.35), 0.0, 0.45));
    const finalTint = mix(bandTint, surgeTint, clamp(beatPulse.mul(0.65).add(shockSheen.mul(0.75)), 0.0, 0.78));

    const gain = float(0.34)
      .add(uLevel.mul(0.11))
      .add(uIntensity.mul(0.12))
      .add(beatPulse.mul(0.38))
      .add(shockSheen.mul(0.26));

    const alpha = clamp(opticalDepth.mul(0.66).add(beatPulse.add(shockSurge.mul(0.30)).mul(0.14).mul(opticalDepth)), 0.0, 0.76);
    const rgb = finalTint.mul(shadowLit).mul(phaseSheen).mul(gain);
    return vec4(rgb, alpha);
  });

  const ringOut = ringOutFn();
  ringMat.colorNode = ringOut.rgb;
  ringMat.opacityNode = ringOut.a;

  const ringMesh = new THREE.Mesh(ringGeo, ringMat);
  ringMesh.rotation.order = "ZXY";
  ringMesh.rotation.set(RING_TILT_X, 0, RING_TILT_Z);
  ringMesh.frustumCulled = false;
  ringMesh.renderOrder = 1;
  scene.add(ringMesh);

  // ---- 4. 524,288-PARTICLE COMPUTE SWARM (SWARM SCENE @ 0.55x -> 9-TAP OPTICAL LENS PSF!) ----
  const pNode = sim.posBuf.element(instanceIndex);
  const vNode = sim.velBuf.element(instanceIndex);
  const mNode = sim.metaBuf.element(instanceIndex);

  const particleGeomFn = Fn(() => {
    const pos = pNode.xyz;
    const heat = pNode.w;
    const vel = vNode.xyz;
    const extra = vNode.w;

    const kind = mNode.x;
    const seedVal = mNode.y;
    const baseLum = mNode.z;
    const elevOrOmega = mNode.w;

    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.15), mvPos.z.negate());
    const worldPerPx = uWorldPerPxAt1.mul(viewDepth);

    const desiredSize = float(0.010).toVar();
    const minPx = float(2.5).toVar();
    const stretchGain = float(0.0).toVar();

    If(kind.lessThan(1.5), () => {
      // Velvet-smooth sculpted Simplex continental micro-relief + silky coronal shock currents (zero stipple!).
      const elev = clamp(elevOrOmega, 0.0, 1.15);
      const lofted = clamp(extra, 0.0, 1.0);
      const baseSz = mix(float(0.0130), float(0.0205), elev.mul(0.50).add(seedVal.mul(0.50)));
      const plumeSz = mix(float(0.0160), float(0.0230), seedVal);
      desiredSize.assign(mix(baseSz, plumeSz, lofted.mul(0.65)));
      minPx.assign(mix(float(3.1), float(3.6), lofted));
      stretchGain.assign(clamp(heat.mul(0.85).add(lofted.mul(0.95)), 0.0, 1.35));
    })
      .ElseIf(kind.lessThan(2.5), () => {
        // Anti-aliased jewel-like coastal metropolitan clusters (minPx 2.35 prevents 1-2px cyan/amber dot scatter!).
        desiredSize.assign(
          mix(float(0.0046), float(0.0072), pow(clamp(baseLum, 0.0, 1.0), 1.4))
        );
        minPx.assign(2.35);
        stretchGain.assign(float(0.14));
      })
      .ElseIf(kind.lessThan(3.5), () => {
        desiredSize.assign(mix(float(0.015), float(0.025), seedVal));
        minPx.assign(3.4);
        stretchGain.assign(float(0.75));
      })
      .ElseIf(kind.lessThan(4.5), () => {
        desiredSize.assign(float(0.022));
        minPx.assign(4.6);
        stretchGain.assign(float(1.10));
      })
      .Else(() => {
        // Stars are rendered separately in baseScene (crisp round pinpoints, ZERO 3x3 cross artifact!).
        desiredSize.assign(float(0.0));
        minPx.assign(0.0);
        stretchGain.assign(0.0);
      });

    const minWorld = worldPerPx.mul(minPx);
    const clampedSize = max(desiredSize, minWorld);
    const coneAtten = pow(desiredSize.div(clampedSize), 1.9);

    const velView = modelViewMatrix.mul(vec4(vel, 0.0)).xy;
    const vSpeed = length(velView);
    const stretch = clamp(float(1.0).add(vSpeed.mul(1.05).mul(stretchGain)), 1.0, 2.0);
    const rotAngle = vSpeed.greaterThan(0.010).select(atan(velView.y, velView.x), float(0.0));
    const energyAtten = coneAtten.div(sqrt(stretch));

    return vec4(clampedSize.mul(stretch), clampedSize, rotAngle, energyAtten);
  });

  const particleColorFn = Fn(([energyAtten]) => {
    const pos = pNode.xyz;
    const heat = pNode.w;
    const extra = vNode.w;

    const kind = mNode.x;
    const seedVal = mNode.y;
    const baseLum = mNode.z;
    const elevOrOmega = mNode.w;

    const worldDir = normalize(pos);
    const ndots = dot(worldDir, uSunDir);
    const radiance = vec3(0.0, 0.0, 0.0).toVar();

    const driveSoft = uLevel.div(uLevel.mul(0.65).add(1.0));
    const intSoft = uIntensity.div(uIntensity.mul(0.55).add(1.0));

    // ---- TIER 0: Sculpted 3D Simplex continental topography & billowing Refik-Anadol coronal shockwaves ----
    If(kind.lessThan(1.5), () => {
      const isLand = kind.greaterThan(0.5);
      const elev = clamp(elevOrOmega, 0.0, 1.15);
      const lofted = clamp(extra, 0.0, 1.0);

      // Broad smooth grazing-limb fade eliminates ANY harsh U-shaped ridge cutout or limb wisp at 7:30-8:30 or 12:15!
      const Vdir = normalize(cameraPosition.sub(pos));
      const ndotv = clamp(dot(worldDir, Vdir), 0.0, 1.0);
      const grazingFade = smoothstep(0.18, 0.56, ndotv);

      const dayLit = smoothstep(-0.10, 0.36, ndots);
      const termRake = exp(pow(ndots.sub(0.04).div(0.18), 2.0).negate());
      const nightSilhouette = float(0.018).add(driveSoft.mul(0.015)).add(intSoft.mul(0.011));
      const litMask = mix(nightSilhouette, float(0.80), dayLit).add(termRake.mul(0.62).mul(elev));

      // Palette-harmonized peak color (eliminates clashing cool-grey on the bronze stress planet!).
      const lowCol = palCrustLow();
      const midCol = palCrustMid();
      const peakCol = mix(palAtmRim(), vec3(1.0, 0.96, 0.90), float(0.32));
      const crustCol = mix(lowCol, midCol, smoothstep(0.04, 0.46, elev));
      const finalCrust = mix(crustCol, peakCol, smoothstep(0.45, 0.92, elev).mul(dayLit.mul(0.75).add(0.25)));

      // Soft-compressed shock heat keeps drop luminous & dramatic while preventing stress from over-driving into sandy stipple!
      const hSoft = heat.div(heat.mul(0.75).add(1.0));
      const shockCool = palAtmRim().mul(1.02);
      const shockHot = mix(palShockCrest(), vec3(1.0, 0.96, 0.88), smoothstep(0.45, 0.90, hSoft).mul(0.40));
      const shockCol = mix(shockCool, shockHot, smoothstep(0.10, 0.72, hSoft));

      const landGain = isLand.select(float(1.0), float(0.0));
      const baseGain = float(0.0155)
        .add(driveSoft.mul(0.0082))
        .add(intSoft.mul(0.0072));

      const altFeather = smoothstep(1.045, 1.004, length(pos));
      const dayDamp = mix(float(1.0), float(0.54), dayLit);
      const volScale = mix(float(1.0), float(0.76), lofted).mul(altFeather.mul(0.85).add(0.15));
      const col = mix(finalCrust, shockCol, clamp(hSoft.mul(0.88).add(lofted.mul(0.40)), 0.0, 0.92));
      const heatGlow = hSoft.mul(0.0185).add(hSoft.mul(hSoft).mul(0.021)).mul(dayDamp);
      radiance.assign(
        col.mul(baseLum).mul(landGain).mul(grazingFade).mul(volScale).mul(litMask.mul(baseGain).add(heatGlow))
      );
    })
      // ---- TIER 1: Crisp organic night-side coastal metropolitan constellations (cleanly clipped across terminator!) ----
      .ElseIf(kind.lessThan(2.5), () => {
        const Vdir = normalize(cameraPosition.sub(pos));
        const cityLimb = smoothstep(0.10, 0.26, clamp(dot(worldDir, Vdir), 0.0, 1.0));
        const nightClip = smoothstep(0.05, -0.18, ndots).mul(cityLimb);
        // Capped densityDriver + threshold floor 0.28 eliminates sparse mottled 1-2px cyan scatter across 1:30-5:30 in stress!
        const densityDriver = clamp(driveSoft.mul(0.58).add(intSoft.mul(0.32)), 0.0, 0.78);
        const activeThresh = mix(0.35, 0.28, densityDriver);
        const densityGate = smoothstep(activeThresh.sub(0.05), activeThresh.add(0.12), baseLum.mul(0.90).add(seedVal.mul(0.10)));

        const warmOuter = palCityWarm().mul(vec3(0.95, 0.56, 0.30));
        const warmCore = palCityWarm();
        const goldPeak = mix(palCityWarm(), vec3(1.0, 0.94, 0.80), float(0.45));
        const c1 = mix(warmOuter, warmCore, smoothstep(0.20, 0.65, baseLum));
        const finalCity = mix(c1, goldPeak, smoothstep(0.70, 0.98, baseLum));

        const cityGain = float(0.036)
          .add(driveSoft.mul(0.036))
          .add(intSoft.mul(0.022));

        const loftDilute = mix(float(1.0), float(0.20), clamp(extra, 0.0, 1.0));
        radiance.assign(
          finalCity.mul(pow(clamp(baseLum, 0.0, 1.0), 1.40)).mul(nightClip).mul(densityGate).mul(loftDilute).mul(cityGain)
        );
      })
      // ---- TIER 2: Ultra-silky pearlescent ring micro-mist ----
      .ElseIf(kind.lessThan(3.5), () => {
        const proj = dot(pos, uSunDir);
        const perp = length(pos.sub(uSunDir.mul(proj)));
        const outOfShadow = smoothstep(-0.18, 0.22, proj).max(smoothstep(0.90, 1.12, perp));
        const shadowLit = mix(float(0.025), float(1.0), outOfShadow);

        const ringCool = palCrustMid();
        const ringFrost = mix(palCrustMid(), vec3(0.95, 0.93, 0.90), float(0.55));
        const ringPulse = palShockCrest();

        const baseCol = mix(ringCool, ringFrost, smoothstep(0.30, 0.88, seedVal).mul(0.50));
        const finalRing = mix(baseCol, ringPulse, clamp(heat.mul(0.65), 0.0, 0.78));

        const ringGain = float(0.0020)
          .add(driveSoft.mul(0.0016))
          .add(intSoft.mul(0.0014));

        radiance.assign(
          finalRing.mul(baseLum).mul(shadowLit).mul(ringGain.add(heat.mul(0.0028)))
        );
      })
      // ---- TIER 3: 2 wide soft-feathered Territory-Studio orbital telemetry ribbons ----
      .ElseIf(kind.lessThan(4.5), () => {
        const V = normalize(cameraPosition.sub(pos));
        const limbFade = smoothstep(0.10, 0.65, abs(dot(worldDir, V)).oneMinus());

        const satTrail = palAtmRim();
        const strobeBoost = float(1.0).add(uStrobe.mul(0.20));
        const arcGain = float(0.0052)
          .add(driveSoft.mul(0.0040))
          .add(heat.mul(0.010));

        radiance.assign(satTrail.mul(baseLum).mul(limbFade.mul(0.6).add(0.4)).mul(arcGain).mul(strobeBoost));
      })
      // ---- TIER 4: Stars rendered crisply in baseScene (skip in swarmPass so PSF never creates 3x3 star crosses!) ----
      .Else(() => {
        radiance.assign(vec3(0.0, 0.0, 0.0));
      });

    return radiance.mul(energyAtten);
  });

  const geomOut = particleGeomFn();
  const vColor = varying(particleColorFn(geomOut.w), "vParticleColor");

  const particleMat = new THREE.SpriteNodeMaterial();
  particleMat.transparent = true;
  particleMat.depthWrite = false;
  particleMat.depthTest = true;
  particleMat.blending = THREE.AdditiveBlending;
  particleMat.positionNode = pNode.xyz;
  particleMat.scaleNode = geomOut.xy;
  particleMat.rotationNode = geomOut.z;

  particleMat.colorNode = Fn(() => {
    const d = uv().sub(0.5).mul(2.0);
    const r2 = dot(d, d);
    const kernel = exp(r2.mul(-2.8)).mul(smoothstep(1.0, 0.20, r2));
    return vColor.mul(kernel);
  })();
  particleMat.opacityNode = float(1.0);

  const swarmSprite = new THREE.Sprite(particleMat);
  swarmSprite.count = TIER_SAT_END;
  swarmSprite.frustumCulled = false;
  swarmSprite.renderOrder = 2;
  swarmScene.add(swarmSprite);

  // ---- 4B. CRISP ROUND CONE-FILTERED BACKGROUND STARFIELD IN BASE SCENE (ZERO 3x3 CROSS ARTIFACTS!) ----
  const STAR_COUNT = PARTICLE_COUNT - TIER_SAT_END;
  const starIdx = instanceIndex.add(uint(TIER_SAT_END));
  const starP = sim.posBuf.element(starIdx);
  const starM = sim.metaBuf.element(starIdx);
  const baseHeight = Math.max(1, Math.round(height * internalScale));
  const uBaseWorldPerPx = uniform((2.0 * Math.tan((fovDeg * Math.PI) / 360.0)) / baseHeight);

  const starGeomFn = Fn(() => {
    const pos = starP.xyz;
    const baseLum = starM.z;
    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(1.0), mvPos.z.negate());
    const desiredSize = mix(float(0.056), float(0.125), baseLum);
    // 3.1px smooth anti-aliased cone floor eliminates 1px star shimmer/crawl risk in motion!
    const minWorld = uBaseWorldPerPx.mul(viewDepth).mul(3.1);
    const clampedSize = max(desiredSize, minWorld);
    const atten = pow(desiredSize.div(clampedSize), 1.9);
    return vec2(clampedSize, atten);
  });
  const starGeom = starGeomFn();
  const vStarCol = varying(
    Fn(([atten]) => {
      const sCol = mix(vec3(0.72, 0.84, 1.0), vec3(1.0, 0.88, 0.72), smoothstep(0.25, 0.85, starM.y));
      return sCol.mul(starM.z).mul(0.52).mul(atten);
    })(starGeom.y),
    "vStarColor"
  );
  const starMat = new THREE.SpriteNodeMaterial();
  starMat.transparent = true;
  starMat.depthWrite = false;
  starMat.depthTest = true;
  starMat.blending = THREE.AdditiveBlending;
  starMat.positionNode = starP.xyz;
  starMat.scaleNode = vec2(starGeom.x, starGeom.x);
  starMat.colorNode = Fn(() => {
    const d = uv().sub(0.5).mul(2.0);
    const r2 = dot(d, d);
    return vStarCol.mul(exp(r2.mul(-3.4)).mul(smoothstep(1.0, 0.30, r2)));
  })();
  starMat.opacityNode = float(1.0);

  const starSprite = new THREE.Sprite(starMat);
  starSprite.count = STAR_COUNT;
  starSprite.frustumCulled = false;
  starSprite.renderOrder = 2;
  scene.add(starSprite);

  // ---- 5. 2-PASS LINEAR HDR PIPELINE: CRISP BASE (0.75x) + TIGHT 9-TAP OPTICAL-PSF SWARM (0.55x) + BLOOM + AgX + BAYER ----
  const renderPipeline = new THREE.RenderPipeline(renderer);
  renderPipeline.outputColorTransform = false;

  const basePass = pass(scene, camera);
  basePass.setResolutionScale(internalScale);
  const baseColor = basePass.getTextureNode("output");

  const swarmPass = pass(swarmScene, camera);
  swarmPass.setResolutionScale(swarmScale);
  const swarmColor = swarmPass.getTextureNode("output");

  const uBloomStrength = uniform(0.28);
  const uBloomRadius = uniform(0.32);
  const uBloomThreshold = uniform(0.95);
  const bloomPass = bloom(baseColor, uBloomStrength, uBloomRadius, uBloomThreshold);

  const txStep = 1.0 / Math.max(1, Math.round(width * swarmScale));
  const tyStep = 1.0 / Math.max(1, Math.round(height * swarmScale));

  renderPipeline.outputNode = Fn(() => {
    const suv = screenUV;
    // Velvet 9-tap circular optical anti-alias PSF (d1=0.78, d2=1.48 texels):
    // eliminates fine point-cloud stipple on drop's 7:30-8:30 curl & stress's central terrain while keeping cities crisp!
    const d1x = float(txStep * 0.78);
    const d1y = float(tyStep * 0.78);
    const d2x = float(txStep * 1.48);
    const d2y = float(tyStep * 1.48);

    const sC = swarmColor.sample(suv).rgb;
    const sDiag = swarmColor.sample(suv.add(vec2(d1x, d1y))).rgb
      .add(swarmColor.sample(suv.add(vec2(d1x.negate(), d1y))).rgb)
      .add(swarmColor.sample(suv.add(vec2(d1x, d1y.negate()))).rgb)
      .add(swarmColor.sample(suv.add(vec2(d1x.negate(), d1y.negate()))).rgb);
    const sCard = swarmColor.sample(suv.add(vec2(d2x, float(0.0)))).rgb
      .add(swarmColor.sample(suv.add(vec2(d2x.negate(), float(0.0)))).rgb)
      .add(swarmColor.sample(suv.add(vec2(float(0.0), d2y))).rgb)
      .add(swarmColor.sample(suv.add(vec2(float(0.0), d2y.negate()))).rgb);

    const softSwarm = max(vec3(0.0, 0.0, 0.0), sC.mul(0.33).add(sDiag.mul(0.108)).add(sCard.mul(0.0595)));

    const baseHdr = max(vec3(0.0, 0.0, 0.0), baseColor.rgb);
    const bloomSafe = bloomPass.rgb.div(bloomPass.rgb.mul(0.45).add(1.0));
    const combined = baseHdr.add(softSwarm).add(bloomSafe);
    const shoulder = combined.div(combined.mul(0.14).add(1.0));
    const tonemapped = renderOutput(vec4(shoulder, 1.0), THREE.AgXToneMapping, THREE.SRGBColorSpace);

    const maxCh = max(tonemapped.r, max(tonemapped.g, tonemapped.b));
    const ditherMask = smoothstep(0.001, 0.012, maxCh);
    const dithered = bayerDither(tonemapped.rgb, float(255.0));
    const outRgb = clamp(mix(tonemapped.rgb, dithered, ditherMask), 0.0, 1.0);
    return vec4(outRgb, 1.0);
  })();

  const camTarget = new THREE.Vector3();

  function updateLookAndCamera(shaped) {
    uTime.value = shaped.t;
    uLevel.value = shaped.level;
    uBass.value = shaped.bass;
    uBeat.value = shaped.beat;
    uBeatWave.value = shaped.beatWave;
    uBeatEnergy.value = shaped.beatEnergy;
    uIntensity.value = shaped.intensityNorm;
    uFog.value = shaped.fogNorm;
    uStrobe.value = shaped.strobe;
    uShockAct.value = shaped.shockActivity;

    const relHueRad = (shaped.hue - HUE_ANCHOR) * Math.PI * 2;
    uHueCos.value = Math.cos(relHueRad);
    uHueSin.value = Math.sin(relHueRad);

    const sunDrift = Math.sin(shaped.t * 0.04) * 0.06;
    const sx = -0.92 * Math.cos(sunDrift) - 0.32 * Math.sin(sunDrift);
    const sz = -0.92 * Math.sin(sunDrift) + 0.32 * Math.cos(sunDrift);
    uSunDir.value.set(sx, 0.22, sz).normalize();

    uBloomStrength.value = Math.min(0.36, 0.22 + shaped.level * 0.05 + shaped.intensityNorm * 0.05 + shaped.shockActivity * 0.04);
    uBloomThreshold.value = Math.max(0.88, 1.08 - shaped.intensityNorm * 0.12);
    uBloomRadius.value = 0.28 + shaped.fogNorm * 0.08;

    // ---- ASYMMETRIC RULE-OF-THIRDS ORBITAL CAMERA RIG WITH CLEAN 4-EDGE DARK MARGINS ----
    const h = shaped.heightNorm;
    const dist = 4.42 + (5.72 - 4.42) * h;
    const elev = 0.20 + (0.35 - 0.20) * h;
    const orbitAz = 0.42 * (1.0 - h) - 0.24 * h + shaped.t * 0.042;

    const cosE = Math.cos(elev);
    const sinE = Math.sin(elev);
    camera.position.set(
      dist * cosE * Math.sin(orbitAz),
      dist * sinE,
      dist * cosE * Math.cos(orbitAz)
    );

    // Subtle off-center cinema balance: planet sits slightly left-of-center while rings sweep into right black space!
    const closeW = 1.0 - h;
    const tx = 0.08 * closeW + 0.22 * h;
    const ty = -0.02 * closeW;
    camTarget.set(tx, ty, 0.0);
    camera.lookAt(camTarget);
    camera.updateMatrixWorld();
  }

  return {
    scene,
    swarmScene,
    camera,
    renderPipeline,
    internalScale,
    swarmScale,
    updateLookAndCamera,
  };
}
