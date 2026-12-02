// Renders concept pages to PNG stills in headless Chrome (WebGPU), no npm deps.
//
// node three/scenes/swarm/tools/capture.mjs <page path under three/> <out dir> <state,...> [WxH]
// e.g. node three/scenes/swarm/tools/capture.mjs scenes/swarm/concepts/a/index.html /tmp/a calm,build,drop,stress
//
// Attaches to the kit's one shared headless Chrome (tools/chrome_shared.py) and opens
// and closes its own tab; it never starts a browser of its own.
// Serves three/ over http on 127.0.0.1 (random free port), opens <page>?state=<s>,
// waits for window.__vjReady === true (the page renders its frame on a seeded
// virtual clock, then sets it), saves <out>/<state>.png and <out>/<state>.json
// (window.__vjInfo, console errors, backend).
// Takes the machine's GPU lock (tools/gpu_lock.py) itself, so never wrap it in gpu_lock.py.
import { execFileSync, spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { join, extname, resolve, normalize } from "node:path";

if (!process.env.SWARM_CAPTURE_GPU_LOCKED) {
  const lock = resolve(new URL("../../../../tools/gpu_lock.py", import.meta.url).pathname);
  const r = spawnSync("python3", [lock, "run", "--owner", "scene-planet", "--", process.execPath, ...process.argv.slice(1)],
    { stdio: "inherit", env: { ...process.env, SWARM_CAPTURE_GPU_LOCKED: "1" } });
  process.exit(r.status ?? 1);
}

const [page, outDir, statesArg, sizeArg = "1920x1080"] = process.argv.slice(2);
if (!page || !outDir || !statesArg) {
  console.error("usage: capture.mjs <page under three/> <out dir> <state,...> [WxH]");
  process.exit(2);
}
const [W, H] = sizeArg.split("x").map(Number);
const root = resolve(new URL("../../..", import.meta.url).pathname);
const MIME = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
  ".png": "image/png", ".jpg": "image/jpeg", ".wasm": "application/wasm", ".bin": "application/octet-stream", ".glb": "model/gltf-binary", ".hdr": "application/octet-stream", ".ktx2": "image/ktx2" };

const server = createServer((req, res) => {
  const p = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname));
  const f = join(root, p);
  if (!f.startsWith(root) || !existsSync(f)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "content-type": MIME[extname(f)] || "application/octet-stream" });
  res.end(readFileSync(f));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const httpPort = server.address().port;

// The kit's shared headless Chrome (tools/chrome_shared.py, CDP 19222): start-or-attach, never a second browser.
const shared = JSON.parse(execFileSync("python3", [join(root, "../tools/chrome_shared.py"), "start"], { encoding: "utf8" }));
const devPort = shared.port;
const tab = await (await fetch(`http://127.0.0.1:${devPort}/json/new?about:blank`, { method: "PUT" })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let nextId = 1;
const pending = new Map();
const errors = [];
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(m.params.type))
    errors.push(m.params.args.map((a) => a.value ?? a.description).join(" "));
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
};
const send = (method, params = {}) => new Promise((r) => { const id = nextId++; pending.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expr) => (await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result?.result?.value;

await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
mkdirSync(outDir, { recursive: true });
let failed = 0;
for (const state of statesArg.split(",")) {
  errors.length = 0;
  await send("Page.navigate", { url: `http://127.0.0.1:${httpPort}/${page}?state=${state}&w=${W}&h=${H}` });
  let ready = false;
  for (let i = 0; i < 600 && !ready; i++) { await new Promise((r) => setTimeout(r, 100)); ready = await evaluate("window.__vjReady === true"); }
  const info = await evaluate("JSON.stringify(window.__vjInfo || null)");
  const shot = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
  writeFileSync(join(outDir, `${state}.png`), Buffer.from(shot.result.data, "base64"));
  writeFileSync(join(outDir, `${state}.json`), JSON.stringify({ state, ready, info: info ? JSON.parse(info) : null, errors: [...errors] }, null, 1));
  console.log(JSON.stringify({ state, ready, errors: errors.length }));
  if (!ready || errors.length) failed++;
}
ws.close();
await fetch(`http://127.0.0.1:${devPort}/json/close/${tab.id}`);
server.close();
process.exit(failed ? 1 : 0);
