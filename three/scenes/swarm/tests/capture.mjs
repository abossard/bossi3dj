// Headless Chrome WebGPU driver spy, deterministic capture, OSC conformance,
// compute timestamp pool audit, and 600-frame GPU timing harness for three/scenes/swarm.
//
// Usage (always under GPU lock):
//   python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs [mode]
// Modes: smoke | layers | beauty | sweeps | conformance | timing | audit | all (default: all)

import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { extname, join, normalize, resolve } from "node:path";

const HERE = resolve(new URL(".", import.meta.url).pathname);
const SWARM_DIR = resolve(HERE, "..");
const REPO = resolve(SWARM_DIR, "../../..");
const OUT_DIR = join(HERE, "out");
const SHOTS_DIR = join(OUT_DIR, "shots");
const LAYERS_DIR = join(OUT_DIR, "layers");
const SWEEP_DIR = join(OUT_DIR, "conformance");

const FORBIDDEN_PORTS = new Set([9200, 9201, 9202, 9210, 9211, 6454, 19201, 19210, 19211, 19222]);
const MIME = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".json": "application/json",
  ".jsonl": "application/x-ndjson",
  ".gz": "application/gzip",
  ".png": "image/png",
  ".wasm": "application/wasm",
};

const GPU_SPY_SCRIPT = `
(() => {
  const counts = {
    createTexture: 0,
    createBuffer: 0,
    createComputePipeline: 0,
    createComputePipelineAsync: 0,
    createRenderPipeline: 0,
    createRenderPipelineAsync: 0,
    createShaderModule: 0,
    beginRenderPass: 0,
    beginComputePass: 0,
  };
  const gpuErrors = [];
  let deviceLostCount = 0;

  if (typeof GPUDevice !== "undefined" && GPUDevice.prototype) {
    for (const method of [
      "createTexture",
      "createBuffer",
      "createComputePipeline",
      "createComputePipelineAsync",
      "createRenderPipeline",
      "createRenderPipelineAsync",
      "createShaderModule",
    ]) {
      const orig = GPUDevice.prototype[method];
      if (typeof orig !== "function") continue;
      GPUDevice.prototype[method] = function (...args) {
        counts[method] += 1;
        return orig.apply(this, args);
      };
    }
  }
  if (typeof GPUCommandEncoder !== "undefined" && GPUCommandEncoder.prototype) {
    for (const method of ["beginRenderPass", "beginComputePass"]) {
      const orig = GPUCommandEncoder.prototype[method];
      if (typeof orig !== "function") continue;
      GPUCommandEncoder.prototype[method] = function (...args) {
        counts[method] += 1;
        return orig.apply(this, args);
      };
    }
  }
  if (typeof GPUAdapter !== "undefined" && GPUAdapter.prototype && GPUAdapter.prototype.requestDevice) {
    const origReq = GPUAdapter.prototype.requestDevice;
    GPUAdapter.prototype.requestDevice = async function (...args) {
      const dev = await origReq.apply(this, args);
      dev.addEventListener("uncapturederror", (ev) => {
        gpuErrors.push(String(ev.error?.message || ev.error || "uncapturederror"));
      });
      dev.lost.then((info) => {
        if (info?.reason !== "destroyed") {
          deviceLostCount += 1;
          gpuErrors.push("device.lost: " + String(info?.message || info?.reason || "unknown"));
        }
      });
      return dev;
    };
  }
  window.__gpuSpy = {
    reset() {
      for (const k of Object.keys(counts)) counts[k] = 0;
    },
    snapshot() {
      return { ...counts };
    },
    getErrors() {
      return [...gpuErrors];
    },
    getDeviceLostCount() {
      return deviceLostCount;
    },
  };
})();
`;

function readMachineStatus() {
  try {
    const raw = execFileSync("python3", [join(REPO, "tools/vj_status.py")], { encoding: "utf8" });
    const parsed = JSON.parse(raw);
    return {
      load_1m: parsed.load_1m ?? null,
      fps_trustworthy: Boolean(parsed.fps_trustworthy),
      notes: parsed.notes ?? [],
    };
  } catch (err) {
    return { load_1m: null, fps_trustworthy: false, error: String(err) };
  }
}

function sha256Buf(buf) {
  return createHash("sha256").update(buf).digest("hex");
}

function percentile(sorted, q) {
  if (!sorted.length) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor(q * (sorted.length - 1)));
  return sorted[idx];
}

// Generate deterministic worst-case stress recording in kit replay JSONL format.
function writeStressRecording() {
  mkdirSync(OUT_DIR, { recursive: true });
  const outPath = join(OUT_DIR, "stress.jsonl");
  const lines = [JSON.stringify({ project: "swarm_stress", song: "synthetic_stress", song_s: 9.0, fps: 60 })];
  const duration = 8.6;
  const steps = Math.round(duration * 60);
  const targetHue = 0.3562; // shifted +0.5 from drowning drop (~0.856)

  for (let i = 0; i <= steps; i++) {
    const t = Number((i / 60).toFixed(4));
    const u = Math.min(1, t / 4.5);
    const lvl = Number((0.75 + 0.25 * u).toFixed(4));
    const bass = Number((0.65 + 0.35 * u).toFixed(4));
    const inten = Number((0.80 + 0.20 * u).toFixed(4));
    const energy = Number((0.85 + 0.15 * u).toFixed(4));
    const build = Number((0.70 + 0.30 * u).toFixed(4));
    const dropEnv = Number((0.60 + 0.40 * u).toFixed(4));
    const beat = t >= 7.5 ? 1.0 : Number(Math.max(0, 1.0 - ((t * 2.5) % 1.0) * 2.2).toFixed(4));
    const strobe = t >= 7.8 ? 1.0 : i % 24 === 0 && t > 2.0 ? 0.6 : 0.0;
    const span = 1.0 + targetHue - 0.92;
    const hue = Number(((0.92 + span * Math.min(1, t / 7.2)) % 1.0).toFixed(4));

    lines.push(JSON.stringify({ t, a: "/vj/level", v: [lvl] }));
    lines.push(JSON.stringify({ t, a: "/vj/bass", v: [bass] }));
    lines.push(JSON.stringify({ t, a: "/vj/intensity", v: [inten] }));
    lines.push(JSON.stringify({ t, a: "/vj/energy", v: [energy] }));
    lines.push(JSON.stringify({ t, a: "/vj/build", v: [build] }));
    lines.push(JSON.stringify({ t, a: "/vj/drop_env", v: [dropEnv] }));
    lines.push(JSON.stringify({ t, a: "/vj/beat", v: [beat] }));
    lines.push(JSON.stringify({ t, a: "/vj/strobe", v: [strobe] }));
    if (i % 3 === 0 || t >= 7.2) {
      lines.push(JSON.stringify({ t, a: "/vj/hue", v: [hue] }));
    }

    // Two overlapping real /vj/shock pulses: t=7.90 and t=8.40 (0.10 s before capture at 8.50).
    if (i === Math.round(7.90 * 60) || i === Math.round(8.40 * 60)) {
      lines.push(JSON.stringify({ t, a: "/vj/shock", v: [1.5] }));
    } else if (i === Math.round(7.95 * 60) || i === Math.round(8.45 * 60)) {
      lines.push(JSON.stringify({ t, a: "/vj/shock", v: [0.0] }));
    }
    if (i === Math.round(8.30 * 60)) {
      lines.push(JSON.stringify({ t, a: "/vj/hit", v: [1.0] }));
    } else if (i === Math.round(8.35 * 60)) {
      lines.push(JSON.stringify({ t, a: "/vj/hit", v: [0.0] }));
    }
    if (i === Math.round(8.20 * 60)) {
      lines.push(JSON.stringify({ t, a: "/vj/drop", v: [1.0] }));
    } else if (i === Math.round(8.25 * 60)) {
      lines.push(JSON.stringify({ t, a: "/vj/drop", v: [0.0] }));
    }
  }
  writeFileSync(outPath, lines.join("\n") + "\n");
  return "/three/scenes/swarm/tests/out/stress.jsonl";
}

function startStaticServer() {
  return new Promise((resolvePromise, rejectPromise) => {
    const server = createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
      const rel = normalize(urlPath).replace(/^\/+/, "");
      let filePath = resolve(REPO, rel);
      if (!filePath.startsWith(REPO)) {
        res.writeHead(403);
        res.end("forbidden");
        return;
      }
      if (existsSync(filePath) && statSync(filePath).isDirectory()) {
        filePath = join(filePath, "index.html");
      }
      if (!existsSync(filePath)) {
        res.writeHead(404);
        res.end("not found: " + urlPath);
        return;
      }
      const ext = extname(filePath);
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      res.end(readFileSync(filePath));
    });
    let port = 18421;
    const tryListen = () => {
      while (FORBIDDEN_PORTS.has(port)) port += 1;
      server.once("error", (err) => {
        if (err.code === "EADDRINUSE") {
          port += 1;
          tryListen();
        } else {
          rejectPromise(err);
        }
      });
      server.listen(port, "127.0.0.1", () => resolvePromise({ server, port }));
    };
    tryListen();
  });
}

function ensureSharedChrome() {
  const raw = execFileSync("python3", [join(REPO, "tools/chrome_shared.py"), "start"], { encoding: "utf8" });
  return JSON.parse(raw);
}

async function openTab(chromePort, width = 1920, height = 1080) {
  const base = `http://127.0.0.1:${chromePort}`;
  const target = await (await fetch(`${base}/json/new?about:blank`, { method: "PUT" })).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((ok, fail) => {
    ws.onopen = ok;
    ws.onerror = fail;
  });
  let seq = 0;
  const pending = new Map();
  const consoleErrors = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
      return;
    }
    if (m.method === "Runtime.consoleAPICalled" && m.params?.type === "error") {
      const txt = (m.params.args || []).map((a) => a.value ?? a.description ?? "").join(" ");
      consoleErrors.push(txt);
    } else if (m.method === "Runtime.exceptionThrown") {
      consoleErrors.push(m.params?.exceptionDetails?.text || "exceptionThrown");
    }
  };
  const send = (method, params = {}) =>
    new Promise((ok, fail) => {
      const id = ++seq;
      pending.set(id, (resp) => {
        if (resp.error) fail(new Error(`${method}: ${resp.error.message}`));
        else ok(resp.result);
      });
      ws.send(JSON.stringify({ id, method, params }));
    });
  const evaluate = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) {
      throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text || "eval error");
    }
    return r.result?.value;
  };

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.addScriptToEvaluateOnNewDocument", { source: GPU_SPY_SCRIPT });
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });

  async function navigateAndWait(url, minFrames = 3, timeoutMs = 45000) {
    consoleErrors.length = 0;
    await send("Page.navigate", { url });
    const t0 = Date.now();
    let state = null;
    while (Date.now() - t0 < timeoutMs) {
      await new Promise((r) => setTimeout(r, 120));
      state = await evaluate(
        "({ready: !!window.__kit?.ready, frames: window.__kit?.frames || 0, error: window.__kit?.error || null, backend: window.__kit?.backend || null})"
      ).catch(() => null);
      if (state && (state.error || (state.ready && state.frames >= minFrames))) break;
    }
    if (!state || !state.ready || state.error) {
      throw new Error(`Page failed (${url}): ${JSON.stringify(state)} consoleErrors=${JSON.stringify(consoleErrors)}`);
    }
    return state;
  }

  async function screenshotPng(outPath) {
    // Wait one rAF so latest WebGPU render is presented cleanly before capture.
    await evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))");
    const shot = await send("Page.captureScreenshot", { format: "png" });
    const buf = Buffer.from(shot.data, "base64");
    if (outPath) writeFileSync(outPath, buf);
    return buf;
  }

  async function close() {
    await fetch(`${base}/json/close/${target.id}`).catch(() => {});
    ws.close();
  }

  return { send, evaluate, navigateAndWait, screenshotPng, close, consoleErrors };
}

async function runDriverSpyAndScaleCheck(baseUrl, chromePort) {
  console.log("[capture] Running WebGPU driver spy & live scale-switch allocation check...");
  const tab = await openTab(chromePort);
  try {
    // 1. Fixed 1080p: calm -> drop -> stress transitions with zero post-init GPU allocations.
    await tab.navigateAndWait(`${baseUrl}?fixed=1&lockCam=1`, 8);
    const spyFixed = await tab.evaluate(`(async () => {
      const waitFrames = async (n) => {
        const start = window.__kit.frames;
        while (window.__kit.frames < start + n) {
          await new Promise(r => requestAnimationFrame(r));
        }
      };
      await waitFrames(5);
      window.__gpuSpy.reset();
      const ctrl = window.__kit.controls;
      // calm hold
      ctrl.touch("level", 0.25, 1);
      ctrl.touch("bass", 0.05, 1);
      await waitFrames(15);
      // drop transition
      ctrl.touch("level", 0.9, 2);
      ctrl.touch("bass", 0.85, 2);
      ctrl.touch("drop_env", 0.9, 2);
      ctrl.fire("drop", 1.0, 2);
      ctrl.fire("shock", 1.4, 2);
      await waitFrames(25);
      // stress transition
      ctrl.touch("level", 1.0, 3);
      ctrl.touch("bass", 1.0, 3);
      ctrl.touch("intensity", 1.0, 3);
      ctrl.touch("strobe", 1.0, 3);
      ctrl.touch("hue", 0.36, 3);
      ctrl.touch("orbit", 0.0, 3);
      ctrl.touch("sun_angle", 1.0, 3);
      ctrl.fire("shock", 1.5, 3);
      ctrl.fire("hit", 1.0, 3);
      await waitFrames(30);
      return {
        backend: window.__kit.backend,
        allocAfterInit: window.__gpuSpy.snapshot(),
        gpuErrors: window.__gpuSpy.getErrors(),
        deviceLost: window.__gpuSpy.getDeviceLostCount(),
        scale: window.__kit.post.scale,
        worldPerPxAt1: window.__swarmDebug?.worldPerPxAt1 ?? null,
      };
    })()`);

    // 2. Live scale-switch check via tight budget (forces scaler 1.0 -> 0.875 -> 0.75) + check uWorldPerPxAt1 tracking.
    await tab.navigateAndWait(`${baseUrl}?budget=0.25`, 1);
    const spyScale = await tab.evaluate(`(async () => {
      window.__gpuSpy.reset();
      const seenScales = new Map();
      const startFrame = window.__kit.frames;
      seenScales.set(window.__kit.post.scale, window.__swarmDebug?.worldPerPxAt1 ?? null);
      while (window.__kit.frames < startFrame + 90) {
        await new Promise(r => requestAnimationFrame(r));
        const s = window.__kit.post.scale;
        if (!seenScales.has(s)) {
          seenScales.set(s, window.__swarmDebug?.worldPerPxAt1 ?? null);
        }
      }
      const allocAfterInit = window.__gpuSpy.snapshot();
      return {
        seenScales: Object.fromEntries([...seenScales.entries()].sort((a, b) => a[0] - b[0])),
        allocAfterInit,
        gpuErrors: window.__gpuSpy.getErrors(),
        deviceLost: window.__gpuSpy.getDeviceLostCount(),
      };
    })()`);

    // 3. Explicit locked scales 1.0, 0.875, 0.75 verifying exact live uWorldPerPxAt1 scaling.
    const explicitScales = {};
    for (const sc of [1.0, 0.875, 0.75]) {
      await tab.navigateAndWait(`${baseUrl}?scale=${sc}&still=1&t=1`, 3);
      explicitScales[String(sc)] = await tab.evaluate(
        "({scale: window.__kit.post.scale, worldPerPxAt1: window.__swarmDebug?.worldPerPxAt1 ?? null, gpuErrors: window.__gpuSpy.getErrors()})"
      );
    }

    return {
      fixedTransition: spyFixed,
      dynamicScaleDrop: spyScale,
      explicitScales,
      consoleErrors: [...tab.consoleErrors],
    };
  } finally {
    await tab.close();
  }
}

async function runComputeTimestampAudit(baseUrl, chromePort) {
  console.log("[capture] Auditing kit v0.7 compute timestamps across Frame 1, ?still=1&t=30 (1800 steps), and 1120 live frames...");
  const result = {};

  // 1. Frame 1 pool pre-allocation and zero post-init GPU allocations on kit v0.7:
  {
    const tab = await openTab(chromePort);
    try {
      await tab.navigateAndWait(`${baseUrl}?fixed=1`, 1, 60000);
      result.frame1Pool = await tab.evaluate(`(async () => {
        const cPool = window.__swarmDebug?.renderer?.backend?.timestampQueryPool?.compute;
        const atF1 = {
          hasComputePool: Boolean(cPool),
          computeQueryIndexAtF1: window.__swarmDebug?.computeQueryIndex ?? -1,
          passesKeys: Object.keys(window.__kit.post.gpu?.passes || {}),
        };
        window.__gpuSpy.reset();
        const startF = window.__kit.frames;
        while (window.__kit.frames < startF + 10) {
          await new Promise(r => requestAnimationFrame(r));
        }
        return {
          ...atF1,
          allocAfterF1: window.__gpuSpy.snapshot(),
          gpuErrors: window.__gpuSpy.getErrors(),
          deviceLost: window.__gpuSpy.getDeviceLostCount(),
        };
      })()`);
      result.frame1Pool.consoleErrors = [...tab.consoleErrors];
    } finally {
      await tab.close();
    }
  }

  // 2. ?still=1&t=30 (1800 synchronous update steps: kit v0.7 pauses trackTimestamp while stepping):
  {
    const tab = await openTab(chromePort);
    try {
      await tab.navigateAndWait(`${baseUrl}?still=1&t=30`, 3, 90000);
      result.still30 = await tab.evaluate(`({
        backend: window.__kit.backend,
        updateCalls: window.__swarmDebug?.updateCalls ?? 0,
        computeQueryIndex: window.__swarmDebug?.computeQueryIndex ?? -1,
        hasComputePool: Boolean(window.__swarmDebug?.renderer?.backend?.timestampQueryPool?.compute),
        poolPending: Boolean(window.__swarmDebug?.renderer?.backend?.timestampQueryPool?.compute?.pendingResolve),
        poolMapState: window.__swarmDebug?.renderer?.backend?.timestampQueryPool?.compute?.resultBuffer?.mapState ?? null,
        gpuErrors: window.__gpuSpy.getErrors(),
        deviceLost: window.__gpuSpy.getDeviceLostCount(),
      })`);
      result.still30.consoleErrors = [...tab.consoleErrors];
    } finally {
      await tab.close();
    }
  }

  // 3. 1120 live frames on kit v0.7 (past 1024-dispatch pool cap: kit drains compute alongside render):
  {
    const tab = await openTab(chromePort);
    try {
      await tab.navigateAndWait(`${baseUrl}?fixed=1`, 4, 60000);
      result.live1120 = await tab.evaluate(`(async () => {
        window.__gpuSpy.reset();
        const startF = window.__kit.frames;
        let maxQueryIdx = 0;
        let maxFrameGapMs = 0;
        let prevT = performance.now();
        const computeSamples = [];
        const sceneSamples = [];
        const bloomSamples = [];
        const totalSamples = [];
        const stageSumSamples = [];
        while (window.__kit.frames < startF + 1120) {
          await new Promise(r => requestAnimationFrame(r));
          const now = performance.now();
          const gap = now - prevT;
          if (gap > maxFrameGapMs) maxFrameGapMs = gap;
          prevT = now;
          const idx = window.__swarmDebug?.computeQueryIndex ?? 0;
          if (idx > maxQueryIdx) maxQueryIdx = idx;
          const g = window.__kit.post.gpu;
          if (g && g.resolvedCount > 0) {
            const p = g.passes;
            if (p.compute > 0) computeSamples.push(p.compute);
            if (p.scene > 0) sceneSamples.push(p.scene);
            if (p.bloom > 0) bloomSamples.push(p.bloom);
            if (g.totalGpuMs > 0) totalSamples.push(g.totalGpuMs);
            const sum = (p.scene || 0) + (p.bloom || 0) + (p.composite || 0) + (p.aa || 0) + (p.output || 0) + (p.compute || 0);
            if (sum > 0) stageSumSamples.push(sum);
          }
        }
        const pct = (arr, q) => {
          if (!arr.length) return 0;
          const s = arr.slice().sort((a, b) => a - b);
          return Number(s[Math.min(s.length - 1, Math.floor(q * (s.length - 1)))].toFixed(4));
        };
        const cPool = window.__swarmDebug?.renderer?.backend?.timestampQueryPool?.compute;
        return {
          framesRun: window.__kit.frames - startF,
          maxQueryIdx,
          finalQueryIdx: window.__swarmDebug?.computeQueryIndex ?? -1,
          poolPending: Boolean(cPool?.pendingResolve),
          poolMapState: cPool?.resultBuffer?.mapState ?? null,
          maxFrameGapMs: Number(maxFrameGapMs.toFixed(2)),
          passesKeys: Object.keys(window.__kit.post.gpu?.passes || {}),
          resolvedCount: window.__kit.post.gpu?.resolvedCount ?? 0,
          passesComputeP50Ms: pct(computeSamples, 0.5),
          passesComputeP95Ms: pct(computeSamples, 0.95),
          passesSceneP50Ms: pct(sceneSamples, 0.5),
          passesBloomP50Ms: pct(bloomSamples, 0.5),
          totalGpuP50Ms: pct(totalSamples, 0.5),
          totalGpuP95Ms: pct(totalSamples, 0.95),
          stageSumP50Ms: pct(stageSumSamples, 0.5),
          allocAfterInit: window.__gpuSpy.snapshot(),
          gpuErrors: window.__gpuSpy.getErrors(),
          deviceLost: window.__gpuSpy.getDeviceLostCount(),
        };
      })()`);
      result.live1120.consoleErrors = [...tab.consoleErrors];
    } finally {
      await tab.close();
    }
  }

  return result;
}

async function runLayerDiagnostics(baseUrl, chromePort) {
  console.log("[capture] Running calm layer isolation diagnostics (legacy cities vs production)...");
  mkdirSync(LAYERS_DIR, { recursive: true });
  const calmQ = "replay=/docs/port/osc/show__drowning.jsonl.gz&from=158&still=1&t=8.5";
  const layers = ["core", "atm", "ring", "debris", "dust", "cities", "stars"];
  const tab = await openTab(chromePort);
  const out = { legacy: {}, production: {} };
  try {
    for (const layer of layers) {
      await tab.navigateAndWait(`${baseUrl}?${calmQ}&diag_legacy_cities=1&layer=${layer}`, 3);
      const p = join(LAYERS_DIR, `legacy_${layer}.png`);
      await tab.screenshotPng(p);
      out.legacy[layer] = p;
    }
    for (const layer of layers) {
      const qLayer = layer === "cities" ? "far_dust" : layer;
      await tab.navigateAndWait(`${baseUrl}?${calmQ}&layer=${qLayer}`, 3);
      const p = join(LAYERS_DIR, `prod_${layer}.png`);
      await tab.screenshotPng(p);
      out.production[layer] = p;
    }
  } finally {
    await tab.close();
  }
  return out;
}

async function runBeautyAndSweepCaptures(baseUrl, chromePort, stressUrl, includeSweeps = true) {
  console.log("[capture] Capturing 1920x1080 beauty, value, synthetic_sim, corner, hue/sun, motion, and determinism stills...");
  mkdirSync(SHOTS_DIR, { recursive: true });

  const drowning = "/docs/port/osc/show__drowning.jsonl.gz";
  const synthetic = "/docs/port/osc/three_show__synthetic_sim.jsonl.gz";

  const shots = [
    // Primary drowning states
    ["calm", `replay=${drowning}&from=158&still=1&t=8.5`],
    ["build", `replay=${drowning}&from=210&still=1&t=8.7`],
    ["drop", `replay=${drowning}&from=213&still=1&t=8.52`],
    ["calm_lock", `replay=${drowning}&from=158&still=1&t=8.5&lockCam=1`],
    ["build_lock", `replay=${drowning}&from=210&still=1&t=8.7&lockCam=1`],
    ["drop_lock", `replay=${drowning}&from=213&still=1&t=8.52&lockCam=1`],
    // Value passes for visual hierarchy check
    ["calm_value", `replay=${drowning}&from=158&still=1&t=8.5&value=1`],
    ["build_value", `replay=${drowning}&from=210&still=1&t=8.7&value=1`],
    ["drop_value", `replay=${drowning}&from=213&still=1&t=8.52&value=1`],
    ["stress_value", `replay=${stressUrl}&still=1&t=8.5&value=1`],
    // Synthetic_sim song-row states
    ["syn_breakdown", `replay=${synthetic}&from=16&still=1&t=6.0`],
    ["syn_build", `replay=${synthetic}&from=23&still=1&t=6.5`],
    ["syn_drop", `replay=${synthetic}&from=24&still=1&t=6.6`],
    // Worst-case stress + 30 s idle
    ["stress", `replay=${stressUrl}&still=1&t=8.5`],
    ["idle", `still=1&t=30`],
    // Boundary corners
    ["corner_orbit0_drop", `replay=${drowning}&from=213&still=1&t=8.52&c=orbit:0`],
    ["corner_orbit1_calm", `replay=${drowning}&from=158&still=1&t=8.5&c=orbit:1`],
    ["corner_sun0_drop", `replay=${drowning}&from=213&still=1&t=8.52&c=sun_angle:0`],
    ["corner_sun1_drop", `replay=${drowning}&from=213&still=1&t=8.52&c=sun_angle:1`],
  ];

  if (includeSweeps) {
    // 8-step /vj/hue sweep on drop (OKLCH warm invariant)
    for (let i = 0; i < 8; i++) {
      const h = (i / 8).toFixed(4);
      shots.push([`hue${i}`, `replay=${drowning}&from=213&still=1&t=8.52&lockCam=1&c=hue:${h}`]);
    }
    // 5-step /vj/sun_angle sweep on drop (full composite + isolated ?layer=core for terminator verification)
    for (let i = 0; i < 5; i++) {
      const sa = (i / 4).toFixed(2);
      shots.push([`sun${i}`, `replay=${drowning}&from=213&still=1&t=8.52&lockCam=1&c=sun_angle:${sa}`]);
      shots.push([`sun${i}_core`, `replay=${drowning}&from=213&still=1&t=8.52&lockCam=1&layer=core&c=sun_angle:${sa}`]);
    }
    // 6 consecutive 1/60 s frames of smooth build motion with no triggers (mid-step offset +0.25 avoids float truncation).
    for (let k = 0; k < 6; k++) {
      const t = ((474 + k + 0.25) / 60).toFixed(6);
      shots.push([`motion${k}`, `replay=${drowning}&from=210&still=1&t=${t}`]);
    }
    // 6 consecutive 1/60 s frames of active drop motion (post-shock, trigger-free window) for drop shimmer verification.
    for (let k = 0; k < 6; k++) {
      const t = ((513 + k + 0.25) / 60).toFixed(6);
      shots.push([`drop_motion${k}`, `replay=${drowning}&from=213&still=1&t=${t}`]);
    }
  }

  const meta = {};
  const tab = await openTab(chromePort);
  try {
    for (const [name, q] of shots) {
      await tab.navigateAndWait(`${baseUrl}?${q}`, 3, 60000);
      const outPath = join(SHOTS_DIR, `${name}.png`);
      const buf = await tab.screenshotPng(outPath);
      const info = await tab.evaluate(`({
        backend: window.__kit.backend,
        scale: window.__kit.post.scale,
        gpuErrors: window.__gpuSpy.getErrors(),
        deviceLost: window.__gpuSpy.getDeviceLostCount(),
        shaped: window.__swarmDebug ? {
          level: Number(window.__swarmDebug.shaped.level.toFixed(3)),
          bass: Number(window.__swarmDebug.shaped.bass.toFixed(3)),
          hue: Number(window.__swarmDebug.shaped.hue.toFixed(3)),
          intensity: Number(window.__swarmDebug.shaped.intensityNorm.toFixed(3)),
          buildFactor: Number(window.__swarmDebug.shaped.buildFactor.toFixed(3)),
          breakdown: Number(window.__swarmDebug.shaped.breakdown.toFixed(3)),
          rupture: Number(window.__swarmDebug.shaped.rupture.toFixed(3)),
          shockActivity: Number(window.__swarmDebug.shaped.shockActivity.toFixed(3)),
          idleBlend: Number(window.__swarmDebug.shaped.idleBlend.toFixed(3)),
          orbit: Number(window.__swarmDebug.shaped.orbit.toFixed(3)),
          sunAngle: Number(window.__swarmDebug.shaped.sunAngle.toFixed(3)),
          camShot: window.__swarmDebug.shaped.camera.shot,
          camDist: Number(window.__swarmDebug.shaped.camera.dist.toFixed(3)),
        } : null,
      })`);
      meta[name] = {
        file: outPath,
        sha256: sha256Buf(buf),
        consoleErrors: [...tab.consoleErrors],
        ...info,
      };
      console.log(`  captured ${name} (${meta[name].sha256.slice(0, 12)})`);
    }
  } finally {
    await tab.close();
  }

  // Fresh-tab bit-exact determinism verification on drop.
  const tabDet = await openTab(chromePort);
  try {
    await tabDet.navigateAndWait(`${baseUrl}?replay=${drowning}&from=213&still=1&t=8.52`, 3, 60000);
    const detPath = join(SHOTS_DIR, "drop_det.png");
    const detBuf = await tabDet.screenshotPng(detPath);
    const detSha = sha256Buf(detBuf);
    meta.determinism = {
      dropSha1: meta.drop.sha256,
      dropSha2: detSha,
      exactMatch: meta.drop.sha256 === detSha,
    };
    console.log(`  determinism drop exactMatch=${meta.determinism.exactMatch} (${detSha.slice(0, 12)})`);
  } finally {
    await tabDet.close();
  }

  return meta;
}

async function runOscConformanceSweep(baseUrl, chromePort) {
  console.log("[capture] Running 16-row OSC conformance sweep...");
  mkdirSync(SWEEP_DIR, { recursive: true });
  const rowsPath = join(SWARM_DIR, "dist/kit/rows.js");
  const rowsMod = await import(`file://${rowsPath}`);
  const rows = rowsMod.ROWS;

  // Use 640x360 for fast crisp sweep captures (3x smaller PNGs, still exact pixel response).
  const tab = await openTab(chromePort, 640, 360);
  const report = { rows: [], idleFloorFiles: [] };
  try {
    await tab.navigateAndWait(`${baseUrl}?fixed=1`, 8);

    // Bridge queued page trigger events into kit's real controls.apply(messages, t) call so
    // triggers arrive on the frame's message batch (not wiped by next-frame controls.apply([], t)).
    await tab.evaluate(`(() => {
      const ctrl = window.__kit.controls;
      const origApply = ctrl.apply.bind(ctrl);
      const q = [];
      window.__injectOps = (ops) => { for (const op of ops) q.push(op); };
      ctrl.apply = (messages, now) => {
        if (q.length > 0) {
          const batch = Array.isArray(messages) ? messages.concat(q.splice(0)) : q.splice(0);
          return origApply(batch, now);
        }
        return origApply(messages, now);
      };
    })()`);

    const waitFrames = async (n) => {
      await tab.evaluate(`(async () => {
        const s = window.__kit.frames;
        while (window.__kit.frames < s + ${n}) await new Promise(r => requestAnimationFrame(r));
      })()`);
    };

    const resetHold = async () => {
      await tab.evaluate(`(() => {
        const c = window.__kit.controls;
        c.resetDefaults();
        c.hold(null, true, 0);
      })()`);
      await waitFrames(75);
    };

    await resetHold();

    // Capture 3 matched-interval idle floor pairs: 14-frame (for triggers) and 24-frame (for floats).
    for (let i = 0; i < 3; i++) {
      const a = join(SWEEP_DIR, `idle_${i}_a.png`);
      const b = join(SWEEP_DIR, `idle_${i}_b.png`);
      await tab.screenshotPng(a);
      await waitFrames(14);
      await tab.screenshotPng(b);
      report.idleFloorFiles.push([a, b]);
    }

    for (const row of rows) {
      if (row.name === "takeover") {
        report.rows.push({ name: row.name, address: row.address, kind: row.kind, kit_only: true });
        continue;
      }

      if (row.kind === "trigger") {
        await resetHold();
        await waitFrames(30);
        const before = join(SWEEP_DIR, `trig_${row.name}_before.png`);
        const peak1 = join(SWEEP_DIR, `trig_${row.name}_peak1.png`);
        const peak2 = join(SWEEP_DIR, `trig_${row.name}_peak2.png`);
        const after = join(SWEEP_DIR, `trig_${row.name}_after.png`);
        await tab.screenshotPng(before);
        const strength = row.max >= 1.2 ? 1.4 : 1.0;
        await tab.evaluate(`window.__injectOps([{ op: "fire", addr: ${JSON.stringify(row.address)}, strength: ${strength} }])`);
        await waitFrames(6);
        await tab.screenshotPng(peak1);
        await waitFrames(10);
        await tab.screenshotPng(peak2);
        await waitFrames(200);
        await tab.screenshotPng(after);
        report.rows.push({ name: row.name, address: row.address, kind: "trigger", before, peak1, peak2, after });
        continue;
      }

      if (row.kind === "int") {
        // /vj/cam across valid shot indices 0..5
        await resetHold();
        const shots = [];
        for (let v = 0; v <= 5; v++) {
          await tab.evaluate(`window.__kit.controls.touch(${JSON.stringify(row.name)}, ${v}, 0)`);
          await waitFrames(6);
          const f = join(SWEEP_DIR, `int_${row.name}_${v}.png`);
          await tab.screenshotPng(f);
          shots.push({ value: v, file: f });
        }
        report.rows.push({ name: row.name, address: row.address, kind: "int", steps: shots });
        continue;
      }

      // Continuous float row: sweep 0, 0.25, 0.5, 0.75, 1.0.
      await resetHold();
      // For /vj/beat, also test rising edge pulse + decay separately.
      const stepVals = [0.0, 0.25, 0.5, 0.75, 1.0];
      const steps = [];
      for (let i = 0; i < stepVals.length; i++) {
        const v = stepVals[i];
        await tab.evaluate(`window.__kit.controls.touch(${JSON.stringify(row.name)}, ${v}, 0)`);
        // Give controls and physics enough frames to settle clearly (longer for energy/orbit/build/drop_env).
        const settle = row.name === "strobe" ? 2 : row.name === "energy" ? 45 : 34;
        await waitFrames(settle);
        const f = join(SWEEP_DIR, `float_${row.name}_${i}.png`);
        await tab.screenshotPng(f);
        steps.push({ value: v, file: f });
      }
      const rowEntry = { name: row.name, address: row.address, kind: "float", steps };

      if (row.name === "beat") {
        await resetHold();
        await tab.evaluate(`window.__kit.controls.touch("beat", 0, 0)`);
        await waitFrames(24);
        const before = join(SWEEP_DIR, "edge_beat_before.png");
        const peak = join(SWEEP_DIR, "edge_beat_peak.png");
        const after = join(SWEEP_DIR, "edge_beat_after.png");
        await tab.screenshotPng(before);
        await tab.evaluate(`window.__kit.controls.touch("beat", 0.95, 0)`);
        await waitFrames(6);
        await tab.screenshotPng(peak);
        await tab.evaluate(`window.__kit.controls.touch("beat", 0.0, 0)`);
        await waitFrames(90);
        await tab.screenshotPng(after);
        rowEntry.edgePulse = { before, peak, after };
      }

      report.rows.push(rowEntry);
    }
  } finally {
    await tab.close();
  }
  return report;
}

async function runTimingAndScalerBenchmarks(baseUrl, chromePort, stressUrl) {
  console.log("[capture] Running 600-frame fixed-1080p & unlocked-scaler GPU benchmarks...");
  const drowning = "/docs/port/osc/show__drowning.jsonl.gz";
  const states = [
    ["calm", `replay=${drowning}&from=158`],
    ["build", `replay=${drowning}&from=210`],
    ["drop", `replay=${drowning}&from=213`],
    ["stress", `replay=${stressUrl}&from=0`],
  ];

  const statusBefore = readMachineStatus();
  const fixed1080 = {};
  const unlockedLive = {};

  for (const [name, q] of states) {
    // 1. Fixed 1080p (?fixed=1 locks scale = 1.0): 600 live frames + isolated compute wall clock.
    const tabFixed = await openTab(chromePort);
    try {
      await tabFixed.navigateAndWait(`${baseUrl}?${q}&fixed=1`, 10, 60000);
      const res = await tabFixed.evaluate(`(async () => {
        const renderer = window.__swarmDebug.renderer;
        const queue = renderer.backend.device.queue;
        const waitFrame = () => new Promise(r => requestAnimationFrame(r));

        // 60-frame DVFS warm-up
        for (let i = 0; i < 60; i++) await waitFrame();

        const wallMs = [];
        const frameIntervalMs = [];
        const scenePassMs = [];
        const bloomPassMs = [];
        const compositePassMs = [];
        const outputPassMs = [];
        const computePassMs = [];
        const totalGpuMs = [];

        let prevFrameMs = performance.now();
        for (let i = 0; i < 600; i++) {
          await waitFrame();
          // kit.js ran scene.update(f) + post.render() earlier in this rAF turn;
          // lastUpdateStartMs marks the exact start of scene.update(f) (excluding idle vsync sleep).
          const tStart = window.__swarmDebug.lastUpdateStartMs;
          const nowAfterSubmit = performance.now();
          frameIntervalMs.push(nowAfterSubmit - prevFrameMs);
          prevFrameMs = nowAfterSubmit;

          await queue.onSubmittedWorkDone();
          const tDone = performance.now();
          if (tStart > 0 && tDone >= tStart) {
            wallMs.push(tDone - tStart);
          }

          const g = window.__kit.post.gpu;
          if (g && g.resolvedCount > 0) {
            scenePassMs.push(g.passes.scene);
            bloomPassMs.push(g.passes.bloom);
            compositePassMs.push(g.passes.composite);
            outputPassMs.push(g.passes.output);
            if (g.passes.compute > 0) computePassMs.push(g.passes.compute);
            totalGpuMs.push(g.totalGpuMs);
          }
        }

        // Isolated compute wall clock (30 dispatches back-to-back with onSubmittedWorkDone)
        const computeWallMs = [];
        for (let i = 0; i < 30; i++) {
          const t0 = performance.now();
          renderer.compute(window.__swarmDebug.sim.updateCompute);
          await queue.onSubmittedWorkDone();
          computeWallMs.push(performance.now() - t0);
        }

        const pct = (arr, p) => {
          if (!arr.length) return 0;
          const s = arr.slice().sort((a, b) => a - b);
          return Number(s[Math.min(s.length - 1, Math.floor(p * (s.length - 1)))].toFixed(3));
        };

        return {
          scale: window.__kit.post.scale,
          frames: 600,
          timestampSupported: Boolean(window.__kit.post.gpu?.timestampSupported),
          frameIntervalP50Ms: pct(frameIntervalMs, 0.5),
          wallSubmittedDoneP50Ms: pct(wallMs, 0.5),
          wallSubmittedDoneP95Ms: pct(wallMs, 0.95),
          passesSceneP50Ms: pct(scenePassMs, 0.5),
          passesSceneP95Ms: pct(scenePassMs, 0.95),
          passesBloomP50Ms: pct(bloomPassMs, 0.5),
          passesCompositeP50Ms: pct(compositePassMs, 0.5),
          passesOutputP50Ms: pct(outputPassMs, 0.5),
          passesComputeP50Ms: pct(computePassMs, 0.5),
          passesComputeP95Ms: pct(computePassMs, 0.95),
          passesComputeSamples: computePassMs.length,
          totalGpuP50Ms: pct(totalGpuMs, 0.5),
          totalGpuP95Ms: pct(totalGpuMs, 0.95),
          computeIsolatedWallP50Ms: pct(computeWallMs, 0.5),
          gpuErrors: window.__gpuSpy.getErrors(),
          deviceLost: window.__gpuSpy.getDeviceLostCount(),
        };
      })()`);
      fixed1080[name] = res;
      console.log(`  fixed1080 ${name}: totalGpu=${res.totalGpuP50Ms}/${res.totalGpuP95Ms}ms scene=${res.passesSceneP50Ms}/${res.passesSceneP95Ms}ms bloom=${res.passesBloomP50Ms}ms compute=${res.passesComputeP50Ms}/${res.passesComputeP95Ms}ms wallP50=${res.wallSubmittedDoneP50Ms}ms`);
    } finally {
      await tabFixed.close();
    }

    // 2. Unlocked live mode (no ?fixed=1, no ?scale=, no ?still=): 600 frames observing real scaler.
    const tabLive = await openTab(chromePort);
    try {
      await tabLive.navigateAndWait(`${baseUrl}?${q}`, 6, 60000);
      const res = await tabLive.evaluate(`(async () => {
        const waitFrame = () => new Promise(r => requestAnimationFrame(r));
        // 60-frame DVFS warm-up
        for (let i = 0; i < 60; i++) await waitFrame();

        const scales = [];
        const sceneMs = [];
        const bloomMs = [];
        const computeMs = [];
        const totalMs = [];
        let scaleTransitions = 0;
        let prevScale = window.__kit.post.scale;

        for (let i = 0; i < 600; i++) {
          await waitFrame();
          const sc = window.__kit.post.scale;
          scales.push(sc);
          if (sc !== prevScale) {
            scaleTransitions += 1;
            prevScale = sc;
          }
          const g = window.__kit.post.gpu;
          if (g && g.resolvedCount > 0) {
            sceneMs.push(g.passes.scene);
            bloomMs.push(g.passes.bloom);
            if (g.passes.compute > 0) computeMs.push(g.passes.compute);
            totalMs.push(g.totalGpuMs);
          }
        }
        const pct = (arr, p) => {
          if (!arr.length) return 0;
          const s = arr.slice().sort((a, b) => a - b);
          return Number(s[Math.min(s.length - 1, Math.floor(p * (s.length - 1)))].toFixed(3));
        };
        const counts = {};
        for (const s of scales) counts[String(s)] = (counts[String(s)] || 0) + 1;
        return {
          frames: 600,
          minScale: Math.min(...scales),
          finalScale: scales[scales.length - 1],
          scaleHistogram: counts,
          scaleTransitions,
          passesSceneP50Ms: pct(sceneMs, 0.5),
          passesSceneP95Ms: pct(sceneMs, 0.95),
          passesBloomP50Ms: pct(bloomMs, 0.5),
          passesComputeP50Ms: pct(computeMs, 0.5),
          passesComputeP95Ms: pct(computeMs, 0.95),
          passesComputeSamples: computeMs.length,
          totalGpuP50Ms: pct(totalMs, 0.5),
          totalGpuP95Ms: pct(totalMs, 0.95),
          gpuErrors: window.__gpuSpy.getErrors(),
          deviceLost: window.__gpuSpy.getDeviceLostCount(),
        };
      })()`);
      unlockedLive[name] = res;
      console.log(`  unlocked ${name}: minScale=${res.minScale} finalScale=${res.finalScale} hist=${JSON.stringify(res.scaleHistogram)} totalGpu=${res.totalGpuP50Ms}/${res.totalGpuP95Ms}ms scene=${res.passesSceneP50Ms}/${res.passesSceneP95Ms}ms compute=${res.passesComputeP50Ms}/${res.passesComputeP95Ms}ms`);
    } finally {
      await tabLive.close();
    }
  }

  const statusAfter = readMachineStatus();
  return { statusBefore, statusAfter, fixed1080, unlockedLive };
}

async function main() {
  const mode = process.argv[2] || "all";
  mkdirSync(OUT_DIR, { recursive: true });
  const stressUrl = writeStressRecording();
  const chrome = ensureSharedChrome();
  const { server, port } = await startStaticServer();
  const baseUrl = `http://127.0.0.1:${port}/three/scenes/swarm/dist/`;
  console.log(`[capture] serving repo on ${baseUrl}, chrome CDP on 127.0.0.1:${chrome.port}, mode=${mode}`);

  const summaryPath = join(OUT_DIR, "capture_report.json");
  const summary = existsSync(summaryPath) ? JSON.parse(readFileSync(summaryPath, "utf8")) : {};

  try {
    if (mode === "smoke" || mode === "all") {
      summary.driverSpy = await runDriverSpyAndScaleCheck(baseUrl, chrome.port);
    }
    if (mode === "layers" || mode === "all") {
      summary.layers = await runLayerDiagnostics(baseUrl, chrome.port);
    }
    if (mode === "beauty" || mode === "sweeps" || mode === "all") {
      summary.shots = await runBeautyAndSweepCaptures(baseUrl, chrome.port, stressUrl, mode !== "beauty");
    }
    if (mode === "conformance" || mode === "all") {
      summary.conformance = await runOscConformanceSweep(baseUrl, chrome.port);
    }
    if (mode === "audit" || mode === "all") {
      summary.computeAudit = await runComputeTimestampAudit(baseUrl, chrome.port);
    }
    if (mode === "timing" || mode === "all") {
      summary.timing = await runTimingAndScalerBenchmarks(baseUrl, chrome.port, stressUrl);
    }
    writeFileSync(summaryPath, JSON.stringify(summary, null, 2));
    console.log(`[capture] wrote ${summaryPath}`);
  } finally {
    server.close();
  }
}

main().catch((err) => {
  console.error("[capture] FAILED:", err);
  process.exit(1);
});
