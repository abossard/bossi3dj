// Production kit post chain: pre-allocated memoryless 4x MSAA rgba16float HDR scale pool
// (zero-allocation scaling, floor 0.75), optional linear-HDR grade, firefly-safe Jimenez 13-tap
// Karis bloom, render-res AgX+sRGB+luma composite, 12-step perceptual FXAA 3.11 (before upscale
// when scaled), and fused post-AgX anti-ringing 5-tap Catmull-Rom + black-floor-safe IGN dither.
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
  createCatmullRomDitherOutputMaterial,
  createCompositeTonemapMaterial,
  createFxaaDitherOutputMaterial,
} from "./post/passes.js";
import { createTimingTracker } from "./post/timing.js";

const _drawSize = new THREE.Vector2();
const _quadMesh = new THREE.QuadMesh();

async function probeMsaaSupport(renderer) {
  const backend = renderer.backend;
  const compatibilityMode = Boolean(backend?.compatibilityMode);
  if (backend?.isWebGPUBackend !== true || !backend.device) {
    return {
      samples: 0,
      supported: false,
      transientAttachment: false,
      compatibilityMode,
      fallbackReason: "non-webgpu-backend",
    };
  }

  const device = backend.device;
  // The scene pass depth texture is float32 when the renderer runs a reversed depth buffer (three.js Textures.js).
  const depthFormat = renderer.reversedDepthBuffer === true ? "depth32float" : "depth24plus";
  const hasTransient =
    typeof GPUTextureUsage !== "undefined" &&
    GPUTextureUsage.TRANSIENT_ATTACHMENT !== undefined;

  async function tryProbe(useTransient) {
    const textures = [];
    let syncError = null;
    device.pushErrorScope("validation");
    try {
      const msaaUsage =
        GPUTextureUsage.RENDER_ATTACHMENT |
        (useTransient ? GPUTextureUsage.TRANSIENT_ATTACHMENT : 0);
      const msaaTex = device.createTexture({
        label: "KitPost.probe.msaa4.color",
        size: [4, 4, 1],
        format: "rgba16float",
        sampleCount: 4,
        usage: msaaUsage,
      });
      textures.push(msaaTex);
      const resolveTex = device.createTexture({
        label: "KitPost.probe.msaa4.resolve",
        size: [4, 4, 1],
        format: "rgba16float",
        sampleCount: 1,
        usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING,
      });
      textures.push(resolveTex);
      const depthTex = device.createTexture({
        label: "KitPost.probe.msaa4.depth",
        size: [4, 4, 1],
        format: depthFormat,
        sampleCount: 4,
        usage: msaaUsage,
      });
      textures.push(depthTex);

      const encoder = device.createCommandEncoder({ label: "KitPost.probe.msaa4" });
      const pass = encoder.beginRenderPass({
        colorAttachments: [
          {
            view: msaaTex.createView(),
            resolveTarget: resolveTex.createView(),
            loadOp: "clear",
            storeOp: "discard",
            clearValue: { r: 0, g: 0, b: 0, a: 1 },
          },
        ],
        depthStencilAttachment: {
          view: depthTex.createView(),
          depthLoadOp: "clear",
          depthStoreOp: "discard",
          depthClearValue: 1.0,
        },
      });
      pass.end();
      device.queue.submit([encoder.finish()]);
    } catch (err) {
      syncError = String(err);
    }
    const validationErr = await device.popErrorScope();
    for (let i = 0; i < textures.length; i++) textures[i].destroy();
    const message = syncError || (validationErr ? validationErr.message || String(validationErr) : null);
    return { ok: message === null, error: message };
  }

  if (hasTransient) {
    const transientRes = await tryProbe(true);
    if (transientRes.ok) {
      return {
        samples: 4,
        supported: true,
        transientAttachment: true,
        discardMultisampled: true,
        compatibilityMode,
        fallbackReason: null,
      };
    }
  }

  const standardRes = await tryProbe(false);
  if (standardRes.ok) {
    return {
      samples: 4,
      supported: true,
      transientAttachment: false,
      discardMultisampled: !hasTransient,
      compatibilityMode,
      fallbackReason: null,
    };
  }

  return {
    samples: 0,
    supported: false,
    transientAttachment: false,
    discardMultisampled: false,
    compatibilityMode,
    fallbackReason: standardRes.error || "msaa4-validation-failed",
  };
}

function makeSceneTarget(width, height, scale, samples, discardMultisampled) {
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
    samples,
    resolveColorBuffer: true,
    storeMultisampledColorBuffer: !discardMultisampled,
    storeMultisampledDepthBuffer: !discardMultisampled,
    storeMultisampledStencilBuffer: !discardMultisampled,
  });
  rt.texture.name = `KitPost.sceneHdr.${scale}`;
  return rt;
}

function makeIntermediateTarget(width, height, name) {
  // rgba16float preserves >8-bit sub-LSB precision through FXAA and upscaling into final IGN dither.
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
  rt.texture.name = name;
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

  const msaa = await probeMsaaSupport(renderer);
  const discardMultisampled = msaa.discardMultisampled;

  const search = typeof location !== "undefined" ? location.search : "";
  const scaleCfg = parseScaleConfig(search);
  const scaleList = buildScaleList(scaleCfg);

  // Pre-allocate every scale slot up front so scale transitions never create GPU textures.
  const pool = scaleList.map((s) => {
    const dim = scaleDimensions(outputWidth, outputHeight, s);
    const scaled = dim.width !== outputWidth || dim.height !== outputHeight;
    return {
      scale: s,
      width: dim.width,
      height: dim.height,
      scaled,
      rt: makeSceneTarget(dim.width, dim.height, s, msaa.samples, discardMultisampled),
      tonemapRT: makeIntermediateTarget(dim.width, dim.height, `KitPost.tonemapSrgbLuma.${s}`),
      aaRT: scaled ? makeIntermediateTarget(dim.width, dim.height, `KitPost.aaSrgb.${s}`) : null,
    };
  });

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
  timing.telemetry.msaa = msaa;

  let activeIndex = scaler.index;
  const uniforms = {
    exposure: uniform(finiteOr(settings.exposure, 1.0)),
    bloomStrength: uniform(finiteOr(settings.bloom?.strength, 0.0)),
    bloomThreshold: uniform(finiteOr(settings.bloom?.threshold, 1.0)),
    ditherStrength: uniform(1.0),
  };
  const invRenderSize = uniform(new THREE.Vector2(1 / pool[activeIndex].width, 1 / pool[activeIndex].height));

  const sceneTexNode = texture(pool[activeIndex].rt.texture);
  const tonemapTexNode = texture(pool[activeIndex].tonemapRT.texture);
  const firstScaledSlot = pool.find((slot) => slot.scaled) || null;
  const aaTexNode = firstScaledSlot ? texture(firstScaledSlot.aaRT.texture) : null;
  let activeGradeFn = typeof settings.grade === "function" ? settings.grade : null;

  // With 4x MSAA handling sub-pixel coverage, zero subpixel FXAA preserves 1-px bright HDR lines
  // while 12-step edge search smooths both silhouettes and fullscreen raymarched lines.
  const fxaaSubpixel = msaa.samples > 0 ? 0.0 : 0.35;

  const bloom = createJimenezBloom(outputWidth, outputHeight, sceneTexNode, uniforms, activeGradeFn);
  let compositeMaterial = createCompositeTonemapMaterial(sceneTexNode, bloom.outputTextureNode, uniforms, activeGradeFn);
  const fxaaNativeOutputMaterial = createFxaaDitherOutputMaterial(tonemapTexNode, invRenderSize, uniforms, {
    subpixelBlending: fxaaSubpixel,
    applyDither: true,
    name: "KitPost_FxaaDitherOutput",
  });
  const fxaaRenderMaterial = firstScaledSlot
    ? createFxaaDitherOutputMaterial(tonemapTexNode, invRenderSize, uniforms, {
        subpixelBlending: fxaaSubpixel,
        applyDither: false,
        name: "KitPost_FxaaRender",
      })
    : null;
  const upscaleOutputMaterial = firstScaledSlot
    ? createCatmullRomDitherOutputMaterial(aaTexNode, uniforms)
    : null;

  function applySlotBindings(idx) {
    const slot = pool[idx];
    sceneTexNode.value = slot.rt.texture;
    tonemapTexNode.value = slot.tonemapRT.texture;
    if (aaTexNode && slot.aaRT) aaTexNode.value = slot.aaRT.texture;
    invRenderSize.value.set(1 / slot.width, 1 / slot.height);
  }

  function syncActiveSlot() {
    const nextIdx = scaler.index;
    timing.telemetry.scale = scaler.scale;
    timing.telemetry.scaleLocked = scaler.locked;
    if (nextIdx === activeIndex) return;
    activeIndex = nextIdx;
    applySlotBindings(activeIndex);
  }

  function renderOnce(forceBloom) {
    const slot = pool[activeIndex];
    const now = typeof performance !== "undefined" ? performance.now() : 0;
    timing.beginFrame(now, slot.scaled);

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

    const prevToneMapping = renderer.toneMapping;
    const prevColorSpace = renderer.outputColorSpace;

    // 1. Scene pass into pre-allocated linear HDR target (memoryless 4x MSAA + hardware resolve).
    timing.markPassStart("scene");
    renderer.setRenderTarget(slot.rt);
    renderer.render(scene, camera);
    timing.markPassEnd("scene");

    // 2. Firefly-safe Jimenez mip bloom on linear HDR (skipped completely when bloom.strength <= 0).
    if (forceBloom || strength > 0) {
      timing.markPassStart("bloom");
      bloom.render(renderer, slot.width, slot.height, radius, forceBloom);
      timing.markPassEnd("bloom");
    }

    // 3. Render-res sanitize + grade + bloom add + single AgX + sRGB + luma.a into slot.tonemapRT.
    // Tonemapping before upscaling eliminates the linear-HDR orange fringe and thin-line energy bloat.
    const prevAutoClear = renderer.autoClear;
    renderer.autoClear = false;
    timing.markPassStart("composite");
    renderer.setRenderTarget(slot.tonemapRT);
    _quadMesh.material = compositeMaterial;
    _quadMesh.render(renderer);
    timing.markPassEnd("composite");

    if (!slot.scaled) {
      // 4 (scale 1.0): Fused 12-step post-AgX FXAA 3.11 + black-floor-safe IGN dither -> canvas.
      // Disabling renderer toneMapping/sRGB around the quad avoids Three's hidden framebuffer pass.
      timing.markPassStart("output");
      renderer.setRenderTarget(null);
      renderer.toneMapping = THREE.NoToneMapping;
      renderer.outputColorSpace = THREE.ColorManagement.workingColorSpace;
      _quadMesh.material = fxaaNativeOutputMaterial;
      _quadMesh.render(renderer);
      renderer.toneMapping = prevToneMapping;
      renderer.outputColorSpace = prevColorSpace;
      timing.markPassEnd("output");
    } else {
      // 4 (scale < 1.0): Render-res 12-step post-AgX FXAA 3.11 -> slot.aaRT (pre-upscale AA).
      timing.markPassStart("aa");
      renderer.setRenderTarget(slot.aaRT);
      _quadMesh.material = fxaaRenderMaterial;
      _quadMesh.render(renderer);
      timing.markPassEnd("aa");

      // 5 (scale < 1.0): Fused post-AgX anti-ringing 5-tap Catmull-Rom + IGN dither -> canvas.
      timing.markPassStart("output");
      renderer.setRenderTarget(null);
      renderer.toneMapping = THREE.NoToneMapping;
      renderer.outputColorSpace = THREE.ColorManagement.workingColorSpace;
      _quadMesh.material = upscaleOutputMaterial;
      _quadMesh.render(renderer);
      renderer.toneMapping = prevToneMapping;
      renderer.outputColorSpace = prevColorSpace;
      timing.markPassEnd("output");
    }

    renderer.autoClear = prevAutoClear;
    timing.endFrame();
  }

  // Precompile scene against HDR target and pre-warm every scale slot, bloom pass,
  // composite pass, FXAA pass, upscaler pass, and timestamp query pool for zero runtime allocations.
  renderer.setRenderTarget(pool[activeIndex].rt);
  await renderer.compileAsync(scene, camera);
  renderer.setRenderTarget(null);

  const savedStrength = uniforms.bloomStrength.value;
  for (let i = 0; i < pool.length; i++) {
    activeIndex = i;
    applySlotBindings(i);
    renderOnce(i === 0);
  }
  activeIndex = scaler.index;
  applySlotBindings(activeIndex);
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
    for (let i = 0; i < pool.length; i++) {
      pool[i].rt.dispose();
      pool[i].tonemapRT.dispose();
      if (pool[i].aaRT) pool[i].aaRT.dispose();
    }
    bloom.dispose();
    compositeMaterial.dispose();
    fxaaNativeOutputMaterial.dispose();
    if (fxaaRenderMaterial) fxaaRenderMaterial.dispose();
    if (upscaleOutputMaterial) upscaleOutputMaterial.dispose();
  }

  return {
    render,
    setScale,
    setLocked,
    setBudgetMs,
    setDitherEnabled,
    getTelemetry: () => timing.telemetry,
    resolveTimestampsNow: () => timing.resolveNow(),
    get capabilities() { return msaa; },
    get scaler() { return scaler; },
    get pool() { return pool; },
    dispose,
  };
}
