// WebGPU TSL compute particle simulation for the Swarm planet concept (Round 2).
// 131,072 lean GPU-simulated particles (512 workgroups x 256 threads) arranged in a
// power-law size/luminance hierarchy across 2 scene sprite draws + stars:
//   Draw A (NormalBlending lit rocky debris & crust shards, 45,056 particles):
//     0: Hero ring boulders & shepherd chunks           (3,584)  3.8..9.5 px
//     1: Mid-size clumped ring streams & debris        (25,088)  2.3..4.2 px
//     2: Fractured Planet crust shards & ejecta        (16,384)  2.4..6.0 px
//   Draw B (AdditiveBlending fine dust, shock plumes & cities, 81,920 particles):
//     3: Fine ring dust & forward-scatter spiral wakes (51,200)  2.0..2.6 px
//     4: Planet crust embers & curved shock arcs       (22,528)  2.0..3.4 px
//     5: Warm night-side coastal city clusters          (8,192)  2.2..3.0 px
//   Draw C (AdditiveBlending deep-space starfield, 4,096 particles):
//     6: Warm cone-filtered distant stars               (4,096)  >= 3.0 px

import * as THREE from "three/webgpu";
import {
  Fn,
  If,
  Loop,
  instancedArray,
  instanceIndex,
  uniform,
  float,
  uint,
  vec3,
  vec4,
  sin,
  cos,
  acos,
  atan,
  log,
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
} from "three/tsl";
import { snoise } from "three/addons/tsl/math/curlNoise.js";
import { MAX_SHOCKS } from "./controls.js";

export const PARTICLE_COUNT = 131072; // 128 * 1024 — lean Apple Silicon TBDR budget
export const WORKGROUP_SIZE = 256;

export const TIER_HERO_RING_END = 3584;
export const TIER_MID_RING_END = 28672;
export const TIER_CRUST_SHARD_END = 45056;
export const TIER_RING_DUST_END = 96256;
export const TIER_CRUST_EMBER_END = 118784;
export const TIER_CITY_END = 126976;

export const RING_INNER_R = 1.30;
export const RING_OUTER_R = 2.04;

// Gentle oblique ring tilt paired with camera elev=0.31 rad (~17.8 deg):
// ring ellipse stays generously open in every state while backlit eclipse sun (-0.76, 0.28, -0.59)
// casts a curved diagonal planetary umbra cleanly across the right-hand rings.
export const RING_TILT_X = -0.06;
export const RING_TILT_Z = -0.16;
const RING_CX = Math.cos(RING_TILT_X);
const RING_SX = Math.sin(RING_TILT_X);
const RING_CZ = Math.cos(RING_TILT_Z);
const RING_SZ = Math.sin(RING_TILT_Z);

const hashU32 = Fn(([nIn]) => {
  const x = uint(nIn).toVar();
  x.assign(x.bitXor(x.shiftRight(uint(16))).mul(uint(0x7feb352d)));
  x.assign(x.bitXor(x.shiftRight(uint(15))).mul(uint(0x846ca68b)));
  x.assign(x.bitXor(x.shiftRight(uint(16))));
  return float(x.bitAnd(uint(0x00ffffff))).div(16777216.0);
});

export const sn3 = Fn(([p]) => snoise(p).mul(2.0).sub(1.0));

export const planetTopography = Fn(([dir]) => {
  const d = vec3(
    dir.x.mul(0.76).add(dir.z.mul(0.65)),
    dir.y,
    dir.x.mul(-0.65).add(dir.z.mul(0.76))
  );
  const w1 = vec3(
    sn3(d.mul(1.9).add(vec3(3.1, -1.4, 0.8))),
    sn3(d.mul(1.9).add(vec3(-2.3, 4.2, 1.9))),
    sn3(d.mul(1.9).add(vec3(1.4, 0.7, -3.5)))
  );
  const p = d.add(w1.mul(0.16));
  const f1 = sn3(p.mul(1.75)).mul(0.50);
  const f2 = sn3(p.mul(3.60).add(vec3(2.9, -1.4, 0.8))).mul(0.26);
  const r1 = float(1.0).sub(abs(sn3(p.mul(4.80).add(vec3(5.1, 1.3, -3.2))))).pow(2.2).mul(0.28);
  const landBase = f1.add(f2).sub(0.06);
  const landMask = smoothstep(-0.10, 0.16, landBase);
  return landBase.add(r1.mul(landMask));
});

// Deterministic coastal hub locator placing 8 tight warm hubs on the dark night hemisphere
// away from dead-center so the Planet face center stays pitch black while coastal hubs read clearly.
const findCityHub = Fn(([hid, seedU]) => {
  const hk0 = hid.mul(uint(107)).add(seedU.mul(uint(131))).add(uint(613));
  const hDir = vec3(0.45, -0.25, 0.85).toVar();
  const bScore = float(-10).toVar();
  Loop(10, ({ i }) => {
    const hk = hk0.add(uint(i).mul(uint(31)));
    const hu = hashU32(hk);
    const hv = hashU32(hk.add(uint(3)));
    // Place delicate coastal hubs well inside the dark right night hemisphere (away from center & extreme limb).
    const hx = hu.mul(0.62).add(0.16);
    const hy = hv.mul(0.82).sub(0.48);
    const hz2 = max(float(0.15), float(1.0).sub(hx.mul(hx)).sub(hy.mul(hy)));
    const cand = normalize(vec3(hx, hy, sqrt(hz2)));
    const h = planetTopography(cand);
    const centerDist = length(vec3(cand.x, cand.y.sub(0.16), float(0.0)));
    const centerGuard = smoothstep(0.30, 0.52, centerDist);
    const limbGuard = smoothstep(0.55, 0.78, cand.z);
    const score = float(1.0).sub(abs(h.sub(0.10)).mul(4.0)).add(centerGuard.mul(1.5)).add(limbGuard.mul(1.2));
    If(score.greaterThan(bScore), () => {
      bScore.assign(score);
      hDir.assign(cand);
    });
  });
  return normalize(hDir);
});

const curlOctave = Fn(([p]) => {
  const sx = sin(p.x);
  const sy = sin(p.y);
  const sz = sin(p.z);
  const cx = cos(p.x);
  const cy = cos(p.y);
  const cz = cos(p.z);
  return vec3(
    sx.mul(sy).negate().sub(cz.mul(cx)),
    sy.mul(sz).negate().sub(cx.mul(cy)),
    sz.mul(sx).negate().sub(cy.mul(cz))
  );
});

const rotBasisA = Fn(([v]) =>
  vec3(
    v.x.mul(0.80).add(v.y.mul(-0.48)).add(v.z.mul(0.36)),
    v.x.mul(0.60).add(v.y.mul(0.64)).add(v.z.mul(-0.48)),
    v.y.mul(0.60).add(v.z.mul(0.80))
  )
);

const curlField = Fn(([p, t]) => {
  const drift = vec3(t.mul(0.12), t.mul(-0.08), t.mul(0.10));
  const p1 = p.mul(1.25).add(drift);
  const p2 = rotBasisA(p).mul(2.35).add(vec3(1.7, -2.3, 0.9)).sub(drift.mul(1.1));
  return curlOctave(p1).add(curlOctave(p2).mul(0.32));
});

const rotY = Fn(([v, c, s]) =>
  vec3(v.x.mul(c).add(v.z.mul(s)), v.y, v.x.mul(s).negate().add(v.z.mul(c)))
);

export const applyRingTilt = Fn(([v]) => {
  const y1 = v.y.mul(RING_CX).sub(v.z.mul(RING_SX));
  const z1 = v.y.mul(RING_SX).add(v.z.mul(RING_CX));
  const x2 = v.x.mul(RING_CZ).sub(y1.mul(RING_SZ));
  const y2 = v.x.mul(RING_SZ).add(y1.mul(RING_CZ));
  return vec3(x2, y2, z1);
});

// Sample radial placement inside compact calm Cassini ring architecture (1.30..2.04),
// giving calm a tight classic Saturn read and leaving wide dark orbital space for build spiral arms
// and drop sheared shock curtains to uncoil into.
const sampleRingLayout = Fn(([r0, r1, r2, r3, r4]) => {
  const rRadius = float(1.64).toVar();
  const bandBright = float(0.75).toVar();
  const thickness = float(0.006).toVar();

  If(r0.lessThan(0.18), () => {
    rRadius.assign(mix(1.30, 1.44, r1));
    bandBright.assign(smoothstep(0.0, 0.25, r1).mul(0.42).add(0.28));
    thickness.assign(0.004);
  })
    .ElseIf(r0.lessThan(0.74), () => {
      const fine = sin(r1.mul(Math.PI * 12.0)).mul(0.22).add(0.82);
      const edge = smoothstep(0.0, 0.08, r1).mul(smoothstep(1.0, 0.92, r1));
      rRadius.assign(mix(1.48, 1.78, r1));
      bandBright.assign(fine.mul(edge.mul(0.45).add(0.55)));
      thickness.assign(0.006);
    })
    .Else(() => {
      const edge = smoothstep(0.0, 0.12, r1).mul(smoothstep(1.0, 0.85, r1));
      rRadius.assign(mix(1.86, 2.04, pow(r1, 0.92)));
      bandBright.assign(mix(0.76, 0.26, r1).mul(edge.mul(0.55).add(0.45)));
      thickness.assign(0.007);
    });

  const thetaBase = r2.mul(Math.PI * 2.0);
  const theta = thetaBase.add(sin(thetaBase.mul(7.0).add(rRadius.mul(9.0))).mul(0.05));
  const yOff = r4.sub(0.5).mul(2.0).mul(thickness);
  return vec4(cos(theta).mul(rRadius), yOff, sin(theta).mul(rRadius), bandBright);
});

export function createParticleSimulation(seed = 1337) {
  const posBuf = instancedArray(PARTICLE_COUNT, "vec4");
  const velBuf = instancedArray(PARTICLE_COUNT, "vec4");
  const homeBuf = instancedArray(PARTICLE_COUNT, "vec4");
  const metaBuf = instancedArray(PARTICLE_COUNT, "vec4");

  const uSeed = uniform(uint(seed >>> 0));
  const uDt = uniform(1 / 60);
  const uTime = uniform(0);
  const uSpin = uniform(0);
  const uLevel = uniform(0.5);
  const uBass = uniform(0);
  const uBassBreath = uniform(0);
  const uBeat = uniform(0);
  const uBeatWave = uniform(0);
  const uBeatEnergy = uniform(0);
  const uIntensity = uniform(0.4);
  const uEnergy = uniform(0.3);
  const uHitEnv = uniform(0);
  const uBuildFactor = uniform(0);
  const uRupture = uniform(0);

  const uShockDir = [];
  const uShockParam = [];
  for (let i = 0; i < MAX_SHOCKS; i++) {
    uShockDir.push(uniform(new THREE.Vector4(0, 0, 1, 0)));
    uShockParam.push(uniform(new THREE.Vector4(0, 0.25, 0, 1.06)));
  }

  // ---- INIT COMPUTE PASS ----
  const initKernel = Fn(() => {
    const idx = instanceIndex;
    const baseKey = idx.mul(uint(13)).add(uSeed.mul(uint(977)));
    const r0 = hashU32(baseKey.add(uint(1)));
    const r1 = hashU32(baseKey.add(uint(2)));
    const r2 = hashU32(baseKey.add(uint(3)));
    const r3 = hashU32(baseKey.add(uint(4)));
    const r4 = hashU32(baseKey.add(uint(5)));
    const r5 = hashU32(baseKey.add(uint(6)));

    const homePos = vec3(0, 0, 0).toVar();
    const homeW = float(0).toVar();
    // meta = vec4(kind, seedVal, baseLum, powerLawSize)
    const meta = vec4(0, r3, 0.5, 0.5).toVar();

    // ---- TIER 0: Hero Ring Boulders & Shepherd Chunks (3,584) ----
    If(idx.lessThan(uint(TIER_HERO_RING_END)), () => {
      const rl = sampleRingLayout(r0, r1, r2, r3, r4);
      const rRad = length(vec3(rl.x, float(0.0), rl.z));
      homePos.assign(rl.xyz);
      homeW.assign(rRad);
      // Heavy-tailed power-law size distribution (many 3.8..5.5px boulders, rare 7..10px hero chunks)
      const sizeTier = pow(r5, 2.35);
      const lum = clamp(rl.w.mul(0.65).add(0.35).mul(mix(0.75, 1.25, sizeTier)), 0.35, 1.25);
      meta.assign(vec4(0.0, r3, lum, sizeTier));
    })
      // ---- TIER 1: Mid-size Clumped Ring Streams & Debris (25,088) ----
      .ElseIf(idx.lessThan(uint(TIER_MID_RING_END)), () => {
        const rl = sampleRingLayout(r0, r1, r2, r3, r4);
        const rRad = length(vec3(rl.x, float(0.0), rl.z));
        homePos.assign(rl.xyz);
        homeW.assign(rRad);
        const sizeTier = pow(r5, 1.85);
        meta.assign(vec4(1.0, r3, rl.w.mul(mix(0.65, 1.15, sizeTier)), sizeTier));
      })
      // ---- TIER 2: Fractured Planet Crust Shards & Tectonic Ejecta (16,384) ----
      .ElseIf(idx.lessThan(uint(TIER_CRUST_SHARD_END)), () => {
        const bestDir = vec3(0, 1, 0).toVar();
        const bestH = float(-10).toVar();
        Loop(5, ({ i }) => {
          const k = baseKey.add(uint(i).mul(uint(37))).add(uint(17));
          const u = hashU32(k);
          const v = hashU32(k.add(uint(7)));
          const z = u.mul(2.0).sub(1.0);
          const phi = v.mul(Math.PI * 2.0);
          const rad = sqrt(max(float(0.0), float(1.0).sub(z.mul(z))));
          const cand = vec3(rad.mul(cos(phi)), z, rad.mul(sin(phi)));
          const h = planetTopography(cand);
          If(h.greaterThan(bestH), () => {
            bestH.assign(h);
            bestDir.assign(cand);
          });
        });
        const elev = clamp(bestH, 0.0, 1.0);
        const radius = float(1.001).add(elev.mul(0.004)).add(r4.mul(0.001));
        homePos.assign(bestDir.mul(radius));
        homeW.assign(elev);
        const sizeTier = pow(r5, 2.1);
        meta.assign(vec4(2.0, r3, clamp(elev.mul(0.7).add(0.45), 0.35, 1.15), sizeTier));
      })
      // ---- TIER 3: Fine Ring Dust & Forward-Scatter Spiral Wakes (51,200) ----
      .ElseIf(idx.lessThan(uint(TIER_RING_DUST_END)), () => {
        const rl = sampleRingLayout(r0, r1, r2, r3, r4);
        const rRad = length(vec3(rl.x, float(0.0), rl.z));
        homePos.assign(rl.xyz);
        homeW.assign(rRad);
        meta.assign(vec4(3.0, r3, rl.w, pow(r5, 1.5)));
      })
      // ---- TIER 4: Planet Crust Embers, Fissure Streams & Shock Plumes (22,528) ----
      .ElseIf(idx.lessThan(uint(TIER_CRUST_EMBER_END)), () => {
        const bestDir = vec3(0, 1, 0).toVar();
        const bestH = float(-10).toVar();
        Loop(4, ({ i }) => {
          const k = baseKey.add(uint(i).mul(uint(41))).add(uint(73));
          const u = hashU32(k);
          const v = hashU32(k.add(uint(9)));
          const z = u.mul(2.0).sub(1.0);
          const phi = v.mul(Math.PI * 2.0);
          const rad = sqrt(max(float(0.0), float(1.0).sub(z.mul(z))));
          const cand = vec3(rad.mul(cos(phi)), z, rad.mul(sin(phi)));
          const h = planetTopography(cand);
          If(h.greaterThan(bestH), () => {
            bestH.assign(h);
            bestDir.assign(cand);
          });
        });
        const elev = clamp(bestH, 0.0, 1.0);
        const radius = float(1.001).add(elev.mul(0.004));
        homePos.assign(bestDir.mul(radius));
        homeW.assign(elev);
        meta.assign(vec4(4.0, r3, clamp(elev.mul(0.65).add(0.40), 0.35, 1.1), r5));
      })
      // ---- TIER 5: Warm Night-Side Coastal City Constellations (8,192) ----
      .ElseIf(idx.lessThan(uint(TIER_CITY_END)), () => {
        const hubId = idx.bitAnd(uint(7)).add(idx.shiftRight(uint(12)).bitAnd(uint(3)));
        const hubDir = findCityHub(hubId, uSeed);
        const hubKey = hubId.mul(uint(107)).add(uSeed.mul(uint(131))).add(uint(613));
        const hubTier = hashU32(hubKey.add(uint(99)));
        // Broader delicate coastal webs (0.08..0.18) so cities read as intricate constellations, not hot spots!
        const hubScale = mix(0.085, 0.185, pow(hubTier, 1.2));
        const hubPower = mix(0.55, 0.95, pow(hubTier, 1.1));

        const upRef = abs(hubDir.y).greaterThan(0.9).select(vec3(1, 0, 0), vec3(0, 1, 0));
        const tanU = normalize(cross(upRef, hubDir));
        const tanV = normalize(cross(hubDir, tanU));

        const isArm = r2.greaterThan(0.32);
        const armAng = fract(r2.mul(4.0)).mul(Math.PI * 2.0).add(hubTier.mul(6.283));
        const ang = isArm.select(armAng.add(r1.sub(0.5).mul(0.28)), r1.mul(Math.PI * 2.0));
        const distR = isArm.select(
          pow(r0, 1.05).mul(hubScale).mul(2.15),
          pow(r0, 1.45).mul(hubScale).mul(0.95)
        );
        const cityDir = normalize(
          hubDir.add(tanU.mul(cos(ang).mul(distR))).add(tanV.mul(sin(ang).mul(distR)))
        );
        const coreFalloff = exp(distR.div(max(float(0.032), hubScale)).mul(-2.1));
        const cityLum = hubPower.mul(coreFalloff.mul(0.75).add(0.20));

        homePos.assign(cityDir.mul(1.0025));
        homeW.assign(0.0);
        meta.assign(vec4(5.0, r3, cityLum, pow(r5, 1.6)));
      })
      // ---- TIER 6: Warm Cone-Filtered Deep-Space Stars (4,096) ----
      .Else(() => {
        const z = r0.mul(2.0).sub(1.0);
        const phi = r1.mul(Math.PI * 2.0);
        const rad = sqrt(max(float(0.0), float(1.0).sub(z.mul(z))));
        const sDir = vec3(rad.mul(cos(phi)), z, rad.mul(sin(phi)));
        const dist = mix(46.0, 68.0, r2);
        homePos.assign(sDir.mul(dist));
        homeW.assign(dist);
        const starMag = pow(r4, 4.6).mul(0.92).add(0.08);
        meta.assign(vec4(6.0, r3, starMag, r5));
      });

    homeBuf.element(idx).assign(vec4(homePos, homeW));
    metaBuf.element(idx).assign(meta);

    const kInit = meta.x;
    const isRing = kInit.lessThan(1.5).or(kInit.greaterThan(2.5).and(kInit.lessThan(3.5)));
    const startPos = isRing.select(applyRingTilt(homePos), homePos);
    posBuf.element(idx).assign(vec4(startPos, 0.0));
    velBuf.element(idx).assign(vec4(0.0, 0.0, 0.0, 0.0));
  });

  // ---- PER-STEP SIMULATION COMPUTE PASS ----
  const updateKernel = Fn(() => {
    const idx = instanceIndex;
    const h = homeBuf.element(idx);
    const m = metaBuf.element(idx);
    const curP = posBuf.element(idx);
    const curV = velBuf.element(idx);

    const kind = m.x;
    const seedVal = m.y;
    const sizeTier = m.w;
    const dt = uDt;

    const isRing = kind.lessThan(1.5).or(kind.greaterThan(2.5).and(kind.lessThan(3.5)));
    const isCrust = kind.greaterThan(1.5).and(kind.lessThan(2.5)).or(kind.greaterThan(3.5).and(kind.lessThan(4.5)));

    // ---- RING SWARM (Tiers 0, 1, 3): Calm Cassini -> Build Braided Spiral Arms -> Drop Sheared Arcs ----
    If(isRing, () => {
      const p = curP.xyz.toVar();
      const energy = curP.w.toVar();
      const v = curV.xyz.toVar();

      const baseR = max(float(1.25), h.w);
      const rNorm = clamp(baseR.sub(RING_INNER_R).div(RING_OUTER_R - RING_INNER_R), 0.0, 1.0);
      const omega = float(0.165).div(pow(baseR, 1.45));
      const speedMult = float(1.0).add(uEnergy.mul(0.28)).add(uBuildFactor.mul(0.16));
      const orbitDelta = uTime.mul(omega).mul(speedMult);
      const baseTheta = atan(h.z, h.x);
      const theta0 = baseTheta.add(orbitDelta);

      // Act 2 (build): Dramatic 2-arm grand-design logarithmic spiral uncoiling + orbital plane precession!
      const spPhase = theta0.mul(2.0).sub(log(baseR).mul(8.6)).sub(uTime.mul(0.36));
      const spSin = sin(spPhase);
      const spCos = cos(spPhase);
      const armCrest = spCos.mul(0.5).add(0.5);

      const dThetaSpiral = spSin.negate().mul(0.44).mul(uBuildFactor).mul(float(0.50).add(rNorm.mul(0.50)));
      const dRSpiral = spCos
        .mul(0.26)
        .add(float(0.14).add(armCrest.mul(0.40)).mul(smoothstep(0.12, 1.0, rNorm)))
        .mul(uBuildFactor);

      // Braided 3D orbital weave: alternating radial bands tilt cleanly above/below the ring plane
      const ribbonParity = sin(baseR.mul(16.0));
      const wakeRipple = spSin
        .mul(0.12)
        .mul(ribbonParity)
        .add(armCrest.mul(0.08).mul(sin(theta0.mul(2.0).add(0.9).sub(uTime.mul(0.28)))))
        .mul(uBuildFactor)
        .mul(float(0.35).add(rNorm.mul(0.65)));

      const beatDist = rNorm.sub(uBeatWave);
      const beatRing = exp(beatDist.mul(beatDist).mul(-42.0)).mul(uBeatEnergy);

      // Act 3 (drop/stress): Organic sheared ribbons with power-law feathered outer boulders
      // (ZERO hard rEff wall — prevents any cylindrical rim pile-up at the left/right ring tips!).
      const rupWave = sin(theta0.mul(3.0).sub(log(baseR).mul(6.2)).sub(uTime.mul(0.90)));
      const tailFactor = pow(seedVal, 1.9);
      const dRSpiralSoft = dRSpiral.div(abs(dRSpiral).mul(1.25).add(1.0));
      const dRRuptureRaw = rupWave
        .mul(0.24)
        .add(tailFactor.mul(0.46).mul(rNorm))
        .sub(float(0.08).mul(float(1.0).sub(tailFactor)).mul(rNorm))
        .mul(uRupture);
      const dRRupture = dRRuptureRaw.div(abs(dRRuptureRaw).mul(1.35).add(1.0));

      const rUncapped = max(float(1.24), baseR.add(dRSpiralSoft).add(dRRupture).add(beatRing.mul(0.05)));
      // Smooth individual per-particle outer feather so boulders taper gracefully into black space
      const outerExcess = max(float(0.0), rUncapped.sub(2.22));
      const rEff = float(2.22)
        .min(rUncapped)
        .add(outerExcess.div(outerExcess.mul(2.0).add(1.0)).mul(mix(float(0.24), float(0.48), seedVal)));

      // Taper vertical thickness smoothly toward a feathered lens edge at the outermost tips
      // (eliminates any cylinder-wall tangent edge in drop & stress while keeping mid-ring blast arcs tall!).
      const outerVertTaper = mix(float(1.0), float(0.14), smoothstep(2.00, 2.52, rEff));
      const dYRupture = sin(theta0.mul(2.0).add(baseR.mul(4.5)).add(seedVal.mul(6.283)))
        .mul(mix(float(0.12), float(0.46), pow(seedVal, 1.50)))
        .mul(uRupture)
        .mul(float(0.35).add(rNorm.mul(0.65)))
        .mul(outerVertTaper);

      const thetaEff = theta0.add(dThetaSpiral);
      const yRaw = h.y.add(wakeRipple).add(dYRupture).add(beatRing.mul(0.04).mul(sin(theta0.mul(3.0))));
      // Smooth rational soft-compression prevents any flat horizontal boundary line across the front face!
      const yEff = yRaw.div(abs(yRaw).mul(1.25).add(1.0));

      // Dynamic ring-plane precession driven smoothly by uBuildFactor & uRupture (zero camera movement!):
      // calm = -0.16 rad (down-right), build = +0.18 rad (braided up-right spiral), drop = +0.30 rad!
      const dynTiltZ = float(RING_TILT_Z).add(uBuildFactor.mul(0.34)).add(uRupture.mul(0.12));
      const dynTiltX = float(RING_TILT_X).add(uBuildFactor.mul(0.07)).sub(uRupture.mul(0.08));
      const dCx = cos(dynTiltX);
      const dSx = sin(dynTiltX);
      const dCz = cos(dynTiltZ);
      const dSz = sin(dynTiltZ);

      const dynTilt = (lv) => {
        const y1 = lv.y.mul(dCx).sub(lv.z.mul(dSx));
        const z1 = lv.y.mul(dSx).add(lv.z.mul(dCx));
        const x2 = lv.x.mul(dCz).sub(y1.mul(dSz));
        const y2 = lv.x.mul(dSz).add(y1.mul(dCz));
        return vec3(x2, y2, z1);
      };

      const localTarget = vec3(cos(thetaEff).mul(rEff), yEff, sin(thetaEff).mul(rEff));
      const targetWorld = dynTilt(localTarget);
      const localTan = vec3(sin(thetaEff).negate(), float(0.0), cos(thetaEff));
      const targetVel = dynTilt(localTan).mul(omega.mul(speedMult).mul(rEff));

      // Shock fronts shear ring boulders into curved orbital fountains (organic velocity-tapered, zero hard wall!).
      const shockAcc = vec3(0.0, 0.0, 0.0).toVar();
      const shockHeat = beatRing.mul(0.55).add(armCrest.mul(uBuildFactor).mul(0.24)).toVar();
      const rDirWorld = dynTilt(vec3(cos(thetaEff), float(0.0), sin(thetaEff)));
      const ringUpWorld = dynTilt(vec3(0.0, 1.0, 0.0));
      const tanWorld = dynTilt(localTan);

      for (let sIdx = 0; sIdx < MAX_SHOCKS; sIdx++) {
        const sDir = uShockDir[sIdx];
        const sPar = uShockParam[sIdx];
        const sAmp = sPar.z.mul(sDir.w);
        If(sAmp.greaterThan(0.002), () => {
          const dr = baseR.sub(sPar.w);
          const rBand = exp(dr.mul(dr).mul(-14.0));
          const azAlign = dot(rDirWorld, sDir.xyz).mul(0.45).add(0.60);
          const sForce = sAmp.div(sAmp.mul(0.80).add(1.0));
          const blast = rBand.mul(sForce).mul(max(float(0.15), azAlign));

          // Power-law scatter so most chunks ride a tight coherent shock arc while select hero rocks soar higher
          const fragScale = mix(float(0.45), float(1.28), pow(seedVal, 1.55));
          const arcDir = sin(thetaEff.mul(2.0).add(baseR.mul(3.0))).add(0.24);
          const radKick = rDirWorld.mul(blast.mul(11.0).mul(fragScale));
          const vertKick = ringUpWorld.mul(blast.mul(12.2).mul(arcDir).mul(fragScale).mul(outerVertTaper.mul(0.75).add(0.25)));
          const tanKick = tanWorld.mul(blast.mul(9.0).mul(fragScale));

          shockAcc.addAssign(radKick.add(vertKick).add(tanKick));
          shockHeat.addAssign(blast.mul(1.25));
        });
      }

      const dispVec = p.sub(targetWorld);
      const dispLen = length(dispVec);
      const flightCurl = curlField(p.mul(0.95), uTime.mul(0.65)).mul(min(dispLen, float(0.55)).mul(1.8));
      const kSpring = float(10.5).add(dispLen.mul(9.0));
      const kDamp = float(4.5);
      const restore = targetWorld.sub(p).mul(kSpring).add(targetVel.sub(v).mul(kDamp));

      v.addAssign(restore.add(shockAcc).add(flightCurl).mul(dt));
      const vLen = length(v);
      If(vLen.greaterThan(2.4), () => {
        v.mulAssign(float(2.4).div(vLen));
      });
      p.addAssign(v.mul(dt));

      // Soft per-particle feathered outer elastic brake prevents any shared spherical wall silhouette!
      const pLen = length(p);
      const softCapR = mix(float(2.32), float(2.72), seedVal);
      If(pLen.lessThan(1.12), () => {
        p.assign(p.div(max(pLen, float(1e-4))).mul(1.12));
      }).ElseIf(pLen.greaterThan(softCapR), () => {
        const excess = pLen.sub(softCapR);
        const softLen = softCapR.add(excess.div(excess.mul(3.0).add(1.0)).mul(0.20));
        p.assign(p.div(pLen).mul(softLen));
      });

      const rawHeat = shockHeat.add(dispLen.mul(1.6)).add(uRupture.mul(0.18)).add(uHitEnv.mul(0.15));
      const targetEnergy = rawHeat.div(rawHeat.mul(0.75).add(1.0)).mul(1.15);
      const nextEnergy = max(energy.mul(exp(dt.mul(-2.4))), targetEnergy);

      const dispNorm = clamp(dispLen.mul(2.4).add(armCrest.mul(uBuildFactor).mul(0.40)), 0.0, 1.0);
      posBuf.element(idx).assign(vec4(p, nextEnergy));
      velBuf.element(idx).assign(vec4(v, dispNorm));
    })
      // ---- PLANET CRUST SHARDS & FISSURE EMBERS (Tiers 2 & 4): Solid Calm -> Sculpted Limb Streams -> Curved Ballistic Arcs ----
      .ElseIf(isCrust, () => {
        const p = curP.xyz.toVar();
        const energy = curP.w.toVar();
        const v = curV.xyz.toVar();

        const elev = h.w;
        const cSpin = cos(uSpin);
        const sSpin = sin(uSpin);
        const rotHome = rotY(h.xyz, cSpin, sSpin);
        const homeDir = normalize(rotHome);
        const zonalTan = normalize(vec3(homeDir.z.negate(), float(0.0), homeDir.x).add(vec3(0.0001, 0.0, 0.0001)));

        // Organize crust breakup along sleek equatorial/mid-latitude tangential fault streams
        // (gently taming extreme north-pole vertical lift so debris sweeps sideways into the rings,
        // keeping the top 5% screen margin dark and pitch-black Planet face center unobstructed!).
        const lon = atan(homeDir.z, homeDir.x);
        const faultBand = sin(lon.mul(3.0).add(homeDir.y.mul(4.8)));
        const faultMask = smoothstep(0.44, 0.88, faultBand);
        const poleSoftCap = float(1.0).sub(smoothstep(0.58, 0.90, homeDir.y).mul(0.65));
        const nearCenter = smoothstep(0.42, 0.76, homeDir.z).mul(
          float(1.0).sub(smoothstep(0.20, 0.54, length(vec3(homeDir.x, homeDir.y.sub(0.18), float(0.0)))))
        );
        const faceKeepClear = float(1.0).sub(nearCenter).mul(poleSoftCap);

        // Act 2 (build): sleek curved golden debris ribbons peel tangentially off the Planet's limbs!
        const streamMask = faultMask.mul(smoothstep(0.44, 0.80, seedVal)).mul(faceKeepClear);
        const buildLift = streamMask
          .mul(uBuildFactor)
          .mul(mix(0.12, 0.34, pow(seedVal, 1.6)))
          .mul(float(0.65).add(elev.mul(0.35)));
        const buildShear = zonalTan
          .mul(buildLift.mul(2.35))
          .add(curlField(homeDir.mul(1.35), uTime.mul(0.50)).mul(buildLift.mul(0.85)));

        const rupStream = faultMask.mul(pow(seedVal, 2.0)).mul(faceKeepClear);
        const rupLift = rupStream.mul(uRupture).mul(0.24);
        const targetHome = rotHome.mul(float(1.0).add(buildLift).add(rupLift)).add(buildShear);
        const targetVel = zonalTan.mul(float(0.036).add(uEnergy.mul(0.020)));

        // Act 3 (drop & stress): shock fronts launch curved orbital ballistic arcs sweeping sideways off the Planet!
        const shockAcc = vec3(0.0, 0.0, 0.0).toVar();
        const shockHeat = buildLift.mul(3.2).add(rupLift.mul(2.5)).toVar();
        const localTurb = curlField(homeDir.mul(1.30), uTime.mul(0.70));

        for (let sIdx = 0; sIdx < MAX_SHOCKS; sIdx++) {
          const sDir = uShockDir[sIdx];
          const sPar = uShockParam[sIdx];
          const sAmp = sPar.z.mul(sDir.w);
          If(sAmp.greaterThan(0.002), () => {
            const cosTh = clamp(dot(homeDir, sDir.xyz), -0.9999, 0.9999);
            const theta = acos(cosTh);
            const edgeWarp = localTurb.x.mul(0.08);
            const diff = theta.sub(sPar.x.add(edgeWarp)).div(max(float(0.16), sPar.y.mul(1.05)));
            const band = exp(diff.mul(diff).negate());

            const sForce = sAmp.div(sAmp.mul(0.78).add(1.0));
            const ribbonSelect = faultMask.mul(0.78).add(0.22).mul(pow(seedVal, 1.55)).mul(faceKeepClear);
            const gust = band.mul(sForce).mul(ribbonSelect);
            const swirlAxis = normalize(cross(homeDir, sDir.xyz).add(vec3(0.0003, 0.0005, 0.0002)));

            const radialKick = homeDir.mul(gust.mul(14.5));
            const curveKick = zonalTan.mul(gust.mul(17.5)).add(swirlAxis.mul(gust.mul(7.0)));
            shockAcc.addAssign(radialKick.add(curveKick));

            const crestCore = exp(diff.mul(diff).mul(-2.8));
            shockHeat.addAssign(
              band.mul(sForce).mul(0.95).add(crestCore.mul(sForce).mul(1.35)).mul(faultMask.mul(0.70).add(0.30)).mul(faceKeepClear)
            );
          });
        }

        const alt = max(float(0.0), length(p).sub(1.001));
        const flightDeflect = zonalTan
          .mul(alt.mul(3.8))
          .add(curlField(p.mul(1.15), uTime.mul(0.75)).mul(alt.mul(1.1)));

        const kSpring = float(8.8).add(pow(alt, 1.4).mul(24.0));
        const kDamp = float(3.9);
        const restore = targetHome.sub(p).mul(kSpring).add(targetVel.sub(v).mul(kDamp));

        v.addAssign(restore.add(shockAcc).add(flightDeflect).mul(dt));
        const vLen = length(v);
        If(vLen.greaterThan(2.4), () => {
          v.mulAssign(float(2.4).div(vLen));
        });
        p.addAssign(v.mul(dt));

        // Soft organic outer taper (keeps top border dark while allowing bold curved tangential arcs up to r ~ 1.66)
        const pLen = length(p);
        If(pLen.lessThan(1.001), () => {
          p.assign(p.div(max(pLen, float(1e-4))).mul(1.001));
        }).ElseIf(pLen.greaterThan(1.34), () => {
          const excess = pLen.sub(1.34);
          const softLen = float(1.34).add(excess.div(excess.mul(2.8).add(1.0)).mul(0.32));
          p.assign(p.div(pLen).mul(softLen));
        });

        const finalAlt = max(float(0.0), length(p).sub(1.003));
        const rawHeat = shockHeat.add(finalAlt.mul(2.4)).add(uHitEnv.mul(0.15));
        const targetEnergy = rawHeat.div(rawHeat.mul(0.72).add(1.0)).mul(1.20);
        const nextEnergy = max(energy.mul(exp(dt.mul(-2.5))), targetEnergy);

        posBuf.element(idx).assign(vec4(p, nextEnergy));
        velBuf.element(idx).assign(vec4(v, clamp(finalAlt.mul(4.0), 0.0, 1.0)));
      })
      // ---- TIER 5: Warm Night-Side City Clusters (anchored to Planet spin) ----
      .ElseIf(kind.lessThan(5.5), () => {
        const cSpin = cos(uSpin);
        const sSpin = sin(uSpin);
        const rotHome = rotY(h.xyz, cSpin, sSpin);
        posBuf.element(idx).assign(vec4(rotHome, 0.0));
        velBuf.element(idx).assign(vec4(0.0, 0.0, 0.0, 0.0));
      })
      // ---- TIER 6: Static Warm Deep-Space Stars ----
      .Else(() => {
        posBuf.element(idx).assign(vec4(h.xyz, 0.0));
        velBuf.element(idx).assign(vec4(0.0, 0.0, 0.0, 0.0));
      });
  });

  const initCompute = initKernel().compute(PARTICLE_COUNT, [WORKGROUP_SIZE]);
  const updateCompute = updateKernel().compute(PARTICLE_COUNT, [WORKGROUP_SIZE]);

  function syncUniforms(dt, shaped) {
    uDt.value = dt;
    uTime.value = shaped.t;
    uSpin.value = shaped.t * (0.036 + 0.020 * shaped.energy);
    uLevel.value = shaped.level;
    uBass.value = shaped.bass;
    uBassBreath.value = shaped.bassBreath;
    uBeat.value = shaped.beat;
    uBeatWave.value = shaped.beatWave;
    uBeatEnergy.value = shaped.beatEnergy;
    uIntensity.value = shaped.intensityNorm;
    uEnergy.value = shaped.energy;
    uHitEnv.value = shaped.hitEnv;
    uBuildFactor.value = shaped.buildFactor;
    uRupture.value = shaped.rupture;

    for (let i = 0; i < MAX_SHOCKS; i++) {
      const s = shaped.shocks[i];
      uShockDir[i].value.set(s.dirX, s.dirY, s.dirZ, s.active ? s.strength : 0);
      uShockParam[i].value.set(s.frontAngle, s.width, s.active ? s.fade : 0, s.ringRadius);
    }
  }

  return {
    posBuf,
    velBuf,
    homeBuf,
    metaBuf,
    initCompute,
    updateCompute,
    syncUniforms,
    uniforms: {
      uSpin,
      uShockDir,
      uShockParam,
    },
  };
}
