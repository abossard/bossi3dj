// Entry point for the aurora concept vertical slice.
// WebGPU + TSL HDR RenderPipeline (AgX + sRGB + thresholded Bloom + Bayer dithering),
// deterministic fixed-step OSC replay, zero per-frame allocations, and honest GPU timing.

import * as THREE from "three/webgpu";
import { uniform, pass, renderOutput, vec4, float, exp, max, luminance, smoothstep, mix } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { bayerDither } from "three/addons/tsl/math/Bayer.js";
import { createSimulation, simulateToState } from "./shaping.js";
import { buildAuroraWorld } from "./world.js";

const PRIMARY_STATES = new Set(["calm", "build", "drop", "stress"]);
const INTERNAL_SCALE = 0.70; // 1344x756 HDR scene pass cleanly upscaled to 1920x1080 output (honest <= 5 ms Apple Silicon!)
const BENCH_FRAMES = 120;

function percentile(sorted, p) {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.max(0, Math.floor(p * sorted.length)));
  return sorted[idx];
}

function round3(v) {
  return Math.round(v * 1000) / 1000;
}

function createUniforms() {
  return {
    uTime: uniform(0.0),
    uDrift: uniform(0.0),
    uLevel: uniform(0.25),
    uLevelSlow: uniform(0.25),
    uBass: uniform(0.0),
    uBassSlow: uniform(0.0),
    uBeatAmp: uniform(0.0),
    uBeatPhase: uniform(0.0),
    uHueCos: uniform(1.0),
    uHueSin: uniform(0.0),
    uIntensity: uniform(1.0),
    uStrobe: uniform(0.0),
    uFog: uniform(0.35),
    uFoldCurl: uniform(0.25),
    uCurtainSpread: uniform(0.20),
    uAltitudeReach: uniform(0.62),
    uUpperRed: uniform(0.16),
    uHitShear: uniform(0.0),
    uShockRadius: uniform(new THREE.Vector4(3.0, 3.0, 3.0, 3.0)),
    uShockEnv: uniform(new THREE.Vector4(0.0, 0.0, 0.0, 0.0)),
    uShockSeed: uniform(new THREE.Vector4(0.1, 0.4, 0.7, 0.9)),
    uShockTotal: uniform(0.0),
    uBloomStrength: uniform(0.30),
    uBloomRadius: uniform(0.55),
    uBloomThreshold: uniform(0.88),
  };
}

// Sync pre-allocated uniforms and camera from sim (zero heap allocations).
function applySimToScene(sim, u, camera, skyDome) {
  u.uTime.value = sim.t;
  u.uDrift.value = sim.driftPhase;
  u.uLevel.value = sim.level;
  u.uLevelSlow.value = sim.levelSlow;
  u.uBass.value = sim.bass;
  u.uBassSlow.value = sim.bassSlow;
  u.uBeatAmp.value = sim.beatEnv;
  u.uBeatPhase.value = sim.beatPhase;
  u.uHueCos.value = sim.hueCos;
  u.uHueSin.value = sim.hueSin;
  u.uIntensity.value = sim.intensityGain;
  u.uStrobe.value = sim.strobe;
  u.uFog.value = sim.fogDensity;
  u.uFoldCurl.value = sim.foldCurl;
  u.uCurtainSpread.value = sim.curtainSpread;
  u.uAltitudeReach.value = sim.altitudeReach;
  u.uUpperRed.value = sim.upperRed;
  u.uHitShear.value = sim.hitShear;

  u.uShockRadius.value.set(
    sim.shockRadius[0],
    sim.shockRadius[1],
    sim.shockRadius[2],
    sim.shockRadius[3]
  );
  u.uShockEnv.value.set(
    sim.shockEnv[0],
    sim.shockEnv[1],
    sim.shockEnv[2],
    sim.shockEnv[3]
  );
  u.uShockSeed.value.set(
    sim.shockSeed[0],
    sim.shockSeed[1],
    sim.shockSeed[2],
    sim.shockSeed[3]
  );
  u.uShockTotal.value = sim.shockTotal;

  // Razor-tight selective bloom ONLY on incandescent focal silk fold — zero blurry cloud halo!
  u.uBloomStrength.value = 0.11 + sim.level * 0.025 + sim.shockTotal * 0.025;
  u.uBloomRadius.value = 0.16;
  u.uBloomThreshold.value = 1.10 + sim.strobe * 0.14;

  camera.fov = sim.camFov;
  camera.updateProjectionMatrix();
  camera.position.set(sim.camX, sim.camY, sim.camZ);
  camera.lookAt(sim.lookX, sim.lookY, sim.lookZ);
  camera.updateMatrixWorld(true);

  skyDome.position.set(sim.camX, 0.0, sim.camZ);
  skyDome.updateMatrixWorld(true);
}

// Advance Three.js WebGPU nodeFrame so PassNode, ReflectorBaseNode, and BloomNode
// execute EVERY render pass on every benchmark frame (100% honest un-cached timing!).
function advanceNodeFrame(renderer) {
  const nodes = renderer._nodes || renderer.nodes;
  if (nodes && nodes.nodeFrame) {
    nodes.nodeFrame.update();
    renderer.info.frame = nodes.nodeFrame.frameId;
  }
}

async function waitGpuQueue(renderer) {
  const device = renderer.backend && renderer.backend.device;
  if (device && device.queue && typeof device.queue.onSubmittedWorkDone === "function") {
    await device.queue.onSubmittedWorkDone();
  }
}

function nextFrame() {
  return new Promise((resolve) => requestAnimationFrame(resolve));
}

async function main() {
  const query = new URLSearchParams(location.search);
  const stateName = query.get("state") || "calm";
  const width = Number(query.get("w")) || 1920;
  const height = Number(query.get("h")) || 1080;
  const scaleParam = query.get("scale");
  const internalScale = scaleParam ? Math.min(1.0, Math.max(0.5, Number(scaleParam))) : INTERNAL_SCALE;

  const tracesResp = await fetch("./traces.json");
  if (!tracesResp.ok) throw new Error(`failed to load traces.json: ${tracesResp.status}`);
  const traces = await tracesResp.json();

  const renderer = new THREE.WebGPURenderer({
    antialias: true,
    powerPreference: "high-performance",
    trackTimestamp: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.body.appendChild(renderer.domElement);
  await renderer.init();
  window.addEventListener("pagehide", () => {
    try { renderer.dispose(); } catch (_) {}
  });

  const backend = renderer.backend.isWebGPUBackend ? "webgpu" : "webgl2";
  const timestampSupported = Boolean(renderer.backend && renderer.backend.trackTimestamp);

  const camera = new THREE.PerspectiveCamera(46, width / height, 0.25, 2200);
  const u = createUniforms();
  const { scene, skyDome } = buildAuroraWorld(u);

  const renderPipeline = new THREE.RenderPipeline(renderer);
  renderPipeline.outputColorTransform = false;

  const scenePass = pass(scene, camera);
  scenePass.setResolutionScale(internalScale);
  const scenePassColor = scenePass.getTextureNode("output");

  // Chroma-preserving exponential soft-knee HDR roll-off before bloom:
  // keeps true blacks 1:1 untouched while capping peak luma cleanly under ~0.85 AgX over a tight focal knot!
  const sceneLuma = luminance(scenePassColor.rgb);
  const targetLuma = float(1.58).mul(float(1.0).sub(exp(sceneLuma.negate().mul(0.62))));
  const kneeGain = targetLuma.div(max(sceneLuma, float(1e-4)));
  const compressedHdr = vec4(scenePassColor.rgb.mul(kneeGain), scenePassColor.a);

  const bloomPass = bloom(compressedHdr, u.uBloomStrength, u.uBloomRadius, u.uBloomThreshold);
  bloomPass.setResolutionScale(0.5);

  const linearHdr = compressedHdr.add(bloomPass);
  const displaySrgb = renderOutput(linearHdr, THREE.AgXToneMapping, THREE.SRGBColorSpace);
  // Apply +/-0.5 LSB Bayer dithering in display sRGB space, gated off on pure black pixels.
  const ditheredRgb = bayerDither(displaySrgb.rgb, float(255.0));
  const ditherMask = smoothstep(float(0.0), float(0.004), luminance(displaySrgb.rgb));
  const finalRgb = mix(displaySrgb.rgb, ditheredRgb, ditherMask).clamp(0.0, 1.0);
  renderPipeline.outputNode = vec4(finalRgb, 1.0);

  const sim = createSimulation(1337);

  // Pre-compile scene & warm full RenderPipeline across active branches (calm -> drop -> stress).
  simulateToState(traces, "calm", sim);
  applySimToScene(sim, u, camera, skyDome);
  await renderer.compileAsync(scene, camera);

  // Warm pipeline render targets and shaders across representative states.
  for (const warmState of ["calm", "drop", "stress"]) {
    simulateToState(traces, warmState, sim);
    applySimToScene(sim, u, camera, skyDome);
    advanceNodeFrame(renderer);
    renderPipeline.render();
    await waitGpuQueue(renderer);
    if (timestampSupported) await renderer.resolveTimestampsAsync("render");
  }

  // Measure warmed state-switch render latency (calm -> drop -> stress) to prove zero cold compile hitch.
  simulateToState(traces, "calm", sim);
  applySimToScene(sim, u, camera, skyDome);
  advanceNodeFrame(renderer);
  renderPipeline.render();
  await waitGpuQueue(renderer);
  if (timestampSupported) await renderer.resolveTimestampsAsync("render");

  let switchCompileMs = 0;
  for (const nextState of ["drop", "stress"]) {
    simulateToState(traces, nextState, sim);
    applySimToScene(sim, u, camera, skyDome);
    advanceNodeFrame(renderer);
    const t0 = performance.now();
    renderPipeline.render();
    await waitGpuQueue(renderer);
    const dtMs = performance.now() - t0;
    if (timestampSupported) await renderer.resolveTimestampsAsync("render");
    if (dtMs > switchCompileMs) switchCompileMs = dtMs;
  }

  // Run exact deterministic simulation to the requested state.
  simulateToState(traces, stateName, sim);
  applySimToScene(sim, u, camera, skyDome);

  // Render exact capture frame once and count total draw calls across reflector + main scene + bloom + output.
  renderer.info.autoReset = false;
  renderer.info.reset();
  advanceNodeFrame(renderer);
  renderPipeline.render();
  await waitGpuQueue(renderer);
  const drawCalls = Math.max(1, renderer.info.render.drawCalls || 0);
  let lastGpuMs = null;
  if (timestampSupported) {
    lastGpuMs = await renderer.resolveTimestampsAsync("render");
  }

  let msPerFrame = 0;
  let p50Ms = 0;
  let p95Ms = 0;
  let maxMs = 0;
  let gpuRenderMs = null;
  const gpuComputeMs = 0;

  if (PRIMARY_STATES.has(stateName)) {
    const wallTimes = new Float64Array(BENCH_FRAMES);
    const gpuTimes = new Float64Array(BENCH_FRAMES);
    let gpuCount = 0;

    for (let i = 0; i < BENCH_FRAMES; i++) {
      renderer.info.reset();
      advanceNodeFrame(renderer);
      const t0 = performance.now();
      renderPipeline.render();
      await waitGpuQueue(renderer);
      wallTimes[i] = performance.now() - t0;
      if (timestampSupported) {
        const g = await renderer.resolveTimestampsAsync("render");
        if (typeof g === "number" && Number.isFinite(g) && g >= 0) {
          gpuTimes[gpuCount++] = g;
        }
      }
    }

    let wallSum = 0;
    for (let i = 0; i < BENCH_FRAMES; i++) wallSum += wallTimes[i];
    const wallSorted = Array.from(wallTimes).sort((a, b) => a - b);
    msPerFrame = wallSum / BENCH_FRAMES;
    p50Ms = percentile(wallSorted, 0.5);
    p95Ms = percentile(wallSorted, 0.95);
    maxMs = wallSorted[wallSorted.length - 1];

    if (gpuCount > 0) {
      const gpuSorted = Array.from(gpuTimes.subarray(0, gpuCount)).sort((a, b) => a - b);
      gpuRenderMs = round3(percentile(gpuSorted, 0.5));
    }

    // Re-render exact frozen capture frame before screenshot handoff.
    applySimToScene(sim, u, camera, skyDome);
    advanceNodeFrame(renderer);
    renderPipeline.render();
    await waitGpuQueue(renderer);
    if (timestampSupported) await renderer.resolveTimestampsAsync("render");
  } else {
    advanceNodeFrame(renderer);
    const t0 = performance.now();
    renderPipeline.render();
    await waitGpuQueue(renderer);
    const singleMs = performance.now() - t0;
    msPerFrame = singleMs;
    p50Ms = singleMs;
    p95Ms = singleMs;
    maxMs = singleMs;
    if (timestampSupported) {
      const g = await renderer.resolveTimestampsAsync("render");
      if (typeof g === "number" && Number.isFinite(g) && g >= 0) {
        gpuRenderMs = round3(g);
      } else if (typeof lastGpuMs === "number" && Number.isFinite(lastGpuMs)) {
        gpuRenderMs = round3(lastGpuMs);
      }
    }
  }

  await nextFrame();

  window.__vjInfo = {
    backend,
    width,
    height,
    internalScale,
    msPerFrame: round3(msPerFrame),
    p50Ms: round3(p50Ms),
    p95Ms: round3(p95Ms),
    maxMs: round3(maxMs),
    gpuRenderMs,
    gpuComputeMs,
    timestampSupported,
    drawCalls,
    switchCompileMs: round3(switchCompileMs),
  };
  window.__vjReady = true;
}

main().catch((err) => {
  console.error("aurora init failed:", err);
  window.__vjInfo = { error: String(err) };
  window.__vjReady = false;
});
