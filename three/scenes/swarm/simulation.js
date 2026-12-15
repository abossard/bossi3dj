// WebGPU TSL compute particle simulation for the Swarm production scene (three/kit v0.5).
// 131,072 GPU-simulated particles (512 workgroups x 256 threads) across three draws:
//   Draw A (NormalBlending, 45,056 particles — 4 procedural shape archetypes + depth softening):
//     0: Hero ring boulders & shepherd chunks           (3,584)
//     1: Mid-size clumped ring streams & debris        (25,088)
//     2: Fractured Planet crust shards & ejecta        (16,384)
//   Draw B (AdditiveBlending, 81,920 particles):
//     3: Fine ring dust & forward-scatter spiral wakes (51,200)
//     4: Planet crust embers & curved shock arcs       (22,528)
//     5: Subtle far-plane deep orbital dust veil        (8,192)  (replaces legacy right-limb city smears)
//   Draw C (AdditiveBlending, 4,096 particles):
//     6: Warm cone-filtered twinkle-free deep stars     (4,096)
//
// Root-cause physics improvements over Round 2 concept:
//   1. Removes `yRaw / (1 + 1.25 * abs(yRaw))` flat horizontal slab compression wall.
//   2. Splits ring particles into a coherent Hero Core Ring Spine (B-band + Cassini division gap)
//      and outer/excited curved 3D Keplerian peel arcs so ring hero path survives drop & stress.
//   3. Symplectic integration with exact exponential damping and uniform sub-stepping (uSubSteps 1..6)
//      for unconditional stability across 30/60/120 Hz and dt = 0.1 s live hitches.
//   4. Eliminates foreshortened right-limb city smears on the dark planet disc (optional
//      diagLegacyCities flag only for reproducing and proving the Round 2 defect).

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
  int,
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

export const PARTICLE_COUNT = 131072; // 512 workgroups * 256 threads
export const WORKGROUP_SIZE = 256;

export const TIER_HERO_RING_END = 3584;
export const TIER_MID_RING_END = 28672;
export const TIER_CRUST_SHARD_END = 45056;
export const TIER_RING_DUST_END = 96256;
export const TIER_CRUST_EMBER_END = 118784;
export const TIER_FAR_DUST_END = 126976;

export const RING_INNER_R = 1.28;
export const RING_CORE_IN = 1.47;
export const RING_CORE_OUT = 1.74;
export const RING_OUTER_IN = 1.85;
export const RING_OUTER_R = 2.08;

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

// Legacy Round 2 city hub locator (used ONLY when diagLegacyCities=true to reproduce the calm right-limb streak).
const findLegacyCityHub = Fn(([hid, seedU]) => {
  const hk0 = hid.mul(uint(107)).add(seedU.mul(uint(131))).add(uint(613));
  const hDir = vec3(0.45, -0.25, 0.85).toVar();
  const bScore = float(-10).toVar();
  Loop(10, ({ i }) => {
    const hk = hk0.add(uint(i).mul(uint(31)));
    const hu = hashU32(hk);
    const hv = hashU32(hk.add(uint(3)));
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

// Ring architecture with crisp C-band, dense luminous B-band hero spine, dark Cassini gap (1.74..1.85),
// and outer A-band that peels into curved 3D spiral/ballistic arcs.
const sampleRingLayout = Fn(([r0, r1, r2, r3, r4]) => {
  const rRadius = float(1.60).toVar();
  const bandBright = float(0.75).toVar();
  const thickness = float(0.005).toVar();

  If(r0.lessThan(0.17), () => {
    rRadius.assign(mix(RING_INNER_R, 1.43, r1));
    bandBright.assign(smoothstep(0.0, 0.25, r1).mul(0.42).add(0.28));
    thickness.assign(0.004);
  })
    .ElseIf(r0.lessThan(0.73), () => {
      const fine = sin(r1.mul(Math.PI * 10.0)).mul(0.18).add(0.84);
      const edge = smoothstep(0.0, 0.08, r1).mul(smoothstep(1.0, 0.92, r1));
      rRadius.assign(mix(RING_CORE_IN, RING_CORE_OUT, r1));
      bandBright.assign(fine.mul(edge.mul(0.42).add(0.60)));
      thickness.assign(0.005);
    })
    .Else(() => {
      const edge = smoothstep(0.0, 0.10, r1).mul(smoothstep(1.0, 0.86, r1));
      rRadius.assign(mix(RING_OUTER_IN, RING_OUTER_R, pow(r1, 0.92)));
      bandBright.assign(mix(0.80, 0.30, r1).mul(edge.mul(0.55).add(0.45)));
      thickness.assign(0.006);
    });

  const thetaBase = r2.mul(Math.PI * 2.0);
  const theta = thetaBase.add(sin(thetaBase.mul(7.0).add(rRadius.mul(9.0))).mul(0.045));
  const yOff = r4.sub(0.5).mul(2.0).mul(thickness);
  return vec4(cos(theta).mul(rRadius), yOff, sin(theta).mul(rRadius), bandBright);
});

// Shared ring-role helper: 1 for dense core B-band hero spine particles, 0 for outer/excited peel streams.
export const ringCoreSpineWeight = Fn(([baseR, seedVal]) => {
  const inCore = smoothstep(RING_CORE_IN - 0.02, RING_CORE_IN + 0.03, baseR).mul(
    smoothstep(RING_CORE_OUT + 0.02, RING_CORE_OUT - 0.03, baseR)
  );
  return inCore.mul(float(1.0).sub(smoothstep(0.36, 0.64, seedVal)));
});

export function createParticleSimulation(seed = 1337, options = {}) {
  const diagLegacyCities = options.diagLegacyCities === true;

  const posBuf = instancedArray(PARTICLE_COUNT, "vec4");
  const velBuf = instancedArray(PARTICLE_COUNT, "vec4");
  const homeBuf = instancedArray(PARTICLE_COUNT, "vec4");
  const metaBuf = instancedArray(PARTICLE_COUNT, "vec4");

  const uSeed = uniform(uint(seed >>> 0));
  const uSubDt = uniform(1 / 60);
  const uSubSteps = uniform(int(1));
  const uTime = uniform(0);
  const uSpin = uniform(0);
  const uOrbitPhase = uniform(0);
  const uLevel = uniform(0.5);
  const uBass = uniform(0);
  const uBassBreath = uniform(0);
  const uBeat = uniform(0);
  const uBeatWave = uniform(0);
  const uBeatEnergy = uniform(0);
  const uIntensity = uniform(0.5);
  const uEnergy = uniform(0.3);
  const uHitEnv = uniform(0);
  const uBuildFactor = uniform(0);
  const uBreakdown = uniform(0);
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
      const sizeTier = pow(r5, 2.25);
      const lum = clamp(rl.w.mul(0.65).add(0.35).mul(mix(0.75, 1.30, sizeTier)), 0.35, 1.30);
      meta.assign(vec4(0.0, r3, lum, sizeTier));
    })
      // ---- TIER 1: Mid-size Clumped Ring Streams & Debris (25,088) ----
      .ElseIf(idx.lessThan(uint(TIER_MID_RING_END)), () => {
        const rl = sampleRingLayout(r0, r1, r2, r3, r4);
        const rRad = length(vec3(rl.x, float(0.0), rl.z));
        homePos.assign(rl.xyz);
        homeW.assign(rRad);
        const sizeTier = pow(r5, 1.80);
        meta.assign(vec4(1.0, r3, rl.w.mul(mix(0.65, 1.20, sizeTier)), sizeTier));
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
        const sizeTier = pow(r5, 2.05);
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
      // ---- TIER 5: Subtle Far-Plane Deep Space Dust Veil (8,192) ----
      // Replaces legacy foreshortened right-limb city smears (only enabled if diagLegacyCities=true).
      .ElseIf(idx.lessThan(uint(TIER_FAR_DUST_END)), () => {
        if (diagLegacyCities) {
          const hubId = idx.bitAnd(uint(7)).add(idx.shiftRight(uint(12)).bitAnd(uint(3)));
          const hubDir = findLegacyCityHub(hubId, uSeed);
          const hubKey = hubId.mul(uint(107)).add(uSeed.mul(uint(131))).add(uint(613));
          const hubTier = hashU32(hubKey.add(uint(99)));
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
        } else {
          // Deep orbital far-plane dust scattered well behind and wide around the planet/rings
          // (radius 5.5..24.0, biased behind planet z < -1.5, creating an atmospheric far depth plane
          // without ever touching the dark planet disc or lifting pure black space).
          const az = r0.mul(Math.PI * 2.0);
          const bandLat = r1.sub(0.5).mul(2.0);
          // Concentrate subtly along a tilted deep-space ecliptic band behind the planet
          const elev = bandLat.mul(abs(bandLat)).mul(0.85);
          const farDist = mix(6.5, 26.0, pow(r2, 0.72));
          const cosEl = cos(elev);
          const rawDir = vec3(cos(az).mul(cosEl), sin(elev), sin(az).mul(cosEl));
          // Gently tilt the far dust plane obliquely across the backdrop
          const dPos = applyRingTilt(rawDir.mul(farDist));
          homePos.assign(dPos);
          homeW.assign(farDist);
          const dustLum = pow(r4, 2.2).mul(0.85).add(0.15);
          meta.assign(vec4(5.0, r3, dustLum, pow(r5, 1.3)));
        }
      })
      // ---- TIER 6: Warm Cone-Filtered Twinkle-Free Deep-Space Stars (4,096) ----
      .Else(() => {
        const z = r0.mul(2.0).sub(1.0);
        const phi = r1.mul(Math.PI * 2.0);
        const rad = sqrt(max(float(0.0), float(1.0).sub(z.mul(z))));
        const sDir = vec3(rad.mul(cos(phi)), z, rad.mul(sin(phi)));
        const dist = mix(46.0, 74.0, r2);
        homePos.assign(sDir.mul(dist));
        homeW.assign(dist);
        // Realistic power-law star magnitude distribution (few crisp hero stars, subtle faint field)
        const starMag = pow(r4, 3.6).mul(0.92).add(0.08);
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
    const dt = uSubDt;

    const isRing = kind.lessThan(1.5).or(kind.greaterThan(2.5).and(kind.lessThan(3.5)));
    const isCrust = kind.greaterThan(1.5).and(kind.lessThan(2.5)).or(kind.greaterThan(3.5).and(kind.lessThan(4.5)));

    // ---- RING SWARM (Tiers 0, 1, 3): Hero Core Spine + Cassini Gap + Curved 3D Peel Arcs ----
    If(isRing, () => {
      const p = curP.xyz.toVar();
      const energy = curP.w.toVar();
      const v = curV.xyz.toVar();

      const baseR = max(float(1.24), h.w);
      const rNorm = clamp(baseR.sub(RING_INNER_R).div(RING_OUTER_R - RING_INNER_R), 0.0, 1.0);
      const coreSpine = ringCoreSpineWeight(baseR, seedVal);
      // Core B-band spine stays tightly coherent in drop/stress (peelWeight ~ 0.14) while build
      // waves precess boldly (buildPeel ~ 0.28) and outer/excited particles peel freely (0.55..1.0).
      const peelWeight = mix(float(1.0), float(0.14), coreSpine);
      const buildPeel = mix(float(1.0), float(0.28), coreSpine);

      const omega = float(0.115).div(pow(baseR, 1.45));
      const speedMult = max(
        float(0.35),
        float(1.0)
          .add(uEnergy.mul(0.45))
          .add(uBuildFactor.mul(0.18))
          .add(uHitEnv.mul(0.32))
          .sub(uBreakdown.mul(0.28))
      );
      // Use monotonically integrated uOrbitPhase (never uTime * speedMult) so changing energy/build/hit never teleports orbits.
      const orbitDelta = uOrbitPhase.mul(omega);
      const baseTheta = atan(h.z, h.x);
      const theta0 = baseTheta.add(orbitDelta);

      // Breakdown gently opens the Cassini division gap wider for a poised, crystalline ring read.
      const isOuterA = smoothstep(1.76, 1.86, baseR);
      const isInnerCore = float(1.0).sub(isOuterA);
      const breakdownGapShift = isOuterA.mul(0.085).sub(isInnerCore.mul(0.032)).mul(uBreakdown);

      // Act 2 (build): 2-arm logarithmic spiral uncoiling + 3D braided weave (strongest on outer/peel streams).
      const spPhase = theta0.mul(2.0).sub(log(baseR).mul(8.6)).sub(uTime.mul(0.24));
      const spSin = sin(spPhase);
      const spCos = cos(spPhase);
      const armCrest = spCos.mul(0.5).add(0.5);

      const dThetaSpiral = spSin
        .negate()
        .mul(0.48)
        .mul(uBuildFactor)
        .mul(float(0.35).add(rNorm.mul(0.65)))
        .mul(mix(float(0.54), float(1.0), buildPeel));

      const dRSpiral = spCos
        .mul(0.30)
        .add(float(0.12).add(armCrest.mul(0.38)).mul(smoothstep(0.14, 1.0, rNorm)))
        .mul(uBuildFactor)
        .mul(buildPeel);

      const ribbonParity = sin(baseR.mul(16.0));
      const wakeRipple = spSin
        .mul(0.165)
        .mul(ribbonParity)
        .add(armCrest.mul(0.11).mul(sin(theta0.mul(2.0).add(0.9).sub(uTime.mul(0.20)))))
        .mul(uBuildFactor)
        .mul(float(0.30).add(rNorm.mul(0.70)))
        .mul(buildPeel);

      // /vj/beat traveling radial resonance wave + gentle continuous standing beat ripple.
      const beatDist = rNorm.sub(uBeatWave);
      const beatTravel = exp(beatDist.mul(beatDist).mul(-26.0)).mul(uBeatEnergy);
      const beatStand = sin(rNorm.mul(18.0).sub(uTime.mul(4.5))).mul(0.5).add(0.5).mul(uBeat).mul(0.45);
      const beatRing = beatTravel.add(beatStand);

      // Act 3 (drop & stress): Organic curved 3D Keplerian arcs & spiral ribbons.
      // ZERO flat horizontal slab wall (removed yRaw / (1 + 1.25 * |yRaw|) completely!).
      const rupWave = sin(theta0.mul(2.0).sub(log(baseR).mul(5.8)).sub(uTime.mul(0.78)));
      const rupWave2 = cos(theta0.mul(3.0).add(baseR.mul(2.4)).sub(uTime.mul(0.52)));
      const tailFactor = pow(seedVal, 2.05);

      // Preserve the Cassini gap visually by pushing inner spine barely and outer peel arcs cleanly outward.
      // Smoothly saturate dispersion above drop (uRupture ~ 0.85..1.35) so stress stays compact with dark headroom.
      const rup01 = clamp(uRupture, 0.0, 1.0);
      const rupDisp = uRupture
        .mul(mix(float(1.0), float(1.07), smoothstep(0.30, 0.85, uRupture)))
        .div(max(float(1.0), uRupture.mul(1.08).add(0.05)));
      const dRRupture = rupWave
        .mul(0.18)
        .add(tailFactor.mul(0.37).mul(isOuterA.mul(0.75).add(0.25)))
        .add(uBassBreath.mul(0.055).mul(rNorm))
        .mul(rupDisp)
        .mul(peelWeight);

      const rRaw = max(
        float(1.22),
        baseR.add(breakdownGapShift).add(dRSpiral).add(dRRupture).add(beatRing.mul(0.055))
      );

      // Per-particle individual radial feather (unchanged in calm/build where rup01 ~ 0;
      // contracts cleanly in drop/stress so outer peel arcs keep generous dark headroom).
      const outerKneeLo = mix(float(2.06), float(2.00), rup01);
      const outerKneeHi = mix(float(2.58), float(2.42), rup01);
      const outerKnee = mix(outerKneeLo, outerKneeHi, pow(seedVal, 1.35));
      const outerExcess = max(float(0.0), rRaw.sub(outerKnee));
      const excessScale = mix(float(0.42), float(0.29), rup01);
      const rEff = min(rRaw, outerKnee).add(outerExcess.div(outerExcess.mul(1.8).add(1.0)).mul(excessScale));

      // Curved 3D vertical peel arcs: harmonic inclination + heavy-tailed per-particle feather,
      // strongest across mid-ring (r = 1.35..2.0) and tapering smoothly toward the compact outer rim.
      const azArc = rupWave.mul(0.68).add(rupWave2.mul(0.32));
      const radialBell = smoothstep(0.0, 0.14, rNorm).mul(mix(float(1.0), float(0.24), smoothstep(1.98, 2.38, rEff)));
      const vertFeather = mix(float(0.26), float(0.80), pow(seedVal, 1.34));
      const dYRupture = azArc
        .mul(vertFeather)
        .mul(rupDisp)
        .mul(radialBell)
        .mul(peelWeight);

      // Gentle coherent tilt undulation for core spine particles so they stay razor-legible through drop/stress.
      const spineUndulate = sin(theta0.mul(2.0).sub(uTime.mul(0.40))).mul(0.036).mul(uRupture).mul(coreSpine);

      const thetaEff = theta0.add(dThetaSpiral);
      const yEff = h.y
        .add(wakeRipple)
        .add(dYRupture)
        .add(spineUndulate)
        .add(beatRing.mul(0.042).mul(sin(theta0.mul(3.0))));

      // Dynamic ring-plane precession driven smoothly by uBuildFactor, uRupture & uBreakdown:
      // calm = (-0.06, -0.16), build = (+0.11, +0.32), drop/stress = (+0.13, +0.42) — strong vertical & tilt
      // structural transformation while keeping all four 5% screen borders dark even in peak stress!
      const dynTiltZ = float(RING_TILT_Z)
        .sub(uBreakdown.mul(0.06))
        .add(uBuildFactor.mul(0.48))
        .add(rup01.mul(0.10));
      const dynTiltX = float(RING_TILT_X)
        .add(uBuildFactor.mul(0.17))
        .add(rup01.mul(0.02));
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
      const targetVel = dynTilt(localTan).mul(omega.mul(max(float(0.35), speedMult)).mul(rEff));

      // Shock fronts launch curved orbital fountains — core spine resists breakup while outer/peel arcs soar!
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
          const rBand = exp(dr.mul(dr).mul(-13.0));
          const azAlign = dot(rDirWorld, sDir.xyz).mul(0.45).add(0.60);
          const sForce = sAmp.div(sAmp.mul(0.80).add(1.0));
          const blast = rBand.mul(sForce).mul(max(float(0.15), azAlign));

          const fragScale = mix(float(0.35), float(1.28), pow(seedVal, 1.82)).mul(peelWeight);
          const arcDir = sin(thetaEff.mul(2.0).add(baseR.mul(3.2))).add(0.20);
          const radKick = rDirWorld.mul(blast.mul(9.4).mul(fragScale));
          const vertKick = ringUpWorld.mul(blast.mul(13.6).mul(arcDir).mul(fragScale).mul(radialBell.mul(0.65).add(0.35)));
          const tanKick = tanWorld.mul(blast.mul(8.8).mul(fragScale));

          shockAcc.addAssign(radKick.add(vertKick).add(tanKick));
          // Core spine still catches the luminous shock heat wave as it sweeps across the ring!
          shockHeat.addAssign(blast.mul(mix(float(1.15), float(1.40), coreSpine)));
        });
      }

      // Unconditionally stable symplectic integration with exact exponential damping over uSubSteps.
      const kDamp = float(4.6);
      const dampFactor = exp(kDamp.negate().mul(dt));

      Loop(uSubSteps, () => {
        const dispVec = p.sub(targetWorld);
        const dispLen = length(dispVec);
        const curlScale = float(0.45).add(uEnergy.mul(0.85)).mul(mix(float(0.45), float(1.0), clamp(uRupture, 0.0, 1.0)));
        const flightCurl = curlField(p.mul(0.95), uTime.mul(0.42))
          .mul(min(dispLen, float(0.55)).mul(1.45).mul(curlScale).mul(peelWeight));
        // Core spine has firmer spring so it stays crisp and legible through peak stress.
        const kSpring = mix(float(9.5), float(18.0), coreSpine).add(min(dispLen, float(1.2)).mul(7.0));
        const springAcc = targetWorld.sub(p).mul(kSpring);

        v.assign(
          v.sub(targetVel).mul(dampFactor).add(targetVel).add(springAcc.add(shockAcc).add(flightCurl).mul(dt))
        );
        const vLen = length(v);
        const maxVel = mix(float(2.4), float(1.98), rup01);
        If(vLen.greaterThan(maxVel), () => {
          v.mulAssign(maxVel.div(vLen));
        });
        p.addAssign(v.mul(dt));

        // Inner planet exclusion + smooth wide per-particle outer feather (tightens in drop/stress, unchanged in calm/build).
        const pLen = length(p);
        const capLo = mix(float(2.06), float(2.00), rup01);
        const capHi = mix(float(2.48), float(2.38), rup01);
        const softCapR = mix(capLo, capHi, pow(seedVal, 1.42));
        const capSlack = mix(float(0.18), float(0.13), rup01);
        If(pLen.lessThan(1.12), () => {
          p.assign(p.div(max(pLen, float(1e-4))).mul(1.12));
        }).ElseIf(pLen.greaterThan(softCapR), () => {
          const excess = pLen.sub(softCapR);
          const softLen = softCapR.add(excess.div(excess.mul(3.0).add(1.0)).mul(capSlack));
          p.assign(p.div(pLen).mul(softLen));
        });
      });

      const finalDispLen = length(p.sub(targetWorld));
      const rawHeat = shockHeat
        .add(finalDispLen.mul(1.5))
        .add(uRupture.mul(0.22))
        .add(uHitEnv.mul(0.60))
        .add(uBeatEnergy.mul(0.42))
        .add(uBass.mul(0.12));
      const targetEnergy = rawHeat.div(rawHeat.mul(0.72).add(1.0)).mul(1.25);
      const nextEnergy = max(energy.mul(exp(dt.mul(float(uSubSteps)).mul(-2.4))), targetEnergy);

      const dispNorm = clamp(finalDispLen.mul(2.4).add(armCrest.mul(uBuildFactor).mul(0.42)), 0.0, 1.0);
      posBuf.element(idx).assign(vec4(p, nextEnergy));
      velBuf.element(idx).assign(vec4(v, dispNorm));
    })
      // ---- PLANET CRUST SHARDS & FISSURE EMBERS (Tiers 2 & 4) ----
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

        const lon = atan(homeDir.z, homeDir.x);
        const faultWarp = curlField(homeDir.mul(1.75), uTime.mul(0.15)).x.mul(0.85);
        const faultBand = sin(lon.mul(3.0).add(homeDir.y.mul(4.5)).add(faultWarp));
        const rup01 = clamp(uRupture, 0.0, 1.0);
        const rupDisp = uRupture
          .mul(mix(float(1.0), float(1.07), smoothstep(0.30, 0.85, uRupture)))
          .div(max(float(1.0), uRupture.mul(1.08).add(0.05)));
        const faultMask = smoothstep(0.36, 0.90, faultBand);
        const poleSoftCap = float(1.0).sub(smoothstep(0.50, 0.86, homeDir.y).mul(mix(float(0.75), float(0.42), rup01)));
        const nearCenter = smoothstep(0.34, 0.72, homeDir.z).mul(
          float(1.0).sub(smoothstep(0.28, 0.64, length(vec3(homeDir.x, homeDir.y.sub(0.22), float(0.0)))))
        );
        const faceKeepClear = float(1.0).sub(nearCenter.mul(mix(float(1.0), float(0.22), rup01))).mul(poleSoftCap);

        const streamMask = faultMask.mul(smoothstep(0.44, 0.80, seedVal)).mul(faceKeepClear);
        const buildLift = streamMask
          .mul(uBuildFactor)
          .mul(mix(0.12, 0.34, pow(seedVal, 1.6)))
          .mul(float(0.65).add(elev.mul(0.35)));
        const buildShear = zonalTan
          .mul(buildLift.mul(2.35))
          .add(curlField(homeDir.mul(1.35), uTime.mul(0.50)).mul(buildLift.mul(0.85)));

        const rupStream = faultMask.mul(pow(seedVal, 2.0)).mul(faceKeepClear);
        const rupLift = rupStream.mul(rupDisp).mul(0.48);
        const targetHome = rotHome.mul(float(1.0).add(buildLift).add(rupLift)).add(buildShear);
        const targetVel = zonalTan.mul(float(0.036).add(uEnergy.mul(0.028)));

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

            const radialKick = homeDir.mul(gust.mul(13.8));
            const curveKick = zonalTan.mul(gust.mul(16.5)).add(swirlAxis.mul(gust.mul(6.6)));
            shockAcc.addAssign(radialKick.add(curveKick));

            const crestCore = exp(diff.mul(diff).mul(-2.8));
            shockHeat.addAssign(
              band
                .mul(sForce)
                .mul(0.95)
                .add(crestCore.mul(sForce).mul(1.35))
                .mul(faultMask.mul(0.70).add(0.30))
                .mul(faceKeepClear)
            );
          });
        }

        const kDamp = float(4.0);
        const dampFactor = exp(kDamp.negate().mul(dt));

        Loop(uSubSteps, () => {
          const alt = max(float(0.0), length(p).sub(1.001));
          const deflectGain = mix(float(0.85), float(3.6), clamp(uRupture, 0.0, 1.0));
          const flightDeflect = zonalTan
            .mul(alt.mul(deflectGain))
            .add(curlField(p.mul(1.15), uTime.mul(0.35)).mul(alt.mul(mix(float(0.35), float(0.95), clamp(uRupture, 0.0, 1.0)))));

          const kSpring = float(8.8).add(pow(min(alt, float(0.8)), 1.4).mul(20.0));
          const springAcc = targetHome.sub(p).mul(kSpring);

          v.assign(
            v.sub(targetVel).mul(dampFactor).add(targetVel).add(springAcc.add(shockAcc).add(flightDeflect).mul(dt))
          );
          const vLen = length(v);
          const maxCrustVel = mix(float(2.4), float(1.98), rup01);
          If(vLen.greaterThan(maxCrustVel), () => {
            v.mulAssign(maxCrustVel.div(vLen));
          });
          p.addAssign(v.mul(dt));

          const pLen = length(p);
          const crustCapLo = mix(float(1.18), float(1.16), rup01);
          const crustCapHi = mix(float(1.56), float(1.46), rup01);
          const crustSoftCap = mix(crustCapLo, crustCapHi, pow(seedVal, 1.55));
          const crustSlack = mix(float(0.30), float(0.22), rup01);
          If(pLen.lessThan(1.001), () => {
            p.assign(p.div(max(pLen, float(1e-4))).mul(1.001));
          }).ElseIf(pLen.greaterThan(crustSoftCap), () => {
            const excess = pLen.sub(crustSoftCap);
            const softLen = crustSoftCap.add(excess.div(excess.mul(2.4).add(1.0)).mul(crustSlack));
            p.assign(p.div(pLen).mul(softLen));
          });
        });

        const finalAlt = max(float(0.0), length(p).sub(1.003));
        const rawHeat = shockHeat.add(finalAlt.mul(2.4)).add(uHitEnv.mul(0.18));
        const targetEnergy = rawHeat.div(rawHeat.mul(0.72).add(1.0)).mul(1.25);
        const nextEnergy = max(energy.mul(exp(dt.mul(float(uSubSteps)).mul(-2.5))), targetEnergy);

        posBuf.element(idx).assign(vec4(p, nextEnergy));
        velBuf.element(idx).assign(vec4(v, clamp(finalAlt.mul(4.0), 0.0, 1.0)));
      })
      // ---- TIER 5: Far-Plane Deep Dust Veil (slow serene parallax drift; or legacy city spin in diag) ----
      .ElseIf(kind.lessThan(5.5), () => {
        if (diagLegacyCities) {
          const cSpin = cos(uSpin);
          const sSpin = sin(uSpin);
          const rotHome = rotY(h.xyz, cSpin, sSpin);
          posBuf.element(idx).assign(vec4(rotHome, 0.0));
          velBuf.element(idx).assign(vec4(0.0, 0.0, 0.0, 0.0));
        } else {
          // Very slow distant orbital drift so far-plane dust has calm cinematic parallax with zero shimmer.
          const farSpin = uTime.mul(0.0045);
          const cF = cos(farSpin);
          const sF = sin(farSpin);
          const rotFar = rotY(h.xyz, cF, sF);
          posBuf.element(idx).assign(vec4(rotFar, 0.0));
          velBuf.element(idx).assign(vec4(0.0, 0.0, 0.0, 0.0));
        }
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
    const safeDt = Math.max(0, Math.min(0.1, dt));
    const subSteps = safeDt > 0 ? Math.max(1, Math.min(6, Math.ceil(safeDt / (1 / 60) - 1e-4))) : 1;
    uSubSteps.value = subSteps;
    uSubDt.value = safeDt / subSteps;
    uTime.value = shaped.t;
    uSpin.value = shaped.spin;
    uOrbitPhase.value = shaped.orbitPhase;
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
    uBreakdown.value = shaped.breakdown;
    uRupture.value = shaped.rupture;

    for (let i = 0; i < MAX_SHOCKS; i++) {
      const s = shaped.shocks[i];
      uShockDir[i].value.set(s.dirX, s.dirY, s.dirZ, s.active ? s.strength : 0);
      uShockParam[i].value.set(s.frontAngle, s.width, s.active ? s.fade : 0, s.ringRadius);
    }
  }

  function dispose() {
    posBuf.value.dispose?.();
    velBuf.value.dispose?.();
    homeBuf.value.dispose?.();
    metaBuf.value.dispose?.();
  }

  return {
    posBuf,
    velBuf,
    homeBuf,
    metaBuf,
    initCompute,
    updateCompute,
    syncUniforms,
    dispose,
    diagLegacyCities,
  };
}
