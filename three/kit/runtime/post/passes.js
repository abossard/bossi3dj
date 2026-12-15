// Shared TSL post-processing building blocks: IEEE-754 HDR sanitization, black-floor-safe IGN dither,
// optional linear-HDR grade hook, render-res composite+AgX+sRGB pass, 12-step perceptual FXAA 3.11,
// and fused anti-ringing 5-tap Catmull-Rom + IGN dither canvas output.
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
  floatBitsToUint,
  floor,
  fract,
  int,
  interleavedGradientNoise,
  ivec2,
  luminance,
  max,
  min,
  sRGBTransferOETF,
  screenCoordinate,
  select,
  smoothstep,
  textureLoad,
  textureSize,
  uint,
  uniformArray,
  uv,
  vec2,
  vec3,
  vec4,
} from "three/tsl";

export const MAX_FINITE_HALF = 65504.0;
const EXP_MASK = 0x7f800000;
const SIGN_MASK = 0x80000000;

// Bit-exact IEEE-754 check immune to GPU fast-math: replaces NaN, +Inf, -Inf and negatives with 0.
const sanitizeChannel = Fn(([x]) => {
  const bits = floatBitsToUint(x);
  const finite = bits.bitAnd(uint(EXP_MASK)).notEqual(uint(EXP_MASK));
  const nonNeg = bits.bitAnd(uint(SIGN_MASK)).equal(uint(0));
  return finite.and(nonNeg).select(min(x, float(MAX_FINITE_HALF)), float(0.0));
});

export const sanitizeHDR = Fn(([c]) =>
  vec3(sanitizeChannel(c.r), sanitizeChannel(c.g), sanitizeChannel(c.b))
);

// Chromaticity-preserving firefly clamp so extreme 1 px peaks cannot blow out bloom energy.
export const clampFireflyHDR = Fn(([c, maxLuma]) => {
  const safe = sanitizeHDR(c);
  const luma = max(max(safe.r, safe.g), safe.b);
  const scale = luma.greaterThan(maxLuma).select(maxLuma.div(max(luma, float(1e-5))), float(1.0));
  return safe.mul(scale);
});

// Soft-knee quadratic luminance threshold in linear HDR. Exact 0 stays 0.
export const softThresholdHDR = Fn(([c, threshold]) => {
  const safe = sanitizeHDR(c);
  const luma = luminance(safe);
  const knee = max(threshold.mul(0.5), float(0.05));
  const soft = luma.sub(threshold).add(knee).clamp(float(0.0), knee.mul(2.0));
  const softCurve = soft.mul(soft).div(knee.mul(4.0).add(1e-5));
  const contrib = max(softCurve, luma.sub(threshold)).div(max(luma, float(1e-5)));
  return luma.greaterThan(0.0).select(safe.mul(max(contrib, float(0.0))), vec3(0.0));
});

// Applies +-0.5/255 IGN dither before 8-bit quantization while leaving exact 0 channels untouched
// so pure black (0, 0, 0) remains exact 0 for Magic luma-key and additive compositing.
const ditherChannel = Fn(([x, delta]) =>
  x.greaterThan(0.0).select(x.add(delta).clamp(float(0.0), float(1.0)), float(0.0))
);

export const applyBlackSafeDither = Fn(([srgb, strength]) => {
  const ign = interleavedGradientNoise(screenCoordinate.xy).sub(0.5).div(255.0).mul(strength);
  return vec3(
    ditherChannel(srgb.r, ign),
    ditherChannel(srgb.g, ign),
    ditherChannel(srgb.b, ign)
  );
});

export function applyGradeNode(hdrRgb, gradeFn) {
  if (typeof gradeFn !== "function") return hdrRgb;
  const graded = gradeFn(hdrRgb);
  if (!graded) return hdrRgb;
  return sanitizeHDR(graded.rgb ?? graded);
}

// Pass A: fused bilinear upscale (exact 1:1 at scale 1.0) + sanitize + grade + optional bloom +
// single AgX tone map + sRGB OETF, packing perceptual luma in alpha for zero-cost FXAA reads.
export function createCompositeTonemapMaterial(sceneTexNode, bloomTexNode, uniforms, gradeFn = null) {
  const material = new THREE.NodeMaterial();
  material.name = "KitPost_CompositeAgX";
  material.depthTest = false;
  material.depthWrite = false;

  const passFn = Fn(() => {
    const coord = uv();
    const rawScene = sceneTexNode.sample(coord).rgb;
    let hdr = sanitizeHDR(rawScene);
    hdr = applyGradeNode(hdr, gradeFn);

    const bloomOn = uniforms.bloomStrength.greaterThan(0.0);
    const bloomSample = bloomOn.select(
      sanitizeHDR(bloomTexNode.sample(coord).rgb).mul(uniforms.bloomStrength),
      vec3(0.0)
    );
    const combined = hdr.add(bloomSample);

    const mapped = agxToneMapping(combined, uniforms.exposure);
    const srgb = sRGBTransferOETF(mapped);
    const luma = dot(srgb, vec3(0.299, 0.587, 0.114));
    return vec4(srgb, luma);
  });

  material.fragmentNode = passFn();
  material.needsUpdate = true;
  return material;
}

// Pass B: post-AgX perceptual FXAA 3.11 (12-step edge search reading precomputed luma from alpha).
// When applyDither=true (native scale 1.0 canvas output), fuses black-floor-safe IGN dither + alpha=1.
// When applyDither=false (render-res pre-upscale AA at scale < 1.0), outputs clean rgba16float for upscaling.
export function createFxaaDitherOutputMaterial(tonemapTexNode, invSizeUniform, uniforms, options = {}) {
  const {
    subpixelBlending = 0.0,
    applyDither = true,
    name = applyDither ? "KitPost_FxaaDitherOutput" : "KitPost_FxaaRender",
  } = options;

  const material = new THREE.NodeMaterial();
  material.name = name;
  material.depthTest = false;
  material.depthWrite = false;

  // FXAA 3.11 quality preset 29/39: 12-step edge search resolves shallow-angle staircases up to 28+ px.
  const EDGE_STEPS = uniformArray([1.0, 1.0, 1.0, 1.0, 1.0, 1.5, 2.0, 2.0, 2.0, 2.0, 4.0, 8.0]);
  const EDGE_STEP_COUNT = float(12);
  const EDGE_GUESS = float(8.0);
  const CONTRAST_THRESHOLD = float(0.0312);
  const RELATIVE_THRESHOLD = float(0.063);
  const SUBPIXEL_BLENDING = float(subpixelBlending);

  const sampleLuma = (coord) => tonemapTexNode.sample(coord).a;

  const passFn = Fn(() => {
    const baseUv = uv();
    const center = tonemapTexNode.sample(baseUv);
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

      let pixelBlend = float(0.0);
      if (subpixelBlending > 0) {
        const filterAvg = lN.add(lS).add(lE).add(lW).mul(2.0).add(lNE.add(lNW).add(lSE).add(lSW)).mul(1.0 / 12.0);
        const subFilt = clamp(abs(filterAvg.sub(lM)).div(max(contrast, float(1e-5))), 0.0, 1.0);
        const smoothSub = smoothstep(0.0, 1.0, subFilt);
        pixelBlend = smoothSub.mul(smoothSub).mul(SUBPIXEL_BLENDING);
      }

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

      const finalBlend = subpixelBlending > 0 ? max(pixelBlend, edgeBlend) : edgeBlend;
      const sampleUv = baseUv.toVar();
      If(isHoriz, () => { sampleUv.y.addAssign(pixelStep.mul(finalBlend)); })
        .Else(() => { sampleUv.x.addAssign(pixelStep.mul(finalBlend)); });

      outRgb.assign(tonemapTexNode.sample(sampleUv).rgb);
    });

    const finalRgb = applyDither ? applyBlackSafeDither(outRgb, uniforms.ditherStrength) : outRgb;
    return vec4(finalRgb, float(1.0));
  });

  material.fragmentNode = passFn();
  material.needsUpdate = true;
  return material;
}

// Pass C (scale < 1.0 only): fused post-AgX anti-ringing 5-tap bilinear Catmull-Rom upscale +
// 4-texel local min/max clamp (zero overshoot, exact black preservation) + black-safe IGN dither -> canvas.
export function createCatmullRomDitherOutputMaterial(srcTexNode, uniforms) {
  const material = new THREE.NodeMaterial();
  material.name = "KitPost_CatmullRomDitherOutput";
  material.depthTest = false;
  material.depthWrite = false;

  const clampedLoad = (ifp, maxCoord, dx, dy) =>
    textureLoad(srcTexNode, clamp(ifp.add(ivec2(dx, dy)), ivec2(0, 0), maxCoord)).rgb;

  const passFn = Fn(() => {
    const targetUV = uv();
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
    const sF = clampedLoad(ifp, maxCoord, 0, 0);
    const sG = clampedLoad(ifp, maxCoord, 1, 0);
    const sJ = clampedLoad(ifp, maxCoord, 0, 1);
    const sK = clampedLoad(ifp, maxCoord, 1, 1);

    const min4 = min(min(sF, sG), min(sJ, sK));
    const max4 = max(max(sF, sG), max(sJ, sK));
    const upscaled = clamp(raw, min4, max4);

    const dithered = applyBlackSafeDither(upscaled, uniforms.ditherStrength);
    return vec4(dithered, float(1.0));
  });

  material.fragmentNode = passFn();
  material.needsUpdate = true;
  return material;
}
