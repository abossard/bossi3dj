// Swarm planet scene graph (Round 2 — Single-Pass Kit-Compatible HDR Architecture).
// Renders matte obsidian Planet core, backlit eclipse corona & flare, subordinate backing ring mist,
// 45,056 discrete 3D-lit rocky debris & crust shards (NormalBlending), 81,920 fine forward-scattering
// ring dust / shock plumes / warm city hubs (AdditiveBlending), and 4,096 warm cone-filtered stars
// in ONE HDR scene pass (>= 0.75x) -> thresholded bloom -> AgX + sRGB -> black-safe dither.
// Zero second blur pass, zero 9-tap PSF, zero OKLCH 230..290 deg cobalt leakage across /vj/hue.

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
  length,
  normalize,
  smoothstep,
  modelViewMatrix,
  normalWorld,
  positionWorld,
  cameraPosition,
  pass,
  renderOutput,
  interleavedGradientNoise,
  screenCoordinate,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import {
  PARTICLE_COUNT,
  TIER_HERO_RING_END,
  TIER_MID_RING_END,
  TIER_CRUST_SHARD_END,
  TIER_RING_DUST_END,
  TIER_CRUST_EMBER_END,
  TIER_CITY_END,
  RING_INNER_R,
  RING_OUTER_R,
  RING_TILT_X,
  RING_TILT_Z,
} from "./simulation.js";

// Smooth strictly-positive 4-quadrant palette blender on the unit circle.
// All 4 anchors reside strictly inside warm OKLCH 32..95 deg (sodium gold, amber, copper,
// crimson-ember, warm ivory), so every convex blend along the full [0, 1) /vj/hue circle
// stays strictly <= 105 deg OKLCH — zero leakage into Gravity Lattice's 230..290 deg cobalt band.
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

// Henyey-Greenstein phase gain normalized near side-scatter (peaks strongly toward backlit sun).
const hgPhase = Fn(([cosA, g]) => {
  const g2 = g.mul(g);
  const denom = max(float(0.06), float(1.0).add(g2).sub(g.mul(2.0).mul(cosA)));
  return float(1.0).sub(g2).div(pow(denom, 1.5));
});

// Exact black-floor-safe IGN dither matching three/kit/runtime/post.js (0 stays exact 0).
const ditherChannel = Fn(([x, delta]) =>
  x.greaterThan(0.0).select(clamp(x.add(delta), float(0.0), float(1.0)), float(0.0))
);

export function createSwarmScene(renderer, sim, width, height, internalScale = 0.875) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);

  const fovDeg = 36;
  const camera = new THREE.PerspectiveCamera(fovDeg, width / height, 0.08, 160);
  camera.position.set(0, 1.6, 6.6);

  // Backlit eclipse sun behind upper-left Planet limb (10:00-11:00):
  // near Planet face stays pitch-black, upper-left limb blazes, right rings catch razor-sharp umbra.
  const uSunDir = uniform(new THREE.Vector3(-0.76, 0.22, -0.61).normalize());
  const uSunDirView = uniform(new THREE.Vector3(-0.76, 0.38, -0.52).normalize());
  const uHueCos = uniform(1.0);
  const uHueSin = uniform(0.0);
  const uLevel = uniform(0.5);
  const uBass = uniform(0.0);
  const uBeatWave = uniform(0.0);
  const uBeatEnergy = uniform(0.0);
  const uIntensity = uniform(0.4);
  const uStrobe = uniform(0.0);
  const uShockAct = uniform(0.0);
  const uBuildFactor = uniform(0.0);
  const uRupture = uniform(0.0);
  const uTime = uniform(0.0);

  const renderHeight = Math.max(1, Math.round(height * internalScale));
  const worldPerPxAt1 = (2.0 * Math.tan((fovDeg * Math.PI) / 360.0)) / renderHeight;
  const uWorldPerPxAt1 = uniform(worldPerPxAt1);

  const HUE_ANCHOR = 0.64;

  // Rich lustrous warm OKLCH-safe cinema palettes (low blue channel survives AgX saturation cleanly):
  // Anchor 0 (0.64, calm):       Burnished Sodium Gold & Deep Bronze      (OKLCH ~68-82 deg)
  // Anchor 1 (0.89, build/drop): Molten Amber & Glowing Ember Copper      (OKLCH ~50-66 deg)
  // Anchor 2 (0.14):             Deep Furnace Copper & Warm Ochre         (OKLCH ~40-56 deg)
  // Anchor 3 (0.39, stress):     Volcanic Crimson-Copper & Molten Gold    (OKLCH ~32-48 deg)
  const palLow = () =>
    blendCircle4(
      vec3(0.11, 0.050, 0.008),
      vec3(0.14, 0.038, 0.006),
      vec3(0.15, 0.028, 0.006),
      vec3(0.16, 0.022, 0.008),
      uHueCos,
      uHueSin
    );

  const palMid = () =>
    blendCircle4(
      vec3(0.95, 0.54, 0.06),
      vec3(0.98, 0.42, 0.035),
      vec3(0.96, 0.31, 0.030),
      vec3(0.98, 0.26, 0.035),
      uHueCos,
      uHueSin
    );

  const palRim = () =>
    blendCircle4(
      vec3(1.00, 0.78, 0.20),
      vec3(1.00, 0.64, 0.10),
      vec3(1.00, 0.52, 0.09),
      vec3(1.00, 0.46, 0.10),
      uHueCos,
      uHueSin
    );

  const palCity = () =>
    blendCircle4(
      vec3(1.00, 0.56, 0.06),
      vec3(1.00, 0.48, 0.05),
      vec3(1.00, 0.42, 0.05),
      vec3(1.00, 0.54, 0.07),
      uHueCos,
      uHueSin
    );

  const palShock = () =>
    blendCircle4(
      vec3(1.00, 0.72, 0.14),
      vec3(1.00, 0.52, 0.07),
      vec3(1.00, 0.38, 0.05),
      vec3(1.00, 0.28, 0.06),
      uHueCos,
      uHueSin
    );

  // ---- 1. DARK OBSIDIAN PLANET CORE + BACKLIT ECLIPSE CRESCENT ----
  const coreGeo = new THREE.SphereGeometry(0.996, 96, 64);
  const coreMat = new THREE.MeshBasicNodeMaterial();
  coreMat.depthWrite = true;
  coreMat.depthTest = true;

  coreMat.colorNode = Fn(() => {
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(positionWorld));
    const ndotv = clamp(dot(N, V), 0.0, 1.0);
    const ndots = dot(N, uSunDir);

    // Near face stays truly dark obsidian so Planet face center remains deeply black.
    const dayWrap = smoothstep(-0.08, 0.55, ndots);
    const obsidianBase = palLow().mul(dayWrap.mul(0.030).add(0.002));

    // Concentrated backlit solar-eclipse crescent along the upper-left limb (9:30-11:00).
    const fresnelTight = pow(float(1.0).sub(ndotv), 5.6);
    const fresnelRazor = pow(float(1.0).sub(ndotv), 11.0);
    const sunArc = smoothstep(-0.18, 0.42, ndots);
    const sunPeak = pow(clamp(ndots.add(0.08), 0.0, 1.0), 2.4);

    const rimWarm = palRim()
      .mul(fresnelTight)
      .mul(sunArc)
      .mul(float(2.40).add(uLevel.mul(0.75)).add(uIntensity.mul(0.45)));
    const focalCrest = mix(palRim(), vec3(1.0, 0.96, 0.84), float(0.78))
      .mul(fresnelRazor)
      .mul(sunPeak)
      .mul(float(7.20).add(uLevel.mul(1.80)).add(uShockAct.mul(1.40)).add(uStrobe.mul(0.65)));

    // Minimal dark-side whisper (no neon outline on the night limb).
    const nightWhisper = palLow().mul(pow(float(1.0).sub(ndotv), 3.4)).mul(0.040);

    return obsidianBase.add(rimWarm).add(focalCrest).add(nightWhisper);
  })();

  const coreMesh = new THREE.Mesh(coreGeo, coreMat);
  coreMesh.frustumCulled = false;
  coreMesh.renderOrder = 0;
  scene.add(coreMesh);

  // ---- 2. BACKLIT ECLIPSE ATMOSPHERIC CORONA & DIAMOND-RING FLARE ----
  const atmGeo = new THREE.SphereGeometry(1.095, 128, 96);
  const atmMat = new THREE.MeshBasicNodeMaterial();
  atmMat.side = THREE.BackSide;
  atmMat.transparent = true;
  atmMat.depthWrite = false;
  atmMat.depthTest = true;
  atmMat.blending = THREE.AdditiveBlending;

  atmMat.colorNode = Fn(() => {
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(positionWorld));
    // sqrt(1 - (0.996 / 1.095)^2) = 0.415
    const limbCoord = clamp(dot(N, V).negate().div(0.415), 0.0, 1.0);
    const radialFalloff = pow(limbCoord, 4.2);
    const dir = normalize(positionWorld);
    const ndots = dot(dir, uSunDir);
    const sunArc = smoothstep(-0.20, 0.46, ndots);

    // Concentrated backlit eclipse diamond-ring flare anchored strictly at the upper-left limb!
    const viewRay = V.negate();
    const eclipseAlign = clamp(dot(viewRay, uSunDir), 0.0, 1.0);
    const flarePeak = pow(eclipseAlign, 16.0).mul(pow(limbCoord, 1.8));

    const coronaCol = mix(palRim(), vec3(1.0, 0.94, 0.80), pow(clamp(ndots.add(0.15), 0.0, 1.0), 2.0).mul(0.50));
    const flareCol = mix(palRim(), vec3(1.0, 0.97, 0.88), float(0.82));

    const coronaGain = float(1.45).add(uLevel.mul(0.50)).add(uIntensity.mul(0.40)).add(uStrobe.mul(0.25));
    const flareGain = float(6.50).add(uLevel.mul(2.20)).add(uShockAct.mul(1.80)).add(uStrobe.mul(0.85));

    return coronaCol.mul(radialFalloff).mul(sunArc).mul(coronaGain).add(flareCol.mul(flarePeak).mul(flareGain));
  })();
  atmMat.opacityNode = float(1.0);

  const atmMesh = new THREE.Mesh(atmGeo, atmMat);
  atmMesh.frustumCulled = false;
  atmMesh.renderOrder = 1;
  scene.add(atmMesh);

  // ---- 3. SUBORDINATE FAINT BACKING RING VEIL (<= 0.09 alpha; particles carry the ring identity!) ----
  const ringGeo = new THREE.RingGeometry(RING_INNER_R, RING_OUTER_R, 180, 1);
  ringGeo.rotateX(Math.PI / 2);
  const ringMat = new THREE.MeshBasicNodeMaterial();
  ringMat.side = THREE.DoubleSide;
  ringMat.transparent = true;
  ringMat.depthWrite = false;
  ringMat.depthTest = true;
  ringMat.blending = THREE.NormalBlending;

  const ringMistFn = Fn(() => {
    const wp = positionWorld;
    const r = length(wp);
    const bandA = smoothstep(1.30, 1.35, r).mul(smoothstep(1.44, 1.40, r)).mul(0.45);
    const bandB = smoothstep(1.48, 1.54, r).mul(smoothstep(1.78, 1.73, r)).mul(0.95);
    const bandC = smoothstep(1.86, 1.91, r).mul(smoothstep(2.04, 1.96, r)).mul(0.45);
    const density = bandA.add(bandB).add(bandC);

    // Crisp Planet umbra shadow across the right ring arc.
    const proj = dot(wp, uSunDir);
    const perp = length(wp.sub(uSunDir.mul(proj)));
    const outOfShadow = smoothstep(-0.12, 0.18, proj).max(smoothstep(0.84, 1.16, perp));
    const shadowLit = mix(float(0.012), float(1.0), outOfShadow);

    const viewRay = normalize(wp.sub(cameraPosition));
    const fwd = clamp(hgPhase(dot(viewRay, uSunDir), float(0.48)).mul(0.55), 0.30, 2.40);

    // Strictly subordinate in calm, fades out cleanly during build spiral & drop shatter.
    const calmWeight = mix(float(1.0), float(0.12), clamp(uBuildFactor.mul(0.75).add(uRupture.mul(0.65)), 0.0, 1.0));
    const alpha = clamp(density.mul(0.09).mul(calmWeight), 0.0, 0.09);
    const rgb = palMid().mul(shadowLit).mul(fwd).mul(float(0.14).add(uLevel.mul(0.05)));
    return vec4(rgb, alpha);
  });

  const ringMistOut = ringMistFn();
  ringMat.colorNode = ringMistOut.rgb;
  ringMat.opacityNode = ringMistOut.a;

  const ringMesh = new THREE.Mesh(ringGeo, ringMat);
  ringMesh.rotation.order = "ZXY";
  ringMesh.rotation.set(RING_TILT_X, 0, RING_TILT_Z);
  ringMesh.frustumCulled = false;
  ringMesh.renderOrder = 1;
  scene.add(ringMesh);

  // ---- 4. DRAW A: DISCRETE 3D-LIT RING BOULDERS, CLUMPED STREAMS & FRACTURED CRUST SHARDS (NormalBlending) ----
  const dPos = sim.posBuf.element(instanceIndex);
  const dVel = sim.velBuf.element(instanceIndex);
  const dMeta = sim.metaBuf.element(instanceIndex);

  const debrisGeomFn = Fn(() => {
    const pos = dPos.xyz;
    const heat = dPos.w;
    const vel = dVel.xyz;
    const disp = dVel.w;

    const kind = dMeta.x;
    const seedVal = dMeta.y;
    const sizeTier = dMeta.w;

    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.20), mvPos.z.negate());
    const worldPerPx = uWorldPerPxAt1.mul(viewDepth);

    const desiredSize = float(0.012).toVar();
    const minPx = float(2.2).toVar();
    const stretchGain = float(0.18).toVar();

    // Tier 0: Hero Ring Boulders & Shepherd Chunks (3.8..9.6 px at 1080p)
    If(kind.lessThan(0.5), () => {
      desiredSize.assign(mix(float(0.0145), float(0.0325), sizeTier));
      minPx.assign(3.4);
      stretchGain.assign(clamp(float(0.10).add(disp.mul(0.22)), 0.0, 0.35));
    })
      // Tier 1: Mid-size Clumped Ring Streams & Debris (2.6..4.4 px at 1080p; zero sub-pixel twinkle!)
      .ElseIf(kind.lessThan(1.5), () => {
        desiredSize.assign(mix(float(0.0086), float(0.0155), sizeTier));
        minPx.assign(2.7);
        stretchGain.assign(clamp(float(0.22).add(disp.mul(0.38)), 0.0, 0.65));
      })
      // Tier 2: Fractured Planet Crust Shards & Ballistic Ejecta (2.5..5.6 px when active)
      .Else(() => {
        const activeLift = smoothstep(0.08, 0.32, disp.add(heat.mul(0.45)));
        const calmSz = mix(float(0.0078), float(0.0110), sizeTier);
        const ejectSz = mix(float(0.0102), float(0.0220), sizeTier);
        desiredSize.assign(mix(calmSz, ejectSz, activeLift));
        minPx.assign(mix(float(2.4), float(2.7), activeLift));
        stretchGain.assign(clamp(disp.mul(0.48).add(heat.mul(0.28)), 0.0, 0.72));
      });

    // Energy-conserving screen-space footprint clamp (minPx >= 2.0, flux scaled by (desired/clamped)^2).
    const minWorld = worldPerPx.mul(minPx);
    const clampedSize = max(desiredSize, minWorld);
    const ratio = desiredSize.div(clampedSize);
    const energyScale = ratio.mul(ratio);

    const velView = modelViewMatrix.mul(vec4(vel, 0.0)).xy;
    const vSpeed = length(velView);
    const stretch = clamp(float(1.0).add(vSpeed.mul(0.42).mul(stretchGain)), 1.0, 1.55);
    const rotAngle = vSpeed.greaterThan(0.02).select(atan(velView.y, velView.x), seedVal.mul(6.28318));

    return vec4(clampedSize.mul(stretch), clampedSize, rotAngle, energyScale.div(sqrt(stretch)));
  });

  const debrisGeom = debrisGeomFn();

  // Compute per-particle base lit color, shadow/forward-scatter gain, and rock alpha in vertex stage.
  const debrisVertFn = Fn(([energyScale]) => {
    const pos = dPos.xyz;
    const heat = dPos.w;
    const disp = dVel.w;

    const kind = dMeta.x;
    const seedVal = dMeta.y;
    const baseLum = dMeta.z;
    const sizeTier = dMeta.w;

    const driveSoft = uLevel.div(uLevel.mul(0.60).add(1.0));
    const intSoft = uIntensity.div(uIntensity.mul(0.55).add(1.0));
    const hSoft = heat.div(heat.mul(0.75).add(1.0));

    const viewRay = normalize(pos.sub(cameraPosition));
    const cosScat = dot(viewRay, uSunDir);
    const fwdGain = clamp(hgPhase(cosScat, float(0.46)).mul(0.58), 0.28, 2.85);

    const rgb = vec3(0.0, 0.0, 0.0).toVar();
    const alpha = float(0.0).toVar();

    // Tiers 0 & 1: Ring Boulders & Clumped Stream Shards
    If(kind.lessThan(1.5), () => {
      // Smooth astronomical Planet shadow penumbra across the right ring arc (zero harsh horizontal chord!).
      const proj = dot(pos, uSunDir);
      const perp = length(pos.sub(uSunDir.mul(proj)));
      const outOfShadow = smoothstep(-0.12, 0.18, proj).max(smoothstep(0.84, 1.16, perp));
      const shadowLit = mix(float(0.015), float(1.0), outOfShadow);

      const isHero = kind.lessThan(0.5);
      const rockWarm = mix(palLow().mul(1.8), palMid(), smoothstep(0.18, 0.88, seedVal));
      const rockGlint = mix(palRim(), vec3(1.0, 0.92, 0.72), float(0.32));
      const shockCol = mix(palShock(), vec3(1.0, 0.90, 0.68), smoothstep(0.45, 0.95, hSoft).mul(0.38));

      const litBase = mix(
        rockWarm,
        rockGlint,
        smoothstep(0.55, 0.96, sizeTier).mul(0.52).add(pow(clamp(cosScat, 0.0, 1.0), 2.5).mul(0.36))
      );
      const col = mix(litBase, shockCol, clamp(hSoft.mul(0.76), 0.0, 0.84));

      // Disciplined 3-stop value hierarchy: calm subtle bronze-gold, build luminous spiral crests, drop shock arcs!
      const tierBoost = isHero.select(float(0.95), float(0.55));
      const statePop = float(0.44)
        .add(uBuildFactor.mul(0.52).mul(float(0.40).add(disp.mul(0.95))))
        .add(driveSoft.mul(0.28))
        .add(intSoft.mul(0.22))
        .add(hSoft.mul(0.74));

      const contrastGate = isHero.select(
        float(0.68).add(sizeTier.mul(0.68)),
        smoothstep(0.26, 0.90, seedVal.mul(0.65).add(disp.mul(0.35))).mul(0.88).add(0.12)
      );

      const finalRad = col
        .mul(baseLum)
        .mul(tierBoost)
        .mul(contrastGate)
        .mul(shadowLit)
        .mul(fwdGain)
        .mul(statePop);
      rgb.assign(finalRad.div(finalRad.mul(0.36).add(1.0)));

      const visAlpha = isHero.select(float(0.90), float(0.72));
      alpha.assign(visAlpha.mul(mix(float(0.32), float(1.0), outOfShadow)).mul(energyScale));
    })
      // Tier 2: Fractured Planet Crust Shards & Ballistic Ejecta (dark obsidian cores + molten shock edges!)
      .Else(() => {
        const worldDir = normalize(pos);
        const ndots = dot(worldDir, uSunDir);
        const dayLit = smoothstep(-0.18, 0.42, ndots);
        const alt = max(float(0.0), length(pos).sub(1.003));
        const lifted = smoothstep(0.022, 0.11, alt);

        // Hide shards sitting in front of the dark Planet center face so the obsidian Planet center stays pitch black!
        const centerClear = smoothstep(0.26, 0.56, length(vec2(pos.x, pos.y.sub(0.14)))).max(
          smoothstep(0.10, -0.25, pos.z)
        );
        const activeMask = clamp(lifted.mul(1.05).add(hSoft.mul(0.75).mul(lifted.mul(0.65).add(0.35))), 0.0, 1.0).mul(centerClear);

        const crustObsidian = palLow().mul(1.1);
        const crustMolten = mix(palMid(), palShock(), smoothstep(0.18, 0.78, hSoft));
        const col = mix(crustObsidian, crustMolten, clamp(dayLit.mul(0.45).add(hSoft.mul(0.85)).add(lifted.mul(0.45)), 0.0, 1.0));

        const shardGain = float(0.08)
          .add(dayLit.mul(0.32))
          .add(lifted.mul(0.55).mul(fwdGain.mul(0.40).add(0.55)))
          .add(hSoft.mul(0.92));

        const finalRad = col.mul(baseLum).mul(shardGain).mul(activeMask);
        rgb.assign(finalRad.div(finalRad.mul(0.42).add(1.0)));
        alpha.assign(activeMask.mul(0.88).mul(energyScale));
      });

    return vec4(rgb, clamp(alpha, 0.0, 1.0));
  });

  const vDebris = varying(debrisVertFn(debrisGeom.w), "vDebris");
  const vDebrisSeed = varying(dMeta.y, "vDebrisSeed");

  const debrisMat = new THREE.SpriteNodeMaterial();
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
    const ang = atan(d.y, d.x);
    // Smooth organic rocky silhouette contour (anti-aliased, zero sharp corners or twinkle).
    const shape = float(1.0)
      .add(cos(ang.mul(3.0).add(vDebrisSeed.mul(6.28318))).mul(0.11))
      .add(sin(ang.mul(2.0).sub(vDebrisSeed.mul(9.42477))).mul(0.07));
    const rNorm2 = r2.div(shape.mul(shape));
    // Smooth anti-aliased radial rolloff eliminates 1-px temporal edge shimmer during motion!
    const disc = smoothstep(1.0, 0.14, rNorm2);

    // 3D directional rock shading facing the backlit eclipse sun (soft specular avoids 1-px glint crawl).
    const nz = sqrt(max(float(0.0), float(1.0).sub(min(float(1.0), rNorm2))));
    const nView = normalize(vec3(d.x, d.y, nz));
    const sunDot = dot(nView, uSunDirView);
    const shade = mix(float(0.36), float(1.26), smoothstep(-0.50, 0.82, sunDot));
    const spec = pow(max(float(0.0), dot(nView, normalize(uSunDirView.add(vec3(0.0, 0.0, 1.0))))), 2.8).mul(0.24);

    const litRgb = vDebris.rgb.mul(shade.add(spec));
    const outAlpha = disc.mul(vDebris.a);
    return vec4(litRgb, outAlpha);
  })();

  debrisMat.colorNode = debrisFrag.rgb;
  debrisMat.opacityNode = debrisFrag.a;

  const debrisSprite = new THREE.Sprite(debrisMat);
  debrisSprite.count = TIER_CRUST_SHARD_END;
  debrisSprite.frustumCulled = false;
  debrisSprite.renderOrder = 2;
  scene.add(debrisSprite);

  // ---- 5. DRAW B: FINE RING DUST, SPIRAL WAKES, SHOCK PLUMES & WARM NIGHT CITIES (AdditiveBlending) ----
  const DUST_COUNT = TIER_CITY_END - TIER_CRUST_SHARD_END;
  const fIdx = instanceIndex.add(uint(TIER_CRUST_SHARD_END));
  const fPos = sim.posBuf.element(fIdx);
  const fVel = sim.velBuf.element(fIdx);
  const fMeta = sim.metaBuf.element(fIdx);

  const dustGeomFn = Fn(() => {
    const pos = fPos.xyz;
    const heat = fPos.w;
    const vel = fVel.xyz;
    const disp = fVel.w;

    const kind = fMeta.x;
    const sizeTier = fMeta.w;

    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(0.20), mvPos.z.negate());
    const worldPerPx = uWorldPerPxAt1.mul(viewDepth);

    const desiredSize = float(0.009).toVar();
    const minPx = float(2.0).toVar();
    const stretchGain = float(0.25).toVar();

    // Tier 3: Fine Ring Dust & Forward-Scatter Spiral Wakes (2.3..3.0 px, zero sub-pixel crawl)
    If(kind.lessThan(3.5), () => {
      desiredSize.assign(mix(float(0.0080), float(0.0118), sizeTier));
      minPx.assign(2.35);
      stretchGain.assign(clamp(float(0.25).add(disp.mul(0.55)), 0.0, 0.85));
    })
      // Tier 4: Planet Crust Embers & Curved Shock Plume Streams (2.3..3.5 px)
      .ElseIf(kind.lessThan(4.5), () => {
        desiredSize.assign(mix(float(0.0084), float(0.0142), sizeTier));
        minPx.assign(2.35);
        stretchGain.assign(clamp(disp.mul(0.75).add(heat.mul(0.45)), 0.0, 1.10));
      })
      // Tier 5: Warm Night-Side City Clusters (2.4..3.2 px)
      .Else(() => {
        desiredSize.assign(mix(float(0.0074), float(0.0112), sizeTier));
        minPx.assign(2.45);
        stretchGain.assign(float(0.0));
      });

    // Exact area-conserving screen-space footprint clamp: (desired / clamped)^2
    const minWorld = worldPerPx.mul(minPx);
    const clampedSize = max(desiredSize, minWorld);
    const ratio = desiredSize.div(clampedSize);
    const energyScale = ratio.mul(ratio);

    const velView = modelViewMatrix.mul(vec4(vel, 0.0)).xy;
    const vSpeed = length(velView);
    const stretch = clamp(float(1.0).add(vSpeed.mul(0.48).mul(stretchGain)), 1.0, 1.75);
    const rotAngle = vSpeed.greaterThan(0.02).select(atan(velView.y, velView.x), float(0.0));

    return vec4(clampedSize.mul(stretch), clampedSize, rotAngle, energyScale.div(sqrt(stretch)));
  });

  const dustGeom = dustGeomFn();

  const dustColorFn = Fn(([energyScale]) => {
    const pos = fPos.xyz;
    const heat = fPos.w;
    const disp = fVel.w;

    const kind = fMeta.x;
    const seedVal = fMeta.y;
    const baseLum = fMeta.z;

    const driveSoft = uLevel.div(uLevel.mul(0.60).add(1.0));
    const intSoft = uIntensity.div(uIntensity.mul(0.55).add(1.0));
    const hSoft = heat.div(heat.mul(0.75).add(1.0));
    const radiance = vec3(0.0, 0.0, 0.0).toVar();

    // Tier 3: Fine Ring Dust & Forward-Scatter Spiral Wakes
    If(kind.lessThan(3.5), () => {
      const proj = dot(pos, uSunDir);
      const perp = length(pos.sub(uSunDir.mul(proj)));
      const outOfShadow = smoothstep(-0.12, 0.18, proj).max(smoothstep(0.84, 1.16, perp));
      const shadowLit = mix(float(0.012), float(1.0), outOfShadow);

      const viewRay = normalize(pos.sub(cameraPosition));
      const cosScat = dot(viewRay, uSunDir);
      const fwd = clamp(hgPhase(cosScat, float(0.56)).mul(0.48), 0.22, 3.20);

      const dustWarm = mix(palMid(), palRim(), smoothstep(0.30, 0.90, seedVal).mul(0.55));
      const dustHot = mix(palShock(), vec3(1.0, 0.95, 0.84), smoothstep(0.45, 0.95, hSoft).mul(0.45));
      const col = mix(dustWarm, dustHot, clamp(hSoft.mul(0.72), 0.0, 0.82));

      const gain = float(0.032)
        .add(driveSoft.mul(0.026))
        .add(intSoft.mul(0.022))
        .add(uBuildFactor.mul(0.036).mul(float(0.35).add(disp.mul(0.85))))
        .add(hSoft.mul(0.072));

      radiance.assign(col.mul(baseLum).mul(shadowLit).mul(fwd).mul(gain));
    })
      // Tier 4: Planet Crust Embers, Limb Streams & Curved Shock Plumes
      .ElseIf(kind.lessThan(4.5), () => {
        const worldDir = normalize(pos);
        const ndots = dot(worldDir, uSunDir);
        const dayLit = smoothstep(-0.18, 0.42, ndots);
        const alt = max(float(0.0), length(pos).sub(1.003));
        const lifted = smoothstep(0.018, 0.095, alt);
        const centerClear = smoothstep(0.26, 0.56, length(vec2(pos.x, pos.y.sub(0.14)))).max(
          smoothstep(0.10, -0.25, pos.z)
        );

        const activeMask = clamp(lifted.mul(1.05).add(hSoft.mul(0.80).mul(lifted.mul(0.65).add(0.35))), 0.0, 1.0).mul(centerClear);
        const emberCol = mix(palMid(), palShock(), smoothstep(0.15, 0.72, hSoft));
        const coreCol = mix(emberCol, vec3(1.0, 0.90, 0.70), smoothstep(0.55, 0.95, hSoft).mul(0.36));

        const gain = float(0.010)
          .add(dayLit.mul(0.022))
          .add(lifted.mul(0.052))
          .add(hSoft.mul(0.092));

        radiance.assign(coreCol.mul(baseLum).mul(activeMask).mul(gain));
      })
      // Tier 5: Subtle Warm Night-Side City Clusters (strictly warm sodium gold, zero speckle)
      .Else(() => {
        const worldDir = normalize(pos);
        const ndots = dot(worldDir, uSunDir);
        const Vdir = normalize(cameraPosition.sub(pos));
        const limbMask = smoothstep(0.18, 0.40, clamp(dot(worldDir, Vdir), 0.0, 1.0));
        const nightMask = smoothstep(0.00, -0.22, ndots).mul(limbMask);
        const centerClear = smoothstep(0.24, 0.48, length(vec2(pos.x, pos.y.sub(0.16))));

        const densityGate = smoothstep(0.28, 0.54, baseLum.mul(0.88).add(seedVal.mul(0.12)));
        const cityCol = mix(palCity(), vec3(1.0, 0.84, 0.46), smoothstep(0.55, 0.96, baseLum).mul(0.38));
        const cityGain = float(0.044).add(driveSoft.mul(0.028)).add(intSoft.mul(0.018));

        radiance.assign(
          cityCol.mul(pow(clamp(baseLum, 0.0, 1.0), 1.45)).mul(nightMask).mul(centerClear).mul(densityGate).mul(cityGain)
        );
      });

    return radiance.mul(energyScale);
  });

  const vDustCol = varying(dustColorFn(dustGeom.w), "vDustCol");

  const dustMat = new THREE.SpriteNodeMaterial();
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
    const kernel = exp(r2.mul(-2.9)).mul(smoothstep(1.0, 0.18, r2));
    return vDustCol.mul(kernel);
  })();
  dustMat.opacityNode = float(1.0);

  const dustSprite = new THREE.Sprite(dustMat);
  dustSprite.count = DUST_COUNT;
  dustSprite.frustumCulled = false;
  dustSprite.renderOrder = 3;
  scene.add(dustSprite);

  // ---- 6. DRAW C: CONE-FILTERED WARM DEEP-SPACE STARS (AdditiveBlending, minPx = 3.0) ----
  const STAR_COUNT = PARTICLE_COUNT - TIER_CITY_END;
  const sIdx = instanceIndex.add(uint(TIER_CITY_END));
  const sPos = sim.posBuf.element(sIdx);
  const sMeta = sim.metaBuf.element(sIdx);

  const starGeomFn = Fn(() => {
    const pos = sPos.xyz;
    const baseLum = sMeta.z;
    const mvPos = modelViewMatrix.mul(vec4(pos, 1.0));
    const viewDepth = max(float(1.0), mvPos.z.negate());
    const desiredSize = mix(float(0.055), float(0.115), baseLum);
    const minWorld = uWorldPerPxAt1.mul(viewDepth).mul(3.1);
    const clampedSize = max(desiredSize, minWorld);
    const ratio = desiredSize.div(clampedSize);
    return vec2(clampedSize, ratio.mul(ratio));
  });
  const starGeom = starGeomFn();

  const vStarCol = varying(
    Fn(([atten]) => {
      // Strictly warm-ivory to pale-champagne stars (zero blue/cobalt leakage!).
      const sCol = mix(vec3(1.00, 0.90, 0.74), vec3(1.00, 0.96, 0.88), smoothstep(0.20, 0.85, sMeta.y));
      return sCol.mul(sMeta.z).mul(0.26).mul(atten);
    })(starGeom.y),
    "vStarColor"
  );

  const starMat = new THREE.SpriteNodeMaterial();
  starMat.transparent = true;
  starMat.depthWrite = false;
  starMat.depthTest = true;
  starMat.blending = THREE.AdditiveBlending;
  starMat.positionNode = sPos.xyz;
  starMat.scaleNode = vec2(starGeom.x, starGeom.x);
  starMat.colorNode = Fn(() => {
    const d = uv().sub(0.5).mul(2.0);
    const r2 = dot(d, d);
    return vStarCol.mul(exp(r2.mul(-3.2)).mul(smoothstep(1.0, 0.25, r2)));
  })();
  starMat.opacityNode = float(1.0);

  const starSprite = new THREE.Sprite(starMat);
  starSprite.count = STAR_COUNT;
  starSprite.frustumCulled = false;
  starSprite.renderOrder = 0;
  scene.add(starSprite);

  // ---- 7. SINGLE-PASS KIT-COMPATIBLE HDR PIPELINE (ONE scene pass -> Bloom -> AgX + sRGB -> IGN Dither) ----
  const renderPipeline = new THREE.RenderPipeline(renderer);
  renderPipeline.outputColorTransform = false;

  const scenePass = pass(scene, camera);
  scenePass.setResolutionScale(internalScale);
  const sceneColor = scenePass.getTextureNode("output");

  const uBloomStrength = uniform(0.28);
  const uBloomRadius = uniform(0.36);
  const uBloomThreshold = uniform(1.05);
  const bloomPass = bloom(sceneColor, uBloomStrength, uBloomRadius, uBloomThreshold);

  renderPipeline.outputNode = Fn(() => {
    // Guard against negative or runaway HDR values (matches kit sanitizeHDR semantics).
    const hdrRaw = clamp(sceneColor.rgb, vec3(0.0, 0.0, 0.0), vec3(32.0, 32.0, 32.0));
    const bloomRaw = clamp(bloomPass.rgb, vec3(0.0, 0.0, 0.0), vec3(16.0, 16.0, 16.0));
    const bloomSafe = bloomRaw.div(bloomRaw.mul(0.45).add(1.0));
    const combined = hdrRaw.add(bloomSafe);
    // Gentle highlight shoulder prevents stress white-out while preserving crisp high-dynamic eclipse flare.
    const shoulder = combined.div(combined.mul(0.11).add(1.0));
    const tonemapped = renderOutput(vec4(shoulder, 1.0), THREE.AgXToneMapping, THREE.SRGBColorSpace);

    // Exact black-floor-safe IGN dither (pure black 0 stays exact 0 for Magic compositing).
    const ign = interleavedGradientNoise(screenCoordinate.xy).sub(0.5).div(255.0);
    const outRgb = vec3(
      ditherChannel(tonemapped.r, ign),
      ditherChannel(tonemapped.g, ign),
      ditherChannel(tonemapped.b, ign)
    );
    return vec4(outRgb, 1.0);
  })();

  const camTarget = new THREE.Vector3();
  const sunViewTmp = new THREE.Vector3();

  function updateLookAndCamera(shaped, lockCam = false) {
    uTime.value = shaped.t;
    uLevel.value = shaped.level;
    uBass.value = shaped.bass;
    uBeatWave.value = shaped.beatWave;
    uBeatEnergy.value = shaped.beatEnergy;
    uIntensity.value = shaped.intensityNorm;
    uStrobe.value = shaped.strobe;
    uShockAct.value = shaped.shockActivity;
    uBuildFactor.value = shaped.buildFactor;
    uRupture.value = shaped.rupture;

    const relHueRad = (shaped.hue - HUE_ANCHOR) * Math.PI * 2;
    uHueCos.value = Math.cos(relHueRad);
    uHueSin.value = Math.sin(relHueRad);

    // Backlit eclipse sun behind upper-left limb (diagonal umbra slices right rings cleanly).
    const sunDrift = lockCam ? 0.0 : Math.sin((shaped.t - 8.5) * 0.03) * 0.03;
    const baseSx = -0.76;
    const baseSz = -0.59;
    const sx = baseSx * Math.cos(sunDrift) - baseSz * Math.sin(sunDrift);
    const sz = baseSx * Math.sin(sunDrift) + baseSz * Math.cos(sunDrift);
    uSunDir.value.set(sx, 0.28, sz).normalize();

    uBloomStrength.value = Math.min(0.40, 0.26 + shaped.level * 0.05 + shaped.intensityNorm * 0.05 + shaped.shockActivity * 0.04);
    uBloomThreshold.value = Math.max(0.92, 1.12 - shaped.intensityNorm * 0.14);
    uBloomRadius.value = 0.36 + shaped.shockActivity * 0.06;

    // ---- COMPACT HERO CINEMA FRAMING WITH GENEROUS 4-BORDER MARGINS & LOWER-HALF HEADROOM ----
    // Zero camera zoom from /vj/height or energy: structural change comes strictly from the swarm itself!
    const dist = 5.00;
    const elev = 0.30;
    const orbitAz = lockCam ? 0.0 : (shaped.t - 8.5) * 0.020;

    // Sync subordinate calm ring mist tilt cleanly with ring precession (fades out in build/drop).
    ringMesh.rotation.set(
      RING_TILT_X + shaped.buildFactor * 0.07 - shaped.rupture * 0.08,
      0,
      RING_TILT_Z + shaped.buildFactor * 0.34 + shaped.rupture * 0.12
    );

    const cosE = Math.cos(elev);
    const sinE = Math.sin(elev);
    camera.position.set(
      dist * cosE * Math.sin(orbitAz),
      dist * sinE,
      dist * cosE * Math.cos(orbitAz)
    );

    // Look slightly below origin (y = -0.21) so the ringed Planet sits cleanly in upper-middle frame,
    // leaving clean dark margins on ALL four sides and generous lower-half headroom in drop & stress!
    camTarget.set(0.04, -0.21, 0.0);
    camera.lookAt(camTarget);
    camera.updateMatrixWorld();

    // Transform sun direction into camera view space for 3D-lit debris shard shading.
    sunViewTmp.copy(uSunDir.value).transformDirection(camera.matrixWorldInverse).normalize();
    uSunDirView.value.copy(sunViewTmp);
  }

  return {
    scene,
    camera,
    renderPipeline,
    internalScale,
    updateLookAndCamera,
  };
}
