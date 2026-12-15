// Deterministic fixed-step WebGPU runner & benchmark harness for the Swarm planet concept (Round 2).
// Supports states:
//   calm, build, drop, stress, idle, motion0..motion5, shock0..shock2,
//   calm_lock, build_lock, drop_lock (camera-locked structural verification),
//   hue0..hue7 (8-step /vj/hue sweep: 0.0, 0.125, ..., 0.875).
// URL params: ?state=drop&w=1920&h=1080&scale=0.875&lockCam=1

import * as THREE from "three/webgpu";
import { createControlShaper } from "./controls.js";
import {
  createParticleSimulation,
  PARTICLE_COUNT,
  TIER_MID_RING_END,
  TIER_CRUST_SHARD_END,
  TIER_RING_DUST_END,
  TIER_CRUST_EMBER_END,
  RING_TILT_X,
  RING_TILT_Z,
} from "./simulation.js";
import { createSwarmScene } from "./scene.js";

const FIXED_DT = 1 / 60;
const BENCH_FRAMES = 120;
const SEED = 1337;

const PRIMARY_STATES = new Set(["calm", "build", "drop", "stress"]);
const DISPERSION_STATES = new Set(["calm", "build", "drop", "stress", "calm_lock", "build_lock", "drop_lock"]);

function percentile(sorted, q) {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor(q * (sorted.length - 1)));
  return sorted[idx];
}

function resolveStatePlan(stateName, traces, lockCamParam) {
  const wCalm = traces.windows.calm;
  const wBuild = traces.windows.build;
  const wDrop = traces.windows.drop;
  const wStress = traces.windows.stress;

  if (stateName === "calm" || stateName === "calm_lock") {
    return {
      window: wCalm,
      captureT: wCalm.capture_t,
      suppressAfterT: Infinity,
      isPrimary: stateName === "calm",
      lockCam: lockCamParam || stateName === "calm_lock",
      hueOverride: null,
    };
  }
  if (stateName === "build" || stateName === "build_lock") {
    return {
      window: wBuild,
      captureT: wBuild.capture_t,
      suppressAfterT: Infinity,
      isPrimary: stateName === "build",
      lockCam: lockCamParam || stateName === "build_lock",
      hueOverride: null,
    };
  }
  if (stateName === "drop" || stateName === "drop_lock") {
    return {
      window: wDrop,
      captureT: wDrop.capture_t,
      suppressAfterT: Infinity,
      isPrimary: stateName === "drop",
      lockCam: lockCamParam || stateName === "drop_lock",
      hueOverride: null,
    };
  }
  if (stateName === "stress") {
    return {
      window: wStress,
      captureT: wStress.capture_t,
      suppressAfterT: Infinity,
      isPrimary: true,
      lockCam: lockCamParam,
      hueOverride: null,
    };
  }
  const hueMatch = /^hue([0-7])$/.exec(stateName);
  if (hueMatch) {
    const k = Number(hueMatch[1]);
    return {
      window: wDrop,
      captureT: wDrop.capture_t,
      suppressAfterT: Infinity,
      isPrimary: false,
      lockCam: true,
      hueOverride: k / 8.0,
    };
  }
  if (stateName === "idle") {
    return {
      window: { init: traces.defaults, events: [], duration: 30.0, capture_t: 30.0 },
      captureT: 30.0,
      suppressAfterT: 0,
      isPrimary: false,
      lockCam: lockCamParam,
      hueOverride: null,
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
      lockCam: lockCamParam,
      hueOverride: null,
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
      lockCam: lockCamParam,
      hueOverride: null,
    };
  }
  return {
    window: wCalm,
    captureT: wCalm.capture_t,
    suppressAfterT: Infinity,
    isPrimary: false,
    lockCam: lockCamParam,
    hueOverride: null,
  };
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

// Compute exact 3D world-space dispersion statistics from posBuf (called once after capture render).
async function measureDispersion(renderer, sim) {
  try {
    if (typeof renderer.getArrayBufferAsync !== "function") return null;
    const rawBuf = await renderer.getArrayBufferAsync(sim.posBuf.value);
    const data = new Float32Array(rawBuf);

    const cx = Math.cos(-RING_TILT_X);
    const sx = Math.sin(-RING_TILT_X);
    const cz = Math.cos(-RING_TILT_Z);
    const sz = Math.sin(-RING_TILT_Z);

    const ringRadii = [];
    const ringAbsY = [];
    const crustAlts = [];

    // Stride by 8 particles for fast exact distribution sampling across ring & crust tiers.
    for (let i = 0; i < TIER_CRUST_EMBER_END; i += 8) {
      const o = i * 4;
      const x = data[o];
      const y = data[o + 1];
      const z = data[o + 2];
      if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) continue;

      const isRing = i < TIER_MID_RING_END || (i >= TIER_CRUST_SHARD_END && i < TIER_RING_DUST_END);
      if (isRing) {
        // Inverse ring tilt: first undo Z, then undo X.
        const x1 = x * cz - y * sz;
        const y1 = x * sz + y * cz;
        const y0 = y1 * cx - z * sx;
        const z0 = y1 * sx + z * cx;
        ringRadii.push(Math.hypot(x1, z0));
        ringAbsY.push(Math.abs(y0));
      } else {
        const alt = Math.max(0, Math.hypot(x, y, z) - 1.0);
        crustAlts.push(alt);
      }
    }

    ringRadii.sort((a, b) => a - b);
    ringAbsY.sort((a, b) => a - b);
    crustAlts.sort((a, b) => a - b);

    const mean = (arr) => (arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0);
    const std = (arr, m) =>
      arr.length ? Math.sqrt(arr.reduce((s, v) => s + (v - m) * (v - m), 0) / arr.length) : 0;

    const rMean = mean(ringRadii);
    const rStd = std(ringRadii, rMean);
    const yMean = mean(ringAbsY);
    const cMean = mean(crustAlts);

    return {
      ringRadialMean: Number(rMean.toFixed(4)),
      ringRadialStd: Number(rStd.toFixed(4)),
      ringRadialP95: Number(percentile(ringRadii, 0.95).toFixed(4)),
      ringVerticalMean: Number(yMean.toFixed(4)),
      ringVerticalP95: Number(percentile(ringAbsY, 0.95).toFixed(4)),
      crustMeanAlt: Number(cMean.toFixed(4)),
      crustP95Alt: Number(percentile(crustAlts, 0.95).toFixed(4)),
      crustMaxAlt: Number((crustAlts[crustAlts.length - 1] || 0).toFixed(4)),
    };
  } catch (_err) {
    return null;
  }
}

async function main() {
  const params = new URLSearchParams(location.search);
  const stateName = params.get("state") || "calm";
  const width = Math.max(64, Number(params.get("w")) || 1920);
  const height = Math.max(64, Number(params.get("h")) || 1080);
  const internalScale = Math.min(1.0, Math.max(0.75, Number(params.get("scale")) || 0.875));
  const lockCamParam = params.get("lockCam") === "1" || params.get("lockCam") === "true";

  const traces = await (await fetch("./traces.json")).json();
  const addrs = traces.addrs;
  const plan = resolveStatePlan(stateName, traces, lockCamParam);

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
  if (plan.hueOverride !== null) {
    shaper.setHueOverride(plan.hueOverride);
  }
  const sim = createParticleSimulation(SEED);
  const sceneObj = createSwarmScene(renderer, sim, width, height, internalScale);

  // Advance Three.js NodeFrame.frameId explicitly on every manual render so PassNode and BloomNode
  // always execute honestly rather than blitting stale cached targets.
  function renderFullFrame() {
    renderer.info.reset();
    renderer._nodes.nodeFrame.update();
    renderer.info.frame = renderer._nodes.nodeFrame.frameId;
    sceneObj.renderPipeline.render();
  }

  function runSimulation(targetWindow, captureT, suppressAfterT, lockCam) {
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
    sceneObj.updateLookAndCamera(shaper.state, lockCam);
  }

  // ---- PRE-WARMING: compile single-pass scene + warm active state branches ----
  shaper.reset(traces.defaults);
  sim.syncUniforms(FIXED_DT, shaper.state);
  sceneObj.updateLookAndCamera(shaper.state, plan.lockCam);

  await renderer.compileAsync(sceneObj.scene, sceneObj.camera);
  renderer.compute(sim.initCompute);
  renderer.compute(sim.updateCompute);
  renderFullFrame();
  await waitGpuIdle(renderer);

  // Measure state-branch switch time (calm -> drop -> stress) to confirm zero cold compile hitch.
  const warmupStates = [traces.windows.calm, traces.windows.drop, traces.windows.stress];
  let switchCompileMs = 0;
  for (let i = 0; i < warmupStates.length; i++) {
    const w = warmupStates[i];
    shaper.reset(w.init);
    if (i > 0) shaper.applyPacket("/vj/shock", 1.5);
    if (i === 2) shaper.applyPacket("/vj/strobe", 1.0);
    shaper.step(FIXED_DT, false);
    sim.syncUniforms(FIXED_DT, shaper.state);
    sceneObj.updateLookAndCamera(shaper.state, plan.lockCam);

    const t0 = performance.now();
    renderer.compute(sim.updateCompute);
    renderFullFrame();
    await waitGpuIdle(renderer);
    const elapsed = performance.now() - t0;
    if (i > 0) switchCompileMs = Math.max(switchCompileMs, elapsed);
  }

  if (renderer._animation && typeof renderer._animation.stop === "function") {
    renderer._animation.stop();
  }

  // ---- DETERMINISTIC FIXED-STEP SIMULATION FOR TARGET STATE ----
  runSimulation(plan.window, plan.captureT, plan.suppressAfterT, plan.lockCam);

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
    runSimulation(plan.window, plan.captureT, plan.suppressAfterT, plan.lockCam);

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

  // Present the exact frozen capture frame inside requestAnimationFrame so WebGPU commits cleanly.
  await new Promise((resolve) => {
    requestAnimationFrame(() => {
      renderFullFrame();
      resolve();
    });
  });
  await waitGpuIdle(renderer);
  await nextRaf();

  let dispersion = null;
  if (DISPERSION_STATES.has(stateName)) {
    dispersion = await measureDispersion(renderer, sim);
  }

  window.__vjInfo = {
    backend: isWebGPU ? "webgpu" : "webgl2",
    width,
    height,
    internalScale,
    lockCam: plan.lockCam,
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
    dispersion,
    shaped: {
      level: Number(shaper.state.level.toFixed(3)),
      bass: Number(shaper.state.bass.toFixed(3)),
      beat: Number(shaper.state.beat.toFixed(3)),
      hue: Number(shaper.state.hue.toFixed(3)),
      intensity: Number(shaper.state.intensityNorm.toFixed(3)),
      agitation: Number(shaper.state.agitation.toFixed(3)),
      buildFactor: Number(shaper.state.buildFactor.toFixed(3)),
      rupture: Number(shaper.state.rupture.toFixed(3)),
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
