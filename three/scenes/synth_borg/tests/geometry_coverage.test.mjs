// Item geometry-coverage: the reach of the coarse form (form.js reachOf, stream.js WIDE).
//   node --test three/scenes/synth_borg/tests/geometry_coverage.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { reachOf } from "../form.js";
import { arraysOf, batchesOf } from "../package.js";
import { WIDE } from "../stream.js";

const DIR = process.env.CITY_PACKAGE ?? join(dirname(fileURLToPath(import.meta.url)), "../project/city-package/artifacts/package");
const manifest = JSON.parse(readFileSync(join(DIR, "manifest.json")));

test("coarse reach: every coarse patch of the package is over the horizon by at most WIDE, and at least 0.13", () => {
  const world = manifest.frames.world;
  let widest = 0;
  for (const b of batchesOf(manifest).coarse) {
    const file = readFileSync(join(DIR, b.entry.file));
    const arrays = arraysOf(b.entry, file.buffer.slice(file.byteOffset, file.byteOffset + file.length));
    const d = manifest.patches[b.patch].centre.map((x, a) => x - world.planet_centre[a]), l = Math.hypot(...d);
    const reach = reachOf(arrays.position, b.entry.origin, world.planet_centre, world.radius, d.map((x) => x / l));
    assert.ok(reach >= 0.13 && reach <= WIDE, `${b.key}: reach ${reach}`);
    widest = Math.max(widest, reach);
  }
  console.log(`widest coarse reach ${widest.toFixed(4)} rad, WIDE ${WIDE}`);
});
