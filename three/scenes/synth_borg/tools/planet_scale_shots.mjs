// The camera poses of the item planet-scale: a wall on the far side of the Planet seen from 1 m and from orbit, an
// orbit-to-street descent in 20 stops, and the street pose as the reference. Writes the shots file of planet_scale_page.mjs.
//
//   node three/scenes/synth_borg/tools/planet_scale_shots.mjs --out FILE [--control-out FILE] [--locked-out FILE] [--package DIR] [--stops 20]
//
// Every shot holds the same seven frames of a stopped camera (planet_scale_page.mjs): the first three alike, then the
// near plane 1 % farther, back, 1 % farther, back.
import { readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { CENTRE, POSES, heightOf, newFrame, poseFrame } from "../frame.js";
import { arraysOf } from "../package.js";

const SCENE = resolve(fileURLToPath(new URL("..", import.meta.url)));
const DEG = 180 / Math.PI;
export const NEAR_STEPS = [1, 1, 1, 1.01, 1, 1.01, 1];   // nearScale of each frame
export const JITTER = 0.001;         // m: the planted fault of the control run, the camera jumps this far in its second frame
export const WALL_DISTANCE = 1;      // m, the camera to the wall
const WALL = { upDot: 0.02, areaMin: 100, areaMax: 3000, material: "tower", heightMin: 20, heightMax: 400 };

const pose = (name) => POSES.find((p) => p.name === name);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => { const l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; };
const upAt = (p) => unit([p[0] - CENTRE[0], p[1] - CENTRE[1], p[2] - CENTRE[2]]);

// The pose (frame.js POSES form) of a camera at world point `eye` that looks along the unit vector `look`: the inverse
// of poseFrame for the heading and the tilt (poseFrame's own east and north).
export function poseToward(eye, look, lens) {
  const u = upAt(eye);
  const lat = Math.asin(u[1]), lon = Math.atan2(u[0], u[2]);
  const east = [Math.cos(lon), 0, -Math.sin(lon)], north = cross(u, east);
  const up = dot(look, u);
  const flat = unit([look[0] - up * u[0], look[1] - up * u[1], look[2] - up * u[2]]);
  return {
    lon: lon * DEG, lat: lat * DEG, height: heightOf(eye),
    yaw: ((Math.atan2(dot(flat, east), dot(flat, north)) * DEG) % 360 + 360) % 360, pitch: Math.asin(up) * DEG, lens,
  };
}

// The wall: of the fine batch whose patch is farthest from the Exchange (the roof pose), the quad that faces away from
// the up direction by less than WALL.upDot, has the largest area between WALL.areaMin and WALL.areaMax, and a tower
// material at WALL.heightMin to WALL.heightMax over the Planet. Ties go to the lower polygon id.
export function farWall(manifest, readBin) {
  const exchange = upAt(poseFrame(pose("roof"), newFrame()).eye);
  let far = null;
  for (const [key, entry] of Object.entries(manifest.batches)) {
    if (entry.level !== "fine") continue;
    const d = unit([entry.patch_centre[0] - CENTRE[0], entry.patch_centre[1] - CENTRE[1], entry.patch_centre[2] - CENTRE[2]]);
    const angle = Math.acos(Math.max(-1, Math.min(1, dot(d, exchange)))) * DEG;
    if (!far || angle > far.angle) far = { key, entry, angle };
  }
  const a = arraysOf(far.entry, readBin(far.entry.file));
  const o = far.entry.origin;
  const world = (v) => [a.position[v * 3] + o[0], a.position[v * 3 + 1] + o[1], a.position[v * 3 + 2] + o[2]];
  let best = null, start = 0;
  for (let i = 0; i < a.sides.length; start += a.sides[i], i++) {
    if (a.sides[i] !== 4 || far.entry.materials[a.material[i]] !== WALL.material) continue;
    const p = [0, 1, 2, 3].map((k) => world(a.corners[start + k]));
    const sub = (x, y) => [x[0] - y[0], x[1] - y[1], x[2] - y[2]];
    const c1 = cross(sub(p[1], p[0]), sub(p[2], p[0])), c2 = cross(sub(p[2], p[0]), sub(p[3], p[0]));
    const area = (Math.hypot(...c1) + Math.hypot(...c2)) / 2;
    if (area < WALL.areaMin || area > WALL.areaMax) continue;
    let n = unit([c1[0] + c2[0], c1[1] + c2[1], c1[2] + c2[2]]);
    // The stored corner normals say which side is outside.
    const stored = [0, 0, 0];
    for (let k = 0; k < 4; k++) for (let c = 0; c < 3; c++) stored[c] += a.normal[(start + k) * 3 + c];
    if (dot(n, stored) < 0) n = [-n[0], -n[1], -n[2]];
    const centre = [0, 1, 2].map((c) => (p[0][c] + p[1][c] + p[2][c] + p[3][c]) / 4);
    const height = heightOf(centre);
    if (Math.abs(dot(n, upAt(centre))) > WALL.upDot || height < WALL.heightMin || height > WALL.heightMax) continue;
    if (!best || area > best.area) best = { polygonId: a.polygon_id[i], area, centre, normal: n, height };
  }
  if (!best) throw new Error(`no wall in ${far.key}`);
  const eye = best.centre.map((c, k) => c + best.normal[k] * WALL_DISTANCE);
  return { batch: far.key, angleFromExchange: far.angle, ...best, eye, look: best.normal.map((c) => -c) };
}

// `count` stops from the orbit pose down to the street pose: height on a log scale, over the street pose's place,
// the tilt and the lens from the orbit pose to the street pose by the same step.
export function descent(count) {
  const [orbit, street] = [pose("orbit"), pose("street")];
  return Array.from({ length: count }, (_, i) => {
    const t = i / (count - 1);
    return {
      lon: street.lon, lat: street.lat, height: orbit.height * (street.height / orbit.height) ** t, yaw: street.yaw,
      pitch: orbit.pitch + (street.pitch - orbit.pitch) * t, lens: orbit.lens + (street.lens - orbit.lens) * t,
    };
  });
}

export function shotsOf(manifest, readBin, stops) {
  const wall = farWall(manifest, readBin);
  const wallPose = poseToward(wall.eye, wall.look, pose("street").lens);
  const named = [
    { name: "reference-street", pose: { ...pose("street") } },
    { name: "wall-far-side", pose: wallPose },
    { name: "wall-far-side-orbit", pose: { ...wallPose, height: pose("orbit").height, pitch: pose("orbit").pitch } },
    ...descent(stops).map((p, i) => ({ name: `descent-${String(i).padStart(2, "0")}`, pose: p })),
  ];
  for (const s of named) { delete s.pose.name; delete s.pose.from; s.frames = NEAR_STEPS.map((nearScale) => ({ nearScale })); }
  return { wall, shots: named };
}

// The control of line 1: the reference and the two wall shots with a camera that jumps by JITTER in the second of three
// frames (what a 32-bit world position does: its steps are 1 to 4 mm at 8 to 32 km from the Planet centre).
export function jitterShots(shots, jitter = JITTER) {
  return shots.filter((s) => !s.name.startsWith("descent-")).map((s) => ({
    ...s, frames: [{ nearScale: 1 }, { nearScale: 1, jitter }, { nearScale: 1 }],
  }));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
  const dir = opt("--package", join(SCENE, "project/city-package/artifacts/package"));
  const out = opt("--out");
  if (!out) { console.error("usage: planet_scale_shots.mjs --out FILE [--package DIR] [--stops 20]"); process.exit(2); }
  const manifest = JSON.parse(readFileSync(join(dir, "manifest.json"), "utf8"));
  const readBin = (file) => { const b = readFileSync(join(dir, file)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
  const made = shotsOf(manifest, readBin, Number(opt("--stops", 20)));
  writeFileSync(out, JSON.stringify(made, null, 1));
  if (opt("--control-out")) writeFileSync(opt("--control-out"), JSON.stringify({ wall: made.wall, shots: jitterShots(made.shots) }, null, 1));
  // Three equal frames of the reference and the two wall shots: with no jitter, the clouds of air.js are all that can move.
  if (opt("--locked-out")) writeFileSync(opt("--locked-out"), JSON.stringify({ wall: made.wall, shots: jitterShots(made.shots, 0) }, null, 1));
  console.log(`wrote ${out}`);
}
