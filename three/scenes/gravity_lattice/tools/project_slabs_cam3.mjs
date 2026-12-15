// Exact 3D->2D projection of Cam 3 visible slab top faces & datum orb center for Phase 1 forensics.
// Uses the exact replay + controller + geometry transforms as capture.mjs.
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import * as THREE from "three/webgpu";
import { createController } from "../control.js";
import { buildArchitectureLayout, evaluateSlabTransform } from "../geometry.js";
import { createControls } from "../../../kit/runtime/controls.js";
import { parseRecording, createReplay } from "../../../kit/runtime/replay.js";
import { sceneRows } from "../../../kit/build.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const sceneDir = resolve(here, "..");
const repoRoot = resolve(sceneDir, "../../..");
const contract = JSON.parse(readFileSync(resolve(repoRoot, "osc/contract.json"), "utf8"));
const ROWS = sceneRows(contract.controls, "gravity_lattice");
const raw = gunzipSync(readFileSync(resolve(repoRoot, "docs/port/osc/three_show__synthetic_sim.jsonl.gz"))).toString("utf8");
const parsed = parseRecording(raw);

const W = 1920;
const H = 1080;

const STATES = [
  { name: "idle", from: 10.80, t: 5.00 },
  { name: "build", from: 24.85, t: 5.00 },
  { name: "drop", from: 25.1667, t: 6.20 },
  { name: "drop4", from: 25.1667, t: 9.00 },
  { name: "breakdown", from: 16.50, t: 5.00 },
];

function runState(stDef, camIdx = 3) {
  const replay = createReplay(parsed);
  const controls = createControls(ROWS);
  const ctrl = createController({ seed: 1 });
  controls.apply(replay.upTo(stDef.from), 0);
  controls.hold("cam", true, 0);
  controls.touch("cam", camIdx, 0);
  const steps = Math.round(stDef.t * 60);
  const dt = 1 / 60;
  const f = { t: 0, dt, c: controls.c, hits: controls.hits, peak: controls.peak };
  let st = null;
  for (let i = 0; i < steps; i++) {
    f.t = (i + 1) * dt;
    controls.apply(replay.upTo(stDef.from + f.t), f.t);
    st = ctrl.update(f);
  }
  return st;
}

function buildCamera(st) {
  const cam = new THREE.PerspectiveCamera(st.camFov, W / H, 1.0, 620);
  cam.position.set(st.camPos[0], st.camPos[1], st.camPos[2]);
  const fwd = new THREE.Vector3(
    st.camTarget[0] - st.camPos[0],
    st.camTarget[1] - st.camPos[1],
    st.camTarget[2] - st.camPos[2]
  ).normalize();
  const refUp = Math.abs(fwd.y) > 0.96 ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(0, 1, 0);
  cam.up.copy(refUp);
  cam.lookAt(st.camTarget[0], st.camTarget[1], st.camTarget[2]);
  if (Math.abs(st.camRoll) > 1e-5) cam.rotateZ(st.camRoll);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  return cam;
}

function projectPoint(cam, p) {
  const v = p.clone().project(cam);
  return [(v.x * 0.5 + 0.5) * W, (0.5 - v.y * 0.5) * H, v.z];
}

// Ray-AABB intersection returning { t, face } or null.
function rayBoxHit(ro, rd, bmin, bmax, maxT) {
  let tmin = 0.001, tmax = maxT;
  let hitAxis = -1, hitSign = 0;
  for (let k = 0; k < 3; k++) {
    const inv = 1.0 / (Math.abs(rd[k]) < 1e-9 ? 1e-9 : rd[k]);
    let t0 = (bmin[k] - ro[k]) * inv;
    let t1 = (bmax[k] - ro[k]) * inv;
    let s = -1;
    if (inv < 0) { const tmp = t0; t0 = t1; t1 = tmp; s = 1; }
    if (t0 > tmin) { tmin = t0; hitAxis = k; hitSign = s; }
    if (t1 < tmax) tmax = t1;
    if (tmax < tmin) return null;
  }
  return hitAxis >= 0 ? { t: tmin, axis: hitAxis, sign: hitSign } : null;
}

const layout = buildArchitectureLayout(201007 + 1 * 131);
const out = {};

for (const stDef of STATES) {
  const st = runState(stDef, 3);
  const cam = buildCamera(st);
  const ro = [st.camPos[0], st.camPos[1], st.camPos[2]];

  const boxes = [];
  const bucketSpecs = [
    { idx: 0, name: "mega", topY: 0.47, cxOff: 0.0, hx: 0.45, hz: 0.46 },
    { idx: 1, name: "spine", topY: 0.49, cxOff: 0.0, hx: 0.48, hz: 0.47 },
    { idx: 2, name: "cant", topY: 0.46, cxOff: 0.02, hx: 0.49, hz: 0.48 },
    { idx: 3, name: "clust", topY: 0.49, cxOff: 0.0, hx: 0.46, hz: 0.44 },
  ];

  for (const bs of bucketSpecs) {
    const bk = layout.slabBuckets[bs.idx];
    for (let i = 0; i < bk.count; i++) {
      const rx = bk.basePos[i * 3], ry = bk.basePos[i * 3 + 1], rz = bk.basePos[i * 3 + 2];
      const sx = bk.slabScale[i * 3], sy = bk.slabScale[i * 3 + 1], sz = bk.slabScale[i * 3 + 2];
      const cf = bk.slabMeta[i * 4 + 1], seed = bk.slabMeta[i * 4 + 2], sign = bk.slabMeta[i * 4 + 3];
      const matType = bk.slabTrait[i * 4], kinRole = bk.slabTrait[i * 4 + 1], bay = bk.slabTrait[i * 4 + 2], wIdx = bk.slabTrait[i * 4 + 3];
      const tr = evaluateSlabTransform(st, rx, ry, rz, sx, sy, sz, cf, seed, sign, kinRole, bay, wIdx);
      const id = `${bs.name}_${i}`;
      const rotMag = Math.hypot(tr.rot[0], tr.rot[1], tr.rot[2]);
      if (bs.idx === 1) {
        // Exact 3-subbox H-beam profile matching createMachinedSteelSpine() so rays pass between flanges!
        const subs = [
          [0, 0, 0, 0.50, 0.98, 0.66],
          [0, 0, 0.36, 0.96, 0.98, 0.22],
          [0, 0, -0.36, 0.96, 0.98, 0.22],
        ];
        for (const [cx, cy, cz, bsx, bsy, bsz] of subs) {
          boxes.push({
            id, bucket: bs.name, idx: i, sign, matType, seed, rotMag,
            pos: tr.pos, size: [sx, sy, sz], topY: bs.topY, cxOff: cx, hx: bsx * 0.5, hz: bsz * 0.5,
            min: [tr.pos[0] + (cx - bsx * 0.5) * sx, tr.pos[1] + (cy - bsy * 0.5) * sy, tr.pos[2] + (cz - bsz * 0.5) * sz],
            max: [tr.pos[0] + (cx + bsx * 0.5) * sx, tr.pos[1] + (cy + bsy * 0.5) * sy, tr.pos[2] + (cz + bsz * 0.5) * sz],
          });
        }
      } else {
        boxes.push({
          id, bucket: bs.name, idx: i, sign, matType, seed, rotMag,
          pos: tr.pos, size: [sx, sy, sz], topY: bs.topY, cxOff: bs.cxOff, hx: bs.hx, hz: bs.hz,
          min: [tr.pos[0] - sx * bs.hx + bs.cxOff * sx, tr.pos[1] - sy * 0.47, tr.pos[2] - sz * bs.hz],
          max: [tr.pos[0] + sx * bs.hx + bs.cxOff * sx, tr.pos[1] + sy * bs.topY, tr.pos[2] + sz * bs.hz],
        });
      }
    }
  }

  // Coarse 160x90 raycast from Cam 3 to find exact visible slabs and hit faces (+Y vs +-X vs +Z)!
  const RW = 160, RH = 90;
  const invProj = cam.projectionMatrixInverse;
  const camWorld = cam.matrixWorld;
  const stats = new Map();
  const faceCounts = { "+Y": 0, "-Y": 0, "+X": 0, "-X": 0, "+Z": 0, "-Z": 0, bg: 0 };
  const tmp = new THREE.Vector3();

  for (let py = 0; py < RH; py++) {
    const ndcY = 1.0 - 2.0 * ((py + 0.5) / RH);
    for (let px = 0; px < RW; px++) {
      const ndcX = 2.0 * ((px + 0.5) / RW) - 1.0;
      tmp.set(ndcX, ndcY, 0.5).applyMatrix4(invProj).applyMatrix4(camWorld).sub(cam.position).normalize();
      const rd = [tmp.x, tmp.y, tmp.z];
      let bestT = 620.0, bestBox = null, bestHit = null;
      for (let b = 0; b < boxes.length; b++) {
        const h = rayBoxHit(ro, rd, boxes[b].min, boxes[b].max, bestT);
        if (h) { bestT = h.t; bestBox = boxes[b]; bestHit = h; }
      }
      if (!bestBox) { faceCounts.bg++; continue; }
      const fKey = (bestHit.sign > 0 ? "+" : "-") + ["X", "Y", "Z"][bestHit.axis];
      faceCounts[fKey]++;
      const k = `${bestBox.id}:${fKey}`;
      let rec = stats.get(k);
      if (!rec) {
        rec = { box: bestBox, face: fKey, px: 0, minX: 1e9, maxX: -1e9, minY: 1e9, maxY: -1e9, tSum: 0 };
        stats.set(k, rec);
      }
      rec.px++;
      const sx = (px + 0.5) * (W / RW), sy = (py + 0.5) * (H / RH);
      if (sx < rec.minX) rec.minX = sx; if (sx > rec.maxX) rec.maxX = sx;
      if (sy < rec.minY) rec.minY = sy; if (sy > rec.maxY) rec.maxY = sy;
      rec.tSum += bestT;
    }
  }

  const slabs = [...stats.values()]
    .filter((r) => r.face === "+Y" && r.px >= 14 && r.box.rotMag < 0.15 && r.box.bucket !== "spine")
    .sort((a, b) => b.px - a.px)
    .map((r) => {
      const b = r.box;
      const cx = b.pos[0] + b.cxOff * b.size[0];
      const cy = b.pos[1] + b.topY * b.size[1];
      const cz = b.pos[2];
      const inX = b.hx * b.size[0] * 0.86;
      const inZ = b.hz * b.size[2] * 0.86;
      const cWorld = [
        [cx - inX, cy, cz - inZ],
        [cx + inX, cy, cz - inZ],
        [cx + inX, cy, cz + inZ],
        [cx - inX, cy, cz + inZ],
      ];
      const c2d = cWorld.map((w) => projectPoint(cam, new THREE.Vector3(w[0], w[1], w[2])));
      const pxSpanX = Math.hypot(c2d[1][0] - c2d[0][0], c2d[1][1] - c2d[0][1]);
      return {
        id: b.id, bucket: b.bucket, idx: b.idx, sign: b.sign, matType: b.matType,
        seed: Number(b.seed.toFixed(4)),
        rayPx: r.px,
        estFullPx: Math.round(r.px * (W / RW) * (H / RH)),
        bbox: [Math.round(r.minX), Math.round(r.minY), Math.round(r.maxX), Math.round(r.maxY)],
        world: [Number(cx.toFixed(1)), Number(cy.toFixed(1)), Number(cz.toFixed(1))],
        sizeM: b.size.map((v) => Number(v.toFixed(1))),
        dist: Number((r.tSum / r.px).toFixed(1)),
        pxW: Math.round(r.maxX - r.minX),
        pxH: Math.round(r.maxY - r.minY),
        mpp: Number(((2 * inX) / Math.max(1, pxSpanX)).toFixed(4)),
        corners: c2d.map((q) => [Number(q[0].toFixed(1)), Number(q[1].toFixed(1))]),
      };
    });

  const topAllFaces = [...stats.values()]
    .sort((a, b) => b.px - a.px)
    .slice(0, 12)
    .map((r) => ({
      id: r.box.id, face: r.face, mat: r.box.matType, rayPx: r.px,
      dist: Number((r.tSum / r.px).toFixed(1)),
      bbox: [Math.round(r.minX), Math.round(r.minY), Math.round(r.maxX), Math.round(r.maxY)],
    }));

  // Also project datum abyss center (0, datumY, -46)
  const datumCenter = new THREE.Vector3(0, st.datumY, -46.0);
  const dProj = projectPoint(cam, datumCenter);
  const dProjX = projectPoint(cam, new THREE.Vector3(1.0, st.datumY, -46.0));
  const dProjZ = projectPoint(cam, new THREE.Vector3(0.0, st.datumY, -45.0));
  const toCam = new THREE.Vector3(st.camPos[0], st.camPos[1] - st.datumY, st.camPos[2] - (-46.0));
  const dDist = toCam.length();

  out[stDef.name] = {
    faceCounts,
    topAllFaces,
    camPos: Array.from(st.camPos, (v) => Number(v.toFixed(2))),
    datumY: Number(st.datumY.toFixed(2)),
    datumProj: [Number(dProj[0].toFixed(1)), Number(dProj[1].toFixed(1))],
    datumDist: Number(dDist.toFixed(1)),
    datumVDirY: Number((toCam.y / dDist).toFixed(4)),
    datumPxPerM_X: Number(Math.hypot(dProjX[0] - dProj[0], dProjX[1] - dProj[1]).toFixed(3)),
    datumPxPerM_Z: Number(Math.hypot(dProjZ[0] - dProj[0], dProjZ[1] - dProj[1]).toFixed(3)),
    datumCoreGain: Number(st.datumCoreGain.toFixed(3)),
    datumFlicker: Number(st.datumFlicker.toFixed(3)),
    datumSplitFrac: Number(st.datumSplitFrac.toFixed(3)),
    slabCount: slabs.length,
    slabs,
  };
}

// Also dump drop_cam1 controller params!
const stDrop1 = runState(STATES[2], 1);
out.drop_cam1_ctrl = {
  camPos: Array.from(stDrop1.camPos, (v) => Number(v.toFixed(2))),
  camTarget: Array.from(stDrop1.camTarget, (v) => Number(v.toFixed(2))),
  keyDir: Array.from(stDrop1.keyDir, (v) => Number(v.toFixed(3))),
  keyIntensity: Number(stDrop1.keyIntensity.toFixed(3)),
  counterIntensity: Number(stDrop1.counterIntensity.toFixed(3)),
  fillIntensity: Number(stDrop1.fillIntensity.toFixed(4)),
  datumGlow: Number(stDrop1.datumGlow.toFixed(3)),
  datumBounceDecay: Number(stDrop1.datumBounceDecay.toFixed(4)),
  glowDrive: Number(stDrop1.glowDrive.toFixed(4)),
  exposure: Number(stDrop1.exposure.toFixed(3)),
  bloomStrength: Number(stDrop1.bloomStrength.toFixed(3)),
  bloomThreshold: Number(stDrop1.bloomThreshold.toFixed(3)),
  beatEdgeFlash: Number(stDrop1.beatEdgeFlash.toFixed(3)),
  dropEnv: Number(stDrop1.dropEnv.toFixed(3)),
  dropPulse: Number(stDrop1.dropPulse.toFixed(3)),
};

console.log(JSON.stringify(out, null, 2));
