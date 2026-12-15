// Prove the JavaScript simulation (sim/) against the Python Fabric (project/simulation-core/proof/TRACE.md).
//
//   node three/scenes/synth_borg/tools/sim_check.mjs [--label run-1] [--seed 1] [--seconds 180]
//
// 1. Runs tools/sim_trace.py: the reference trace of Fabric, one advance(1/30) for each step.
// 2. Runs the port in Node the same way and writes its trace in the same format.
// 3. Compares the two traces: same event order, positions within 1 cm.
// 4. Runs the port at 30, 60 and 120 picture updates each second and compares the interpolated vehicle
//    positions with the reference rows interpolated at the same picture time, and the rates with each other
//    at the times that they share (multiples of 1/30 s for all three, of 1/60 s for 60 and 120).
// Writes project/simulation-core/traces/<label>/{reference,port,report.json}. Exit code 1 when a check fails.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { Fabric, STEP } from "../sim/fabric.js";

const SCENE = join(dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = join(SCENE, "../../..");
const LIMIT = 0.01; // metres
const TIME_LIMIT = 1e-9; // seconds
const PAYLOAD_LIMIT = 1e-6;
const RATES = [30, 60, 120];

const { values: args } = parseArgs({ options: {
  label: { type: "string", default: "run-1" }, seed: { type: "string", default: "1" },
  seconds: { type: "string", default: "180" } } });
const seed = Number(args.seed), seconds = Number(args.seconds);
const out = join(SCENE, "project/simulation-core/traces", args.label);

// The defaults of the borg rows, as runtime.controls reads them (runtime.py:30-32).
function controls() {
  const rows = JSON.parse(readFileSync(join(ROOT, "osc/contract.json"))).controls;
  return Object.fromEntries(rows.filter((r) => (r.blender?.scenes ?? []).includes("borg"))
    .map((r) => [r.address.slice(4), r.default]));
}

function sorted(value) {
  if (Array.isArray(value)) return value.map(sorted);
  if (value && typeof value === "object")
    return Object.fromEntries(Object.keys(value).sort().map((k) => [k, sorted(value[k])]));
  return value;
}
const line = (value) => JSON.stringify(sorted(value)) + "\n";
const bytes = (array) => Buffer.from(array.buffer, array.byteOffset, array.byteLength);

function portTrace(dir, c) {
  mkdirSync(dir, { recursive: true });
  const f = new Fabric(seed);
  const steps = seconds * 30;
  const count = f.traffic.vehicles.length, flocks = f.flocks.length;
  const lines = [];
  f.subscribe("*", (e) => lines.push(line({ kind: e.kind, location: e.location, payload: e.payload, source: e.source,
    tick: f.ticks, time: e.time })));
  const vehicles = new Float64Array((steps + 1) * count * 3);
  const heads = new Float64Array((steps + 1) * flocks * 3);
  const swarm = new Float32Array((seconds + 1) * f.swarm.length);
  const sample = (r) => {
    f.sample(vehicles.subarray(r * count * 3, (r + 1) * count * 3));
    for (let i = 0; i < flocks; i++)
      for (let k = 0; k < 3; k++) heads[(r * flocks + i) * 3 + k] = f.wake[(i * 100 + f.head) * 3 + k];
    if (r % 30 === 0) swarm.set(f.swarm, (r / 30) * f.swarm.length);
  };
  sample(0);
  for (let r = 1; r <= steps; r++) {
    f.advance(STEP, c);
    if (f.ticks !== r) throw new Error(`step ${r} made tick ${f.ticks}`);
    sample(r);
  }
  const header = { format: 1, writer: "javascript", seed, step: STEP, steps, seconds, vehicles: count, flocks,
    controls: c, events: lines.length, files: { "vehicles.f64": [steps + 1, count, 3], "flocks.f64": [steps + 1, flocks, 3],
      "swarm.f32": [seconds + 1, flocks, 128, 3] } };
  writeFileSync(join(dir, "header.json"), line(header));
  writeFileSync(join(dir, "events.jsonl"), lines.join(""));
  writeFileSync(join(dir, "vehicles.f64"), bytes(vehicles));
  writeFileSync(join(dir, "flocks.f64"), bytes(heads));
  writeFileSync(join(dir, "swarm.f32"), bytes(swarm));
}

function read(dir) {
  const buffer = (name, Type) => {
    const b = readFileSync(join(dir, name));
    return new Type(b.buffer, b.byteOffset, b.byteLength / Type.BYTES_PER_ELEMENT);
  };
  const hashes = Object.fromEntries(readdirSync(dir).sort().map((name) =>
    [name, createHash("sha256").update(readFileSync(join(dir, name))).digest("hex")]));
  return { header: JSON.parse(readFileSync(join(dir, "header.json"))),
    events: readFileSync(join(dir, "events.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)),
    vehicles: buffer("vehicles.f64", Float64Array), flocks: buffer("flocks.f64", Float64Array),
    swarm: buffer("swarm.f32", Float32Array), hashes };
}

// Largest point distance between two position arrays of rows of `width` points; first row over the limit.
function positions(a, b, width) {
  let max = 0, at = -1, first = -1;
  if (a.length !== b.length) return { same_shape: false };
  for (let k = 0; k < a.length; k += 3) {
    const d = Math.hypot(a[k] - b[k], a[k + 1] - b[k + 1], a[k + 2] - b[k + 2]);
    if (d > max) { max = d; at = k / 3; }
    if (d > LIMIT && first < 0) first = Math.floor(k / 3 / width);
  }
  return { same_shape: true, max_m: max, max_row: at < 0 ? null : Math.floor(at / width),
    max_item: at < 0 ? null : at % width, first_row_over_limit: first < 0 ? null : first, pass: first < 0 };
}

// Payload values: same strings, booleans, keys and list shapes; numbers within PAYLOAD_LIMIT.
function payloadDiff(a, b, path = "") {
  if (typeof a === "number" && typeof b === "number") return { max: Math.abs(a - b), path };
  if (Array.isArray(a) && Array.isArray(b) && a.length === b.length) {
    let worst = { max: 0, path };
    a.forEach((v, k) => { const d = payloadDiff(v, b[k], `${path}[${k}]`); if (d.max > worst.max || d.max === Infinity) worst = d; });
    return worst;
  }
  if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
    const keys = Object.keys(a).sort();
    if (keys.join() !== Object.keys(b).sort().join()) return { max: Infinity, path: `${path} keys` };
    let worst = { max: 0, path };
    for (const k of keys) { const d = payloadDiff(a[k], b[k], `${path}.${k}`); if (d.max > worst.max) worst = d; }
    return worst;
  }
  return { max: a === b ? 0 : Infinity, path };
}

function compareEvents(ref, port) {
  let location = 0, time = 0, payload = { max: 0 }, first = null;
  const n = Math.min(ref.length, port.length);
  for (let i = 0; i < n && !first; i++) {
    const a = ref[i], b = port[i];
    const dl = Math.hypot(...a.location.map((v, k) => v - b.location[k]));
    const dt = Math.abs(a.time - b.time);
    const dp = payloadDiff(a.payload, b.payload);
    location = Math.max(location, dl);
    time = Math.max(time, dt);
    if (dp.max > payload.max) payload = { max: dp.max, path: dp.path, index: i };
    if (a.kind !== b.kind || a.source !== b.source || a.tick !== b.tick || dt > TIME_LIMIT || dl > LIMIT
        || dp.max > PAYLOAD_LIMIT)
      first = { index: i, reference: a, port: b };
  }
  const kinds = {};
  for (const e of ref) kinds[e.kind] = (kinds[e.kind] ?? 0) + 1;
  return { reference_count: ref.length, port_count: port.length, kinds, max_location_m: location, max_time_s: time,
    max_payload: payload, first_difference: first, pass: !first && ref.length === port.length };
}

// The port at one picture rate: one advance(1/rate) for each picture, interpolated vehicle positions.
function pictures(rate, c, reference, count) {
  const f = new Fabric(seed);
  const frames = seconds * rate, width = count * 3;
  const atStep = new Float64Array((seconds * 30 + 1) * width); // pictures at multiples of 1/30 s
  const atHalf = rate >= 60 ? new Float64Array((seconds * 60 + 1) * width) : null; // multiples of 1/60 s
  let max = 0, worst = null, over = 0;
  const pos = new Float64Array(width);
  atStep.set(f.vehiclePositions(pos), 0);
  atHalf?.set(pos, 0);
  for (let frame = 1; frame <= frames; frame++) {
    f.advance(1 / rate, c);
    f.vehiclePositions(pos);
    // Reference: rows n - 1 and n around the picture time, n = whole steps in it, as the port shows it.
    const u = frame / rate / STEP;
    const n = Math.floor(u + 1e-9), a = Math.max(0, u - n);
    const lo = Math.max(0, n - 1) * width, hi = n * width;
    for (let k = 0; k < width; k += 3) {
      let d2 = 0;
      for (let m = 0; m < 3; m++) {
        const e = reference[lo + k + m] + (reference[hi + k + m] - reference[lo + k + m]) * a;
        d2 += (pos[k + m] - e) ** 2;
      }
      const d = Math.sqrt(d2);
      if (d > LIMIT) over++;
      if (d > max) { max = d; worst = { frame, time_s: frame / rate, vehicle: k / 3 }; }
    }
    if ((frame * 30) % rate === 0) atStep.set(pos, (frame * 30 / rate) * width);
    if (atHalf && (frame * 60) % rate === 0) atHalf.set(pos, (frame * 60 / rate) * width);
  }
  return { rate, pictures: frames, max_m: max, worst, pictures_over_limit: over, pass: over === 0, atStep, atHalf };
}

function maxDifference(a, b) {
  let max = 0;
  for (let k = 0; k < a.length; k += 3) max = Math.max(max, Math.hypot(a[k] - b[k], a[k + 1] - b[k + 1], a[k + 2] - b[k + 2]));
  return max;
}

const c = controls();
mkdirSync(out, { recursive: true });
const started = Date.now();
const python = spawnSync(join(ROOT, ".venv/bin/python"),
  [join(SCENE, "tools/sim_trace.py"), join(out, "reference"), "--seed", String(seed), "--seconds", String(seconds)],
  { encoding: "utf8" });
if (python.status !== 0) {
  process.stderr.write(python.stderr);
  process.exit(2);
}
const referenceSeconds = (Date.now() - started) / 1000;
const portStarted = Date.now();
portTrace(join(out, "port"), c);
const portSeconds = (Date.now() - portStarted) / 1000;
const ref = read(join(out, "reference")), port = read(join(out, "port"));
const count = ref.header.vehicles;

const events = compareEvents(ref.events, port.events);
const vehicles = positions(ref.vehicles, port.vehicles, count);
const flocks = positions(ref.flocks, port.flocks, ref.header.flocks);
const swarm = positions(ref.swarm, port.swarm, ref.header.flocks * 128);
const runs = RATES.map((rate) => pictures(rate, c, ref.vehicles, count));
const cross = {
  "60_vs_30_m": maxDifference(runs[1].atStep, runs[0].atStep),
  "120_vs_30_m": maxDifference(runs[2].atStep, runs[0].atStep),
  "120_vs_60_m": maxDifference(runs[2].atHalf, runs[1].atHalf),
};
cross.pass = Object.values(cross).every((m) => m <= LIMIT);
const rates = runs.map(({ atStep, atHalf, ...rest }) => rest);
const checks = {
  "same event order": events.pass,
  "vehicle positions within 1 cm": vehicles.pass,
  "flock positions within 1 cm": flocks.pass,
  "swarm positions within 1 cm": swarm.pass,
  "interpolated positions within 1 cm at 30, 60, 120": rates.every((r) => r.pass) && cross.pass,
};
const report = { label: args.label, seed, seconds, steps: ref.header.steps, limit_m: LIMIT, node: process.version,
  date: new Date().toISOString(),
  git: spawnSync("git", ["rev-parse", "HEAD"], { cwd: ROOT, encoding: "utf8" }).stdout.trim(),
  seconds_reference: referenceSeconds, seconds_port: portSeconds,
  events, vehicles, flocks, swarm, rates, cross, checks, pass: Object.values(checks).every(Boolean),
  sha256: { reference: ref.hashes, port: port.hashes } };
writeFileSync(join(out, "report.json"), JSON.stringify(report, null, 1) + "\n");

const mm = (m) => `${(m * 1000).toPrecision(3)} mm`;
console.log(`simulation-core ${args.label}: seed ${seed}, ${seconds} s, ${ref.header.steps} steps, report ${join(out, "report.json")}`);
console.log(`events     reference ${events.reference_count}, port ${events.port_count}, ${JSON.stringify(events.kinds)}`);
console.log(`           largest location ${mm(events.max_location_m)}, time ${events.max_time_s} s, payload ${events.max_payload.max}` +
  (events.first_difference ? `, first difference at line ${events.first_difference.index}` : ""));
for (const [name, r] of Object.entries({ vehicles, flocks, swarm }))
  console.log(`${name.padEnd(10)} largest ${mm(r.max_m)} (row ${r.max_row}, item ${r.max_item}), first row over 1 cm: ${r.first_row_over_limit}`);
for (const r of rates)
  console.log(`pictures   ${r.rate}/s: ${r.pictures} pictures, largest ${mm(r.max_m)} against the reference, ${r.pictures_over_limit} over 1 cm`);
console.log(`rates      at 1/30 s: 60 vs 30 ${mm(cross["60_vs_30_m"])}, 120 vs 30 ${mm(cross["120_vs_30_m"])}; at 1/60 s: 120 vs 60 ${mm(cross["120_vs_60_m"])}`);
for (const [name, ok] of Object.entries(checks)) console.log(`${ok ? "PASS" : "FAIL"}  ${name}`);
for (const [side, hashes] of Object.entries(report.sha256))
  for (const [name, hash] of Object.entries(hashes)) console.log(`sha256 ${side}/${name} ${hash}`);
process.exit(report.pass ? 0 : 1);
