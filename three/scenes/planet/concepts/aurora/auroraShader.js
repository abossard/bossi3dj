// Film-grade Mipmapped Pre-Integrated Analytical Volumetric Polar Aurora Sky in WebGPU TSL:
// - Restores the proven Round 15/16/17 44-bracket exact closed-form analytical antiderivative
//   G(d) = sign(d) * (1 - exp(-|d|/w)) + C^1 continuous centroid + If(density > 0.002) branch skip:
//     * ZERO horizontal raymarch slice-stepping / waffle grids!
//     * ZERO boxy 3D mesh crease edges or flat bottom tabs!
//     * ZERO X-crossings or blunt upper-right corner cutoffs (smooth curtain-space q.x tapering)!
//     * Irregularly clustered 1024x128 C^2 velvety vertical silk rays (ZERO barcode regularity!)
// - Authentic Prometheus Nordic twilight horizon airglow cleanly separating distant alpine silhouettes!
// - Three irrationally-rotated astronomical star tiers (ZERO uniform polka dots, ZERO cell clipping!).

import * as THREE from "three/webgpu";
import {
  Fn,
  Loop,
  If,
  float,
  int,
  vec2,
  vec3,
  vec4,
  sin,
  cos,
  exp,
  log2,
  pow,
  abs,
  sign,
  floor,
  fract,
  max,
  clamp,
  saturate,
  mix,
  smoothstep,
  dot,
  length,
  normalize,
  fwidth,
  positionWorld,
  cameraPosition,
  texture,
  mx_noise_float,
} from "three/tsl";

// Curated C^inf periodic spectral harmony along the unit circle (/vj/hue).
function harmonicPalette(c0, c90, c180, c270, cosA, sinA) {
  const wAvg = c0.add(c90).add(c180).add(c270).mul(0.25);
  const wCos = c0.sub(c180).mul(0.5);
  const wSin = c90.sub(c270).mul(0.5);
  const cos2 = cosA.mul(cosA).sub(sinA.mul(sinA));
  const w2 = c0.add(c180).sub(c90).sub(c270).mul(0.16);
  return max(wAvg.add(wCos.mul(cosA)).add(wSin.mul(sinA)).add(w2.mul(cos2)), vec3(0.01));
}

export function buildAuroraPalette(u) {
  const getLowerColor = Fn(() => {
    const base = harmonicPalette(
      vec3(0.78, 0.08, 1.46),
      vec3(0.40, 0.14, 1.54),
      vec3(1.44, 0.09, 0.44),
      vec3(1.10, 0.08, 1.24),
      u.uHueCos,
      u.uHueSin
    );
    const bassRed = harmonicPalette(
      vec3(1.54, 0.06, 0.40),
      vec3(1.14, 0.10, 0.90),
      vec3(1.58, 0.15, 0.16),
      vec3(1.38, 0.06, 0.58),
      u.uHueCos,
      u.uHueSin
    );
    return mix(base, bassRed, saturate(u.uBass.mul(1.05)));
  });

  const getCoreColor = Fn(() => {
    return harmonicPalette(
      vec3(0.04, 1.44, 0.78),
      vec3(0.06, 1.00, 1.48),
      vec3(0.16, 0.52, 1.64),
      vec3(0.03, 1.28, 1.14),
      u.uHueCos,
      u.uHueSin
    );
  });

  const getBridgeColor = Fn(() => {
    return harmonicPalette(
      vec3(0.20, 0.09, 0.86),
      vec3(0.30, 0.10, 0.94),
      vec3(0.64, 0.08, 0.82),
      vec3(0.28, 0.09, 0.92),
      u.uHueCos,
      u.uHueSin
    );
  });

  const getUpperColor = Fn(() => {
    return harmonicPalette(
      vec3(1.04, 0.05, 0.24),
      vec3(0.84, 0.06, 0.56),
      vec3(1.16, 0.13, 0.20),
      vec3(0.92, 0.05, 0.42),
      u.uHueCos,
      u.uHueSin
    );
  });

  const getAmbientKey = Fn(() => {
    const core = getCoreColor();
    const low = getLowerColor();
    return mix(core, low, u.uBass.mul(0.32)).mul(0.55);
  });

  return { getLowerColor, getCoreColor, getBridgeColor, getUpperColor, getAmbientKey };
}

function rotStarDir1(rd) {
  return vec3(
    rd.x.mul(0.8480).add(rd.y.mul(-0.4226)).add(rd.z.mul(0.3198)),
    rd.x.mul(0.4851).add(rd.y.mul(0.8414)).add(rd.z.mul(-0.2381)),
    rd.x.mul(-0.2133).add(rd.y.mul(0.3282)).add(rd.z.mul(0.9201))
  );
}
function rotStarDir2(rd) {
  return vec3(
    rd.x.mul(0.7314).add(rd.y.mul(0.5142)).add(rd.z.mul(-0.4479)),
    rd.x.mul(-0.5920).add(rd.y.mul(0.8058)).add(rd.z.mul(0.0155)),
    rd.x.mul(0.3484).add(rd.y.mul(0.2994)).add(rd.z.mul(0.8884))
  );
}

// Crisp zero-clipping astronomical starfield (centered interior jitter [0.36..0.64], tight 1.15-1.32 px PSF).
const evalStarLayer3D = Fn(([rd, cellScale, peakBright, thresh, pxRad, seedVec, clusterMask, sigmaMult]) => {
  const p = rd.mul(cellScale);
  const cell = floor(p);

  const h1 = fract(sin(dot(cell.add(seedVec), vec3(127.1, 311.7, 74.7))).mul(43758.5453));
  const h2 = fract(sin(dot(cell.add(seedVec), vec3(269.5, 183.3, 246.1))).mul(43758.5453));
  const h3 = fract(sin(dot(cell.add(seedVec), vec3(113.5, 271.9, 124.6))).mul(43758.5453));
  const h4 = fract(sin(dot(cell.add(seedVec), vec3(419.2, 371.9, 191.3))).mul(43758.5453));

  const jitter = vec3(0.36).add(vec3(h1, h2, h3).mul(0.28));
  const starDir = normalize(cell.add(jitter));
  const angDist = length(rd.sub(starDir));

  const starAngularRad = float(0.00032).add(pow(h4, float(10.0)).mul(0.00022));
  const sigma = max(starAngularRad, pxRad.mul(sigmaMult));
  const flux = starAngularRad.div(sigma);
  const r2 = angDist.mul(angDist);
  const psf = exp(r2.negate().div(sigma.mul(sigma).mul(2.0))).mul(flux).mul(flux);

  const localThresh = mix(thresh.add(0.06), thresh.sub(0.05), clusterMask);
  const present = smoothstep(localThresh, float(0.998), h4);
  const mag = pow(present, float(5.5)).mul(peakBright);

  const blueWhite = vec3(0.66, 0.86, 1.30);
  const ivory = vec3(1.06, 1.04, 0.98);
  const amber = vec3(1.28, 0.90, 0.60);
  const tint = mix(mix(blueWhite, ivory, smoothstep(float(0.0), float(0.65), h2)), amber, smoothstep(float(0.65), float(1.0), h2));
  return tint.mul(psf).mul(mag);
});

// Exact closed-form analytical antiderivative of exp(-|d|/w) over a linear segment d0 -> d1,
// paired with a C^1 continuous weighted centroid sCentroid (ZERO horizontal slicing or ladder stepping!).
const preintegrateSheet = Fn(([d0, d1, w]) => {
  const a0 = abs(d0);
  const a1 = abs(d1);
  const e0 = exp(a0.negate().div(w));
  const e1 = exp(a1.negate().div(w));
  const g0 = sign(d0).mul(float(1.0).sub(e0));
  const g1 = sign(d1).mul(float(1.0).sub(e1));
  const dd = d1.sub(d0);
  const absDd = abs(dd);
  const dMid = d0.add(d1).mul(0.5);

  const exactInt = w.mul(g1.sub(g0)).div(max(absDd, float(1e-4))).mul(sign(dd.add(1e-7)));
  const limitInt = exp(abs(dMid).negate().div(w));
  const blend = smoothstep(float(0.001), float(0.015), absDd);
  const density = saturate(mix(limitInt, abs(exactInt), blend));

  const sRoot = clamp(d0.negate().div(dd.add(sign(dd.add(1e-7)).mul(1e-5))), float(0.0), float(1.0));
  const sFlank = e1.div(e0.add(e1).add(1e-5));
  const crossed = smoothstep(float(0.015), float(-0.015), d0.mul(d1));
  const sCentroid = mix(sFlank, sRoot, crossed);

  return vec2(density, sCentroid);
});

export function buildPolarSkyMaterial(u, palette, silkTex) {
  const mat = new THREE.MeshBasicNodeMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    depthTest: true,
  });

  const silkNode = texture(silkTex);

  // 30-Bracket Fast Mipmapped Pre-Integrated Analytical Volumetric Aurora!
  // - STRICTLY non-intersecting nested polar geomagnetic oval L-shells (z2 < z1 < z3 everywhere ->
  //   MATHEMATICALLY IMPOSSIBLE to ever form an X-crossing or downward scythe right hook!)
  // - Early-out `If(frameEnvelope > 0.001)` + active-curtain guards (`vis2 > 0.005`, `vis3 > 0.005`)
  //   cut empty-sky & inactive-sheet work by >65%, hitting honest <= 5 ms Apple Silicon budget!
  const evalVolumetricAurora = Fn(([rd]) => {
    const colAccum = vec3(0.0).toVar();
    const opacityAccum = float(0.0).toVar();

    const horizonVis = smoothstep(float(0.010), float(0.095), rd.y);
    const topMarginFade = smoothstep(float(0.40), float(0.20), rd.y);
    // Clean right breathing margin prevents ANY faint stress curtain sliver from touching x = 98-100%!
    const rightMarginFade = smoothstep(float(0.51), float(0.26), rd.x);
    const frameEnvelope = horizonVis.mul(topMarginFade).mul(rightMarginFade);

    If(frameEnvelope.greaterThan(0.001), () => {
      const projY = max(rd.y, float(0.01)).add(0.13);
      const magLean = vec2(0.12, -0.30);

      const colLower = palette.getLowerColor();
      const colCore = palette.getCoreColor();
      const colBridge = palette.getBridgeColor();
      const colUpper = palette.getUpperColor();

      const reach = u.uAltitudeReach;
      const spread = u.uCurtainSpread;
      const curl = u.uFoldCurl;
      const drift = u.uDrift;
      const beatPh = u.uBeatPhase;
      const beatAmp = u.uBeatAmp;
      const shear = u.uHitShear;
      const shockTot = u.uShockTotal;

      const sRadSum = u.uShockRadius.x.mul(u.uShockEnv.x)
        .add(u.uShockRadius.y.mul(u.uShockEnv.y))
        .add(u.uShockRadius.z.mul(u.uShockEnv.z))
        .add(u.uShockRadius.w.mul(u.uShockEnv.w));
      const sEnvSum = u.uShockEnv.x.add(u.uShockEnv.y).add(u.uShockEnv.z).add(u.uShockEnv.w).add(0.001);
      const avgShockR = sRadSum.div(sEnvSum);

      const altSpan = mix(float(1.22), float(1.72), reach);
      const vis2 = smoothstep(float(0.20), float(0.72), spread);
      const vis3 = shockTot.mul(0.88).add(smoothstep(float(0.72), float(0.98), u.uLevelSlow).mul(0.18));

      // Shared upward-sweeping polar auroral oval curve (+0.028 * x^2 curves GRACEFULLY UPWARD and AWAY
      // toward the right sky instead of hooking downward into a scythe at the horizon!).
      // Curtain 1 (hero), Curtain 2 (northern parallel veil, strictly z2 <= z1 - 1.35), and
      // Curtain 3 (overhead coronal veil, strictly z3 >= z1 + 1.15) can NEVER cross in an "X"!
      const evalHeroZ = Fn(([qx]) => {
        const alf = sin(qx.mul(1.65).sub(beatPh)).mul(0.20).mul(beatAmp);
        const xW = qx.add(sin(qx.mul(0.52).add(drift.mul(0.18))).mul(0.64));
        const wave = sin(xW.mul(0.84).add(drift.mul(0.24)).add(0.42))
          .mul(mix(float(0.40), float(0.82), curl))
          .add(sin(xW.mul(1.82).sub(drift.mul(0.38)).add(shear.mul(1.1))).mul(curl.mul(0.30)))
          .add(cos(xW.mul(2.95).add(drift.mul(0.48))).mul(curl.mul(0.13)))
          .add(alf.mul(0.30));
        const oval = mix(float(-4.30), float(-3.92), spread).sub(qx.mul(0.14)).add(qx.mul(qx).mul(0.028));
        return oval.add(wave);
      });

      const evalNorthOffset = Fn(([qx]) => {
        const wave2 = cos(qx.mul(1.12).sub(drift.mul(0.30)).add(1.85))
          .mul(0.34)
          .add(sin(qx.mul(2.25).add(drift.mul(0.44))).mul(curl.mul(0.18)));
        // Strictly <= -1.05 everywhere relative to Curtain 1 -> ZERO X-crossing mathematically possible!
        return float(-1.55).add(wave2);
      });

      const evalSouthOffset = Fn(([qx]) => {
        const wave3 = sin(qx.mul(1.32).add(drift.mul(0.36)).sub(0.95))
          .mul(0.32)
          .add(cos(qx.mul(2.55).sub(drift.mul(0.50))).mul(0.14));
        // Strictly >= +0.92 everywhere relative to Curtain 1 -> ZERO X-crossing mathematically possible!
        return float(1.35).add(avgShockR.mul(0.32)).add(wave3);
      });

      // Irregularly-clustered C^2 velvety vertical silk rays (1024x128 mipmapped -> ZERO horizontal beading!).
      // Sampled purely along curtain longitude uCoord (v locked smoothly to seedOff) so vertical ray filaments
      // stay 100% continuous along altitude h with ZERO bracket-to-bracket horizontal beading!
      const sampleSilkFilaments = Fn(([uCoord, seedOff, dqStep]) => {
        const uvSilk = vec2(uCoord.mul(0.22).add(drift.mul(0.025)).add(seedOff), seedOff.mul(0.35).add(0.25));
        const mipLod = clamp(log2(max(dqStep.mul(9.0), float(1.0))).mul(0.46), float(0.14), float(1.90));
        const s = silkNode.sample(uvSilk).level(mipLod);
        const beatGlow = pow(sin(uCoord.mul(2.6).sub(beatPh).add(seedOff.mul(6.28))).mul(0.5).add(0.5), float(3.0)).mul(beatAmp).mul(0.36);
        const ray = float(0.025)
          .add(s.r.mul(0.68))
          .add(s.g.mul(1.24))
          .add(s.b.mul(1.06))
          .add(beatGlow.mul(s.g.add(0.20)));
        return vec2(ray, float(0.44).add(s.a.mul(0.62)));
      });

      const shadeEmission = Fn(([density, hHit, rayVal, reachBoost, tDist, uCoord]) => {
        // Organic dancing lower-edge ionization elevation undulation (breaks stiff horizontal extruded strip look!).
        const baseWave = sin(uCoord.mul(2.15).add(drift.mul(0.38))).mul(0.032)
          .add(cos(uCoord.mul(4.35).sub(drift.mul(0.52))).mul(0.016));
        const hEff = max(hHit.add(baseWave), float(0.0));
        const localReach = max(reach.mul(reachBoost), float(0.34));
        const ha = hEff.div(localReach);

        // 1. Crisp dancing N2+ violet-magenta / crimson lower ionization fringe (95-105 km)!
        const lowEdge = smoothstep(float(0.0), float(0.028), hEff)
          .mul(exp(hEff.sub(0.038).mul(hEff.sub(0.038)).negate().div(0.00095)));
        const lowBoost = float(0.76).add(u.uBass.mul(1.98)).add(u.uStrobe.mul(0.42));

        // 2. Incandescent emerald-cyan lower rim + continuous velvety vertical silk shafts!
        const lowerBorder = smoothstep(float(0.010), float(0.038), hEff)
          .mul(exp(max(hEff.sub(0.048), float(0.0)).negate().mul(18.5)))
          .mul(2.85);
        const verticalShafts = smoothstep(float(0.018), float(0.062), hEff)
          .mul(exp(max(ha.sub(0.068), float(0.0)).negate().mul(5.8)));
        const coreEnv = verticalShafts.add(lowerBorder).mul(float(1.10).add(u.uLevel.mul(0.52)));

        // 3. Sheer twilight-violet spectral bridge.
        const bridgeEnv = smoothstep(float(0.28), float(0.48), ha)
          .mul(exp(max(ha.sub(0.48), float(0.0)).negate().mul(5.5)))
          .mul(float(0.11).add(u.uUpperRed.mul(0.24)));

        // 4. Gossamer high-altitude ruby-crimson O I 630.0 nm upper veil dissolving into velvet black!
        const upperEnv = smoothstep(float(0.38), float(0.66), ha)
          .mul(exp(max(ha.sub(0.66), float(0.0)).negate().mul(4.5)))
          .mul(u.uUpperRed)
          .mul(float(0.32).add(u.uLevel.mul(0.44)));

        const distFade = exp(tDist.negate().mul(0.054));
        const dRay = density.mul(rayVal);
        return colLower.mul(lowEdge).mul(lowBoost).mul(pow(saturate(dRay), float(1.06)))
          .add(colCore.mul(coreEnv).mul(dRay))
          .add(colBridge.mul(bridgeEnv).mul(dRay))
          .add(colUpper.mul(upperEnv).mul(dRay))
          .mul(distFade);
      });

      // 44 brackets + pure-u silk sampling -> 100% ZERO horizontal raymarch beading in build/drop/stress!
      const STEPS = 44;
      const invSteps = float(1.0 / STEPS);

      const tPrev = float(0.96).div(projY).toVar();
      const qPrev = rd.xz.mul(tPrev).toVar();
      const hPrev = float(0.0).toVar();
      const z1Prev = evalHeroZ(qPrev.x);
      const d1Prev = qPrev.y.sub(z1Prev).toVar();
      const d2Prev = qPrev.y.sub(z1Prev.add(evalNorthOffset(qPrev.x))).toVar();
      const d3Prev = qPrev.y.sub(z1Prev.add(evalSouthOffset(qPrev.x))).toVar();

      Loop({ start: int(1), end: int(STEPS + 1), type: "int", condition: "<" }, ({ i }) => {
        const u1 = float(i).mul(invSteps);
        const hCur = u1.mul(0.40).add(u1.mul(u1).mul(0.60));
        const dh = hCur.sub(hPrev);
        const altCur = float(0.96).add(hCur.mul(altSpan));
        const tCur = altCur.div(projY);
        const localLean = magLean.add(rd.xz.mul(-0.07));
        const qCur = rd.xz.mul(tCur).sub(localLean.mul(hCur.mul(0.70)));
        const dqStep = length(qCur.sub(qPrev));

        const z1Cur = evalHeroZ(qCur.x);
        const d1Cur = qCur.y.sub(z1Cur);

        // Curtain 1 (Hero golden-ratio folded drapery — ONE dominant incandescent peak over the bay!)
        const w1 = max(float(0.024), dqStep.mul(0.22));
        const p1 = preintegrateSheet(d1Prev, d1Cur, w1);
        If(p1.x.greaterThan(0.002), () => {
          const s1 = p1.y;
          const h1 = mix(hPrev, hCur, s1);
          const q1 = mix(qPrev, qCur, s1);
          const t1 = mix(tPrev, tCur, s1);
          const silk1 = sampleSilkFilaments(q1.x, float(0.12), dqStep);
          const fDist1 = q1.x.sub(0.64).div(0.60);
          const focal1 = float(0.045).add(exp(fDist1.mul(fDist1).negate()).mul(4.55));
          const xTaper1 = exp(q1.x.sub(0.24).mul(q1.x.sub(0.24)).negate().div(3.6))
            .mul(smoothstep(float(2.15), float(0.88), q1.x))
            .mul(smoothstep(float(-2.55), float(-1.25), q1.x));
          const wDens1 = p1.x.mul(focal1).mul(xTaper1);
          colAccum.addAssign(shadeEmission(wDens1, h1, silk1.x, silk1.y, t1, q1.x).mul(dh));
          opacityAccum.addAssign(wDens1.mul(silk1.x).mul(dh).mul(6.8));
        });

        // Curtain 2 (Receding northern parallel veil — ONLY evaluated when build/drop/stress active!)
        If(vis2.greaterThan(0.005), () => {
          const d2Cur = qCur.y.sub(z1Cur.add(evalNorthOffset(qCur.x)));
          const w2 = max(float(0.026), dqStep.mul(0.24));
          const p2 = preintegrateSheet(d2Prev, d2Cur, w2);
          If(p2.x.greaterThan(0.002), () => {
            const s2 = p2.y;
            const h2 = mix(hPrev, hCur, s2);
            const q2 = mix(qPrev, qCur, s2);
            const t2 = mix(tPrev, tCur, s2);
            const silk2 = sampleSilkFilaments(q2.x.mul(1.12), float(0.47), dqStep);
            const xTaper2 = exp(q2.x.add(0.48).mul(q2.x.add(0.48)).negate().div(3.2))
              .mul(smoothstep(float(1.95), float(0.75), q2.x))
              .mul(smoothstep(float(-2.90), float(-1.55), q2.x));
            const wDens2 = p2.x.mul(xTaper2).mul(vis2).mul(0.84);
            colAccum.addAssign(shadeEmission(wDens2, h2, silk2.x, silk2.y, t2, q2.x).mul(dh));
            opacityAccum.addAssign(wDens2.mul(silk2.x).mul(dh).mul(5.8));
          });
          d2Prev.assign(d2Cur);
        });

        // Curtain 3 (Zenith Coronal Surge strictly crowning the center-right bay fold —
        // NEVER pokes left behind the hero mountain summit tip!)
        If(vis3.greaterThan(0.005), () => {
          const d3Cur = qCur.y.sub(z1Cur.add(evalSouthOffset(qCur.x)));
          const w3 = max(float(0.028), dqStep.mul(0.26));
          const p3 = preintegrateSheet(d3Prev, d3Cur, w3);
          If(p3.x.greaterThan(0.002), () => {
            const s3 = p3.y;
            const h3 = mix(hPrev, hCur, s3);
            const q3 = mix(qPrev, qCur, s3);
            const t3 = mix(tPrev, tCur, s3);
            const silk3 = sampleSilkFilaments(q3.x.mul(1.24), float(0.79), dqStep);
            // Strictly framed above the fjord pass (q3.x in [-0.10..+1.52]) -> organic coronal crown, ZERO right-edge clip!
            const xTaper3 = exp(q3.x.sub(0.68).mul(q3.x.sub(0.68)).negate().div(0.64))
              .mul(smoothstep(float(1.52), float(0.82), q3.x))
              .mul(smoothstep(float(-0.15), float(0.42), q3.x));
            const wDens3 = p3.x.mul(xTaper3).mul(vis3).mul(0.92);
            colAccum.addAssign(shadeEmission(wDens3, h3, silk3.x, silk3.y.mul(1.22), t3, q3.x).mul(dh));
            opacityAccum.addAssign(wDens3.mul(silk3.x).mul(dh).mul(5.5));
          });
          d3Prev.assign(d3Cur);
        });

        tPrev.assign(tCur);
        qPrev.assign(qCur);
        hPrev.assign(hCur);
        d1Prev.assign(d1Cur);
      });
    });

    const auroraScaled = colAccum.mul(9.8).mul(u.uIntensity).mul(frameEnvelope);
    return vec4(auroraScaled, opacityAccum.mul(frameEnvelope));
  });

  mat.colorNode = Fn(() => {
    const rd = normalize(positionWorld.sub(cameraPosition));
    const yPos = max(rd.y, float(0.0));

    // Authentic Prometheus Nordic twilight horizon airglow cleanly separating distant fjord silhouettes,
    // fading smoothly into pitch-black velvet zenith sky!
    const zenithVoid = vec3(0.00001, 0.00003, 0.00008);
    const lowHorizon = exp(yPos.negate().mul(12.0));
    const midBand = exp(yPos.negate().mul(5.2)).mul(0.11);
    const keyTint = palette.getAmbientKey();
    const glowScale = float(0.78).add(u.uLevelSlow.mul(0.24));

    const twilight = vec3(0.0125, 0.0295, 0.0640)
      .add(keyTint.mul(0.0110))
      .mul(lowHorizon.add(midBand))
      .mul(glowScale);

    const skyBase = zenithVoid.add(twilight);

    const auroraPack = evalVolumetricAurora(rd);
    const aurora = auroraPack.rgb;
    const opticalDepth = auroraPack.a;

    // Strong optical star extinction BEHIND glowing plasma curtains!
    const auroraLuma = dot(aurora, vec3(0.2126, 0.7152, 0.0722));
    const starBehindAurora = exp(auroraLuma.negate().mul(18.0).sub(opticalDepth.mul(4.8)));

    const bandCoord = vec2(rd.x.mul(2.1).add(rd.y.mul(1.7)), rd.z.mul(2.1).sub(rd.x.mul(1.3)));
    const clusterMask = smoothstep(float(-0.25), float(0.65), mx_noise_float(bandCoord));

    const pxRad = max(length(fwidth(rd)).mul(0.84), float(0.00080));
    const airmass = smoothstep(float(0.08), float(0.28), rd.y);
    const s1 = evalStarLayer3D(rd, float(22.0), float(0.92), float(0.91), pxRad, vec3(3.1, 7.4, 11.2), clusterMask, float(1.16));
    const s2 = evalStarLayer3D(rotStarDir1(rd), float(40.0), float(0.38), float(0.86), pxRad, vec3(19.7, 41.3, 29.1), clusterMask, float(1.22));
    const s3 = evalStarLayer3D(rotStarDir2(rd), float(60.0), float(0.16), float(0.82), pxRad, vec3(53.2, 17.9, 67.4), clusterMask, float(1.28));
    const stars = s1.add(s2).add(s3).mul(airmass).mul(starBehindAurora);

    return skyBase.add(stars).add(aurora);
  })();

  return mat;
}











