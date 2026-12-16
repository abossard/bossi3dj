// How many coarse patches does the streaming rule want at a height? The orbit pose of frame.js POSES, raised or lowered,
// on the real package, with room for all patches (so no slot count cuts the answer). Compare it with COARSE_SLOTS of scene.js.
//
//   node three/scenes/synth_borg/tools/geometry_coverage_slots.mjs [--package DIR]
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const HERE = new URL(".", import.meta.url).pathname;
const SCENE = resolve(HERE, "..");
const PACKAGE = resolve(args.includes("--package") ? args[args.indexOf("--package") + 1] : join(SCENE, "project/city-package/artifacts/package"));
const load = (name) => import(pathToFileURL(join(SCENE, name)).href);
const { POSES, CENTRE, RADIUS, newFrame, poseFrame } = await load("frame.js");
const { createStream } = await load("stream.js");
const { arraysOf, batchesOf } = await load("package.js");
const { bounds, reachOf } = await load("form.js");

const manifest = JSON.parse(readFileSync(join(PACKAGE, "manifest.json")));
const coarse = new Map(batchesOf(manifest).coarse.map((b) => [b.patch, b]));
const results = new Map();
function result(patch) {
  if (!results.has(patch)) {
    const b = coarse.get(patch), file = readFileSync(join(PACKAGE, b.entry.file));
    const arrays = arraysOf(b.entry, file.buffer.slice(file.byteOffset, file.byteOffset + file.length));
    const world = manifest.frames.world, d = manifest.patches[patch].centre.map((x, k) => x - world.planet_centre[k]), l = Math.hypot(...d);
    results.set(patch, { origin: b.entry.origin, bounds: bounds(arrays.position), reach: reachOf(arrays.position, b.entry.origin, world.planet_centre, world.radius, d.map((x) => x / l)) });
  }
  return results.get(patch);
}

const orbit = POSES.find((p) => p.name === "orbit");
for (const height of [4, 535, 3750, 18992, 30000, 40000, 50000, 80000, 180000]) {
  const queue = [], hooks = { request(level, patch) { queue.push([level, patch]); }, upload() {}, show() {} };
  const stream = createStream(manifest.patches, { radius: RADIUS, centre: CENTRE, coarseSlots: manifest.patches.length }, hooks);
  stream.tick(poseFrame({ ...orbit, height }, newFrame()).eye, true);
  while (queue.length) {
    const [level, patch] = queue.shift();
    stream.receive(level, patch, level === 0 ? result(patch) : { origin: [0, 0, 0], bounds: { lo: [0, 0, 0], hi: [0, 0, 0] } }, true);
  }
  console.log(JSON.stringify({ height, wantedCoarse: stream.want[0].reduce((a, b) => a + b, 0) }));
}
