// Swarm production scene graph and TSL materials (three/kit v0.5).
// Renders inside the kit's single HDR 4x MSAA scene pass -> linear-HDR grade -> Jimenez Karis bloom ->
// AgX + sRGB -> 12-step FXAA -> anti-ringing Catmull-Rom + black-safe IGN dither.
// Zero standalone RenderPipeline, BloomNode, tone mapping, or dither passes.
//
// Features:
//   - Matte obsidian Planet core + backlit eclipse crescent + atmospheric corona (sun_angle 0..1 consistent)
//   - Subordinate backing ring veil (<= 0.08 alpha; particles carry ring identity)
//   - Draw A (45,056 NormalBlending): 4 procedural archetypes (angular chipped shards, pinpoint glints,
//     velocity-stretched kinetic streaks, depth-softened far fragments) + near/mid/far depth hierarchy +
//     empty corner discard + live scale-tracking minPx energy conservation + orbit=0 near-camera guard
//   - Draw B (81,920 AdditiveBlending): fine ring dust, crust shock plumes, subtle far-plane deep dust
//   - Draw C (4,096 AdditiveBlending): warm cone-filtered twinkle-free deep-space stars
//   - Diagnostic ?layer= (core|atm|ring|debris|dust|cities|stars|all) and ?value=1 linear luminance view

import * as THREE from "three/webgpu";
import {
  Discard,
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
  sin,
  cos,
  atan,
  sqrt,
  pow,
  exp,
  abs,
  max,
  min,
  clamp,
  mix,
  dot,
  cross,
  length,
  normalize,
  smoothstep,
  fract,
  luminance,
  modelViewMatrix,
  normalWorld,
  positionWorld,
  cameraPosition,
} from "three/tsl";
import {
  PARTICLE_COUNT,
  TIER_CRUST_SHARD_END,
  TIER_FAR_DUST_END,
  RING_INNER_R,
  RING_OUTER_R,
  RING_TILT_X,
  RING_TILT_Z,
  ringCoreSpineWeight,
} from "./simulation.js";

// Strictly-positive 4-quadrant unit-circle palette blender.
// All 4 anchors reside strictly inside warm OKLCH 35..88 deg (sodium gold, amber, brass-ochre,
// sculpted copper-gold), guaranteeing <= 1% chromatic pixels in OKLCH 230..290 deg across /vj/hue 0..1.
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

const hgPhase = Fn(([cosA, g]) => {
  const g2 = g.mul(g);
  const denom = max(float(0.06), float(1.0).add(g2).sub(g.mul(2.0).mul(cosA)));
  return float(1.0).sub(g2).div(pow(denom, 1.5));
});

const HUE_ANCHOR = 0.64;

// Scratch vector for zero-allocation sun-direction view transform.
const _sunViewTmp = new THREE.Vector3();

export function createSwarmMaterials(sim, width, height, options = {}) {
  const valueMode = options.valueMode === true;
  const activeLayer = options.layer || "all";
  const diagLegacyCities = sim.diagLegacyCities === true;
  const useCornerDiscard = options.noDiscard !== true;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);

  const fovDeg = 36;
  const camera = new THREE.PerspectiveCamera(fovDeg, width / height, 0.08, 180);
  camera.position.set(0, 1.5, 4.8);
  camera.lookAt(0.04, -0.21, 0);
  camera.updateMatrixWorld(true);

  const uSunDir = uniform(new THREE.Vector3(-0.76, 0.26, -0.59).normalize());
  const uSunDirView = uniform(new THREE.Vector3(-0.76, 0.38, -0.52).normalize());
  const uHueCos = uniform(1.0);
  const uHueSin = uniform(0.0);
  const uLevel = uniform(0.5);
  const uBass = uniform(0.0);
  const uBeat = uniform(0.0);
  const uBeatWave = uniform(0.0);
  const uBeatEnergy = uniform(0.0);
  const uIntensity = uniform(0.5);
  const uStrobe = uniform(0.0);
  const uStrobeGlow = uniform(0.0);
  const uHitEnv = uniform(0.0);
  const uShockAct = uniform(0.0);
  const uBuildFactor = uniform(0.0);
  const uBreakdown = uniform(0.0);
  const uRupture = uniform(0.0);
  const uCamDist = uniform(5.05);
  const uTime = uniform(0.0);

  // Layer gating uniforms for Draw B (separates fine dust/plumes from Tier 5 far-dust/legacy-cities).
  const uDrawDust = uniform(activeLayer === "all" || activeLayer === "dust" ? 1.0 : 0.0);
  const uDrawTier5 = uniform(
    activeLayer === "all" || activeLayer === "cities" || activeLayer === "far_dust" ? 1.0 : 0.0
  );

  // Live screen-space projection factor updated every frame from ctx.post.scale and camera.fov.
  const uWorldPerPxAt1 = uniform((2.0 * Math.tan((fovDeg * Math.PI) / 360.0)) / Math.max(2, height));

  // Linear-HDR grade uniforms driven every frame without rebuilding kit post shaders.
  const uGradeShoulder = uniform(0.075);
  const uGradeStrobe = uniform(0.0);

  // Warm cinema palette anchors (all strictly OKLCH 38..90 deg; distinct warm shift across /vj/hue 0..1):
  //   0 (0.64, calm):       Pale Champagne Solar Gold & Deep Obsidian-Bronze  (~86 deg)
  //   1 (0.89, build/drop): Rich Molten Amber & Luminous Solar Gold           (~66 deg)
  //   2 (0.14):             Vivid Vermilion-Copper & Deep Furnace Umber       (~40 deg)
  //   3 (0.39, stress):     Sculpted Furnace Copper & Incandescent Gold       (~52 deg)
  const palLow = () =>
    blendCircle4(
      vec3(0.095, 0.052, 0.008),
      vec3(0.110, 0.038, 0.006),
      vec3(0.125, 0.020, 0.006),
      vec3(0.095, 0.024, 0.007),
      uHueCos,
      uHueSin
    );

  const palMid = () =>
    blendCircle4(
      vec3(0.98, 0.70, 0.110),
      vec3(0.98, 0.46, 0.042),
      vec3(0.96, 0.23, 0.024),
      vec3(0.98, 0.36, 0.048),
      uHueCos,
      uHueSin
    );

  const palRim = () =>
    blendCircle4(
      vec3(1.00, 0.87, 0.32),
      vec3(1.00, 0.72, 0.15),
      vec3(1.00, 0.48, 0.08),
      vec3(1.00, 0.68, 0.20),
      uHueCos,
      uHueSin
    );

  const palShock = () =>
    blendCircle4(
      vec3(1.00, 0.84, 0.28),
      vec3(1.00, 0.74, 0.20),
      vec3(1.00, 0.56, 0.12),
      vec3(1.00, 0.80, 0.32),
      uHueCos,
      uHueSin
    );

  const palCityLegacy = () =>
    blendCircle4(
      vec3(1.00, 0.56, 0.06),
      vec3(1.00, 0.48, 0.05),
      vec3(1.00, 0.42, 0.05),
      vec3(1.00, 0.54, 0.07),
      uHueCos,
      uHueSin
    );

  // Analytical smooth grazing-limb occlusion for ring geometry passing behind the planet sphere (R = 0.996).
  // Prevents hard depth-buffer slicing of flat sprite quads and silhouette polygon faceting along the back ring
  // while leaving foreground rings (dot(pos, rayDir) < 0) unattenuated (1.0).
  const planetLimbOcclusion = Fn(([pos, halfWorld]) => {
    const toPos = pos.sub(cameraPosition);
    const dist = max(float(0.25), length(toPos));
    const rayDir = toPos.div(dist);
    const behind = smoothstep(float(0.05), float(0.30), dot(pos, rayDir));
    const b = length(cross(cameraPosition, rayDir));
    const halfAtSphere = halfWorld.mul(min(float(1.0), uCamDist.div(dist)));
    const innerEdge = float(0.994).add(halfAtSphere.mul(0.35));
    const outerEdge = innerEdge.add(0.045);
    const limbVis = smoothstep(innerEdge, outerEdge, b);
    return mix(float(1.0), limbVis, behind);
  });

  // ---- 1. MATTE OBSIDIAN PLANET CORE + SUN-ANGLE-CONSISTENT CRESCENT ----
  const coreGeo = new THREE.SphereGeometry(0.996, 160, 112);
  const coreMat = new THREE.MeshBasicNodeMaterial();
  coreMat.name = "Swarm_PlanetCore";
  coreMat.depthWrite = true;
  coreMat.depthTest = true;

  const coreColorOn = activeLayer === "all" || activeLayer === "core";
  coreMat.colorNode = coreColorOn
    ? Fn(() => {
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(positionWorld));
    const ndotv = clamp(dot(N, V), 0.0, 1.0);
    const ndots = dot(N, uSunDir);

    // sunForward rises gently when /vj/sun_angle turns from backlit eclipse (0) to wide lit side (1).
    const sunForward = smoothstep(-0.55, 0.35, uSunDir.z);

    // Near dark face stays deep obsidian (calm at sun_angle=0.4 has sunForward ~ 0.002 and stays identical);
    // wider lit angles use a strictly monotonic, gamma-aware spherical falloff with zero terminator shelf.
    const calmWrap = smoothstep(-0.08, 0.68, ndots);
    const calmBase = palLow().mul(calmWrap.mul(0.032).add(0.002));
    const dayLin = pow(smoothstep(-0.22, 0.94, ndots), 2.5);
    const duskCol = palLow().mul(0.85).add(palMid().mul(0.032));
    const sunlitCol = palLow().mul(1.35).add(palMid().mul(0.048));
    const litBase = mix(duskCol, sunlitCol, dayLin).mul(dayLin.mul(0.24)).add(palLow().mul(0.002));
    const obsidianBase = mix(calmBase, litBase, sunForward);

    // Concentrated backlit solar-eclipse crescent along the sunlit limb.
    const fresnelTight = pow(float(1.0).sub(ndotv), 5.6);
    const fresnelRazor = pow(float(1.0).sub(ndotv), 11.0);
    const sunArc = smoothstep(-0.18, 0.42, ndots);
    const sunPeak = pow(clamp(ndots.add(0.08), 0.0, 1.0), 2.3);
    const forwardClipGuard = mix(float(1.0), float(0.66), sunForward);
    const breakdownDim = float(1.0).sub(uBreakdown.mul(0.22));

    const rimWarm = palRim()
      .mul(fresnelTight)
      .mul(sunArc)
      .mul(
        float(2.25)
          .add(uLevel.mul(0.85))
          .add(uIntensity.mul(0.55))
          .add(uBeat.mul(0.22))
          .add(uStrobeGlow.mul(0.32))
      )
      .mul(forwardClipGuard)
      .mul(breakdownDim);

    const focalCrest = mix(palRim(), vec3(1.0, 0.96, 0.86), float(0.76))
      .mul(fresnelRazor)
      .mul(sunPeak)
      .mul(
        float(6.40)
          .add(uLevel.mul(1.85))
          .add(uShockAct.mul(2.15))
          .add(uHitEnv.mul(1.65))
          .add(uStrobe.mul(1.40))
          .add(uStrobeGlow.mul(0.50))
          .add(uBeatEnergy.mul(1.35))
      )
      .mul(forwardClipGuard)
      .mul(breakdownDim);

    // Subtle dark-side whisper (never lifts the night disc center or creates orange limb streaks).
    const nightWhisper = palLow().mul(pow(float(1.0).sub(ndotv), 3.8)).mul(0.025);

    return obsidianBase.add(rimWarm).add(focalCrest).add(nightWhisper);
  })()
    : vec3(0.0, 0.0, 0.0);

  const coreMesh = new THREE.Mesh(coreGeo, coreMat);
  coreMesh.name = "Swarm_Core";
  coreMesh.frustumCulled = false;
  coreMesh.renderOrder = 0;
  // Always keep coreMesh visible so depth occlusion works identically in isolated ?layer= views.
  coreMesh.visible = true;
  scene.add(coreMesh);

  // ---- 2. BACKLIT ECLIPSE ATMOSPHERIC CORONA & DIAMOND-RING FLARE ----
  const atmGeo = new THREE.SphereGeometry(1.095, 128, 96);
  const atmMat = new THREE.MeshBasicNodeMaterial();
  atmMat.name = "Swarm_Atmosphere";
  atmMat.side = THREE.BackSide;
  atmMat.transparent = true;
  atmMat.depthWrite = false;
  atmMat.depthTest = true;
  atmMat.blending = THREE.AdditiveBlending;

  atmMat.colorNode = Fn(() => {
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(positionWorld));
    const limbCoord = clamp(dot(N, V).negate().div(0.415), 0.0, 1.0);
    const radialFalloff = pow(limbCoord, 4.3);
    const dir = normalize(positionWorld);
    const ndots = dot(dir, uSunDir);
    const sunArc = smoothstep(-0.18, 0.46, ndots);

    const viewRay = V.negate();
    const eclipseAlign = clamp(dot(viewRay, uSunDir), 0.0, 1.0);
    const flarePeak = pow(eclipseAlign, 16.0).mul(pow(limbCoord, 1.8));
    const sunForward = smoothstep(-0.55, 0.35, uSunDir.z);
    const forwardAtten = mix(float(1.0), float(0.58), sunForward);
    const breakdownDim = float(1.0).sub(uBreakdown.mul(0.24));

    const coronaCol = mix(palRim(), vec3(1.0, 0.94, 0.80), pow(clamp(ndots.add(0.15), 0.0, 1.0), 2.0).mul(0.50));
    const flareCol = mix(palRim(), vec3(1.0, 0.97, 0.88), float(0.82));

    const coronaGain = float(1.30)
      .add(uLevel.mul(0.55))
      .add(uIntensity.mul(0.42))
      .add(uBass.mul(0.22))
      .add(uStrobeGlow.mul(0.28))
      .mul(forwardAtten)
      .mul(breakdownDim);

    const flareGain = float(5.80)
      .add(uLevel.mul(2.10))
      .add(uShockAct.mul(1.65))
      .add(uStrobe.mul(1.35))
      .mul(forwardAtten)
      .mul(breakdownDim);

    return coronaCol.mul(radialFalloff).mul(sunArc).mul(coronaGain).add(flareCol.mul(flarePeak).mul(flareGain));
  })();
  atmMat.opacityNode = float(1.0);

  const atmMesh = new THREE.Mesh(atmGeo, atmMat);
  atmMesh.name = "Swarm_Atmosphere";
  atmMesh.frustumCulled = false;
  atmMesh.renderOrder = 1;
  atmMesh.visible = activeLayer === "all" || activeLayer === "atm";
  scene.add(atmMesh);

  // ---- 3. SUBORDINATE BACKING RING VEIL (<= 0.08 alpha; particles carry the ring silhouette) ----
  const ringGeo = new THREE.RingGeometry(RING_INNER_R, RING_OUTER_R, 180, 1);
  ringGeo.rotateX(Math.PI / 2);
  const ringMat = new THREE.MeshBasicNodeMaterial();
  ringMat.name = "Swarm_RingVeil";
  ringMat.side = THREE.DoubleSide;
  ringMat.transparent = true;
  ringMat.depthWrite = false;
  ringMat.depthTest = true;
  ringMat.blending = THREE.NormalBlending;

  const ringMistFn = Fn(() => {
    const wp = positionWorld;
    const r = length(wp);
    const bandA = smoothstep(RING_INNER_R, RING_INNER_R + 0.05, r).mul(smoothstep(1.43, 1.39, r)).mul(0.42);
    const bandB = smoothstep(1.47, 1.53, r).mul(smoothstep(1.74, 1.69, r)).mul(0.95);
    const bandC = smoothstep(1.85, 1.90, r).mul(smoothstep(RING_OUTER_R, RING_OUTER_R - 0.08, r)).mul(0.42);
    const density = bandA.add(bandB).add(bandC);

    const proj = dot(wp, uSunDir);
    const perp = length(wp.sub(uSunDir.mul(proj)));
    const outOfShadow = smoothstep(-0.12, 0.18, proj).max(smoothstep(0.84, 1.16, perp));
    const shadowLit = mix(float(0.012), float(1.0), outOfShadow);

    const viewRay = normalize(wp.sub(cameraPosition));
    const fwd = clamp(hgPhase(dot(viewRay, uSunDir), float(0.48)).mul(0.55), 0.30, 2.25);

    const calmWeight = mix(float(1.0), float(0.14), clamp(uBuildFactor.mul(0.75).add(uRupture.mul(0.60)), 0.0, 1.0));
    const limbOcc = planetLimbOcclusion(wp, float(0.0));
    const alpha = clamp(density.mul(0.08).mul(calmWeight), 0.0, 0.08).mul(limbOcc);
    const rgb = palMid().mul(shadowLit).mul(fwd).mul(float(0.14).add(uLevel.mul(0.05))).mul(limbOcc);
    return vec4(rgb, alpha);
  });

  const ringMistOut = ringMistFn();
  ringMat.colorNode = ringMistOut.rgb;
  ringMat.opacityNode = ringMistOut.a;

  const ringMesh = new THREE.Mesh(ringGeo, ringMat);
  ringMesh.name = "Swarm_RingVeil";
  ringMesh.rotation.order = "ZXY";
  ringMesh.rotation.set(RING_TILT_X, 0, RING_TILT_Z);
  ringMesh.frustumCulled = false;
  ringMesh.renderOrder = 1;
  ringMesh.visible = activeLayer === "all" || activeLayer === "ring";
  scene.add(ringMesh);

  // ---- 4. DRAW A: 4-ARCHETYPE DISCRETE LIT DEBRIS, SHARDS, GLINTS & STREAKS (NormalBlending) ----
  const dPos = sim.posBuf.element(instanceIndex);
  const dVel = sim.velBuf.element(instanceIndex);
  const dHome = sim.homeBuf.element(instanceIndex);
  const dMeta = sim.metaBuf.element(instanceIndex);

  const debrisGeomFn = Fn(() => {
    const pos = dPos.xyz;
    const heat = dPos.w;
    const vel = dVel.xyz;
    const disp = dVel.w;

    const kind = dMeta.x;
    const seedVal = dMeta.y;
    const sizeTier = dMeta.w;
    const h2 = fract(seedVal.mul(17.371));

    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.25), mvPos.z.negate());
    const worldPerPx = uWorldPerPxAt1.mul(viewDepth);
    const depthNorm = clamp(viewDepth.sub(uCamDist.sub(2.25)).div(4.5), 0.0, 1.0);

    const velView = modelViewMatrix.mul(vec4(vel, 0.0)).xy;
    const vSpeed = length(velView);

    // Immutable per-particle procedural archetype (zero frame-to-frame binary pops!):
    //   0 (54%): Angular chipped rock shard (depth-softens continuously with depthNorm)
    //   2 (22%): Kinetic velocity-stretched streak (stretch scales continuously with vSpeed & disp)
    //   1 (14%): Pinpoint specular glint (mineral sparkle along sunlit ridges)
    //   3 (10%): Soft atmospheric grain (blends seamlessly into far-plane depth hierarchy)
    const isStreak = h2.greaterThanEqual(0.54).and(h2.lessThan(0.76));
    const isGlint = h2.greaterThanEqual(0.76).and(h2.lessThan(0.90)).and(kind.lessThan(1.5)).and(sizeTier.lessThan(0.78));
    const isSoftFar = h2.greaterThanEqual(0.90);

    const desiredSize = float(0.012).toVar();
    const minPx = float(2.4).toVar();
    const stretchGain = float(0.18).toVar();

    // Tier 0: Hero Ring Boulders & Shepherd Chunks (5.5..14 px — crisp angular facets unaffected by minPx)
    If(kind.lessThan(0.5), () => {
      desiredSize.assign(mix(float(0.0160), float(0.0345), sizeTier));
      minPx.assign(5.0);
      stretchGain.assign(clamp(float(0.10).add(disp.mul(0.26)), 0.0, 0.42));
    })
      // Tier 1: Mid-size Clumped Ring Streams & Debris (minPx >= 5.3 with energy conservation -> zero native-1080p shimmer)
      .ElseIf(kind.lessThan(1.5), () => {
        desiredSize.assign(mix(float(0.0086), float(0.0158), sizeTier));
        minPx.assign(5.3);
        stretchGain.assign(clamp(float(0.24).add(disp.mul(0.44)), 0.0, 0.78));
      })
      // Tier 2: Fractured Planet Crust Shards & Ballistic Ejecta
      .Else(() => {
        const activeLift = smoothstep(0.08, 0.32, disp.add(heat.mul(0.45)));
        const calmSz = mix(float(0.0078), float(0.0110), sizeTier);
        const ejectSz = mix(float(0.0102), float(0.0225), sizeTier);
        desiredSize.assign(mix(calmSz, ejectSz, activeLift));
        minPx.assign(mix(float(5.1), float(5.3), activeLift));
        stretchGain.assign(clamp(disp.mul(0.55).add(heat.mul(0.32)), 0.0, 0.88));
      });

    // Pinpoint glints stay >= 5.35 px (zero sub-pixel shimmer at native 1080p); fast rupture debris
    // widens smoothly with energy conservation while calm/build (uRupture ~ 0) stay 100% untouched.
    const archSizeScale = isGlint.select(float(1.06), isSoftFar.select(float(1.26), float(1.0)));
    const scaledDesired = desiredSize.mul(archSizeScale);
    const speedAA = smoothstep(0.12, 0.45, vSpeed).mul(smoothstep(0.15, 0.55, uRupture));
    const baseMinPx = isGlint.select(max(minPx, float(5.35)), minPx);
    const effMinPx = baseMinPx.add(speedAA.mul(2.95));

    // Energy-conserving screen-space footprint clamp + maxPx <= 15 px overdraw guard for /vj/orbit = 0.
    const minWorld = worldPerPx.mul(effMinPx);
    const maxWorld = worldPerPx.mul(15.0);
    const clampedSize = clamp(scaledDesired, minWorld, maxWorld);
    const ratio = min(float(1.0), scaledDesired.div(max(float(1e-5), clampedSize)));
    const energyScale = ratio.mul(ratio);

    // Near-camera fade prevents close boulders at orbit=0 from popping or overdrawing across the lens.
    const nearFade = smoothstep(0.55, 1.35, viewDepth);

    // Continuous asymmetric aspect & smooth kinetic stretch (zero binary angle or stretch snaps!).
    const shardAspect = mix(float(1.08), float(1.58), fract(seedVal.mul(11.13)));
    const kineticAmt = smoothstep(0.08, 0.85, vSpeed.add(disp.mul(0.55)));
    const streakStretch = mix(float(1.25), float(2.55), kineticAmt);

    const sx = isStreak.select(
      clampedSize.mul(streakStretch),
      isGlint.select(clampedSize, isSoftFar.select(clampedSize, clampedSize.mul(shardAspect)))
    );
    const sy = isStreak.select(
      max(clampedSize.mul(mix(float(0.95), float(0.86), kineticAmt)), worldPerPx.mul(4.8)),
      clampedSize
    );
    const areaNorm = sqrt(max(float(0.5), sx.mul(sy).div(max(float(1e-8), clampedSize.mul(clampedSize)))));
    // Shards tumble smoothly from their seeded orientation; streaks track smoothed velocity angle (never pop at threshold).
    const shardAngle = seedVal.mul(6.28318).add(uTime.mul(seedVal.sub(0.5).mul(0.28)));
    const streakAngle = atan(velView.y.add(1e-4), velView.x.add(1e-4));
    const rotAngle = isStreak.select(streakAngle, shardAngle);

    return vec4(sx, sy, rotAngle, energyScale.div(areaNorm).mul(nearFade));
  });

  const debrisGeom = debrisGeomFn();

  const debrisPxFn = Fn(() => {
    const pos = dPos.xyz;
    const vel = dVel.xyz;
    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.25), mvPos.z.negate());
    const worldPerPx = uWorldPerPxAt1.mul(viewDepth);
    const velView = modelViewMatrix.mul(vec4(vel, 0.0)).xy;
    const vSpeed = length(velView);
    const speedAA = smoothstep(0.12, 0.45, vSpeed).mul(smoothstep(0.15, 0.55, uRupture));
    const motionSoft = mix(float(1.0), float(0.25), speedAA);
    return vec2(debrisGeom.y.div(max(float(1e-6), worldPerPx)).mul(motionSoft), speedAA);
  });

  const debrisMetaFn = Fn(() => {
    const pos = dPos.xyz;
    const kind = dMeta.x;
    const seedVal = dMeta.y;
    const sizeTier = dMeta.w;
    const h2 = fract(seedVal.mul(17.371));

    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.25), mvPos.z.negate());
    const depthNorm = clamp(viewDepth.sub(uCamDist.sub(2.25)).div(4.5), 0.0, 1.0);

    const isStreak = h2.greaterThanEqual(0.54).and(h2.lessThan(0.76));
    const isGlint = h2.greaterThanEqual(0.76).and(h2.lessThan(0.90)).and(kind.lessThan(1.5)).and(sizeTier.lessThan(0.78));
    const isSoftFar = h2.greaterThanEqual(0.90);

    const archetype = isStreak.select(
      float(2.0),
      isGlint.select(float(1.0), isSoftFar.select(float(3.0), float(0.0)))
    );

    return vec4(seedVal, archetype, depthNorm, h2);
  });

  const debrisVertFn = Fn(([energyScale, halfWorld]) => {
    const pos = dPos.xyz;
    const heat = dPos.w;
    const disp = dVel.w;
    const baseR = dHome.w;

    const kind = dMeta.x;
    const seedVal = dMeta.y;
    const baseLum = dMeta.z;
    const sizeTier = dMeta.w;

    const driveSoft = uLevel.div(uLevel.mul(0.55).add(1.0));
    const intSoft = uIntensity.div(uIntensity.mul(0.48).add(1.0));
    const hSoft = heat.div(heat.mul(0.72).add(1.0));
    const breakdownDim = float(1.0).sub(uBreakdown.mul(0.22));

    const viewRay = normalize(pos.sub(cameraPosition));
    const cosScat = dot(viewRay, uSunDir);
    const fwdGain = clamp(hgPhase(cosScat, float(0.46)).mul(0.56), 0.28, 2.75);

    const rgb = vec3(0.0, 0.0, 0.0).toVar();
    const alpha = float(0.0).toVar();

    // Tiers 0 & 1: Ring Boulders, Hero Core Spine & Clumped Peel Streams
    If(kind.lessThan(1.5), () => {
      const proj = dot(pos, uSunDir);
      const perp = length(pos.sub(uSunDir.mul(proj)));
      const outOfShadow = smoothstep(-0.12, 0.18, proj).max(smoothstep(0.84, 1.16, perp));
      const shadowLit = mix(float(0.015), float(1.0), outOfShadow);
      const limbOcc = planetLimbOcclusion(pos, halfWorld);

      const isHero = kind.lessThan(0.5);
      const coreSpine = ringCoreSpineWeight(baseR, seedVal);

      // Rich dark-to-luminous rock value separation (prevents flat muddy copper in stress!).
      const rockDark = palLow().mul(1.65);
      const rockMid = palMid();
      const rockWarm = mix(rockDark, rockMid, smoothstep(0.14, 0.86, seedVal));
      const rockGlint = mix(palRim(), vec3(1.0, 0.94, 0.78), float(0.40));
      const shockCol = mix(palShock(), vec3(1.0, 0.94, 0.78), smoothstep(0.40, 0.92, hSoft).mul(0.45));

      const glintWeight = clamp(
        smoothstep(0.50, 0.94, sizeTier)
          .mul(0.55)
          .add(pow(clamp(cosScat, 0.0, 1.0), 2.4).mul(0.36))
          .add(coreSpine.mul(clamp(uRupture, 0.0, 1.0)).mul(0.32)),
        0.0,
        0.92
      );
      const litBase = mix(rockWarm, rockGlint, glintWeight);
      const col = mix(litBase, shockCol, clamp(hSoft.mul(0.74), 0.0, 0.84));

      // Keep core ring spine bright and unmistakable through drop and stress, while outer peel clouds
      // preserve deep dark-to-gold value contrast instead of flattening to mid-copper.
      const tierBoost = isHero.select(float(1.05), float(0.58));
      const spineHeroLift = float(1.0).add(coreSpine.mul(clamp(uRupture, 0.0, 1.0)).mul(0.48));
      const statePop = float(0.42)
        .add(uBuildFactor.mul(0.48).mul(float(0.35).add(disp.mul(0.95))))
        .add(driveSoft.mul(0.34))
        .add(intSoft.mul(0.32))
        .add(uBass.mul(0.14))
        .add(uBeat.mul(0.16))
        .add(uStrobe.mul(0.40))
        .add(uStrobeGlow.mul(0.16))
        .add(hSoft.mul(0.82));

      const contrastGate = isHero.select(
        float(0.58).add(sizeTier.mul(0.85)),
        smoothstep(0.24, 0.92, seedVal.mul(0.68).add(disp.mul(0.32))).mul(1.02).add(0.10)
      );

      const finalRad = col
        .mul(baseLum)
        .mul(tierBoost)
        .mul(spineHeroLift)
        .mul(contrastGate)
        .mul(shadowLit)
        .mul(fwdGain)
        .mul(statePop)
        .mul(breakdownDim);

      // Balanced luminance-only ceiling preserves 3-stop HDR contrast without single-pixel temporal pop.
      const radLum = luminance(finalRad);
      const rupLumCeil = mix(float(0.25), float(0.36), smoothstep(0.15, 0.55, uRupture));
      rgb.assign(finalRad.div(radLum.mul(rupLumCeil).add(1.0)).mul(mix(float(0.22), float(1.0), limbOcc)));

      const visAlpha = isHero.select(float(0.90), float(0.72));
      alpha.assign(visAlpha.mul(mix(float(0.30), float(1.0), outOfShadow)).mul(energyScale).mul(limbOcc));
    })
      // Tier 2: Fractured Planet Crust Shards & Ballistic Ejecta
      .Else(() => {
        const worldDir = normalize(pos);
        const ndots = dot(worldDir, uSunDir);
        const dayLit = smoothstep(-0.24, 0.48, ndots);
        const alt = max(float(0.0), length(pos).sub(1.003));
        const lifted = smoothstep(0.022, 0.11, alt);

        const centerScale = mix(float(1.0), float(0.30), smoothstep(0.20, 0.70, uRupture));
        const centerClear = smoothstep(float(0.26).mul(centerScale), float(0.56).mul(centerScale), length(vec2(pos.x, pos.y.sub(0.14)))).max(
          smoothstep(0.10, -0.25, pos.z)
        );
        const activeMask = clamp(lifted.mul(1.05).add(hSoft.mul(0.75).mul(lifted.mul(0.65).add(0.35))), 0.0, 1.0).mul(centerClear);

        const crustObsidian = palLow().mul(1.1);
        const crustMolten = mix(palMid(), palShock(), smoothstep(0.16, 0.76, hSoft));
        const col = mix(crustObsidian, crustMolten, clamp(dayLit.mul(0.45).add(hSoft.mul(0.88)).add(lifted.mul(0.45)), 0.0, 1.0));

        const shardGain = float(0.08)
          .add(dayLit.mul(0.32))
          .add(lifted.mul(0.58).mul(fwdGain.mul(0.40).add(0.55)))
          .add(hSoft.mul(1.05))
          .mul(breakdownDim);

        const finalRad = col.mul(baseLum).mul(shardGain).mul(activeMask);
        const radLum = luminance(finalRad);
        rgb.assign(finalRad.div(radLum.mul(0.26).add(1.0)));
        alpha.assign(activeMask.mul(0.84).mul(energyScale));
      });

    return vec4(rgb, clamp(alpha, 0.0, 1.0));
  });

  const vDebris = varying(debrisVertFn(debrisGeom.w, max(debrisGeom.x, debrisGeom.y).mul(0.5)), "vDebris");
  const vDebrisInfo = varying(debrisMetaFn(), "vDebrisInfo");
  const vDebrisPx = varying(debrisPxFn(), "vDebrisPx");

  const debrisMat = new THREE.SpriteNodeMaterial();
  debrisMat.name = "Swarm_DebrisSprites";
  debrisMat.transparent = true;
  debrisMat.depthWrite = false;
  debrisMat.depthTest = true;
  debrisMat.blending = THREE.NormalBlending;
  debrisMat.positionNode = dPos.xyz;
  debrisMat.scaleNode = debrisGeom.xy;
  debrisMat.rotationNode = debrisGeom.z;

  const debrisFrag = Fn(() => {
    const d = uv().sub(0.5).mul(2.0);
    const r2 = dot(d, d);
    if (useCornerDiscard) {
      If(r2.greaterThan(1.04), () => {
        Discard();
      });
    }

    const seed = vDebrisInfo.x;
    const arch = vDebrisInfo.y;
    const depthNorm = vDebrisInfo.z;
    const h2 = vDebrisInfo.w;

    const shapeAlpha = float(0.0).toVar();
    const litMult = float(1.0).toVar();

    // ---- ARCHETYPE 0: Angular Chipped Rock Shard (5-plane asymmetric convex polygon + beveled facets) ----
    If(arch.lessThan(0.5), () => {
      const a0 = seed.mul(6.28318);
      const a1 = a0.add(1.14).add(h2.mul(0.36));
      const a2 = a1.add(1.18).add(fract(h2.mul(3.17)).mul(0.40));
      const a3 = a2.add(1.12).add(fract(h2.mul(5.71)).mul(0.36));
      const a4 = a3.add(1.18).add(fract(h2.mul(7.33)).mul(0.34));

      const n0 = vec2(cos(a0), sin(a0));
      const n1 = vec2(cos(a1), sin(a1));
      const n2 = vec2(cos(a2), sin(a2));
      const n3 = vec2(cos(a3), sin(a3));
      const n4 = vec2(cos(a4), sin(a4));

      // Fill 78..98% of the quad footprint so FWHM stays >= 2.6 px (zero sub-pixel aliasing!).
      const p0 = dot(d, n0).div(mix(float(0.80), float(0.98), h2));
      const p1 = dot(d, n1).div(mix(float(0.76), float(0.96), fract(h2.mul(2.31))));
      const p2 = dot(d, n2).div(mix(float(0.78), float(0.95), fract(h2.mul(4.19))));
      const p3 = dot(d, n3).div(mix(float(0.80), float(0.98), fract(h2.mul(6.07))));
      const p4 = dot(d, n4).div(mix(float(0.76), float(0.94), fract(h2.mul(8.53))));

      const polyD = max(max(p0, p1), max(p2, max(p3, p4)));
      // Broad smooth bevel without core-pinching so moving boulders maintain >= 3.0 px FWHM
      // while large hero boulders keep unmistakable angular 5-plane chiseled rock silhouettes.
      const sizeCrisp = smoothstep(float(5.5), float(9.2), vDebrisPx.x);
      const depthAA = mix(float(0.36), float(0.74), depthNorm);
      const edgeInner = clamp(mix(float(0.06), float(0.56), sizeCrisp).mul(float(1.0).sub(depthAA.mul(0.42))), 0.05, 0.56);
      shapeAlpha.assign(smoothstep(float(1.0), edgeInner, polyD));

      // Faceted rock bevel normal (strong on large hero boulders, smooth dome on small moving shards).
      const w0 = pow(max(float(0.0), p0), 4.0);
      const w1 = pow(max(float(0.0), p1), 4.0);
      const w2 = pow(max(float(0.0), p2), 4.0);
      const w3 = pow(max(float(0.0), p3), 4.0);
      const w4 = pow(max(float(0.0), p4), 4.0);
      const facetXY = n0
        .mul(w0)
        .add(n1.mul(w1))
        .add(n2.mul(w2))
        .add(n3.mul(w3))
        .add(n4.mul(w4))
        .div(w0.add(w1).add(w2).add(w3).add(w4).add(0.24));

      const facetBlend = mix(float(0.10), float(0.72), sizeCrisp);
      const nz = sqrt(max(float(0.12), float(1.0).sub(min(float(0.88), polyD.mul(polyD).mul(0.78)))));
      const nView = normalize(vec3(mix(d.x, facetXY.x, facetBlend), mix(d.y, facetXY.y, facetBlend), nz));
      const sunDot = dot(nView, uSunDirView);
      const shade = mix(mix(float(0.48), float(0.26), sizeCrisp), mix(float(1.15), float(1.36), sizeCrisp), smoothstep(-0.48, 0.80, sunDot));
      const halfV = normalize(uSunDirView.add(vec3(0.0, 0.0, 1.0)));
      const spec = pow(max(float(0.0), dot(nView, halfV)), mix(float(2.6), float(6.0), sizeCrisp))
        .mul(mix(float(0.12), float(0.48), sizeCrisp))
        .mul(mix(float(1.0), float(0.35), depthNorm));
      litMult.assign(shade.add(spec));
    })
      // ---- ARCHETYPE 1: Crisp Pinpoint Specular Glint (smooth >= 3.95 px bandlimited sparkle) ----
      .ElseIf(arch.lessThan(1.5), () => {
        const core = exp(r2.mul(-1.65));
        const crossA = exp(abs(d.x).mul(-2.2).sub(abs(d.y).mul(1.3)));
        const crossB = exp(abs(d.y).mul(-2.2).sub(abs(d.x).mul(1.3)));
        const glintMask = core.add(crossA.add(crossB).mul(0.12).mul(exp(r2.mul(-1.1))));
        shapeAlpha.assign(clamp(glintMask.mul(smoothstep(float(1.0), float(0.10), r2)), 0.0, 1.0));
        litMult.assign(mix(float(1.18), float(0.92), depthNorm));
      })
      // ---- ARCHETYPE 2: Velocity-Stretched Kinetic Streak (tapered hot head, smooth anti-aliased tail) ----
      .ElseIf(arch.lessThan(2.5), () => {
        const taper = mix(float(0.62), float(0.96), smoothstep(-0.92, 0.55, d.x));
        const dyScaled = d.y.div(taper);
        const sR2 = d.x.mul(d.x).add(dyScaled.mul(dyScaled));
        shapeAlpha.assign(smoothstep(float(1.0), float(0.10), sR2).mul(exp(sR2.mul(-0.95))));
        const headHeat = mix(float(0.50), float(1.24), smoothstep(-0.85, 0.65, d.x));
        litMult.assign(headHeat);
      })
      // ---- ARCHETYPE 3: Soft Far-Plane Fragment (distinct soft background plane behind the planet) ----
      .Else(() => {
        shapeAlpha.assign(exp(r2.mul(-1.75)).mul(smoothstep(float(1.0), float(0.10), r2)));
        const nz = sqrt(max(float(0.05), float(1.0).sub(min(float(1.0), r2))));
        const nView = normalize(vec3(d.x, d.y, nz));
        const sunDot = dot(nView, uSunDirView);
        litMult.assign(mix(float(0.42), float(0.96), smoothstep(-0.55, 0.85, sunDot)));
      });

    // Global depth-plane hierarchy attenuation: foreground razor-bright, far arc softly recessed.
    // Gentle gamma-aware outer feather on fast rupture debris pairs with wide effMinPx to eliminate
    // single-pixel corner shimmer without shrinking sprite FWHM (vDebrisPx.y == 0 in calm/build).
    const motionFeather = pow(max(float(0.0), shapeAlpha), mix(float(1.0), float(1.35), vDebrisPx.y));
    const depthPlaneGain = mix(float(1.08), float(0.68), smoothstep(0.35, 1.0, depthNorm));
    const outAlpha = motionFeather.mul(vDebris.a);

    const litRgb = vDebris.rgb.mul(litMult).mul(depthPlaneGain);
    return vec4(litRgb, outAlpha);
  })();

  debrisMat.colorNode = debrisFrag.rgb;
  debrisMat.opacityNode = debrisFrag.a;

  const debrisSprite = new THREE.Sprite(debrisMat);
  debrisSprite.name = "Swarm_Debris";
  debrisSprite.count = TIER_CRUST_SHARD_END;
  debrisSprite.frustumCulled = false;
  debrisSprite.renderOrder = 2;
  debrisSprite.visible = activeLayer === "all" || activeLayer === "debris";
  scene.add(debrisSprite);

  // ---- 5. DRAW B: FINE RING DUST, SHOCK PLUMES & FAR-PLANE DEEP DUST VEIL (AdditiveBlending) ----
  const DUST_COUNT = TIER_FAR_DUST_END - TIER_CRUST_SHARD_END;
  const fIdx = instanceIndex.add(uint(TIER_CRUST_SHARD_END));
  const fPos = sim.posBuf.element(fIdx);
  const fVel = sim.velBuf.element(fIdx);
  const fHome = sim.homeBuf.element(fIdx);
  const fMeta = sim.metaBuf.element(fIdx);

  const dustGeomFn = Fn(() => {
    const pos = fPos.xyz;
    const heat = fPos.w;
    const vel = fVel.xyz;
    const disp = fVel.w;

    const kind = fMeta.x;
    const sizeTier = fMeta.w;

    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.25), mvPos.z.negate());
    const worldPerPx = uWorldPerPxAt1.mul(viewDepth);

    const desiredSize = float(0.009).toVar();
    const minPx = float(2.3).toVar();
    const stretchGain = float(0.25).toVar();

    // Tier 3: Fine Ring Dust & Forward-Scatter Spiral Wakes (minPx=5.2 + broad kernel => >= 3.4 px FWHM at 1080p, zero twinkle)
    If(kind.lessThan(3.5), () => {
      desiredSize.assign(mix(float(0.0080), float(0.0120), sizeTier));
      minPx.assign(5.25);
      stretchGain.assign(clamp(float(0.26).add(disp.mul(0.58)), 0.0, 0.90));
    })
      // Tier 4: Planet Crust Embers & Curved Shock Plume Streams
      .ElseIf(kind.lessThan(4.5), () => {
        desiredSize.assign(mix(float(0.0084), float(0.0145), sizeTier));
        minPx.assign(5.25);
        stretchGain.assign(clamp(disp.mul(0.75).add(heat.mul(0.48)), 0.0, 1.15));
      })
      // Tier 5: Subtle Far-Plane Deep Space Dust Veil (or legacy city clusters in diag mode)
      .Else(() => {
        if (diagLegacyCities) {
          desiredSize.assign(mix(float(0.0074), float(0.0112), sizeTier));
          minPx.assign(2.45);
          stretchGain.assign(float(0.0));
        } else {
          // Soft far-plane dust motes: generous 3.2..5.4 px smooth gaussian wisps for zero shimmer.
          desiredSize.assign(mix(float(0.042), float(0.110), sizeTier));
          minPx.assign(3.2);
          stretchGain.assign(float(0.0));
        }
      });

    const velView = modelViewMatrix.mul(vec4(vel, 0.0)).xy;
    const vSpeed = length(velView);
    const minWorld = worldPerPx.mul(minPx);
    const maxWorld = worldPerPx.mul(14.0);
    const clampedSize = clamp(desiredSize, minWorld, maxWorld);
    const ratio = min(float(1.0), desiredSize.div(max(float(1e-5), clampedSize)));
    const energyScale = ratio.mul(ratio);
    const nearFade = smoothstep(0.55, 1.35, viewDepth);

    const stretch = clamp(float(1.0).add(vSpeed.mul(0.52).mul(stretchGain)), 1.0, 1.90);
    const rotAngle = vSpeed.greaterThan(0.02).select(atan(velView.y, velView.x), float(0.0));

    return vec4(clampedSize.mul(stretch), clampedSize, rotAngle, energyScale.div(sqrt(stretch)).mul(nearFade));
  });

  const dustGeom = dustGeomFn();

  const dustColorFn = Fn(([energyScale, halfWorld]) => {
    const pos = fPos.xyz;
    const heat = fPos.w;
    const disp = fVel.w;
    const baseR = fHome.w;

    const kind = fMeta.x;
    const seedVal = fMeta.y;
    const baseLum = fMeta.z;

    const driveSoft = uLevel.div(uLevel.mul(0.55).add(1.0));
    const intSoft = uIntensity.div(uIntensity.mul(0.48).add(1.0));
    const hSoft = heat.div(heat.mul(0.72).add(1.0));
    const breakdownDim = float(1.0).sub(uBreakdown.mul(0.20));
    const radiance = vec3(0.0, 0.0, 0.0).toVar();

    // Tier 3: Fine Ring Dust & Forward-Scatter Spiral Wakes
    If(kind.lessThan(3.5), () => {
      const proj = dot(pos, uSunDir);
      const perp = length(pos.sub(uSunDir.mul(proj)));
      const outOfShadow = smoothstep(-0.12, 0.18, proj).max(smoothstep(0.84, 1.16, perp));
      const shadowLit = mix(float(0.012), float(1.0), outOfShadow);
      const limbOcc = planetLimbOcclusion(pos, halfWorld);

      const viewRay = normalize(pos.sub(cameraPosition));
      const cosScat = dot(viewRay, uSunDir);
      const fwd = clamp(hgPhase(cosScat, float(0.56)).mul(0.48), 0.22, 3.10);

      const coreSpine = ringCoreSpineWeight(baseR, seedVal);
      const rup01 = clamp(uRupture, 0.0, 1.0);
      const spineDustBoost = float(1.0).add(coreSpine.mul(rup01).mul(0.55));
      // Trim diffuse off-plane peel dust haze in drop/stress (leaves calm/build and core B-band spine untouched).
      const offPlaneTrim = mix(float(1.0), float(0.32), smoothstep(0.15, 0.75, uRupture).mul(float(1.0).sub(coreSpine)));

      const dustWarm = mix(palMid(), palRim(), smoothstep(0.28, 0.90, seedVal).mul(0.55));
      const dustHot = mix(palShock(), vec3(1.0, 0.95, 0.84), smoothstep(0.42, 0.94, hSoft).mul(0.48));
      const col = mix(dustWarm, dustHot, clamp(hSoft.mul(0.72), 0.0, 0.84));

      const gain = float(0.030)
        .add(driveSoft.mul(0.028))
        .add(intSoft.mul(0.026))
        .add(uBass.mul(0.014))
        .add(uBeat.mul(0.014))
        .add(uBuildFactor.mul(0.036).mul(float(0.35).add(disp.mul(0.85))))
        .add(hSoft.mul(0.075))
        .mul(spineDustBoost)
        .mul(offPlaneTrim)
        .mul(breakdownDim);

      radiance.assign(col.mul(baseLum).mul(shadowLit).mul(fwd).mul(gain).mul(limbOcc.mul(mix(float(0.22), float(1.0), limbOcc))).mul(uDrawDust));
    })
      // Tier 4: Planet Crust Embers, Limb Streams & Curved Shock Plumes
      .ElseIf(kind.lessThan(4.5), () => {
        const worldDir = normalize(pos);
        const ndots = dot(worldDir, uSunDir);
        const dayLit = smoothstep(-0.24, 0.48, ndots);
        const alt = max(float(0.0), length(pos).sub(1.003));
        const lifted = smoothstep(0.018, 0.095, alt);
        const centerScale = mix(float(1.0), float(0.30), smoothstep(0.20, 0.70, uRupture));
        const centerClear = smoothstep(float(0.26).mul(centerScale), float(0.56).mul(centerScale), length(vec2(pos.x, pos.y.sub(0.14)))).max(
          smoothstep(0.10, -0.25, pos.z)
        );

        const activeMask = clamp(lifted.mul(1.05).add(hSoft.mul(0.80).mul(lifted.mul(0.65).add(0.35))), 0.0, 1.0).mul(centerClear);
        const emberCol = mix(palMid(), palShock(), smoothstep(0.15, 0.72, hSoft));
        const coreCol = mix(emberCol, vec3(1.0, 0.92, 0.74), smoothstep(0.55, 0.95, hSoft).mul(0.38));

        const gain = float(0.010)
          .add(dayLit.mul(0.022))
          .add(lifted.mul(0.052))
          .add(hSoft.mul(0.095))
          .mul(breakdownDim);

        radiance.assign(coreCol.mul(baseLum).mul(activeMask).mul(gain).mul(uDrawDust));
      })
      // Tier 5: Subtle Far-Plane Deep Space Dust Veil (or legacy right-limb cities in diag mode)
      .Else(() => {
        if (diagLegacyCities) {
          const worldDir = normalize(pos);
          const ndots = dot(worldDir, uSunDir);
          const Vdir = normalize(cameraPosition.sub(pos));
          const limbMask = smoothstep(0.18, 0.40, clamp(dot(worldDir, Vdir), 0.0, 1.0));
          const nightMask = smoothstep(0.00, -0.22, ndots).mul(limbMask);
          const centerClear = smoothstep(0.24, 0.48, length(vec2(pos.x, pos.y.sub(0.16))));
          const densityGate = smoothstep(0.28, 0.54, baseLum.mul(0.88).add(seedVal.mul(0.12)));
          const cityCol = mix(palCityLegacy(), vec3(1.0, 0.84, 0.46), smoothstep(0.55, 0.96, baseLum).mul(0.38));
          const cityGain = float(0.044).add(driveSoft.mul(0.028)).add(intSoft.mul(0.018));
          radiance.assign(
            cityCol
              .mul(pow(clamp(baseLum, 0.0, 1.0), 1.45))
              .mul(nightMask)
              .mul(centerClear)
              .mul(densityGate)
              .mul(cityGain)
              .mul(uDrawTier5)
          );
        } else {
          // Only show deep far-plane dust behind the planet plane (zero dust in front of the dark planet disc!)
          // and keep it ultra-subtle so pure black negative space (0, 0, 0) stays >= 70% pure black.
          const behindPlanet = smoothstep(0.5, -2.5, pos.z);
          const sparseGate = smoothstep(0.46, 0.96, seedVal);
          const farCol = mix(palLow().mul(2.6), palRim().mul(0.48), smoothstep(0.32, 0.92, baseLum));
          const farGain = float(0.028)
            .add(driveSoft.mul(0.014))
            .add(uBreakdown.mul(0.016));
          radiance.assign(farCol.mul(baseLum).mul(behindPlanet).mul(sparseGate).mul(farGain).mul(uDrawTier5));
        }
      });

    return radiance.mul(energyScale);
  });

  const vDustCol = varying(dustColorFn(dustGeom.w, max(dustGeom.x, dustGeom.y).mul(0.5)), "vDustCol");

  const dustMat = new THREE.SpriteNodeMaterial();
  dustMat.name = "Swarm_DustSprites";
  dustMat.transparent = true;
  dustMat.depthWrite = false;
  dustMat.depthTest = true;
  dustMat.blending = THREE.AdditiveBlending;
  dustMat.positionNode = fPos.xyz;
  dustMat.scaleNode = dustGeom.xy;
  dustMat.rotationNode = dustGeom.z;

  dustMat.colorNode = Fn(() => {
    const d = uv().sub(0.5).mul(2.0);
    const r2 = dot(d, d);
    if (useCornerDiscard) {
      If(r2.greaterThan(1.0), () => {
        Discard();
      });
    }
    const kernel = exp(r2.mul(-1.65)).mul(smoothstep(1.0, 0.10, r2)).mul(0.70);
    return vDustCol.mul(kernel);
  })();
  dustMat.opacityNode = float(1.0);

  const dustSprite = new THREE.Sprite(dustMat);
  dustSprite.name = "Swarm_Dust";
  dustSprite.count = DUST_COUNT;
  dustSprite.frustumCulled = false;
  dustSprite.renderOrder = 3;
  dustSprite.visible =
    activeLayer === "all" || activeLayer === "dust" || activeLayer === "cities" || activeLayer === "far_dust";
  scene.add(dustSprite);

  // ---- 6. DRAW C: CONE-FILTERED WARM TWINKLE-FREE DEEP-SPACE STARS (AdditiveBlending) ----
  const STAR_COUNT = PARTICLE_COUNT - TIER_FAR_DUST_END;
  const sIdx = instanceIndex.add(uint(TIER_FAR_DUST_END));
  const sPos = sim.posBuf.element(sIdx);
  const sMeta = sim.metaBuf.element(sIdx);

  const starGeomFn = Fn(() => {
    const pos = sPos.xyz;
    const baseLum = sMeta.z;
    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(1.0), mvPos.z.negate());
    const desiredSize = mix(float(0.068), float(0.155), baseLum);
    // >= 4.2 px smooth cone-filtered footprint guarantees zero sub-pixel twinkle during motion.
    const minWorld = uWorldPerPxAt1.mul(viewDepth).mul(4.2);
    const clampedSize = max(desiredSize, minWorld);
    const ratio = desiredSize.div(clampedSize);
    return vec2(clampedSize, ratio.mul(ratio));
  });
  const starGeom = starGeomFn();

  const vStarCol = varying(
    Fn(([atten]) => {
      // Strictly warm champagne-ivory stars (zero blue/cobalt leakage into OKLCH 230..290 deg).
      const sCol = mix(vec3(1.00, 0.87, 0.68), vec3(1.00, 0.95, 0.86), smoothstep(0.18, 0.85, sMeta.y));
      const starBoost = float(0.44).add(uBreakdown.mul(0.18));
      return sCol.mul(sMeta.z).mul(starBoost).mul(atten);
    })(starGeom.y),
    "vStarColor"
  );

  const starMat = new THREE.SpriteNodeMaterial();
  starMat.name = "Swarm_Stars";
  starMat.transparent = true;
  starMat.depthWrite = false;
  starMat.depthTest = true;
  starMat.blending = THREE.AdditiveBlending;
  starMat.positionNode = sPos.xyz;
  starMat.scaleNode = vec2(starGeom.x, starGeom.x);
  starMat.colorNode = Fn(() => {
    const d = uv().sub(0.5).mul(2.0);
    const r2 = dot(d, d);
    if (useCornerDiscard) {
      If(r2.greaterThan(1.0), () => {
        Discard();
      });
    }
    return vStarCol.mul(exp(r2.mul(-1.95)).mul(smoothstep(1.0, 0.12, r2)));
  })();
  starMat.opacityNode = float(1.0);

  const starSprite = new THREE.Sprite(starMat);
  starSprite.name = "Swarm_Stars";
  starSprite.count = STAR_COUNT;
  starSprite.frustumCulled = false;
  starSprite.renderOrder = 0;
  starSprite.visible = activeLayer === "all" || activeLayer === "stars";
  scene.add(starSprite);

  // ---- 7. OPTIONAL LINEAR-HDR GRADE HOOK FOR KIT POST CHAIN (set once in init, driven by uniforms) ----
  // Runs in linear HDR before both Jimenez Karis bloom and AgX composite; preserves exact (0,0,0) = 0.
  const gradeFn = Fn(([hdr]) => {
    const lum = luminance(hdr);
    const shoulder = lum.greaterThan(0.0).select(hdr.div(lum.mul(uGradeShoulder).add(1.0)), vec3(0.0, 0.0, 0.0));
    const lit = shoulder.mul(float(1.0).add(uGradeStrobe.mul(0.24)));
    if (valueMode) {
      const v = luminance(lit);
      return vec3(v, v, v);
    }
    return lit;
  });

  function syncLookAndCamera(shaped, ctx) {
    uTime.value = shaped.t;
    uLevel.value = shaped.level;
    uBass.value = shaped.bass;
    uBeat.value = shaped.beat;
    uBeatWave.value = shaped.beatWave;
    uBeatEnergy.value = shaped.beatEnergy;
    uIntensity.value = shaped.intensityNorm;
    uStrobe.value = shaped.strobe;
    uStrobeGlow.value = shaped.strobeGlow;
    uHitEnv.value = shaped.hitEnv;
    uShockAct.value = shaped.shockActivity;
    uBuildFactor.value = shaped.buildFactor;
    uBreakdown.value = shaped.breakdown;
    uRupture.value = shaped.rupture;

    const relHueRad = (shaped.hue - HUE_ANCHOR) * Math.PI * 2;
    uHueCos.value = Math.cos(relHueRad);
    uHueSin.value = Math.sin(relHueRad);

    // Sync world-space sun direction from /vj/sun_angle (0..1).
    uSunDir.value.set(shaped.sun.x, shaped.sun.y, shaped.sun.z).normalize();

    // Sync subordinate ring veil tilt with ring precession.
    const rupClamped = Math.min(1.0, Math.max(0.0, shaped.rupture));
    ringMesh.rotation.set(
      RING_TILT_X + shaped.buildFactor * 0.17 + rupClamped * 0.02,
      0,
      RING_TILT_Z - shaped.breakdown * 0.06 + shaped.buildFactor * 0.48 + rupClamped * 0.10
    );

    // Apply pure evaluated camera (/vj/cam + /vj/orbit + /vj/energy + /vj/hit + /vj/breakdown).
    const cam = shaped.camera;
    uCamDist.value = cam.dist;
    camera.position.set(cam.x, cam.y, cam.z);
    if (Math.abs(camera.fov - cam.fov) > 1e-4) {
      camera.fov = cam.fov;
      camera.updateProjectionMatrix();
    }
    camera.lookAt(cam.tx, cam.ty, cam.tz);
    camera.updateMatrixWorld();

    // Keep view-space rock shading geometrically consistent with uSunDir across sun_angle & cam shots.
    _sunViewTmp.copy(uSunDir.value).transformDirection(camera.matrixWorldInverse).normalize();
    uSunDirView.value.copy(_sunViewTmp);

    // Live scale-tracking worldPerPxAt1 so sprite minPx & area-conserving energy hold at 0.75 / 0.875 / 1.0.
    const liveScale = ctx.post.scale || 1.0;
    const renderHeight = Math.max(2, Math.round((ctx.height * liveScale) / 2) * 2);
    uWorldPerPxAt1.value = (2.0 * Math.tan((camera.fov * Math.PI) / 360.0)) / renderHeight;

    // Drive kit post chain uniforms (zero allocation, zero shader rebuilds).
    uGradeShoulder.value = 0.065 + shaped.rupture * 0.032 + shaped.intensityNorm * 0.020;
    uGradeStrobe.value = valueMode ? 0.0 : shaped.strobe;

    const exposureBase = 0.86 + shaped.intensityNorm * 0.30 + shaped.level * 0.06 - shaped.breakdown * 0.12;
    ctx.post.exposure = valueMode ? 1.0 : Math.min(1.22, Math.max(0.76, exposureBase));

    if (valueMode || activeLayer !== "all") {
      ctx.post.bloom.strength = 0.0;
    } else {
      // Calibrated for kit's Jimenez 13-tap Karis bloom + AgX chain.
      ctx.post.bloom.strength = Math.min(
        0.52,
        0.30 + shaped.level * 0.08 + shaped.intensityNorm * 0.06 + shaped.shockActivity * 0.05 + shaped.strobe * 0.04
      );
      ctx.post.bloom.threshold = Math.max(0.82, 1.02 - shaped.intensityNorm * 0.12 - shaped.level * 0.05);
      ctx.post.bloom.radius = Math.min(0.55, 0.36 + shaped.shockActivity * 0.08 + shaped.rupture * 0.04);
    }
  }

  function dispose() {
    coreGeo.dispose();
    coreMat.dispose();
    atmGeo.dispose();
    atmMat.dispose();
    ringGeo.dispose();
    ringMat.dispose();
    debrisMat.dispose();
    dustMat.dispose();
    starMat.dispose();
  }

  return {
    scene,
    camera,
    gradeFn,
    syncLookAndCamera,
    dispose,
    uniforms: {
      uWorldPerPxAt1,
      uSunDir,
      uSunDirView,
    },
  };
}
