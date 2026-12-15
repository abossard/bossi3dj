// Reader test of the SYNTH-BORG city package (project/city-package/proof/PACKAGE.md).
//
//   node --test three/scenes/synth_borg/tests/city_package.test.mjs
//   CITY_PACKAGE=<folder> node --test three/scenes/synth_borg/tests/city_package.test.mjs
//
// Loads every file of the package, checks its SHA-256 and the shape of each array, and compares the
// counts and IDs with the numbers that the generators report: the report of the package command
// (manifest.report) and the independent run of generator_map.py (generator-map/traces/run-1.json).
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const SCENE = join(dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = join(SCENE, "../../..");
const DIR = process.env.CITY_PACKAGE ?? join(SCENE, "project/city-package/artifacts/package");
const MAP = join(SCENE, "project/generator-map/traces/run-1.json");
const TYPES = { f32: Float32Array, f64: Float64Array, i16: Int16Array, i8: Int8Array, u8: Uint8Array, u32: Uint32Array, i32: Int32Array };

const sha = (buffer) => createHash("sha256").update(buffer).digest("hex");
const manifestBytes = readFileSync(join(DIR, "manifest.json"));
const manifest = JSON.parse(manifestBytes);
const report = manifest.report;

// Read a .bin file: check the file hash and each array, return typed arrays by name.
function readBin(entry) {
  const buffer = readFileSync(join(DIR, entry.file));
  assert.equal(buffer.length, entry.bytes, `${entry.file}: bytes`);
  assert.equal(sha(buffer), entry.sha256, `${entry.file}: sha256`);
  const arrays = {};
  for (const a of entry.arrays) {
    const Type = TYPES[a.dtype];
    assert.ok(Type, `${entry.file} ${a.name}: dtype ${a.dtype}`);
    assert.equal(a.offset % 16, 0, `${entry.file} ${a.name}: offset is not aligned`);
    const count = a.shape.reduce((x, y) => x * y, 1);
    assert.equal(count * Type.BYTES_PER_ELEMENT, a.bytes, `${entry.file} ${a.name}: shape and bytes differ`);
    assert.ok(a.offset + a.bytes <= buffer.length, `${entry.file} ${a.name}: outside the file`);
    arrays[a.name] = new Type(buffer.buffer, buffer.byteOffset + a.offset, count);
    arrays[a.name].shape = a.shape;
  }
  return arrays;
}

function readJson(entry) {
  const buffer = readFileSync(join(DIR, entry.file));
  assert.equal(sha(buffer), entry.sha256, `${entry.file}: sha256`);
  return JSON.parse(buffer);
}

// generator-map: the independent run of all builders (generator_map.py).
const map = JSON.parse(readFileSync(MAP));
const row = (module, prefix) => {
  const r = map.rows.find((x) => x.module === module && x.function.startsWith(prefix) && x.status === "ran");
  assert.ok(r, `generator-map row ${module}.${prefix}`);
  return Object.fromEntries(r.arrays.map((s) => { const [name, shape] = s.split(" "); return [name, Number(shape.split("x")[0])]; }));
};

const idsOf = (bytes) => new TextDecoder().decode(bytes).split("\n");
const digest = (ids) => sha(Buffer.from([...ids].sort().join("\n")));

function familyOf(level, name) {
  if (level === "planet") return name.split(".")[0].toLowerCase();
  if (level === "local") return name === "Rim" ? "rim" : "static";
  if (level !== "instance") return level;
  const head = name.split(".")[0];
  if (["car", "ground", "transit", "freight"].includes(head)) return "instance_vehicle";
  if (head === "Traveller") return name === "Traveller.transfer" ? "instance_traveller" : "instance_commuter";
  return "instance_" + head.toLowerCase().replace(/ /g, "_");
}

// One pass over all batch files.
const totals = {};
const familyIds = {};
const fineIds = new Map();
const coarseIds = new Map();
const problems = [];
let batchFiles = 0;
for (const [key, entry] of Object.entries(manifest.batches)) {
  const a = readBin(entry);
  batchFiles += 1;
  const V = a.position.length / 3;
  const P = a.sides.length;
  const C = a.corners.length;
  const c = entry.counts;
  const where = `${key}`;
  const check = (ok, what) => { if (!ok) problems.push(`${where}: ${what}`); };
  check(V === c.vertices && P === c.polygons && C === c.corners, "counts differ from the entry");
  let sum = 0;
  for (let i = 0; i < P; i++) sum += a.sides[i];
  check(sum === C, "the sum of sides is not the corner count");
  let max = 0;
  for (let i = 0; i < C; i++) if (a.corners[i] > max) max = a.corners[i];
  check(max < V, "a corner names a vertex outside the batch");
  const ids = idsOf(a.id_text);
  check(ids.length - 1 === c.ids, "ID table length");
  let top = 0;
  for (let i = 0; i < P; i++) if (a.polygon_id[i] > top) top = a.polygon_id[i];
  check(top < ids.length, "polygon_id outside the ID table");
  let mat = 0;
  for (let i = 0; i < P; i++) if (a.material[i] > mat) mat = a.material[i];
  check(mat < entry.materials.length, "material outside the slot list");
  if (entry.shading === "flat") check(a.face_normal?.length === P * 3 && !a.normal, "flat batch needs face_normal");
  else check(a.normal?.length === C * 3 && !a.face_normal, "smooth batch needs a corner normal");
  if (a.uv) check(a.uv.length === C * 2, "uv is not one pair for each corner");
  if (entry.lens === "array") check(a.lens?.length === C * 2, "lens is not one pair for each corner");
  if (a.socket_kind) {
    const S = a.socket_kind.length;
    check(a.socket_position.length === S * 3 && a.socket_axis.length === S * 3 && a.socket_polygon.length === S, "socket arrays");
    check(S === c.sockets, "socket count");
    for (let i = 0; i < S; i++) if (a.socket_polygon[i] >= P) { check(false, "socket polygon outside the batch"); break; }
  }
  if (entry.survey_origin) check(a.survey?.length === V * 3, "static batch needs survey positions");
  const family = familyOf(entry.level, entry.name);
  const t = (totals[family] ??= { batches: 0, vertices: 0, polygons: 0, ids: 0 });
  t.batches += 1; t.vertices += V; t.polygons += P; t.ids += ids.length - 1;
  (familyIds[family] ??= []).push(...ids.slice(1));
  const patchKey = key.split("/")[1];
  if (entry.level === "fine") fineIds.set(patchKey, new Set(ids.slice(1)));
  if (entry.level === "coarse") coarseIds.set(patchKey, ids.slice(1));
}

test("every batch file has its hash, its arrays and consistent counts", () => {
  assert.equal(batchFiles, Object.keys(manifest.batches).length);
  assert.deepEqual(problems, []);
});

test("all 600 patches are in the package, each with an address", () => {
  assert.equal(manifest.patches.length, row("precinct", "patches()").addresses);
  const listed = new Map(manifest.patches.map((p) => [p.key, p]));
  for (const level of ["fine", "coarse"]) {
    const keys = manifest.levels[level].map((k) => k.split("/")[1]);
    assert.deepEqual(keys, manifest.patches.filter((p) => p[level]).map((p) => p.key), `${level}: one batch for each patch with geometry`);
    for (const k of keys) assert.deepEqual(manifest.batches[`${level}/${k}`].patch, listed.get(k).address);
  }
});

test("batch, vertex, polygon and ID counts equal the generator report of each family", () => {
  for (const [family, want] of Object.entries(report.families)) {
    if (!("vertices" in want)) continue;
    const got = totals[family];
    assert.ok(got, `${family}: no batches`);
    for (const k of ["batches", "vertices", "polygons", "ids"]) if (k in want) assert.equal(got[k], want[k], `${family} ${k}`);
  }
});

test("the IDs of each family equal the generator IDs (digest of the sorted list, count of distinct IDs)", () => {
  for (const [family, want] of Object.entries(report.ids_digest)) {
    assert.equal(digest(familyIds[family]), want, `${family}`);
    assert.equal(new Set(familyIds[family]).size, report.ids_distinct[family], `${family} distinct`);
  }
});

test("the fine and the coarse form of a parcel keep one ID", () => {
  let shared = 0, coarse = 0;
  for (const [key, ids] of coarseIds) {
    const fine = fineIds.get(key) ?? new Set();
    for (const id of ids) { coarse += 1; if (fine.has(id)) shared += 1; }
  }
  assert.equal(coarse, report.fine_coarse.coarse_ids);
  assert.equal(shared, report.fine_coarse.coarse_ids_in_fine_of_same_patch);
  assert.equal(shared, coarse, "each coarse parcel ID is a fine ID of the same patch");
});

test("the generator sources are the sources of the generator-map run", () => {
  const files = Object.entries(manifest.sources.files).filter(([k]) => k.endsWith(".py")).sort(([a], [b]) => (a < b ? -1 : 1));
  assert.equal(sha(Buffer.from(files.map(([, v]) => v).join(""))), map.summary.source_digest);
});

test("counts equal the generator-map run", () => {
  const cases = [
    ["globe", ["globe", "build(raw)"]],
    ["motorway", ["motorway", "build(raw)"]],
    ["landings", ["lower_links", "build(raw)"]],
    ["coarse", ["midrise", "build(raw, address)"]],
    ["fine", ["neighbourhood", "district(raw, address)"]],
  ];
  for (const [family, [module, fn]] of cases) {
    const r = row(module, fn);
    assert.equal(totals[family].batches, r.batches, `${family} batches`);
    assert.equal(totals[family].vertices, r.vertices, `${family} vertices`);
    assert.equal(totals[family].polygons, r.sides, `${family} polygons`);
    assert.equal(totals[family].ids, r.ids, `${family} ids`);
  }
  const terraces = row("terraces", "build(raw) with upper_build");
  assert.equal(totals.terraces.batches + totals.upper.batches, terraces.batches);
  assert.equal(totals.terraces.vertices + totals.upper.vertices, terraces.vertices);
  assert.equal(totals.terraces.polygons + totals.upper.polygons, terraces.sides);
  assert.equal(totals.terraces.ids + totals.upper.ids, terraces.ids);
  const rim = row("seam", "build(WORLD)");
  assert.deepEqual([totals.rim.vertices, totals.rim.polygons, totals.rim.ids], [rim.vertices, rim.sides, rim.ids]);
  const braced = row("supports", "brace(");
  assert.deepEqual([totals.static.batches, totals.static.vertices, totals.static.polygons], [braced.batches, braced.vertices, braced.sides]);
  const lots = map.rows.find((x) => x.module === "architecture" && x.function === "districts()").arrays[0];
  assert.equal(totals.static.ids, Number(lots.split(" ")[1]), "one ID for each lot of architecture.districts()");
  const skin = row("substrate", "skin()");
  assert.deepEqual([totals.ground.vertices, totals.ground.polygons], [skin.vertices, skin.quads]);
  const cabin = row("exchange", "lift_cabin()");
  assert.deepEqual([totals.instance_lift_cage.vertices, totals.instance_lift_cage.polygons], [cabin.vertices, cabin.sides]);
  const commuters = row("exchange", "commuter(0..6)");
  assert.deepEqual([totals.instance_commuter.batches, totals.instance_commuter.vertices, totals.instance_commuter.polygons],
    [commuters.batches, commuters.vertices, commuters.sides]);
  const fleet = row("vehicles", "vehicle(kind, detail)");
  assert.deepEqual([totals.instance_vehicle.batches, totals.instance_vehicle.vertices, totals.instance_vehicle.polygons],
    [fleet.batches, fleet.vertices, fleet.sides]);
});

test("lamp runs, posts, fixtures and sockets", () => {
  const runs = readBin(manifest.lights.runs);
  const R = runs.power.length;
  assert.equal(R, row("section", "guides()").edges);
  assert.equal(runs.centre.length, R * 3);
  assert.equal(runs.world.length, R * 3);
  const runIds = idsOf(runs.id_text);
  assert.equal(runIds.length, R);
  assert.equal(new Set(runIds).size, R, "run IDs are unique");
  const posts = readBin(manifest.lights.posts);
  const N = posts.watts.length;
  assert.equal(N, row("roofscape", "lamps()").points);
  assert.equal(posts.position.length, N * 3);
  assert.equal(new Set(idsOf(posts.id_text)).size, N);
  const fixtures = readJson(manifest.lights.fixtures);
  assert.equal(fixtures.length, report.families.lights.fixtures);
  assert.equal(new Set(fixtures.map((f) => f.id)).size, fixtures.length, "fixture IDs are unique");
  for (const f of fixtures) {
    assert.ok(f.placed === "runtime" || (f.direction && Math.abs(Math.hypot(...f.direction) - 1) < 1e-9), `${f.id} direction`);
  }
  assert.equal(fixtures.filter((f) => f.placed === "runtime").length, report.families.lights.runtime_fixtures);
});

test("emission table: rows for the fine, coarse and planet levels, a footprint for each planet batch", () => {
  const e = readBin(manifest.lights.emission);
  const rows = e.row_area.length;
  assert.equal(rows, report.families.emission.rows);
  assert.equal(idsOf(e.id_text).length, rows);
  assert.equal(e.row_centre.length, rows * 3);
  assert.equal(e.cell_area.length / 3, report.families.emission.cells);
  assert.equal(e.footprint_pixels.length, manifest.levels.planet.length);
  for (const [i, level] of e.row_level.entries()) assert.ok(level < 3, `row ${i} level`);
  for (const [k, n] of Object.entries(report.emission_rows)) {
    assert.equal(e.row_level.filter((x) => x === manifest.lights.emission.levels.indexOf(k)).length, n, k);
  }
});

test("far lights, maps, section, materials and controls", () => {
  const orbital = readBin(manifest.far.orbital).pixels;
  assert.deepEqual(orbital.shape, [1024, 2048, 4]);
  const bounce = readBin(manifest.far.bounce).pixels;
  assert.deepEqual(bounce.shape, [1536, 2304, 4]);
  const want = { windows: [2048, 2048], lens: [512, 512], cloud: [1024, 1024], rooms: [1024, 2048], alloy: [1536, 1536],
    paving: [1536, 1536], plates: [1536, 1536], water: [1536, 1536], service: [1536, 1536], relief: [512, 1024],
    network: [2048, 4096], survey: [768, 768], guide: [2048, 2048], night_blocks: [1024, 1024] };
  assert.deepEqual(Object.keys(manifest.maps).sort(), Object.keys(want).sort());
  for (const [name, entry] of Object.entries(manifest.maps)) {
    assert.deepEqual(readBin(entry).pixels.shape, [...want[name], 4], name);
    assert.ok(entry.blender_bits === 8 || (name === "night_blocks" && entry.blender_bits === null), `${name} bit depth`);
  }
  const section = readJson(manifest.section);
  const volumes = row("section", "sections()");
  assert.equal(section.volumes.id.length, volumes.boxes);
  assert.equal(section.cells.length, volumes.cells);
  assert.equal(new Set(section.volumes.id).size, report.families.section.distinct_ids, "distinct volume IDs");
  const recipes = readJson(manifest.materials);
  assert.equal(Object.keys(recipes.shell).length, 18);
  assert.equal(Object.keys(recipes.lamp).length, 15);
  const controls = readJson(manifest.controls);
  const contract = JSON.parse(readFileSync(join(ROOT, "osc/contract.json"))).controls
    .filter((r) => (r.blender?.scenes ?? []).includes("borg"));
  assert.deepEqual(controls.rows.map((r) => r.address), contract.map((r) => r.address));
  assert.equal(controls.rows.length, 25);
  for (const key of ["events", "traffic", "catalog"]) assert.equal(manifest[key], null, `${key} is reserved`);
});
