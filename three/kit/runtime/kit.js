// The page loop every scene runs in: host config, OSC per frame, controls, scene update, render, frame out.
// API: three/kit/API.md.
import * as THREE from "three/webgpu";
import { createControls } from "./controls.js";
import { createPost } from "./post.js";
import { createCapture } from "./capture.js";
import { createReplay, loadRecording } from "./replay.js";
import { ROWS } from "./rows.js";
import scene from "../scene/scene.js";

const invoke = window.__TAURI__?.core?.invoke;
const query = new URLSearchParams(location.search);
const FIXED_DT = 1 / 60;
const NO_MESSAGES = [];

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ?c=level:0.8,cam:2 sets controls as if from the page; for stills and quick looks.
function pageValues(controls) {
  const spec = query.get("c");
  if (!spec) return;
  for (const pair of spec.split(",")) {
    const [name, v] = pair.split(":");
    controls.hold(name, true, 0);
    controls.touch(name, Number(v), 0);
  }
}

async function main() {
  const cfg = invoke ? await invoke("get_config") : {};
  const width = cfg.width || 1920;
  const height = cfg.height || 1080;
  const captureMode = invoke ? cfg.capture_mode : "none";
  const seed = Number(query.get("seed") ?? cfg.seed ?? 1);
  const stillAt = query.get("still") ? Number(query.get("t") ?? 0) : null;
  const fixed = stillAt !== null || query.get("fixed") === "1" || cfg.fixed_dt === true;
  const from = Number(query.get("from") ?? 0);
  const replay = query.get("replay") ? createReplay(await loadRecording(query.get("replay"))) : null;

  const renderer = new THREE.WebGPURenderer({
    canvas: document.getElementById("stage"),
    antialias: false,                 // post.js renders its own 4x MSAA scene pass; the canvas needs none
    powerPreference: "high-performance",
  });
  await renderer.init();
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);

  const controls = createControls(ROWS);
  pageValues(controls);
  const settings = { exposure: 1, bloom: { strength: 0, radius: 0.5, threshold: 1 }, grade: null };
  const ctx = {
    renderer, width, height, post: settings, seed, rows: ROWS,
    random: mulberry32(seed),
    url: (path) => new URL("../scene/" + path, import.meta.url).href,
  };
  const { scene: root, camera } = await scene.init(ctx);
  const post = await createPost(renderer, root, camera, settings);
  const capture = createCapture(renderer, post, { invoke, mode: captureMode, width, height });

  const f = { t: 0, dt: 0, c: controls.c, hits: controls.hits, peak: controls.peak, osc: [] };
  const kit = (window.__kit = {
    backend: renderer.backend.isWebGPUBackend ? "webgpu" : "webgl2",
    controls, post: settings, frames: 0, ready: false, error: null,
  });
  console.log(`kit v0: scene ${scene.name}, ${kit.backend}, ${width}x${height}, seed ${seed}`);

  function step(dt, messages) {
    f.dt = dt;
    f.t += dt;
    f.osc = messages;
    controls.apply(messages, f.t);
    scene.update(f);
  }

  // A replay starts at song time `from`: everything recorded before it sets the controls first, without trigger edges.
  if (replay) controls.apply(replay.upTo(from), 0);
  const recorded = (dt) => (replay ? replay.upTo(from + f.t + dt) : NO_MESSAGES);

  if (stillAt !== null) {
    while (f.t + FIXED_DT <= stillAt + 1e-9) step(FIXED_DT, recorded(FIXED_DT));
    const still = () => {
      post.render();
      kit.frames += 1;
      kit.ready = true;
      requestAnimationFrame(still);
    };
    requestAnimationFrame(still);
    return;
  }

  let prev = performance.now();
  async function frame(now) {
    try {
      const dt = fixed ? FIXED_DT : Math.min(0.1, Math.max(0, (now - prev) / 1000));
      prev = now;
      const messages = replay ? recorded(dt) : invoke ? await invoke("osc_take") : NO_MESSAGES;
      step(dt, Array.isArray(messages) ? messages : NO_MESSAGES);
      post.render();
      kit.frames += 1;
      kit.ready = true;
      capture.afterRender(now, kit.frames);
    } catch (err) {
      kit.error = String(err);
      console.error("frame failed:", err);
    } finally {
      requestAnimationFrame(frame);
    }
  }
  requestAnimationFrame(frame);
}

main().catch((err) => {
  window.__kit = { ...(window.__kit || {}), error: String(err) };
  console.error("kit init failed:", err);
});
