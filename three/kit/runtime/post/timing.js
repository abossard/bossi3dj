// Non-blocking WebGPU per-pass timestamp reader with frame-interval fallback.
// Allocates zero JS objects and zero GPU resources on the hot render path.

const RING_SIZE = 8;

function makeSlot() {
  return {
    frame: -1,
    sceneStart: 0,
    sceneEnd: -1,
    bloomStart: 0,
    bloomEnd: -1,
    compositeStart: 0,
    compositeEnd: -1,
    aaStart: 0,
    aaEnd: -1,
    outputStart: 0,
    outputEnd: -1,
    scaled: false,
  };
}

// Parse "r:<callIdx>:<ctxId>:f<frame>" without allocating regex match arrays.
function parseUid(uid, out) {
  if (uid.charCodeAt(0) !== 114 || uid.charCodeAt(1) !== 58) return false; // "r:"
  const c1 = uid.indexOf(":", 2);
  if (c1 < 0) return false;
  const fPos = uid.lastIndexOf(":f");
  if (fPos < c1) return false;
  out.callIdx = Number(uid.slice(2, c1));
  out.frame = Number(uid.slice(fPos + 2));
  return Number.isFinite(out.callIdx) && Number.isFinite(out.frame);
}

export function createTimingTracker(renderer, onSample) {
  const backend = renderer.backend;
  let timestampSupported = false;

  if (backend?.isWebGPUBackend === true && typeof backend.hasFeature === "function") {
    if (backend.hasFeature("timestamp-query")) {
      // WebGPUBackend.init already requested 'timestamp-query' on the GPUDevice when supported.
      backend.trackTimestamp = true;
      timestampSupported = true;
    }
  }

  const passes = { scene: 0, bloom: 0, composite: 0, aa: 0, upscale: 0, output: 0 };
  const telemetry = {
    timestampSupported,
    totalGpuMs: 0,
    frameMs: 0,
    scale: 1,
    scaleLocked: false,
    passes,
    resolvedCount: 0,
  };

  const ring = [];
  for (let i = 0; i < RING_SIZE; i++) ring.push(makeSlot());
  let ringHead = 0;
  let activeSlot = ring[0];
  let prevNow = 0;
  let resolveInFlight = false;
  const parsed = { callIdx: 0, frame: 0 };

  function beginFrame(now, scaled = false) {
    if (prevNow > 0) {
      const dt = now - prevNow;
      if (dt > 0 && dt < 500) {
        telemetry.frameMs = telemetry.frameMs === 0 ? dt : telemetry.frameMs + 0.2 * (dt - telemetry.frameMs);
      }
    }
    prevNow = now;

    activeSlot = ring[ringHead];
    ringHead = (ringHead + 1) % RING_SIZE;
    activeSlot.frame = renderer.info.frame;
    activeSlot.sceneStart = 0;
    activeSlot.sceneEnd = -1;
    activeSlot.bloomStart = 0;
    activeSlot.bloomEnd = -1;
    activeSlot.compositeStart = 0;
    activeSlot.compositeEnd = -1;
    activeSlot.aaStart = 0;
    activeSlot.aaEnd = -1;
    activeSlot.outputStart = 0;
    activeSlot.outputEnd = -1;
    activeSlot.scaled = scaled;
  }

  function markPassStart(stage) {
    const start = renderer.info.render.frameCalls + 1;
    if (stage === "scene") activeSlot.sceneStart = start;
    else if (stage === "bloom") activeSlot.bloomStart = start;
    else if (stage === "composite") activeSlot.compositeStart = start;
    else if (stage === "aa") activeSlot.aaStart = start;
    else if (stage === "output") activeSlot.outputStart = start;
  }

  function markPassEnd(stage) {
    const end = renderer.info.render.frameCalls;
    if (stage === "scene") activeSlot.sceneEnd = end;
    else if (stage === "bloom") activeSlot.bloomEnd = end;
    else if (stage === "composite") activeSlot.compositeEnd = end;
    else if (stage === "aa") activeSlot.aaEnd = end;
    else if (stage === "output") activeSlot.outputEnd = end;
  }

  function readFrameFromPool(pool, targetFrame) {
    // Find the newest ring slot recorded for targetFrame (scans backwards from most recent).
    let slot = null;
    for (let k = 1; k <= RING_SIZE; k++) {
      const candidate = ring[(ringHead - k + RING_SIZE) % RING_SIZE];
      if (candidate.frame === targetFrame && candidate.outputEnd >= candidate.outputStart) {
        slot = candidate;
        break;
      }
    }
    if (slot === null) return false;

    let sceneMs = 0;
    let bloomMs = 0;
    let compositeMs = 0;
    let aaMs = 0;
    let outputMs = 0;
    let matched = 0;

    pool.timestamps.forEach((duration, uid) => {
      if (!parseUid(uid, parsed) || parsed.frame !== targetFrame) return;
      const idx = parsed.callIdx;
      const d = Number.isFinite(duration) && duration >= 0 ? duration : 0;
      if (idx >= slot.sceneStart && idx <= slot.sceneEnd) {
        sceneMs += d;
        matched++;
      } else if (idx >= slot.bloomStart && idx <= slot.bloomEnd) {
        bloomMs += d;
        matched++;
      } else if (idx >= slot.compositeStart && idx <= slot.compositeEnd) {
        compositeMs += d;
        matched++;
      } else if (idx >= slot.aaStart && idx <= slot.aaEnd) {
        aaMs += d;
        matched++;
      } else if (idx >= slot.outputStart && idx <= slot.outputEnd) {
        outputMs += d;
        matched++;
      }
    });

    if (matched === 0) return false;

    passes.scene = sceneMs;
    passes.bloom = bloomMs;
    passes.composite = compositeMs;
    passes.aa = aaMs;
    passes.upscale = slot.scaled ? outputMs : 0;
    passes.output = outputMs;
    telemetry.totalGpuMs = sceneMs + bloomMs + compositeMs + aaMs + outputMs;
    telemetry.resolvedCount += 1;
    return true;
  }

  function onResolved() {
    resolveInFlight = false;
    const pool = backend?.timestampQueryPool?.render;
    const frames = pool?.frames;
    if (!pool || !frames || frames.length === 0) return;
    // Process every frame in the resolved batch in chronological order so multi-frame mapAsync
    // latency never discards samples or slows the scale controller.
    for (let i = 0; i < frames.length; i++) {
      if (readFrameFromPool(pool, frames[i]) && onSample) {
        onSample(telemetry.totalGpuMs, true);
      }
    }
  }

  function onResolveError() {
    resolveInFlight = false;
  }

  function endFrame() {
    if (timestampSupported) {
      const pool = backend?.timestampQueryPool?.render;
      if (
        pool &&
        !resolveInFlight &&
        !pool.pendingResolve &&
        pool.currentQueryIndex > 0 &&
        pool.resultBuffer &&
        pool.resultBuffer.mapState === "unmapped"
      ) {
        resolveInFlight = true;
        pool.resolveQueriesAsync().then(onResolved, onResolveError);
      }
    } else if (telemetry.frameMs > 0 && onSample) {
      onSample(telemetry.frameMs, false);
    }
  }

  async function resolveNow() {
    if (!timestampSupported) return telemetry;
    const pool = backend?.timestampQueryPool?.render;
    if (!pool) return telemetry;
    if (pool.pendingResolve) {
      await pool.pendingResolve;
    }
    if (pool.currentQueryIndex > 0) {
      await pool.resolveQueriesAsync();
    }
    const frames = pool.frames;
    if (frames && frames.length > 0) {
      readFrameFromPool(pool, frames[frames.length - 1]);
    }
    return telemetry;
  }

  return {
    telemetry,
    get timestampSupported() { return timestampSupported; },
    beginFrame,
    markPassStart,
    markPassEnd,
    endFrame,
    resolveNow,
  };
}
