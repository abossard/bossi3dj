// Compute exact 3D chasm opening (min |x| and Cam 3 screen-space projection) of all slabs
// above datumY across idle, build, breakdown, drop, drop4 (normal & no-debris).
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { buildArchitectureLayout, evaluateSlabTransform } from "../../geometry.js";
import { createController } from "../../control.js";
import { createControls } from "../../../../kit/runtime/controls.js";
import { parseRecording, createReplay } from "../../../../kit/runtime/replay.js";
import { sceneRows } from "../../../../kit/build.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "../../../../..");
const contract = JSON.parse(readFileSync(resolve(repoRoot, "osc/contract.json"), "utf8"));
const ROWS = sceneRows(contract.controls, "gravity_lattice");
const raw = gunzipSync(readFileSync(resolve(repoRoot, "docs/port/osc/three_show__synthetic_sim.jsonl.gz"))).toString("utf8");
const parsed = parseRecording(raw);
const layout = buildArchitectureLayout(201007 + 131); // seed=1

const STATES = [
  { name: "idle",      from: 10.80,   t: 5.00 },
  { name: "build",     from: 24.85,   t: 5.00 },
  { name: "breakdown", from: 16.50,   t: 5.00 },
  { name: "drop",      from: 25.1667, t: 6.20 },
  { name: "drop4",     from: 25.1667, t: 9.00 },
];

function stepTo(from, tTarget) {
  const replay = createReplay(parsed);
  const controls = createControls(ROWS);
  controls.hold("cam", true, 0);
  controls.touch("cam", 3, 0);
  const ctrl = createController({ seed: 1 });
  controls.apply(replay.upTo(from), 0);
  controls.resetTriggerCounters();
  const dt = 1 / 60;
  let t = 0;
  let songT = from;
  const f = { t: 0, dt, c: controls.c, hits: controls.hits, peak: controls.peak };
  while (t + dt <= tTarget + 1e-9) {
    t += dt;
    songT += dt;
    f.t = t;
    controls.apply(replay.upTo(songT), t);
    ctrl.update(f);
  }
  return ctrl.state;
}

// Project a 3D point onto Cam 3 plane y = datumY along the ray from camPos!
// That tells us the exact effective |x| at y = datumY that an overhanging slab at y > datumY blocks!
for (const s of STATES) {
  const st = stepTo(s.from, s.t);
  const cam = st.camPos;
  const dy = st.datumY;
  let minShadowX_all = 999;
  let minShadowX_nonCalving = 999;
  let worstSlab = null;
  let worstNonCalve = null;

  for (let b = 0; b < layout.slabBuckets.length; b++) {
    const bk = layout.slabBuckets[b];
    for (let i = 0; i < bk.count; i++) {
      const rx = bk.basePos[i * 3], ry = bk.basePos[i * 3 + 1], rz = bk.basePos[i * 3 + 2];
      const sx = bk.slabScale[i * 3], sy = bk.slabScale[i * 3 + 1], sz = bk.slabScale[i * 3 + 2];
      const cf = bk.slabMeta[i * 4 + 1], seed = bk.slabMeta[i * 4 + 2], sign = bk.slabMeta[i * 4 + 3];
      const role = bk.slabTrait[i * 4 + 1], bay = bk.slabTrait[i * 4 + 2], wave = bk.slabTrait[i * 4 + 3];
      const tr = evaluateSlabTransform(st, rx, ry, rz, sx, sy, sz, cf, seed, sign, role, bay, wave);
      const [px, py, pz] = tr.pos;
      // Only consider slabs above datumY (between camera y=228 and datumY) whose shadow lands in z in [-72, -20]
      if (py + sy * 0.5 < dy - 2) continue;
      const topY = Math.min(cam[1] - 5, py + sy * 0.5);
      const botY = Math.max(dy, py - sy * 0.5);
      for (const cy of [botY, topY]) {
        const innerX = px - sign * (sx * 0.5);
        for (const cz of [pz - sz * 0.5, pz, pz + sz * 0.5]) {
          // Intersect ray from cam through (innerX, cy, cz) with plane y = dy
          const denom = cam[1] - cy;
          if (denom <= 1.0) continue;
          const u = (cam[1] - dy) / denom;
          const hx = cam[0] + (innerX - cam[0]) * u;
          const hz = cam[2] + (cz - cam[2]) * u;
          if (hz >= -68 && hz <= -24) {
            const ax = Math.abs(hx);
            if (ax < minShadowX_all) {
              minShadowX_all = ax;
              worstSlab = { b, role, py: py.toFixed(1), pz: pz.toFixed(1), innerX: innerX.toFixed(1), hx: hx.toFixed(1), hz: hz.toFixed(1) };
            }
            const isFalling = (role === 1.5 || role === 2.0) && tr.fallY > 1.0;
            if (!isFalling && ax < minShadowX_nonCalving) {
              minShadowX_nonCalving = ax;
              worstNonCalve = { b, role, py: py.toFixed(1), pz: pz.toFixed(1), innerX: innerX.toFixed(1), hx: hx.toFixed(1), hz: hz.toFixed(1) };
            }
          }
        }
      }
    }
  }
  console.log(
    `${s.name.padEnd(10)} datumY=${dy.toFixed(1)} cantM=${st.cantileverMeters.toFixed(1)} susp=${st.suspendAmount.toFixed(2)} ` +
    `| minShadowX(all)=${minShadowX_all.toFixed(1)}m (${JSON.stringify(worstSlab)}) ` +
    `| minShadowX(static)=${minShadowX_nonCalving.toFixed(1)}m (${JSON.stringify(worstNonCalve)})`
  );
}
