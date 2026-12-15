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

  const passes = { scene: 0, bloom: 0, composite: 0, aa: 0, upscale: 0, output: 0, compute: 0 };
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

  // Apple Silicon (TBDR) overlaps the render passes of one frame, so their durations must not be summed.
  // Each pool keeps only durations, so the raw start and end times are copied as three.js maps its result
  // buffer; a stage, and the whole frame, is then the span from its earliest start to its latest end.
  function rawTimes(pool) {
    if (pool.kitRaw) return pool.kitRaw;
    const st = { raw: new BigUint64Array(pool.maxQueries), offsets: new Map(), expecting: false, have: false };
    const buffer = pool.resultBuffer;
    const getMappedRange = buffer.getMappedRange.bind(buffer);
    buffer.getMappedRange = (offset, size) => {
      const range = getMappedRange(offset, size);
      if (st.expecting) {
        st.raw.set(new BigUint64Array(range));
        st.have = true;
        st.expecting = false;
      }
      return range;
    };
    pool.kitRaw = st;
    return st;
  }

  function idle(pool) {
    return pool && !pool.pendingResolve && pool.currentQueryIndex > 0 && pool.resultBuffer && pool.resultBuffer.mapState === "unmapped";
  }

  function startResolve(pool) {
    const st = rawTimes(pool);
    st.offsets.clear();
    pool.queryOffsets.forEach((offset, uid) => st.offsets.set(uid, offset));
    st.have = false;
    st.expecting = true;
    return pool.resolveQueriesAsync();
  }

  const span = { scene: [0, 0], bloom: [0, 0], composite: [0, 0], aa: [0, 0], output: [0, 0], compute: [0, 0] };

  function widen(stage, startMs, endMs) {
    const sp = span[stage];
    if (startMs < sp[0]) sp[0] = startMs;
    if (endMs > sp[1]) sp[1] = endMs;
  }

  function stageMs(stage) {
    const sp = span[stage];
    return sp[1] > sp[0] ? sp[1] - sp[0] : 0;
  }

  function collect(st, targetFrame, slot) {
    if (!st || !st.have) return 0;
    let matched = 0;
    st.offsets.forEach((offset, uid) => {
      const isCompute = uid.charCodeAt(0) === 99; // "c:"
      if (isCompute) {
        const fPos = uid.lastIndexOf(":f");
        if (fPos < 0 || Number(uid.slice(fPos + 2)) !== targetFrame) return;
      } else if (!parseUid(uid, parsed) || parsed.frame !== targetFrame) return;
      const startMs = Number(st.raw[offset]) / 1e6;
      const endMs = Number(st.raw[offset + 1]) / 1e6;
      if (!(endMs >= startMs) || startMs <= 0) return;
      let stage = null;
      if (isCompute) stage = "compute";
      else {
        const idx = parsed.callIdx;
        if (idx >= slot.sceneStart && idx <= slot.sceneEnd) stage = "scene";
        else if (idx >= slot.bloomStart && idx <= slot.bloomEnd) stage = "bloom";
        else if (idx >= slot.compositeStart && idx <= slot.compositeEnd) stage = "composite";
        else if (idx >= slot.aaStart && idx <= slot.aaEnd) stage = "aa";
        else if (idx >= slot.outputStart && idx <= slot.outputEnd) stage = "output";
      }
      if (stage === null) return;
      widen(stage, startMs, endMs);
      matched++;
    });
    return matched;
  }

  function readFrame(renderSt, computeSt, targetFrame) {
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
    for (const stage in span) {
      span[stage][0] = Infinity;
      span[stage][1] = -Infinity;
    }
    if (collect(renderSt, targetFrame, slot) === 0) return false;
    collect(computeSt, targetFrame, slot);

    let first = Infinity;
    let last = -Infinity;
    for (const stage in span) {
      if (span[stage][1] < span[stage][0]) continue;
      if (span[stage][0] < first) first = span[stage][0];
      if (span[stage][1] > last) last = span[stage][1];
    }
    passes.scene = stageMs("scene");
    passes.bloom = stageMs("bloom");
    passes.composite = stageMs("composite");
    passes.aa = stageMs("aa");
    passes.output = stageMs("output");
    passes.upscale = slot.scaled ? passes.output : 0;
    passes.compute = stageMs("compute");
    telemetry.totalGpuMs = last > first ? last - first : 0;
    telemetry.resolvedCount += 1;
    return true;
  }

  function onResolved() {
    resolveInFlight = false;
    const renderPool = backend?.timestampQueryPool?.render;
    const computePool = backend?.timestampQueryPool?.compute;
    const frames = renderPool?.frames;
    if (!renderPool || !frames || frames.length === 0) return;
    const renderSt = renderPool.kitRaw;
    const computeSt = computePool ? computePool.kitRaw : null;
    // Every frame of the batch, in order, so mapAsync latency never discards samples.
    for (let i = 0; i < frames.length; i++) {
      if (readFrame(renderSt, computeSt, frames[i]) && onSample) onSample(telemetry.totalGpuMs, true);
    }
  }

  function onResolveError() {
    resolveInFlight = false;
    for (const pool of [backend?.timestampQueryPool?.render, backend?.timestampQueryPool?.compute]) {
      if (pool && pool.kitRaw) pool.kitRaw.expecting = false;
    }
  }

  function endFrame() {
    if (timestampSupported) {
      const renderPool = backend?.timestampQueryPool?.render;
      const computePool = backend?.timestampQueryPool?.compute;
      if (!resolveInFlight && idle(renderPool)) {
        resolveInFlight = true;
        const pending = [startResolve(renderPool)];
        if (idle(computePool)) pending.push(startResolve(computePool));
        Promise.all(pending).then(onResolved, onResolveError);
      }
    } else if (telemetry.frameMs > 0 && onSample) {
      onSample(telemetry.frameMs, false);
    }
  }

  async function resolveNow() {
    if (!timestampSupported) return telemetry;
    const renderPool = backend?.timestampQueryPool?.render;
    const computePool = backend?.timestampQueryPool?.compute;
    if (!renderPool) return telemetry;
    for (const pool of [renderPool, computePool]) {
      if (pool && pool.pendingResolve) await pool.pendingResolve;
    }
    const pending = [];
    for (const pool of [renderPool, computePool]) {
      if (idle(pool)) pending.push(startResolve(pool));
    }
    await Promise.all(pending);
    const frames = renderPool.frames;
    if (frames && frames.length > 0) {
      readFrame(renderPool.kitRaw, computePool ? computePool.kitRaw : null, frames[frames.length - 1]);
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
