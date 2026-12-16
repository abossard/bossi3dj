// Frames of the SYNTH-BORG scene for the item far-lights, in the shared headless Chrome (tools/chrome_shared.py).
//
//   node three/scenes/synth_borg/tools/far_lights_page.mjs PLAN.json
//
// PLAN: { "out": DIR, "pages": [ { "name", "query", "live": bool, "cam": N, "controls", "shots": [ { "name", "pose", "exposure",
//         "probe" } ] } ] }
// - A page is dist/index.html?<query>&seed=7&sway=0&c=cam:<cam>,<controls>, a still (?still=1&t=2) or live (?fixed=1).
// - pose (live pages only): the fields of frame.js POSES (lon, lat, height, yaw, pitch, lens) that replace the stored
//   pose <cam> in the page; the shot waits until the eye is there, the streaming is complete and 20 more frames ran.
// - exposure (still pages only): the kit post exposure for this shot (a live page sets it from the controls).
// - probe: after the frame, the Planet direction of each pixel (far.js `direction`) in a float render target,
//   written as DIR/<name>.dir.f32 (H x W x 4: 0.5 + 0.5 x (x, y, z), 1 for a hit; 0 where no geometry within 4.4 km
//   of the Planet surface). Fog and sky (air.js) are off for the readout. The server
//   sends no-store, so the page reads no cached file.
// - linear: after the frame, the linear radiance of each pixel before exposure and tone mapping (the scene drawn once
//   more into a float target, no tone mapping), written as DIR/<name>.lin.f32 (H x W x 4, RGBA,
//   the pixel order of <name>.dir.f32). Needs ?far_probe=1 in the query.
// Each shot: DIR/<name>.png and DIR/<name>.json (__borg state, eye, console errors). Exit 1 when a shot is not
// complete or has a console error.
// Takes the GPU lock itself (tools/gpu_lock.py, owner borg-far); never wrap it.
import { execFileSync, spawnSync } from "node:child_process";
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, resolve } from "node:path";

const ROOT = resolve(new URL("../../../..", import.meta.url).pathname);
if (!process.env.BOSSI3DJ_GPU_LOCK_HELD) {
  const r = spawnSync("python3", [join(ROOT, "tools/gpu_lock.py"), "run", "--owner", "borg-far", "--", process.execPath, ...process.argv.slice(1)],
    { stdio: "inherit" });
  process.exit(r.status ?? 1);
}

const plan = JSON.parse(readFileSync(process.argv[2], "utf8"));
const out = resolve(plan.out);
mkdirSync(out, { recursive: true });
const W = 1920, H = 1080;

// The repo root on a free port, no-store; POST /save/<name> writes the body to DIR/<name>.
const MIME = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json" };
const server = createServer((req, res) => {
  const path = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (req.method === "POST" && path.startsWith("/save/")) {
    const name = path.slice(6).replace(/[^\w.-]/g, "_");
    const parts = [];
    req.on("data", (c) => parts.push(c));
    req.on("end", () => { writeFileSync(join(out, name), Buffer.concat(parts)); res.writeHead(200); res.end("ok"); });
    return;
  }
  const f = join(ROOT, normalize(path));
  if (!f.startsWith(ROOT) || !existsSync(f) || !statSync(f).isFile()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "content-type": MIME[extname(f)] || "application/octet-stream", "cache-control": "no-store", "content-length": statSync(f).size });
  createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const origin = `http://127.0.0.1:${server.address().port}`;
const page = `${origin}/three/scenes/synth_borg/dist/index.html`;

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
const send = (method, params = {}) => new Promise((r, fail) => {
  const id = nextId++;
  const timer = setTimeout(() => { pending.delete(id); fail(new Error(`${method}: no answer in 180 s`)); }, 180000);
  pending.set(id, (m) => { clearTimeout(timer); r(m); });
  ws.send(JSON.stringify({ id, method, params }));
});
const evaluate = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description ?? r.result.exceptionDetails.text);
  return r.result?.result?.value;
};
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

const STATE = `JSON.stringify((() => { const b = window.__borg, k = window.__kit; return {
  kit: k && { ready: k.ready, frames: k.frames, error: k.error, exposure: k.post?.exposure },
  borg: b && { complete: b.complete, pose: b.pose, eye: b.eye && Array.from(b.eye), shown: b.shown, errors: b.errors } }; })())`;
const state = async () => JSON.parse((await evaluate(STATE)) ?? "null");
async function until(test, limit = 1800) {
  let s = null;
  for (let i = 0; i < limit; i++) {
    s = await state();
    if (s?.kit?.error || test(s)) return s;
    await new Promise((r) => setTimeout(r, 100));
  }
  return s;
}

// The Planet direction of each pixel: the scene drawn once more with one probe material into a float target.
const PROBE = `(async () => {
  const THREE = await import("./vendor/three.webgpu.js");
  const TSL = await import("./vendor/three.tsl.js");
  const { direction, far } = await import("./scene/far.js");
  const { renderer, scene, camera } = window.__far;
  const target = new THREE.RenderTarget(${W}, ${H}, { type: THREE.FloatType });
  const material = new THREE.MeshBasicNodeMaterial();
  // A hit is a point within 4.4 km of the Planet surface: over the tallest city vertex (4,022 m, review-1 finding 3)
  // and under the Limb (manifest.json bodies, radius 20,820 m: 4,820 m).
  const ground = TSL.step(TSL.length(TSL.positionWorld.add(far.eye)), TSL.float(${16000 + 4400}));
  material.colorNode = TSL.vec4(direction.mul(0.5).add(0.5).mul(ground), ground);
  material.side = THREE.FrontSide;
  material.fog = false;
  const before = { tone: renderer.toneMapping, override: scene.overrideMaterial, target: renderer.getRenderTarget(), clear: renderer.getClearAlpha(),
    fog: scene.fogNode, background: scene.backgroundNode };
  scene.fogNode = null; scene.backgroundNode = null;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.setClearAlpha(0);
  scene.overrideMaterial = material;
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, camera);
  const pixels = await renderer.readRenderTargetPixelsAsync(target, 0, 0, ${W}, ${H});
  scene.overrideMaterial = before.override;
  renderer.setRenderTarget(before.target);
  renderer.toneMapping = before.tone;
  renderer.setClearAlpha(before.clear);
  scene.fogNode = before.fog; scene.backgroundNode = before.background;
  target.dispose(); material.dispose();
  const r = await fetch("/save/" + NAME, { method: "POST", body: pixels });
  return r.ok ? pixels.length : -1;
})()`;

// The linear radiance of each pixel: the scene drawn once more with its own materials into a float target.
const LINEAR = `(async () => {
  const THREE = await import("./vendor/three.webgpu.js");
  const { renderer, scene, camera } = window.__far;
  const target = new THREE.RenderTarget(${W}, ${H}, { type: THREE.FloatType });
  const before = { tone: renderer.toneMapping, target: renderer.getRenderTarget() };
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, camera);
  const pixels = await renderer.readRenderTargetPixelsAsync(target, 0, 0, ${W}, ${H});
  renderer.setRenderTarget(before.target);
  renderer.toneMapping = before.tone;
  target.dispose();
  const r = await fetch("/save/" + NAME, { method: "POST", body: pixels });
  return r.ok ? pixels.length : -1;
})()`;

let failed = 0;
for (const p of plan.pages) {
  errors.length = 0;
  const mode = p.live ? "fixed=1" : "still=1&t=2";
  const query = [mode, "seed=7", "sway=0", `c=cam:${p.cam ?? 3}${p.controls ? "," + p.controls : ""}`, p.query].filter(Boolean).join("&");
  await send("Page.navigate", { url: `${page}?${query}` });
  await until((s) => s?.kit?.ready && s?.borg?.complete && s.kit.frames > 2);
  if (p.live) await evaluate(`import("./scene/frame.js").then((m) => { window.__poses = m.POSES; window.__poseFrame = m.poseFrame; window.__newFrame = m.newFrame; return 1; })`);
  for (const shot of p.shots) {
    let expected = null;
    if (shot.pose) {
      if (!p.live) throw new Error(`${shot.name}: a pose needs a live page`);
      expected = await evaluate(`(() => { const pose = window.__poses[${p.cam ?? 3}]; Object.assign(pose, ${JSON.stringify(shot.pose)});
        return Array.from(window.__poseFrame(pose, window.__newFrame()).eye); })()`);
    }
    if (shot.exposure !== undefined) {
      if (p.live) throw new Error(`${shot.name}: exposure needs a still page`);
      await evaluate(`window.__kit.post.exposure = ${Number(shot.exposure)}`);
    }
    const at = (s) => !expected || (s?.borg?.eye && Math.hypot(...s.borg.eye.map((v, i) => v - expected[i])) < 0.01);
    let s = await until((s) => s?.kit?.ready && s?.borg?.complete && at(s));
    const frames = s?.kit?.frames ?? 0;
    s = await until((x) => x?.kit?.frames >= frames + 20 && x?.borg?.complete && at(x));
    const shotPng = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
    writeFileSync(join(out, `${shot.name}.png`), Buffer.from(shotPng.result.data, "base64"));
    let probed = null;
    if (shot.probe) probed = await evaluate(`(() => { const NAME = ${JSON.stringify(shot.name + ".dir.f32")}; return ${PROBE}; })()`);
    let linear = null;
    if (shot.linear) linear = await evaluate(`(() => { const NAME = ${JSON.stringify(shot.name + ".lin.f32")}; return ${LINEAR}; })()`);
    const ok = s?.kit?.ready && s?.borg?.complete && at(s) && !s?.kit?.error && errors.length === 0 && (!shot.probe || probed > 0)
      && (!shot.linear || linear > 0);
    writeFileSync(join(out, `${shot.name}.json`), JSON.stringify({ page: p.name, query, shot, expected, state: s, probed, linear, ok, errors: [...errors] }, null, 1));
    console.log(JSON.stringify({ shot: shot.name, ok, shown: s?.borg?.shown, errors: errors.length }));
    if (!ok) failed++;
  }
}
ws.close();
await fetch(`http://127.0.0.1:${chrome.port}/json/close/${tab.id}`);
server.close();
process.exit(failed ? 1 : 0);
