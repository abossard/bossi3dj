// Diagnostic Step 2 single-variable cam 3 ablation capture harness (scratch, under runs/fix-cam3/).
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sceneDir = resolve(here, "../..");
const repoRoot = resolve(sceneDir, "../../..");
const outDir = join(here, "ablations");

const W = 1920;
const H = 1080;
const REPLAY_PATH = "/docs/port/osc/three_show__synthetic_sim.jsonl.gz";
const SCENE_URL_BASE = "/three/scenes/gravity_lattice/dist/index.html";

const STATES = {
  idle:      { from: 10.80,   t: 5.00 },
  build:     { from: 24.85,   t: 5.00 },
  drop:      { from: 25.1667, t: 6.20 },
  drop4:     { from: 25.1667, t: 9.00 },
  breakdown: { from: 16.50,   t: 5.00 },
};

const CASES = [
  // idle_cam3 ablations
  ["idle", "solo_role0",        "soloRole=0"],
  ["idle", "solo_role05",       "soloRole=0.5"],
  ["idle", "solo_role1",        "soloRole=1"],
  ["idle", "nodepth",           "noDepth=1"],
  ["idle", "nobloom",           "noBloom=1"],
  ["idle", "far2000",           "far=2000"],
  ["idle", "no_datum_mesh",     "noDatumMesh=1"],
  ["idle", "datum_only_bloom",  "noSlabs=1"],
  ["idle", "datum_only_nobloom","noSlabs=1&noBloom=1"],
  ["idle", "datum_only_gain32", "noSlabs=1&noBloom=1&datumGain=32"],
  ["idle", "viz_fwidth",        "noSlabs=1&noBloom=1&soloRole=1&vizFwidth=1"],
  // build_cam3 ablations
  ["build", "solo_role0",        "soloRole=0"],
  ["build", "solo_role1",        "soloRole=1"],
  ["build", "nodepth",           "noDepth=1"],
  ["build", "nobloom",           "noBloom=1"],
  ["build", "no_datum_mesh",     "noDatumMesh=1"],
  ["build", "datum_only_nobloom","noSlabs=1&noBloom=1"],
  // breakdown_cam3 ablations
  ["breakdown", "solo_role0",        "soloRole=0"],
  ["breakdown", "solo_role1",        "soloRole=1"],
  ["breakdown", "nodepth",           "noDepth=1"],
  ["breakdown", "nobloom",           "noBloom=1"],
  ["breakdown", "no_datum_mesh",     "noDatumMesh=1"],
  ["breakdown", "datum_only_gain32", "noSlabs=1&noBloom=1&datumGain=32"],
  // drop_cam3 & drop4_cam3 ablations
  ["drop",  "solo_role0",        "soloRole=0"],
  ["drop",  "solo_role1",        "soloRole=1"],
  ["drop",  "nodepth",           "noDepth=1"],
  ["drop",  "nodebris",          "noDebris=1&noClusters=1"],
  ["drop4", "nodebris",          "noDebris=1&noClusters=1"],
];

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

function startStaticServer() {
  const server = createServer((req, res) => {
    const reqPath = normalize(decodeURIComponent(new URL(req.url, "http://127.0.0.1").pathname));
    if (reqPath === "/favicon.ico") { res.writeHead(204); res.end(); return; }
    const filePath = join(repoRoot, reqPath);
    if (!filePath.startsWith(repoRoot) || !existsSync(filePath) || statSync(filePath).isDirectory()) {
      res.writeHead(404); res.end("not found"); return;
    }
    res.writeHead(200, { "content-type": MIME[extname(filePath)] || "application/octet-stream" });
    res.end(readFileSync(filePath));
  });
  return new Promise((r) => server.listen(0, "127.0.0.1", () => r(server)));
}

async function main() {
  mkdirSync(outDir, { recursive: true });
  const server = await startStaticServer();
  const origin = `http://127.0.0.1:${server.address().port}`;
  const shared = JSON.parse(
    execFileSync("python3", [join(repoRoot, "tools/chrome_shared.py"), "start"], { encoding: "utf8" })
  );
  const devPort = shared.port;
  const tab = await (await fetch(`http://127.0.0.1:${devPort}/json/new?about:blank`, { method: "PUT" })).json();
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let nextId = 1;
  const pending = new Map();
  const errors = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
      errors.push(m.params.args.map((a) => a.value ?? a.description ?? "").join(" "));
    }
    if (m.method === "Runtime.exceptionThrown") {
      errors.push(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text || "exc");
    }
  };
  const send = (method, params = {}) => new Promise((res) => {
    const id = nextId++;
    pending.set(id, res);
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expr) => {
    const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.text);
    return r.result?.result?.value;
  };

  try {
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

    for (const [stateName, tag, extraQ] of CASES) {
      try {
        await evaluate("window.__gravityLattice?.quiesce ? window.__gravityLattice.quiesce() : true");
        await new Promise((r) => setTimeout(r, 30));
      } catch {}
      const st = STATES[stateName];
      const url = `${origin}${SCENE_URL_BASE}?replay=${encodeURIComponent(REPLAY_PATH)}&from=${st.from}&still=1&t=${st.t}&c=cam:3&seed=1&${extraQ}`;
      await send("Page.navigate", { url });
      let status = null;
      for (let i = 0; i < 400; i++) {
        await new Promise((r) => setTimeout(r, 40));
        const raw = await evaluate("window.__kit ? JSON.stringify({ ready: window.__kit.ready, frames: window.__kit.frames, backend: window.__kit.backend, error: window.__kit.error }) : null");
        if (raw) {
          status = JSON.parse(raw);
          if (status.error) { errors.push(`${stateName}_${tag}: ${status.error}`); break; }
          if (status.ready && status.frames >= 3) break;
        }
      }
      if (!status?.ready) throw new Error(`timeout on ${stateName}_${tag}`);
      const shot = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
      const outPath = join(outDir, `${stateName}_cam3__${tag}.png`);
      writeFileSync(outPath, Buffer.from(shot.result.data, "base64"));
      console.log(`captured ${stateName}_cam3__${tag}.png (${status.backend})`);
    }
    try { await evaluate("window.__gravityLattice?.quiesce ? window.__gravityLattice.quiesce() : true"); } catch {}
    if (errors.length) {
      console.error("ABLATION ERRORS:", errors);
      process.exitCode = 1;
    }
  } finally {
    try { ws.close(); } catch {}
    try { await fetch(`http://127.0.0.1:${devPort}/json/close/${tab.id}`); } catch {}
    server.close();
  }
}

main().catch((err) => { console.error(err); process.exit(1); });
