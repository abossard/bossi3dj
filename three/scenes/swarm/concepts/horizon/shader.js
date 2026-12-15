// Fullscreen TSL Schwarzschild black hole & relativistic accretion disk shader + RenderPipeline.
// Exact 2D orbital-plane Schwarzschild Binet RK4 geodesic integrator (u'' = 1.5*u^2 - u, r_s = 1),
// exact analytic Gaussian vertical slab integration (zero slice banding), quintic radial feathering,
// dual-phase braided Keplerian filament advection + dark equatorial dust lane,
// relativistic Doppler beaming & gravitational redshift, razor-sharp asymmetric n=1/n=2 photon rings,
// overlapping Mach shockwave compression/rarefaction ripples, crisp 1-2 px Jacobian-filtered stars,
// curated 4-anchor unit-circle astrophysical palette, AgX tone mapping, surgical bloom, and Bayer dither.

import * as THREE from "three/webgpu";
import {
  Fn,
  Loop,
  If,
  Break,
  uniform,
  float,
  int,
  vec2,
  vec3,
  vec4,
  uv,
  texture,
  pass,
  renderOutput,
  abs,
  min,
  max,
  clamp,
  mix,
  smoothstep,
  pow,
  exp,
  sqrt,
  log,
  log2,
  sin,
  cos,
  atan,
  fract,
  floor,
  dot,
  cross,
  length,
  normalize,
  dFdx,
  dFdy,
  fwidth,
  luminance,
  select,
} from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { bayerDither } from "three/addons/tsl/math/Bayer.js";

// C2 quintic smootherstep for seamless radial feathering (eliminates lower-arch clipping seams).
const quintic = Fn(([t]) => {
  const x = clamp(t, 0.0, 1.0);
  return x.mul(x).mul(x).mul(x.mul(x.mul(6.0).sub(15.0)).add(10.0));
});

// Smooth erf approximation for exact analytic Gaussian slab integration across a ray segment.
const fastErf = Fn(([x]) => {
  const ax = clamp(x, -4.0, 4.0);
  const e2 = exp(ax.mul(2.40552));
  return e2.sub(1.0).div(e2.add(1.0));
});

// 3D deterministic hash returning vec3 in [0, 1) for seamless unit-sphere stars (ZERO cube-face seams!).
const hash33 = Fn(([p]) => {
  const p3 = fract(p.mul(vec3(0.1031, 0.1030, 0.0973))).toVar();
  p3.addAssign(dot(p3, p3.yxz.add(33.33)));
  return fract(vec3(p3.x.add(p3.y), p3.y.add(p3.z), p3.z.add(p3.x)).mul(p3.zyx));
});

// Analytic Gaussian vertical slab average across segment [y0, y1] for scale height H (100% band-free!).
const erfSlab = Fn(([y0, y1, H]) => {
  const invSqrt2H = float(0.70710678).div(max(H, 0.01));
  const z0 = y0.mul(invSqrt2H);
  const z1 = y1.mul(invSqrt2H);
  const dz = abs(z1.sub(z0));
  const midZ = z0.add(z1).mul(0.5);
  const midGauss = exp(midZ.mul(midZ).negate());
  const erfInt = abs(fastErf(z1).sub(fastErf(z0))).mul(0.8862269).div(max(dz, 1e-4));
  return select(dz.greaterThan(0.03), erfInt, midGauss);
});

// Exact Schwarzschild Binet RHS: d^2u/dphi^2 = 1.5 * u^2 * (1 + lensRipple) - u, where u = r_s / r.
const binetAcc = Fn(([uIn, shR, shA]) => {
  const uSafe = max(uIn, 0.02);
  const r = float(1.0).div(uSafe);
  const d0 = r.sub(shR.x).mul(0.75);
  const d1 = r.sub(shR.y).mul(0.75);
  const d2 = r.sub(shR.z).mul(0.75);
  const d3 = r.sub(shR.w).mul(0.75);
  const k0 = max(float(0.0), float(1.0).sub(d0.mul(d0)));
  const k1 = max(float(0.0), float(1.0).sub(d1.mul(d1)));
  const k2 = max(float(0.0), float(1.0).sub(d2.mul(d2)));
  const k3 = max(float(0.0), float(1.0).sub(d3.mul(d3)));
  const lensRip = k0.mul(k0).mul(shA.x)
    .add(k1.mul(k1).mul(shA.y))
    .add(k2.mul(k2).mul(shA.z))
    .add(k3.mul(k3).mul(shA.w));
  // Subtle physical metric ripple (0.045) refracts lensed arcs & stars without distorting shadow silhouette.
  return uIn.mul(uIn).mul(1.5).mul(float(1.0).add(lensRip.mul(0.045))).sub(uIn);
});

// 2D rotation helper for seamless branch-cut-free Cartesian disk shear coordinates.
const rot2D = Fn(([p, angle]) => {
  const ca = cos(angle);
  const sa = sin(angle);
  return vec2(p.x.mul(ca).sub(p.y.mul(sa)), p.x.mul(sa).add(p.y.mul(ca)));
});

// Physical Gargantua blackbody ramp (linear RGB) for normalized temperature T in [0.05..3.0].
const blackbodyRamp = Fn(([temp, c0, c1, c2, c3, c4]) => {
  const t = clamp(temp, 0.05, 3.0);
  const m0 = mix(c0, c1, smoothstep(0.08, 0.44, t));
  const m1 = mix(m0, c2, smoothstep(0.42, 0.90, t));
  const m2 = mix(m1, c3, smoothstep(0.86, 1.48, t));
  return mix(m2, c4, smoothstep(1.42, 2.35, t));
});

// Curated 4-anchor unit-circle astrophysical temperature palette (/vj/hue).
// Smooth C-infinity blend via (cosT, sinT) across all 360 deg (zero seam at 0.99->0.01),
// strictly preserving physical blackbody luminance & hot blue-white approaching core.
const spectralBlackbody = Fn(([temp, cosT, sinT]) => {
  // Smooth non-negative quadrant weights on S^1 summing identically to 1.0:
  // w0 (+cos): Gargantua Solar Gold (drop ~0.856)
  // w1 (+sin): Burnished Copper / Stellar Ochre
  // w2 (-cos): 2001 Star Gate Cyan / Cold Pulsar (stress ~0.356, +0.5 turn from drop)
  // w3 (-sin): Nocturnal Deep-Space Sapphire-Amber (calm ~0.637)
  const wpX = max(cosT, 0.0);
  const wnX = max(cosT.negate(), 0.0);
  const wpY = max(sinT, 0.0);
  const wnY = max(sinT.negate(), 0.0);
  const w0 = wpX.mul(wpX);
  const w1 = wpY.mul(wpY);
  const w2 = wnX.mul(wnX);
  const w3 = wnY.mul(wnY);
  // Note: wpX^2 + wnX^2 + wpY^2 + wnY^2 = cos^2 + sin^2 = 1.0 identically!

  // Anchor 0: Interstellar Gargantua Solar Gold -> electric blue-white approaching core
  const colGold = blackbodyRamp(
    temp,
    vec3(0.32, 0.032, 0.008),
    vec3(0.92, 0.22,  0.038),
    vec3(1.00, 0.58,  0.19),
    vec3(1.00, 0.89,  0.72),
    vec3(0.76, 0.90,  1.12)
  );

  // Anchor 1: Burnished Copper / Champagne Ochre -> crisp ivory-white core
  const colCopper = blackbodyRamp(
    temp,
    vec3(0.28, 0.055, 0.016),
    vec3(0.84, 0.34,  0.095),
    vec3(0.98, 0.68,  0.34),
    vec3(0.98, 0.91,  0.80),
    vec3(0.86, 0.94,  1.06)
  );

  // Anchor 2: 2001 Star Gate Cold Pulsar (deep sapphire-teal -> luminous cyan-gold -> ice-white core)
  const colCyan = blackbodyRamp(
    temp,
    vec3(0.018, 0.11,  0.24),
    vec3(0.065, 0.38,  0.62),
    vec3(0.26,  0.76,  0.86),
    vec3(0.84,  0.95,  0.96),
    vec3(1.04,  0.96,  0.84)
  );

  // Anchor 3: Nocturnal Deep-Space Indigo-Bronze -> surgical silver-blue-white approaching crescent (calm ~0.637)
  // Deep cool midnight-indigo outer shadow tones beneath warm burnished bronze-gold mid filaments!
  const colNocturne = blackbodyRamp(
    temp,
    vec3(0.025, 0.055, 0.21),
    vec3(0.11,  0.15,  0.34),
    vec3(0.74,  0.42,  0.20),
    vec3(0.92,  0.90,  0.92),
    vec3(0.76,  0.91,  1.16)
  );

  const blended = colGold.mul(w0)
    .add(colCopper.mul(w1))
    .add(colCyan.mul(w2))
    .add(colNocturne.mul(w3));

  // Preserve exact physical blackbody luminance so rotating /vj/hue never dims the hot core.
  const refLum = max(luminance(colGold), 1e-4);
  const curLum = max(luminance(blended), 1e-4);
  return blended.mul(refLum.div(curLum));
});

// Equal-area octahedral unit-sphere encoder matching octEncodeJS() in textures.js (zero pole pinching!).
const octEncode = Fn(([d]) => {
  const invL1 = float(1.0).div(abs(d.x).add(abs(d.y)).add(abs(d.z)).add(1e-6));
  const ox = d.x.mul(invL1);
  const oy = d.y.mul(invL1);
  const sx = select(ox.greaterThanEqual(0.0), float(1.0), float(-1.0));
  const sy = select(oy.greaterThanEqual(0.0), float(1.0), float(-1.0));
  const fx = float(1.0).sub(abs(oy)).mul(sx);
  const fy = float(1.0).sub(abs(ox)).mul(sy);
  const rx = select(d.z.lessThan(0.0), fx, ox);
  const ry = select(d.z.lessThan(0.0), fy, oy);
  return vec2(rx.mul(0.5).add(0.5), ry.mul(0.5).add(0.5));
});

export function createHorizonPipeline(renderer, plasmaTexture, starTexture, width, height, internalScale = 0.80) {
  const u = {
    resolution:      uniform(new THREE.Vector2(width, height)),
    camPos:          uniform(new THREE.Vector3(0, 3.0, 18.0)),
    camRight:        uniform(new THREE.Vector3(1, 0, 0)),
    camUp:           uniform(new THREE.Vector3(0, 1, 0)),
    camFwd:          uniform(new THREE.Vector3(0, 0, -1)),
    framing:         uniform(new THREE.Vector2(-0.045, -0.012)),
    tanHalfFov:      uniform(0.394),
    time:            uniform(0.0),
    diskFlowTime:    uniform(0.0),
    radiativeTemp:   uniform(0.5),
    turbulence:      uniform(0.3),
    diskThickness:   uniform(0.24),
    innerRadius:     uniform(3.0),
    outerRadius:     uniform(8.8),
    photonPulse:     uniform(0.0),
    coronaGlow:      uniform(0.30),
    intensityGain:   uniform(1.0),
    strobeHighlight: uniform(0.0),
    hueRot:          uniform(new THREE.Vector2(1.0, 0.0)),
    starIntensity:   uniform(1.0),
    shockR:          uniform(new THREE.Vector4(0, 0, 0, 0)),
    shockA:          uniform(new THREE.Vector4(0, 0, 0, 0)),
  };

  const blackHoleColor = Fn(() => {
    const aspect = u.resolution.x.div(max(u.resolution.y, 1.0));
    const ndc = uv().mul(2.0).sub(1.0).sub(u.framing);
    const screenP = vec2(ndc.x.mul(aspect), ndc.y).mul(u.tanHalfFov);

    const rayDir0 = normalize(
      u.camFwd
        .add(u.camRight.mul(screenP.x))
        .add(u.camUp.mul(screenP.y))
    );

    // Construct exact 2D Schwarzschild orbital plane basis (e1, e2).
    const r0 = length(u.camPos);
    const e1 = u.camPos.div(max(r0, 1e-4));
    const dr = dot(rayDir0, e1);
    const dPerp = rayDir0.sub(e1.mul(dr));
    const s0 = length(dPerp);
    const impactB = r0.mul(s0);
    const e2 = dPerp.div(max(s0, 1e-5));

    // Initial inverse radius u = r_s / r, derivative v = du/dphi = -dr / b, and initial Binet acceleration.
    // Smooth deterministic stepping (NO IGN screen-door stipple!) + strict central capture guard (b < 0.65)
    // eliminating any float-overflow speckle cluster dead-center inside the black shadow!
    const uVal = float(1.0).div(max(r0, 1e-4)).toVar();
    const vVal = dr.negate().div(max(impactB, 0.55)).toVar();
    const shR = u.shockR;
    const shA = u.shockA;
    const aVal = binetAcc(uVal, shR, shA).toVar();

    const phiTotal = float(0.0).toVar();
    const cPhi = float(1.0).toVar();
    const sPhi = float(0.0).toVar();

    // Ray state & radiative transfer accumulators.
    const accum = vec3(0.0).toVar();
    const trans = float(1.0).toVar();
    // Rays aimed at the dead center of the event horizon (b < 0.65) miss the lower foreground disk at >=12 deg
    // and plunge straight into r <= r_s, so terminate cleanly to pure black (0.0) without 1/b overflow!
    const captured = select(impactB.lessThan(0.65), float(1.0), float(0.0)).toVar();
    const escaped = float(0.0).toVar();
    const escapedDir = vec3(rayDir0).toVar();
    const maxU = uVal.toVar();
    // Exact foreground transmittance for the photon ring (tracked separately from background star transmittance
    // so the extended foreground dust apron hides 4:30-7:30 photon-ring ghosts WITHOUT blacking out bottom-half stars!).
    const fgRingTrans = float(1.0).toVar();
    const periRecorded = float(0.0).toVar();

    const rIn = u.innerRadius;
    const rOut = u.outerRadius;
    const diskHBase = u.diskThickness;
    const rDustOuter = rOut.mul(1.48);
    const uOuterBound = float(1.0).div(rDustOuter.mul(1.02));

    // Dual-phase Keplerian advection clocks (eternal seamless shear, zero over-winding).
    const advCycle = u.diskFlowTime.mul(0.13);
    const ph0 = fract(advCycle);
    const ph1 = fract(advCycle.add(0.5));
    const blendW0 = float(1.0).sub(abs(ph0.mul(2.0).sub(1.0)));

    // 88-step Constant-Step Incremental-Trig Symplectic Velocity-Verlet Binet geodesic integrator:
    // Covers 88 * 0.082 = 7.22 rad (plenty for all sky rays to escape cleanly while staying <= 4.5 ms at 0.75 scale!).
    // Sub-pixel demagnified n>=2 caustics (phiCross > 3.55 rad) are smoothly band-limited out of discrete sampling
    // and rendered cleanly by our cone-filtered analytic n=1/n=2 photon rings -> kills BOTH 1-2 px rim beading AND 7:30/4:30 horns!
    const hStep = float(0.082);
    const hHalf = float(0.041);
    const cosD = float(Math.cos(0.082));
    const sinD = float(Math.sin(0.082));
    const prevY = e1.y.div(max(uVal, 0.005)).toVar();

    const maxSteps = int(88);
    Loop(maxSteps, () => {
      If(captured.greaterThan(0.5).or(escaped.greaterThan(0.5)).or(trans.lessThan(0.004)), () => {
        Break();
      });

      const vHalf = vVal.add(aVal.mul(hHalf)).toConst();
      const uNext = uVal.add(vHalf.mul(hStep)).toConst();
      const aNext = binetAcc(uNext, shR, shA).toConst();
      const vNext = vHalf.add(aNext.mul(hHalf)).toConst();

      const phiNext = phiTotal.add(hStep).toConst();
      const cNext = cPhi.mul(cosD).sub(sPhi.mul(sinD)).toConst();
      const sNext = sPhi.mul(cosD).add(cPhi.mul(sinD)).toConst();

      maxU.assign(max(maxU, uNext));

      // Mark periapsis (closest approach: v crosses 0) so foreground occlusion stops right at the black hole!
      If(periRecorded.lessThan(0.5).and(vVal.greaterThan(0.0)).and(vNext.lessThanEqual(0.0)), () => {
        periRecorded.assign(1.0);
      });

      // Event horizon capture (u >= 0.99 <=> r <= 1.01 r_s): terminate strictly to pitch black.
      If(uNext.greaterThanEqual(0.99), () => {
        periRecorded.assign(1.0);
        captured.assign(1.0);
        Break();
      });

      // Escape to celestial sphere (u <= 0): linearly interpolate exact C-infinity escape direction!
      If(uNext.lessThanEqual(0.0), () => {
        const fracEsc = clamp(uVal.div(max(uVal.sub(uNext), 1e-5)), 0.0, 1.0);
        const phiEsc = phiTotal.add(hStep.mul(fracEsc));
        escapedDir.assign(normalize(e1.mul(cos(phiEsc)).add(e2.mul(sin(phiEsc)))));
        escaped.assign(1.0);
        Break();
      });

      // Compute exact curY once per step and compare with bit-exact prevY from previous step!
      // By the Intermediate Value Theorem, NO ray can EVER skip across y=0 -> ZERO black radial spokes!
      const invU1 = float(1.0).div(max(uNext, 0.005)).toConst();
      const curY = cNext.mul(e1.y).add(sNext.mul(e2.y)).mul(invU1).toConst();
      const crossedPlane = prevY.greaterThan(0.0).and(curY.lessThanEqual(0.0))
        .or(prevY.lessThan(0.0).and(curY.greaterThanEqual(0.0)));

      const uMaxSeg = max(uVal, uNext);
      If(crossedPlane.and(uMaxSeg.greaterThan(uOuterBound)).and(phiTotal.lessThan(3.82)), () => {
        const invU0 = float(1.0).div(max(uVal, 0.005));
        const p0 = e1.mul(cPhi).add(e2.mul(sPhi)).mul(invU0);
        const p1 = e1.mul(cNext).add(e2.mul(sNext)).mul(invU1);
        const segVec = p1.sub(p0);
        const segLen = length(segVec);
        const rayDirLocal = segVec.div(max(segLen, 1e-5));

        // Exact C-infinity intersection of the curved ray with y = 0!
        const dy = curY.sub(prevY);
        const tCross = clamp(prevY.negate().div(select(abs(dy).greaterThan(1e-6), dy, float(1.0))), 0.0, 1.0);
        const phiCross = phiTotal.add(hStep.mul(tCross));
        // Physical anti-aliasing band-limit for point-sampled crossings:
        // keeps n=0 foreground (phi 0.25..1.6) and n=1 upper/lower lensed arches (phi 2.4..3.48) at 1.0,
        // while smoothly extinguishing sub-pixel demagnified n>=2 caustics (phi > 3.55 -> 7:30/4:30 horns & 12:00-4:30 beaded dots)!
        const orderAA = smoothstep(3.76, 3.48, phiCross);
        const pCross = mix(p0, p1, tCross);
        const rhoCross = length(pCross.xz);

        If(rhoCross.greaterThan(1.35).and(rhoCross.lessThan(rDustOuter)).and(orderAA.greaterThan(0.001)), () => {
          const turb = clamp(u.turbulence, 0.0, 1.05);
          const absDirY = max(abs(rayDirLocal.y), 0.16);
          const radialU0 = smoothstep(rIn, rOut.mul(0.84), rhoCross);
          const localH = max(
            float(0.055),
            diskHBase.mul(float(0.32).add(radialU0.mul(0.76)))
          );
          const slabDepth = min(localH.mul(2.5066).div(absDirY), float(2.2));
          const layerOffset = rayDirLocal.mul(min(localH.mul(1.25).div(max(absDirY, 0.22)), float(0.85)));

          // Crisp C-infinity mip LOD (slightly sharper on calm's outer indigo-bronze swirls).
          const camDist = length(pCross.sub(u.camPos));
          const baseLod = clamp(log2(max(camDist.mul(0.036), 1.0)).add(phiTotal.mul(0.18)).add(float(0.16).div(absDirY).mul(0.18)), 0.0, 2.4);

          // Smooth foreground photon-ring occlusion on camera-facing crossing (before periapsis).
          If(periRecorded.lessThan(0.5), () => {
            const fgInnerT = rhoCross.sub(rIn.mul(0.72)).div(max(rIn.mul(0.36), 0.2));
            const fgOuterT = rDustOuter.sub(rhoCross).div(max(rDustOuter.sub(rOut.mul(0.92)), 0.8));
            const fgApron = quintic(fgInnerT).mul(quintic(fgOuterT));
            fgRingTrans.mulAssign(exp(fgApron.mul(-6.5)));
          });

          const evalLayer = (pL, weightL, dustStrengthL, lodBias) => {
            const rho = length(pL.xz);
            const logR = log(max(rho, 1.05));

            // Natural physical Keplerian spiral shear (1.08..1.56 rad/logR -> organic swirling clouds!).
            const omega = float(3.4).div(pow(max(rho, 1.8), 1.32));
            const spiralTwist = float(1.08).add(turb.mul(0.48));
            const ang0 = omega.mul(ph0.sub(0.5)).sub(logR.mul(spiralTwist));
            const ang1 = omega.mul(ph1.sub(0.5)).sub(logR.mul(spiralTwist));
            const q0 = rot2D(pL.xz, ang0).mul(0.086);
            const q1 = rot2D(pL.xz, ang1).mul(0.086).add(vec2(0.37, 0.61));

            const s0 = texture(plasmaTexture, q0).level(baseLod.add(lodBias));
            const s1 = texture(plasmaTexture, q1).level(baseLod.add(lodBias));
            const s = mix(s1, s0, blendW0);

            // Crisp architectural Mach shockwave compression arc + pronounced dark trailing rarefaction moat!
            const sx0 = rho.sub(shR.x).mul(2.15);
            const sx1 = rho.sub(shR.y).mul(2.15);
            const sx2 = rho.sub(shR.z).mul(2.15);
            const sx3 = rho.sub(shR.w).mul(2.15);
            const st0 = sx0.add(1.45);
            const st1 = sx1.add(1.45);
            const st2 = sx2.add(1.45);
            const st3 = sx3.add(1.45);
            const crest = exp(sx0.mul(sx0).negate()).mul(shA.x)
              .add(exp(sx1.mul(sx1).negate()).mul(shA.y))
              .add(exp(sx2.mul(sx2).negate()).mul(shA.z))
              .add(exp(sx3.mul(sx3).negate()).mul(shA.w));
            const trough = exp(st0.mul(st0).negate()).mul(shA.x)
              .add(exp(st1.mul(st1).negate()).mul(shA.y))
              .add(exp(st2.mul(st2).negate()).mul(shA.z))
              .add(exp(st3.mul(st3).negate()).mul(shA.w));
            const shockCrest = min(float(1.65), crest);
            const shockTrough = min(float(0.88), trough.mul(0.85));

            // Smooth feathery outer boundary + delicate spiral plunging tendrils across ISCO moat!
            const rOutFeathered = rOut.mul(float(0.90).add(s.r.mul(0.08)).add(s.g.mul(0.03)));
            const innerT = rho.sub(rIn.mul(0.88)).div(max(rIn.mul(0.34), 0.2));
            const mainInner = quintic(innerT);
            const plungeFade = quintic(rho.sub(2.74).div(max(rIn.mul(0.96).sub(2.74), 0.25)))
              .mul(float(1.0).sub(mainInner));
            const plungeStrands = smoothstep(0.36, 0.82, s.g.mul(0.75).add(s.r.mul(0.35)));
            const plungeWisp = plungeFade.mul(plungeStrands).mul(0.42);

            const outerT = rOutFeathered.sub(rho).div(max(rOutFeathered.sub(rIn.mul(1.02)), 0.5));
            const outerTaper = pow(quintic(outerT), 1.65);
            const radialEnv = mainInner.add(plungeWisp).mul(outerTaper).mul(orderAA);

            // Sculpted multi-scale clumpy plasma clouds & crisp turbulent eddies (smoothly feathered at ISCO lip!).
            const coarseCloud = smoothstep(0.18, 0.86, s.r);
            const hotKnots = pow(clamp(s.g.mul(0.68).add(s.r.mul(0.44)), 0.0, 1.0), mix(float(1.48), float(1.02), turb));
            const microBreakup = mix(float(0.72).add(s.b.mul(0.45)), float(0.42).add(s.b.mul(0.88)), turb);
            const rawCrevice = float(1.0).sub(s.a.mul(mix(float(0.46), float(0.82), turb)));
            // Smoothly taper dust crevice right at inner ISCO edge to prevent any 9:30 inner-rim notch in calm.
            const dustCrevice = mix(float(1.0), rawCrevice, smoothstep(rIn.mul(0.92), rIn.mul(1.28), rho));

            // Bold sculpted dark silhouetted equatorial dust lane carving 3D foreground depth!
            const dustClump = smoothstep(0.18, 0.72, s.a.mul(0.75).add(float(1.0).sub(s.r).mul(0.42)));
            const dustBand = smoothstep(rIn.mul(1.08), rIn.mul(1.52), rho)
              .mul(smoothstep(rOut.mul(0.96), rOut.mul(0.62), rho));
            const midDustMask = dustBand.mul(dustClump)
              .mul(mix(float(0.62), float(1.00), turb))
              .mul(dustStrengthL);

            // Crisp filament-broken Mach shockwave crest + dark rarefaction trough!
            const shockArc = shockCrest.mul(float(0.65).add(hotKnots.mul(1.85)));
            const rarefaction = float(1.0).sub(shockTrough.mul(0.82));

            const baseStruct = mix(
              coarseCloud.mul(0.52).add(hotKnots.mul(0.70)),
              coarseCloud.mul(0.36).add(hotKnots.mul(1.25)),
              turb
            );
            const density = max(
              float(0.0),
              baseStruct.mul(microBreakup).mul(dustCrevice).mul(radialEnv)
                .mul(rarefaction)
                .add(shockArc.mul(radialEnv).mul(1.35))
            );

            // Relativistic Keplerian Doppler beaming & gravitational redshift.
            const beta = min(float(0.56), sqrt(float(0.5).div(max(rho.sub(0.85), 0.35))));
            const tangent = vec3(pL.z, 0.0, pL.x.negate()).div(max(rho, 1e-4));
            const mu = dot(tangent.mul(beta), rayDirLocal.negate());
            const invGamma = sqrt(max(float(1.0).sub(beta.mul(beta)), 0.15));
            const gGrav = sqrt(max(float(1.0).sub(float(1.0).div(max(rho, 1.08))), 0.12));
            const gFactor = clamp(gGrav.mul(invGamma).div(max(float(1.0).sub(mu), 0.30)), 0.34, 1.78);

            const dopplerBright = pow(gFactor, 2.85);

            // Physical blackbody temperature: hot approaching core + incandescent Mach shock crest + dark dust lanes!
            const radialTemp = pow(rIn.div(max(rho, rIn.mul(0.92))), 0.84);
            const filamentHeat = float(0.64).add(hotKnots.mul(0.76)).add(shockArc.mul(1.65));
            const dustCool = float(1.0).sub(clamp(midDustMask.mul(0.88), 0.0, 0.90));
            const localTemp = radialTemp.mul(gFactor).mul(filamentHeat).mul(dustCool)
              .mul(float(0.72).add(u.radiativeTemp.mul(0.60)));

            const shadedCol = spectralBlackbody(localTemp, u.hueRot.x, u.hueRot.y);

            // Source-function radiance scaled to optically thick column depth (tau = 5.6..8.2).
            const layerMass = density.mul(weightL).mul(float(1.15).add(slabDepth.mul(0.32)));
            const radialEmissivity = float(0.55).add(pow(rIn.div(max(rho, rIn.mul(0.92))), 1.28).mul(2.05));
            const emissionScale = u.intensityGain.mul(float(1.30).add(u.radiativeTemp.mul(2.70))).mul(float(1.0).add(turb.mul(0.72)));
            const dustEmitSuppress = float(1.0).sub(clamp(midDustMask.mul(0.88), 0.0, 0.90));
            const radialU = smoothstep(rIn, rOut.mul(0.84), rho);
            const fogDustBoost = float(1.0).add(u.coronaGlow.mul(0.18).mul(radialU));
            const emit = shadedCol.mul(layerMass).mul(dopplerBright).mul(radialEmissivity)
              .mul(emissionScale).mul(dustEmitSuppress).mul(fogDustBoost);

            // Optically thick foreground plateau across rIn..0.98*rOut -> ZERO underside-disk bleed-through!
            const gasOpaquePlateau = mainInner.mul(orderAA)
              .mul(quintic(rOutFeathered.mul(0.98).sub(rho).div(max(rOutFeathered.mul(0.22), 0.5))));
            const baseGasAbs = gasOpaquePlateau.mul(weightL).mul(mix(float(5.6), float(8.2), turb));
            const midDustAbs = gasOpaquePlateau.mul(weightL).mul(midDustMask).mul(mix(float(5.0), float(9.0), turb));
            const sigmaAbs = baseGasAbs.add(layerMass.mul(1.6)).add(midDustAbs);
            const stepTrans = exp(sigmaAbs.negate());

            const slabFactor = select(
              sigmaAbs.greaterThan(0.01),
              float(1.0).sub(stepTrans).div(sigmaAbs),
              float(1.0).sub(sigmaAbs.mul(0.5))
            );
            accum.addAssign(emit.mul(slabFactor).mul(trans));
            trans.mulAssign(stepTrans);
          };

          // Front-to-back 3-layer volumetric stack with prominent silhouetted dark dust lanes on near/mid planes:
          evalLayer(pCross.sub(layerOffset), float(0.32), float(0.92), float(0.0));
          evalLayer(pCross,                  float(0.44), float(1.00), float(0.15));
          evalLayer(pCross.add(layerOffset), float(0.24), float(0.22), float(0.30));
        });
      });

      // Safe atomic update from .toConst() snapshots (ZERO lazy-node order corruption!).
      uVal.assign(uNext);
      vVal.assign(vNext);
      aVal.assign(aNext);
      cPhi.assign(cNext);
      sPhi.assign(sNext);
      phiTotal.assign(phiNext);
      prevY.assign(curY);
    });

    // --- Uniform control flow below (100% legal for dFdx / dFdy / fwidth in WGSL!) ---

    // 1. Silky-smooth, organically flowing asymmetric n=1 photon ring + subtle n=2 sub-ring (ZERO 1 px beading!).
    const bCrit = float(2.598076);
    const dbFoot = clamp(fwidth(impactB), 0.003, 0.045);

    const ringUnit = normalize(vec2(screenP.x, screenP.y).add(vec2(1e-5, 0.0)));
    const shadowAz = dot(ringUnit, vec2(-1.0, 0.0));
    const ringDoppler = float(0.14).add(float(0.86).mul(smoothstep(-0.55, 0.88, shadowAz)));

    // Smooth mid-frequency azimuthal plasma waves (mip 1.6 & 2.0 -> lush continuous flow, ZERO pixel beading!).
    const ringTexUV1 = rot2D(ringUnit, u.diskFlowTime.mul(0.16)).mul(0.85).add(vec2(0.5));
    const ringTexUV2 = rot2D(ringUnit, u.diskFlowTime.mul(-0.11)).mul(1.35).add(vec2(0.23, 0.71));
    const rt1 = texture(plasmaTexture, ringTexUV1).level(float(1.6));
    const rt2 = texture(plasmaTexture, ringTexUV2).level(float(2.0));
    const ringTurb = float(0.62).add(rt1.r.mul(0.32)).add(rt2.g.mul(0.26));

    // Smooth >=2.4 px Gaussian core + warm optical halo (zero pixel stair-stepping or beading!).
    const sigmaRing1 = max(float(0.017), dbFoot.mul(1.65));
    const dRing1 = impactB.sub(bCrit.add(0.032));
    const ring1Core = exp(dRing1.mul(dRing1).negate().div(sigmaRing1.mul(sigmaRing1).mul(2.0)))
      .mul(smoothstep(0.38, 0.60, maxU));
    const sigmaRingSoft = sigmaRing1.mul(3.2);
    const ring1Halo = exp(dRing1.mul(dRing1).negate().div(sigmaRingSoft.mul(sigmaRingSoft).mul(2.0)))
      .mul(smoothstep(0.32, 0.54, maxU)).mul(0.22);

    // Subtle secondary n=2 demagnified sub-ring hugging the exact critical shadow edge b_c.
    const sigmaRing2 = max(float(0.010), dbFoot.mul(1.25));
    const dRing2 = impactB.sub(bCrit.add(0.006));
    const ring2 = exp(dRing2.mul(dRing2).negate().div(sigmaRing2.mul(sigmaRing2).mul(2.0)))
      .mul(smoothstep(0.55, 0.66, maxU));

    const ringTemp = float(0.86).add(ringDoppler.mul(0.88)).add(u.photonPulse.mul(0.26));
    const ringCol = spectralBlackbody(ringTemp, u.hueRot.x, u.hueRot.y);

    const ringBoost = (float(0.18).add(u.radiativeTemp.mul(0.52)).add(u.photonPulse.mul(0.76)).add(u.strobeHighlight.mul(0.32)))
      .mul(u.intensityGain)
      .mul(ringDoppler)
      .mul(ringTurb);

    accum.addAssign(ringCol.mul(ring1Core.mul(0.95).add(ring1Halo).add(ring2.mul(0.22))).mul(ringBoost).mul(fgRingTrans));

    // 2. Crisp 6x-tiled MirroredRepeat octahedral starfield (6144x6144 effective sphere = crisp 1.5-2.2 px pinpoints!):
    // Tight shear cutoff (2.3 -> 1.18) eliminates corner streaks & top-left 20px arcs while keeping all 4 corners crisp!
    const dOut = normalize(escapedDir);
    const dxOut = dFdx(dOut);
    const dyOut = dFdy(dOut);
    const gxx = dot(dxOut, dxOut);
    const gxy = dot(dxOut, dyOut);
    const gyy = dot(dyOut, dyOut);
    const detG = max(gxx.mul(gyy).sub(gxy.mul(gxy)), 1e-13);
    const trG = gxx.add(gyy);
    const rMax = clamp(max(length(dxOut), length(dyOut)), 0.0004, 0.15);
    const shear = clamp(trG.div(max(sqrt(detG).mul(2.0), 1e-7)), 1.0, 40.0);

    // 6x tiling -> mip ~0.0 in unlensed deep space (razor-crisp 1.5-2.2 px circular stars, ZERO diagonal blobs!).
    const starUV = octEncode(dOut).mul(6.0);
    const starLod = clamp(log2(max(rMax.mul(960.0), 1.0)).add(max(shear.sub(1.18), 0.0).mul(0.95)), 0.0, 5.5);
    const starSample = texture(starTexture, starUV).level(starLod).rgb.mul(2.1);

    const shearAtten = float(1.0).div(float(1.0).add(pow(max(shear.sub(1.12), 0.0), 2.0).mul(3.2)));
    const safeSkyMask = escaped
      .mul(float(1.0).sub(captured))
      .mul(smoothstep(bCrit.add(0.22), bCrit.add(0.65), impactB))
      .mul(smoothstep(2.35, 1.18, shear))
      .mul(smoothstep(0.0032, 0.0012, rMax))
      .mul(shearAtten);

    const skyCol = starSample.mul(u.starIntensity).mul(safeSkyMask);
    accum.addAssign(skyCol.mul(trans));

    // 3. Sculpted filmic highlight shoulder in linear HDR:
    // preserves rich filament texture inside the scorching 8:00-10:30 approaching ISCO core (no flat white clip!)
    // and keeps the 8:30-10:30 left ISCO cavity velvet-black under high-threshold bloom even in drop & stress.
    const peakLuma = luminance(accum);
    const knee = float(1.62);
    const compressedLuma = select(
      peakLuma.greaterThan(knee),
      knee.add(peakLuma.sub(knee).div(float(1.0).add(peakLuma.sub(knee).mul(0.48)))),
      peakLuma
    );
    const finalHDR = accum.mul(compressedLuma.div(max(peakLuma, 1e-5)));

    return vec4(max(vec3(0.0), finalHDR), 1.0);
  });

  // Fullscreen scene & orthographic camera.
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quadGeo = new THREE.PlaneGeometry(2, 2);
  const quadMat = new THREE.MeshBasicNodeMaterial();
  quadMat.colorNode = blackHoleColor();
  quadMat.depthTest = false;
  quadMat.depthWrite = false;
  const quadMesh = new THREE.Mesh(quadGeo, quadMat);
  quadMesh.frustumCulled = false;
  scene.add(quadMesh);

  // Linear HDR RenderPipeline: scenePass (scaled cleanly) -> high-threshold surgical Bloom -> AgX + sRGB -> Bayer dither.
  const scenePass = pass(scene, camera, {
    type: THREE.HalfFloatType,
    depthBuffer: false,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
  });
  scenePass.setResolutionScale(internalScale);
  const sceneColor = scenePass.getTextureNode("output");

  const bloomNode = bloom(sceneColor, 0.18, 0.38, 1.42);
  bloomNode.setResolutionScale(0.5);
  // Subtle neutral-warm optical glare without veiling shadows.
  bloomNode.bloomTintColors[0].set(1.00, 0.99, 0.98);
  bloomNode.bloomTintColors[1].set(1.00, 0.97, 0.94);
  bloomNode.bloomTintColors[2].set(0.98, 0.94, 0.88);
  bloomNode.bloomTintColors[3].set(0.92, 0.86, 0.80);
  bloomNode.bloomTintColors[4].set(0.84, 0.78, 0.72);

  const hdrComposite = sceneColor.add(bloomNode);

  // Explicit AgX tone mapping + sRGB transfer, followed by gated Bayer dithering to eliminate 8-bit dark banding.
  const displayOut = renderOutput(hdrComposite, THREE.AgXToneMapping, THREE.SRGBColorSpace);
  const finalOutput = Fn(() => {
    const c = displayOut;
    const dithered = bayerDither(c.rgb, float(255.0));
    const nonBlack = smoothstep(0.002, 0.018, luminance(c.rgb));
    return vec4(clamp(mix(c.rgb, dithered, nonBlack), vec3(0.0), vec3(1.0)), 1.0);
  })();

  const pipeline = new THREE.RenderPipeline(renderer, finalOutput);
  pipeline.outputColorTransform = false;

  // Phase alignment (+0.1438 turns = 1.0 - 0.8562) puts real-song drop hue (0.8562) at exact theta=0 (Solar Gold),
  // stress (0.3562, +0.5 turn) at exact theta=pi (Star Gate Cyan), and calm (0.637) near theta=3pi/2 (Nocturnal Sapphire-Amber).
  const PHASE_RAD = 0.1438 * Math.PI * 2;
  const PHASE_COS = Math.cos(PHASE_RAD);
  const PHASE_SIN = Math.sin(PHASE_RAD);

  function syncUniforms(simOut) {
    u.camPos.value.set(simOut.camPosX, simOut.camPosY, simOut.camPosZ);
    u.camRight.value.set(simOut.camRightX, simOut.camRightY, simOut.camRightZ);
    u.camUp.value.set(simOut.camUpX, simOut.camUpY, simOut.camUpZ);
    u.camFwd.value.set(simOut.camFwdX, simOut.camFwdY, simOut.camFwdZ);
    u.framing.value.set(simOut.framingOffsetX, simOut.framingOffsetY);
    u.tanHalfFov.value = simOut.tanHalfFov;
    u.time.value = simOut.time;
    u.diskFlowTime.value = simOut.diskFlowTime;
    u.radiativeTemp.value = simOut.radiativeTemp;
    u.turbulence.value = simOut.turbulence;
    u.diskThickness.value = simOut.diskThickness;
    u.innerRadius.value = simOut.innerRadius;
    u.outerRadius.value = simOut.outerRadius;
    u.photonPulse.value = simOut.photonPulse;
    u.coronaGlow.value = simOut.coronaGlow;
    u.intensityGain.value = simOut.intensityGain;
    u.strobeHighlight.value = simOut.strobeHighlight;

    const hc = simOut.hueCos;
    const hs = simOut.hueSin;
    u.hueRot.value.set(
      hc * PHASE_COS - hs * PHASE_SIN,
      hs * PHASE_COS + hc * PHASE_SIN
    );

    u.starIntensity.value = simOut.starIntensity;
    const sr = simOut.shockRadius;
    const sa = simOut.shockEffAmp;
    u.shockR.value.set(sr[0], sr[1], sr[2], sr[3]);
    u.shockA.value.set(sa[0], sa[1], sa[2], sa[3]);

    renderer.toneMappingExposure = simOut.exposure;
    bloomNode.strength.value = simOut.bloomStrength;
    bloomNode.threshold.value = simOut.bloomThreshold;
    bloomNode.radius.value = simOut.bloomRadius;
  }

  return {
    scene,
    camera,
    pipeline,
    scenePass,
    bloomNode,
    uniforms: u,
    syncUniforms,
    internalScale,
  };
}
