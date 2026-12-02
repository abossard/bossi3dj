// Automated headless WebGPU capture for Gravity Lattice control sweeps and headroom telemetry.
// Uses shared headless Chrome (tools/chrome_shared.py, CDP 127.0.0.1:19222).
// Captures:
//   - 20 mid-fader sweep stills (glow, beat, bass, hue x [0.0, 0.25, 0.5, 0.75, 1.0]) on cam 0
//   - 6 post-tonemap OKLCH stills (hue 0/0.5/1 at glow=0 and glow=1) on cam 0
//   - 6 peak/headroom stress stills (strobe peak, stacked high drive hue=0/1 +/- strobe, cam 3 stacked hue=0/1)
//
// Usage:
//   python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture_controls.mjs
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sceneDir = resolve(here, "..");
const repoRoot = resolve(sceneDir, "../../..");
const outDir = resolve(sceneDir, "out/controls");

const W = 1920;
const H = 1080;
const SCENE_URL_BASE = "/three/scenes/gravity_lattice/dist/index.html";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".png": "image/png",
  ".wasm": "application/wasm",
  ".gz": "application/octet-stream",
};

const SWEEP_ROWS = ["glow", "beat", "bass", "hue"];
const SWEEP_VALS = [0.0, 0.25, 0.5, 0.75, 1.0];

function buildShots() {
  const shots = [];
  for (const row of SWEEP_ROWS) {
    for (const v of SWEEP_VALS) {
      const tag = String(Math.round(v * 100)).padStart(3, "0");
      shots.push({
        id: `sweep_${row}_${tag}`,
        group: `sweep_${row}`,
        row,
        val: v,
        t: 1.2,
        c: `cam:0,${row}:${v}`,
      });
    }
  }
  for (const g of [0.0, 1.0]) {
    for (const h of [0.0, 0.5, 1.0]) {
      const hTag = String(Math.round(h * 100)).padStart(3, "0");
      shots.push({
        id: `oklch_g${g}_h${hTag}`,
        group: `oklch_g${g}`,
        glow: g,
        hue: h,
        t: 1.2,
        c: `cam:0,glow:${g},hue:${h}`,
      });
    }
  }
  // Peak / headroom stress frames (including strobe exact flash peak and Cam 3 stacked high drive).
  shots.push(
    { id: "stress_beat_peak", group: "stress", t: 1.2, c: "cam:0,beat:1" },
    { id: "stress_strobe_peak", group: "stress", t: 0.0167, c: "cam:0,strobe:1" },
    { id: "stress_stacked_h0", group: "stress", t: 1.2, c: "cam:0,glow:1,beat:1,bass:1,hue:0" },
    { id: "stress_stacked_h1", group: "stress", t: 1.2, c: "cam:0,glow:1,beat:1,bass:1,hue:1" },
    { id: "stress_stacked_strobe", group: "stress", t: 0.8667, c: "cam:0,glow:1,beat:1,bass:1,hue:0,strobe:1" },
    { id: "stress_cam3_stacked_h0", group: "stress_cam3", t: 1.2, c: "cam:3,glow:1,beat:1,bass:1,hue:0" },
    { id: "stress_cam3_stacked_h1", group: "stress_cam3", t: 1.2, c: "cam:3,glow:1,beat:1,bass:1,hue:1" },
    { id: "stress_cam3_stacked_strobe", group: "stress_cam3", t: 0.8667, c: "cam:3,glow:1,beat:1,bass:1,hue:0,strobe:1" }
  );
  return shots;
}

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

async function main() {
  if (!existsSync(join(sceneDir, "dist/index.html"))) {
    throw new Error("dist/ missing; build scene first");
  }
  mkdirSync(outDir, { recursive: true });
  const server = await startStaticServer();
  const origin = `http://127.0.0.1:${server.address().port}`;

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
  const errors = [];

  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
    }
    if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
      errors.push(m.params.args.map((a) => a.value ?? a.description ?? "").join(" "));
    }
    if (m.method === "Runtime.exceptionThrown") {
      errors.push(m.params.exceptionDetails?.text || "exception");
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
    if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.text);
    return r.result?.result?.value;
  };

  const shots = buildShots();
  const records = [];

  try {
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

    for (const s of shots) {
      try {
        await evaluate("window.__gravityLattice?.quiesce ? window.__gravityLattice.quiesce() : true");
        await new Promise((r) => setTimeout(r, 30));
      } catch {}

      const url = `${origin}${SCENE_URL_BASE}?still=1&t=${s.t}&seed=1&c=${encodeURIComponent(s.c)}`;
      await send("Page.navigate", { url });
      let status = null;
      for (let i = 0; i < 400; i++) {
        await new Promise((r) => setTimeout(r, 40));
        const raw = await evaluate(
          "window.__kit ? JSON.stringify({ ready: window.__kit.ready, frames: window.__kit.frames, backend: window.__kit.backend, error: window.__kit.error }) : null"
        );
        if (raw) {
          status = JSON.parse(raw);
          if (status.error) {
            errors.push(`${s.id}: ${status.error}`);
            break;
          }
          if (status.ready && status.frames >= 2) break;
        }
      }
      if (!status || !status.ready) throw new Error(`timeout on ${s.id}`);

      const stRaw = await evaluate(`window.__gravityLattice ? JSON.stringify({
        datumGlow: window.__gravityLattice.getState().datumGlow,
        datumCoreGain: window.__gravityLattice.getState().datumCoreGain,
        datumStrandThick: window.__gravityLattice.getState().datumStrandThick,
        beatPulse: window.__gravityLattice.getState().beatPulse,
        bassDrive: window.__gravityLattice.getState().bassDrive,
        strobeFlash: window.__gravityLattice.getState().strobeFlash,
        strobePeakActive: window.__gravityLattice.getState().strobePeakActive,
        huePhase: window.__gravityLattice.getState().huePhase,
      }) : null`);
      const st = stRaw ? JSON.parse(stRaw) : null;

      const shot = await send("Page.captureScreenshot", {
        format: "png",
        clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
      });
      writeFileSync(join(outDir, `${s.id}.png`), Buffer.from(shot.result.data, "base64"));
      records.push({ ...s, state: st });
      console.log(`captured ${s.id.padEnd(28)} c=${s.c}`);
    }

    writeFileSync(join(outDir, "controls_meta.json"), JSON.stringify({ capturedAt: new Date().toISOString(), errors, records }, null, 2) + "\n");
    if (errors.length) {
      console.error("CAPTURE ERRORS:", errors);
      process.exitCode = 1;
    }
    try {
      await evaluate("window.__gravityLattice?.quiesce ? window.__gravityLattice.quiesce() : true");
    } catch {}
  } finally {
    try { ws.close(); } catch {}
    try { await fetch(`http://127.0.0.1:${devPort}/json/close/${tab.id}`); } catch {}
    server.close();
  }
}

main().catch((err) => {
  console.error("capture_controls fatal:", err);
  process.exit(1);
});
