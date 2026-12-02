// Production kit post chain: pre-allocated rgba16float HDR scale pool (zero-allocation scaling),
// optional linear-HDR grade, firefly-safe Jimenez 13-tap Karis bloom, fused bilinear upscale +
// AgX + sRGB pass, and fused perceptual FXAA 3.11 + black-floor-safe IGN dither canvas output.
// API: createPost(renderer, scene, camera, settings) -> { render() }.
import * as THREE from "three/webgpu";
import { texture, uniform } from "three/tsl";
import {
  DEFAULT_SCALES,
  createScaler,
  parseScaleConfig,
  scaleDimensions,
} from "./post/scaler.js";
import { createJimenezBloom } from "./post/bloom.js";
import {
  createCompositeTonemapMaterial,
  createFxaaDitherOutputMaterial,
} from "./post/passes.js";
import { createTimingTracker } from "./post/timing.js";

const _drawSize = new THREE.Vector2();
const _quadMesh = new THREE.QuadMesh();

function makeSceneTarget(width, height, scale) {
  const rt = new THREE.RenderTarget(width, height, {
    type: THREE.HalfFloatType,
    format: THREE.RGBAFormat,
    depthBuffer: true,
    stencilBuffer: false,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    wrapS: THREE.ClampToEdgeWrapping,
    wrapT: THREE.ClampToEdgeWrapping,
    generateMipmaps: false,
    samples: 0,
  });
  rt.texture.name = `KitPost.sceneHdr.${scale}`;
  return rt;
}

function makeTonemapTarget(width, height) {
  // Full-output rgba16float preserves >8-bit precision through FXAA into final IGN dither
  // while packing perceptual luma in alpha for zero-cost FXAA neighborhood reads.
  const rt = new THREE.RenderTarget(width, height, {
    type: THREE.HalfFloatType,
    format: THREE.RGBAFormat,
    depthBuffer: false,
    stencilBuffer: false,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    wrapS: THREE.ClampToEdgeWrapping,
    wrapT: THREE.ClampToEdgeWrapping,
    generateMipmaps: false,
    samples: 0,
  });
  rt.texture.name = "KitPost.tonemapSrgbLuma";
  return rt;
}

function finiteOr(v, fallback) {
  return typeof v === "number" && Number.isFinite(v) ? v : fallback;
}

function buildScaleList(cfg) {
  if (cfg.locked) return [cfg.initialScale];
  return DEFAULT_SCALES;
}

export async function createPost(renderer, scene, camera, settings) {
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;

  renderer.getDrawingBufferSize(_drawSize);
  const outputWidth = Math.max(2, _drawSize.width || 1920);
  const outputHeight = Math.max(2, _drawSize.height || 1080);

  const search = typeof location !== "undefined" ? location.search : "";
  const scaleCfg = parseScaleConfig(search);
  const scaleList = buildScaleList(scaleCfg);

  // Pre-allocate every scale slot up front so scale transitions never create GPU textures.
  const pool = scaleList.map((s) => {
    const dim = scaleDimensions(outputWidth, outputHeight, s);
    return { scale: s, width: dim.width, height: dim.height, rt: makeSceneTarget(dim.width, dim.height, s) };
  });
  const tonemapRT = makeTonemapTarget(outputWidth, outputHeight);

  let scaler = null;
  const timing = createTimingTracker(renderer, (sampleMs, isGpu) => {
    if (!scaler) return;
    if (!isGpu && timing.telemetry.timestampSupported) return;
    scaler.update(sampleMs);
    syncActiveSlot();
  });

  scaler = createScaler({
    locked: scaleCfg.locked,
    initialScale: scaleCfg.initialScale,
    scales: scaleList,
    metric: timing.timestampSupported ? "gpu" : "frame",
    budgetMs: scaleCfg.budgetMs ?? undefined,
  });

  timing.telemetry.scaleLocked = scaler.locked;
  timing.telemetry.scale = scaler.scale;

  let activeIndex = scaler.index;
  const uniforms = {
    exposure: uniform(finiteOr(settings.exposure, 1.0)),
    bloomStrength: uniform(finiteOr(settings.bloom?.strength, 0.0)),
    bloomThreshold: uniform(finiteOr(settings.bloom?.threshold, 1.0)),
    ditherStrength: uniform(1.0),
  };
  const invOutputSize = uniform(new THREE.Vector2(1 / outputWidth, 1 / outputHeight));

  const sceneTexNode = texture(pool[activeIndex].rt.texture);
  const tonemapTexNode = texture(tonemapRT.texture);
  let activeGradeFn = typeof settings.grade === "function" ? settings.grade : null;

  const bloom = createJimenezBloom(outputWidth, outputHeight, sceneTexNode, uniforms, activeGradeFn);
  let compositeMaterial = createCompositeTonemapMaterial(sceneTexNode, bloom.outputTextureNode, uniforms, activeGradeFn);
  const fxaaOutputMaterial = createFxaaDitherOutputMaterial(tonemapTexNode, invOutputSize, uniforms);

  function syncActiveSlot() {
    const nextIdx = scaler.index;
    timing.telemetry.scale = scaler.scale;
    timing.telemetry.scaleLocked = scaler.locked;
    if (nextIdx === activeIndex) return;
    activeIndex = nextIdx;
    sceneTexNode.value = pool[activeIndex].rt.texture;
  }

  function renderOnce(forceBloom) {
    const now = typeof performance !== "undefined" ? performance.now() : 0;
    timing.beginFrame(now);

    // Refresh scalar uniforms in place (zero allocations, zero shader recompiles).
    const bloomCfg = settings.bloom;
    const strength = Math.max(0, finiteOr(bloomCfg?.strength, 0));
    const radius = Math.min(1, Math.max(0, finiteOr(bloomCfg?.radius, 0.5)));
    const threshold = Math.max(0, finiteOr(bloomCfg?.threshold, 1.0));
    uniforms.exposure.value = Math.max(0, finiteOr(settings.exposure, 1.0));
    uniforms.bloomStrength.value = strength;
    uniforms.bloomThreshold.value = threshold;

    // Only rebuild grade shader if the scene swaps the grade function identity itself.
    const nextGrade = typeof settings.grade === "function" ? settings.grade : null;
    if (nextGrade !== activeGradeFn) {
      activeGradeFn = nextGrade;
      bloom.rebuildGrade(activeGradeFn);
      compositeMaterial.dispose();
      compositeMaterial = createCompositeTonemapMaterial(sceneTexNode, bloom.outputTextureNode, uniforms, activeGradeFn);
    }

    const slot = pool[activeIndex];
    const prevToneMapping = renderer.toneMapping;
    const prevColorSpace = renderer.outputColorSpace;

    // 1. Scene pass into pre-allocated linear HDR target (0x MSAA; AA runs post-AgX in perceptual space).
    timing.markPassStart("scene");
    renderer.setRenderTarget(slot.rt);
    renderer.render(scene, camera);
    timing.markPassEnd("scene");

    // 2. Firefly-safe Jimenez mip bloom (skipped completely when bloom.strength <= 0).
    if (forceBloom || strength > 0) {
      timing.markPassStart("bloom");
      bloom.render(renderer, slot.width, slot.height, radius, forceBloom);
      timing.markPassEnd("bloom");
    }

    // 3. Fused bilinear upscale + sanitize + grade + bloom add + single AgX + sRGB into tonemapRT.
    const prevAutoClear = renderer.autoClear;
    renderer.autoClear = false;
    timing.markPassStart("aa");
    renderer.setRenderTarget(tonemapRT);
    _quadMesh.material = compositeMaterial;
    _quadMesh.render(renderer);
    timing.markPassEnd("aa");

    // 4. Fused post-AgX FXAA 3.11 + black-floor-safe IGN dither + opaque alpha=1 straight to canvas.
    // Disabling renderer toneMapping/sRGB around the quad avoids Three's hidden framebuffer pass.
    timing.markPassStart("output");
    renderer.setRenderTarget(null);
    renderer.toneMapping = THREE.NoToneMapping;
    renderer.outputColorSpace = THREE.ColorManagement.workingColorSpace;
    _quadMesh.material = fxaaOutputMaterial;
    _quadMesh.render(renderer);
    renderer.toneMapping = prevToneMapping;
    renderer.outputColorSpace = prevColorSpace;
    renderer.autoClear = prevAutoClear;
    timing.markPassEnd("output");

    timing.endFrame();
  }

  // Precompile scene against HDR target and pre-warm every scale slot, bloom pass,
  // composite pass, FXAA output pass, and timestamp query pool so runtime transitions allocate zero GPU objects.
  renderer.setRenderTarget(pool[activeIndex].rt);
  await renderer.compileAsync(scene, camera);
  renderer.setRenderTarget(null);

  const savedStrength = uniforms.bloomStrength.value;
  for (let i = 0; i < pool.length; i++) {
    activeIndex = i;
    sceneTexNode.value = pool[i].rt.texture;
    renderOnce(i === 0);
  }
  activeIndex = scaler.index;
  sceneTexNode.value = pool[activeIndex].rt.texture;
  uniforms.bloomStrength.value = savedStrength;
  await timing.resolveNow();

  // Expose read-only telemetry properties on settings for the control page.
  Object.defineProperty(settings, "scale", {
    enumerable: true,
    configurable: true,
    get() { return scaler.scale; },
  });
  Object.defineProperty(settings, "gpu", {
    enumerable: true,
    configurable: true,
    get() { return timing.telemetry; },
  });

  function render() {
    syncActiveSlot();
    renderOnce(false);
  }

  function setScale(nextScale, lock = false) {
    if (lock) scaler.setLocked(true);
    scaler.forceScale(nextScale);
    syncActiveSlot();
    return scaler.scale;
  }

  function setLocked(locked) {
    scaler.setLocked(locked);
    syncActiveSlot();
  }

  function setBudgetMs(nextBudgetMs) {
    scaler.setBudgetMs(nextBudgetMs, timing.timestampSupported ? "gpu" : "frame");
  }

  function setDitherEnabled(enabled) {
    uniforms.ditherStrength.value = enabled ? 1.0 : 0.0;
  }

  function dispose() {
    for (let i = 0; i < pool.length; i++) pool[i].rt.dispose();
    tonemapRT.dispose();
    bloom.dispose();
    compositeMaterial.dispose();
    fxaaOutputMaterial.dispose();
  }

  return {
    render,
    setScale,
    setLocked,
    setBudgetMs,
    setDitherEnabled,
    getTelemetry: () => timing.telemetry,
    resolveTimestampsNow: () => timing.resolveNow(),
    get scaler() { return scaler; },
    get pool() { return pool; },
    dispose,
  };
}
