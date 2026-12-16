// Frames and draw counts of the SYNTH-BORG kit scene for tools/geometry_coverage.py, in the shared headless Chrome.
//
//   node three/scenes/synth_borg/tools/geometry_coverage_page.mjs --out DIR --plan PLAN.json [--poses a,b] [--query k=v]
//        [--dist three/scenes/synth_borg/dist] [--package three/scenes/synth_borg/project/city-package/artifacts/package]
//        [--aimed FILE]   FILE: [{ "name": "...", "pose": { lon, lat, height, yaw, pitch, lens } }], poses that are not stored
//
// PLAN.json: { "steps": [ { "name": "lit1", "spec": { ... geometry_coverage_probe.js shoot ... }, "shot": true } ] }.
// For each pose (an index into frame.js POSES, the /vj/cam value) it loads dist/index.html?still=1&t=2&seed=7&sway=0
// &c=cam:N, waits for __borg.complete, writes DIR/<pose>/snapshot.json (camera and meshes), runs each step of the
// plan (a screenshot DIR/<pose>/<name>.png when "shot") and DIR/<pose>/steps.json (draw counts of each step).
// Takes the GPU lock itself (tools/gpu_lock.py, owner borg-coverage). Serves the repo root, so the scene reads the
// package from its repo path. Needs `__borg.probe` (scene.js) and a build of the scene in dist/.
import { execFileSync, spawnSync } from "node:child_process";
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, resolve } from "node:path";

const ROOT = resolve(new URL("../../../..", import.meta.url).pathname);
if (!process.env.BOSSI3DJ_GPU_LOCK_HELD) {
  const r = spawnSync("python3", [join(ROOT, "tools/gpu_lock.py"), "run", "--owner", "borg-coverage", "--", process.execPath, ...process.argv.slice(1)],
    { stdio: "inherit" });
  process.exit(r.status ?? 1);
}

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const out = opt("--out"), planFile = opt("--plan");
if (!out || !planFile) { console.error("usage: geometry_coverage_page.mjs --out DIR --plan PLAN.json [--poses a,b] [--query k=v]"); process.exit(2); }
const { POSES: STORED } = await import(new URL("../frame.js", import.meta.url));
const NAMES = STORED.map((p) => p.name);
const stored = opt("--poses", NAMES.join(",")).split(",").filter((n) => n && n !== "-");
const aimed = opt("--aimed") ? JSON.parse(readFileSync(opt("--aimed"), "utf8")) : [];
const poses = [...stored.map((name) => ({ name })), ...aimed];
const seed = opt("--seed", "7"), t = opt("--t", "2"), extra = opt("--query", "");
const dist = opt("--dist", "three/scenes/synth_borg/dist");
const packageDir = opt("--package", "three/scenes/synth_borg/project/city-package/artifacts/package");
const plan = JSON.parse(readFileSync(planFile, "utf8"));
const W = 1920, H = 1080;
mkdirSync(out, { recursive: true });

const MIME = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json" };
const server = createServer((req, res) => {
  const p = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname));
  const f = join(ROOT, p);
  if (!f.startsWith(ROOT) || !existsSync(f) || !statSync(f).isFile()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "content-type": MIME[extname(f)] || "application/octet-stream", "cache-control": "no-store", "content-length": statSync(f).size });
  createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const origin = `http://127.0.0.1:${server.address().port}`;
const page = `${origin}/${dist}/index.html`;
const probeUrl = `${origin}/three/scenes/synth_borg/tools/geometry_coverage_probe.js`;

const chrome = JSON.parse(execFileSync("python3", [join(ROOT, "tools/chrome_shared.py"), "start"], { encoding: "utf8" }));
const tab = await (await fetch(`http://127.0.0.1:${chrome.port}/json/new?about:blank`, { method: "PUT" })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let nextId = 1;
const pending = new Map(), errors = [];
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(m.params.type))
    errors.push(m.params.args.map((a) => a.value ?? a.description).join(" "));
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
};
// Every CDP call ends within 180 s, so a page that stops answering ends this tool and frees the GPU lock.
const send = (method, params = {}) => new Promise((r, fail) => {
  const id = nextId++;
  const timer = setTimeout(() => { pending.delete(id); fail(new Error(`${method}: no answer in 180 s`)); }, 180000);
  pending.set(id, (m) => { clearTimeout(timer); r(m); });
  ws.send(JSON.stringify({ id, method, params }));
});
const evaluate = async (expr) => {
  const m = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (m.result?.exceptionDetails) throw new Error(m.result.exceptionDetails.exception?.description ?? m.result.exceptionDetails.text);
  return m.result?.result?.value;
};
await send("Runtime.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

const STATE = `JSON.stringify((() => { const b = window.__borg, k = window.__kit; return {
  kit: k && { ready: k.ready, frames: k.frames, error: k.error }, borg: b && { complete: b.complete, pose: b.pose, shown: b.shown, errors: b.errors, probe: !!b.probe } }; })())`;

let failed = 0;
for (const { name, pose } of poses) {
  const cam = pose ? 0 : NAMES.indexOf(name);
  errors.length = 0;
  await send("Page.navigate", { url: `${page}?still=1&t=${t}&seed=${seed}&sway=0&c=cam:${cam}&package=${encodeURIComponent(`${origin}/${packageDir}/`)}${extra ? "&" + extra : ""}` });
  let s = null;
  for (let i = 0; i < 1800; i++) {
    await new Promise((r) => setTimeout(r, 100));
    s = JSON.parse((await evaluate(STATE)) ?? "null");
    if (s?.kit?.error || (s?.kit?.ready && s?.borg?.complete && s.kit.frames > 2)) break;
  }
  const dir = join(out, name);
  mkdirSync(dir, { recursive: true });
  const ok = s?.kit?.ready && s?.borg?.complete && s?.borg?.probe && !s?.kit?.error;
  if (!ok) { failed++; writeFileSync(join(dir, "steps.json"), JSON.stringify({ pose: name, ok: false, state: s, errors: [...errors] })); console.log(JSON.stringify({ pose: name, ok: false, state: s })); continue; }
  await evaluate(`import(${JSON.stringify(probeUrl)}).then((m) => { window.__cov = m; return true; })`);
  if (pose) await evaluate(`window.__cov.setPose(${JSON.stringify(pose)})`);
  const snapshot = await evaluate("window.__cov.snapshot()");
  writeFileSync(join(dir, "snapshot.json"), JSON.stringify({ pose: name, cam, aimed: pose ?? null, seed, t, query: extra, state: s, snapshot }));
  const results = [];
  for (const step of plan.steps) {
    const r = await evaluate(`window.__cov.shoot(${JSON.stringify(step.spec ?? {})})`);
    if (step.shot) {
      const shot = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
      writeFileSync(join(dir, `${step.name}.png`), Buffer.from(shot.result.data, "base64"));
    }
    results.push({ name: step.name, ...r });
  }
  await evaluate("window.__cov.reset()");
  writeFileSync(join(dir, "steps.json"), JSON.stringify({ pose: name, ok: true, errors: [...errors], steps: results }));
  console.log(JSON.stringify({ pose: name, ok: true, steps: results.length, errors: errors.length }));
}
ws.close();
await fetch(`http://127.0.0.1:${chrome.port}/json/close/${tab.id}`);
server.close();
process.exit(failed ? 1 : 0);
