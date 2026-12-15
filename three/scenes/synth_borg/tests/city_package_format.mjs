// Measure two file formats and the renderer form of one fine patch of the city package (PACKAGE.md section 12).
//
//   node three/scenes/synth_borg/tests/city_package_format.mjs [--package DIR] [--runs 15] [--out FILE]
//
// Candidate A: the raw .bin of the batch. Candidate B: the same bytes, deflated (zlib level 6).
// Load: read the file (and inflate B), make the typed arrays, read each byte once (a GPU upload reads them all).
// Renderer form: triangles as a fan from corner 0, one vertex for each corner (position, normal, uv, ID).
// Each sample runs in a new Node process. Time is wall time; memory is the growth of rss and of array buffers.
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync, statSync } from "node:fs";
import { deflateSync, inflateSync } from "node:zlib";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const SCENE = join(dirname(fileURLToPath(import.meta.url)), "..");
const args = process.argv.slice(2);
const option = (name, fallback) => (args.includes(name) ? args[args.indexOf(name) + 1] : fallback);
const DIR = option("--package", join(SCENE, "project/city-package/artifacts/package"));
const RUNS = Number(option("--runs", 15));
const TYPES = { f32: Float32Array, f64: Float64Array, i16: Int16Array, i8: Int8Array, u8: Uint8Array, u32: Uint32Array };

function views(buffer, entry) {
  const out = {};
  for (const a of entry.arrays) {
    const Type = TYPES[a.dtype];
    out[a.name] = new Type(buffer.buffer, buffer.byteOffset + a.offset, a.bytes / Type.BYTES_PER_ELEMENT);
  }
  return out;
}

function touch(arrays) {
  let s = 0;
  for (const a of Object.values(arrays)) {
    const bytes = new Uint8Array(a.buffer, a.byteOffset, a.byteLength);
    for (let i = 0; i < bytes.length; i += 64) s += bytes[i];
  }
  return s;
}

// Triangles and one vertex for each corner.
function rendererForm(a) {
  const P = a.sides.length;
  const C = a.corners.length;
  let T = 0;
  for (let p = 0; p < P; p++) T += a.sides[p] - 2;
  const index = new Uint32Array(T * 3);
  const position = new Float32Array(C * 3);
  const normal = a.normal ? a.normal : new Int16Array(C * 3);
  const id = new Uint32Array(C);
  let corner = 0, t = 0;
  for (let p = 0; p < P; p++) {
    const n = a.sides[p];
    for (let k = 1; k < n - 1; k++) {
      index[t++] = corner; index[t++] = corner + k; index[t++] = corner + k + 1;
    }
    for (let k = 0; k < n; k++) {
      const c = corner + k;
      const v = a.corners[c] * 3;
      position[c * 3] = a.position[v]; position[c * 3 + 1] = a.position[v + 1]; position[c * 3 + 2] = a.position[v + 2];
      if (!a.normal) { normal[c * 3] = a.face_normal[p * 3]; normal[c * 3 + 1] = a.face_normal[p * 3 + 1]; normal[c * 3 + 2] = a.face_normal[p * 3 + 2]; }
      id[c] = a.polygon_id[p];
    }
    corner += n;
  }
  return { index, position, normal, uv: a.uv, id, triangles: T, vertices: C };
}

if (args[0] === "--sample") {
  const [, mode, file, entryFile, repeat] = args;
  const entry = JSON.parse(readFileSync(entryFile));
  globalThis.gc?.();
  const before = process.memoryUsage();
  const t0 = process.hrtime.bigint();
  let buffer = readFileSync(file);
  if (mode === "B") buffer = inflateSync(buffer);
  const arrays = views(buffer, entry);
  const sum = touch(arrays);
  const t1 = process.hrtime.bigint();
  const loaded = process.memoryUsage();
  const form = [];
  for (let i = 0; i < Number(repeat); i++) {
    const s = process.hrtime.bigint();
    const r = rendererForm(arrays);
    form.push(Number(process.hrtime.bigint() - s) / 1e6);
    if (i === 0) form.result = r;
  }
  const after = process.memoryUsage();
  process.stdout.write(JSON.stringify({
    load_ms: Number(t1 - t0) / 1e6, sum,
    load_rss_mb: (loaded.rss - before.rss) / 2 ** 20, load_buffers_mb: (loaded.arrayBuffers - before.arrayBuffers) / 2 ** 20,
    form_first_ms: form[0], form_warm_ms: form.slice(1).sort((x, y) => x - y)[Math.floor((form.length - 1) / 2)],
    form_buffers_mb: (after.arrayBuffers - loaded.arrayBuffers) / 2 ** 20,
    triangles: form.result.triangles, vertices: form.result.vertices,
  }));
  process.exit(0);
}

const manifest = JSON.parse(readFileSync(join(DIR, "manifest.json")));
const fine = manifest.levels.fine.map((k) => manifest.batches[k]);
const largest = fine.reduce((a, b) => (b.bytes > a.bytes ? b : a));
const median = fine.map((b) => b).sort((a, b) => a.bytes - b.bytes)[Math.floor(fine.length / 2)];
const work = join(SCENE, "project/city-package/artifacts/format");
mkdirSync(work, { recursive: true });
const result = { runs: RUNS, node: process.version, patches: {} };
for (const [label, entry] of [["largest", largest], ["median", median]]) {
  const raw = join(DIR, entry.file);
  const deflated = join(work, `${label}.bin.deflate`);
  const t0 = process.hrtime.bigint();
  writeFileSync(deflated, deflateSync(readFileSync(raw), { level: 6 }));
  const deflateMs = Number(process.hrtime.bigint() - t0) / 1e6;
  const entryFile = join(work, `${label}.entry.json`);
  writeFileSync(entryFile, JSON.stringify(entry));
  const row = { key: `fine/${entry.name}`, file: entry.file, counts: entry.counts, deflate_ms: deflateMs,
    bytes: { A: statSync(raw).size, B: statSync(deflated).size } };
  for (const mode of ["A", "B"]) {
    const samples = [];
    for (let i = 0; i < RUNS; i++) {
      const p = spawnSync(process.execPath, ["--expose-gc", fileURLToPath(import.meta.url), "--sample", mode,
        mode === "A" ? raw : deflated, entryFile, "11"], { encoding: "utf8" });
      if (p.status !== 0) throw new Error(p.stderr);
      samples.push(JSON.parse(p.stdout));
    }
    const pick = (k) => samples.map((s) => s[k]).sort((x, y) => x - y);
    const stat = (k) => { const v = pick(k); return { median: v[Math.floor(v.length / 2)], p90: v[Math.floor(v.length * .9)], min: v[0], max: v.at(-1) }; };
    row[mode] = { load_ms: stat("load_ms"), load_rss_mb: stat("load_rss_mb"), load_buffers_mb: stat("load_buffers_mb"),
      form_first_ms: stat("form_first_ms"), form_warm_ms: stat("form_warm_ms"), form_buffers_mb: stat("form_buffers_mb"),
      triangles: samples[0].triangles, vertices: samples[0].vertices };
  }
  result.patches[label] = row;
}
const text = JSON.stringify(result, null, 1);
if (option("--out")) writeFileSync(option("--out"), text);
console.log(text);
