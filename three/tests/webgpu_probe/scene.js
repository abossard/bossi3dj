// WebGPU capability, HDR target, calibrated GPU load, and pixel-exact calibration chart probe.
// Runs on the frozen kit v0 API (`node three/kit/build.mjs three/tests/webgpu_probe`).
// Controls: /vj/level -> center patch luma; /vj/cam (0..3) -> calibrated 0/4/8/12 ms tiers (4 -> manual /vj/intensity).
import * as THREE from "three/webgpu";
import {
  Fn,
  If,
  Loop,
  float,
  floor,
  fract,
  int,
  sin,
  texture,
  uniform,
  uniformArray,
  uv,
  vec2,
  vec3,
} from "three/tsl";

const W = 1920;
const H = 1080;
const WARMUP_FRAMES = 120;
const MAX_SLOW_FRAMES = 64;

// Exact three.js AgX + sRGB OETF math (matches three/kit/runtime/post/passes.js) for inverting neutral greys.
const SRGB_TO_2020 = [
  [0.6274, 0.0691, 0.0164],
  [0.3293, 0.9195, 0.088],
  [0.0433, 0.0113, 0.8956],
];
const R2020_TO_SRGB = [
  [1.6605, -0.1246, -0.0182],
  [-0.5876, 1.1329, -0.1006],
  [-0.0728, -0.0083, 1.1187],
];
const AGX_INSET = [
  [0.856627153315983, 0.137318972929847, 0.11189821299995],
  [0.0951212405381588, 0.761241990602591, 0.0767994186031903],
  [0.0482516061458583, 0.101439036467562, 0.811302368396859],
];
const AGX_OUTSET = [
  [1.1271005818144368, -0.1413297634984383, -0.14132976349843826],
  [-0.11060664309660323, 1.157823702216272, -0.11060664309660294],
  [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405],
];

function mat3Mul(cols, v) {
  return [
    cols[0][0] * v[0] + cols[1][0] * v[1] + cols[2][0] * v[2],
    cols[0][1] * v[0] + cols[1][1] * v[1] + cols[2][1] * v[2],
    cols[0][2] * v[0] + cols[1][2] * v[1] + cols[2][2] * v[2],
  ];
}

function agxPoly(x) {
  const x2 = x * x;
  const x4 = x2 * x2;
  return (
    15.5 * x4 * x2 -
    40.14 * x4 * x +
    31.96 * x4 -
    6.868 * x2 * x +
    0.4298 * x2 +
    0.1191 * x -
    0.00232
  );
}

function srgbOetf(c) {
  return c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
}

function agxToSrgb(rgb) {
  let c = mat3Mul(SRGB_TO_2020, rgb);
  c = mat3Mul(AGX_INSET, c);
  for (let i = 0; i < 3; i++) {
    const v = Math.max(c[i], 1e-10);
    const ev = (Math.log2(v) - -12.47393) / (4.026069 - -12.47393);
    c[i] = agxPoly(Math.max(0, Math.min(1, ev)));
  }
  c = mat3Mul(AGX_OUTSET, c);
  for (let i = 0; i < 3; i++) c[i] = Math.pow(Math.max(0, c[i]), 2.2);
  c = mat3Mul(R2020_TO_SRGB, c);
  return [
    srgbOetf(Math.max(0, Math.min(1, c[0]))),
    srgbOetf(Math.max(0, Math.min(1, c[1]))),
    srgbOetf(Math.max(0, Math.min(1, c[2]))),
  ];
}

function invertAgxGrey(targetSrgb01) {
  if (targetSrgb01 <= 0) return 0;
  if (targetSrgb01 >= 1) return 22.0;
  let lo = 0.0;
  let hi = 24.0;
  for (let i = 0; i < 40; i++) {
    const mid = 0.5 * (lo + hi);
    const out = agxToSrgb([mid, mid, mid])[0];
    if (out < targetSrgb01) lo = mid;
    else hi = mid;
  }
  return 0.5 * (lo + hi);
}

// IEEE-754 half-float (uint16) to JS float32 for reading rgba16float HDR readback.
function f16ToF32(h) {
  const s = (h & 0x8000) >> 15;
  const e = (h & 0x7c00) >> 10;
  const f = h & 0x03ff;
  if (e === 0) return (s ? -1 : 1) * Math.pow(2, -14) * (f / 1024);
  if (e === 31) return f ? NaN : (s ? -Infinity : Infinity);
  return (s ? -1 : 1) * Math.pow(2, e - 15) * (1 + f / 1024);
}

function copyAdapterInfo(info) {
  if (!info) return null;
  const out = {};
  for (const k of ["vendor", "architecture", "device", "description", "subgroupMinSize", "subgroupMaxSize", "isFallbackAdapter"]) {
    if (info[k] !== undefined) out[k] = info[k];
  }
  return Object.keys(out).length ? out : null;
}

function copyLimits(limits) {
  if (!limits) return null;
  const out = {};
  for (const k in limits) {
    const v = limits[k];
    if (typeof v === "number" || typeof v === "string" || typeof v === "boolean") {
      out[k] = v;
    }
  }
  return out;
}

function createRingBuffer(capacity = 4096) {
  const buf = new Float64Array(capacity);
  let count = 0;
  let total = 0;
  let cursor = 0;
  let allTimeMax = 0;
  return {
    push(v) {
      if (!Number.isFinite(v) || v < 0) return;
      buf[cursor] = v;
      cursor = (cursor + 1) % capacity;
      if (count < capacity) count += 1;
      total += 1;
      if (v > allTimeMax) allTimeMax = v;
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
        max: r4(allTimeMax),
        window_max: r4(arr[arr.length - 1]),
        mean: r4(sum / arr.length),
      };
    },
  };
}

function summarize(arr) {
  if (!arr.length) return null;
  const s = arr.slice().sort((a, b) => a - b);
  const pct = (p) => {
    if (s.length === 1) return s[0];
    const idx = p * (s.length - 1);
    const lo = Math.floor(idx);
    const hi = Math.ceil(idx);
    return s[lo] * (1 - (idx - lo)) + s[hi] * (idx - lo);
  };
  let sum = 0;
  for (let i = 0; i < s.length; i++) sum += s[i];
  const r4 = (v) => Math.round(v * 10000) / 10000;
  return {
    count: s.length,
    p50: r4(pct(0.5)),
    p95: r4(pct(0.95)),
    p99: r4(pct(0.99)),
    max: r4(s[s.length - 1]),
    mean: r4(sum / s.length),
  };
}

// Empirical rgba16float HDR test: render >1.0 values into rgba16float, sample with linear filter, verify zero validation errors and non-clamped readback.
async function probeRgba16FloatHdr(device) {
  const result = {
    supported: false,
    validation_error: null,
    internal_error: null,
    oom_error: null,
    left_pixel: null,
    right_pixel: null,
    linear_midpoint_pixel: null,
    non_clamped_ok: false,
    linear_filter_ok: false,
    error: null,
  };
  if (!device) {
    result.error = "no WebGPU device";
    return result;
  }

  const size = 16;
  const bytesPerRow = 256; // 16 * 8 = 128, aligned to 256
  let texSrc = null;
  let texDst = null;
  let readBuf = null;

  device.pushErrorScope("validation");
  device.pushErrorScope("internal");
  device.pushErrorScope("out-of-memory");

  try {
    texSrc = device.createTexture({
      size: { width: size, height: size, depthOrArrayLayers: 1 },
      format: "rgba16float",
      usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_SRC,
    });
    texDst = device.createTexture({
      size: { width: size, height: size, depthOrArrayLayers: 1 },
      format: "rgba16float",
      usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC,
    });
    readBuf = device.createBuffer({
      size: bytesPerRow * size,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    });

    const writeShader = device.createShaderModule({
      code: /* wgsl */ `
        struct V { @builtin(position) p: vec4f, @location(0) u: f32 };
        @vertex fn vs(@builtin(vertex_index) i: u32) -> V {
          var pos = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
          var o: V;
          o.p = vec4f(pos[i], 0.0, 1.0);
          o.u = pos[i].x * 0.5 + 0.5;
          return o;
        }
        @fragment fn fs(v: V) -> @location(0) vec4f {
          if (v.u < 0.5) {
            return vec4f(2.5, 4.0, 8.5, 1.0);
          }
          return vec4f(10.5, 20.0, 40.5, 1.0);
        }
      `,
    });

    const sampleShader = device.createShaderModule({
      code: /* wgsl */ `
        struct V { @builtin(position) p: vec4f };
        @vertex fn vs(@builtin(vertex_index) i: u32) -> V {
          var pos = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
          var o: V;
          o.p = vec4f(pos[i], 0.0, 1.0);
          return o;
        }
        @group(0) @binding(0) var s: sampler;
        @group(0) @binding(1) var t: texture_2d<f32>;
        @fragment fn fs(v: V) -> @location(0) vec4f {
          let x = u32(v.p.x);
          var sampleU = 0.5;
          if (x < 4u) { sampleU = 0.25; }
          else if (x >= 12u) { sampleU = 0.75; }
          return textureSample(t, s, vec2f(sampleU, 0.5));
        }
      `,
    });

    const writePipe = await device.createRenderPipelineAsync({
      layout: "auto",
      vertex: { module: writeShader, entryPoint: "vs" },
      fragment: { module: writeShader, entryPoint: "fs", targets: [{ format: "rgba16float" }] },
    });
    const samplePipe = await device.createRenderPipelineAsync({
      layout: "auto",
      vertex: { module: sampleShader, entryPoint: "vs" },
      fragment: { module: sampleShader, entryPoint: "fs", targets: [{ format: "rgba16float" }] },
    });
    const sampler = device.createSampler({
      magFilter: "linear",
      minFilter: "linear",
      addressModeU: "clamp-to-edge",
      addressModeV: "clamp-to-edge",
    });
    const bg = device.createBindGroup({
      layout: samplePipe.getBindGroupLayout(0),
      entries: [
        { binding: 0, resource: sampler },
        { binding: 1, resource: texSrc.createView() },
      ],
    });

    const enc = device.createCommandEncoder();
    const p1 = enc.beginRenderPass({
      colorAttachments: [{ view: texSrc.createView(), loadOp: "clear", storeOp: "store", clearValue: { r: 0, g: 0, b: 0, a: 1 } }],
    });
    p1.setPipeline(writePipe);
    p1.draw(3);
    p1.end();

    const p2 = enc.beginRenderPass({
      colorAttachments: [{ view: texDst.createView(), loadOp: "clear", storeOp: "store", clearValue: { r: 0, g: 0, b: 0, a: 1 } }],
    });
    p2.setPipeline(samplePipe);
    p2.setBindGroup(0, bg);
    p2.draw(3);
    p2.end();

    enc.copyTextureToBuffer(
      { texture: texDst },
      { buffer: readBuf, bytesPerRow, rowsPerImage: size },
      { width: size, height: size, depthOrArrayLayers: 1 }
    );
    device.queue.submit([enc.finish()]);
    await readBuf.mapAsync(GPUMapMode.READ);
    const u16 = new Uint16Array(readBuf.getMappedRange());
    const readPx = (x, y) => {
      const off = (y * bytesPerRow) / 2 + x * 4;
      return [f16ToF32(u16[off]), f16ToF32(u16[off + 1]), f16ToF32(u16[off + 2]), f16ToF32(u16[off + 3])];
    };
    const left = readPx(1, 8);
    const mid = readPx(8, 8);
    const right = readPx(14, 8);
    readBuf.unmap();

    result.left_pixel = left.map((v) => Math.round(v * 1000) / 1000);
    result.linear_midpoint_pixel = mid.map((v) => Math.round(v * 1000) / 1000);
    result.right_pixel = right.map((v) => Math.round(v * 1000) / 1000);

    result.non_clamped_ok =
      Math.abs(left[0] - 2.5) < 0.05 &&
      Math.abs(left[1] - 4.0) < 0.05 &&
      Math.abs(left[2] - 8.5) < 0.1 &&
      Math.abs(right[0] - 10.5) < 0.1 &&
      Math.abs(right[1] - 20.0) < 0.2 &&
      Math.abs(right[2] - 40.5) < 0.5;
    result.linear_filter_ok =
      Math.abs(mid[0] - 6.5) < 0.2 &&
      Math.abs(mid[1] - 12.0) < 0.3 &&
      Math.abs(mid[2] - 24.5) < 0.5;
  } catch (err) {
    result.error = String(err);
  } finally {
    const oomErr = await device.popErrorScope();
    const intErr = await device.popErrorScope();
    const valErr = await device.popErrorScope();
    result.oom_error = oomErr ? oomErr.message : null;
    result.internal_error = intErr ? intErr.message : null;
    result.validation_error = valErr ? valErr.message : null;
    if (readBuf) readBuf.destroy();
    if (texDst) texDst.destroy();
    if (texSrc) texSrc.destroy();
  }

  result.supported =
    !result.error &&
    !result.validation_error &&
    !result.internal_error &&
    !result.oom_error &&
    result.non_clamped_ok &&
    result.linear_filter_ok;
  return result;
}

// Dedicated GPUQuerySet ('timestamp-query') empirical probe on standalone render passes
// (checks both single-pass delta and whether consecutive passes in one encoder report independent or cumulative deltas).
async function probeTimestampQuery(device, canvasFormat) {
  const result = {
    supported: false,
    delta_ns: null,
    delta_ms: null,
    two_pass_same_encoder_ms: null,
    two_pass_separate_encoders_ms: null,
    validation_error: null,
    error: null,
  };
  if (!device || !device.features.has("timestamp-query")) {
    result.error = "timestamp-query feature not present";
    return result;
  }
  let qs = null;
  let resolveBuf = null;
  let readBuf = null;
  let tex = null;
  device.pushErrorScope("validation");
  try {
    qs = device.createQuerySet({ type: "timestamp", count: 8 });
    resolveBuf = device.createBuffer({
      size: 64,
      usage: GPUBufferUsage.QUERY_RESOLVE | GPUBufferUsage.COPY_SRC,
    });
    readBuf = device.createBuffer({
      size: 64,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    });
    tex = device.createTexture({
      size: { width: 512, height: 512, depthOrArrayLayers: 1 },
      format: canvasFormat || "bgra8unorm",
      usage: GPUTextureUsage.RENDER_ATTACHMENT,
    });
    const heavyMod = device.createShaderModule({
      code: /* wgsl */ `
        @vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
          var pos = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
          return vec4f(pos[i], 0.0, 1.0);
        }
        @fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f {
          var acc = vec3f(p.xy * 0.001, 0.5);
          for (var k = 0; k < 64; k = k + 1) {
            acc = fract(acc * 1.6180339 + sin(acc.yzx * 6.283185 + f32(k)) * 0.5 + 0.5);
          }
          return vec4f(acc, 1.0);
        }
      `,
    });
    const lightMod = device.createShaderModule({
      code: /* wgsl */ `
        @vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
          var pos = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
          return vec4f(pos[i], 0.0, 1.0);
        }
        @fragment fn fs() -> @location(0) vec4f { return vec4f(0.5, 0.25, 0.75, 1.0); }
      `,
    });
    const fmt = canvasFormat || "bgra8unorm";
    const heavyPipe = await device.createRenderPipelineAsync({
      layout: "auto",
      vertex: { module: heavyMod, entryPoint: "vs" },
      fragment: { module: heavyMod, entryPoint: "fs", targets: [{ format: fmt }] },
    });
    const lightPipe = await device.createRenderPipelineAsync({
      layout: "auto",
      vertex: { module: lightMod, entryPoint: "vs" },
      fragment: { module: lightMod, entryPoint: "fs", targets: [{ format: fmt }] },
    });
    const view = tex.createView();

    // Queries 0..3: heavy pass then light pass inside ONE command encoder.
    const enc1 = device.createCommandEncoder();
    const p1 = enc1.beginRenderPass({
      colorAttachments: [{ view, loadOp: "clear", storeOp: "store", clearValue: { r: 0, g: 0, b: 0, a: 1 } }],
      timestampWrites: { querySet: qs, beginningOfPassWriteIndex: 0, endOfPassWriteIndex: 1 },
    });
    p1.setPipeline(heavyPipe);
    p1.draw(3);
    p1.end();
    const p2 = enc1.beginRenderPass({
      colorAttachments: [{ view, loadOp: "clear", storeOp: "store", clearValue: { r: 0, g: 0, b: 0, a: 1 } }],
      timestampWrites: { querySet: qs, beginningOfPassWriteIndex: 2, endOfPassWriteIndex: 3 },
    });
    p2.setPipeline(lightPipe);
    p2.draw(3);
    p2.end();

    // Queries 4..7: heavy pass in enc2, light pass in enc3 (separate command encoders).
    const enc2 = device.createCommandEncoder();
    const p3 = enc2.beginRenderPass({
      colorAttachments: [{ view, loadOp: "clear", storeOp: "store", clearValue: { r: 0, g: 0, b: 0, a: 1 } }],
      timestampWrites: { querySet: qs, beginningOfPassWriteIndex: 4, endOfPassWriteIndex: 5 },
    });
    p3.setPipeline(heavyPipe);
    p3.draw(3);
    p3.end();

    const enc3 = device.createCommandEncoder();
    const p4 = enc3.beginRenderPass({
      colorAttachments: [{ view, loadOp: "clear", storeOp: "store", clearValue: { r: 0, g: 0, b: 0, a: 1 } }],
      timestampWrites: { querySet: qs, beginningOfPassWriteIndex: 6, endOfPassWriteIndex: 7 },
    });
    p4.setPipeline(lightPipe);
    p4.draw(3);
    p4.end();

    enc3.resolveQuerySet(qs, 0, 8, resolveBuf, 0);
    enc3.copyBufferToBuffer(resolveBuf, 0, readBuf, 0, 64);
    device.queue.submit([enc1.finish(), enc2.finish(), enc3.finish()]);
    await readBuf.mapAsync(GPUMapMode.READ);
    const stamps = new BigUint64Array(readBuf.getMappedRange());
    const diffMs = (a, b) => Math.round(((b >= a ? Number(b - a) : 0) / 1e6) * 10000) / 10000;
    const deltaNs = stamps[1] >= stamps[0] ? Number(stamps[1] - stamps[0]) : 0;
    result.delta_ns = deltaNs;
    result.delta_ms = diffMs(stamps[0], stamps[1]);
    result.two_pass_same_encoder_ms = {
      pass1_heavy: diffMs(stamps[0], stamps[1]),
      pass2_light: diffMs(stamps[2], stamps[3]),
      pass2_start_equals_pass1_start: stamps[2] === stamps[0],
    };
    result.two_pass_separate_encoders_ms = {
      pass1_heavy: diffMs(stamps[4], stamps[5]),
      pass2_light: diffMs(stamps[6], stamps[7]),
      pass2_start_equals_pass1_start: stamps[6] === stamps[4],
    };
    readBuf.unmap();
  } catch (err) {
    result.error = String(err);
  } finally {
    const valErr = await device.popErrorScope();
    result.validation_error = valErr ? valErr.message : null;
    if (readBuf) readBuf.destroy();
    if (resolveBuf) resolveBuf.destroy();
    if (qs) qs.destroy();
    if (tex) tex.destroy();
  }
  result.supported = !result.error && !result.validation_error && result.delta_ns !== null;
  return result;
}

// Measure cold and warm WGSL render pipeline compile times directly on the live GPUDevice.
async function probePipelineCompileTimes(device, canvasFormat) {
  const wgsl = (tag) => /* wgsl */ `
    struct V { @builtin(position) p: vec4f, @location(0) uv: vec2f };
    @vertex fn vs(@builtin(vertex_index) i: u32) -> V {
      var pos = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
      var o: V;
      o.p = vec4f(pos[i], 0.0, 1.0);
      o.uv = pos[i] * 0.5 + 0.5;
      return o;
    }
    @fragment fn fs(v: V) -> @location(0) vec4f {
      var acc = vec3f(v.uv, ${tag});
      for (var k = 0; k < 16; k = k + 1) {
        acc = fract(acc * 1.6180339 + sin(acc.yzx * 6.283185 + f32(k) * 0.13) * 0.5 + 0.5);
      }
      return vec4f(acc, 1.0);
    }
  `;
  const fmt = canvasFormat || "bgra8unorm";
  const t0 = performance.now();
  const m1 = device.createShaderModule({ code: wgsl("0.125") });
  await device.createRenderPipelineAsync({
    layout: "auto",
    vertex: { module: m1, entryPoint: "vs" },
    fragment: { module: m1, entryPoint: "fs", targets: [{ format: fmt }] },
  });
  const coldMs = performance.now() - t0;

  const t1 = performance.now();
  const m2 = device.createShaderModule({ code: wgsl("0.375") });
  await device.createRenderPipelineAsync({
    layout: "auto",
    vertex: { module: m2, entryPoint: "vs" },
    fragment: { module: m2, entryPoint: "fs", targets: [{ format: fmt }] },
  });
  const warmMs = performance.now() - t1;
  return {
    cold_pipeline_compile_ms: Math.round(coldMs * 1000) / 1000,
    warm_pipeline_compile_ms: Math.round(warmMs * 1000) / 1000,
  };
}

// Precompute inverted-AgX grey ramp linear inputs for exact sRGB steps 0, 17, 34, ..., 255.
const GREY_STEPS_SRGB = Array.from({ length: 16 }, (_, i) => i * 17);
const GREY_STEPS_LINEAR = GREY_STEPS_SRGB.map((s) => invertAgxGrey(s / 255));

const uIters = uniform(0);
const uSeed = uniform(0.0);
const uCenterLinear = uniform(0.0);
const uGreyRamp = uniformArray(GREY_STEPS_LINEAR);

const query = typeof location !== "undefined" ? new URLSearchParams(location.search) : new URLSearchParams();
const invoke = typeof window !== "undefined" ? window.__TAURI__?.core?.invoke : null;

function parseSlotGeneration() {
  const p = typeof location !== "undefined" && typeof location.pathname === "string" ? location.pathname : "";
  const m = p.match(/^\/?__slot\/[^/]+\/(\d+)(?:\/|$)/);
  if (!m) return null;
  const g = Number(m[1]);
  return Number.isInteger(g) && g > 0 ? g : null;
}

const SLOT_GENERATION = parseSlotGeneration();

function probePerformanceNowGranularity() {
  const deltas = [];
  let prev = performance.now();
  let spins = 0;
  const maxSpins = 2_000_000;
  const tStart = prev;
  while (deltas.length < 24 && spins < maxSpins && performance.now() - tStart < 150) {
    const cur = performance.now();
    spins += 1;
    if (cur > prev) {
      deltas.push(Math.round((cur - prev) * 10000) / 10000);
      prev = cur;
    }
  }
  const sorted = deltas.slice().sort((a, b) => a - b);
  return {
    cross_origin_isolated: Boolean(globalThis.crossOriginIsolated),
    samples_collected: deltas.length,
    min_nonzero_delta_ms: sorted.length ? sorted[0] : null,
    median_nonzero_delta_ms: sorted.length ? sorted[Math.floor(sorted.length / 2)] : null,
    max_nonzero_delta_ms: sorted.length ? sorted[sorted.length - 1] : null,
    quantized_to_1ms: sorted.length > 0 && sorted[0] >= 0.9,
  };
}

function parseTierIters(str) {
  if (!str) return [0, 12, 26, 42];
  const nums = str.split(",").map((s) => Math.max(0, Math.round(Number(s) || 0)));
  while (nums.length < 4) nums.push(nums[nums.length - 1] || 0);
  return nums.slice(0, 4);
}

const state = {
  initStartMs: 0,
  initEndMs: 0,
  firstDrawRecorded: false,
  coldFirstDrawMs: null,
  canvasFormatObserved: null,
  canvasAlphaModeObserved: null,
  backendReport: null,
  hdrProbe: null,
  timestampProbe: null,
  compileProbe: null,
  perfNowProbe: null,
  uncapturedErrors: [],
  deviceLostEvents: [],
  frames: 0,
  framesOver33ms: 0,
  slowFrames: [],
  frameDtSamples: createRingBuffer(4096),
  gpuDoneSamples: createRingBuffer(4096),
  postSceneGpuSamples: createRingBuffer(4096),
  postTotalGpuSamples: createRingBuffer(4096),
  lastPostResolvedCount: -1,
  tierIters: parseTierIters(query.get("tiers")),
  fixedIters: query.has("iters") ? Math.max(0, Math.round(Number(query.get("iters")) || 0)) : null,
  targetTierMs: query.has("tier_ms") ? Number(query.get("tier_ms")) : 0,
  calibrateMode: query.get("calibrate") === "1",
  calPhase: "idle",
  // Fine ascending sweep after DVFS warm-up for exact 0/4/8/12 ms interpolation under 4x MSAA.
  calSteps: [0, 1, 2, 3, 4, 6, 8, 10, 12, 15, 18, 22, 28, 36, 48, 64],
  calStepIdx: 0,
  calStepFrames: 0,
  calStepSamples: [],
  calStepTotalSamples: [],
  calResults: [],
  calDone: false,
  calFinalTiers: null,
  lastReportFlushMs: 0,
  ctx: null,
  pendingDoneCheck: false,
};

function solveItersForTarget(points, targetMs) {
  if (targetMs <= 0) return 0;
  // Filter to iters >= 1 when solving positive load targets so a DVFS-downclocked iters=0 spike cannot skew 4 ms.
  const positive = points.filter((p) => p.iters >= 1).sort((a, b) => a.iters - b.iters);
  const sorted = positive.length >= 2 ? positive : points.slice().sort((a, b) => a.iters - b.iters);
  if (targetMs <= sorted[0].gpu_ms) return sorted[0].iters;
  for (let i = 1; i < sorted.length; i++) {
    const a = sorted[i - 1];
    const b = sorted[i];
    if (targetMs >= a.gpu_ms && targetMs <= b.gpu_ms && b.gpu_ms > a.gpu_ms) {
      const frac = (targetMs - a.gpu_ms) / (b.gpu_ms - a.gpu_ms);
      return Math.max(1, Math.round(a.iters + frac * (b.iters - a.iters)));
    }
  }
  const last = sorted[sorted.length - 1];
  const prev = sorted[Math.max(0, sorted.length - 2)];
  const slope = last.iters > prev.iters ? Math.max(0.01, (last.gpu_ms - prev.gpu_ms) / (last.iters - prev.iters)) : 0.08;
  const est = Math.round(last.iters + Math.max(0, targetMs - last.gpu_ms) / slope);
  return Math.max(1, Math.min(1024, est));
}

function buildReportPayload() {
  const postGpu = state.ctx?.post?.gpu;
  const captureSnap = globalThis.__kitCaptureStats?.snapshot?.() ?? null;
  const gpuMethod = postGpu?.timestampSupported ? "timestamp-query" : "queue.onSubmittedWorkDone";
  const measuredGpuStats = postGpu?.timestampSupported
    ? state.postSceneGpuSamples.summarize()
    : state.gpuDoneSamples.summarize();

  return {
    scene: "webgpu_probe",
    generation: SLOT_GENERATION,
    timestamp_ms: Math.round(performance.now() * 1000) / 1000,
    frames: state.frames,
    backend: state.backendReport,
    performance_now_probe: state.perfNowProbe,
    canvas_observed: {
      format: state.canvasFormatObserved,
      alpha_mode: state.canvasAlphaModeObserved,
    },
    hdr_rgba16float_probe: state.hdrProbe,
    timestamp_query_probe: state.timestampProbe,
    compile_times: {
      init_ms: Math.round((state.initEndMs - state.initStartMs) * 1000) / 1000,
      cold_first_draw_ms: state.coldFirstDrawMs,
      ...(state.compileProbe || {}),
    },
    errors: {
      uncaptured_count: state.uncapturedErrors.length,
      uncaptured: state.uncapturedErrors.slice(0, 20),
      device_lost_count: state.deviceLostEvents.length,
      device_lost: state.deviceLostEvents.slice(0, 10),
    },
    load: {
      target_tier_ms: state.targetTierMs,
      active_iters: uIters.value,
      tier_iters_table: state.tierIters,
      gpu_timing_method: gpuMethod,
      measured_gpu_ms: measuredGpuStats,
      post_scene_gpu_ms: state.postSceneGpuSamples.summarize(),
      post_total_gpu_ms: state.postTotalGpuSamples.summarize(),
      queue_done_ms: state.gpuDoneSamples.summarize(),
      post_scale: state.ctx?.post?.scale ?? 1.0,
      post_telemetry: postGpu
        ? {
            timestampSupported: postGpu.timestampSupported,
            scale: postGpu.scale,
            scaleLocked: postGpu.scaleLocked,
            frameMs: postGpu.frameMs,
            totalGpuMs: postGpu.totalGpuMs,
            resolvedCount: postGpu.resolvedCount,
            msaa: postGpu.msaa ?? null,
            passes: { ...postGpu.passes },
          }
        : null,
    },
    calibration: state.calibrateMode
      ? {
          done: state.calDone,
          phase: state.calPhase,
          points: state.calResults,
          solved_tiers: state.calFinalTiers,
        }
      : null,
    frame_pacing: {
      warmup_frames: WARMUP_FRAMES,
      frames_over_33ms_after_warmup: state.framesOver33ms,
      slow_frames: state.slowFrames,
      raf_dt_ms: state.frameDtSamples.summarize(),
    },
    chart_expected: {
      width: W,
      height: H,
      primaries_linear: { red: [1, 0, 0], green: [0, 1, 0], blue: [0, 0, 1] },
      primaries_agx_srgb: {
        red: agxToSrgb([1, 0, 0]).map((v) => Math.round(v * 255)),
        green: agxToSrgb([0, 1, 0]).map((v) => Math.round(v * 255)),
        blue: agxToSrgb([0, 0, 1]).map((v) => Math.round(v * 255)),
      },
      grey_steps_srgb: GREY_STEPS_SRGB,
    },
    capture: captureSnap,
  };
}

let reportInFlight = false;
function flushReport(force = false) {
  const now = performance.now();
  if (!force && (reportInFlight || now - state.lastReportFlushMs < 800)) return;
  state.lastReportFlushMs = now;
  const payload = buildReportPayload();
  globalThis.__probeReport = payload;
  if (!invoke) return;
  reportInFlight = true;
  const invokeArgs = SLOT_GENERATION !== null ? { report: payload, generation: SLOT_GENERATION } : { report: payload };
  invoke("write_page_report", invokeArgs)
    .catch(() => {})
    .finally(() => {
      reportInFlight = false;
    });
}

export default {
  name: "webgpu_probe",

  async init(ctx) {
    state.initStartMs = performance.now();
    state.ctx = ctx;
    const renderer = ctx.renderer;
    const backend = renderer.backend;
    const device = backend?.device || null;

    // Wrap renderer.onError and renderer.onDeviceLost without clobbering three.js's device.onuncapturederror hook.
    const prevOnError = typeof renderer.onError === "function" ? renderer.onError.bind(renderer) : null;
    renderer.onError = (info) => {
      state.uncapturedErrors.push({
        t_ms: Math.round(performance.now() * 1000) / 1000,
        api: info?.api ?? "WebGPU",
        type: info?.type ?? "Error",
        message: info?.message ?? String(info),
      });
      flushReport(true);
      if (prevOnError) prevOnError(info);
    };
    const prevOnDeviceLost =
      typeof renderer.onDeviceLost === "function" ? renderer.onDeviceLost.bind(renderer) : null;
    renderer.onDeviceLost = (info) => {
      state.deviceLostEvents.push({
        t_ms: Math.round(performance.now() * 1000) / 1000,
        api: info?.api ?? "WebGPU",
        reason: info?.reason ?? null,
        message: info?.message ?? String(info),
      });
      flushReport(true);
      if (prevOnDeviceLost) prevOnDeviceLost(info);
    };

    // Probe real WebGPU adapter/device capabilities inside WKWebView.
    let fallbackAdapterInfo = null;
    let fallbackAdapterFeatures = null;
    let compatAdapterInfo = null;
    let compatAdapterFeatures = null;
    if (typeof navigator !== "undefined" && navigator.gpu?.requestAdapter) {
      try {
        const aDefault = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
        if (aDefault) {
          fallbackAdapterInfo = copyAdapterInfo(aDefault.info);
          fallbackAdapterFeatures = Array.from(aDefault.features).sort();
        }
      } catch (e) {
        fallbackAdapterInfo = { error: String(e) };
      }
      try {
        const aCompat = await navigator.gpu.requestAdapter({
          powerPreference: "high-performance",
          featureLevel: "compatibility",
        });
        if (aCompat) {
          compatAdapterInfo = copyAdapterInfo(aCompat.info);
          compatAdapterFeatures = Array.from(aCompat.features).sort();
        }
      } catch (e) {
        compatAdapterInfo = { error: String(e) };
      }
    }

    const preferredFormat =
      typeof navigator !== "undefined" && navigator.gpu?.getPreferredCanvasFormat
        ? navigator.gpu.getPreferredCanvasFormat()
        : null;
    let configuredAlphaMode = backend?.parameters?.alpha === false ? "opaque" : "premultiplied";
    try {
      const cfg = backend?.context?.getConfiguration?.();
      if (cfg?.alphaMode) configuredAlphaMode = cfg.alphaMode;
    } catch {}

    const deviceFeatures = device ? Array.from(device.features).sort() : [];
    state.backendReport = {
      isWebGPUBackend: Boolean(backend?.isWebGPUBackend),
      isWebGLBackend: Boolean(backend?.isWebGLBackend),
      compatibilityMode: backend?.compatibilityMode ?? null,
      renderer_samples: renderer._samples ?? null,
      renderer_antialias_param: Boolean(backend?.parameters?.antialias),
      renderer_alpha_param: backend?.parameters?.alpha ?? null,
      canvas_preferred_format: preferredFormat,
      canvas_alpha_mode: configuredAlphaMode,
      has_core_features_and_limits: deviceFeatures.includes("core-features-and-limits"),
      has_timestamp_query: deviceFeatures.includes("timestamp-query"),
      device_adapter_info: copyAdapterInfo(device?.adapterInfo),
      fallback_request_adapter_info: fallbackAdapterInfo,
      fallback_request_adapter_features: fallbackAdapterFeatures,
      compat_request_adapter_info: compatAdapterInfo,
      compat_request_adapter_features: compatAdapterFeatures,
      device_features: deviceFeatures,
      device_limits: copyLimits(device?.limits),
      user_agent: typeof navigator !== "undefined" ? navigator.userAgent : null,
    };

    state.perfNowProbe = probePerformanceNowGranularity();

    if (device) {
      state.hdrProbe = await probeRgba16FloatHdr(device);
      state.timestampProbe = await probeTimestampQuery(device, preferredFormat);
      state.compileProbe = await probePipelineCompileTimes(device, preferredFormat);
    }

    // Build deterministic 512x512 RGBA noise DataTexture for real texture-fetch bandwidth stress.
    const texSize = 512;
    const texData = new Uint8Array(texSize * texSize * 4);
    for (let i = 0; i < texData.length; i++) {
      texData[i] = Math.floor(ctx.random() * 256);
    }
    const noiseTex = new THREE.DataTexture(texData, texSize, texSize, THREE.RGBAFormat, THREE.UnsignedByteType);
    noiseTex.wrapS = THREE.RepeatWrapping;
    noiseTex.wrapT = THREE.RepeatWrapping;
    noiseTex.minFilter = THREE.LinearFilter;
    noiseTex.magFilter = THREE.LinearFilter;
    noiseTex.needsUpdate = true;

    const scene = new THREE.Scene();
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

    const chartAndStress = Fn(() => {
      const st = uv();
      const x = st.x.mul(float(W));
      const y = float(1.0).sub(st.y).mul(float(H)); // top-down pixel Y matching PNG output

      const outCol = vec3(0.0).toVar();
      const isChart = int(0).toVar();

      const inRect = (x0, y0, x1, y1) =>
        x.greaterThanEqual(float(x0))
          .and(x.lessThan(float(x1)))
          .and(y.greaterThanEqual(float(y0)))
          .and(y.lessThan(float(y1)));

      // 1. Asymmetric corner marks (distinct brightness & RGB channels in all 4 corners).
      If(inRect(40, 40, 160, 160), () => {
        isChart.assign(int(1));
        If(inRect(110, 110, 150, 150), () => {
          outCol.assign(vec3(0.0, 0.0, 0.0));
        }).Else(() => {
          outCol.assign(vec3(22.0, 22.0, 22.0));
        });
      });
      If(inRect(1760, 40, 1880, 160), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(1.0, 0.0, 0.0));
      });
      If(inRect(40, 920, 160, 1040), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(0.0, 1.0, 0.0));
      });
      If(inRect(1760, 920, 1880, 1040), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(0.0, 0.0, 1.0));
      });

      // 2. Primary RGB patches (upper band, clean solid interiors).
      If(inRect(360, 80, 540, 200), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(1.0, 0.0, 0.0));
      });
      If(inRect(870, 80, 1050, 200), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(0.0, 1.0, 0.0));
      });
      If(inRect(1380, 80, 1560, 200), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(0.0, 0.0, 1.0));
      });

      // 3. Pure center patch driven by /vj/level (240x240, wider than syphon_probe's 64x64 / 128x128 center).
      If(inRect(840, 420, 1080, 660), () => {
        isChart.assign(int(1));
        outCol.assign(vec3(uCenterLinear, uCenterLinear, uCenterLinear));
      });

      // 4. Stepped 16-bar 0..255 grey ramp (lower band, inverted AgX linear values).
      If(inRect(160, 780, 1760, 900), () => {
        isChart.assign(int(1));
        const barIdx = floor(x.sub(float(160.0)).div(float(100.0))).clamp(float(0.0), float(15.0)).toInt();
        const gLin = uGreyRamp.element(barIdx);
        outCol.assign(vec3(gLin, gLin, gLin));
      });

      // 5. Dialable data-dependent ALU + texture-fetch stress pass on all non-chart pixels (~82% of 1080p).
      If(isChart.equal(int(0)), () => {
        If(uIters.greaterThan(int(0)), () => {
          const acc = vec3(
            fract(st.x.mul(7.13).add(uSeed.mul(0.017))),
            fract(st.y.mul(5.71).add(uSeed.mul(0.023))),
            fract(st.x.add(st.y).mul(3.31).add(uSeed.mul(0.031)))
          ).toVar();
          const baseUv = st.mul(vec2(3.75, 2.11)).toVar();
          Loop({ start: int(0), end: uIters }, ({ i }) => {
            const fi = float(i);
            const tapUv = fract(
              baseUv.add(acc.xy.mul(0.37)).add(vec2(uSeed.mul(0.019), fi.mul(0.0618034)))
            );
            const samp = texture(noiseTex, tapUv).rgb;
            const wave = sin(acc.yzx.mul(6.2831853).add(samp.zxy.mul(3.1415926)).add(fi.mul(0.17))).mul(0.5).add(0.5);
            acc.assign(fract(acc.mul(1.6180339).add(samp.mul(0.73)).add(wave.mul(0.59))));
          });
          outCol.assign(acc.mul(float(0.16)));
        }).Else(() => {
          outCol.assign(vec3(0.008, 0.008, 0.012));
        });
      });

      return outCol;
    });

    const mat = new THREE.MeshBasicNodeMaterial();
    mat.depthTest = false;
    mat.depthWrite = false;
    mat.colorNode = chartAndStress();
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
    scene.add(quad);

    ctx.post.exposure = 1.0;
    ctx.post.bloom.strength = 0.0;
    ctx.post.grade = null;

    if (state.calibrateMode) {
      state.calPhase = "warmup";
      state.calStepIdx = 0;
      state.calStepFrames = 0;
      state.calStepSamples = [];
      uIters.value = 16;
    } else if (state.fixedIters !== null) {
      uIters.value = state.fixedIters;
    }

    state.initEndMs = performance.now();
    flushReport(true);
    return { scene, camera };
  },

  update(f) {
    state.frames += 1;
    const now = performance.now();
    const dtMs = f.dt * 1000.0;
    uSeed.value = f.t;
    uCenterLinear.value = invertAgxGrey(f.c.level);

    const backend = state.ctx?.renderer?.backend;
    const device = backend?.device;
    if (!state.canvasFormatObserved && backend?.isWebGPUBackend) {
      try {
        const tex = backend.context?.getCurrentTexture?.();
        if (tex?.format) state.canvasFormatObserved = tex.format;
      } catch {}
      try {
        const cfg = backend.context?.getConfiguration?.();
        if (cfg?.alphaMode) state.canvasAlphaModeObserved = cfg.alphaMode;
      } catch {}
      if (!state.canvasAlphaModeObserved) {
        state.canvasAlphaModeObserved = backend.parameters?.alpha === false ? "opaque" : "premultiplied";
      }
    }

    if (!state.firstDrawRecorded) {
      state.firstDrawRecorded = true;
      if (device?.queue?.onSubmittedWorkDone) {
        const tInitEnd = state.initEndMs;
        queueMicrotask(() => {
          device.queue.onSubmittedWorkDone().then(() => {
            state.coldFirstDrawMs = Math.round((performance.now() - tInitEnd) * 1000) / 1000;
            flushReport(true);
          });
        });
      } else {
        state.coldFirstDrawMs = Math.round((now - state.initEndMs) * 1000) / 1000;
      }
    }

    if (state.frames > WARMUP_FRAMES) {
      state.frameDtSamples.push(dtMs);
      if (dtMs > 33.0) {
        state.framesOver33ms += 1;
        if (state.slowFrames.length < MAX_SLOW_FRAMES) {
          state.slowFrames.push({
            frame: state.frames,
            dt_ms: Math.round(dtMs * 100) / 100,
            t_s: Math.round(f.t * 1000) / 1000,
          });
        }
      }
    }

    const postGpu = state.ctx?.post?.gpu;
    const newPostSample =
      Boolean(postGpu?.timestampSupported) &&
      typeof postGpu.resolvedCount === "number" &&
      postGpu.resolvedCount > state.lastPostResolvedCount &&
      postGpu.totalGpuMs > 0;
    if (newPostSample) {
      state.lastPostResolvedCount = postGpu.resolvedCount;
      if (!state.calibrateMode && state.frames > WARMUP_FRAMES) {
        state.postTotalGpuSamples.push(postGpu.totalGpuMs);
        if (postGpu.passes?.scene >= 0) state.postSceneGpuSamples.push(postGpu.passes.scene);
      }
    }
    if (device?.queue?.onSubmittedWorkDone && !state.pendingDoneCheck) {
      state.pendingDoneCheck = true;
      const tBeforeRender = performance.now();
      queueMicrotask(() => {
        device.queue
          .onSubmittedWorkDone()
          .then(() => {
            const elapsed = performance.now() - tBeforeRender;
            if (state.calibrateMode && state.calPhase === "measure" && !postGpu?.timestampSupported && state.calStepFrames >= 4) {
              state.calStepSamples.push(elapsed);
            } else if (!state.calibrateMode && state.frames > WARMUP_FRAMES) {
              state.gpuDoneSamples.push(elapsed);
            }
          })
          .catch(() => {})
          .finally(() => {
            state.pendingDoneCheck = false;
          });
      });
    }

    if (state.calibrateMode && !state.calDone) {
      const steps = state.calSteps;
      if (state.calPhase === "warmup") {
        uIters.value = 6;
        state.calStepFrames += 1;
        if (state.calStepFrames >= 120) {
          state.calPhase = "measure";
          state.calStepIdx = 0;
          state.calStepFrames = 0;
          state.calStepSamples = [];
          state.calStepTotalSamples = [];
          uIters.value = steps[0];
        }
      } else if (state.calPhase === "measure") {
        const iters = steps[state.calStepIdx];
        uIters.value = iters;
        state.calStepFrames += 1;
        if (newPostSample && state.calStepFrames >= 5 && postGpu.passes?.scene >= 0) {
          state.calStepSamples.push(postGpu.passes.scene);
          if (postGpu.totalGpuMs >= 0) state.calStepTotalSamples.push(postGpu.totalGpuMs);
        }
        if (state.calStepFrames >= 20 && state.calStepSamples.length >= 10) {
          const stats = summarize(state.calStepSamples);
          const totalStats = summarize(state.calStepTotalSamples);
          state.calResults.push({
            iters,
            gpu_ms: stats.p50,
            total_gpu_ms: totalStats ? totalStats.p50 : null,
            stats,
            total_stats: totalStats,
            method: postGpu?.timestampSupported ? "timestamp-query" : "queue.onSubmittedWorkDone",
          });
          const reachedMax = stats.p50 >= 13.5;
          state.calStepIdx += 1;
          state.calStepFrames = 0;
          state.calStepSamples = [];
          state.calStepTotalSamples = [];
          if (!reachedMax && state.calStepIdx >= steps.length && iters < 768) {
            steps.push(Math.min(768, Math.round(iters * 1.5)));
          }
          if (reachedMax || state.calStepIdx >= steps.length) {
            state.calDone = true;
            state.calPhase = "done";
            const solved = {
              "0": 0,
              "4": solveItersForTarget(state.calResults, 4.0),
              "8": solveItersForTarget(state.calResults, 8.0),
              "12": solveItersForTarget(state.calResults, 12.0),
            };
            state.calFinalTiers = solved;
            state.tierIters = [solved["0"], solved["4"], solved["8"], solved["12"]];
            uIters.value = 0;
            flushReport(true);
          } else {
            uIters.value = steps[state.calStepIdx];
          }
        }
      }
    } else if (state.fixedIters !== null) {
      uIters.value = state.fixedIters;
    } else {
      const cam = Math.round(f.c.cam);
      if (cam >= 0 && cam <= 3) {
        uIters.value = state.tierIters[cam];
        state.targetTierMs = cam * 4;
      } else {
        uIters.value = Math.round(f.c.intensity * 128);
        state.targetTierMs = -1;
      }
    }

    flushReport(false);
  },
};
