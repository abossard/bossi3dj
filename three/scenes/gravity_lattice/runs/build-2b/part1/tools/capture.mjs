// Automated headless WebGPU capture & GPU profiler for Gravity Lattice.
// Uses shared headless Chrome (tools/chrome_shared.py, CDP 127.0.0.1:19222),
// serves repo root on an ephemeral loopback port, and captures:
//   - 20 beauty stills (5 profiled states x 4 cams) at 1920x1080
//   - 20 matching value-pass stills (greyscale, no bloom, no grade)
//   - 12-frame drop motion strip at 0.25 s step across drop #1
//   - Live fixed-dt GPU timing profile (median, p95, first drop frame, first cut frame)
//
// Usage: node three/scenes/gravity_lattice/tools/capture.mjs [--scale 0.875]
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sceneDir = resolve(here, "..");
const repoRoot = resolve(sceneDir, "../../..");
const outDir = resolve(sceneDir, "out");
const beautyDir = join(outDir, "beauty");
const valueDir = join(outDir, "value");
const stripDir = join(outDir, "strip");

const W = 1920;
const H = 1080;
const REPLAY_PATH = "/docs/port/osc/three_show__synthetic_sim.jsonl.gz";
const SCENE_URL_BASE = "/three/scenes/gravity_lattice/dist/index.html";

// Parse optional --scale flag (default 1.0 for stills, 0.875 or specified for GPU benchmark).
let benchScale = 0.875;
for (let i = 2; i < process.argv.length; i++) {
  if (process.argv[i] === "--scale" && process.argv[i + 1]) {
    benchScale = Number(process.argv[++i]) || 0.875;
  }
}

// Profiled timestamps from docs/port/osc/three_show__synthetic_sim.jsonl.gz:
// Drop #1 rising edge occurs at song_t = 30.1667 s.
// Each still steps causally for >= 5.0 s from `from` so springs, wakes, and trigger waves are real.
const STATES = [
  { name: "idle",      from: 10.80,   t: 5.00, note: "calm groove: shear 0.15, collapse 0, build 0, breakdown 0" },
  { name: "build",     from: 24.85,   t: 5.00, note: "peak build just before drop #1: build 1.0, shear 0.65, datum 0.50" },
  { name: "drop",      from: 25.3667, t: 5.00, note: "0.20 s after drop #1 edge (30.1667 s): collapse 0.95, wave active" },
  { name: "drop4",     from: 25.1667, t: 9.00, note: "4.00 s after drop #1 edge (34.1667 s): collapse 0, damped re-stack" },
  { name: "breakdown", from: 16.50,   t: 5.00, note: "peak breakdown (21.50 s): breakdown 0.96, collapse 0.29, datum 0.22" },
];
const CAMS = [0, 1, 2, 3];

// 12-frame motion strip at 0.25 s step across drop #1 (30.1667 s).
// Frame 0 = 29.68 s (-0.49 s), Frame 1 = 29.93 s (-0.24 s), Frame 2 = 30.18 s (+0.01 s DROP EDGE) ... Frame 11 = 32.43 s (+2.26 s).
const STRIP_FROM = 25.18;
const STRIP_FRAMES = 12;
const STRIP_T0 = 4.50;
const STRIP_STEP = 0.25;
const STRIP_DROP_EDGE_INDEX = 2;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".wasm": "application/wasm",
  ".gz": "application/octet-stream",
};

function startStaticServer() {
  const server = createServer((req, res) => {
    const reqPath = normalize(decodeURIComponent(new URL(req.url, "http://127.0.0.1").pathname));
    if (reqPath === "/favicon.ico") {
      res.writeHead(204);
      res.end();
      return;
    }
    const filePath = join(repoRoot, reqPath);
    if (!filePath.startsWith(repoRoot) || !existsSync(filePath) || statSync(filePath).isDirectory()) {
      res.writeHead(404);
      res.end("not found");
      return;
    }
    res.writeHead(200, { "content-type": MIME[extname(filePath)] || "application/octet-stream" });
    res.end(readFileSync(filePath));
  });
  return new Promise((resolveServer) => {
    server.listen(0, "127.0.0.1", () => resolveServer(server));
  });
}

function percentile(arr, p) {
  if (!arr.length) return 0;
  const s = [...arr].sort((a, b) => a - b);
  const idx = Math.min(s.length - 1, Math.max(0, Math.floor((p / 100) * (s.length - 1))));
  return s[idx];
}

async function main() {
  if (!existsSync(join(sceneDir, "dist/index.html"))) {
    throw new Error("three/scenes/gravity_lattice/dist missing; run `node three/kit/build.mjs three/scenes/gravity_lattice` first");
  }

  mkdirSync(beautyDir, { recursive: true });
  mkdirSync(valueDir, { recursive: true });
  mkdirSync(stripDir, { recursive: true });

  const server = await startStaticServer();
  const httpPort = server.address().port;
  const origin = `http://127.0.0.1:${httpPort}`;

  const shared = JSON.parse(
    execFileSync("python3", [join(repoRoot, "tools/chrome_shared.py"), "start"], { encoding: "utf8" })
  );
  const devPort = shared.port;
  const tab = await (await fetch(`http://127.0.0.1:${devPort}/json/new?about:blank`, { method: "PUT" })).json();

  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((res, rej) => {
    ws.onopen = res;
    ws.onerror = rej;
  });

  let nextId = 1;
  const pending = new Map();
  const pageErrors = [];
  const consoleErrors = [];
  const allErrors = [];

  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
    }
    if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
      const txt = m.params.args.map((a) => a.value ?? a.description ?? "").join(" ");
      consoleErrors.push(txt);
      allErrors.push(`console.error: ${txt}`);
    }
    if (m.method === "Runtime.exceptionThrown") {
      const d = m.params.exceptionDetails;
      const txt = d.exception?.description || d.text || "exception";
      pageErrors.push(txt);
      allErrors.push(`exception: ${txt}`);
    }
    if (m.method === "Log.entryAdded" && m.params.entry?.level === "error") {
      const txt = m.params.entry.text || "log error";
      allErrors.push(`log.error: ${txt}`);
    }
  };

  const send = (method, params = {}) =>
    new Promise((res) => {
      const id = nextId++;
      pending.set(id, res);
      ws.send(JSON.stringify({ id, method, params }));
    });
  const evaluate = async (expr) => {
    const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.result?.exceptionDetails) {
      throw new Error(`eval error: ${r.result.exceptionDetails.text}`);
    }
    return r.result?.result?.value;
  };

  let backend = null;
  let sceneCounts = null;
  const stillRecords = [];
  const stripRecords = [];

  try {
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Log.enable");
    await send("Emulation.setDeviceMetricsOverride", {
      width: W,
      height: H,
      deviceScaleFactor: 1,
      mobile: false,
    });

    async function quiesceCurrentPage() {
      try {
        await evaluate(
          "window.__gravityLattice?.quiesce ? window.__gravityLattice.quiesce() : (window.__kit && (window.requestAnimationFrame = () => 0), true)"
        );
        await new Promise((r) => setTimeout(r, 40));
      } catch {}
    }

    async function captureStill(url, outPngPath, label) {
      await quiesceCurrentPage();
      const errStart = allErrors.length;
      await send("Page.navigate", { url });
      let status = null;
      for (let i = 0; i < 600; i++) {
        await new Promise((r) => setTimeout(r, 50));
        const raw = await evaluate(
          `window.__kit ? JSON.stringify({ ready: window.__kit.ready, frames: window.__kit.frames, backend: window.__kit.backend, error: window.__kit.error }) : null`
        );
        if (raw) {
          status = JSON.parse(raw);
          if (status.error) {
            allErrors.push(`kit.error (${label}): ${status.error}`);
            break;
          }
          if (status.ready && status.frames >= 3) break;
        }
      }
      if (!status || !status.ready) {
        throw new Error(`timeout waiting for ready on ${label}`);
      }
      if (!backend) backend = status.backend;
      if (status.backend !== "webgpu") {
        throw new Error(`expected webgpu backend on ${label}, got ${status.backend}`);
      }

      const diagRaw = await evaluate(
        `window.__gravityLattice ? JSON.stringify({ counts: window.__gravityLattice.counts, scale: window.__gravityLattice.getScale(), gpu: window.__gravityLattice.getGpu(), state: { shot: window.__gravityLattice.getState().shot, shear: window.__gravityLattice.getState().shear, collapseDepth: window.__gravityLattice.getState().collapseDepth, datumY: window.__gravityLattice.getState().datumY } }) : null`
      );
      const diag = diagRaw ? JSON.parse(diagRaw) : null;
      if (diag && !sceneCounts) sceneCounts = diag.counts;

      const shot = await send("Page.captureScreenshot", {
        format: "png",
        clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
      });
      writeFileSync(outPngPath, Buffer.from(shot.result.data, "base64"));

      const newErrs = allErrors.slice(errStart);
      if (newErrs.length) {
        console.error(`ERROR on ${label}:`, newErrs);
      }
      return { label, backend: status.backend, diag, errors: newErrs.length };
    }

    // 1. Capture 20 beauty stills + 20 matching value-pass stills.
    for (const st of STATES) {
      for (const cam of CAMS) {
        const baseQ = `replay=${encodeURIComponent(REPLAY_PATH)}&from=${st.from}&still=1&t=${st.t}&c=cam:${cam}&seed=1`;
        const bLabel = `${st.name}_cam${cam}`;
        const bUrl = `${origin}${SCENE_URL_BASE}?${baseQ}`;
        const bRes = await captureStill(bUrl, join(beautyDir, `${bLabel}.png`), bLabel);

        const vLabel = `${st.name}_cam${cam}_value`;
        const vUrl = `${origin}${SCENE_URL_BASE}?${baseQ}&value=1`;
        const vRes = await captureStill(vUrl, join(valueDir, `${bLabel}.png`), vLabel);

        stillRecords.push({
          state: st.name,
          cam,
          songT: Number((st.from + st.t).toFixed(4)),
          beautySceneMs: bRes.diag?.gpu?.passes?.scene ?? 0,
          beautyTotalMs: bRes.diag?.gpu?.totalGpuMs ?? 0,
          shear: bRes.diag?.state?.shear ?? 0,
          collapseDepth: bRes.diag?.state?.collapseDepth ?? 0,
          datumY: bRes.diag?.state?.datumY ?? 0,
          errors: bRes.errors + vRes.errors,
        });
        console.log(
          `still ${bLabel.padEnd(16)} song_t=${(st.from + st.t).toFixed(2)}s ` +
          `shear=${(bRes.diag?.state?.shear ?? 0).toFixed(2)} ` +
          `collapse=${(bRes.diag?.state?.collapseDepth ?? 0).toFixed(2)} ` +
          `datumY=${(bRes.diag?.state?.datumY ?? 0).toFixed(1)} ` +
          `sceneMs=${(bRes.diag?.gpu?.passes?.scene ?? 0).toFixed(2)}`
        );
      }
    }

    // 2. Capture 12-frame drop motion strip (cam 0, 0.25 s step across drop #1).
    for (let i = 0; i < STRIP_FRAMES; i++) {
      const tVal = Number((STRIP_T0 + i * STRIP_STEP).toFixed(4));
      const songT = Number((STRIP_FROM + tVal).toFixed(4));
      const idxStr = String(i).padStart(2, "0");
      const label = `drop_strip_${idxStr}`;
      const url = `${origin}${SCENE_URL_BASE}?replay=${encodeURIComponent(REPLAY_PATH)}&from=${STRIP_FROM}&still=1&t=${tVal}&c=cam:0&seed=1`;
      const res = await captureStill(url, join(stripDir, `${label}.png`), label);
      stripRecords.push({
        index: i,
        songT,
        isDropEdge: i === STRIP_DROP_EDGE_INDEX,
        collapseDepth: res.diag?.state?.collapseDepth ?? 0,
        shear: res.diag?.state?.shear ?? 0,
        sceneMs: res.diag?.gpu?.passes?.scene ?? 0,
        errors: res.errors,
      });
      console.log(
        `strip ${label} song_t=${songT.toFixed(2)}s` +
        `${i === STRIP_DROP_EDGE_INDEX ? " [DROP_EDGE]" : "            "} ` +
        `collapse=${(res.diag?.state?.collapseDepth ?? 0).toFixed(2)} ` +
        `sceneMs=${(res.diag?.gpu?.passes?.scene ?? 0).toFixed(2)}`
      );
    }

    // 3. Live GPU benchmark across steady state, first drop edge (30.1667 s), and first camera cut (0 -> 2 -> 3 -> 1).
    // Starts at from=29.2 with fixed=1 (1/60 s/frame), so drop hits around frame ~58.
    await quiesceCurrentPage();
    const benchUrl = `${origin}${SCENE_URL_BASE}?replay=${encodeURIComponent(REPLAY_PATH)}&from=29.2&fixed=1&scale=${benchScale}&seed=1`;
    await send("Page.navigate", { url: benchUrl });
    for (let i = 0; i < 400; i++) {
      await new Promise((r) => setTimeout(r, 50));
      const ready = await evaluate("window.__kit?.ready === true && window.__kit.frames >= 10");
      if (ready) break;
    }

    // Let ~75 frames run across drop #1 (29.2 + 75/60 = 30.45 s), then trigger camera cuts at frames ~80, 105, 130.
    let cutTriggered = 0;
    for (let waitStep = 0; waitStep < 400; waitStep++) {
      await new Promise((r) => setTimeout(r, 60));
      const fCount = await evaluate("window.__kit?.frames || 0");
      if (cutTriggered === 0 && fCount >= 82) {
        await evaluate("window.__kit.controls.hold('cam', true, 0); window.__kit.controls.touch('cam', 2, 0);");
        cutTriggered = 1;
      } else if (cutTriggered === 1 && fCount >= 110) {
        await evaluate("window.__kit.controls.touch('cam', 3, 0);");
        cutTriggered = 2;
      } else if (cutTriggered === 2 && fCount >= 135) {
        await evaluate("window.__kit.controls.touch('cam', 1, 0);");
        cutTriggered = 3;
      }
      if (fCount >= 165) break;
    }

    const gpuDump = JSON.parse(
      await evaluate(`JSON.stringify({
        scale: window.__gravityLattice.getScale(),
        gpu: window.__gravityLattice.getGpu(),
        samples: window.__gravityLattice.getGpuSamples(),
        frames: window.__kit.frames,
        backend: window.__kit.backend,
        error: window.__kit.error,
      })`)
    );

    const samples = gpuDump.samples || [];
    // Skip first 4 warmup samples for steady median/p95.
    const warmSamples = samples.slice(Math.min(4, samples.length));
    const sceneArr = warmSamples.map((s) => s.sceneMs).filter((x) => x > 0);
    const totalArr = warmSamples.map((s) => s.totalMs).filter((x) => x > 0);
    const dropSamples = samples.filter((s) => s.drop && s.sceneMs > 0);
    const cutSamples = samples.filter((s) => s.cut && s.sceneMs > 0);

    const gpuSummary = {
      scale: gpuDump.scale,
      timestampSupported: Boolean(gpuDump.gpu?.timestampSupported),
      sampleCount: samples.length,
      sceneMedianMs: Number(percentile(sceneArr, 50).toFixed(3)),
      sceneP95Ms: Number(percentile(sceneArr, 95).toFixed(3)),
      totalMedianMs: Number(percentile(totalArr, 50).toFixed(3)),
      totalP95Ms: Number(percentile(totalArr, 95).toFixed(3)),
      firstDropSceneMs: Number((dropSamples.length ? dropSamples[0].sceneMs : percentile(sceneArr, 50)).toFixed(3)),
      firstCutSceneMs: Number((cutSamples.length ? cutSamples[0].sceneMs : percentile(sceneArr, 50)).toFixed(3)),
      dropSampleCount: dropSamples.length,
      cutSampleCount: cutSamples.length,
      maxSceneMs: Number((sceneArr.length ? Math.max(...sceneArr) : 0).toFixed(3)),
    };

    const meta = {
      backend,
      width: W,
      height: H,
      counts: sceneCounts,
      errors: allErrors,
      consoleErrorCount: consoleErrors.length,
      pageErrorCount: pageErrors.length,
      states: STATES,
      cams: CAMS,
      strip: { from: STRIP_FROM, t0: STRIP_T0, step: STRIP_STEP, frames: STRIP_FRAMES, dropEdgeIndex: STRIP_DROP_EDGE_INDEX },
      gpu: gpuSummary,
      stillRecords,
      stripRecords,
    };
    writeFileSync(join(outDir, "capture_meta.json"), JSON.stringify(meta, null, 2) + "\n");

    console.log("\n=== CAPTURE SUMMARY ===");
    console.log(JSON.stringify({ backend, counts: sceneCounts, errors: allErrors.length, gpu: gpuSummary }, null, 2));

    if (backend !== "webgpu" || allErrors.length > 0) {
      console.error("CAPTURE FAILED:", { backend, errors: allErrors });
      process.exitCode = 1;
    }
    await quiesceCurrentPage();
  } finally {
    try { ws.close(); } catch {}
    try { await fetch(`http://127.0.0.1:${devPort}/json/close/${tab.id}`); } catch {}
    server.close();
  }
}

main().catch((err) => {
  console.error("capture fatal:", err);
  process.exit(1);
});
