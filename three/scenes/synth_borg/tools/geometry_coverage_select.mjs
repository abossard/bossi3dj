// The batches that the streaming rule selects for each stored pose, with no page: stream.js (coarse and fine form of
// the patches) and the horizon rule of scene.js update (planet batches), run in Node on the real package.
//
//   node three/scenes/synth_borg/tools/geometry_coverage_select.mjs [--package DIR] [--scene DIR] [--aimed FILE] > selected.json
// With --aimed FILE ([{ name, pose }], as geometry_coverage_page.mjs) only those poses; else the stored ones.
//
// Output: { <pose>: { eye, ground: [key], planet: [key], local: [key], coarse: [key], fine: [key] } }. A coarse key is
// listed while its patch is wanted and its fine form is not shown in its place (stream.js `visibility`).
// The slot count of the coarse form is COARSE_SLOTS of the scene folder's scene.js.
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const HERE = new URL(".", import.meta.url).pathname;
const SCENE = resolve(opt("--scene", join(HERE, "..")));
const PACKAGE = resolve(opt("--package", join(SCENE, "project/city-package/artifacts/package")));
const load = (name) => import(pathToFileURL(join(SCENE, name)).href);
const { POSES, CENTRE, RADIUS, heightOf, newFrame, poseFrame } = await load("frame.js");
const { createStream } = await load("stream.js");
const { arraysOf, batchesOf } = await load("package.js");
const { bounds, reachOf } = await load("form.js");
const COARSE_SLOTS = Number(readFileSync(join(SCENE, "scene.js"), "utf8").match(/const COARSE_SLOTS = (\d+);/)[1]);

const manifest = JSON.parse(readFileSync(join(PACKAGE, "manifest.json")));
const levels = batchesOf(manifest);
const keyOfPatch = [new Map(), new Map()];
for (const b of levels.coarse) keyOfPatch[0].set(b.patch, b);
for (const b of levels.fine) keyOfPatch[1].set(b.patch, b);

const boxes = [new Map(), new Map()];
function boxOf(level, patch) {
  if (!boxes[level].has(patch)) {
    const b = keyOfPatch[level].get(patch);
    const file = readFileSync(join(PACKAGE, b.entry.file));
    const arrays = arraysOf(b.entry, file.buffer.slice(file.byteOffset, file.byteOffset + file.length));
    const result = { origin: b.entry.origin, bounds: bounds(arrays.position) };
    if (level === 0) {   // what worker.js gives a coarse result
      const { planet_centre: centre, radius } = manifest.frames.world;
      const d = [0, 1, 2].map((a) => manifest.patches[patch].centre[a] - centre[a]), l = Math.hypot(...d);
      result.reach = reachOf(arrays.position, b.entry.origin, centre, radius, d.map((x) => x / l));
    }
    boxes[level].set(patch, result);
  }
  return boxes[level].get(patch);
}

function select(pose) {
  const frame = poseFrame(pose, newFrame());
  const eye = frame.eye;
  const queue = [], slot = [new Map(), new Map()], shown = [new Map(), new Map()];
  const hooks = {
    request(level, patch) { queue.push([level, patch]); },
    upload(level, k, patch) { slot[level].set(k, patch); },
    show(level, k, visible) { shown[level].set(k, visible); },
  };
  const stream = createStream(manifest.patches, { radius: RADIUS, centre: CENTRE, coarseSlots: COARSE_SLOTS }, hooks);
  stream.tick(eye, true);
  // The still page of scene.js: each finished request is applied at once (`receive(..., now = true)`).
  for (let n = 0; queue.length && n < 100000; n++) {
    const [level, patch] = queue.shift();
    stream.receive(level, patch, boxOf(level, patch), true);
  }
  if (!stream.complete()) throw new Error(`stream not complete at ${pose.name}`);
  const picked = (level) => [...shown[level]].filter(([, v]) => v).map(([k]) => keyOfPatch[level].get(slot[level].get(k)).key).sort();
  // The horizon rule of scene.js update.
  const height = heightOf(eye), r = RADIUS + height;
  const d = [0, 1, 2].map((a) => (eye[a] - CENTRE[a]) / r);
  const angle = Math.acos(Math.min(1, RADIUS / r));
  const planet = levels.planet
    .filter((b) => b.entry.normal[0] * d[0] + b.entry.normal[1] * d[1] + b.entry.normal[2] * d[2] >= Math.cos(angle + b.entry.horizon))
    .map((b) => b.key).sort();
  return {
    eye: Array.from(eye), height,
    ground: levels.ground.map((b) => b.key), planet, local: levels.local.map((b) => b.key).sort(),
    coarse: picked(0), fine: picked(1),
  };
}

const out = {};
const aimed = opt("--aimed") ? JSON.parse(readFileSync(opt("--aimed"), "utf8")) : null;
for (const pose of aimed ? aimed.map((a) => ({ ...a.pose, name: a.name })) : POSES) out[pose.name] = select(pose);
process.stdout.write(JSON.stringify(out));
