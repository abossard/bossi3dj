// Swarm production scene for three/kit v0.7 (Planet slot).
// Default-exports { name: "swarm", init(ctx), update(f), dispose() }.
//
// URL diagnostic flags (ignored in normal show runs):
//   ?layer=core|atm|ring|debris|dust|cities|stars|all   isolate individual draw layers
//   ?value=1                                            linear greyscale value pass (bloom off)
//   ?lockCam=1                                          disable autonomous camera/sun drift
//   ?diag_legacy_cities=1                               re-enable Round 2 right-limb cities for defect proof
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
      noDiscard: false,
    };
  }
  const q = new URLSearchParams(location.search);
  const rawLayer = (q.get("layer") || "all").toLowerCase();
  const validLayers = new Set(["all", "core", "atm", "ring", "debris", "dust", "cities", "far_dust", "stars"]);
  return {
    layer: validLayers.has(rawLayer) ? rawLayer : "all",
    valueMode: q.get("value") === "1" || q.get("value") === "true",
    lockCam: q.get("lockCam") === "1" || q.get("lockCam") === "true",
    diagLegacyCities: q.get("diag_legacy_cities") === "1",
    noDiscard: q.get("no_discard") === "1",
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

    // Pre-compile compute pipelines and render pipelines during init (kit v0.7 enables
    // backend.trackTimestamp before init and drains compute/render pools after createPost).
    sim.syncUniforms(1 / 60, shaper.state);
    renderer.compute(sim.initCompute);
    renderer.compute(sim.updateCompute);

    await renderer.compileAsync(mats.scene, mats.camera);

    const queue = backend?.device?.queue;
    if (queue && typeof queue.onSubmittedWorkDone === "function") {
      await queue.onSubmittedWorkDone();
    }

    // Re-initialize deterministic t=0 particle state cleanly after pipeline warm-up.
    shaper.reset(null);
    sim.syncUniforms(1 / 60, shaper.state);
    renderer.compute(sim.initCompute);
    mats.syncLookAndCamera(shaper.state, ctx);

    if (queue && typeof queue.onSubmittedWorkDone === "function") {
      await queue.onSubmittedWorkDone();
    }

    let updateCalls = 0;
    let lastUpdateStartMs = 0;

    const debugState = {
      name: "swarm",
      particleCount: PARTICLE_COUNT,
      options: opts,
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
    this._markUpdateStart = () => {
      updateCalls += 1;
      lastUpdateStartMs = typeof performance !== "undefined" ? performance.now() : 0;
    };

    return { scene: mats.scene, camera: mats.camera };
  },

  update(f) {
    this._markUpdateStart();
    const shaped = this._shaper.step(f);
    this._sim.syncUniforms(f.dt, shaped);
    this._ctx.renderer.compute(this._sim.updateCompute);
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
