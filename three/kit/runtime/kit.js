// The page loop every scene runs in: host config, OSC per frame, controls, scene update, render, frame out.
// API: three/kit/API.md.
import * as THREE from "three/webgpu";
import { createControls } from "./controls.js";
import { createPost } from "./post.js";
import { createCapture, parseSlotGeneration } from "./capture.js";
import { createReplay, loadRecording } from "./replay.js";
import { ROWS } from "./rows.js";
import scene from "../scene/scene.js";

const invoke = window.__TAURI__?.core?.invoke;
const query = new URLSearchParams(location.search);
const FIXED_DT = 1 / 60;
const STATE_REPORT_INTERVAL_MS = 100;
const NO_MESSAGES = [];
const frameEvents = [];
const oscOnly = [];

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
  const generation = cfg.generation ?? parseSlotGeneration(location.pathname);
  const width = cfg.width || 1920;
  const height = cfg.height || 1080;
  const captureMode = invoke ? cfg.capture_mode : "none";
  const seed = Number(query.get("seed") ?? cfg.seed ?? 1);
  const stillAt = query.get("still") ? Number(query.get("t") ?? 0) : null;
  const fixed = stillAt !== null || query.get("fixed") === "1" || cfg.fixed_dt === true;
  const from = Number(query.get("from") ?? 0);
  const toRaw = query.get("to");
  const replayTo = toRaw !== null && toRaw !== "" && Number.isFinite(Number(toRaw)) ? Number(toRaw) : null;
  const rateRaw = Number(query.get("rate") ?? 1);
  const replayRate = Number.isFinite(rateRaw) && rateRaw > 0 ? rateRaw : 1;
  const replayUrl = query.get("replay");
  let replay = null;
  let replayEndT = from;
  let replaySongT = from;
  let replayDone = false;
  if (replayUrl) {
    const rec = await loadRecording(replayUrl);
    replayEndT = rec.times.length > 0 ? rec.times[rec.times.length - 1] : from;
    if (replayTo !== null) replayEndT = Math.min(replayEndT, replayTo);
    replay = createReplay(rec);
  }

  // A scene opts in with `reversedDepth: true` (API.md); ?reversed=0|1 overrides it for A/B checks. Off for every other scene.
  const reversedDepth = query.has("reversed") ? query.get("reversed") === "1" : scene.reversedDepth === true;
  const renderer = new THREE.WebGPURenderer({
    canvas: document.getElementById("stage"),
    antialias: false,                 // post.js renders its own 4x MSAA scene pass; the canvas needs none
    powerPreference: "high-performance",
    reversedDepthBuffer: reversedDepth,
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
  // Track GPU timestamps from the start, so compute passes a scene warms in init get their query pool now, not on frame 1.
  const timestamps = renderer.backend.isWebGPUBackend === true && renderer.backend.hasFeature("timestamp-query");
  if (timestamps) renderer.backend.trackTimestamp = true;
  const { scene: root, camera } = await scene.init(ctx);
  const post = await createPost(renderer, root, camera, settings);
  const capture = createCapture(renderer, post, { invoke, mode: captureMode, width, height, generation });

  const f = { t: 0, dt: 0, c: controls.c, hits: controls.hits, peak: controls.peak, osc: oscOnly };
  const kit = (window.__kit = {
    backend: renderer.backend.isWebGPUBackend ? "webgpu" : "webgl2",
    reversedDepth: renderer.reversedDepthBuffer === true,
    generation,
    controls, post: settings, frames: 0, ready: false, error: null,
  });
  console.log(`kit v0: scene ${scene.name}, ${kit.backend}, ${width}x${height}, seed ${seed}`);

  let rowsReported = false;
  let stateReportInFlight = false;
  let lastStateReportMs = -Infinity;
  let reportedReplayDone = false;

  function buildStateReport(includeRows) {
    return {
      scene_name: scene.name || "",
      rows: includeRows ? ROWS : null,
      values: controls.snapshot(f.t),
      replay: replay ? {
        active: true,
        url: replayUrl,
        from,
        song_t: Math.round(replaySongT * 1000) / 1000,
        end_t: Math.round(replayEndT * 1000) / 1000,
        done: replayDone,
      } : null,
    };
  }

  function pushStateReport(nowMs, force) {
    if (!invoke) return;
    if (!force && (stateReportInFlight || nowMs - lastStateReportMs < STATE_REPORT_INTERVAL_MS)) return;
    if (stateReportInFlight) return;
    stateReportInFlight = true;
    lastStateReportMs = nowMs;
    const includeRows = !rowsReported;
    const args = { report: buildStateReport(includeRows) };
    if (generation !== null && generation !== undefined) args.generation = generation;
    invoke("report_kit_state", args)
      .then((accepted) => {
        if (accepted && includeRows) rowsReported = true;
        if (accepted && replayDone) reportedReplayDone = true;
      })
      .catch(() => {})
      .finally(() => {
        stateReportInFlight = false;
      });
  }

  function step(dt, messages) {
    f.dt = dt;
    f.t += dt;
    oscOnly.length = 0;
    for (let i = 0; i < messages.length; i++) {
      const m = messages[i];
      if (m && !m.op) oscOnly.push(m);
    }
    f.osc = oscOnly;
    controls.apply(messages, f.t);
    scene.update(f);
  }

  // A replay starts at song time `from`: everything recorded before it sets the controls first, without trigger edges.
  if (replay) {
    controls.apply(replay.upTo(from), 0);
    controls.resetTriggerCounters();
    replaySongT = from;
    replayDone = replaySongT >= replayEndT;
  }
  const recorded = (dt) => {
    if (!replay || replayDone) return NO_MESSAGES;
    replaySongT += dt * replayRate;
    const targetT = replayTo !== null ? Math.min(replaySongT, replayTo) : replaySongT;
    const msgs = replay.upTo(targetT);
    if (targetT >= replayEndT) replayDone = true;
    return msgs;
  };

  // Report active scene name, row metadata, and initial control state right away.
  pushStateReport(performance.now(), true);

  if (stillAt !== null) {
    // No timestamps while stepping to the still: thousands of updates would overflow the compute query pool.
    if (timestamps) renderer.backend.trackTimestamp = false;
    while (f.t + FIXED_DT <= stillAt + 1e-9) step(FIXED_DT, recorded(FIXED_DT));
    if (timestamps) renderer.backend.trackTimestamp = true;
    pushStateReport(performance.now(), true);
    const still = () => {
      post.render();
      kit.frames += 1;
      kit.ready = true;
      requestAnimationFrame(still);
    };
    requestAnimationFrame(still);
    return;
  }

  const oscTakeArgs = generation !== null && generation !== undefined ? { generation } : {};
  let prev = performance.now();
  async function frame(now) {
    try {
      const dt = fixed ? FIXED_DT : Math.min(0.1, Math.max(0, (now - prev) / 1000));
      prev = now;
      const hostRaw = invoke ? await invoke("osc_take", oscTakeArgs) : NO_MESSAGES;
      const hostMsgs = Array.isArray(hostRaw) ? hostRaw : NO_MESSAGES;
      let batch;
      if (replay) {
        const recMsgs = recorded(dt);
        frameEvents.length = 0;
        for (let i = 0; i < recMsgs.length; i++) frameEvents.push(recMsgs[i]);
        // Keep page actions active during replay while ignoring ambient UDP OSC.
        for (let i = 0; i < hostMsgs.length; i++) {
          if (hostMsgs[i] && hostMsgs[i].op) frameEvents.push(hostMsgs[i]);
        }
        batch = frameEvents;
      } else {
        batch = hostMsgs;
      }
      step(dt, batch);
      post.render();
      kit.frames += 1;
      kit.ready = true;
      capture.afterRender(now, kit.frames);
      pushStateReport(now, replayDone && !reportedReplayDone);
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
