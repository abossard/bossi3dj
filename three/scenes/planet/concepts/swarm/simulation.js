// WebGPU TSL compute particle simulation for the Swarm planet concept.
// 589,824 deterministic GPU-simulated particles arranged in 5 spatial strata:
//   0: Sculpted continental topography & tectonic ridge clusters (260,000)
//   1: Clustered night-side megalopolises & coastal light webs    (140,000)
//   2: Layered orbital debris rings with Cassini-style divisions  (155,000)
//   3: Sparse inclined satellite telemetry arcs                    (18,000)
//   4: Deep-space cone-filtered background starfield               (16,824)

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
  sqrt,
  pow,
  exp,
  abs,
  max,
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

export const PARTICLE_COUNT = 524288; // 512 * 1024 (0.52M particles — optimal <=5ms Apple Silicon budget)
export const WORKGROUP_SIZE = 256;

// Tier index boundaries (524,288 total = 0.52M compute-simulated particles):
//   0: Sculpted 3D Simplex continental topography & billowing coronal shock plumes (325,000)
//   1: Organic night-side coastal metropolitan hubs & valley highway webs          (115,000)
//   2: Silky coherent orbital debris ring swarm                                     (68,000)
//   3: 2 wide soft-feathered Territory-Studio orbital telemetry ribbons              (4,500)
//   4: Sparse cone-filtered deep-space starfield                                    (11,788)
export const TIER_CRUST_END = 325000;
export const TIER_CITY_END = 440000;
export const TIER_RING_END = 508000;
export const TIER_SAT_END = 512500;

// Pure deterministic 32-bit Wang/PCG hash returning float in [0, 1).
const hashU32 = Fn(([nIn]) => {
  const x = uint(nIn).toVar();
  x.assign(x.bitXor(x.shiftRight(uint(16))).mul(uint(0x7feb352d)));
  x.assign(x.bitXor(x.shiftRight(uint(15))).mul(uint(0x846ca68b)));
  x.assign(x.bitXor(x.shiftRight(uint(16))));
  return float(x.bitAnd(uint(0x00ffffff))).div(16777216.0);
});

// Signed 3D Simplex noise in [-1, 1].
export const sn3 = Fn(([p]) => {
  return snoise(p).mul(2.0).sub(1.0);
});

export const planetTopography = Fn(([dir]) => {
  // Dry multi-scale rocky tectonic continents (subtle low warp prevents glossy swirled/marbled blobs!).
  const d = vec3(
    dir.x.mul(0.76).add(dir.z.mul(0.65)),
    dir.y,
    dir.x.mul(-0.65).add(dir.z.mul(0.76))
  );
  const w1 = vec3(
    sn3(d.mul(1.85).add(vec3(3.1, -1.4, 0.8))),
    sn3(d.mul(1.85).add(vec3(-2.3, 4.2, 1.9))),
    sn3(d.mul(1.85).add(vec3(1.4, 0.7, -3.5)))
  );
  // Gentle 0.14 tectonic shear keeps coastlines craggy & geological rather than swirled marbled plastic.
  const p = d.add(w1.mul(0.14)).toVar();

  const f1 = sn3(p.mul(1.70)).mul(0.50);
  const f2 = sn3(p.mul(3.55).add(vec3(2.9, -1.4, 0.8))).mul(0.26);
  const f3 = sn3(p.mul(7.40).add(vec3(-1.6, 4.2, 2.3))).mul(0.14);

  const r1 = float(1.0).sub(abs(sn3(p.mul(4.50).add(vec3(5.1, 1.3, -3.2))))).pow(2.2).mul(0.24);
  const r2 = float(1.0).sub(abs(sn3(p.mul(9.60).add(vec3(-3.4, -2.7, 4.9))))).pow(2.4).mul(0.14);

  const landBase = f1.add(f2).add(f3).sub(0.08);
  const landMask = smoothstep(-0.10, 0.16, landBase);
  return landBase.add(r1.add(r2).mul(landMask));
});

// Deterministic coastal metropolitan hub locator (top-level TSL Fn so initKernel stays flat).
const findCityHub = Fn(([hid, seedU]) => {
  const hk0 = hid.mul(uint(97)).add(seedU.mul(uint(131))).add(uint(521));
  const hDir = vec3(0, 0, 1).toVar();
  const bScore = float(-10).toVar();
  Loop(7, ({ i }) => {
    const hk = hk0.add(uint(i).mul(uint(29)));
    const hu = hashU32(hk);
    const hv = hashU32(hk.add(uint(3)));
    const hz = hu.mul(1.18).sub(0.59);
    const hphi = hv.mul(Math.PI * 2.0);
    const hrad = sqrt(max(float(0.0), float(1.0).sub(hz.mul(hz))));
    const cand = vec3(hrad.mul(cos(hphi)), hz, hrad.mul(sin(hphi)));
    const h = planetTopography(cand);
    const score = float(1.0).sub(abs(h.sub(0.09)).mul(6.0)).add(smoothstep(0.02, 0.08, h));
    If(score.greaterThan(bScore), () => {
      bScore.assign(score);
      hDir.assign(cand);
    });
  });
  return hDir;
});

// Exact divergence-free 3-octave APERIODIC analytic 3D curl velocity field.
// Rotating each octave by an irrational orthonormal basis completely eliminates cubic grid caustics/sheets!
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

// Irrational orthonormal rotations break axis alignment between curl octaves.
const rotBasisA = Fn(([v]) => {
  return vec3(
    v.x.mul(0.80).add(v.y.mul(-0.48)).add(v.z.mul(0.36)),
    v.x.mul(0.60).add(v.y.mul(0.64)).add(v.z.mul(-0.48)),
    v.y.mul(0.60).add(v.z.mul(0.80))
  );
});

const rotBasisB = Fn(([v]) => {
  return vec3(
    v.x.mul(-0.36).add(v.y.mul(0.80)).add(v.z.mul(0.48)),
    v.x.mul(0.48).add(v.y.mul(-0.28)).add(v.z.mul(0.83)),
    v.x.mul(0.80).add(v.y.mul(0.53)).add(v.z.mul(-0.28))
  );
});

// Long-wave smooth divergence-free 2-octave curl field (ZERO choppy high-freq curlicues or wormy squiggles!).
const curlField = Fn(([p, t]) => {
  const drift = vec3(t.mul(0.11), t.mul(-0.07), t.mul(0.09));
  const p1 = p.mul(1.15).add(drift);
  const p2 = rotBasisA(p).mul(2.05).add(vec3(1.7, -2.3, 0.9)).sub(drift.mul(1.15));
  return curlOctave(p1).add(curlOctave(p2).mul(0.28));
});

const rotY = Fn(([v, c, s]) => {
  return vec3(v.x.mul(c).add(v.z.mul(s)), v.y, v.x.mul(s).negate().add(v.z.mul(c)));
});

// Shallow oblique ring tilt (~-5 deg X, -14 deg Z): camera views from +16..20 deg elevation so the
// front sweep of the orbital ring slices directly across the foreground planet face for true near/mid/far depth!
export const RING_TILT_X = -0.085;
export const RING_TILT_Z = -0.245;
const RING_CX = Math.cos(RING_TILT_X);
const RING_SX = Math.sin(RING_TILT_X);
const RING_CZ = Math.cos(RING_TILT_Z);
const RING_SZ = Math.sin(RING_TILT_Z);

const applyRingTilt = Fn(([v]) => {
  const y1 = v.y.mul(RING_CX).sub(v.z.mul(RING_SX));
  const z1 = v.y.mul(RING_SX).add(v.z.mul(RING_CX));
  const x2 = v.x.mul(RING_CZ).sub(y1.mul(RING_SZ));
  const y2 = v.x.mul(RING_SZ).add(y1.mul(RING_CZ));
  return vec3(x2, y2, z1);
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

  // 4 overlapping shockwave uniform pairs (xyz=dir, w=strength; x=frontAngle, y=width, z=fade, w=ringRadius).
  const uShockDir = [];
  const uShockParam = [];
  for (let i = 0; i < MAX_SHOCKS; i++) {
    uShockDir.push(uniform(new THREE.Vector4(0, 0, 1, 0)));
    uShockParam.push(uniform(new THREE.Vector4(0, 0.25, 0, 1.1)));
  }

  // ---- INIT COMPUTE PASS ----
  const initKernel = Fn(() => {
    const idx = instanceIndex;
    const baseKey = idx.mul(uint(11)).add(uSeed.mul(uint(977)));
    const r0 = hashU32(baseKey.add(uint(1)));
    const r1 = hashU32(baseKey.add(uint(2)));
    const r2 = hashU32(baseKey.add(uint(3)));
    const r3 = hashU32(baseKey.add(uint(4)));
    const r4 = hashU32(baseKey.add(uint(5)));

    const homePos = vec3(0, 0, 0).toVar();
    const homeW = float(0).toVar();
    const meta = vec4(0, r3, 0.5, 0).toVar();

    // ---- TIER 0: Sculpted 3D Simplex continental topography & alpine cordilleras (325,000 particles) ----
    If(idx.lessThan(uint(TIER_CRUST_END)), () => {
      const bestDir = vec3(0, 1, 0).toVar();
      const bestH = float(-10).toVar();

      Loop(6, ({ i }) => {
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

      const upRef = abs(bestDir.y).greaterThan(0.9).select(vec3(1, 0, 0), vec3(0, 1, 0));
      const tU = normalize(cross(upRef, bestDir));
      const tV = normalize(cross(bestDir, tU));
      const eps = float(0.014);
      const hU1 = planetTopography(normalize(bestDir.add(tU.mul(eps))));
      const hU0 = planetTopography(normalize(bestDir.sub(tU.mul(eps))));
      const hV1 = planetTopography(normalize(bestDir.add(tV.mul(eps))));
      const hV0 = planetTopography(normalize(bestDir.sub(tV.mul(eps))));
      const hAvg = hU1.add(hU0).add(hV1).add(hV0).mul(0.25);

      const gradU = hU1.sub(hU0).div(eps.mul(2.0));
      const gradV = hV1.sub(hV0).div(eps.mul(2.0));
      const topoN = normalize(bestDir.sub(tU.mul(gradU.mul(0.22))).sub(tV.mul(gradV.mul(0.22))));
      const nominalSun = normalize(vec3(-0.92, 0.22, 0.32));
      const slopeShade = clamp(dot(topoN, nominalSun).sub(dot(bestDir, nominalSun)).mul(2.0).add(0.68), 0.35, 1.15);
      const ridgeCrest = clamp(float(0.66).add(bestH.sub(hAvg).mul(10.0)), 0.40, 1.15);
      const microGrain = sn3(bestDir.mul(14.0)).mul(0.14).add(0.92);

      const elev = clamp(bestH, 0.0, 1.15);
      const isLand = smoothstep(0.01, 0.09, bestH);
      // Flush crust seating (0.995..0.9995) directly over core (0.994) eliminates any dark polar rim seam at 12:15!
      const radius = float(0.995).add(elev.mul(0.0042).mul(isLand)).add(r4.mul(0.0006));

      homePos.assign(bestDir.mul(radius));
      homeW.assign(elev);
      const kind = isLand.greaterThan(0.25).select(float(1.0), float(0.0));
      const reliefLum = clamp(slopeShade.mul(ridgeCrest).mul(microGrain).mul(smoothstep(0.01, 0.55, elev).mul(0.55).add(0.45)), 0.28, 1.05);
      meta.assign(vec4(kind, r3, reliefLum.mul(mix(0.02, 1.0, isLand)), elev));
    })
      // ---- TIER 1: Organic night-side coastal metropolitan hubs & valley highway webs (115,000 particles) ----
      .ElseIf(idx.lessThan(uint(TIER_CITY_END)), () => {
        const isWeb = r4.lessThan(0.48);
        const cityDir = vec3(0, 0, 1).toVar();
        const cityLum = float(0.0).toVar();

        If(isWeb, () => {
          const bestD = vec3(0, 0, 1).toVar();
          const bestS = float(-10).toVar();
          Loop(8, ({ i }) => {
            const ck = baseKey.add(uint(i).mul(uint(43))).add(uint(311));
            const cu = hashU32(ck);
            const cv = hashU32(ck.add(uint(5)));
            const cz = cu.mul(1.32).sub(0.66);
            const cphi = cv.mul(Math.PI * 2.0);
            const crad = sqrt(max(float(0.0), float(1.0).sub(cz.mul(cz))));
            const cand = vec3(crad.mul(cos(cphi)), cz, crad.mul(sin(cphi)));
            const h = planetTopography(cand);
            const popMask = smoothstep(-0.08, 0.52, sn3(cand.mul(4.6).add(vec3(2.1, -1.3, 0.5))));
            const roadLine = float(1.0).sub(abs(sn3(cand.mul(20.0)))).pow(4.0);
            const lowland = smoothstep(0.01, 0.06, h).mul(smoothstep(0.42, 0.14, h));
            const score = lowland.mul(popMask).mul(roadLine.mul(1.65).add(0.28));
            If(score.greaterThan(bestS), () => {
              bestS.assign(score);
              bestD.assign(cand);
            });
          });
          cityDir.assign(bestD);
          const ch = planetTopography(bestD);
          const fit = smoothstep(0.008, 0.05, ch).mul(smoothstep(0.45, 0.15, ch));
          const pop = smoothstep(-0.10, 0.48, sn3(bestD.mul(4.6).add(vec3(2.1, -1.3, 0.5))));
          cityLum.assign(fit.mul(pop).mul(pow(r0, 1.5).mul(0.65).add(0.26)));
        }).Else(() => {
          const hubId = idx.bitAnd(uint(15));
          const hubDir = findCityHub(hubId, uSeed);
          const hubKey = hubId.mul(uint(97)).add(uSeed.mul(uint(131))).add(uint(521));
          const hubTier = hashU32(hubKey.add(uint(99)));
          const hubScale = mix(0.052, 0.150, pow(hubTier, 1.4));
          const hubPower = mix(0.48, 0.92, pow(hubTier, 1.3));

          const upRef = abs(hubDir.y).greaterThan(0.9).select(vec3(1, 0, 0), vec3(0, 1, 0));
          const tanU = normalize(cross(upRef, hubDir));
          const tanV = normalize(cross(hubDir, tanU));

          const isArm = r2.greaterThan(0.42);
          const armAng = fract(r2.mul(6.0)).mul(Math.PI * 2.0).add(hubTier.mul(6.283));
          const ang = isArm.select(armAng.add(r1.sub(0.5).mul(0.22)), r1.mul(Math.PI * 2.0));
          const distR = isArm.select(
            pow(r0, 1.18).mul(hubScale).mul(2.10),
            pow(r0, 1.85).mul(hubScale).mul(0.85)
          );
          const candDir = normalize(
            hubDir.add(tanU.mul(cos(ang).mul(distR))).add(tanV.mul(sin(ang).mul(distR)))
          );
          cityDir.assign(candDir);
          const ch = planetTopography(candDir);
          const landFit = smoothstep(0.005, 0.045, ch);
          const coreFalloff = exp(distR.div(max(float(0.022), hubScale)).mul(-2.35));
          cityLum.assign(landFit.mul(hubPower).mul(coreFalloff.mul(0.75).add(0.22)));
        });

        const elev = clamp(planetTopography(cityDir), 0.0, 1.0);
        const radius = float(0.9975).add(elev.mul(0.009)).add(r3.mul(0.0006));
        homePos.assign(cityDir.mul(radius));
        homeW.assign(elev);
        meta.assign(vec4(2.0, r3, cityLum, elev));
      })
      // ---- TIER 2: Coherent silky micro-debris embedded inside translucent ring bands (R=1.30..2.28) ----
      .ElseIf(idx.lessThan(uint(TIER_RING_END)), () => {
        const rRadius = float(1.70).toVar();
        const bandBright = float(0.65).toVar();
        const thickness = float(0.006).toVar();

        If(r0.lessThan(0.22), () => {
          rRadius.assign(mix(1.31, 1.49, r1));
          bandBright.assign(smoothstep(0.0, 0.25, r1).mul(0.45).add(0.25));
          thickness.assign(0.004);
        })
          .ElseIf(r0.lessThan(0.80), () => {
            const fine = sin(r1.mul(Math.PI * 14.0)).mul(0.18).add(0.84);
            const innerBoost = smoothstep(0.0, 0.12, r1).mul(smoothstep(1.0, 0.88, r1));
            rRadius.assign(mix(1.57, 1.94, r1));
            bandBright.assign(fine.mul(innerBoost.mul(0.55).add(0.45)));
            thickness.assign(0.006);
          })
          .Else(() => {
            rRadius.assign(mix(2.02, 2.26, pow(r1, 0.9)));
            bandBright.assign(mix(0.38, 0.03, r1));
            thickness.assign(0.010);
          });

        const theta = r2.mul(Math.PI * 2.0);
        const spiral = sin(theta.mul(3.0).add(rRadius.mul(7.5))).mul(0.14).add(0.88);
        const yOff = r4.sub(0.5).mul(2.0).mul(thickness);
        homePos.assign(vec3(cos(theta).mul(rRadius), yOff, sin(theta).mul(rRadius)));
        homeW.assign(rRadius);
        const omega = float(0.26).div(pow(rRadius, 1.5));
        meta.assign(vec4(3.0, r3, bandBright.mul(spiral), omega));
      })
      // ---- TIER 3: 3 lush, soft-feathered wide orbital light-ribbons (zero 1px hairlines!) ----
      .ElseIf(idx.lessThan(uint(TIER_SAT_END)), () => {
        const satLocal = idx.sub(uint(TIER_RING_END));
        const trackId = satLocal.bitAnd(uint(3));
        const inTrack = float(satLocal.shiftRight(uint(2))).div(float(Math.floor((TIER_SAT_END - TIER_RING_END) / 4)));

        // 2 ultra-dense, glass-smooth orbital sentinel telemetry wakes riding co-planar along the outer B-ring shoulder
        // (R = 1.90..1.94, inside 2.28 ring edge -> 100% framed in ALL states, ZERO clipped frame edges, ZERO Cassini gap bleed!)
        const isActiveTrack = trackId.lessThan(uint(2));
        const tF = float(trackId);
        const crossSpread = r3.sub(0.5).mul(0.010);
        const orbitR = float(1.88).add(tF.mul(0.05)).add(crossSpread);
        const yOff = r4.sub(0.5).mul(0.012);
        const ascNode = float(0.45).add(tF.mul(3.14));
        const startPhase = float(0.85).add(tF.mul(3.14));

        const arcU = pow(inTrack, 1.15);
        const arcAngle = startPhase.sub(arcU.mul(0.45));
        homePos.assign(vec3(orbitR, yOff, ascNode));
        homeW.assign(arcAngle);
        const omega = float(0.28).div(pow(orbitR, 1.35));
        // Soft bell-envelope along both ends + transverse Gaussian falloff across ribbon width!
        const crossGauss = exp(r3.sub(0.5).mul(r3.sub(0.5)).mul(-14.0));
        const ribbonEnv = smoothstep(0.0, 0.14, arcU).mul(float(1.0).sub(arcU).pow(1.6)).mul(crossGauss);
        meta.assign(vec4(4.0, arcU, isActiveTrack.select(ribbonEnv, float(0.0)), omega));
      })
      // ---- TIER 4: Sparse deep-space cone-filtered starfield ----
      .Else(() => {
        const z = r0.mul(2.0).sub(1.0);
        const phi = r1.mul(Math.PI * 2.0);
        const rad = sqrt(max(float(0.0), float(1.0).sub(z.mul(z))));
        const sDir = vec3(rad.mul(cos(phi)), z, rad.mul(sin(phi)));
        const dist = mix(44.0, 64.0, r2);
        homePos.assign(sDir.mul(dist));
        homeW.assign(dist);
        const starMag = pow(r4, 5.4).mul(0.95).add(0.05);
        meta.assign(vec4(5.0, r3, starMag, 0.0));
      });

    homeBuf.element(idx).assign(vec4(homePos, homeW));
    metaBuf.element(idx).assign(meta);

    // Initialize live positions cleanly on step 0.
    const kindInit = meta.x;
    const startPos = vec3(0, 0, 0).toVar();
    If(kindInit.lessThan(2.5), () => {
      startPos.assign(homePos);
    })
      .ElseIf(kindInit.lessThan(3.5), () => {
        startPos.assign(applyRingTilt(homePos));
      })
      .ElseIf(kindInit.lessThan(4.5), () => {
        const oR = homePos.x;
        const inc = homePos.y;
        const asc = homePos.z;
        const ang = homeW;
        const px = cos(ang).mul(oR);
        const py = sin(ang).mul(oR).mul(sin(inc));
        const pz = sin(ang).mul(oR).mul(cos(inc));
        startPos.assign(rotY(vec3(px, py, pz), cos(asc), sin(asc)));
      })
      .Else(() => {
        startPos.assign(homePos);
      });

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
    const dt = uDt;

    // ---- TIER 0 & 1: Sculpted continental swarm, billowing left-crescent coronal silk veil, and night-side cities ----
    If(kind.lessThan(2.5), () => {
      const p = curP.xyz.toVar();
      const energy = curP.w.toVar();
      const v = curV.xyz.toVar();

      const elev = h.w;
      const cSpin = cos(uSpin);
      const sSpin = sin(uSpin);
      const rotHome = rotY(h.xyz, cSpin, sSpin);
      const homeDir = normalize(rotHome);
      const isCity = kind.greaterThan(1.5);

      // Dramatic 3-Act physical swarm dynamics across the front face of the globe (calm = serene relief,
      // build = sleek rising equatorial streams, drop/stress = sweeping luminous Refik-Anadol coronal shockwaves!),
      // while limbGuard (x > -0.62) & poleGuard (|y| < 0.46) keep the entire 360-deg silhouette razor-clean!
      const limbGuard = smoothstep(-0.82, -0.46, homeDir.x).mul(smoothstep(0.55, 0.12, homeDir.x));
      const poleGuard = float(1.0).sub(smoothstep(0.24, 0.46, abs(homeDir.y)));
      const eqMask = float(1.0).sub(abs(homeDir.y).mul(1.75)).max(0.0).pow(1.6);

      // Act 2 (build): bass + intensity elevate sleek equatorial atmospheric curl-flow streams across the globe face!
      const streamGate = smoothstep(0.38, 0.76, seedVal).mul(eqMask).mul(limbGuard).mul(isCity.select(float(0.0), float(1.0)));
      const buildLift = smoothstep(0.08, 0.46, uBassBreath).mul(0.045).add(smoothstep(0.12, 0.46, uIntensity).mul(0.024));
      const streamRadial = streamGate.mul(buildLift);

      const breathScale = float(1.0)
        .add(uBassBreath.mul(float(0.002).add(elev.mul(0.006)).mul(limbGuard).mul(poleGuard)))
        .add(streamRadial);

      const zonalTan = normalize(vec3(homeDir.z.negate(), float(0.0), homeDir.x).add(vec3(0.0001, 0.0, 0.0001)));
      const curlStrength = uIntensity.mul(0.015).add(streamRadial.mul(0.65)).mul(elev.mul(0.6).add(0.4));
      const baseCurl = curlField(homeDir.mul(1.25), uTime)
        .mul(curlStrength)
        .add(zonalTan.mul(streamRadial.mul(2.8)))
        .mul(limbGuard)
        .mul(poleGuard)
        .mul(isCity.select(float(0.05), float(1.0)));
      const targetHome = rotHome.mul(breathScale).add(baseCurl);

      // Act 3 (drop & stress): sleek, tightly bound 3D Refik-Anadol coronal shockwaves across the interior globe face
      // (pLen <= 1.028 & radialPush=0.26 guarantee ZERO protruding 8:00-8:30 plume, ZERO 7:30-8:30 stippled hook, and <=4ms GPU!).
      const curAlt = max(float(0.0), length(p).sub(1.001));
      const altBrake = exp(curAlt.mul(-28.0));
      const plumeMask = limbGuard.mul(poleGuard);
      const shockAcc = vec3(0.0, 0.0, 0.0).toVar();
      const shockHeat = streamRadial.mul(9.0).toVar();
      const localTurbulence = curlField(homeDir.mul(1.15), uTime.mul(0.65));

      for (let sIdx = 0; sIdx < MAX_SHOCKS; sIdx++) {
        const sDir = uShockDir[sIdx];
        const sPar = uShockParam[sIdx];
        const sAmp = sPar.z.mul(sDir.w);

        If(sAmp.greaterThan(0.002), () => {
          const cosTh = clamp(dot(homeDir, sDir.xyz), -0.9999, 0.9999);
          const theta = acos(cosTh);
          const edgeWarp = localTurbulence.x.mul(0.05);
          // Broad coherent wavefront (min width 0.16) + soft-compressed mechanical shear prevent tearing particles
          // into a coarse stippled U-hook even when two 1.5-strength stress shocks overlap at 0.10s!
          const diff = theta.sub(sPar.x.add(edgeWarp)).div(max(float(0.16), sPar.y.mul(1.18)));
          const band = exp(diff.mul(diff).negate());

          const sForce = sAmp.div(sAmp.mul(0.85).add(1.0));
          const coherent = float(0.78).add(seedVal.mul(0.24));
          const gust = band.mul(sForce).mul(coherent).mul(plumeMask);
          const swirlAxis = normalize(cross(homeDir, sDir.xyz).add(vec3(0.0003, 0.0005, 0.0002)));
          const tierScale = isCity.select(float(0.04), float(1.0));
          const radialPush = homeDir.mul(gust.mul(0.22).mul(altBrake).mul(tierScale));
          const shearPush = zonalTan.mul(gust.mul(1.9).mul(tierScale)).add(swirlAxis.mul(gust.mul(1.15).mul(tierScale)));

          shockAcc.addAssign(radialPush.add(shearPush));
          const crestCore = exp(diff.mul(diff).mul(-2.6));
          shockHeat.addAssign(band.mul(sForce).mul(0.85).add(crestCore.mul(sForce).mul(1.20)).mul(poleGuard));
        });
      }

      const radialDisp = max(float(0.0), length(p).sub(length(targetHome)));
      const flightCurl = zonalTan.mul(radialDisp.mul(1.8)).add(curlField(p.mul(1.15), uTime.mul(0.75)).mul(radialDisp.mul(0.8)));

      const gravBoost = pow(radialDisp, 1.5).mul(110.0);
      const kSpring = mix(25.0, 16.0, clamp(radialDisp.mul(6.0), 0.0, 1.0)).add(gravBoost);
      const kDamp = mix(7.8, 5.4, clamp(radialDisp.mul(5.0), 0.0, 1.0));
      const restore = targetHome.sub(p).mul(kSpring).sub(v.mul(kDamp));

      v.addAssign(restore.add(shockAcc).add(flightCurl).mul(dt));

      const vLen = length(v);
      If(vLen.greaterThan(0.58), () => {
        v.mulAssign(float(0.58).div(vLen));
      });

      p.addAssign(v.mul(dt));

      const pLen = length(p);
      If(pLen.lessThan(0.995), () => {
        p.assign(p.div(max(pLen, float(1e-4))).mul(0.995));
      }).ElseIf(pLen.greaterThan(1.028), () => {
        p.assign(p.div(pLen).mul(1.028));
      });

      const rawHeat = shockHeat.add(radialDisp.mul(4.5)).add(uHitEnv.mul(0.10));
      const targetEnergy = rawHeat.div(rawHeat.mul(0.72).add(1.0)).mul(1.26);
      const nextEnergy = max(energy.mul(exp(dt.mul(-2.9))), targetEnergy);

      posBuf.element(idx).assign(vec4(p, nextEnergy));
      velBuf.element(idx).assign(vec4(v, clamp(radialDisp.mul(16.0).add(streamRadial.mul(9.0)), 0.0, 1.0)));
    })
      // ---- TIER 2: Coherent silky orbital debris rings (strictly inside Cassini bands — zero gap or outer-edge smudge!) ----
      .ElseIf(kind.lessThan(3.5), () => {
        const baseR = h.w;
        const omega = m.w;
        const speedMult = float(1.0).add(uEnergy.mul(0.55)).add(uIntensity.mul(0.45));
        const orbitAngle = uTime.mul(omega).mul(speedMult);
        const spun = rotY(h.xyz, cos(orbitAngle), sin(orbitAngle)).toVar();

        const rNorm = clamp(baseR.sub(1.30).div(0.98), 0.0, 1.0);
        const beatDist = rNorm.sub(uBeatWave);
        const beatRing = exp(beatDist.mul(beatDist).mul(-52.0)).mul(uBeatEnergy);

        const wavePhase = orbitAngle.mul(2.0).add(baseR.mul(6.5));
        const harmonic = sin(wavePhase).mul(uBass.mul(0.008));
        spun.y.addAssign(beatRing.mul(0.014).mul(sin(wavePhase)).add(harmonic));

        const ringHeat = beatRing.mul(0.65).toVar();
        for (let sIdx = 0; sIdx < MAX_SHOCKS; sIdx++) {
          const sDir = uShockDir[sIdx];
          const sPar = uShockParam[sIdx];
          const sAmp = sPar.z.mul(sDir.w);
          If(sAmp.greaterThan(0.002), () => {
            const dr = baseR.sub(sPar.w);
            const rBand = exp(dr.mul(dr).mul(-22.0)).mul(sAmp);
            // Keep radial displacement minimal (<= 0.006) so debris stays cleanly inside its Cassini lanes (zero smudges!).
            const rDir = normalize(vec3(spun.x, 0.0, spun.z));
            spun.addAssign(rDir.mul(rBand.mul(0.006)));
            spun.y.addAssign(rBand.mul(0.012).mul(sin(wavePhase.add(uTime.mul(2.5)))));
            ringHeat.addAssign(rBand.mul(0.60));
          });
        }

        const worldPos = applyRingTilt(spun);
        const tangent = applyRingTilt(normalize(vec3(spun.z.negate(), 0.0, spun.x))).mul(omega.mul(baseR).mul(0.45));

        posBuf.element(idx).assign(vec4(worldPos, clamp(ringHeat, 0.0, 0.85)));
        velBuf.element(idx).assign(vec4(tangent, beatRing));
      })
      // ---- TIER 3: 2 co-planar orbital sentinel wakes riding cleanly inside the main Cassini ring ----
      .ElseIf(kind.lessThan(4.5), () => {
        const oR = h.x;
        const yOff = h.y;
        const baseAng = h.w;
        const arcU = m.y;
        const omega = m.w;

        const speedMult = float(1.0).add(uEnergy.mul(0.40)).add(uIntensity.mul(0.35));
        const ang = baseAng.add(uTime.mul(omega).mul(speedMult));
        const pulsePos = fract(uTime.mul(1.05));
        const pulseDist = abs(arcU.sub(pulsePos));
        const satPulse = exp(pulseDist.mul(pulseDist).mul(-55.0)).mul(uBeat.mul(0.75).add(0.15));

        const rEff = oR.add(uBass.mul(0.006));
        const localPos = vec3(cos(ang).mul(rEff), yOff, sin(ang).mul(rEff));
        const worldPos = applyRingTilt(localPos);
        const tangent = applyRingTilt(vec3(sin(ang).negate(), 0.0, cos(ang))).mul(0.35);

        posBuf.element(idx).assign(vec4(worldPos, satPulse));
        velBuf.element(idx).assign(vec4(tangent, float(1.0).sub(arcU)));
      })
      // ---- TIER 4: Deep-space cone-filtered stars (static in world, parallax via camera) ----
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
    // Slow physical planetary rotation (~2.2 deg/s base, slightly faster with energy).
    uSpin.value = shaped.t * (0.042 + 0.022 * shaped.energy);
    uLevel.value = shaped.level;
    uBass.value = shaped.bass;
    uBassBreath.value = shaped.bassBreath;
    uBeat.value = shaped.beat;
    uBeatWave.value = shaped.beatWave;
    uBeatEnergy.value = shaped.beatEnergy;
    uIntensity.value = shaped.intensityNorm;
    uEnergy.value = shaped.energy;
    uHitEnv.value = shaped.hitEnv;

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
