// Unit tests of the kit scene modules that run without a GPU: GPU form, frame, streaming and control shaping.
//
//   node --test three/scenes/synth_borg/tests/kit_scene.test.mjs
//   CITY_PACKAGE=<folder> node --test ...      (default: project/city-package/artifacts/package)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { ID_BITS, bounds, gpuForm, reachOf, triangulate } from "../form.js";
import { arraysOf, batchesOf, keyTable } from "../package.js";
import { CENTRE, POSES, RADIUS, depthRange, heightOf, newFrame, offsetOf, poseFrame, verticalFov } from "../frame.js";
import { FINE_REACH, FINE_SLOTS, READY, WIDE, createStream } from "../stream.js";
import { STROBE_HZ, newShape, shape } from "../shaping.js";

const SCENE = join(dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = join(SCENE, "../../..");
const DIR = process.env.CITY_PACKAGE ?? join(SCENE, "project/city-package/artifacts/package");
const manifest = JSON.parse(readFileSync(join(DIR, "manifest.json")));
const materials = JSON.parse(readFileSync(join(DIR, "materials.json")));
const table = keyTable(materials);
const levels = batchesOf(manifest);

function load(key) {
  const entry = manifest.batches[key];
  const file = readFileSync(join(DIR, entry.file));
  const buffer = file.buffer.slice(file.byteOffset, file.byteOffset + file.length);
  return { entry, arrays: arraysOf(entry, buffer) };
}
const keyOf = (entry) => Uint8Array.from(entry.materials, (k) => table.index[k]);

// Signed area of the triangles of `out` on the plane of normal (0, 0, 1), and the polygon area by the shoelace rule.
const triArea = (pos, out, n) => {
  let a = 0;
  for (let i = 0; i < n; i += 3) {
    const [p, q, r] = [out[i], out[i + 1], out[i + 2]].map((v) => [pos[v * 3], pos[v * 3 + 1]]);
    a += ((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) / 2;
  }
  return a;
};
const shoelace = (pts) => pts.reduce((a, p, i) => { const q = pts[(i + 1) % pts.length]; return a + (p[0] * q[1] - q[0] * p[1]) / 2; }, 0);

test("triangulate: a fan for convex polygons, ear clipping for concave ones, same area, all triangles turn the same way", async (t) => {
  const cases = {
    quad: [[0, 0], [2, 0], [2, 1], [0, 1]],
    "convex hexagon": [[0, 0], [2, 0], [3, 1], [2, 2], [0, 2], [-1, 1]],
    "L shape": [[0, 0], [3, 0], [3, 1], [1, 1], [1, 3], [0, 3]],
    "U shape": [[0, 0], [3, 0], [3, 3], [2, 3], [2, 1], [1, 1], [1, 3], [0, 3]],
  };
  for (const [name, pts] of Object.entries(cases)) {
    await t.test(name, () => {
      const pos = new Float32Array(pts.flatMap(([x, y]) => [x, y, 0]));
      const out = new Uint32Array((pts.length - 2) * 3);
      const n = triangulate(pos, 0, pts.length, out, 0, new Int32Array(pts.length));
      assert.equal(n, (pts.length - 2) * 3);
      assert.ok(Math.abs(triArea(pos, out, n) - shoelace(pts)) < 1e-6, "area");
      for (let i = 0; i < n; i += 3) assert.ok(triArea(pos, out.subarray(i, i + 3), 3) >= 0, `triangle ${i / 3} turns back`);
    });
  }
});

test("GPU form of real batches: one vertex for each corner, every polygon's triangles, keys split by pipeline, IDs kept", async (t) => {
  const picks = [levels.fine[0], levels.coarse[0], levels.planet[0], levels.ground[0], levels.local.find((b) => b.entry.name === "Night Exchange")];
  for (const b of picks) {
    await t.test(b.key, () => {
      const { entry, arrays } = load(b.key);
      const f = gpuForm(arrays, keyOf(entry), table.lampFrom);
      const C = entry.counts.corners, P = entry.counts.polygons;
      assert.equal(f.tag.length, C);
      assert.equal(f.position.length, C * 3);
      assert.equal((f.shellCount + f.lampCount) / 3, C - 2 * P, "triangles = corners - 2 x polygons");
      // Each triangle uses corners of one polygon: equal tags (key and polygon ID).
      for (let i = 0; i < f.index.length; i += 3) {
        assert.equal(f.tag[f.index[i]], f.tag[f.index[i + 1]]);
        assert.equal(f.tag[f.index[i]], f.tag[f.index[i + 2]]);
        const key = f.tag[f.index[i]] >>> ID_BITS;
        assert.equal(key >= table.lampFrom, i >= f.shellCount, `triangle ${i / 3}: key ${table.keys[key]} in the wrong pipeline`);
      }
      // The polygon IDs of the tags are the package polygon_id, in polygon order.
      let first = 0;
      for (let p = 0; p < P; p++) {
        assert.equal(f.tag[first] & ((1 << ID_BITS) - 1), arrays.polygon_id[p]);
        assert.equal(table.keys[f.tag[first] >>> ID_BITS], entry.materials[arrays.material[p]]);
        first += arrays.sides[p];
      }
      assert.ok(entry.counts.ids < 1 << ID_BITS);
      // Bounds hold every corner.
      for (let a = 0; a < 3; a++) for (let c = 0; c < C; c++) {
        const x = f.position[c * 3 + a];
        assert.ok(x >= f.bounds.lo[a] && x <= f.bounds.hi[a]);
      }
    });
  }
});

test("every batch key of the package is in one of the two pipelines", () => {
  const used = new Set(Object.values(manifest.batches).flatMap((e) => e.materials));
  for (const k of used) assert.ok(k in table.index, `key ${k} has no recipe`);
  assert.equal(table.keys.length, 18 + 2 + 15);
  assert.ok(table.keys.length < 256);
});

test("poses: the eye height equals the stored height; the basis is orthonormal and looks along the stored pitch", async (t) => {
  for (const pose of POSES) {
    await t.test(pose.name, () => {
      const f = poseFrame(pose, newFrame());
      assert.ok(Math.abs(heightOf(f.eye) - pose.height) < 1e-6);
      const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      for (const v of [f.right, f.up, f.back]) assert.ok(Math.abs(dot(v, v) - 1) < 1e-9);
      assert.ok(Math.abs(dot(f.right, f.up)) < 1e-9 && Math.abs(dot(f.up, f.back)) < 1e-9 && Math.abs(dot(f.right, f.back)) < 1e-9);
      const upAtEye = [0, 1, 2].map((a) => (f.eye[a] - CENTRE[a]) / (RADIUS + pose.height));
      const pitch = Math.asin(-dot(f.back, upAtEye)) * 180 / Math.PI;
      assert.ok(Math.abs(pitch - pose.pitch) < 1e-6, `pitch ${pitch}`);
    });
  }
});

test("Exchange stays at the origin of the world frame: lon 0, lat 0, height 0", () => {
  const f = poseFrame({ lon: 0, lat: 0, height: 0, yaw: 0, pitch: 0, lens: 50 }, newFrame());
  assert.deepEqual(Array.from(f.eye), [0, 0, 0]);
});

test("camera-relative offsets: 64-bit subtraction keeps millimetres that a 32-bit world position loses", () => {
  const origin = [11152, -9332, -6710], eye = [11152.0004, -9332.0007, -6710.0002];
  const out = offsetOf(origin, eye, new Float64Array(3));
  assert.ok(Math.abs(Math.fround(out[0]) + 0.0004) < 1e-7);
  assert.notEqual(Math.fround(eye[0]) - Math.fround(origin[0]), out[0]);
});

test("depth range: near plane, far plane and their ratio at the four poses", async (t) => {
  for (const pose of POSES) {
    await t.test(pose.name, () => {
      const r = depthRange(pose.height, {});
      assert.ok(r.near >= 0.18 && r.near <= Math.max(0.18, pose.height * 0.002) + 1e-9);
      assert.ok(r.far > Math.sqrt(2 * RADIUS * pose.height), "far is behind the horizon");
    });
  }
  assert.equal(depthRange(4, {}).near, 0.18);
});

test("vertical field of view of a Blender lens on the 36 mm sensor", () => {
  assert.ok(Math.abs(verticalFov(36, 1) - 53.13010235415598) < 1e-9);
  assert.ok(verticalFov(24, 16 / 9) < verticalFov(24, 1));
});

// A streaming run with a fake Worker: requests come back after `lag` ticks with the origin and box of the real batch.
const boxes = [new Map(), new Map()];
function boxOf(level, patch) {
  const b = (level ? levels.fine : levels.coarse).find((x) => x.patch === patch);
  if (!boxes[level].has(patch)) {
    const { position } = load(b.key).arrays, world = manifest.frames.world;
    const d = manifest.patches[patch].centre.map((x, a) => x - world.planet_centre[a]), l = Math.hypot(...d);
    // A coarse result of worker.js holds its reach.
    boxes[level].set(patch, { origin: b.entry.origin, bounds: bounds(position), reach: level ? 0 : reachOf(position, b.entry.origin, world.planet_centre, world.radius, d.map((x) => x / l)) });
  }
  return boxes[level].get(patch);
}
function run(pose, { lag = 2, ticks = 4000 } = {}) {
  const queue = [], uploads = [];
  let asked = 0;
  const hooks = {
    request(level, patch) { asked++; queue.push({ level, patch, due: tick + lag }); },
    upload(level, k, patch) { uploads.push({ level, k, patch }); },
    show() {},
  };
  const s = createStream(manifest.patches, { radius: RADIUS, centre: CENTRE, coarseSlots: 420 }, hooks);
  const eye = poseFrame(pose, newFrame()).eye;
  let tick = 0, maxPerTick = 0;
  for (; tick < ticks; tick++) {
    while (queue.length && queue[0].due <= tick) {
      const q = queue.shift();
      s.receive(q.level, q.patch, boxOf(q.level, q.patch));
    }
    const before = uploads.length;
    s.tick(eye, tick === 0);
    maxPerTick = Math.max(maxPerTick, uploads.length - before);
    if (s.complete()) break;
  }
  return { s, tick, asked, maxPerTick, uploads };
}

test("streaming: each pose completes, with at most one upload per frame, 16 fine slots, and coarse only over the horizon", async (t) => {
  for (const pose of POSES) {
    await t.test(pose.name, () => {
      const { s, tick, maxPerTick } = run(pose);
      assert.ok(s.complete(), `not complete after ${tick} ticks`);
      assert.ok(maxPerTick <= 1);
      const fine = s.want[1].reduce((a, b) => a + b, 0), coarse = s.want[0].reduce((a, b) => a + b, 0);
      assert.ok(fine <= FINE_SLOTS);
      assert.ok(coarse <= 420);
      for (let i = 0; i < s.want[1].length; i++) if (s.want[1][i]) assert.equal(s.state[1][i], READY);
      // The rule of neighbourhood.py:121: a fine form when a coarse box is within FINE_REACH of the eye.
      const eye = poseFrame(pose, newFrame()).eye;
      let near = Infinity;
      for (const { origin, bounds: b } of boxes[0].values()) {
        let g2 = 0;
        for (let k = 0; k < 3; k++) g2 += Math.max(0, origin[k] + b.lo[k] - eye[k], eye[k] - origin[k] - b.hi[k]) ** 2;
        near = Math.min(near, Math.sqrt(g2));
      }
      assert.equal(fine > 0, near < FINE_REACH, `fine ${fine}, nearest coarse box ${near.toFixed(0)} m`);
      // The reach rule of neighbourhood.py:104-139: a coarse form is wanted while its patch is over the horizon by its reach.
      const radius = Math.hypot(...[0, 1, 2].map((a) => eye[a] - CENTRE[a])), over = Math.acos(Math.min(1, RADIUS / radius));
      manifest.patches.forEach((p, i) => {
        if (!p.coarse) return;
        const d = [0, 1, 2].map((a) => p.centre[a] - CENTRE[a]), l = Math.hypot(...d);
        const angle = Math.acos(d.reduce((sum, x, a) => sum + x / l * (eye[a] - CENTRE[a]) / radius, 0));
        const reach = boxes[0].get(i)?.reach ?? WIDE;
        assert.ok(reach <= WIDE, `patch ${i}: reach ${reach} over WIDE`);
        assert.equal(s.want[0][i], angle <= over + reach ? 1 : 0, `patch ${i}: angle ${angle.toFixed(3)}, horizon ${over.toFixed(3)}, reach ${reach.toFixed(3)}`);
      });
      if (pose.name === "orbit") assert.equal(fine, 0);
    });
  }
});

test("shaping: each control row of the scene moves a look value; triggers decay; no strobe above 3 Hz", async (t) => {
  const contract = JSON.parse(readFileSync(join(ROOT, "osc/contract.json")));
  const rows = contract.controls.filter((r) => (r.direction ?? "to_scene") === "to_scene" && r.three
    && (r.three.scenes.includes("core") || r.three.scenes.includes("synth_borg")));
  const defaults = Object.fromEntries(rows.map((r) => [r.address.slice(4), r.default]));
  const frame = (c = {}, hits = {}, tt = 1) => ({ t: tt, dt: 1 / 60, c: { ...defaults, ...c }, hits: { shock: 0, hit: 0, drop: 0, ...hits }, peak: { shock: 0, hit: 0, drop: 0, ...hits } });
  const look = (s) => [s.exposure, s.emission, s.hueTurn, s.sway, s.pose].join(",");
  for (const r of rows) {
    const name = r.address.slice(4);
    if (name === "takeover") continue;                        // the kit's own row
    await t.test(r.address, () => {
      const a = newShape(), b = newShape();
      for (let i = 0; i < 30; i++) { shape(a, frame({}, {}, 1 + i / 60), 4); }
      const value = r.kind === "trigger" ? 0 : r.kind === "int" ? 1 : (r.default < 0.5 ? 1 : 0);
      for (let i = 0; i < 30; i++) shape(b, frame(r.kind === "trigger" ? {} : { [name]: value }, r.kind === "trigger" && i === 0 ? { [name]: 1 } : {}, 1 + i / 60), 4);
      assert.notEqual(look(a), look(b), `${r.address} changes nothing`);
    });
  }
  const s = newShape();
  shape(s, frame({}, { shock: 1 }), 4);
  const high = s.shock;
  for (let i = 0; i < 120; i++) shape(s, frame(), 4);
  assert.ok(s.shock < high * 0.1);
  const flashes = [];
  for (let i = 0; i < 600; i++) { shape(s, frame({ strobe: 1 }, {}, i / 60), 4); flashes.push(s.emission); }
  let rises = 0;
  for (let i = 1; i < flashes.length; i++) if (flashes[i] > flashes[i - 1] * 1.5) rises++;
  assert.ok(rises <= STROBE_HZ * 10, `${rises} flashes in 10 s`);
});
