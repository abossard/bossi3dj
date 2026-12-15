// Shared WebGPU/TSL concept page bootstrap, deterministic render, value pass, and telemetry.
import * as THREE from "three/webgpu";
import { loadCausalSignal } from "./signal.js";

export function parseParams() {
  const q = new URLSearchParams(location.search);
  const state = q.get("state") || "hero";
  const t = Number.parseFloat(q.get("t") || "0") || 0;
  const passMode = q.get("pass") === "value" ? "value" : "beauty";
  const w = Number.parseInt(q.get("w") || "", 10) || (passMode === "value" ? 480 : 1920);
  const h = Number.parseInt(q.get("h") || "", 10) || (passMode === "value" ? 270 : 1080);
  return { state, t, passMode, w, h };
}

async function queryAdapterInfo(renderer) {
  const isWebGPU = Boolean(renderer.backend?.isWebGPUBackend);
  if (isWebGPU && navigator.gpu) {
    try {
      const adapter = renderer.backend?.adapter || (await navigator.gpu.requestAdapter());
      const info = adapter?.info || (adapter?.requestAdapterInfo ? await adapter.requestAdapterInfo() : null);
      return {
        backend: "webgpu",
        vendor: info?.vendor || "unknown",
        architecture: info?.architecture || "unknown",
        device: info?.device || "",
        description: info?.description || "",
      };
    } catch {
      return { backend: "webgpu", vendor: "unknown", architecture: "unknown", device: "", description: "" };
    }
  }
  const gl = renderer.backend?.gl;
  let desc = "webgl2";
  if (gl) {
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    if (ext) desc = gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || desc;
  }
  return { backend: "webgl2", vendor: "webgl2", architecture: "", device: "", description: desc };
}

async function waitGpu(renderer) {
  const device = renderer.backend?.device;
  if (device?.queue?.onSubmittedWorkDone) {
    await device.queue.onSubmittedWorkDone();
  }
}

export async function runConcept({ name, build }) {
  const params = parseParams();
  const { sig, meta } = await loadCausalSignal("../osc_slices.json", params.state, params.t);

  const renderer = new THREE.WebGPURenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(params.w, params.h);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = params.passMode === "value" ? THREE.NoToneMapping : THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.0;
  document.body.appendChild(renderer.domElement);
  await renderer.init();

  const handle = await build({ THREE, renderer, params, sig });

  // Capture frame (first render compiles pipelines; render a second deterministic frame for clean capture)
  await handle.render(sig, 0);
  await waitGpu(renderer);
  const prevAutoReset = renderer.info.autoReset;
  renderer.info.autoReset = false;
  renderer.info.reset();
  await handle.render(sig, 0);
  await waitGpu(renderer);

  const renderInfo = {
    calls: renderer.info.render?.calls ?? 0,
    triangles: renderer.info.render?.triangles ?? 0,
    drawCalls: renderer.info.render?.drawCalls ?? renderer.info.render?.calls ?? 0,
    geometries: renderer.info.memory?.geometries ?? 0,
    textures: renderer.info.memory?.textures ?? 0,
  };
  renderer.info.autoReset = prevAutoReset;

  // Warm-loop median frame time over 10 frames (after shader compile)
  // Keep deterministic scene frozen at capture timestamp so screenshot pixels stay exact!
  const samplesMs = [];
  for (let i = 0; i < 10; i++) {
    const t0 = performance.now();
    await handle.render(sig, 0);
    await waitGpu(renderer);
    samplesMs.push(performance.now() - t0);
  }
  samplesMs.sort((a, b) => a - b);
  const medianMs = samplesMs[Math.floor(samplesMs.length / 2)];
  const meanMs = samplesMs.reduce((a, b) => a + b, 0) / samplesMs.length;

  const adapter = await queryAdapterInfo(renderer);
  const extra = handle.telemetry ? handle.telemetry() : {};

  const telemetry = {
    concept: name,
    state: params.state,
    pass: params.passMode,
    width: params.w,
    height: params.h,
    tOffset: params.t,
    oscSourceTimestampS: meta.target_s,
    backend: adapter.backend,
    adapter,
    rendererInfo: renderInfo,
    activeInstanceCount: extra.activeInstanceCount ?? 0,
    shaderPasses: extra.shaderPasses ?? 1,
    raymarchSteps: extra.raymarchSteps ?? 0,
    warmLoopFrames: samplesMs.length,
    warmMedianMs: Number(medianMs.toFixed(3)),
    warmMeanMs: Number(meanMs.toFixed(3)),
    msPerFrame: Number(medianMs.toFixed(3)),
    signalSnapshot: {
      levelFast: Number(sig.levelFast.toFixed(3)),
      levelSlow: Number(sig.levelSlow.toFixed(3)),
      bassFast: Number(sig.bassFast.toFixed(3)),
      bassSlow: Number(sig.bassSlow.toFixed(3)),
      beatEnv: Number(sig.beatEnv.toFixed(3)),
      shockEnv: Number(sig.shockEnv.toFixed(3)),
      shockPunch: Number(sig.shockPunch.toFixed(3)),
      shockAge: Number(Math.min(99, sig.shockAge).toFixed(3)),
      strobeEnv: Number(sig.strobeEnv.toFixed(3)),
      intensityDrive: Number(sig.intensityDrive.toFixed(3)),
      fogDrive: Number(sig.fogDrive.toFixed(3)),
      coiledPressure: Number(sig.coiledPressure.toFixed(3)),
      impactEnergy: Number(sig.impactEnergy.toFixed(3)),
      sustainedMass: Number(sig.sustainedMass.toFixed(3)),
      huePhase: Number(sig.huePhase.toFixed(3)),
    },
  };

  window.__CONCEPT_TELEMETRY__ = telemetry;
  window.__vjInfo = telemetry;
  window.__vjReady = true;
}
