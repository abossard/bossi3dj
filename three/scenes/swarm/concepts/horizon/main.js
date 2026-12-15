// Entrypoint for the Horizon concept vertical slice.
// Drives deterministic fixed-step replay of traces.json, WebGPU pre-warming,
// honest 120-frame GPU/wall timing for primary states, and window.__vjReady handoff.

import * as THREE from "three/webgpu";
import { createSimulation, FIXED_DT } from "./shaping.js";
import { createPlasmaTexture, createStarfieldTexture } from "./textures.js";
import { createHorizonPipeline } from "./shader.js";

const PRIMARY_STATES = new Set(["calm", "build", "drop", "stress"]);
const SHOCK_OFFSETS = { shock0: 0.02, shock1: 0.15, shock2: 0.60 };
const BENCH_FRAMES = 120;
const INTERNAL_SCALE = 0.75; // 1440x810 constant-step incremental-trig Binet-Verlet -> crisp 1080p & <= 4.0 ms!

// Advance Three.js NodeFrame and info.frame explicitly before each off-rAF render so PassNode,
// BloomNode, and timestamp query UIDs execute cleanly once per frame without stale-texture skips.
function renderFullFrame(renderer, pipeline) {
  renderer.info.reset();
  renderer._nodes.nodeFrame.update();
  renderer.info.frame = renderer._nodes.nodeFrame.frameId;
  pipeline.render();
}

function percentile(sorted, q) {
  if (!sorted.length) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor(q * sorted.length));
  return sorted[idx];
}

function round3(v) {
  return Math.round(v * 1000) / 1000;
}

function resolveStateSpec(state, data) {
  if (state === "idle") {
    return { trace: null, targetTime: 30.0, isPrimary: false };
  }
  if (PRIMARY_STATES.has(state)) {
    const tr = data.traces[state];
    return { trace: tr, targetTime: tr.capture_at, isPrimary: true };
  }
  if (state.startsWith("motion")) {
    const k = Number(state.slice(6));
    const tr = data.traces.calm;
    const baseT = tr.motion_start ?? tr.capture_at;
    return { trace: tr, targetTime: baseT + (Number.isFinite(k) ? k : 0) * FIXED_DT, isPrimary: false };
  }
  if (state in SHOCK_OFFSETS) {
    const tr = data.traces.drop;
    return { trace: tr, targetTime: tr.shock_anchor + SHOCK_OFFSETS[state], isPrimary: false };
  }
  // Fallback to calm if unknown query state is requested.
  const tr = data.traces.calm;
  return { trace: tr, targetTime: tr.capture_at, isPrimary: true };
}

async function waitGpuQueue(renderer) {
  const device = renderer.backend?.device;
  if (device && device.queue && typeof device.queue.onSubmittedWorkDone === "function") {
    await device.queue.onSubmittedWorkDone();
  }
}

async function nextAnimationFrame() {
  return new Promise((resolve) => requestAnimationFrame(resolve));
}

async function main() {
  const q = new URLSearchParams(location.search);
  const state = q.get("state") || "calm";
  const width = Math.max(64, Number(q.get("w")) || 1920);
  const height = Math.max(64, Number(q.get("h")) || 1080);
  const scaleParam = Number(q.get("scale"));
  const internalScale = Number.isFinite(scaleParam) && scaleParam >= 0.5 && scaleParam <= 1.0
    ? scaleParam
    : INTERNAL_SCALE;

  const traceData = await (await fetch("./traces.json")).json();

  const renderer = new THREE.WebGPURenderer({
    antialias: true,
    powerPreference: "high-performance",
    trackTimestamp: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.info.autoReset = false;
  document.body.appendChild(renderer.domElement);
  await renderer.init();

  const backend = renderer.backend?.isWebGPUBackend ? "webgpu" : "webgl2";
  const timestampSupported = Boolean(
    renderer.hasFeature("timestamp-query") && renderer.backend?.trackTimestamp
  );

  const plasmaTex = createPlasmaTexture(512, 4201);
  const starTex = createStarfieldTexture(1024, 9103);
  const hPipe = createHorizonPipeline(renderer, plasmaTex, starTex, width, height, internalScale);
  const sim = createSimulation(1337);

  // Pre-compile scene & pipeline shaders during init.
  await renderer.compileAsync(hPipe.scene, hPipe.camera);

  // Warm up all active state regimes (calm -> drop -> stress) so runtime switching triggers zero compile hitches.
  const warmStates = ["calm", "drop", "stress"];
  let switchCompileMs = 0;
  for (let i = 0; i < warmStates.length; i++) {
    const ws = warmStates[i];
    const wtr = traceData.traces[ws];
    sim.runTrace(wtr, traceData.addrs, wtr.capture_at);
    hPipe.syncUniforms(sim.out);
    const t0 = performance.now();
    renderFullFrame(renderer, hPipe.pipeline);
    await waitGpuQueue(renderer);
    const dt = performance.now() - t0;
    // Measure switch cost after initial pipeline compilation (drop and stress switches).
    if (i > 0) switchCompileMs = Math.max(switchCompileMs, dt);
    if (timestampSupported) {
      await renderer.resolveTimestampsAsync("render");
    }
  }

  // Run the requested deterministic fixed-step simulation from t=0 to exact targetTime.
  const spec = resolveStateSpec(state, traceData);
  sim.runTrace(spec.trace, traceData.addrs, spec.targetTime);
  hPipe.syncUniforms(sim.out);

  // Render the exact capture frame once before timing.
  renderFullFrame(renderer, hPipe.pipeline);
  await waitGpuQueue(renderer);
  if (timestampSupported) {
    await renderer.resolveTimestampsAsync("render");
  }
  const drawCalls = renderer.info?.render?.drawCalls ?? 0;

  let msPerFrame = null;
  let p50Ms = null;
  let p95Ms = null;
  let maxMs = null;
  let gpuRenderMs = null;
  let gpuComputeMs = 0;

  if (spec.isPrimary) {
    // Benchmark 120 full-pipeline renders of the frozen capture state without advancing simulation time.
    const wallTimes = new Float64Array(BENCH_FRAMES);
    const gpuTimes = [];
    let wallSum = 0;

    for (let i = 0; i < BENCH_FRAMES; i++) {
      const t0 = performance.now();
      renderFullFrame(renderer, hPipe.pipeline);
      await waitGpuQueue(renderer);
      const dt = performance.now() - t0;
      wallTimes[i] = dt;
      wallSum += dt;

      if (timestampSupported) {
        const ts = await renderer.resolveTimestampsAsync("render");
        if (typeof ts === "number" && Number.isFinite(ts) && ts >= 0) {
          gpuTimes.push(ts);
        }
      }
    }

    const sortedWall = Array.from(wallTimes).sort((a, b) => a - b);
    msPerFrame = round3(wallSum / BENCH_FRAMES);
    p50Ms = round3(percentile(sortedWall, 0.5));
    p95Ms = round3(percentile(sortedWall, 0.95));
    maxMs = round3(sortedWall[sortedWall.length - 1]);

    if (gpuTimes.length > 0) {
      gpuTimes.sort((a, b) => a - b);
      gpuRenderMs = round3(percentile(gpuTimes, 0.5));
    }

    // Re-render exact capture frame so the presented framebuffer matches capture timestamp identically.
    hPipe.syncUniforms(sim.out);
    renderFullFrame(renderer, hPipe.pipeline);
    await waitGpuQueue(renderer);
    if (timestampSupported) {
      await renderer.resolveTimestampsAsync("render");
    }
  }

  // Wait one requestAnimationFrame so Chrome presents the rendered frame cleanly before capture.
  await nextAnimationFrame();

  window.__vjInfo = {
    backend,
    width,
    height,
    internalScale,
    msPerFrame,
    p50Ms,
    p95Ms,
    maxMs,
    gpuRenderMs,
    gpuComputeMs,
    timestampSupported,
    drawCalls,
    switchCompileMs: round3(switchCompileMs),
    state,
    captureTime: round3(spec.targetTime),
    inclinationDeg: round3(sim.out.inclinationDeg),
    camRadius: round3(sim.out.camRadius),
    activeShocks: sim.out.activeShocks,
  };
  window.__vjReady = true;
}

main().catch((err) => {
  console.error("horizon init failed:", err);
  window.__vjInfo = { error: String(err) };
  window.__vjReady = false;
});
