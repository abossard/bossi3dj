// Frames of the SYNTH-BORG kit scene at chosen camera poses, in the shared headless Chrome (item planet-scale).
//
//   node three/scenes/synth_borg/tools/planet_scale_page.mjs --shots FILE --out DIR [--query k=v&...]
//
// FILE: { "shots": [ { "name": "wall", "pose": { lon, lat, height, yaw, pitch, lens }, "frames": [ { "nearScale": 1 }, ... ] } ] }.
// Each shot sets the pose of /vj/cam 0 (the module `dist/scene/frame.js` is the one the scene imports, so its POSES entry
// is the camera), waits until the stream is complete, then for each entry of `frames` sets its test inputs, waits 3 kit
// frames and saves DIR/<name>/<index>.png. The test inputs of a frame, all optional, hold until the next frame sets them:
//   nearScale  the render uses near x nearScale (the depth values are quantised in another way; no geometry is that near)
//   jitter     the camera moves by this many metres along x in every render (a planted fault: noise in the position)
//   dlon, dlat, dheight, dyaw, dpitch  offsets of the pose, degrees and metres
// DIR/<name>/shot.json holds for each frame the kit frame counter, the near and far plane, the eye, the exposure and
// `reversedDepth`, the 4x MSAA probe of post.js (`msaa`) and the depth textures created (`depthTextures`); DIR/errors.json the console errors.
// Takes the GPU lock itself (owner borg-scale); never wrap it.
import { execFileSync, spawnSync } from "node:child_process";
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, resolve } from "node:path";

const ROOT = resolve(new URL("../../../..", import.meta.url).pathname);
if (!process.env.BOSSI3DJ_GPU_LOCK_HELD) {
  const r = spawnSync("python3", [join(ROOT, "tools/gpu_lock.py"), "run", "--owner", "borg-scale", "--", process.execPath, ...process.argv.slice(1)],
    { stdio: "inherit" });
  process.exit(r.status ?? 1);
}

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const out = opt("--out"), shotsFile = opt("--shots"), extra = opt("--query", "");
if (!out || !shotsFile) { console.error("usage: planet_scale_page.mjs --shots FILE --out DIR [--query q]"); process.exit(2); }
const { shots } = JSON.parse(readFileSync(shotsFile, "utf8"));
const W = 1920, H = 1080, SETTLE_FRAMES = 3, COMPLETE_TIMEOUT_MS = 180000;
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
const page = `http://127.0.0.1:${server.address().port}/three/scenes/synth_borg/dist/index.html`;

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
const evaluate = async (expr) => (await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result?.result?.value;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
await send("Runtime.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

// The depth textures the page creates, by format and sample count: the evidence for float or fixed-point depth targets.
await send("Page.enable");
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
  const seen = window.__depthTextures = {};
  const create = GPUDevice.prototype.createTexture;
  GPUDevice.prototype.createTexture = function (desc) {
    if (/depth/.test(desc.format)) { const k = desc.format + " x" + (desc.sampleCount ?? 1); seen[k] = (seen[k] ?? 0) + 1; }
    return create.call(this, desc);
  };
})()` });

const STATE = `JSON.stringify((() => { const b = window.__borg, k = window.__kit; return {
  frames: k?.frames ?? 0, ready: k?.ready ?? false, error: k?.error ?? null, reversedDepth: k?.reversedDepth ?? null,
  exposure: k?.post?.exposure ?? null, msaa: k?.post?.gpu?.msaa ?? null, depthTextures: window.__depthTextures ?? null, complete: b?.complete ?? false, depth: b?.depth ? { near: b.depth.near, far: b.depth.far } : null,
  eye: b?.eye ? Array.from(b.eye) : null, errors: b?.errors ?? null }; })())`;
const state = async () => JSON.parse((await evaluate(STATE)) ?? "null") ?? {};

// Wait for `n` more kit frames than the counter was at `from`, up to a limit.
async function framesAfter(from, n, limitMs = 60000) {
  const end = Date.now() + limitMs;
  let s = await state();
  while (s.frames < from + n && Date.now() < end && !s.error) { await sleep(20); s = await state(); }
  return s;
}

errors.length = 0;
await send("Page.navigate", { url: `${page}?fixed=1&seed=7&sway=0&c=cam:0${extra ? "&" + extra : ""}` });
let started = {};
for (let i = 0; !(started.ready && started.frames > 2) && !started.error; i++) {
  if (i > 6000) { console.error(`page did not start in 600 s: ${JSON.stringify(started)}`); process.exit(1); }
  await sleep(100); started = await state();
}
if (started.error) { console.error(`page failed to start: ${started.error}`); process.exit(1); }

// Test inputs, applied at render time so the scene's own camera update stays as it is.
await evaluate(`import("./vendor/three.webgpu.js").then((T) => {
  const fx = window.__fx = { nearScale: 1, jitter: 0 };
  const render = T.WebGPURenderer.prototype.render;
  T.WebGPURenderer.prototype.render = function (scene, camera) {
    if (!camera?.isPerspectiveCamera || (fx.nearScale === 1 && fx.jitter === 0)) return render.call(this, scene, camera);
    const near = camera.near, x = camera.position.x;
    camera.near = near * fx.nearScale;
    camera.position.x = x + fx.jitter;
    camera.updateProjectionMatrix();
    try { return render.call(this, scene, camera); }
    finally { camera.near = near; camera.position.x = x; camera.updateProjectionMatrix(); }
  };
  return true;
})`);

let failed = 0;
for (const shot of shots) {
  const dir = join(out, shot.name);
  mkdirSync(dir, { recursive: true });
  // The page's own frame.js module (same URL as the scene's import): its POSES[0] is the pose of /vj/cam 0.
  const p = shot.pose;
  await evaluate(`import("./scene/frame.js").then((f) => { Object.assign(f.POSES[0], ${JSON.stringify(p)}); return true; })`);
  const t0 = Date.now();
  let s = await framesAfter((await state()).frames, SETTLE_FRAMES);
  while (!s.complete && Date.now() - t0 < COMPLETE_TIMEOUT_MS && !s.error) { await sleep(100); s = await state(); }
  const frames = [];
  for (let i = 0; i < shot.frames.length; i++) {
    const d = shot.frames[i];
    const q = { ...p, lon: p.lon + (d.dlon ?? 0), lat: p.lat + (d.dlat ?? 0), height: p.height + (d.dheight ?? 0),
      yaw: p.yaw + (d.dyaw ?? 0), pitch: p.pitch + (d.dpitch ?? 0) };
    await evaluate(`import("./scene/frame.js").then((f) => { Object.assign(f.POSES[0], ${JSON.stringify(q)}); return true; })`);
    await evaluate(`Object.assign(window.__fx, { nearScale: ${d.nearScale ?? 1}, jitter: ${d.jitter ?? 0} })`);
    s = await framesAfter((await state()).frames, SETTLE_FRAMES);
    const shotImage = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
    writeFileSync(join(dir, `${i}.png`), Buffer.from(shotImage.result.data, "base64"));
    frames.push({ index: i, offsets: d, pose: q, ...(await state()) });
  }
  writeFileSync(join(dir, "shot.json"), JSON.stringify({ name: shot.name, pose: p, complete: s.complete, waitedMs: Date.now() - t0, frames }, null, 1));
  console.log(JSON.stringify({ shot: shot.name, complete: s.complete, frames: frames.length, near: s.depth?.near, far: s.depth?.far, reversed: s.reversedDepth }));
  if (!s.complete || s.error) failed++;
}
writeFileSync(join(out, "errors.json"), JSON.stringify(errors, null, 1));
ws.close();
await fetch(`http://127.0.0.1:${chrome.port}/json/close/${tab.id}`);
server.close();
process.exit(failed ? 1 : 0);
