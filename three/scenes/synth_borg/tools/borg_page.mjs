// Stills and measurements of the SYNTH-BORG kit scene in the shared headless Chrome (tools/chrome_shared.py).
//
//   node three/scenes/synth_borg/tools/borg_page.mjs --out DIR [--poses orbit,high,roof,street] [--seed 7] [--t 2]
//        [--measure 600] [--alloc] [--query k=v&...]
//
// Serves the repo root on 127.0.0.1 (a free port, no-store), so the scene reads the package from its repo path.
// For each pose (the index into frame.js POSES is the /vj/cam value):
//   still:   dist/index.html?still=1&t=T&seed=S&c=cam:N, waits for __kit.ready and __borg.complete, saves
//            DIR/<pose>.png and DIR/<pose>.json (__borg state, console errors).
//   measure: with --measure N, a live page (?fixed=1&seed=S&c=cam:N) from a cold load: the time to the first full
//            frame (__borg.firstFullMs), then N frames of __kit.post.gpu (scene pass span), draw calls, triangles and
//            the JS heap, into DIR/<pose>-measure.json. It stops after 120 s with the frames it has.
//            With --alloc, a sampling heap profile (1 KiB interval) over the same frames gives the bytes allocated by
//            each function of the scene folder (dist/scene/*) and of the rest.
// Takes the GPU lock itself (tools/gpu_lock.py, owner borg-scene); never wrap it.
import { execFileSync, spawnSync } from "node:child_process";
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, resolve } from "node:path";

const ROOT = resolve(new URL("../../../..", import.meta.url).pathname);
if (!process.env.BOSSI3DJ_GPU_LOCK_HELD) {
  const r = spawnSync("python3", [join(ROOT, "tools/gpu_lock.py"), "run", "--owner", "borg-scene", "--", process.execPath, ...process.argv.slice(1)],
    { stdio: "inherit" });
  process.exit(r.status ?? 1);
}

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const out = opt("--out");
if (!out) { console.error("usage: borg_page.mjs --out DIR [--poses ...] [--seed 7] [--t 2] [--measure N] [--query q]"); process.exit(2); }
const { POSES: STORED } = await import(new URL("../frame.js", import.meta.url));
const POSES = STORED.map((p) => p.name);
const poses = opt("--poses", POSES.join(",")).split(",");
const alloc = args.includes("--alloc");
const seed = opt("--seed", "7"), t = opt("--t", "2"), measure = Number(opt("--measure", 0)), extra = opt("--query", "");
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
await send("Runtime.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

const STATE = `JSON.stringify((() => { const b = window.__borg, k = window.__kit; return {
  kit: k && { ready: k.ready, frames: k.frames, error: k.error, backend: k.backend, scale: k.post?.scale },
  borg: b && { base: b.base, complete: b.complete, pose: b.pose, eye: b.eye && Array.from(b.eye), depth: b.depth,
    initMs: b.initMs, packageMs: b.packageMs, firstFullMs: b.firstFullMs, stats: b.stats, stream: b.stream,
    shown: b.shown, errors: b.errors } }; })())`;

async function open(query, until) {
  errors.length = 0;
  await send("Page.navigate", { url: `${page}?${query}${extra ? "&" + extra : ""}` });
  let s = null;
  for (let i = 0; i < 1800; i++) {
    await new Promise((r) => setTimeout(r, 100));
    s = JSON.parse((await evaluate(STATE)) ?? "null");
    if (s?.kit?.error || until(s)) break;
  }
  return s;
}

// load_1m, fps_trustworthy and the GPU apps of the machine (tools/vj_status.py).
function machine() {
  const s = JSON.parse(execFileSync("python3", [join(ROOT, "tools/vj_status.py")], { encoding: "utf8" }));
  return { load_1m: s.load_1m, fps_trustworthy: s.fps_trustworthy, blender_pids: s.blender_pids, godot_pids: s.godot_pids, at: new Date().toISOString() };
}

let failed = 0;
for (const name of poses) {
  const cam = POSES.indexOf(name);
  const still = await open(`still=1&t=${t}&seed=${seed}&c=cam:${cam}`, (s) => s?.kit?.ready && s?.borg?.complete && s.kit.frames > 2);
  const shot = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
  writeFileSync(join(out, `${name}.png`), Buffer.from(shot.result.data, "base64"));
  writeFileSync(join(out, `${name}.json`), JSON.stringify({ pose: name, cam, seed, t, state: still, errors: [...errors] }, null, 1));
  const ok = still?.kit?.ready && still?.borg?.complete && !still?.kit?.error && errors.length === 0;
  console.log(JSON.stringify({ pose: name, still: ok, errors: errors.length, shown: still?.borg?.shown }));
  if (!ok) failed++;
  if (!measure) continue;

  const statusBefore = machine();
  const live = await open(`fixed=1&seed=${seed}&c=cam:${cam}`, (s) => s?.kit?.ready && s?.borg?.firstFullMs !== null);
  if (alloc) {
    await send("HeapProfiler.enable");
    await send("HeapProfiler.startSampling", { samplingInterval: 1024, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true });
  }
  const samples = await evaluate(`new Promise((done) => {
    const rows = []; let last = -1; const deadline = performance.now() + 120000;
    const tick = () => {
      const k = window.__kit, d = window.__borg.draws;
      if (k.frames !== last) {
        last = k.frames;
        const g = k.post.gpu || {};
        rows.push({ frame: k.frames, scene: g.passes?.scene ?? null, total: g.totalGpuMs ?? null, frameMs: g.frameMs ?? null,
          calls: d.drawCalls ?? d.calls, triangles: d.triangles, heap: performance.memory?.usedJSHeapSize ?? null });
      }
      if (rows.length >= ${measure} || performance.now() > deadline) done(JSON.stringify(rows)); else requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  })`);
  const profile = alloc ? (await send("HeapProfiler.stopSampling")).result.profile : null;
  const allocated = profile && { scene: {}, other: 0 };
  const walk = (node) => {
    const bytes = node.selfSize, url = node.callFrame.url;
    if (url.includes("/dist/scene/")) {
      const where = `${url.slice(url.indexOf("/dist/scene/") + 12)}:${node.callFrame.lineNumber + 1} ${node.callFrame.functionName}`;
      allocated.scene[where] = (allocated.scene[where] ?? 0) + bytes;
    } else allocated.other += bytes;
    node.children.forEach(walk);
  };
  if (profile) walk(profile.head);
  const after = JSON.parse(await evaluate(STATE));
  writeFileSync(join(out, `${name}-measure.json`), JSON.stringify({ pose: name, cam, seed, statusBefore, statusAfter: machine(), live, after,
    samples: JSON.parse(samples), alloc: allocated, errors: [...errors] }));
  console.log(JSON.stringify({ pose: name, measured: JSON.parse(samples).length, firstFullMs: live?.borg?.firstFullMs }));
}
ws.close();
await fetch(`http://127.0.0.1:${chrome.port}/json/close/${tab.id}`);
server.close();
process.exit(failed ? 1 : 0);
