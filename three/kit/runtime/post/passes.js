// Shared TSL post-processing building blocks: IEEE-754 HDR sanitization, black-floor-safe IGN dither,
// optional linear-HDR grade hook, fused bilinear+grade+bloom+AgX+sRGB pass, and fused FXAA 3.11+dither pass.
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
  interleavedGradientNoise,
  luminance,
  max,
  min,
  sRGBTransferOETF,
  screenCoordinate,
  select,
  smoothstep,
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

// Pass B: fused post-AgX perceptual FXAA 3.11 (reading precomputed luma from alpha) +
// black-floor-safe IGN dither + opaque alpha=1 straight to canvas.
export function createFxaaDitherOutputMaterial(tonemapTexNode, invSizeUniform, uniforms) {
  const material = new THREE.NodeMaterial();
  material.name = "KitPost_FxaaDitherOutput";
  material.depthTest = false;
  material.depthWrite = false;

  const EDGE_STEPS = uniformArray([1.0, 1.5, 2.0, 2.0, 2.0, 4.0]);
  const EDGE_STEP_COUNT = float(6);
  const EDGE_GUESS = float(8.0);
  const CONTRAST_THRESHOLD = float(0.0312);
  const RELATIVE_THRESHOLD = float(0.063);
  const SUBPIXEL_BLENDING = float(0.85);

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

      // Subpixel blend factor
      const filterAvg = lN.add(lS).add(lE).add(lW).mul(2.0).add(lNE.add(lNW).add(lSE).add(lSW)).mul(1.0 / 12.0);
      const subFilt = clamp(abs(filterAvg.sub(lM)).div(max(contrast, float(1e-5))), 0.0, 1.0);
      const smoothSub = smoothstep(0.0, 1.0, subFilt);
      const pixelBlend = smoothSub.mul(smoothSub).mul(SUBPIXEL_BLENDING);

      // Edge orientation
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

      outRgb.assign(tonemapTexNode.sample(sampleUv).rgb);
    });

    const dithered = applyBlackSafeDither(outRgb, uniforms.ditherStrength);
    return vec4(dithered, float(1.0));
  });

  material.fragmentNode = passFn();
  material.needsUpdate = true;
  return material;
}
