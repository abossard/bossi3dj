// Prove the JavaScript camera (sim/director.js) against the Python Director (project/director/proof/PROOF.md).
//
//   node three/scenes/synth_borg/tools/director_check.mjs [--label run-1] [--seed 1] [--seconds 180]
//
// 1. Runs tools/director_reference.py (plain Python): Fabric(seed) and Director(seed), one advance(1/30) and one
//    Director.frame(1/30) for each picture update, the contract defaults. Its vehicles.f64 and flocks.f64 must have
//    the SHA-256 of the accepted simulation-core trace. Also at 60 updates each second, on the held-view inputs
//    (tools/director_held.json), and with the wake as float64 (probe of the noise floor).
// 2. Runs the port (sim/fabric.js, sim/director.js) in Node the same way and writes its poses in the same form.
// 3. Compares each picture update: same view, eye within 1 cm, aim direction, field angle of the lens and roll
//    within 0.01 degree.
// 4. Counts the updates of each entry of SHOTS; projects the subject of each view (its trace position) into the
//    frame of 1920 x 1080; applies a full pulse every 5 s and compares the lens; tests each Ride eye against the
//    blocks of the city section of the accepted package.
// Writes {reference-*,port-*,report.json} into project/director/traces/<label>/. Exit code 1 when a check fails.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { Fabric } from "../sim/fabric.js";
import { Director, SHOTS, cityMarks } from "../sim/director.js";
import { project, unproject } from "../sim/survey.js";

const SCENE = join(dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = join(SCENE, "../../..");
const PACKAGE = join(SCENE, "project/city-package/artifacts/package");
const LIMIT_M = 0.01, LIMIT_DEG = 0.01;
const SIM_CORE = { // project/simulation-core/proof/PROOF.md, "Two runs give the same bytes"
  "vehicles.f64": "13d488076e8efab4ddf9ec1a1062b1974af083c3d192a155c1df226ca1d2e93a",
  "flocks.f64": "be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c" };
const WIDTH = 1920, HEIGHT = 1080, SENSOR = 36; // frame.js SENSOR, fit to the width
const PULSE_EVERY = 150, PULSE_HOLD = 15; // picture updates at 30 each second: every 5 s, music peak for 0.5 s
const PEAK = { beat: 1, bass: 1, level: 1 };

const { values: args } = parseArgs({ options: {
  label: { type: "string", default: "run-1" }, seed: { type: "string", default: "1" },
  seconds: { type: "string", default: "180" } } });
const seed = Number(args.seed), seconds = Number(args.seconds);
const out = join(SCENE, "project/director/traces", args.label);
const DEG = 180 / Math.PI;
const finite = (d) => (Number.isNaN(d) ? Infinity : d);
const sha = (data) => createHash("sha256").update(data).digest("hex");
const sorted = (v) => Array.isArray(v) ? v.map(sorted) : v && typeof v === "object"
  ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, sorted(v[k])])) : v;
const relative = (p) => p.slice(ROOT.length + 1);
const section = JSON.parse(readFileSync(join(PACKAGE, "section.json")));
const marks = cityMarks(section);
const held = JSON.parse(readFileSync(join(SCENE, "tools/director_held.json")));

function controls() { // runtime.controls (runtime.py:30-32), as tools/sim_trace.py
  const rows = JSON.parse(readFileSync(join(ROOT, "osc/contract.json"))).controls;
  return Object.fromEntries(rows.filter((r) => (r.blender?.scenes ?? []).includes("borg"))
    .map((r) => [r.address.slice(4), r.default]));
}

// ---- runs -------------------------------------------------------------------------------------------------------

const RUNS = [
  { name: "main", rate: 30, seconds, changes: [] },
  { name: "rate-60", rate: 60, seconds, changes: [] },
  { name: "held", rate: 30, seconds: 90, changes: held.changes },
];

function reference(run, wide = false) {
  const dir = join(out, `reference-${run.name}${wide ? "-wake64" : ""}`);
  const argv = [join(SCENE, "tools/director_reference.py"), dir, "--seed", String(seed), "--seconds",
    String(run.seconds), "--rate", String(run.rate)];
  if (run.changes.length) argv.push("--inputs", join(SCENE, "tools/director_held.json"));
  if (wide) argv.push("--wake-float64");
  const started = performance.now();
  const r = spawnSync(join(ROOT, ".venv/bin/python"), argv, { encoding: "utf8", cwd: ROOT });
  if (r.status !== 0) throw new Error(`director_reference.py failed:\n${r.stderr}`);
  const poses = JSON.parse(readFileSync(join(dir, "poses.json")));
  return { dir, poses, seconds: (performance.now() - started) / 1000,
    vehicles: new Float64Array(readFileSync(join(dir, "vehicles.f64")).buffer.slice(0)),
    flocks: new Float64Array(readFileSync(join(dir, "flocks.f64")).buffer.slice(0)),
    centre: new Float64Array(readFileSync(join(dir, "flock0.f64")).buffer.slice(0)) };
}

// The port, as the page runs it: fabric.advance(dt, c), then director.frame(dt, fabric, c). `pulse` adds a full
// pulse (cue "signal" at level 1 and the music peak) every PULSE_EVERY updates at 30 each second.
function port(run, pulse = false) {
  const c = controls(), base = { ...c };
  const pending = new Map(run.changes);
  const f = new Fabric(seed), d = new Director(seed, marks);
  const rows = [], extra = [], swarmShape = [];
  const started = performance.now();
  for (let n = 1; n <= run.seconds * run.rate; n++) {
    Object.assign(c, pending.get(n) ?? {}), Object.assign(base, pending.get(n) ?? {});
    if (pulse) {
      const k = (n - 1) % PULSE_EVERY - PULSE_EVERY / 2;
      Object.assign(c, k >= 0 && k < PULSE_HOLD ? PEAK : { beat: base.beat, bass: base.bass, level: base.level });
      if (k === 0) f.cue("signal", 1);
    }
    f.advance(1 / run.rate, c);
    const p = d.frame(1 / run.rate, f, c);
    let motes = null; // share of the 128 swarm points of flock 0 inside the frame, in the Swarm view
    if (d.which === 7) {
      motes = 0;
      for (let k = 0; k < 128; k++)
        motes += inFrame(p.eye, p.aim, p.lens, p.roll, project(f.swarm[k * 3], f.swarm[k * 3 + 1], f.swarm[k * 3 + 2])) <= 1;
      motes /= 128;
      // Where the flock lies: depth of its centre along the view, and the length of its wake (cause of the Swarm line).
      const centre = [0, 1, 2].map((a) => { let m = 0; for (let k = 0; k < 128; k++) m += f.swarm[k * 3 + a]; return m / 128; });
      const view = unit(sub(p.aim, p.eye));
      let trail = 0;
      for (let k = 1; k < 100; k++) {
        const a = ((f.head - k + 100) % 100) * 3, b = ((f.head - k + 101) % 100) * 3;
        trail += Math.hypot(f.wake[a] - f.wake[b], f.wake[a + 1] - f.wake[b + 1], f.wake[a + 2] - f.wake[b + 2]);
      }
      swarmShape.push({ depth: dot(sub(project(...centre), p.eye), view), trail });
    }
    rows.push([n / run.rate, f.ticks, d.which, ...p.eye, ...p.aim, p.lens, p.roll]);
    extra.push({ motes, mode: d.mode, rider: Math.trunc(c.rider ?? 0), pulse: pulse && (n - 1) % PULSE_EVERY === PULSE_EVERY / 2,
      shock: f.shock, flash: f.flash });
  }
  const time = (performance.now() - started) / 1000;
  const sources = Object.fromEntries(["sim/director.js", "sim/survey.js", "sim/fabric.js", "sim/traffic.js",
    "sim/python.js"].map((p) => [`three/scenes/synth_borg/${p}`, sha(readFileSync(join(SCENE, p)))]));
  const poses = { format: "synth-borg-director-poses/1", made_by: "three/scenes/synth_borg/tools/director_check.mjs",
    rule: { shot: "sim/director.js Director.frame after sim/fabric.js advance" },
    frozen: { seed, controls: controls(), changes: run.changes, rate: run.rate, seconds: run.seconds, pulse },
    sources, shots: SHOTS, columns: ["time", "step", "view", "eye_x", "eye_y", "eye_z", "aim_x", "aim_y", "aim_z",
      "lens", "roll"], rows };
  const text = JSON.stringify(sorted(poses)) + "\n";
  if (!pulse) {
    mkdirSync(join(out, `port-${run.name}`), { recursive: true });
    writeFileSync(join(out, `port-${run.name}`, "poses.json"), text);
  }
  const order = Array.from(f.order.subarray(0, 128));
  const flock = swarmShape.length ? { order_min: Math.min(...order), order_mean: order.reduce((a, b) => a + b) / 128,
    order_max: Math.max(...order), depth_min: Math.min(...swarmShape.map((x) => x.depth)),
    depth_max: Math.max(...swarmShape.map((x) => x.depth)),
    trail_mean: swarmShape.reduce((a, x) => a + x.trail, 0) / swarmShape.length } : null;
  return { poses, extra, seconds: time, sha256: sha(text), stops: f.traffic.stops, flock };
}

// ---- measures ---------------------------------------------------------------------------------------------------

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const crossOf = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };
const angle = (a, b) => Math.atan2(Math.hypot(...crossOf(a, b)), dot(a, b)) * DEG;
const field = (lens) => 2 * Math.atan(SENSOR / 2 / lens) * DEG; // horizontal field angle
const parts = (r) => ({ eye: r.slice(3, 6), aim: r.slice(6, 9), lens: r[9], roll: r[10] });

function compare(port, ref) {
  const views = {}, over = [];
  let first = null, views_differ = 0;
  if (port.length !== ref.length) return { updates: [port.length, ref.length], first: { reason: "count" }, views };
  for (let i = 0; i < ref.length; i++) {
    const p = parts(port[i]), r = parts(ref[i]);
    if (port[i][2] !== ref[i][2] || port[i][1] !== ref[i][1]) { views_differ++; first ??= { update: i + 1, reason: "view or step" }; continue; }
    const m = { eye_m: finite(Math.hypot(...sub(p.eye, r.eye))), aim_deg: finite(angle(sub(p.aim, p.eye), sub(r.aim, r.eye))),
      lens_deg: finite(Math.abs(field(p.lens) - field(r.lens))), roll_deg: finite(Math.abs(p.roll - r.roll) * DEG),
      aim_m: finite(Math.hypot(...sub(p.aim, r.aim))), lens_mm: finite(Math.abs(p.lens - r.lens)) };
    const v = (views[SHOTS[ref[i][2]]] ??= { updates: 0, eye_m: 0, aim_deg: 0, lens_deg: 0, roll_deg: 0, aim_m: 0, lens_mm: 0, worst_update: null });
    v.updates++;
    if (m.eye_m > v.eye_m) v.worst_update = i + 1;
    for (const k of Object.keys(m)) v[k] = Math.max(v[k], m[k]);
    if (m.eye_m > LIMIT_M || m.aim_deg > LIMIT_DEG || m.lens_deg > LIMIT_DEG || m.roll_deg > LIMIT_DEG) {
      over.push(i + 1);
      first ??= { update: i + 1, view: SHOTS[ref[i][2]], ...m };
    }
  }
  const largest = Object.fromEntries(["eye_m", "aim_deg", "lens_deg", "roll_deg"].map((k) =>
    [k, Math.max(0, ...Object.values(views).map((v) => v[k]))]));
  return { updates: ref.length, views_differ, over: over.length, first, largest, views };
}

// Camera basis of Blender's to_track_quat("-Z", "Y") with roll about the view axis (runtime.py:177-179).
function inFrame(eye, aim, lens, roll, point) {
  const d = unit(sub(aim, eye));
  const right0 = unit(crossOf(d, [0, 0, 1])), up0 = crossOf(right0, d);
  const c = Math.cos(roll), s = Math.sin(roll);
  const right = right0.map((v, k) => c * v + s * up0[k]), up = up0.map((v, k) => -s * right0[k] + c * v);
  const v = sub(point, eye), depth = dot(v, d);
  const half = SENSOR / 2 / lens, halfY = half * HEIGHT / WIDTH;
  const reach = depth > 0 ? Math.max(Math.abs(dot(v, right) / depth) / half, Math.abs(dot(v, up) / depth) / halfY) : Infinity;
  return reach; // 1 is the edge of the frame; under 1 is inside
}

// The subject of each view and its position at trace row `row` (D3, PROOF.md "Subjects").
function subject(view, row, rider, trace, stops) {
  const at = (array, count, k, r) => [array[(r * count + k) * 3], array[(r * count + k) * 3 + 1], array[(r * count + k) * 3 + 2]];
  const station = stops.get("stop:night_exchange");
  switch (SHOTS[view]) {
    case "Ride": return { name: `vehicle ${rider}`, point: project(...at(trace.vehicles, 144, rider, row)) };
    case "Swarm": return { name: "centre of flock 0", point: project(...at(trace.centre, 1, 0, row)), lead: project(...at(trace.flocks, 12, 0, row)) };
    case "Skyline": return { name: marks.peak.id, point: project(marks.peak.x, marks.peak.y, (marks.peak.bottom + marks.peak.top) / 2) };
    case "Street": return { name: "street point (-55, -13, 4.62)", point: project(-55, -13, 4.62) };
    default: return { name: station.id, point: project(station.x, station.y, station.h) };
  }
}

function subjects(rows, extra, trace, stops) {
  const views = {};
  rows.forEach((r, i) => {
    const { eye, aim, lens, roll } = parts(r);
    const rider = extra[i].rider;
    const now = subject(r[2], r[1], rider, trace, stops), shown = subject(r[2], Math.max(0, r[1] - 1), rider, trace, stops);
    const v = (views[SHOTS[r[2]]] ??= { subject: now.name, updates: 0, outside: 0, first_outside: null, largest_reach: 0,
      picture_outside: 0, picture_largest_reach: 0, ...(now.lead ? { lead_outside: 0, lead_largest_reach: 0 } : {}) });
    if (now.lead) {
      const lead = finite(inFrame(eye, aim, lens, roll, now.lead));
      v.lead_largest_reach = Math.max(v.lead_largest_reach, lead);
      if (lead > 1) v.lead_outside++;
    }
    if (extra[i].motes !== null) {
      v.motes_smallest_share = Math.min(v.motes_smallest_share ?? 1, extra[i].motes);
      v.motes_mean_share = (v.motes_mean_share ?? 0) + extra[i].motes;
    }
    const reach = finite(inFrame(eye, aim, lens, roll, now.point)), reach1 = finite(inFrame(eye, aim, lens, roll, shown.point));
    v.updates++;
    v.largest_reach = Math.max(v.largest_reach, reach);
    v.picture_largest_reach = Math.max(v.picture_largest_reach, reach1);
    if (reach > 1) { v.outside++; v.first_outside ??= { update: i + 1, time: r[0], reach }; }
    if (reach1 > 1) v.picture_outside++;
  });
  for (const v of Object.values(views)) if (v.motes_mean_share !== undefined) v.motes_mean_share /= v.updates;
  return views;
}

function held_(result) {
  const counts = Object.fromEntries(SHOTS.map((s) => [s, 0]));
  let cuts = 0, last = null;
  const order = [];
  result.poses.rows.forEach((r, i) => {
    if (result.extra[i].mode === 0) counts.Director++;
    counts[SHOTS[r[2]]] += r[2] ? 1 : 0;
    if (r[2] !== last) { order.push(SHOTS[r[2]]); if (last !== null) cuts++; last = r[2]; }
  });
  return { counts, cuts, order };
}

function ride(result) {
  const { box, id } = section.volumes;
  let inside = 0, first = null, nearest = { distance: Infinity }, updates = 0;
  result.poses.rows.forEach((r, i) => {
    if (SHOTS[r[2]] !== "Ride") return;
    updates++;
    const [x, y, h] = unproject(r.slice(3, 6));
    for (let k = 0; k < box.length; k++) {
      const [bx, by, bottom, w, dpt, top] = box[k];
      const ox = Math.abs(x - bx) - w / 2, oy = Math.abs(y - by) - dpt / 2, oz = Math.max(bottom - h, h - top);
      const out_ = Math.hypot(Math.max(0, ox), Math.max(0, oy), Math.max(0, oz));
      if (ox <= 0 && oy <= 0 && oz <= 0) { inside++; first ??= { update: i + 1, time: r[0], volume: id[k], at: [x, y, h] }; }
      else if (out_ < nearest.distance) nearest = { distance: out_, update: i + 1, volume: id[k], at: [x, y, h] };
    }
  });
  return { updates, inside, first, nearest, volumes: box.length };
}

function pulses(quiet, loud) {
  const views = {};
  let peak_shock = 0, peak_flash = 0, quiet_shock = 0, quiet_flash = 0, count = 0, eye_m = 0;
  loud.poses.rows.forEach((r, i) => {
    const q = quiet.poses.rows[i], e = loud.extra[i];
    peak_shock = Math.max(peak_shock, e.shock); peak_flash = Math.max(peak_flash, e.flash);
    quiet_shock = Math.max(quiet_shock, quiet.extra[i].shock); quiet_flash = Math.max(quiet_flash, quiet.extra[i].flash);
    if (e.pulse) count++;
    if (q[2] !== r[2]) return;
    const v = (views[SHOTS[r[2]]] ??= { updates: 0, pulses: 0, lens_change_percent: 0, eye_change_m: 0 });
    v.updates++;
    if (e.pulse) v.pulses++;
    v.lens_change_percent = Math.max(v.lens_change_percent, finite(Math.abs(r[9] - q[9]) / q[9] * 100));
    v.eye_change_m = Math.max(v.eye_change_m, finite(Math.hypot(...sub(r.slice(3, 6), q.slice(3, 6)))));
    eye_m = Math.max(eye_m, v.eye_change_m);
  });
  const differ = loud.poses.rows.filter((r, i) => r[2] !== quiet.poses.rows[i][2]).length;
  return { pulses: count, views, updates_with_other_view: differ, peak_shock, peak_flash, quiet_shock, quiet_flash,
    largest_eye_change_m: eye_m };
}

// ---- main -------------------------------------------------------------------------------------------------------

mkdirSync(out, { recursive: true });
const report = { label: args.label, seed, seconds, date: new Date().toISOString(),
  git: spawnSync("git", ["rev-parse", "--short", "HEAD"], { cwd: ROOT, encoding: "utf8" }).stdout.trim(),
  limits: { eye_m: LIMIT_M, aim_deg: LIMIT_DEG, lens_deg: LIMIT_DEG, roll_deg: LIMIT_DEG }, runs: {} };
const log = [];
const say = (s) => { log.push(s); console.log(s); };
const checks = [];
const check = (name, pass) => { checks.push({ name, pass }); };
const fmt = (v, d = 3) => (v === Infinity ? "Infinity" : Number(v).toExponential(d));

say(`director ${args.label}: seed ${seed}, ${seconds} s, report ${relative(join(out, "report.json"))}`);
const results = {};
for (const run of RUNS) {
  const ref = reference(run), mine = port(run);
  results[run.name] = { ref, mine };
  const trace = { vehicles: ref.vehicles, flocks: ref.flocks, centre: ref.centre };
  const agree = compare(mine.poses.rows, ref.poses.rows);
  const entry = report.runs[run.name] = { rate: run.rate, seconds: run.seconds, changes: run.changes.length,
    seconds_reference: ref.seconds, seconds_port: mine.seconds, reference_trace: ref.poses.trace,
    sha256: { reference: sha(readFileSync(join(ref.dir, "poses.json"))), port: mine.sha256 },
    agreement: agree, held: held_(mine), swarm_flock: mine.flock, subjects: subjects(mine.poses.rows, mine.extra, trace, mine.stops),
    subjects_reference: subjects(ref.poses.rows, mine.extra, trace, mine.stops), ride: ride(mine) };
  say(`${run.name.padEnd(8)} ${run.rate}/s, ${run.seconds} s, ${agree.updates} updates: largest eye ${fmt(agree.largest?.eye_m)} m, ` +
    `aim ${fmt(agree.largest?.aim_deg)} deg, lens ${fmt(agree.largest?.lens_deg)} deg, roll ${fmt(agree.largest?.roll_deg)} deg; ` +
    `views differ ${agree.views_differ}, updates over the limit ${agree.over}, first ${JSON.stringify(agree.first)}`);
  for (const [name, v] of Object.entries(agree.views))
    say(`           ${name.padEnd(15)} ${String(v.updates).padStart(5)} updates  eye ${fmt(v.eye_m, 2)} m  aim ${fmt(v.aim_deg, 2)} deg  ` +
      `lens ${fmt(v.lens_deg, 2)} deg  roll ${fmt(v.roll_deg, 2)} deg`);
  check(`${run.name}: same view and step, eye within ${LIMIT_M} m, aim, lens and roll within ${LIMIT_DEG} deg at each update`,
    agree.updates > 0 && agree.views_differ === 0 && agree.over === 0);
  if (run.name !== "held") {
    const same = run.rate === 30 && seed === 1 && run.seconds === 180 && Object.entries(SIM_CORE).every(([k, v]) => ref.poses.trace[k] === v);
    entry.trace_is_simulation_core = same;
    if (run.rate === 30) check(`${run.name}: the reference ran on the simulation-core trace (SHA-256 of vehicles.f64, flocks.f64)`, same);
  }
}
const main = report.runs.main;
say(`trace    reference vehicles.f64 ${main.reference_trace["vehicles.f64"]}, flocks.f64 ${main.reference_trace["flocks.f64"]}: ` +
  `same as simulation-core ${main.trace_is_simulation_core}`);

// Held entries.
const counts = main.held.counts;
say(`held     main: ${SHOTS.map((s) => `${s} ${counts[s]}`).join(", ")}; ${main.held.cuts} cuts`);
say(`         order: ${main.held.order.join(" > ")}`);
say(`         held run: ${SHOTS.map((s) => `${s} ${report.runs.held.held.counts[s]}`).join(", ")}`);
check("main: each of the ten entries of SHOTS is held (Director: updates with city_view 0)", SHOTS.every((s) => counts[s] > 0));
const refOrder = held_({ poses: results.main.ref.poses, extra: results.main.mine.extra }).order;
check("main: the Director makes the same cuts as the Python Director", JSON.stringify(refOrder) === JSON.stringify(main.held.order));

// Subjects.
for (const [name, run] of Object.entries(report.runs)) {
  const s = run.subjects;
  say(`subject  ${name}: ` + Object.entries(s).map(([v, x]) => `${v} (${x.subject}) ${x.outside}/${x.updates} outside, ` +
    `reach ${x.largest_reach.toFixed(3)}, picture row ${x.picture_outside} outside` +
    (x.lead_outside !== undefined ? `, lead point ${x.lead_outside} outside, motes in frame smallest ` +
      `${x.motes_smallest_share.toFixed(3)} mean ${x.motes_mean_share.toFixed(3)}` : "")).join("; "));
  // The Swarm view reports how much of the flock is inside the frame; its bar belongs to `swarm-flight` (TODO.md).
  const lost = Object.entries(s).filter(([v, x]) => v !== "Swarm" && x.outside > 0);
  const flock = s.Swarm;
  if (flock) {
    const warning = `${name}: Swarm, centre of flock 0 outside in ${flock.outside} of ${flock.updates}, newest wake point outside ` +
      `in ${flock.lead_outside} of ${flock.updates}, share of its points inside ${(flock.motes_smallest_share * 100).toFixed(1)} % ` +
      `at the worst update and ${(flock.motes_mean_share * 100).toFixed(1)} % on average (owner: swarm-flight)`;
    (report.warnings ??= []).push(warning);
    say(`WARNING  ${warning}`);
  }
  const lostRef = Object.entries(run.subjects_reference).filter(([, x]) => x.outside > 0);
  say(`         ${name} Python Director: ` + (lostRef.map(([v, x]) => `${v} ${x.outside}/${x.updates} outside, first at update ` +
    `${x.first_outside.update} (${x.first_outside.time.toFixed(3)} s)`).join("; ") || "no subject outside"));
  if (run.swarm_flock) say(`         ${name} flock 0: wake steps behind the newest point ${run.swarm_flock.order_min} to ` +
    `${run.swarm_flock.order_max}, mean ${run.swarm_flock.order_mean.toFixed(1)}; wake of 100 steps ${run.swarm_flock.trail_mean.toFixed(1)} m ` +
    `on average; depth of the flock centre in the view ${run.swarm_flock.depth_min.toFixed(1)} to ${run.swarm_flock.depth_max.toFixed(1)} m`);
  check(`${name}: the subject of each view but Swarm is inside the frame at each update` +
    (lost.length ? ` (outside: ${lost.map(([v, x]) => `${v} ${x.outside}/${x.updates}`).join(", ")})` : ""), lost.length === 0);
  const outside = (views) => JSON.stringify(Object.entries(views).map(([v, x]) => [v, x.outside, x.lead_outside ?? null]));
  check(`${name}: port and Python Director put the same subjects outside the frame (Swarm included)`,
    outside(s) === outside(run.subjects_reference));
}

// Full pulse.
const loud = port(RUNS[0], true);
const pulse = report.pulse = pulses(results.main.mine, loud);
say(`pulse    ${pulse.pulses} full pulses (cue signal 1, beat, bass, level 1 for 0.5 s); shock ${pulse.quiet_shock.toFixed(3)} -> ` +
  `${pulse.peak_shock.toFixed(3)}, flash ${pulse.quiet_flash.toFixed(3)} -> ${pulse.peak_flash.toFixed(3)}; ` +
  `updates with another view ${pulse.updates_with_other_view}; largest eye change ${fmt(pulse.largest_eye_change_m)} m`);
say(`         ` + Object.entries(pulse.views).map(([v, x]) => `${v} ${x.pulses} pulses, lens ${x.lens_change_percent} %, eye ${fmt(x.eye_change_m, 1)} m`).join("; "));
check("a full pulse changes the focal length of no view (0 %)", pulse.pulses > 0 &&
  SHOTS.slice(1).every((s) => pulse.views[s]?.pulses > 0 && pulse.views[s].lens_change_percent === 0));

// Ride in blocks.
for (const [name, run] of Object.entries(report.runs)) {
  const r = run.ride;
  say(`ride     ${name}: ${r.updates} Ride updates against ${r.volumes} section volumes: inside ${r.inside}, first ` +
    `${JSON.stringify(r.first)}; nearest ${r.nearest.distance.toFixed(3)} m (${r.nearest.volume}, update ${r.nearest.update})`);
  check(`${name}: the Ride camera is inside no block of the city section`, r.updates > 0 && r.inside === 0);
}

// Noise floor: the reference with the wake as float64.
const wide = reference(RUNS[0], true);
const floor = report.noise = compare(results.main.mine.poses.rows, wide.poses.rows);
say(`noise    port against the reference with a float64 wake: largest eye ${fmt(floor.largest.eye_m)} m, aim ` +
  `${fmt(floor.largest.aim_deg)} deg; Swarm eye ${fmt(floor.views.Swarm?.eye_m ?? 0)} m ` +
  `(float32 wake: ${fmt(main.agreement.views.Swarm?.eye_m ?? 0)} m)`);

for (const c of checks) say(`${c.pass ? "PASS" : "FAIL"}  ${c.name}`);
report.checks = checks;
writeFileSync(join(out, "report.json"), JSON.stringify(report, (k, v) => (v === Infinity ? "Infinity" : v), 1) + "\n");
writeFileSync(join(out, "..", `${args.label}.log`), log.join("\n") + "\n");
process.exit(checks.every((c) => c.pass) ? 0 : 1);
