// Deterministic fixed-step WebGPU runner & benchmark harness for the Swarm planet concept.
// Supports states: calm, build, drop, stress, idle, motion0..motion5, shock0..shock2.
// URL params: ?state=drop&w=1920&h=1080&scale=0.75

import * as THREE from "three/webgpu";
import { createControlShaper } from "./controls.js";
import { createParticleSimulation, PARTICLE_COUNT } from "./simulation.js";
import { createSwarmScene } from "./scene.js";

const FIXED_DT = 1 / 60;
const BENCH_FRAMES = 120;
const SEED = 1337;

const PRIMARY_STATES = new Set(["calm", "build", "drop", "stress"]);

function percentile(sorted, q) {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor(q * (sorted.length - 1)));
  return sorted[idx];
}

function resolveStatePlan(stateName, traces) {
  const wCalm = traces.windows.calm;
  const wBuild = traces.windows.build;
  const wDrop = traces.windows.drop;
  const wStress = traces.windows.stress;

  if (stateName === "calm") {
    return { window: wCalm, captureT: wCalm.capture_t, suppressAfterT: Infinity, isPrimary: true };
  }
  if (stateName === "build") {
    return { window: wBuild, captureT: wBuild.capture_t, suppressAfterT: Infinity, isPrimary: true };
  }
  if (stateName === "drop") {
    return { window: wDrop, captureT: wDrop.capture_t, suppressAfterT: Infinity, isPrimary: true };
  }
  if (stateName === "stress") {
    return { window: wStress, captureT: wStress.capture_t, suppressAfterT: Infinity, isPrimary: true };
  }
  if (stateName === "idle") {
    return {
      window: { init: traces.defaults, events: [], duration: 30.0, capture_t: 30.0 },
      captureT: 30.0,
      suppressAfterT: 0,
      isPrimary: false,
    };
  }
  const motionMatch = /^motion([0-5])$/.exec(stateName);
  if (motionMatch) {
    const k = Number(motionMatch[1]);
    return {
      window: wBuild,
      captureT: wBuild.capture_t + k * FIXED_DT,
      suppressAfterT: wBuild.capture_t - 1e-6,
      isPrimary: false,
    };
  }
  const shockMatch = /^shock([0-2])$/.exec(stateName);
  if (shockMatch) {
    const offsets = [0.02, 0.15, 0.60];
    const k = Number(shockMatch[1]);
    const tShock = wDrop.shock_t;
    return {
      window: wDrop,
      captureT: tShock + offsets[k],
      suppressAfterT: Infinity,
      isPrimary: false,
    };
  }
  // Fallback to calm if unknown state parameter is supplied.
  return { window: wCalm, captureT: wCalm.capture_t, suppressAfterT: Infinity, isPrimary: false };
}

async function waitGpuIdle(renderer) {
  const queue = renderer.backend?.device?.queue;
  if (queue && typeof queue.onSubmittedWorkDone === "function") {
    await queue.onSubmittedWorkDone();
  }
}

function nextRaf() {
  return new Promise((resolve) => requestAnimationFrame(resolve));
}

async function main() {
  const params = new URLSearchParams(location.search);
  const stateName = params.get("state") || "calm";
  const width = Math.max(64, Number(params.get("w")) || 1920);
  const height = Math.max(64, Number(params.get("h")) || 1080);
  const internalScale = Math.min(1.0, Math.max(0.5, Number(params.get("scale")) || 0.75));

  const traces = await (await fetch("./traces.json")).json();
  const addrs = traces.addrs;
  const plan = resolveStatePlan(stateName, traces);

  const renderer = new THREE.WebGPURenderer({
    antialias: true,
    powerPreference: "high-performance",
    trackTimestamp: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMappingExposure = 1.0;
  renderer.info.autoReset = false;
  document.body.appendChild(renderer.domElement);

  await renderer.init();
  const isWebGPU = renderer.backend?.isWebGPUBackend === true;
  const timestampSupported = renderer.backend?.trackTimestamp === true;

  const shaper = createControlShaper(SEED);
  const sim = createParticleSimulation(SEED);
  const sceneObj = createSwarmScene(renderer, sim, width, height, internalScale);

  // Advance Three.js NodeFrame.frameId explicitly on every manual render so PassNode and BloomNode
  // (both NodeUpdateType.FRAME) ALWAYS execute honestly rather than blitting stale cached targets.
  function renderFullFrame() {
    renderer.info.reset();
    renderer._nodes.nodeFrame.update();
    renderer.info.frame = renderer._nodes.nodeFrame.frameId;
    sceneObj.renderPipeline.render();
  }

  function runSimulation(targetWindow, captureT, suppressAfterT) {
    const events = targetWindow.events;
    const evLen = events.length;
    const totalSteps = Math.max(1, Math.round(captureT / FIXED_DT));

    shaper.reset(targetWindow.init);
    sim.syncUniforms(FIXED_DT, shaper.state);
    renderer.compute(sim.initCompute);

    let evCursor = 0;
    for (let s = 0; s < totalSteps; s++) {
      const tNext = (s + 1) * FIXED_DT;
      const suppress = tNext > suppressAfterT;
      while (evCursor < evLen && events[evCursor][0] <= tNext + 1e-7) {
        const ev = events[evCursor];
        evCursor += 1;
        const addr = addrs[ev[1]];
        if (suppress && (addr === "/vj/shock" || addr === "/vj/hit" || addr === "/vj/strobe" || addr === "/vj/beat")) {
          continue;
        }
        shaper.applyPacket(addr, ev[2]);
      }
      shaper.step(FIXED_DT, suppress);
      sim.syncUniforms(FIXED_DT, shaper.state);
      renderer.compute(sim.updateCompute);
    }
    sceneObj.updateLookAndCamera(shaper.state);
  }

  // ---- PRE-WARMING: compile pipelines + warm active state branches ----
  shaper.reset(traces.defaults);
  sim.syncUniforms(FIXED_DT, shaper.state);
  sceneObj.updateLookAndCamera(shaper.state);

  await renderer.compileAsync(sceneObj.scene, sceneObj.camera);
  await renderer.compileAsync(sceneObj.swarmScene, sceneObj.camera);
  renderer.compute(sim.initCompute);
  renderer.compute(sim.updateCompute);
  renderFullFrame();
  await waitGpuIdle(renderer);

  // Measure state-branch switch time (calm -> drop -> stress) to prove zero cold compile hitch.
  const warmupStates = [traces.windows.calm, traces.windows.drop, traces.windows.stress];
  let switchCompileMs = 0;
  for (let i = 0; i < warmupStates.length; i++) {
    const w = warmupStates[i];
    shaper.reset(w.init);
    if (i > 0) shaper.applyPacket("/vj/shock", 1.5);
    if (i === 2) shaper.applyPacket("/vj/strobe", 1.0);
    shaper.step(FIXED_DT, false);
    sim.syncUniforms(FIXED_DT, shaper.state);
    sceneObj.updateLookAndCamera(shaper.state);

    const t0 = performance.now();
    renderer.compute(sim.updateCompute);
    renderFullFrame();
    await waitGpuIdle(renderer);
    const elapsed = performance.now() - t0;
    if (i > 0) switchCompileMs = Math.max(switchCompileMs, elapsed);
  }

  // Stop WebGPURenderer's auto-started internal rAF timer so only explicit frames advance frameId.
  if (renderer._animation && typeof renderer._animation.stop === "function") {
    renderer._animation.stop();
  }

  // ---- DETERMINISTIC FIXED-STEP SIMULATION FOR TARGET STATE ----
  runSimulation(plan.window, plan.captureT, plan.suppressAfterT);

  // Render exact capture frame and drain GPU queue.
  renderFullFrame();
  await waitGpuIdle(renderer);
  const drawCalls = renderer.info.render.drawCalls;

  // ---- HONEST 120-FRAME WARMED GPU BENCHMARK (PRIMARY STATES ONLY) ----
  let msPerFrame = null;
  let p50Ms = null;
  let p95Ms = null;
  let maxMs = null;
  let gpuRenderMs = null;
  let gpuComputeMs = null;

  if (plan.isPrimary && PRIMARY_STATES.has(stateName)) {
    // Flush accumulated warmup/capture timestamp queries so benchmark samples reflect exact single-frame GPU times.
    if (timestampSupported) {
      await renderer.resolveTimestampsAsync("render");
      await renderer.resolveTimestampsAsync("compute");
    }

    const renderWallTimes = [];
    const gpuRenderSamples = [];

    for (let i = 0; i < BENCH_FRAMES; i++) {
      const t0 = performance.now();
      renderFullFrame();
      await waitGpuIdle(renderer);
      const t1 = performance.now();
      renderWallTimes.push(t1 - t0);

      if (timestampSupported) {
        const gMs = await renderer.resolveTimestampsAsync("render");
        if (typeof gMs === "number" && Number.isFinite(gMs) && gMs >= 0) {
          gpuRenderSamples.push(gMs);
        }
      }
    }

    const gpuComputeSamples = [];
    const computeWallSamples = [];
    const COMPUTE_BENCH = 30;
    for (let i = 0; i < COMPUTE_BENCH; i++) {
      const t0 = performance.now();
      renderer.compute(sim.updateCompute);
      await waitGpuIdle(renderer);
      computeWallSamples.push(performance.now() - t0);
      if (timestampSupported) {
        const cMs = await renderer.resolveTimestampsAsync("compute");
        if (typeof cMs === "number" && Number.isFinite(cMs) && cMs >= 0) {
          gpuComputeSamples.push(cMs);
        }
      }
    }

    // Re-run exact deterministic simulation so the captured PNG matches captureT bit-for-bit.
    runSimulation(plan.window, plan.captureT, plan.suppressAfterT);

    const sortedWall = renderWallTimes.slice().sort((a, b) => a - b);
    const meanWall = renderWallTimes.reduce((a, b) => a + b, 0) / renderWallTimes.length;
    msPerFrame = Number(meanWall.toFixed(3));
    p50Ms = Number(percentile(sortedWall, 0.5).toFixed(3));
    p95Ms = Number(percentile(sortedWall, 0.95).toFixed(3));
    maxMs = Number(sortedWall[sortedWall.length - 1].toFixed(3));

    if (gpuRenderSamples.length > 0) {
      gpuRenderSamples.sort((a, b) => a - b);
      gpuRenderMs = Number(percentile(gpuRenderSamples, 0.5).toFixed(3));
    }
    if (gpuComputeSamples.length > 0) {
      gpuComputeSamples.sort((a, b) => a - b);
      gpuComputeMs = Number(percentile(gpuComputeSamples, 0.5).toFixed(3));
    } else if (computeWallSamples.length > 0) {
      computeWallSamples.sort((a, b) => a - b);
      gpuComputeMs = Number(percentile(computeWallSamples, 0.5).toFixed(3));
    }
  }

  // Present the exact frozen capture frame inside requestAnimationFrame so WebGPU's swapchain commits
  // deterministically before Chrome captures the screenshot.
  await new Promise((resolve) => {
    requestAnimationFrame(() => {
      renderFullFrame();
      resolve();
    });
  });
  await waitGpuIdle(renderer);
  await nextRaf();

  window.__vjInfo = {
    backend: isWebGPU ? "webgpu" : "webgl2",
    width,
    height,
    internalScale,
    particleCount: PARTICLE_COUNT,
    state: stateName,
    captureT: Number(plan.captureT.toFixed(4)),
    msPerFrame,
    p50Ms,
    p95Ms,
    maxMs,
    gpuRenderMs,
    gpuComputeMs,
    timestampSupported,
    drawCalls,
    switchCompileMs: Number(switchCompileMs.toFixed(3)),
    shaped: {
      level: Number(shaper.state.level.toFixed(3)),
      bass: Number(shaper.state.bass.toFixed(3)),
      beat: Number(shaper.state.beat.toFixed(3)),
      hue: Number(shaper.state.hue.toFixed(3)),
      intensity: Number(shaper.state.intensityNorm.toFixed(3)),
      height: Number(shaper.state.heightNorm.toFixed(3)),
      shockActivity: Number(shaper.state.shockActivity.toFixed(3)),
      idleBlend: Number(shaper.state.idleBlend.toFixed(3)),
    },
  };
  window.__vjReady = true;
}

main().catch((err) => {
  console.error("swarm init failed:", err);
  window.__vjInfo = { error: String(err) };
  window.__vjReady = false;
});
