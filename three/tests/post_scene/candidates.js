// Candidate AA + post-AgX upscaler TSL builders for round-2 empirical evaluation in probe.js.
// Zero per-frame GPU allocations; all targets pre-allocated per candidate instance.
import * as THREE from "three/webgpu";
import {
  Break,
  Fn,
  If,
  Loop,
  abs,
  agxToneMapping,
  bool,
  clamp,
  dot,
  float,
  floor,
  fract,
  int,
  ivec2,
  max,
  min,
  sRGBTransferOETF,
  saturate,
  select,
  sin,
  smoothstep,
  sqrt,
  texture,
  textureLoad,
  textureSize,
  uniform,
  uniformArray,
  uv,
  vec2,
  vec3,
  vec4,
} from "three/tsl";
import { applyBlackSafeDither, sanitizeHDR } from "/kit/runtime/post/passes.js";

const _quadMesh = new THREE.QuadMesh();

function candidateDimensions(outputWidth, outputHeight, scale) {
  if (scale >= 1.0) return { width: outputWidth, height: outputHeight };
  return {
    width: Math.max(2, Math.min(outputWidth, Math.round((outputWidth * scale) / 2) * 2)),
    height: Math.max(2, Math.min(outputHeight, Math.round((outputHeight * scale) / 2) * 2)),
  };
}

function makeRT(width, height, { samples = 0, depth = false, name = "cand" } = {}) {
  const rt = new THREE.RenderTarget(width, height, {
    type: THREE.HalfFloatType,
    format: THREE.RGBAFormat,
    depthBuffer: depth,
    stencilBuffer: false,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    wrapS: THREE.ClampToEdgeWrapping,
    wrapT: THREE.ClampToEdgeWrapping,
    generateMipmaps: false,
    samples,
    storeMultisampledColorBuffer: false,
    storeMultisampledDepthBuffer: false,
    storeMultisampledStencilBuffer: false,
  });
  rt.texture.name = name;
  return rt;
}

// Tunable post-AgX FXAA 3.11 (luma read from .a). Supports 6-step or 12-step edge search and
// configurable SUBPIXEL_BLENDING so thin 1-px bright lines on black are not eaten into neighbors.
export function createTunableFxaaMaterial(srcTexNode, invSizeUniform, ditherUniform, opts = {}) {
  const {
    subpixelBlending = 0.25,
    steps12 = true,
    applyDither = false,
    packLumaAlpha = false,
    name = "Cand_FXAA",
  } = opts;

  const steps = steps12
    ? [1.0, 1.0, 1.0, 1.0, 1.0, 1.5, 2.0, 2.0, 2.0, 2.0, 4.0, 8.0]
    : [1.0, 1.5, 2.0, 2.0, 2.0, 4.0];
  const EDGE_STEPS = uniformArray(steps);
  const EDGE_STEP_COUNT = float(steps.length);
  const EDGE_GUESS = float(8.0);
  const CONTRAST_THRESHOLD = float(0.0312);
  const RELATIVE_THRESHOLD = float(0.063);
  const SUBPIXEL_BLENDING = float(subpixelBlending);

  const sampleLuma = (coord) => srcTexNode.sample(coord).a;

  const passFn = Fn(() => {
    const baseUv = uv();
    const center = srcTexNode.sample(baseUv);
    const lM = center.a;

    const lN = sampleLuma(baseUv.add(vec2(0.0, invSizeUniform.y.negate())));
    const lS = sampleLuma(baseUv.add(vec2(0.0, invSizeUniform.y)));
    const lE = sampleLuma(baseUv.add(vec2(invSizeUniform.x, 0.0)));
    const lW = sampleLuma(baseUv.add(vec2(invSizeUniform.x.negate(), 0.0)));

    const highest = max(lM, max(max(lN, lS), max(lE, lW)));
    const lowest = min(lM, min(min(lN, lS), min(lE, lW)));
    const contrast = highest.sub(lowest);
    const threshold = max(CONTRAST_THRESHOLD, RELATIVE_THRESHOLD.mul(highest));

    const outRgb = center.rgb.toVar();

    If(contrast.greaterThanEqual(threshold), () => {
      const lNE = sampleLuma(baseUv.add(vec2(invSizeUniform.x, invSizeUniform.y.negate())));
      const lNW = sampleLuma(baseUv.add(vec2(invSizeUniform.x.negate(), invSizeUniform.y.negate())));
      const lSE = sampleLuma(baseUv.add(vec2(invSizeUniform.x, invSizeUniform.y)));
      const lSW = sampleLuma(baseUv.add(vec2(invSizeUniform.x.negate(), invSizeUniform.y)));

      const filterAvg = lN.add(lS).add(lE).add(lW).mul(2.0).add(lNE.add(lNW).add(lSE).add(lSW)).mul(1.0 / 12.0);
      const subFilt = clamp(abs(filterAvg.sub(lM)).div(max(contrast, float(1e-5))), 0.0, 1.0);
      const smoothSub = smoothstep(0.0, 1.0, subFilt);
      const pixelBlend = smoothSub.mul(smoothSub).mul(SUBPIXEL_BLENDING);

      const horiz = abs(lS.add(lN).sub(lM.mul(2.0))).mul(2.0)
        .add(abs(lSE.add(lNE).sub(lE.mul(2.0))))
        .add(abs(lSW.add(lNW).sub(lW.mul(2.0))));
      const vert = abs(lE.add(lW).sub(lM.mul(2.0))).mul(2.0)
        .add(abs(lSE.add(lSW).sub(lS.mul(2.0))))
        .add(abs(lNE.add(lNW).sub(lN.mul(2.0))));
      const isHoriz = horiz.greaterThanEqual(vert);

      const pLuma = select(isHoriz, lS, lE);
      const nLuma = select(isHoriz, lN, lW);
      const pGrad = abs(pLuma.sub(lM));
      const nGrad = abs(nLuma.sub(lM));

      const pixelStep = select(isHoriz, invSizeUniform.y, invSizeUniform.x).toVar();
      const oppositeLuma = float().toVar();
      const gradient = float().toVar();
      If(pGrad.lessThan(nGrad), () => {
        pixelStep.assign(pixelStep.negate());
        oppositeLuma.assign(nLuma);
        gradient.assign(nGrad);
      }).Else(() => {
        oppositeLuma.assign(pLuma);
        gradient.assign(pGrad);
      });

      const uvEdge = baseUv.toVar();
      const edgeStep = vec2().toVar();
      If(isHoriz, () => {
        uvEdge.y.addAssign(pixelStep.mul(0.5));
        edgeStep.assign(vec2(invSizeUniform.x, 0.0));
      }).Else(() => {
        uvEdge.x.addAssign(pixelStep.mul(0.5));
        edgeStep.assign(vec2(0.0, invSizeUniform.y));
      });

      const edgeLuma = lM.add(oppositeLuma).mul(0.5);
      const gradThresh = gradient.mul(0.25);

      const puv = uvEdge.add(edgeStep.mul(EDGE_STEPS.element(0))).toVar();
      const pDelta = sampleLuma(puv).sub(edgeLuma).toVar();
      const pAtEnd = abs(pDelta).greaterThanEqual(gradThresh).toVar();
      Loop({ start: 1, end: EDGE_STEP_COUNT }, ({ i }) => {
        If(pAtEnd, () => { Break(); });
        puv.addAssign(edgeStep.mul(EDGE_STEPS.element(i)));
        pDelta.assign(sampleLuma(puv).sub(edgeLuma));
        pAtEnd.assign(abs(pDelta).greaterThanEqual(gradThresh));
      });
      If(pAtEnd.not(), () => { puv.addAssign(edgeStep.mul(EDGE_GUESS)); });

      const nuv = uvEdge.sub(edgeStep.mul(EDGE_STEPS.element(0))).toVar();
      const nDelta = sampleLuma(nuv).sub(edgeLuma).toVar();
      const nAtEnd = abs(nDelta).greaterThanEqual(gradThresh).toVar();
      Loop({ start: 1, end: EDGE_STEP_COUNT }, ({ i }) => {
        If(nAtEnd, () => { Break(); });
        nuv.subAssign(edgeStep.mul(EDGE_STEPS.element(i)));
        nDelta.assign(sampleLuma(nuv).sub(edgeLuma));
        nAtEnd.assign(abs(nDelta).greaterThanEqual(gradThresh));
      });
      If(nAtEnd.not(), () => { nuv.subAssign(edgeStep.mul(EDGE_GUESS)); });

      const pDist = select(isHoriz, puv.x.sub(baseUv.x), puv.y.sub(baseUv.y));
      const nDist = select(isHoriz, baseUv.x.sub(nuv.x), baseUv.y.sub(nuv.y));
      const pCloser = pDist.lessThanEqual(nDist);
      const shortest = select(pCloser, pDist, nDist);
      const deltaSign = bool(select(pCloser, pDelta.greaterThanEqual(0.0), nDelta.greaterThanEqual(0.0)));
      const centerSign = lM.sub(edgeLuma).greaterThanEqual(0.0);
      const edgeBlend = select(
        deltaSign.equal(centerSign),
        float(0.0),
        float(0.5).sub(shortest.div(max(pDist.add(nDist), float(1e-6))))
      );

      const finalBlend = max(pixelBlend, edgeBlend);
      const sampleUv = baseUv.toVar();
      If(isHoriz, () => { sampleUv.y.addAssign(pixelStep.mul(finalBlend)); })
        .Else(() => { sampleUv.x.addAssign(pixelStep.mul(finalBlend)); });

      outRgb.assign(srcTexNode.sample(sampleUv).rgb);
    });

    const finalRgb = applyDither ? applyBlackSafeDither(outRgb, ditherUniform) : outRgb;
    const outA = packLumaAlpha ? dot(finalRgb, vec3(0.299, 0.587, 0.114)) : float(1.0);
    return vec4(finalRgb, outA);
  });

  const mat = new THREE.NodeMaterial();
  mat.name = name;
  mat.depthTest = false;
  mat.depthWrite = false;
  mat.fragmentNode = passFn();
  mat.needsUpdate = true;
  return mat;
}

// Clamped integer texel fetch via TextureNode (tracks srcTexNode.value swaps with zero realloc).
function clampedTap(srcTexNode, ifp, maxCoord, dx, dy) {
  const coord = clamp(ifp.add(ivec2(dx, dy)), ivec2(0, 0), maxCoord);
  return textureLoad(srcTexNode, coord).rgb;
}

// Anti-ringing 5-tap bilinear Catmull-Rom + 4 nearest texel min/max clamp.
function evalCatmullRomAR(srcTexNode, targetUV) {
  const iSize = textureSize(srcTexNode);
  const fSize = vec2(iSize);
  const invSize = vec2(1.0).div(fSize);
  const maxCoord = iSize.sub(ivec2(1, 1));

  const pp = targetUV.mul(fSize).sub(0.5);
  const fp = floor(pp);
  const f = fract(pp);
  const f2 = f.mul(f);
  const f3 = f2.mul(f);

  const w0 = f2.sub(f3.mul(0.5)).sub(f.mul(0.5));
  const w1 = f3.mul(1.5).sub(f2.mul(2.5)).add(1.0);
  const w2 = f2.mul(2.0).sub(f3.mul(1.5)).add(f.mul(0.5));
  const w3 = f3.mul(0.5).sub(f2.mul(0.5));

  const w12 = w1.add(w2);
  const off12 = w2.div(max(w12, vec2(1e-5)));

  const texPos1 = fp.add(0.5);
  const tc0 = texPos1.sub(1.0).mul(invSize);
  const tc12 = texPos1.add(off12).mul(invSize);
  const tc3 = texPos1.add(2.0).mul(invSize);

  const c0 = srcTexNode.sample(vec2(tc12.x, tc0.y)).rgb;
  const c1 = srcTexNode.sample(vec2(tc0.x, tc12.y)).rgb;
  const c2 = srcTexNode.sample(vec2(tc12.x, tc12.y)).rgb;
  const c3 = srcTexNode.sample(vec2(tc3.x, tc12.y)).rgb;
  const c4 = srcTexNode.sample(vec2(tc12.x, tc3.y)).rgb;

  const sw0 = w12.x.mul(w0.y);
  const sw1 = w0.x.mul(w12.y);
  const sw2 = w12.x.mul(w12.y);
  const sw3 = w3.x.mul(w12.y);
  const sw4 = w12.x.mul(w3.y);

  const raw = c0.mul(sw0).add(c1.mul(sw1)).add(c2.mul(sw2)).add(c3.mul(sw3)).add(c4.mul(sw4))
    .div(sw0.add(sw1).add(sw2).add(sw3).add(sw4));

  const ifp = ivec2(int(fp.x), int(fp.y));
  const sF = clampedTap(srcTexNode, ifp, maxCoord, 0, 0);
  const sG = clampedTap(srcTexNode, ifp, maxCoord, 1, 0);
  const sJ = clampedTap(srcTexNode, ifp, maxCoord, 0, 1);
  const sK = clampedTap(srcTexNode, ifp, maxCoord, 1, 1);

  const min4 = min(min(sF, sG), min(sJ, sK));
  const max4 = max(max(sF, sG), max(sJ, sK));
  return clamp(raw, min4, max4);
}

// Anti-ringing 12-tap cross Lanczos2 clamped to 4 nearest texels.
function evalLanczos2AR(srcTexNode, targetUV) {
  const iSize = textureSize(srcTexNode);
  const fSize = vec2(iSize);
  const maxCoord = iSize.sub(ivec2(1, 1));

  const pp = targetUV.mul(fSize).sub(0.5);
  const fp = floor(pp);
  const f = fract(pp);
  const ifp = ivec2(int(fp.x), int(fp.y));

  const lanczos1D = (x) => {
    const ax = abs(x);
    const piX = ax.mul(Math.PI);
    const piX2 = ax.mul(Math.PI * 0.5);
    const s = sin(piX).mul(sin(piX2)).div(max(piX.mul(piX2), float(1e-6)));
    return select(ax.lessThan(1e-4), float(1.0), select(ax.greaterThanEqual(2.0), float(0.0), s));
  };

  const wxM1 = lanczos1D(float(-1.0).sub(f.x));
  const wx0 = lanczos1D(f.x.negate());
  const wx1 = lanczos1D(float(1.0).sub(f.x));
  const wx2 = lanczos1D(float(2.0).sub(f.x));

  const wyM1 = lanczos1D(float(-1.0).sub(f.y));
  const wy0 = lanczos1D(f.y.negate());
  const wy1 = lanczos1D(float(1.0).sub(f.y));
  const wy2 = lanczos1D(float(2.0).sub(f.y));

  const sB = clampedTap(srcTexNode, ifp, maxCoord, 0, -1);
  const sC = clampedTap(srcTexNode, ifp, maxCoord, 1, -1);
  const sE = clampedTap(srcTexNode, ifp, maxCoord, -1, 0);
  const sF = clampedTap(srcTexNode, ifp, maxCoord, 0, 0);
  const sG = clampedTap(srcTexNode, ifp, maxCoord, 1, 0);
  const sH = clampedTap(srcTexNode, ifp, maxCoord, 2, 0);
  const sI = clampedTap(srcTexNode, ifp, maxCoord, -1, 1);
  const sJ = clampedTap(srcTexNode, ifp, maxCoord, 0, 1);
  const sK = clampedTap(srcTexNode, ifp, maxCoord, 1, 1);
  const sL = clampedTap(srcTexNode, ifp, maxCoord, 2, 1);
  const sN = clampedTap(srcTexNode, ifp, maxCoord, 0, 2);
  const sO = clampedTap(srcTexNode, ifp, maxCoord, 1, 2);

  const wB = wx0.mul(wyM1), wC = wx1.mul(wyM1);
  const wE = wxM1.mul(wy0), wF = wx0.mul(wy0), wG = wx1.mul(wy0), wH = wx2.mul(wy0);
  const wI = wxM1.mul(wy1), wJ = wx0.mul(wy1), wK = wx1.mul(wy1), wL = wx2.mul(wy1);
  const wN = wx0.mul(wy2), wO = wx1.mul(wy2);

  const sumC = sB.mul(wB).add(sC.mul(wC))
    .add(sE.mul(wE)).add(sF.mul(wF)).add(sG.mul(wG)).add(sH.mul(wH))
    .add(sI.mul(wI)).add(sJ.mul(wJ)).add(sK.mul(wK)).add(sL.mul(wL))
    .add(sN.mul(wN)).add(sO.mul(wO));
  const sumW = wB.add(wC).add(wE).add(wF).add(wG).add(wH).add(wI).add(wJ).add(wK).add(wL).add(wN).add(wO);

  const min4 = min(min(sF, sG), min(sJ, sK));
  const max4 = max(max(sF, sG), max(sJ, sK));
  return clamp(sumC.div(max(sumW, float(1e-5))), min4, max4);
}

// Zero-alloc AMD FSR1 EASU-only (12-tap edge-adaptive directional Lanczos2, clamped to min4/max4, NO RCAS).
function evalEasuOnly(srcTexNode, targetUV) {
  const iSize = textureSize(srcTexNode);
  const fSize = vec2(iSize);
  const maxCoord = iSize.sub(ivec2(1, 1));

  const pp = targetUV.mul(fSize).sub(0.5).toConst();
  const fp = floor(pp).toConst();
  const f = fract(pp).toConst();
  const ifp = ivec2(int(fp.x), int(fp.y)).toConst();

  const sB = clampedTap(srcTexNode, ifp, maxCoord, 0, -1);
  const sC = clampedTap(srcTexNode, ifp, maxCoord, 1, -1);
  const sE = clampedTap(srcTexNode, ifp, maxCoord, -1, 0);
  const sF = clampedTap(srcTexNode, ifp, maxCoord, 0, 0);
  const sG = clampedTap(srcTexNode, ifp, maxCoord, 1, 0);
  const sH = clampedTap(srcTexNode, ifp, maxCoord, 2, 0);
  const sI = clampedTap(srcTexNode, ifp, maxCoord, -1, 1);
  const sJ = clampedTap(srcTexNode, ifp, maxCoord, 0, 1);
  const sK = clampedTap(srcTexNode, ifp, maxCoord, 1, 1);
  const sL = clampedTap(srcTexNode, ifp, maxCoord, 2, 1);
  const sN = clampedTap(srcTexNode, ifp, maxCoord, 0, 2);
  const sO = clampedTap(srcTexNode, ifp, maxCoord, 1, 2);

  const luma = (s) => s.r.mul(0.5).add(s.g).add(s.b.mul(0.5));
  const bL = luma(sB), cL = luma(sC);
  const eL = luma(sE), fL = luma(sF), gL = luma(sG), hL = luma(sH);
  const iL = luma(sI), jL = luma(sJ), kL = luma(sK), lL = luma(sL);
  const nL = luma(sN), oL = luma(sO);

  const accumulateEdge = (dir, len, w, aL, bL_, cL_, dL, eL_) => {
    const dc = dL.sub(cL_).toConst();
    const cb = cL_.sub(bL_).toConst();
    const dirX = dL.sub(bL_).toConst();
    const lenX = max(abs(dc), abs(cb)).toConst();
    const sLenX = saturate(abs(dirX).div(max(lenX, float(1.0 / 65536.0)))).toConst();
    dir.x.addAssign(dirX.mul(w));
    len.addAssign(sLenX.mul(sLenX).mul(w));

    const ec = eL_.sub(cL_).toConst();
    const ca = cL_.sub(aL).toConst();
    const dirY = eL_.sub(aL).toConst();
    const lenY = max(abs(ec), abs(ca)).toConst();
    const sLenY = saturate(abs(dirY).div(max(lenY, float(1.0 / 65536.0)))).toConst();
    dir.y.addAssign(dirY.mul(w));
    len.addAssign(sLenY.mul(sLenY).mul(w));
  };

  const dir = vec2(0.0).toVar();
  const len = float(0.0).toVar();
  const w0 = float(1.0).sub(f.x).mul(float(1.0).sub(f.y)).toConst();
  const w1 = f.x.mul(float(1.0).sub(f.y)).toConst();
  const w2 = float(1.0).sub(f.x).mul(f.y).toConst();
  const w3 = f.x.mul(f.y).toConst();

  accumulateEdge(dir, len, w0, bL, eL, fL, gL, jL);
  accumulateEdge(dir, len, w1, cL, fL, gL, hL, kL);
  accumulateEdge(dir, len, w2, fL, iL, jL, kL, nL);
  accumulateEdge(dir, len, w3, gL, jL, kL, lL, oL);

  const dirSq = dir.x.mul(dir.x).add(dir.y.mul(dir.y)).toConst();
  const zro = dirSq.lessThan(1.0 / 32768.0).toConst();
  const rDirLen = float(1.0).div(sqrt(max(dirSq, float(1.0 / 32768.0)))).toConst();
  dir.x.assign(select(zro, float(1.0), dir.x));
  dir.mulAssign(select(zro, float(1.0), rDirLen));

  len.assign(len.mul(0.5));
  len.mulAssign(len);

  const stretch = dir.x.mul(dir.x).add(dir.y.mul(dir.y)).div(max(abs(dir.x), abs(dir.y))).toConst();
  const len2 = vec2(
    float(1.0).add(stretch.sub(1.0).mul(len)),
    float(1.0).sub(len.mul(0.5))
  ).toConst();
  const lob = float(0.5).add(float(1.0 / 4.0 - 0.04 - 0.5).mul(len)).toConst();
  const clp = float(1.0).div(lob).toConst();

  const aC = vec3(0.0).toVar();
  const aW = float(0.0).toVar();
  const accumulateTap = (offset, col) => {
    const vx = offset.x.mul(dir.x).add(offset.y.mul(dir.y)).toConst();
    const vy = offset.x.mul(dir.y).negate().add(offset.y.mul(dir.x)).toConst();
    const sx = vx.mul(len2.x).toConst();
    const sy = vy.mul(len2.y).toConst();
    const d2 = min(sx.mul(sx).add(sy.mul(sy)), clp).toConst();
    const wB = d2.mul(2.0 / 5.0).sub(1.0).toConst();
    const wA = d2.mul(lob).sub(1.0).toConst();
    const w = wB.mul(wB).mul(25.0 / 16.0).sub(25.0 / 16.0 - 1.0).mul(wA.mul(wA)).toConst();
    aC.addAssign(col.mul(w));
    aW.addAssign(w);
  };

  accumulateTap(vec2(0, -1).sub(f), sB);
  accumulateTap(vec2(1, -1).sub(f), sC);
  accumulateTap(vec2(-1, 0).sub(f), sE);
  accumulateTap(vec2(0, 0).sub(f), sF);
  accumulateTap(vec2(1, 0).sub(f), sG);
  accumulateTap(vec2(2, 0).sub(f), sH);
  accumulateTap(vec2(-1, 1).sub(f), sI);
  accumulateTap(vec2(0, 1).sub(f), sJ);
  accumulateTap(vec2(1, 1).sub(f), sK);
  accumulateTap(vec2(2, 1).sub(f), sL);
  accumulateTap(vec2(0, 2).sub(f), sN);
  accumulateTap(vec2(1, 2).sub(f), sO);

  const min4 = min(min(sF, sG), min(sJ, sK)).toConst();
  const max4 = max(max(sF, sG), max(sJ, sK)).toConst();
  return clamp(aC.div(max(aW, float(1e-5))), min4, max4);
}

export function createPostAgxUpscaleMaterial(kind, srcTexNode, ditherUniform, opts = {}) {
  const { applyDither = false, packLumaAlpha = false, name = `Cand_Up_${kind}` } = opts;
  const passFn = Fn(() => {
    const coord = uv();
    let rgb;
    if (kind === "bilinear") rgb = srcTexNode.sample(coord).rgb;
    else if (kind === "catmullrom_ar") rgb = evalCatmullRomAR(srcTexNode, coord);
    else if (kind === "lanczos2_ar") rgb = evalLanczos2AR(srcTexNode, coord);
    else if (kind === "easu") rgb = evalEasuOnly(srcTexNode, coord);
    else rgb = srcTexNode.sample(coord).rgb;

    const finalRgb = applyDither ? applyBlackSafeDither(rgb, ditherUniform) : rgb;
    const outA = packLumaAlpha ? dot(finalRgb, vec3(0.299, 0.587, 0.114)) : float(1.0);
    return vec4(finalRgb, outA);
  });

  const mat = new THREE.NodeMaterial();
  mat.name = name;
  mat.depthTest = false;
  mat.depthWrite = false;
  mat.fragmentNode = passFn();
  mat.needsUpdate = true;
  return mat;
}

function createTonemapMaterial(sceneTexNode, exposureUniform, { packLumaAlpha = true, name = "Cand_Tonemap" } = {}) {
  const passFn = Fn(() => {
    const hdr = sanitizeHDR(sceneTexNode.sample(uv()).rgb);
    const srgb = sRGBTransferOETF(agxToneMapping(hdr, exposureUniform));
    const outA = packLumaAlpha ? dot(srgb, vec3(0.299, 0.587, 0.114)) : float(1.0);
    return vec4(srgb, outA);
  });
  const mat = new THREE.NodeMaterial();
  mat.name = name;
  mat.depthTest = false;
  mat.depthWrite = false;
  mat.fragmentNode = passFn();
  mat.needsUpdate = true;
  return mat;
}

// Build a complete self-contained candidate pipeline for empirical A/B testing.
export async function createCandidatePipeline(renderer, scene, camera, cfg) {
  const {
    width = 1920,
    height = 1080,
    samples = 4,
    scale = 1.0,
    upscaleSpace = "post_agx", // "linear" | "post_agx"
    upscaler = "easu",         // "bilinear" | "catmullrom_ar" | "lanczos2_ar" | "easu"
    fxaaOrder = "before",      // "none" | "before" | "after"
    fxaaSubpix = 0.25,
    fxaaSteps12 = true,
    dither = false,
  } = cfg;

  const dim = candidateDimensions(width, height, scale);
  const rw = dim.width;
  const rh = dim.height;
  const isScaled = rw !== width || rh !== height;

  const exposureU = uniform(1.0);
  const ditherU = uniform(dither ? 1.0 : 0.0);

  const sceneRT = makeRT(rw, rh, { samples, depth: true, name: `Cand.scene.${scale}.s${samples}` });
  const sceneTexNode = texture(sceneRT.texture);

  const disposables = [sceneRT];
  const passes = [];

  if (upscaleSpace === "linear") {
    // Round 1 order: bilinear linear-HDR upscale + AgX into 1080p tonemapRT, then optional 1080p FXAA -> canvas.
    if (fxaaOrder === "none") {
      const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: false, name: "Cand_LinTM_Canvas" });
      disposables.push(tmMat);
      passes.push({ rt: null, mat: tmMat, toCanvas: true });
    } else {
      const tmRT = makeRT(width, height, { name: "Cand.linTM" });
      const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: true, name: "Cand_LinTM" });
      const fxaaMat = createTunableFxaaMaterial(
        texture(tmRT.texture),
        uniform(new THREE.Vector2(1 / width, 1 / height)),
        ditherU,
        { subpixelBlending: fxaaSubpix, steps12: fxaaSteps12, applyDither: dither, packLumaAlpha: false }
      );
      disposables.push(tmRT, tmMat, fxaaMat);
      passes.push({ rt: tmRT, mat: tmMat, toCanvas: false });
      passes.push({ rt: null, mat: fxaaMat, toCanvas: true });
    }
  } else if (!isScaled) {
    // Native 1.0 post-AgX: Tonemap@1080p -> optional FXAA@1080p -> canvas.
    if (fxaaOrder === "none") {
      const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: false, name: "Cand_PostTM_Canvas" });
      disposables.push(tmMat);
      passes.push({ rt: null, mat: tmMat, toCanvas: true });
    } else {
      const tmRT = makeRT(width, height, { name: "Cand.postTM1080" });
      const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: true, name: "Cand_PostTM1080" });
      const fxaaMat = createTunableFxaaMaterial(
        texture(tmRT.texture),
        uniform(new THREE.Vector2(1 / width, 1 / height)),
        ditherU,
        { subpixelBlending: fxaaSubpix, steps12: fxaaSteps12, applyDither: dither, packLumaAlpha: false }
      );
      disposables.push(tmRT, tmMat, fxaaMat);
      passes.push({ rt: tmRT, mat: tmMat, toCanvas: false });
      passes.push({ rt: null, mat: fxaaMat, toCanvas: true });
    }
  } else if (fxaaOrder === "none") {
    // Render-res AgX -> Post-AgX Upscale straight to canvas.
    const tmRT = makeRT(rw, rh, { name: "Cand.postTMRender" });
    const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: true, name: "Cand_PostTMRender" });
    const upMat = createPostAgxUpscaleMaterial(upscaler, texture(tmRT.texture), ditherU, {
      applyDither: dither,
      packLumaAlpha: false,
    });
    disposables.push(tmRT, tmMat, upMat);
    passes.push({ rt: tmRT, mat: tmMat, toCanvas: false });
    passes.push({ rt: null, mat: upMat, toCanvas: true });
  } else if (fxaaOrder === "before") {
    // AMD FSR1 order: Render-res AgX -> Render-res FXAA -> Post-AgX Upscale (+ Dither) straight to canvas.
    const tmRT = makeRT(rw, rh, { name: "Cand.postTMRender" });
    const aaRT = makeRT(rw, rh, { name: "Cand.aaRender" });
    const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: true, name: "Cand_PostTMRender" });
    const fxaaMat = createTunableFxaaMaterial(
      texture(tmRT.texture),
      uniform(new THREE.Vector2(1 / rw, 1 / rh)),
      ditherU,
      { subpixelBlending: fxaaSubpix, steps12: fxaaSteps12, applyDither: false, packLumaAlpha: false }
    );
    const upMat = createPostAgxUpscaleMaterial(upscaler, texture(aaRT.texture), ditherU, {
      applyDither: dither,
      packLumaAlpha: false,
    });
    disposables.push(tmRT, aaRT, tmMat, fxaaMat, upMat);
    passes.push({ rt: tmRT, mat: tmMat, toCanvas: false });
    passes.push({ rt: aaRT, mat: fxaaMat, toCanvas: false });
    passes.push({ rt: null, mat: upMat, toCanvas: true });
  } else {
    // FXAA after upscale: Render-res AgX -> Post-AgX Upscale (1080p + luma.a) -> Output-res FXAA (+ Dither) -> canvas.
    const tmRT = makeRT(rw, rh, { name: "Cand.postTMRender" });
    const upRT = makeRT(width, height, { name: "Cand.up1080" });
    const tmMat = createTonemapMaterial(sceneTexNode, exposureU, { packLumaAlpha: true, name: "Cand_PostTMRender" });
    const upMat = createPostAgxUpscaleMaterial(upscaler, texture(tmRT.texture), ditherU, {
      applyDither: false,
      packLumaAlpha: true,
    });
    const fxaaMat = createTunableFxaaMaterial(
      texture(upRT.texture),
      uniform(new THREE.Vector2(1 / width, 1 / height)),
      ditherU,
      { subpixelBlending: fxaaSubpix, steps12: fxaaSteps12, applyDither: dither, packLumaAlpha: false }
    );
    disposables.push(tmRT, upRT, tmMat, upMat, fxaaMat);
    passes.push({ rt: tmRT, mat: tmMat, toCanvas: false });
    passes.push({ rt: upRT, mat: upMat, toCanvas: false });
    passes.push({ rt: null, mat: fxaaMat, toCanvas: true });
  }

  renderer.setRenderTarget(sceneRT);
  await renderer.compileAsync(scene, camera);
  renderer.setRenderTarget(null);

  function render() {
    const prevAutoClear = renderer.autoClear;
    const prevTM = renderer.toneMapping;
    const prevCS = renderer.outputColorSpace;

    renderer.setRenderTarget(sceneRT);
    renderer.render(scene, camera);

    renderer.autoClear = false;
    for (let i = 0; i < passes.length; i++) {
      const p = passes[i];
      if (p.toCanvas) {
        renderer.setRenderTarget(null);
        renderer.toneMapping = THREE.NoToneMapping;
        renderer.outputColorSpace = THREE.ColorManagement.workingColorSpace;
        _quadMesh.material = p.mat;
        _quadMesh.render(renderer);
        renderer.toneMapping = prevTM;
        renderer.outputColorSpace = prevCS;
      } else {
        renderer.setRenderTarget(p.rt);
        _quadMesh.material = p.mat;
        _quadMesh.render(renderer);
      }
    }
    renderer.autoClear = prevAutoClear;
  }

  function dispose() {
    for (let i = 0; i < disposables.length; i++) disposables[i].dispose();
  }

  return { render, dispose, sceneRT };
}
