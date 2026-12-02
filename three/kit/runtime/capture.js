// Sends each final frame to the host for Syphon.
// WebGPU ipc: pre-allocated GPUBuffer ring (FREE -> ENCODING -> MAPPING -> SENDING -> FREE), zero per-frame allocations.
// WebGL2 ipc: gl.readPixels fallback sending bottom-up rgba8. sck: periodic rAF count report.

export const SLOT_FREE = "FREE";
export const SLOT_ENCODING = "ENCODING";
export const SLOT_MAPPING = "MAPPING";
export const SLOT_SENDING = "SENDING";

const DOWNSAMPLE_WGSL = /* wgsl */ `
struct VSOut {
  @builtin(position) pos: vec4f,
  @location(0) uv: vec2f,
};
@vertex fn vs(@builtin(vertex_index) vid: u32) -> VSOut {
  var pos = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
  var uv = array<vec2f, 3>(vec2f(0.0, 1.0), vec2f(2.0, 1.0), vec2f(0.0, -1.0));
  var o: VSOut;
  o.pos = vec4f(pos[vid], 0.0, 1.0);
  o.uv = uv[vid];
  return o;
}
@group(0) @binding(0) var srcSamp: sampler;
@group(0) @binding(1) var srcTex: texture_2d<f32>;
@fragment fn fs(in: VSOut) -> @location(0) vec4f {
  return textureSample(srcTex, srcSamp, in.uv);
}
`;

export function alignBytesPerRow(width, bytesPerTexel = 4) {
  const unpadded = width * bytesPerTexel;
  return Math.ceil(unpadded / 256) * 256;
}

export function normalizePixelFormat(gpuFormat) {
  if (gpuFormat === "bgra8unorm" || gpuFormat === "bgra8unorm-srgb" || gpuFormat === "bgra8") {
    return "bgra8";
  }
  if (gpuFormat === "rgba8unorm" || gpuFormat === "rgba8unorm-srgb" || gpuFormat === "rgba8") {
    return "rgba8";
  }
  return "bgra8";
}

function parseSizePair(raw, maxW, maxH) {
  if (!raw || typeof raw !== "string") return null;
  const parts = raw.toLowerCase().split("x");
  if (parts.length !== 2) return null;
  const w = Number(parts[0]);
  const h = Number(parts[1]);
  if (!Number.isInteger(w) || !Number.isInteger(h) || w <= 0 || h <= 0 || w > maxW || h > maxH) {
    return null;
  }
  return { width: w, height: h };
}

export function parseSlotGeneration(pathname = "") {
  if (typeof pathname !== "string") return null;
  const match = pathname.match(/^\/?__slot\/[^/]+\/(\d+)(?:\/|$)/);
  if (!match) return null;
  const g = Number(match[1]);
  return Number.isInteger(g) && g > 0 ? g : null;
}

export function parseCaptureOptions(opts = {}, searchString = "") {
  const query = new URLSearchParams(searchString || "");
  const width = opts.width || 1920;
  const height = opts.height || 1080;

  const rawRing = opts.ringDepth ?? (query.has("capture_ring") ? Number(query.get("capture_ring")) : 3);
  const ringDepth = Math.max(2, Math.min(4, Number.isInteger(rawRing) ? rawRing : 3));

  const rawInFlight =
    opts.maxInFlight ?? (query.has("capture_inflight") ? Number(query.get("capture_inflight")) : 1);
  const maxInFlight = Math.max(1, Math.min(ringDepth, Number.isInteger(rawInFlight) ? rawInFlight : 1));

  const rawStaging = opts.stagingMode ?? query.get("capture_staging") ?? "direct";
  const stagingMode = rawStaging === "copy" ? "copy" : "direct";

  const queryTransfer = parseSizePair(query.get("capture_transfer"), width, height);
  const transferWidth = opts.transferWidth || queryTransfer?.width || width;
  const transferHeight = opts.transferHeight || queryTransfer?.height || height;

  return { ringDepth, maxInFlight, stagingMode, transferWidth, transferHeight };
}

// Pure slot state machine: FREE -> ENCODING -> MAPPING -> SENDING -> FREE.
// Separates ring ownership and backpressure accounting from GPU/IPC side effects.
export function createRingStateMachine(ringDepth = 3, maxInFlight = 1) {
  const slots = [];
  for (let i = 0; i < ringDepth; i++) {
    slots.push({ id: i, state: SLOT_FREE, mapped: false });
  }
  let nextIdx = 0;
  let activeSends = 0;
  let queuedId = -1;
  let droppedReadback = 0;
  let droppedIpc = 0;

  function acquireForEncode() {
    for (let offset = 0; offset < ringDepth; offset++) {
      const idx = (nextIdx + offset) % ringDepth;
      if (slots[idx].state === SLOT_FREE) {
        slots[idx].state = SLOT_ENCODING;
        nextIdx = (idx + 1) % ringDepth;
        return idx;
      }
    }
    droppedReadback += 1;
    return -1;
  }

  function finishEncode(id) {
    if (slots[id].state !== SLOT_ENCODING) {
      throw new Error(`slot ${id} expected ${SLOT_ENCODING}, got ${slots[id].state}`);
    }
    slots[id].state = SLOT_MAPPING;
  }

  // Returns { action: "send" | "queue" | "drop_previous_and_queue", unmapId: number }.
  function finishMap(id) {
    if (slots[id].state !== SLOT_MAPPING) {
      throw new Error(`slot ${id} expected ${SLOT_MAPPING}, got ${slots[id].state}`);
    }
    slots[id].mapped = true;
    if (activeSends < maxInFlight) {
      slots[id].state = SLOT_SENDING;
      activeSends += 1;
      return { action: "send", unmapId: -1 };
    }
    const staleId = queuedId;
    queuedId = id;
    if (staleId !== -1) {
      slots[staleId].mapped = false;
      slots[staleId].state = SLOT_FREE;
      droppedIpc += 1;
      return { action: "drop_previous_and_queue", unmapId: staleId };
    }
    return { action: "queue", unmapId: -1 };
  }

  // Used in "copy" staging mode: copies mapped bytes to staging and frees the GPUBuffer before IPC completes.
  function releaseBufferForStagedSend(id) {
    if (slots[id].state !== SLOT_SENDING) {
      throw new Error(`slot ${id} expected ${SLOT_SENDING}, got ${slots[id].state}`);
    }
    slots[id].mapped = false;
    slots[id].state = SLOT_FREE;
  }

  // Called when an IPC send settles. Returns next queued slot id to send immediately, or -1.
  function finishSend(id, bufferAlreadyFreed = false) {
    if (!bufferAlreadyFreed) {
      if (slots[id].state !== SLOT_SENDING) {
        throw new Error(`slot ${id} expected ${SLOT_SENDING}, got ${slots[id].state}`);
      }
      slots[id].mapped = false;
      slots[id].state = SLOT_FREE;
    }
    if (activeSends > 0) activeSends -= 1;
    if (queuedId !== -1 && activeSends < maxInFlight) {
      const promoteId = queuedId;
      queuedId = -1;
      slots[promoteId].state = SLOT_SENDING;
      activeSends += 1;
      return promoteId;
    }
    return -1;
  }

  function abortSlot(id) {
    if (id < 0 || id >= ringDepth) return;
    const wasSending = slots[id].state === SLOT_SENDING;
    if (queuedId === id) queuedId = -1;
    slots[id].mapped = false;
    slots[id].state = SLOT_FREE;
    if (wasSending && activeSends > 0) activeSends -= 1;
  }

  function snapshot() {
    return {
      ringDepth,
      maxInFlight,
      activeSends,
      queuedId,
      droppedReadback,
      droppedIpc,
      states: slots.map((s) => s.state),
    };
  }

  return {
    slots,
    acquireForEncode,
    finishEncode,
    finishMap,
    releaseBufferForStagedSend,
    finishSend,
    abortSlot,
    snapshot,
    get droppedReadback() { return droppedReadback; },
    get droppedIpc() { return droppedIpc; },
    get activeSends() { return activeSends; },
  };
}

function createSampleRing(capacity = 2048) {
  const buf = new Float64Array(capacity);
  let count = 0;
  let total = 0;
  let cursor = 0;
  return {
    push(v) {
      if (!Number.isFinite(v) || v < 0) return;
      buf[cursor] = v;
      cursor = (cursor + 1) % capacity;
      if (count < capacity) count += 1;
      total += 1;
    },
    summarize() {
      if (count === 0) return null;
      const arr = Array.from(buf.subarray(0, count)).sort((a, b) => a - b);
      const pct = (p) => {
        if (arr.length === 1) return arr[0];
        const idx = p * (arr.length - 1);
        const lo = Math.floor(idx);
        const hi = Math.ceil(idx);
        return arr[lo] * (1 - (idx - lo)) + arr[hi] * (idx - lo);
      };
      let sum = 0;
      for (let i = 0; i < arr.length; i++) sum += arr[i];
      const r4 = (x) => Math.round(x * 10000) / 10000;
      return {
        count: total,
        window_count: arr.length,
        p50: r4(pct(0.5)),
        p95: r4(pct(0.95)),
        p99: r4(pct(0.99)),
        max: r4(arr[arr.length - 1]),
        mean: r4(sum / arr.length),
      };
    },
  };
}

function createWebGPUCapture(renderer, { invoke, width, height, generation, ...rest }) {
  const search = typeof globalThis.location?.search === "string" ? globalThis.location.search : "";
  const cfg = parseCaptureOptions({ width, height, ...rest }, search);
  const device = renderer.backend.device;
  const context = renderer.backend.context;

  const transferW = cfg.transferWidth;
  const transferH = cfg.transferHeight;
  const bytesPerRow = alignBytesPerRow(transferW, 4);
  const bufferSize = bytesPerRow * transferH;

  const sm = createRingStateMachine(cfg.ringDepth, cfg.maxInFlight);
  const gpuSlots = [];
  for (let i = 0; i < cfg.ringDepth; i++) {
    const buffer = device.createBuffer({
      size: bufferSize,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
      label: `kit-capture-ring-${i}`,
    });
    const headers = {
      "x-pixel-format": "bgra8",
      "x-orientation": "top-down",
      "x-backend": "webgpu",
      "x-width": String(transferW),
      "x-height": String(transferH),
      "x-bytes-per-row": String(bytesPerRow),
      "x-read-ms": "0",
      "x-encode-ms": "0",
      "x-map-ms": "0",
      "x-prev-total-ms": "-1",
      "x-prev-ipc-ms": "-1",
      "x-prev-overhead-ms": "-1",
      "x-rendered": "0",
      "x-dropped": "0",
      "x-dropped-readback": "0",
    };
    if (generation !== null && generation !== undefined) {
      headers["x-generation"] = String(generation);
    }
    gpuSlots.push({
      id: i,
      buffer,
      headers,
      invokeOpts: { headers },
      frameStartMs: 0,
      encodeMs: 0,
      submitMs: 0,
      mapWaitMs: 0,
      copyMs: 0,
      frameNumber: 0,
      pixelFormat: "bgra8",
    });
  }

  // Pre-allocated staging buffers for "copy" staging mode (zero per-frame allocations).
  const stagingPool = [];
  if (cfg.stagingMode === "copy") {
    for (let i = 0; i < cfg.maxInFlight; i++) {
      stagingPool.push({ inUse: false, bytes: new Uint8Array(bufferSize) });
    }
  }

  // Lazy downsample pipeline for internal-resolution transfer (transferW/H < canvas W/H).
  // WebGPUBackend configures the canvas swapchain with RENDER_ATTACHMENT | COPY_SRC only (no TEXTURE_BINDING),
  // so copy swapTex -> srcCopyTex (GPU-only blit) before sampling it in the downsample render pass.
  let downFormat = null;
  let downSrcW = 0;
  let downSrcH = 0;
  let srcCopyTex = null;
  let downTexture = null;
  let downView = null;
  let downPipeline = null;
  let downSampler = null;
  let downBindGroup = null;
  const downPassAttachment = {
    view: null,
    loadOp: "clear",
    storeOp: "store",
    clearValue: { r: 0, g: 0, b: 0, a: 1 },
  };
  const downPassDesc = { colorAttachments: [downPassAttachment] };
  const copyToSampleOrigin = { x: 0, y: 0, z: 0 };
  const copyToSampleSrc = { texture: null, mipLevel: 0, origin: copyToSampleOrigin };
  const copyToSampleDst = { texture: null, mipLevel: 0, origin: copyToSampleOrigin };
  const copyToSampleExtent = { width: width, height: height, depthOrArrayLayers: 1 };

  function ensureDownsampleResources(format, srcW, srcH) {
    if (downPipeline && downFormat === format && downSrcW === srcW && downSrcH === srcH) return;
    if (srcCopyTex) srcCopyTex.destroy();
    if (downTexture) downTexture.destroy();
    downFormat = format;
    downSrcW = srcW;
    downSrcH = srcH;

    srcCopyTex = device.createTexture({
      size: { width: srcW, height: srcH, depthOrArrayLayers: 1 },
      format,
      usage: GPUTextureUsage.COPY_DST | GPUTextureUsage.TEXTURE_BINDING,
      label: "kit-capture-swap-copy",
    });
    copyToSampleDst.texture = srcCopyTex;
    copyToSampleExtent.width = srcW;
    copyToSampleExtent.height = srcH;

    downTexture = device.createTexture({
      size: { width: transferW, height: transferH, depthOrArrayLayers: 1 },
      format,
      usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC,
      label: "kit-capture-downsample",
    });
    downView = downTexture.createView();
    downPassAttachment.view = downView;

    const module = device.createShaderModule({ code: DOWNSAMPLE_WGSL, label: "kit-capture-downsample-wgsl" });
    downPipeline = device.createRenderPipeline({
      layout: "auto",
      vertex: { module, entryPoint: "vs" },
      fragment: { module, entryPoint: "fs", targets: [{ format }] },
      primitive: { topology: "triangle-list" },
    });
    downSampler = device.createSampler({
      magFilter: "linear",
      minFilter: "linear",
      addressModeU: "clamp-to-edge",
      addressModeV: "clamp-to-edge",
    });
    downBindGroup = device.createBindGroup({
      layout: downPipeline.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: downSampler },
        { binding: 1, resource: srcCopyTex.createView() },
      ],
    });
  }

  // Pre-allocated copy descriptors to avoid per-frame object allocations.
  const copyOrigin = { x: 0, y: 0, z: 0 };
  const copySrc = { texture: null, mipLevel: 0, origin: copyOrigin };
  const copyDst = { buffer: null, offset: 0, bytesPerRow, rowsPerImage: transferH };
  const copyExtent = { width: transferW, height: transferH, depthOrArrayLayers: 1 };

  const samples = {
    encodeMs: createSampleRing(),
    mapWaitMs: createSampleRing(),
    copyMs: createSampleRing(),
    ipcRoundtripMs: createSampleRing(),
    hostHandlerMs: createSampleRing(),
    queueWaitMs: createSampleRing(),
    metalSubmitMs: createSampleRing(),
    ipcOverheadMs: createSampleRing(),
    totalMs: createSampleRing(),
  };

  let sentFrames = 0;
  let sendErrors = 0;
  let lastTotalMs = -1;
  let lastIpcMs = -1;
  let lastOverheadMs = -1;
  let destroyed = false;

  function acquireStaging() {
    for (let i = 0; i < stagingPool.length; i++) {
      if (!stagingPool[i].inUse) {
        stagingPool[i].inUse = true;
        return stagingPool[i];
      }
    }
    return null;
  }

  function dispatchSend(slotId) {
    const slot = gpuSlots[slotId];
    const h = slot.headers;
    h["x-pixel-format"] = slot.pixelFormat;
    h["x-read-ms"] = (slot.encodeMs + slot.mapWaitMs).toFixed(4);
    h["x-encode-ms"] = slot.encodeMs.toFixed(4);
    h["x-map-ms"] = slot.mapWaitMs.toFixed(4);
    h["x-prev-total-ms"] = lastTotalMs >= 0 ? lastTotalMs.toFixed(4) : "-1";
    h["x-prev-ipc-ms"] = lastIpcMs >= 0 ? lastIpcMs.toFixed(4) : "-1";
    h["x-prev-overhead-ms"] = lastOverheadMs >= 0 ? lastOverheadMs.toFixed(4) : "-1";
    h["x-rendered"] = String(slot.frameNumber);
    h["x-dropped"] = String(sm.droppedIpc);
    h["x-dropped-readback"] = String(sm.droppedReadback);

    let payload;
    let stagingEntry = null;
    let bufferAlreadyFreed = false;

    if (cfg.stagingMode === "copy") {
      stagingEntry = acquireStaging();
      if (stagingEntry) {
        const tCopy0 = performance.now();
        stagingEntry.bytes.set(new Uint8Array(slot.buffer.getMappedRange()));
        slot.copyMs = performance.now() - tCopy0;
        samples.copyMs.push(slot.copyMs);
        slot.buffer.unmap();
        sm.releaseBufferForStagedSend(slotId);
        bufferAlreadyFreed = true;
        payload = stagingEntry.bytes;
      } else {
        payload = slot.buffer.getMappedRange();
      }
    } else {
      // Direct mode: pass mapped ArrayBuffer straight to Tauri IPC, never unmap until invoke settles.
      payload = slot.buffer.getMappedRange();
    }

    const tIpc0 = performance.now();
    const frameStartMs = slot.frameStartMs;

    invoke("publish_frame", payload, slot.invokeOpts)
      .then((reply) => {
        const tIpc1 = performance.now();
        const ipcMs = tIpc1 - tIpc0;
        const totalMs = tIpc1 - frameStartMs;
        sentFrames += 1;
        lastIpcMs = ipcMs;
        lastTotalMs = totalMs;
        samples.ipcRoundtripMs.push(ipcMs);
        samples.totalMs.push(totalMs);
        if (reply && typeof reply === "object") {
          const handlerMs = Number(reply.host_handler_ms);
          const qWaitMs = Number(reply.queue_wait_ms);
          const metalMs = Number(reply.metal_submit_ms);
          if (Number.isFinite(handlerMs)) {
            samples.hostHandlerMs.push(handlerMs);
            const overhead = Math.max(0, ipcMs - handlerMs);
            lastOverheadMs = overhead;
            samples.ipcOverheadMs.push(overhead);
          }
          if (Number.isFinite(qWaitMs)) samples.queueWaitMs.push(qWaitMs);
          if (Number.isFinite(metalMs)) samples.metalSubmitMs.push(metalMs);
        }
      })
      .catch((err) => {
        sendErrors += 1;
        if (sendErrors <= 5) console.error("capture publish_frame failed:", err);
      })
      .finally(() => {
        if (stagingEntry) stagingEntry.inUse = false;
        if (!bufferAlreadyFreed) {
          try {
            slot.buffer.unmap();
          } catch {}
        }
        const nextSlotId = sm.finishSend(slotId, bufferAlreadyFreed);
        if (!destroyed && nextSlotId !== -1) {
          dispatchSend(nextSlotId);
        }
      });
  }

  const statsApi = {
    config: { ...cfg, outputWidth: width, outputHeight: height, bytesPerRow, bufferSize },
    snapshot() {
      return {
        backend: "webgpu",
        config: this.config,
        sent_frames: sentFrames,
        send_errors: sendErrors,
        dropped_readback: sm.droppedReadback,
        dropped_ipc: sm.droppedIpc,
        ring_state: sm.snapshot(),
        stages_ms: {
          encode_submit: samples.encodeMs.summarize(),
          map_wait: samples.mapWaitMs.summarize(),
          staging_copy: samples.copyMs.summarize(),
          ipc_roundtrip: samples.ipcRoundtripMs.summarize(),
          host_handler: samples.hostHandlerMs.summarize(),
          host_queue_wait: samples.queueWaitMs.summarize(),
          host_metal_submit: samples.metalSubmitMs.summarize(),
          ipc_overhead: samples.ipcOverheadMs.summarize(),
          total_frame_readback_to_ipc: samples.totalMs.summarize(),
        },
      };
    },
  };
  globalThis.__kitCaptureStats = statsApi;

  return {
    stats: statsApi,
    afterRender(_now, frames) {
      if (destroyed || !invoke) return;
      const slotId = sm.acquireForEncode();
      if (slotId === -1) return;

      const slot = gpuSlots[slotId];
      const t0 = performance.now();
      slot.frameStartMs = t0;
      slot.frameNumber = frames;

      let swapTex;
      try {
        swapTex = context.getCurrentTexture();
        if (!swapTex || swapTex.width === 0 || swapTex.height === 0) {
          sm.abortSlot(slotId);
          return;
        }
        slot.pixelFormat = normalizePixelFormat(swapTex.format);

        const encoder = device.createCommandEncoder();
        if (transferW !== swapTex.width || transferH !== swapTex.height) {
          ensureDownsampleResources(swapTex.format, swapTex.width, swapTex.height);
          copyToSampleSrc.texture = swapTex;
          encoder.copyTextureToTexture(copyToSampleSrc, copyToSampleDst, copyToSampleExtent);
          const pass = encoder.beginRenderPass(downPassDesc);
          pass.setPipeline(downPipeline);
          pass.setBindGroup(0, downBindGroup);
          pass.draw(3);
          pass.end();
          copySrc.texture = downTexture;
        } else {
          copySrc.texture = swapTex;
        }

        copyDst.buffer = slot.buffer;
        encoder.copyTextureToBuffer(copySrc, copyDst, copyExtent);
        device.queue.submit([encoder.finish()]);

        const t1 = performance.now();
        slot.encodeMs = t1 - t0;
        slot.submitMs = t1;
        samples.encodeMs.push(slot.encodeMs);
        sm.finishEncode(slotId);
      } catch (err) {
        sm.abortSlot(slotId);
        sendErrors += 1;
        if (sendErrors <= 5) console.error("capture encode failed:", err);
        return;
      }

      slot.buffer
        .mapAsync(GPUMapMode.READ)
        .then(() => {
          if (destroyed) {
            try { slot.buffer.unmap(); } catch {}
            sm.abortSlot(slotId);
            return;
          }
          slot.mapWaitMs = performance.now() - slot.submitMs;
          samples.mapWaitMs.push(slot.mapWaitMs);
          const res = sm.finishMap(slotId);
          if (res.unmapId !== -1) {
            try { gpuSlots[res.unmapId].buffer.unmap(); } catch {}
          }
          if (res.action === "send") {
            dispatchSend(slotId);
          }
        })
        .catch((err) => {
          sm.abortSlot(slotId);
          sendErrors += 1;
          if (sendErrors <= 5) console.error("capture mapAsync failed:", err);
        });
    },
    dispose() {
      destroyed = true;
      for (const s of gpuSlots) {
        try { s.buffer.destroy(); } catch {}
      }
      if (srcCopyTex) {
        try { srcCopyTex.destroy(); } catch {}
      }
      if (downTexture) {
        try { downTexture.destroy(); } catch {}
      }
    },
  };
}

function createWebGL2Capture(renderer, { invoke, width, height, generation }) {
  const gl = renderer?.backend?.gl || (typeof renderer?.getContext === "function" ? renderer.getContext() : null);
  if (!gl) {
    console.warn("capture: WebGL2 context unavailable, Syphon gets no frames");
    return { afterRender() {}, dispose() {} };
  }
  const bytesPerRow = width * 4;
  const pixelBuf = new Uint8Array(bytesPerRow * height);
  const headers = {
    "x-pixel-format": "rgba8",
    "x-orientation": "bottom-up",
    "x-backend": "webgl2",
    "x-width": String(width),
    "x-height": String(height),
    "x-bytes-per-row": String(bytesPerRow),
    "x-read-ms": "0",
    "x-prev-total-ms": "-1",
    "x-prev-ipc-ms": "-1",
    "x-prev-overhead-ms": "-1",
    "x-rendered": "0",
    "x-dropped": "0",
    "x-dropped-readback": "0",
  };
  if (generation !== null && generation !== undefined) {
    headers["x-generation"] = String(generation);
  }
  const invokeOpts = { headers };

  const samples = {
    readPixelsMs: createSampleRing(),
    ipcRoundtripMs: createSampleRing(),
    hostHandlerMs: createSampleRing(),
    ipcOverheadMs: createSampleRing(),
    totalMs: createSampleRing(),
  };

  let inFlight = false;
  let droppedIpc = 0;
  let sentFrames = 0;
  let lastTotalMs = -1;
  let lastIpcMs = -1;
  let lastOverheadMs = -1;
  let destroyed = false;

  const statsApi = {
    config: { outputWidth: width, outputHeight: height, bytesPerRow },
    snapshot() {
      return {
        backend: "webgl2",
        config: this.config,
        sent_frames: sentFrames,
        dropped_readback: 0,
        dropped_ipc: droppedIpc,
        stages_ms: {
          read_pixels: samples.readPixelsMs.summarize(),
          ipc_roundtrip: samples.ipcRoundtripMs.summarize(),
          host_handler: samples.hostHandlerMs.summarize(),
          ipc_overhead: samples.ipcOverheadMs.summarize(),
          total_frame_readback_to_ipc: samples.totalMs.summarize(),
        },
      };
    },
  };
  globalThis.__kitCaptureStats = statsApi;

  return {
    stats: statsApi,
    afterRender(_now, frames) {
      if (destroyed || !invoke) return;
      if (inFlight) {
        droppedIpc += 1;
        return;
      }
      inFlight = true;
      const t0 = performance.now();
      gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, pixelBuf);
      const tRead = performance.now();
      const readMs = tRead - t0;
      samples.readPixelsMs.push(readMs);

      headers["x-read-ms"] = readMs.toFixed(4);
      headers["x-prev-total-ms"] = lastTotalMs >= 0 ? lastTotalMs.toFixed(4) : "-1";
      headers["x-prev-ipc-ms"] = lastIpcMs >= 0 ? lastIpcMs.toFixed(4) : "-1";
      headers["x-prev-overhead-ms"] = lastOverheadMs >= 0 ? lastOverheadMs.toFixed(4) : "-1";
      headers["x-rendered"] = String(frames);
      headers["x-dropped"] = String(droppedIpc);

      invoke("publish_frame", pixelBuf, invokeOpts)
        .then((reply) => {
          const t1 = performance.now();
          const ipcMs = t1 - tRead;
          const totalMs = t1 - t0;
          sentFrames += 1;
          lastIpcMs = ipcMs;
          lastTotalMs = totalMs;
          samples.ipcRoundtripMs.push(ipcMs);
          samples.totalMs.push(totalMs);
          if (reply && typeof reply === "object" && Number.isFinite(Number(reply.host_handler_ms))) {
            const hMs = Number(reply.host_handler_ms);
            samples.hostHandlerMs.push(hMs);
            lastOverheadMs = Math.max(0, ipcMs - hMs);
            samples.ipcOverheadMs.push(lastOverheadMs);
          }
        })
        .catch((err) => {
          console.error("webgl2 publish_frame failed:", err);
        })
        .finally(() => {
          inFlight = false;
        });
    },
    dispose() {
      destroyed = true;
    },
  };
}

export function createCapture(renderer, post, opts = {}) {
  const { invoke, mode, width = 1920, height = 1080 } = opts;
  const pathname = typeof globalThis.location?.pathname === "string" ? globalThis.location.pathname : "";
  const generation = opts.generation ?? parseSlotGeneration(pathname);
  const backend = renderer?.backend?.isWebGPUBackend ? "webgpu" : "webgl2";

  if (invoke) {
    const infoArgs = generation !== null ? { backend, generation } : { backend };
    invoke("report_slot_info", infoArgs).catch(() => {});
  }

  let cap;
  let lastReport = 0;
  let disposed = false;
  if (mode === "ipc" && invoke) {
    if (renderer?.backend?.isWebGPUBackend) {
      cap = createWebGPUCapture(renderer, { ...opts, invoke, width, height, generation });
    } else {
      cap = createWebGL2Capture(renderer, { ...opts, invoke, width, height, generation });
    }
  } else {
    cap = {
      afterRender(now, frames) {
        if (disposed || mode !== "sck" || !invoke || now - lastReport < 200) return;
        lastReport = now;
        const args = generation !== null ? { rendered: frames, generation } : { rendered: frames };
        invoke("report_raf", args).catch(() => {});
      },
      dispose() {
        disposed = true;
      },
    };
  }

  const cleanup = () => {
    if (disposed) return;
    disposed = true;
    try { cap.dispose?.(); } catch {}
    try { post?.dispose?.(); } catch {}
    try { renderer?.backend?.device?.destroy?.(); } catch {}
  };
  globalThis.__kitCaptureDispose = cleanup;
  if (typeof globalThis.addEventListener === "function") {
    globalThis.addEventListener("pagehide", cleanup, { once: true });
    globalThis.addEventListener("beforeunload", cleanup, { once: true });
  }

  return cap;
}

