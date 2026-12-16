// SYNTH-BORG on three/kit: the city of the package (project/city-package/proof/PACKAGE.md), camera-relative.
// Item kit-scene of project/TODO.md: the skeleton that later items build on.
//
// - Positions relative to the camera: each batch keeps its 64-bit origin; each frame the page subtracts the eye in
//   64-bit floats (frame.js offsetOf) and gives the GPU the small 32-bit offset. The camera sits at the origin.
// - Streaming by cell address (stream.js): ground, planet and local batches load at start; the coarse and fine form
//   of the patches near the camera stream through Workers (worker.js) into fixed slots, with a budget per frame.
// - Two pipelines (look.js): one shell material, one lamp material; the key and the stable ID are in `tag`.
//
// Query: ?package=<url> (default: the repo path under an http server of the repo root, else the file server of
// tools/package_server.py on 127.0.0.1:19280), ?stream=0 (no streaming), ?workers=<n>, ?sway=0 (no camera sway: a
// still frame for Syphon checks, where the kit has no still mode), ?flat=1|2 (coverage check: look.js createLook).
import * as THREE from "three/webgpu";
import { batchesOf, keyTable } from "./package.js";
import { POSES, CENTRE, RADIUS, depthRange, heightOf, newFrame, offsetOf, poseFrame, verticalFov } from "./frame.js";
import { createStream, FINE_SLOTS } from "./stream.js";
import { newShape, shape } from "./shaping.js";
import { FINISH_MAPS, createLook, look, moonOf } from "./look.js";
import { loadFar, updateFar } from "./far.js";

export const PACKAGE_PORT = 19280;
const COARSE_SLOTS = 596;                 // the coarse batches of the package: 423 patches are wanted at 50 km, 464 at 180 km
const REPO_PACKAGE = "three/scenes/synth_borg/project/city-package/artifacts/package/";

function packageBase(query) {
  if (query.get("package")) return new URL(query.get("package"), location.href).href;
  const m = location.protocol.startsWith("http") && location.pathname.match(/^(.*\/)three\/scenes\/synth_borg\/dist\//);
  return m ? location.origin + m[1] + REPO_PACKAGE : `http://127.0.0.1:${PACKAGE_PORT}/`;
}

// A small pool of module Workers. `ask` answers by promise (start loads); `post` is for streaming (no promise).
function createWorkers(count, onStream) {
  const workers = [], pending = new Map();
  let nextId = 1, turn = 0;
  for (let i = 0; i < count; i++) {
    const w = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
    w.onmessage = ({ data }) => {
      if (data.id && pending.has(data.id)) {
        const p = pending.get(data.id);
        pending.delete(data.id);
        if (data.type === "error") p.reject(new Error(data.error)); else p.resolve(data);
      } else onStream(data);
    };
    workers.push(w);
  }
  return {
    workers,
    ask(message, worker = null) {
      const id = nextId++;
      return new Promise((resolve, reject) => {
        pending.set(id, { resolve, reject });
        (worker ?? workers[turn++ % count]).postMessage({ ...message, id });
      });
    },
    post(message) { workers[turn++ % count].postMessage(message); },
    dispose() { for (const w of workers) w.terminate(); },
  };
}

// A geometry for a GPU form. With capacities, the arrays are the fixed buffers of a streaming slot.
function geometryOf(r, capacity = null) {
  const C = capacity ? capacity.corners : r.corners, I = capacity ? capacity.indices : r.index.length;
  const g = new THREE.BufferGeometry();
  const arrays = capacity
    ? { position: new Float32Array(C * 3), normal: new Int16Array(C * 4), uv: new Float32Array(C * 2), tag: new Uint32Array(C), index: new Uint32Array(I) }
    : r;
  g.setAttribute("position", new THREE.BufferAttribute(arrays.position, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(arrays.normal, 4, true));
  g.setAttribute("uv", new THREE.BufferAttribute(arrays.uv, 2));
  g.setAttribute("tag", new THREE.BufferAttribute(arrays.tag, 1));
  g.setIndex(new THREE.BufferAttribute(arrays.index, 1));
  g.addGroup(0, capacity ? 0 : r.shellCount, 0);
  g.addGroup(capacity ? 0 : r.shellCount, capacity ? 0 : r.lampCount, 1);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 0);
  if (r) setBounds(g, r);
  return g;
}

function setBounds(g, r) {
  g.boundingSphere.center.set(r.bounds.centre[0], r.bounds.centre[1], r.bounds.centre[2]);
  g.boundingSphere.radius = r.bounds.radius;
}

function gpuBytes(g) {
  let n = g.index.array.byteLength;
  for (const name in g.attributes) n += g.attributes[name].array.byteLength;
  return n;
}

const ATTRIBUTES = ["position", "normal", "uv", "tag"];
const placed = [];            // { mesh, origin: Float64Array(3) }: every mesh, moved by its origin minus the eye
const horizon = [];           // planet meshes: { mesh, normal, horizon }, the horizon rule of build.py:117-124
const offset = new Float64Array(3);
const basis = new THREE.Matrix4();
const right = new THREE.Vector3(), up = new THREE.Vector3(), back = new THREE.Vector3();
const range = { near: 1, far: 1 };

export default {
  name: "synth_borg",

  async init(ctx) {
    const t0 = performance.now();
    const query = new URLSearchParams(location.search);
    const still = query.get("still") === "1";
    const base = packageBase(query);
  reversedDepth: true,          // kit API v0.8: float depth from 0.18 m to 180 km (item planet-scale)
    const fetchJson = async (file) => {
      const r = await fetch(new URL(file, base));
      if (!r.ok) throw new Error(`package ${file}: HTTP ${r.status} at ${base}`);
      return r.json();
    };
    const [manifest, materials, fixtures] = await Promise.all([
      fetchJson("manifest.json"), fetchJson("materials.json"), fetchJson("lights/fixtures.json"),
    ]);
    const table = keyTable(materials);
    const levels = batchesOf(manifest);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, ctx.width / ctx.height, 1, 1000);
    const moon = moonOf(fixtures);
    scene.add(moon, moon.target);

    const slotsOf = [[], []];
    let stream = null;
    const pool = createWorkers(Number(query.get("workers") ?? 4), (data) => {
      if (data.type === "error") { console.error("stream", data.error); borg.errors++; return; }
      stream.receive(data.level, data.patch, data, still);
    });
    await Promise.all(pool.workers.map((w) => pool.ask({ type: "init", base }, w)));

    const loaded = performance.now();
    const maps = Object.fromEntries(await Promise.all(FINISH_MAPS.map(async (name) => [name, await pool.ask({ type: "map", name })])));
    const { materials: pair, textures } = createLook(table, materials, maps, Number(query.get("flat") ?? 0));
    await loadFar(base);

    // Start set: ground, planet and local batches.
    const stats = { batches: 0, corners: 0, gpuBytes: textures.reduce((n, t) => n + t.image.data.byteLength * 4 / 3, 0), formMs: 0, fetchMs: 0 };
    const start = [...levels.ground, ...levels.planet, ...levels.local];
    const results = await Promise.all(start.map((b) => pool.ask({ type: "batch", key: b.key })));
    for (let i = 0; i < start.length; i++) {
      const r = results[i], entry = start[i].entry;
      const mesh = new THREE.Mesh(geometryOf(r), pair);
      mesh.name = start[i].key;
      mesh.matrixWorldAutoUpdate = true;
      scene.add(mesh);
      placed.push({ mesh, origin: Float64Array.from(entry.origin) });
      if (entry.horizon !== undefined) horizon.push({ mesh, normal: entry.normal, horizon: entry.horizon });
      stats.batches++; stats.corners += r.corners; stats.gpuBytes += gpuBytes(mesh.geometry);
      stats.formMs += r.formMs; stats.fetchMs += r.fetchMs;
    }

    // Streaming slots: fixed buffers sized for the largest batch of each level.
    const patchBatch = [new Map(), new Map()];
    for (const b of levels.coarse) patchBatch[0].set(b.patch, b.key);
    for (const b of levels.fine) patchBatch[1].set(b.patch, b.key);
    const capacityOf = (list) => ({
      corners: Math.max(...list.map((b) => b.entry.counts.corners)),
      indices: Math.max(...list.map((b) => (b.entry.counts.corners - 2 * b.entry.counts.polygons) * 3)),
    });
    const capacity = [capacityOf(levels.coarse), capacityOf(levels.fine)];
    const slotOrigin = [[], []];
    for (const [level, count] of [[0, COARSE_SLOTS], [1, FINE_SLOTS]]) {
      for (let k = 0; k < count; k++) {
        const mesh = new THREE.Mesh(geometryOf(null, capacity[level]), pair);
        mesh.visible = false;
        mesh.name = `slot.${level ? "fine" : "coarse"}.${k}`;
        scene.add(mesh);
        const origin = new Float64Array(3);
        placed.push({ mesh, origin });
        slotsOf[level].push(mesh);
        slotOrigin[level].push(origin);
        stats.gpuBytes += gpuBytes(mesh.geometry);
      }
    }
    const frame = newFrame();   // the camera frame of the last update: an upload places its batch at once
    const requests = [new Map(), new Map()];
    for (const level of [0, 1]) for (const [patch, key] of patchBatch[level]) requests[level].set(patch, { type: "batch", key, level, patch });
    const hooks = {
      request(level, patch) { pool.post(requests[level].get(patch)); },
      upload(level, k, patch, r) {
        const g = slotsOf[level][k].geometry;
        for (let i = 0; i < ATTRIBUTES.length; i++) {
          const a = g.attributes[ATTRIBUTES[i]];
          a.array.set(r[ATTRIBUTES[i]]);
          a.needsUpdate = true;
        }
        g.index.array.set(r.index);
        g.index.needsUpdate = true;
        g.groups[0].count = r.shellCount;
        g.groups[1].start = r.shellCount;
        g.groups[1].count = r.lampCount;
        setBounds(g, r);
        const o = slotOrigin[level][k];
        o[0] = r.origin[0]; o[1] = r.origin[1]; o[2] = r.origin[2];
        offsetOf(o, frame.eye, offset);
        slotsOf[level][k].position.set(offset[0], offset[1], offset[2]);
        slotsOf[level][k].userData.key = r.key;
      },
      show(level, k, visible) { slotsOf[level][k].visible = visible; },
    };
    const streaming = query.get("stream") !== "0";
    stream = createStream(manifest.patches, { radius: RADIUS, centre: CENTRE, coarseSlots: COARSE_SLOTS }, hooks);

    const borg = {
      base, still, streaming, stats, stream: stream.stats, errors: 0, probe: { scene, camera, placed, horizon },
      initMs: performance.now() - t0, packageMs: loaded - t0,
      firstFullMs: null, pose: null, eye: null, depth: range,
      get complete() { return !streaming || stream.complete(); },
      get draws() { return ctx.renderer.info.render; },
      get shown() {
        let coarse = 0, fine = 0, planet = 0;
        for (const m of slotsOf[0]) coarse += m.visible;
        for (const m of slotsOf[1]) fine += m.visible;
        for (const h of horizon) planet += h.mesh.visible;
        return { coarse, fine, planet, local: levels.local.length, ground: 1 };
      },
      // Stable IDs: the ID of a polygon of a shown batch (for picking and flux checks of later items).
      idOf: async (key, polygonId) => {
        const entry = manifest.batches[key];
        const ids = entry.arrays.find((a) => a.name === "id_text");
        const r = await fetch(new URL(entry.file, base));
        const text = new TextDecoder().decode(new Uint8Array(await r.arrayBuffer(), ids.offset, ids.bytes));
        return text.split("\n")[polygonId];
      },
    };
    if (typeof window !== "undefined") window.__borg = borg;
    // Inside three-host with a page report (tools/kit_scene_grab.py): the __borg state once a second, out of update.
    const invoke = typeof window !== "undefined" ? window.__TAURI__?.core?.invoke : null;
    const cfg = invoke ? await invoke("get_config") : null;
    if (cfg?.has_page_report) {
      this._report = setInterval(() => {
        const report = { generation: cfg.generation, borg: { complete: borg.complete, pose: borg.pose, shown: borg.shown, errors: borg.errors } };
        invoke("write_page_report", { report, generation: cfg.generation }).catch(() => {});
      }, 1000);
    }

    this._ctx = ctx; this._camera = camera; this._stream = streaming ? stream : null; this._borg = borg;
    this._pool = pool; this._shape = newShape(); this._frame = frame;
    this._sway = query.get("sway") === "0" ? 0 : 1;
    return { scene, camera };
  },

  update(f) {
    const s = shape(this._shape, f, POSES.length), frame = this._frame, camera = this._camera, borg = this._borg;
    this._ctx.post.exposure = s.exposure;
    look.emission.value = s.emission;
    look.hueTurn.value = s.hueTurn;

    const pose = POSES[s.pose];
    const sway = s.sway * this._sway;
    poseFrame(pose, frame, sway, sway * 0.25);
    updateFar(frame.eye, f.c);
    right.fromArray(frame.right); up.fromArray(frame.up); back.fromArray(frame.back);
    basis.makeBasis(right, up, back);
    camera.quaternion.setFromRotationMatrix(basis);
    const height = heightOf(frame.eye);
    depthRange(range);
    camera.fov = verticalFov(frame.lens, camera.aspect);
    camera.near = range.near; camera.far = range.far;
    camera.updateProjectionMatrix();

    // Stream first: a slot uploaded in this tick is placed by the loop below in the same frame.
    if (this._stream) this._stream.tick(frame.eye, s.poseChanged);
    for (let i = 0; i < placed.length; i++) {
      const p = placed[i];
      offsetOf(p.origin, frame.eye, offset);
      p.mesh.position.set(offset[0], offset[1], offset[2]);
    }
    // The horizon rule of the Blender streamer (neighbourhood.py:148): hide planet batches behind the horizon.
    const r = RADIUS + height;
    const dx = (frame.eye[0] - CENTRE[0]) / r, dy = (frame.eye[1] - CENTRE[1]) / r, dz = (frame.eye[2] - CENTRE[2]) / r;
    const angle = Math.acos(Math.min(1, RADIUS / r));
    for (let i = 0; i < horizon.length; i++) {
      const h = horizon[i];
      h.mesh.visible = h.normal[0] * dx + h.normal[1] * dy + h.normal[2] * dz >= Math.cos(angle + h.horizon);
    }

    borg.pose = pose.name;
    borg.eye = frame.eye;
    if (borg.firstFullMs === null && borg.complete) borg.firstFullMs = performance.now();
  },

  dispose() {
    clearInterval(this._report);
    this._pool?.dispose();
    placed.length = 0;
    horizon.length = 0;
    if (typeof window !== "undefined") delete window.__borg;
  },
};
