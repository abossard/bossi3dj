// Automated WebGPU verification harness for three/kit/runtime/post.js.
// Serves three/ on 127.0.0.1:18081 only, drives headless Chrome via CDP (Node 24 built-in WebSocket),
// wraps GPUDevice.prototype to assert zero hot-path allocations, measures CDP JSHeapUsedSize,
// writes docs/port/kit-post.json and three/tests/post_scene/sheet.png, and exits non-zero on failure.
import { spawn, execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, normalize, resolve } from "node:path";

const PORT = 18081;
const W = 1920;
const H = 1080;
const THREE_ROOT = resolve(new URL("..", import.meta.url).pathname);
const REPO_ROOT = resolve(THREE_ROOT, "..");
const POST_SCENE_DIR = join(THREE_ROOT, "tests/post_scene");
const OUT_JSON = join(REPO_ROOT, "docs/port/kit-post.json");
const OUT_SHEET = join(POST_SCENE_DIR, "sheet.png");
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const MIME = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".json": "application/json",
  ".png": "image/png",
  ".wasm": "application/wasm",
};

function readMachineStatus() {
  try {
    const raw = execFileSync("python3", [join(REPO_ROOT, "tools/vj_status.py")], { encoding: "utf8" });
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

// Injected BEFORE any module runs so GPUDevice/GPUTexture/GPUCommandEncoder descriptors,
// WGSL shader modules, allocations, and GPU errors are captured mechanically from frame 0.
const GPU_SPY_SCRIPT = `
(() => {
  const counts = {
    createTexture: 0,
    createBuffer: 0,
    createRenderPipeline: 0,
    createRenderPipelineAsync: 0,
    createShaderModule: 0,
  };
  const gpuErrors = [];
  let deviceLostCount = 0;
  let adapterFeatures = [];
  let adapterInfo = null;
  let deviceFeatures = [];
  let shaderModules = [];
  let renderPasses = [];
  let forcedValErrorsRemaining = 0;
  let forcedValErrorMessage = "";

  const texMeta = new WeakMap();
  const viewToTex = new WeakMap();
  const TRANSIENT_BIT =
    typeof GPUTextureUsage !== "undefined" && GPUTextureUsage.TRANSIENT_ATTACHMENT !== undefined
      ? GPUTextureUsage.TRANSIENT_ATTACHMENT
      : 0;

  if (typeof GPUTexture !== "undefined" && GPUTexture.prototype && GPUTexture.prototype.createView) {
    const origCreateView = GPUTexture.prototype.createView;
    GPUTexture.prototype.createView = function (...args) {
      const view = origCreateView.apply(this, args);
      viewToTex.set(view, this);
      return view;
    };
  }

  if (typeof GPUDevice !== "undefined" && GPUDevice.prototype) {
    const origCreateTex = GPUDevice.prototype.createTexture;
    if (typeof origCreateTex === "function") {
      GPUDevice.prototype.createTexture = function (desc, ...rest) {
        counts.createTexture += 1;
        const tex = origCreateTex.call(this, desc, ...rest);
        const usage = Number(desc?.usage || 0);
        texMeta.set(tex, {
          label: desc?.label || "",
          format: desc?.format || "",
          sampleCount: desc?.sampleCount || 1,
          usage,
          hasTransient: TRANSIENT_BIT !== 0 && (usage & TRANSIENT_BIT) !== 0,
          width: Array.isArray(desc?.size) ? desc.size[0] : desc?.size?.width || 0,
          height: Array.isArray(desc?.size) ? desc.size[1] : desc?.size?.height || 0,
        });
        return tex;
      };
    }

    const origCreateShader = GPUDevice.prototype.createShaderModule;
    if (typeof origCreateShader === "function") {
      GPUDevice.prototype.createShaderModule = function (desc, ...rest) {
        counts.createShaderModule += 1;
        shaderModules.push({ label: desc?.label || "", code: String(desc?.code || "") });
        return origCreateShader.call(this, desc, ...rest);
      };
    }

    for (const method of ["createBuffer", "createRenderPipeline", "createRenderPipelineAsync"]) {
      const orig = GPUDevice.prototype[method];
      if (typeof orig !== "function") continue;
      GPUDevice.prototype[method] = function (...args) {
        counts[method] += 1;
        return orig.apply(this, args);
      };
    }

    const origPopErrorScope = GPUDevice.prototype.popErrorScope;
    if (typeof origPopErrorScope === "function") {
      GPUDevice.prototype.popErrorScope = async function (...args) {
        const realErr = await origPopErrorScope.apply(this, args);
        if (forcedValErrorsRemaining > 0) {
          forcedValErrorsRemaining -= 1;
          return realErr || { message: forcedValErrorMessage };
        }
        return realErr;
      };
    }
  }

  if (typeof GPUCommandEncoder !== "undefined" && GPUCommandEncoder.prototype && GPUCommandEncoder.prototype.beginRenderPass) {
    const origBeginPass = GPUCommandEncoder.prototype.beginRenderPass;
    GPUCommandEncoder.prototype.beginRenderPass = function (desc, ...rest) {
      const ca0 = desc?.colorAttachments?.[0] || null;
      const colorTex = ca0?.view ? viewToTex.get(ca0.view) : null;
      const colorMeta = colorTex ? texMeta.get(colorTex) : null;
      const resTex = ca0?.resolveTarget ? viewToTex.get(ca0.resolveTarget) : null;
      const resMeta = resTex ? texMeta.get(resTex) : null;

      const da = desc?.depthStencilAttachment || null;
      const depthTex = da?.view ? viewToTex.get(da.view) : null;
      const depthMeta = depthTex ? texMeta.get(depthTex) : null;

      renderPasses.push({
        label: desc?.label || "",
        colorLabel: colorMeta?.label ?? (ca0 ? "<swapchain>" : ""),
        colorFormat: colorMeta?.format ?? "",
        colorSampleCount: colorMeta?.sampleCount ?? 1,
        colorHasTransient: colorMeta?.hasTransient ?? false,
        colorLoadOp: ca0?.loadOp ?? "",
        colorStoreOp: ca0?.storeOp ?? "",
        hasResolveTarget: Boolean(ca0?.resolveTarget),
        resolveLabel: resMeta?.label ?? "",
        depthLabel: depthMeta?.label ?? "",
        depthSampleCount: depthMeta?.sampleCount ?? (da ? 1 : 0),
        depthHasTransient: depthMeta?.hasTransient ?? false,
        depthLoadOp: da?.depthLoadOp ?? "",
        depthStoreOp: da?.depthStoreOp ?? "",
      });
      return origBeginPass.call(this, desc, ...rest);
    };
  }

  if (typeof GPUAdapter !== "undefined" && GPUAdapter.prototype && GPUAdapter.prototype.requestDevice) {
    const origReq = GPUAdapter.prototype.requestDevice;
    GPUAdapter.prototype.requestDevice = async function (...args) {
      adapterFeatures = [...this.features].sort();
      adapterInfo = this.info
        ? {
            vendor: this.info.vendor || "",
            architecture: this.info.architecture || "",
            device: this.info.device || "",
            description: this.info.description || "",
          }
        : null;
      const dev = await origReq.apply(this, args);
      deviceFeatures = [...dev.features].sort();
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
    getAdapterFeatures() {
      return [...adapterFeatures];
    },
    getDeviceFeatures() {
      return [...deviceFeatures];
    },
    getAdapterInfo() {
      return adapterInfo;
    },
    clearInspection() {
      shaderModules = [];
      renderPasses = [];
    },
    clearRenderPasses() {
      renderPasses = [];
    },
    getShaderModules() {
      return shaderModules.map((m) => ({ ...m }));
    },
    getRenderPasses() {
      return renderPasses.map((p) => ({ ...p }));
    },
    forceValidationErrors(count, msg) {
      forcedValErrorsRemaining = count;
      forcedValErrorMessage = String(msg || "forced-validation-error");
    },
  };
})();
`;

const server = createServer((req, res) => {
  const p = normalize(decodeURIComponent(new URL(req.url, `http://127.0.0.1:${PORT}`).pathname));
  const f = join(THREE_ROOT, p);
  if (!f.startsWith(THREE_ROOT) || !existsSync(f)) {
    res.writeHead(404);
    res.end();
    return;
  }
  res.writeHead(200, { "content-type": MIME[extname(f)] || "application/octet-stream" });
  res.end(readFileSync(f));
});

await new Promise((res, rej) => {
  server.once("error", rej);
  server.listen(PORT, "127.0.0.1", res);
});

const profile = mkdtempSync(join(tmpdir(), "kit-post-check-"));
const SHOTS_DIR = join(profile, "shots");
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--enable-unsafe-webgpu",
    "--enable-gpu",
    "--use-angle=metal",
    "--ignore-gpu-blocklist",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    `--window-size=${W},${H}`,
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "--no-first-run",
    "--no-default-browser-check",
    "about:blank",
  ],
  { stdio: "ignore" }
);

let ws = null;
try {
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 600 && !existsSync(portFile); i++) {
    await new Promise((r) => setTimeout(r, 50));
  }
  if (!existsSync(portFile)) throw new Error("Chrome DevToolsActivePort did not appear");
  const devPort = readFileSync(portFile, "utf8").split("\n")[0];
  const targets = await (await fetch(`http://127.0.0.1:${devPort}/json/list`)).json();
  const pageTarget = targets.find((t) => t.type === "page");
  if (!pageTarget) throw new Error("No Chrome page target");

  ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));

  let nextId = 1;
  const pending = new Map();
  const consoleErrors = [];
  const consoleWarnings = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
    }
    if (m.method === "Runtime.consoleAPICalled") {
      const text = m.params.args.map((a) => a.value ?? a.description).join(" ");
      if (m.params.type === "error") consoleErrors.push(text);
      else if (m.params.type === "warning") consoleWarnings.push(text);
    }
    if (m.method === "Runtime.exceptionThrown") {
      consoleErrors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    }
  };

  const send = (method, params = {}) =>
    new Promise((resolveMsg, rejectMsg) => {
      const id = nextId++;
      pending.set(id, (msg) => {
        if (msg.error) rejectMsg(new Error(`${method}: ${msg.error.message}`));
        else resolveMsg(msg.result);
      });
      ws.send(JSON.stringify({ id, method, params }));
    });

  const evaluate = async (expression) => {
    const res = await send("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    if (res.exceptionDetails) {
      throw new Error(res.exceptionDetails.exception?.description || res.exceptionDetails.text || "JS exception");
    }
    return res.result?.value;
  };

  const getJsHeapUsed = async () => {
    await send("HeapProfiler.collectGarbage");
    const { metrics } = await send("Performance.getMetrics");
    const m = metrics.find((x) => x.name === "JSHeapUsedSize");
    return m ? m.value : null;
  };

  mkdirSync(SHOTS_DIR, { recursive: true });
  const shotTiles = [];
  const captureShot = async (filename, label, crop, boost = 1.0) => {
    const { data } = await send("Page.captureScreenshot", {
      format: "png",
      clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
    });
    const fullPath = join(SHOTS_DIR, filename);
    writeFileSync(fullPath, Buffer.from(data, "base64"));
    shotTiles.push({ path: fullPath, label, crop, boost });
  };

  await send("Runtime.enable");
  await send("Page.enable");
  await send("Performance.enable");
  await send("HeapProfiler.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send("Page.addScriptToEvaluateOnNewDocument", { source: GPU_SPY_SCRIPT });

  const statusBefore = readMachineStatus();
  await send("Page.navigate", { url: `http://127.0.0.1:${PORT}/tests/post_scene/index.html` });

  let ready = false;
  for (let i = 0; i < 600 && !ready; i++) {
    await new Promise((r) => setTimeout(r, 100));
    ready = await evaluate("window.__postProbeReady === true");
  }
  if (!ready) throw new Error("post_scene probe did not become ready");

  const backend = await evaluate("window.__postProbe.backend");
  console.log(`[probe] backend=${backend}`);

  // 0. WebGPU capabilities, driver descriptor / WGSL verification, and forced MSAA fallback test
  console.log("[probe] probing WebGPU capabilities, TBDR descriptors, WGSL, and forced MSAA fallback...");
  const webgpuCapabilities = await evaluate("window.__postProbe.probeWebGPUCapabilities()");
  const driverWgsl = await evaluate("window.__postProbe.runDriverAndWgslInspection()");
  const forcedFallback = await evaluate("window.__postProbe.runForcedMsaaFallbackTest()");
  const bloomRetention = await evaluate("window.__postProbe.runBloomEnergyRetentionCheck()");

  // 1. Colour parity & pure black floor
  console.log("[probe] running parity and black floor...");
  const parity = await evaluate("window.__postProbe.runParityAndBlackFloor()");

  // 2. Zero-allocation invariants, 10 scale changes, 60 sweep frames, and hot-path heap
  console.log("[probe] running zero-alloc sweep & heap check...");
  const sweepInit = await evaluate("window.__postProbe.prepareZeroAllocSweep()");
  const sweep = await evaluate("window.__postProbe.runScaleAndParamSweep()");
  const heapBefore = await getJsHeapUsed();
  const hotRun = await evaluate("window.__postProbe.runHotPathFrames(120)");
  const heapAfter = await getJsHeapUsed();
  await evaluate("window.__postProbe.disposeSweep()");
  const heapDeltaBytes = heapAfter - heapBefore;

  // 3. HDR impulse PSF, NaN/Inf/-1 resilience, and Jimenez vs BloomNode
  console.log("[probe] running HDR impulse PSF & BloomNode comparison...");
  const impulseJimenez = await evaluate("window.__postProbe.runImpulseAndBloomCheck()");
  await captureShot("impulse_jimenez.png", "Jimenez 1000", [320 - 60, 540 - 34, 120, 68]);
  shotTiles.push({ path: join(SHOTS_DIR, "impulse_jimenez.png"), label: "Jimenez 65504", crop: [640 - 60, 540 - 34, 120, 68], boost: 1.0 });
  shotTiles.push({ path: join(SHOTS_DIR, "impulse_jimenez.png"), label: "Jimenez NaN/Inf/-1", crop: [1280 - 60, 540 - 34, 120, 68], boost: 1.0 });

  const impulseStock = await evaluate("window.__postProbe.runStockBloomComparison()");
  await captureShot("impulse_stock.png", "BloomNode 65504", [640 - 60, 540 - 34, 120, 68]);

  // 4. Converged 64x SSAA ground truth, red-control metric self-tests, and production thin-line verification
  console.log("[probe] building 64x SSAA optical ground truth & running red-control self-tests...");
  const ssaaGroundTruth = await evaluate("window.__postProbe.ensureSSAARefs()");
  const redControls = await evaluate("window.__postProbe.runRedControlSelfTests()");
  console.log("[probe] verifying production thin-line metrics across 1.0, 0.875, 0.75 (11.5, 45, 26.6, shader)...");
  const prodThinLines = await evaluate("window.__postProbe.runProdThinLineVerification()");
  console.log("[probe] running scale floor sweep (1.0..0.5) & paired A/B GPU timings...");
  const scaleFloorSweep = await evaluate("window.__postProbe.runScaleFloorSweep()");
  const pairedTimings = await evaluate("window.__postProbe.runPairedTimings()");

  // 4a. AA comparison on 16-frame 1 px normal phase sweep (Row 1 keeps rubric.md's 6 labels; prod is AA MSAA4+FXAA)
  console.log("[probe] running AA comparisons...");
  const aaModes = [
    ["none", "AA None"],
    ["msaa4", "AA MSAA4"],
    ["r1_fxaa", "AA FXAA"],
    ["prod", "AA MSAA4+FXAA"],
    ["smaa", "AA SMAA"],
    ["traa_cutflush", "AA TRAA"],
    ["taau", null],
  ];
  const aaResults = {};
  const row1Tiles = [];
  for (const [mode, tileLabel] of aaModes) {
    console.log(`  AA: ${mode}`);
    aaResults[mode] = await evaluate(`window.__postProbe.runThinLineAA(${JSON.stringify(mode)})`);
    if (tileLabel) {
      const fn = `aa_${mode}.png`;
      const { data } = await send("Page.captureScreenshot", {
        format: "png",
        clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
      });
      const fullPath = join(SHOTS_DIR, fn);
      writeFileSync(fullPath, Buffer.from(data, "base64"));
      row1Tiles.push({ path: fullPath, label: tileLabel, crop: [960 - 60, 540 - 68, 120, 68], boost: 1.0 });
    }
  }

  // 4b. Moving sub-pixel HDR stars bloom firefly shimmer
  console.log("[probe] running star firefly shimmer (Jimenez vs BloomNode)...");
  const starsJimenez = await evaluate('window.__postProbe.runStarShimmer("jimenez")');
  await captureShot("stars_jimenez.png", "Stars Jimenez", [960 - 60, 540 - 34, 120, 68]);
  const starsStock = await evaluate('window.__postProbe.runStarShimmer("stock")');
  await captureShot("stars_stock.png", "Stars BloomNode", [960 - 60, 540 - 34, 120, 68]);

  // 4c. Hard camera cut & strobe ghosting
  console.log("[probe] running hard camera cut & strobe checks...");
  const cutProd = await evaluate('window.__postProbe.runCutAndStrobe("prod")');
  const cutProdShot = join(SHOTS_DIR, "cut_prod.png");
  writeFileSync(cutProdShot, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));
  const cutStockTraa = await evaluate('window.__postProbe.runCutAndStrobe("traa")');
  const cutTraaShot = join(SHOTS_DIR, "cut_traa.png");
  writeFileSync(cutTraaShot, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));
  const cutFlushedTraa = await evaluate('window.__postProbe.runCutAndStrobe("traa_cutflush")');

  // 4d. Non-velocity raymarched / vertex-displaced motion smear
  console.log("[probe] running non-velocity motion smear checks...");
  const noVelProd = await evaluate('window.__postProbe.runNoVelocityMotion("prod")');
  const noVelProdShot = join(SHOTS_DIR, "novel_prod.png");
  writeFileSync(noVelProdShot, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));
  const noVelTraa = await evaluate('window.__postProbe.runNoVelocityMotion("traa")');
  const noVelTraaShot = join(SHOTS_DIR, "novel_traa.png");
  writeFileSync(noVelTraaShot, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));
  const noVelTaau = await evaluate('window.__postProbe.runNoVelocityMotion("taau")');

  // 4e. Dark 0..0.08 ramp banding & black-floor leak
  console.log("[probe] running dark ramp dither vs no-dither...");
  const darkNoDither = await evaluate("window.__postProbe.runDarkRampDither(false)");
  const darkNoDitherShot = join(SHOTS_DIR, "dark_nodither.png");
  writeFileSync(darkNoDitherShot, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));
  const darkDither = await evaluate("window.__postProbe.runDarkRampDither(true)");
  const darkDitherShot = join(SHOTS_DIR, "dark_dither.png");
  writeFileSync(darkDitherShot, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));

  // 5a. Per-pass GPU timings at 1.0, 0.875, 0.75 (floor)
  console.log("[probe] running per-pass GPU timings (60 frames each)...");
  const perPassTimings = await evaluate("window.__postProbe.runPerPassTimings()");

  // 5b. Upscaler comparison against converged 64x SSAA reference (Row 2 keeps 6 tiles; Scale 1.0 Ref is SSAA64)
  console.log("[probe] running upscaler comparisons...");
  const upscaleCases = [
    ["ssaa_ref", 1.0, "Scale 1.0 Ref"],
    ["prod", 0.875, "Prod CatRom 0.875"],
    ["prod", 0.75, "Prod CatRom 0.75"],
    ["easu_before", 0.75, "EASU-Only 0.75"],
    ["bilinear_post", 0.75, "Bilinear 0.75"],
    ["fsr1", 0.75, "FSR1 RCAS 0.75"],
    ["lin_bilinear", 0.75, null],
    ["lanczos2_before", 0.75, null],
    ["taau", 0.75, null],
  ];
  const upscalerResults = {};
  const row2Tiles = [];
  for (const [up, sc, label] of upscaleCases) {
    const key = `${up}_${sc}`;
    console.log(`  Upscaler: ${key}`);
    upscalerResults[key] = await evaluate(`window.__postProbe.runUpscalerCase(${JSON.stringify(up)}, ${sc})`);
    if (label) {
      const fn = `up_${up}_${sc}.png`;
      const fullPath = join(SHOTS_DIR, fn);
      writeFileSync(fullPath, Buffer.from((await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } })).data, "base64"));
      row2Tiles.push({ path: fullPath, label, crop: [960 - 60, 540 - 34, 120, 68], boost: 1.0 });
    }
  }

  // 5c. Closed-loop scaler test under dialable TSL fragment load
  console.log("[probe] running closed-loop scaler under dialable TSL load...");
  const closedLoop = await evaluate("window.__postProbe.runClosedLoopScaler()");
  await evaluate("window.__postProbe.disposeActive()");

  const gpuErrors = await evaluate("window.__gpuSpy.getErrors()");
  const deviceLostCount = await evaluate("window.__gpuSpy.getDeviceLostCount()");
  const statusAfter = readMachineStatus();

  // Assemble the 24-tile contact sheet matching rubric.md's 6x4 layout.
  const row3Tiles = shotTiles;
  const row4Tiles = [
    { path: darkNoDitherShot, label: "Dark No-Dither 8x", crop: [200, 506, 120, 68], boost: 8.0 },
    { path: darkDitherShot, label: "Dark Dither 8x", crop: [200, 506, 120, 68], boost: 8.0 },
    { path: cutProdShot, label: "Cut t+1 Prod", crop: [960 - 120, 540 - 68, 240, 136], boost: 1.0 },
    { path: cutTraaShot, label: "Cut t+1 StockTRAA", crop: [960 - 120, 540 - 68, 240, 136], boost: 1.0 },
    { path: noVelProdShot, label: "NoVel Motion Prod", crop: [960 - 120, 540 - 68, 240, 136], boost: 1.0 },
    { path: noVelTraaShot, label: "NoVel Motion TRAA", crop: [960 - 120, 540 - 68, 240, 136], boost: 1.0 },
  ];
  const manifestPath = join(SHOTS_DIR, "manifest.json");
  writeFileSync(manifestPath, JSON.stringify({ tiles: [...row1Tiles, ...row2Tiles, ...row3Tiles, ...row4Tiles] }, null, 2));
  execFileSync(join(REPO_ROOT, ".venv/bin/python"), [join(POST_SCENE_DIR, "make_sheet.py"), manifestPath, OUT_SHEET], {
    stdio: "inherit",
  });

  // Helper assertions for driver descriptors, WGSL, thin lines, and red controls.
  const scenePassAt = (sc) => driverWgsl.framesByScale[sc]?.[0] || null;
  const allScalesTBDRValid = ["1", "0.875", "0.75"].every((sc) => {
    const passes = driverWgsl.framesByScale[sc] || [];
    const sp = passes[0];
    if (!sp) return false;
    const expectedPasses = sc === "1" ? 3 : 4;
    const noHiddenFB = passes.length === expectedPasses && passes.every((p) => !p.colorLabel.includes("frameBufferTarget"));
    const transientOk = !webgpuCapabilities.hasTransientEnum || (sp.colorHasTransient && sp.depthHasTransient);
    return (
      noHiddenFB &&
      sp.colorSampleCount === 4 &&
      sp.colorStoreOp === "discard" &&
      sp.hasResolveTarget === true &&
      sp.depthSampleCount === 4 &&
      sp.depthStoreOp === "discard" &&
      transientOk
    );
  });

  const wgslValid =
    driverWgsl.agxModuleLabels.length === 1 &&
    driverWgsl.srgbModuleLabels.length === 1 &&
    driverWgsl.catromModule !== null &&
    driverWgsl.catromModule.sampleMatches === 5 &&
    driverWgsl.catromModule.loadMatches === 4 &&
    driverWgsl.catromModule.ignMatches >= 1 &&
    driverWgsl.catromModule.agxMatches === 0 &&
    driverWgsl.catromModule.srgbMatches === 0 &&
    driverWgsl.fxaaCanvasModule !== null &&
    driverWgsl.fxaaCanvasModule.has12StepLoop === true &&
    driverWgsl.fxaaCanvasModule.ignMatches >= 1 &&
    driverWgsl.fxaaCanvasModule.agxMatches === 0 &&
    driverWgsl.fxaaRenderModule !== null &&
    driverWgsl.fxaaRenderModule.has12StepLoop === true &&
    driverWgsl.fxaaRenderModule.ignMatches === 0;

  const p10 = prodThinLines.byScale["1"];
  const p0875 = prodThinLines.byScale["0.875"];
  const p075 = prodThinLines.byScale["0.75"];

  const checkEdgeClean = (eb, maxRough) =>
    eb.brightOvershoot <= 0.005 &&
    eb.interiorRingingDip <= 0.005 &&
    eb.chromaExcessDeltaVsSsaa <= 0.01 &&
    eb.edgeRoughnessPx <= maxRough;

  const ssaaSelfOk =
    redControls.ssaa_ref.geom_11_5.longestGapPx === 0 &&
    redControls.ssaa_ref.geom_11_5.energyRatio >= 0.95 &&
    redControls.ssaa_ref.geom_11_5.energyRatio <= 1.05 &&
    redControls.ssaa_ref.geom_11_5.fwhmRatio >= 0.95 &&
    redControls.ssaa_ref.geom_11_5.fwhmRatio <= 1.05 &&
    redControls.ssaa_ref.edgeBlade.brightOvershoot === 0 &&
    redControls.ssaa_ref.edgeBlade.chromaExcessDeltaVsSsaa <= 0.005;

  const redControlsFailAsExpected =
    ssaaSelfOk &&
    redControls.round1_0x_fxaa_1_0.geom_11_5.longestGapPx > 0 &&
    redControls.round1_0x_fxaa_1_0.geom_11_5.energyRatio < 0.5 &&
    redControls.round1_0x_lin_bilinear_0_75.geom_11_5.longestGapPx > 0 &&
    redControls.round1_0x_lin_bilinear_0_75.edgeBlade.chromaExcessDeltaVsSsaa > 0.015 &&
    redControls.round1_0x_lin_bilinear_0_5.geom_11_5.longestGapPx > 0 &&
    redControls.round1_0x_lin_bilinear_0_5.geom_11_5.fwhmRatio > 1.5 &&
    redControls.round1_0x_lin_bilinear_0_5.edgeBlade.chromaExcessDeltaVsSsaa > 0.03 &&
    redControls.lin_hdr_msaa4_bilinear_0_75.geom_11_5.energyRatio > 1.25 &&
    redControls.lin_hdr_msaa4_bilinear_0_75.edgeBlade.chromaExcessDeltaVsSsaa > 0.03 &&
    redControls.synthetic_blur_r3.fwhmRatio > 2.0 &&
    redControls.synthetic_ringing_0_7.brightOvershoot > 0.02;

  // Acceptance checks (all 18 kept round-1 checks + new round-2 thin-line, red-control, TBDR, WGSL, and fallback checks)
  const checks = {
    webgpu_backend: backend === "webgpu",
    zero_runtime_errors: consoleErrors.length === 0 && gpuErrors.length === 0 && deviceLostCount === 0,
    zero_gpu_alloc_on_scale_and_sweep:
      sweep.gpuAlloc.createTexture === 0 &&
      sweep.gpuAlloc.createBuffer === 0 &&
      sweep.gpuAlloc.createRenderPipeline === 0 &&
      sweep.gpuAlloc.createRenderPipelineAsync === 0 &&
      sweep.gpuAlloc.createShaderModule === 0 &&
      hotRun.gpuAlloc.createTexture === 0 &&
      hotRun.gpuAlloc.createBuffer === 0 &&
      hotRun.gpuAlloc.createRenderPipeline === 0 &&
      hotRun.gpuAlloc.createRenderPipelineAsync === 0 &&
      hotRun.gpuAlloc.createShaderModule === 0,
    flat_js_heap_hot_path: Math.abs(heapDeltaBytes) < 2 * 1024 * 1024,
    no_transition_hitch_over_33ms: sweep.maxRenderCpuMs <= 33.0,
    readonly_scale_telemetry: sweepInit.readOnlyScaleEnforced === true,
    colour_parity_undithered_within_1: parity.maxRampDiffUndith <= 1 && parity.maxPrimaryDiffUndith <= 1,
    colour_parity_dithered_within_2: parity.maxRampDiffDith <= 2 && parity.maxPrimaryDiffDith <= 2,
    pure_black_floor_exact_opaque: parity.blackLeakUndith === 0 && parity.blackLeakDith === 0 && parity.alphaNot255 === 0,
    live_grade_uniform_zero_recompile: parity.gradeLiveRecompiles === 0 && parity.gradeMeanAt025 < parity.gradeMeanAt1,
    nan_inf_neg_sanitized: impulseJimenez.infMax === 0 && impulseJimenez.nanMax === 0 && impulseJimenez.negMax === 0,
    hdr_psf_monotonic_and_bounded:
      impulseJimenez.monotonic1000 &&
      impulseJimenez.monotonic65504 &&
      impulseJimenez.frameMeanLuma < 0.05,
    thin_line_prod_1_0_continuous_and_sharp:
      p10.cases.geom_11_5.longestGapPx === 0 &&
      p10.cases.geom_11_5.maxPerFrameDropout === 0 &&
      p10.cases.geom_11_5.energyRatio >= 0.80 &&
      p10.cases.geom_11_5.energyRatio <= 1.10 &&
      p10.cases.geom_11_5.fwhmRatio <= 1.35 &&
      p10.cases.geom_11_5.coverageCV <= 0.02 &&
      p10.cases.geom_11_5.centroidRmsPx <= 0.10 &&
      checkEdgeClean(p10.edgeBlade, 0.12),
    thin_line_prod_0_875_and_0_75_continuous_and_clean:
      p0875.cases.geom_11_5.longestGapPx === 0 &&
      p0875.cases.geom_11_5.maxPerFrameDropout === 0 &&
      p0875.cases.geom_11_5.energyRatio >= 0.90 &&
      p0875.cases.geom_11_5.energyRatio <= 1.10 &&
      p0875.cases.geom_11_5.fwhmRatio <= 1.35 &&
      p0875.cases.geom_11_5.coverageCV <= 0.02 &&
      checkEdgeClean(p0875.edgeBlade, 0.12) &&
      p075.cases.geom_11_5.longestGapPx === 0 &&
      p075.cases.geom_11_5.maxPerFrameDropout === 0 &&
      p075.cases.geom_11_5.energyRatio >= 0.90 &&
      p075.cases.geom_11_5.energyRatio <= 1.10 &&
      p075.cases.geom_11_5.fwhmRatio <= 1.35 &&
      p075.cases.geom_11_5.coverageCV <= 0.02 &&
      checkEdgeClean(p075.edgeBlade, 0.13),
    thin_line_worst_angle_rgss_continuous:
      p10.cases.geom_45.longestGapPx === 0 &&
      p0875.cases.geom_45.longestGapPx === 0 &&
      p075.cases.geom_45.longestGapPx === 0 &&
      p10.cases.geom_26_6.longestGapPx === 0,
    thin_line_shader_line_smoothed_by_fxaa:
      p10.cases.shader_11_5.longestGapPx === 0 &&
      p10.cases.shader_11_5.centroidRmsPx <= prodThinLines.msaa4_no_fxaa_shader_11_5.centroidRmsPx * 0.80,
    red_controls_fail_and_ssaa_passes: redControlsFailAsExpected,
    tbdr_msaa4_memoryless_descriptors: allScalesTBDRValid,
    wgsl_single_agx_srgb_and_tap_counts: wgslValid,
    msaa_capability_probe_fallback_works:
      forcedFallback.capabilities.samples === 0 &&
      forcedFallback.capabilities.supported === false &&
      Boolean(forcedFallback.capabilities.fallbackReason) &&
      forcedFallback.newGpuErrors === 0 &&
      forcedFallback.sceneSampleCountAt10 === 1 &&
      forcedFallback.sceneSampleCountAt075 === 1 &&
      forcedFallback.luma10 > 0.001 &&
      forcedFallback.luma075 > 0.001,
    jimenez_bloom_beats_stock_shimmer: starsJimenez.lumaVariance < starsStock.lumaVariance,
    zero_cut_and_strobe_ghosting: cutProd.cutMaxDiff255 === 0 && cutProd.strobeMaxDiff255 === 0,
    zero_non_velocity_motion_smear: noVelProd.smearMaxDiff255 === 0,
    dither_reduces_dark_banding_without_black_leak:
      darkDither.blackLeaks === 0 && darkNoDither.blackLeaks === 0 && darkDither.bandingRms255 < darkNoDither.bandingRms255,
    closed_loop_scaler_step_recover_and_no_hunt:
      closedLoop.droppedScale < 1.0 &&
      closedLoop.recoveredScale === 1.0 &&
      closedLoop.noiseReversals === 0,
    sheet_generated: existsSync(OUT_SHEET),
  };

  const allPass = Object.values(checks).every(Boolean);
  const report = {
    generated_at: new Date().toISOString(),
    round: 2,
    pass: allPass,
    backend,
    machine_status: { before: statusBefore, after: statusAfter },
    webgpu_capabilities: webgpuCapabilities,
    driver_and_wgsl: {
      capabilities: driverWgsl.capabilities,
      frames_by_scale: driverWgsl.framesByScale,
      agx_module_labels: driverWgsl.agxModuleLabels,
      srgb_module_labels: driverWgsl.srgbModuleLabels,
      catrom_module: driverWgsl.catromModule,
      fxaa_canvas_module: driverWgsl.fxaaCanvasModule,
      fxaa_render_module: driverWgsl.fxaaRenderModule,
    },
    forced_msaa_fallback: forcedFallback,
    bloom_energy_retention: bloomRetention,
    console_errors: consoleErrors,
    console_warnings: consoleWarnings,
    gpu_errors: gpuErrors,
    device_lost_count: deviceLostCount,
    checks,
    parity,
    zero_alloc: {
      init: sweepInit,
      sweep,
      hot_run_120: hotRun,
      heap_before_bytes: heapBefore,
      heap_after_bytes: heapAfter,
      heap_delta_bytes: heapDeltaBytes,
    },
    impulse_and_bloom: {
      jimenez: impulseJimenez,
      stock_bloom_node: impulseStock,
    },
    ssaa_ground_truth: ssaaGroundTruth,
    red_controls: redControls,
    prod_thin_lines: prodThinLines,
    scale_floor_sweep: scaleFloorSweep,
    paired_timings_ab: pairedTimings,
    aa_comparison: aaResults,
    star_shimmer: { jimenez: starsJimenez, stock_bloom_node: starsStock },
    cut_and_strobe: { prod: cutProd, stock_traa: cutStockTraa, cut_flushed_traa: cutFlushedTraa },
    non_velocity_motion: { prod: noVelProd, traa: noVelTraa, taau: noVelTaau },
    dark_ramp: { no_dither: darkNoDither, dither: darkDither },
    per_pass_timings: perPassTimings,
    upscaler_comparison: upscalerResults,
    closed_loop_scaler: closedLoop,
    sheet_path: "three/tests/post_scene/sheet.png",
    rubric_path: "three/tests/post_scene/rubric.md",
  };

  mkdirSync(resolve(OUT_JSON, ".."), { recursive: true });
  writeFileSync(OUT_JSON, JSON.stringify(report, null, 2) + "\n");
  console.log(`\nWrote ${OUT_JSON}`);
  for (const [k, v] of Object.entries(checks)) {
    console.log(`  ${v ? "PASS" : "FAIL"}  ${k}`);
  }
  if (!allPass) process.exitCode = 1;
} finally {
  if (ws) ws.close();
  const exited = new Promise((r) => chrome.once("exit", r));
  chrome.kill();
  await exited;
  server.close();
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
