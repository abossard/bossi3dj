// Swarm production scene for three/kit v0.5 (Planet slot).
// Default-exports { name: "swarm", init(ctx), update(f), dispose() }.
//
// URL diagnostic flags (ignored in normal show runs):
//   ?layer=core|atm|ring|debris|dust|cities|stars|all   isolate individual draw layers
//   ?value=1                                            linear greyscale value pass (bloom off)
//   ?lockCam=1                                          disable autonomous camera/sun drift
//   ?diag_legacy_cities=1                               re-enable Round 2 right-limb cities for defect proof
//   ?no_compute_pool_fix=1                              disable compute timestamp pool pre-warm & drain (for kit audit)
//   ?no_discard=1                                       disable empty quad corner discard (for A/B GPU profiling)

import { createControlShaper } from "./controls.js";
import { createParticleSimulation, PARTICLE_COUNT } from "./simulation.js";
import { createSwarmMaterials } from "./materials.js";

function parseQueryOptions() {
  if (typeof location === "undefined") {
    return {
      layer: "all",
      valueMode: false,
      lockCam: false,
      diagLegacyCities: false,
      noComputePoolFix: false,
      noDiscard: false,
      stillMode: false,
    };
  }
  const q = new URLSearchParams(location.search);
  const rawLayer = (q.get("layer") || "all").toLowerCase();
  const validLayers = new Set(["all", "core", "atm", "ring", "debris", "dust", "cities", "far_dust", "stars"]);
  const rawStill = q.get("still");
  return {
    layer: validLayers.has(rawLayer) ? rawLayer : "all",
    valueMode: q.get("value") === "1" || q.get("value") === "true",
    lockCam: q.get("lockCam") === "1" || q.get("lockCam") === "true",
    diagLegacyCities: q.get("diag_legacy_cities") === "1",
    noComputePoolFix: q.get("no_compute_pool_fix") === "1",
    noDiscard: q.get("no_discard") === "1",
    stillMode: rawStill !== null && rawStill !== "" && rawStill !== "0" && rawStill !== "false",
  };
}

export default {
  name: "swarm",

  async init(ctx) {
    const opts = parseQueryOptions();
    const shaper = createControlShaper({
      seed: ctx.seed,
      random: ctx.random,
      lockCam: opts.lockCam,
    });
    const sim = createParticleSimulation(ctx.seed, {
      diagLegacyCities: opts.diagLegacyCities,
    });
    const mats = createSwarmMaterials(sim, ctx.width, ctx.height, {
      valueMode: opts.valueMode,
      layer: opts.layer,
      noDiscard: opts.noDiscard,
    });

    // Attach optional linear-HDR grade hook ONCE in init (driven purely by uniforms).
    ctx.post.grade = mats.gradeFn;
    ctx.post.exposure = 1.0;
    ctx.post.bloom.strength = opts.valueMode || opts.layer !== "all" ? 0.0 : 0.34;
    ctx.post.bloom.threshold = 0.96;
    ctx.post.bloom.radius = 0.38;

    const renderer = ctx.renderer;
    const backend = renderer.backend;
    const canTimestamp =
      backend?.isWebGPUBackend === true &&
      typeof backend.hasFeature === "function" &&
      backend.hasFeature("timestamp-query");

    // Pre-compile all compute pipelines (initCompute & updateCompute) AND pre-allocate
    // WebGPUBackend's timestampQueryPool.compute during init so frame 1 after createPost()
    // sets backend.trackTimestamp=true triggers ZERO post-init createBuffer / createComputePipeline calls.
    const prevTrack = Boolean(backend?.trackTimestamp);
    if (!opts.noComputePoolFix && canTimestamp) {
      backend.trackTimestamp = true;
    }

    sim.syncUniforms(1 / 60, shaper.state);
    renderer.compute(sim.initCompute);
    renderer.compute(sim.updateCompute);

    // Pre-compile every render pipeline across the scene graph before frame 0.
    await renderer.compileAsync(mats.scene, mats.camera);

    const queue = backend?.device?.queue;
    if (queue && typeof queue.onSubmittedWorkDone === "function") {
      await queue.onSubmittedWorkDone();
    }

    if (!opts.noComputePoolFix && canTimestamp) {
      const cPool = backend.timestampQueryPool?.compute;
      if (cPool && cPool.currentQueryIndex > 0) {
        await cPool.resolveQueriesAsync();
      }
      backend.trackTimestamp = prevTrack;
    }

    // Re-initialize deterministic t=0 particle state cleanly after pipeline warm-up.
    shaper.reset(null);
    sim.syncUniforms(1 / 60, shaper.state);
    renderer.compute(sim.initCompute);
    mats.syncLookAndCamera(shaper.state, ctx);

    if (queue && typeof queue.onSubmittedWorkDone === "function") {
      await queue.onSubmittedWorkDone();
    }

    // Zero-allocation compute timestamp pool drain (works around three/kit/runtime/post/timing.js
    // never resolving backend.timestampQueryPool.compute, preventing 1024-dispatch overflows & GC spikes).
    let computeResolveInFlight = false;
    let lastComputeGpuMs = 0;
    let computeResolvedCount = 0;
    let computeOverflowPrevented = 0;
    let updateCalls = 0;
    let lastUpdateStartMs = 0;

    const onComputeResolved = (dur) => {
      computeResolveInFlight = false;
      if (typeof dur === "number" && Number.isFinite(dur) && dur >= 0) {
        lastComputeGpuMs = dur;
      }
      computeResolvedCount += 1;
    };
    const onComputeResolveErr = () => {
      computeResolveInFlight = false;
    };

    const debugState = {
      name: "swarm",
      particleCount: PARTICLE_COUNT,
      options: opts,
      get computeGpuMs() { return lastComputeGpuMs; },
      get computeResolvedCount() { return computeResolvedCount; },
      get computeOverflowPrevented() { return computeOverflowPrevented; },
      get updateCalls() { return updateCalls; },
      get lastUpdateStartMs() { return lastUpdateStartMs; },
      get computeQueryIndex() { return backend?.timestampQueryPool?.compute?.currentQueryIndex ?? -1; },
      get shaped() { return shaper.state; },
      get worldPerPxAt1() { return mats.uniforms.uWorldPerPxAt1.value; },
      get sunDir() { return mats.uniforms.uSunDir.value; },
      renderer,
      sim,
      mats,
      shaper,
    };
    if (typeof window !== "undefined") {
      window.__swarmDebug = debugState;
    }

    this._ctx = ctx;
    this._opts = opts;
    this._shaper = shaper;
    this._sim = sim;
    this._mats = mats;
    this._onComputeResolved = onComputeResolved;
    this._onComputeResolveErr = onComputeResolveErr;
    this._markUpdateStart = () => {
      lastUpdateStartMs = typeof performance !== "undefined" ? performance.now() : 0;
    };
    this._stepComputePool = () => {
      updateCalls += 1;
      if (opts.noComputePoolFix) return;
      const cPool = backend?.timestampQueryPool?.compute;
      if (!cPool) return;
      // In ?still=1&t=30 synchronous loops (1800 dispatches with no microtask yields), prevent
      // overflowing the 2048-query pool (1024 dispatches) while mapAsync cannot complete yet.
      if (opts.stillMode) {
        if (cPool.currentQueryIndex >= 1900) {
          cPool.currentQueryIndex = 0;
          cPool.queryOffsets.clear();
          computeOverflowPrevented += 1;
        }
        return;
      }
      // In live mode, drain compute timestamps non-blockingly every 8 frames (16 queries << 2048).
      if (
        !computeResolveInFlight &&
        !cPool.pendingResolve &&
        cPool.currentQueryIndex >= 16 &&
        cPool.resultBuffer &&
        cPool.resultBuffer.mapState === "unmapped"
      ) {
        computeResolveInFlight = true;
        cPool.resolveQueriesAsync().then(onComputeResolved, onComputeResolveErr);
      }
    };

    return { scene: mats.scene, camera: mats.camera };
  },

  update(f) {
    this._markUpdateStart();
    const shaped = this._shaper.step(f);
    this._sim.syncUniforms(f.dt, shaped);
    this._ctx.renderer.compute(this._sim.updateCompute);
    this._stepComputePool();
    this._mats.syncLookAndCamera(shaped, this._ctx);
  },

  dispose() {
    this._mats?.dispose();
    this._sim?.dispose();
    if (typeof window !== "undefined" && window.__swarmDebug) {
      delete window.__swarmDebug;
    }
  },
};
